"""Unit tests for repository operations, data integrity, non-downgrade rules, and queries."""

from datetime import datetime, timezone
import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence.repository import (
    append_run_error,
    create_run,
    get_active_run,
    get_article,
    get_article_by_url,
    get_author,
    get_channel,
    get_run,
    get_thread,
    get_transcript,
    get_tweet,
    get_tweet_by_url,
    get_video,
    get_video_by_url,
    list_channels,
    list_errors,
    update_author_aliases,
    update_run_status,
    upsert_article,
    upsert_author,
    upsert_channel,
    upsert_thread,
    upsert_transcript,
    upsert_tweet,
    upsert_video,
)


class TestRepository(unittest.TestCase):
    def test_embedding_error_preserves_source_and_logs_original_failure(self):
        with patch('backend.tweet_intelligence.search.generate_content_embeddings', side_effect=RuntimeError('model unavailable')):
            with self.assertLogs('backend.tweet_intelligence.repository', level='WARNING') as logs:
                row = upsert_tweet(self.owner, {'tweet_id': 'embedding_failure', 'raw_text': 'Preserve full source despite model outage.'})
        self.assertEqual(row['raw_text'], 'Preserve full source despite model outage.')
        self.assertIsNone(row['embeddings'])
        self.assertIn('model unavailable', logs.output[0])

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="test_ti_repo_"))
        self.db_path = self.temp_dir / "test.duckdb"
        self.owner = DatabaseOwner(self.db_path)
        self.owner.init_schema()

    def tearDown(self):
        self.owner.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_natural_key_upserts_no_duplicates_on_replay(self):
        """Acceptance Gate 2: Natural-key upserts create no duplicate rows on replay."""
        now = datetime.now(timezone.utc)

        # 1. Author
        author_data = {
            "author_id": "auth_001",
            "platform": "x",
            "handle": "@OverTimeBharat",
            "name": "Bharat",
            "aliases": ["@bharat_alt"],
            "first_seen_at": now,
            "last_seen_at": now,
        }
        upsert_author(self.owner, author_data)
        upsert_author(self.owner, author_data)  # Replay
        author_count = self.owner.fetchone("SELECT count(*) FROM authors")[0]
        self.assertEqual(author_count, 1)

        # 2. Tweet
        tweet_data = {
            "tweet_id": "tw_1001",
            "url": "https://x.com/OverTimeBharat/status/1001",
            "author_id": "auth_001",
            "raw_text": "Sample tweet text",
            "clean_text": "Sample tweet text",
            "content_state": "complete",
        }
        upsert_tweet(self.owner, tweet_data)
        upsert_tweet(self.owner, tweet_data)  # Replay
        tweet_count = self.owner.fetchone("SELECT count(*) FROM tweets")[0]
        self.assertEqual(tweet_count, 1)

        # 3. Thread
        thread_data = {
            "thread_id": "th_2001",
            "root_tweet_id": "tw_1001",
            "tweet_ids": ["tw_1001"],
            "coverage_state": "complete",
        }
        upsert_thread(self.owner, thread_data)
        upsert_thread(self.owner, thread_data)  # Replay
        thread_count = self.owner.fetchone("SELECT count(*) FROM threads")[0]
        self.assertEqual(thread_count, 1)

        # 4. Article
        article_data = {
            "article_id": "art_3001",
            "url": "https://x.com/i/article/3001",
            "raw_text": "Full article text",
            "text": "Full article text",
            "content_state": "complete",
        }
        upsert_article(self.owner, article_data)
        upsert_article(self.owner, article_data)  # Replay
        article_count = self.owner.fetchone("SELECT count(*) FROM articles")[0]
        self.assertEqual(article_count, 1)

        # 5. YouTube Channel
        channel_data = {
            "channel_id": "UC_CHANNEL_1",
            "name": "Tech Channel",
            "rss_url": "https://www.youtube.com/feeds/videos.xml?channel_id=UC_CHANNEL_1",
        }
        upsert_channel(self.owner, channel_data)
        upsert_channel(self.owner, channel_data)  # Replay
        channel_count = self.owner.fetchone("SELECT count(*) FROM youtube_channels")[0]
        self.assertEqual(channel_count, 1)

        # 6. Video
        video_data = {
            "video_id": "vid_4001",
            "channel_id": "UC_CHANNEL_1",
            "url": "https://www.youtube.com/watch?v=vid_4001",
            "title": "Video Title 1",
            "transcript_status": "complete",
        }
        upsert_video(self.owner, video_data)
        upsert_video(self.owner, video_data)  # Replay
        video_count = self.owner.fetchone("SELECT count(*) FROM videos")[0]
        self.assertEqual(video_count, 1)

        # 7. Transcript
        transcript_data = {
            "video_id": "vid_4001",
            "language": "en",
            "is_generated": False,
            "text": "Hello world transcript",
            "cues": [{"text": "Hello world", "start": 0, "end": 1000}],
            "raw_cues": [{"text": "Hello world", "start": 0, "end": 1000}],
            "content_state": "complete",
        }
        upsert_transcript(self.owner, transcript_data)
        upsert_transcript(self.owner, transcript_data)  # Replay
        transcript_count = self.owner.fetchone("SELECT count(*) FROM transcripts")[0]
        self.assertEqual(transcript_count, 1)

        # 8. Run
        create_run(self.owner, run_id="run_5001", source="x", trigger="scheduled")
        create_run(self.owner, run_id="run_5001", source="x", trigger="scheduled")  # Replay
        run_count = self.owner.fetchone("SELECT count(*) FROM runs")[0]
        self.assertEqual(run_count, 1)

    def test_x_multichunk_vectors_preserve_values_and_non_downgrade(self):
        vectors = [[((i + j) % 17 - 8) / 16 for i in range(384)] for j in range(13)]
        spans = [{"chunk_index": j, "start_char": j * 100, "end_char": (j + 1) * 100} for j in range(13)]
        for kind, upsert, lookup in [("tweet", upsert_tweet, get_tweet), ("article", upsert_article, get_article)]:
            with self.subTest(kind=kind):
                record = {kind + "_id": "vector_" + kind, "raw_text": "Complete source body", "content_state": "complete",
                          "embeddings": vectors, "chunk_spans": spans, "model_name": "all-MiniLM-L6-v2"}
                upsert(self.owner, record)
                upsert(self.owner, record)
                stored = lookup(self.owner, record[kind + "_id"])
                self.assertEqual([list(vector) for vector in stored["embeddings"]], vectors)
                self.assertEqual(stored["chunk_spans"], spans)
                self.assertEqual(stored["model_name"], "all-MiniLM-L6-v2")
                upsert(self.owner, {**record, "content_state": "preview", "embeddings": [[0.0] * 384], "raw_text": "Preview"})
                retained = lookup(self.owner, record[kind + "_id"])
                self.assertEqual([list(vector) for vector in retained["embeddings"]], vectors)
                self.assertEqual(retained["raw_text"], "Complete source body")

    def test_non_downgrade_rule_tweet(self):
        """Acceptance Gate 2: Complete tweet cannot be overwritten by preview, partial, or failed."""
        tweet_id = "tw_downgrade_test"
        url = "https://x.com/user/status/999"

        # 1. Insert complete tweet
        upsert_tweet(
            self.owner,
            {
                "tweet_id": tweet_id,
                "url": url,
                "raw_text": "Original complete full body tweet text.",
                "clean_text": "Original complete full body tweet text.",
                "content_state": "complete",
                "likes": 50,
            },
        )
        row = get_tweet(self.owner, tweet_id)
        self.assertEqual(row["content_state"], "complete")
        self.assertEqual(row["raw_text"], "Original complete full body tweet text.")
        self.assertEqual(row["likes"], 50)

        # 2. Attempt downgrade with preview state
        upsert_tweet(
            self.owner,
            {
                "tweet_id": tweet_id,
                "url": url,
                "raw_text": "Truncated preview...",
                "clean_text": "Truncated preview...",
                "content_state": "preview",
                "likes": 65,  # metrics may update
            },
        )
        row = get_tweet(self.owner, tweet_id)
        # Content state and text must NOT be downgraded
        self.assertEqual(row["content_state"], "complete")
        self.assertEqual(row["raw_text"], "Original complete full body tweet text.")
        self.assertEqual(row["likes"], 65)

        # 3. Attempt downgrade with partial state
        upsert_tweet(
            self.owner,
            {
                "tweet_id": tweet_id,
                "url": url,
                "raw_text": "Partial text",
                "content_state": "partial",
            },
        )
        row = get_tweet(self.owner, tweet_id)
        self.assertEqual(row["content_state"], "complete")
        self.assertEqual(row["raw_text"], "Original complete full body tweet text.")

        # 4. Attempt downgrade with failed/unavailable state
        upsert_tweet(
            self.owner,
            {
                "tweet_id": tweet_id,
                "url": url,
                "raw_text": "Failed text",
                "content_state": "failed",
                "content_error": "Network timeout",
            },
        )
        row = get_tweet(self.owner, tweet_id)
        self.assertEqual(row["content_state"], "complete")
        self.assertEqual(row["raw_text"], "Original complete full body tweet text.")
        self.assertIsNone(row["content_error"])

        # 5. Legitimate complete update DOES update text
        upsert_tweet(
            self.owner,
            {
                "tweet_id": tweet_id,
                "url": url,
                "raw_text": "Updated verified complete tweet text.",
                "clean_text": "Updated verified complete tweet text.",
                "content_state": "complete",
            },
        )
        row = get_tweet(self.owner, tweet_id)
        self.assertEqual(row["content_state"], "complete")
        self.assertEqual(row["raw_text"], "Updated verified complete tweet text.")

    def test_non_downgrade_rule_article(self):
        """Acceptance Gate 2: Complete article cannot be overwritten by preview or partial."""
        article_id = "art_downgrade_test"
        url = "https://x.com/i/article/999"

        # Complete article
        upsert_article(
            self.owner,
            {
                "article_id": article_id,
                "url": url,
                "raw_text": "Full extensive article text.",
                "text": "Full extensive article text.",
                "content_state": "complete",
            },
        )
        # Attempt preview overwrite
        upsert_article(
            self.owner,
            {
                "article_id": article_id,
                "url": url,
                "raw_text": "Preview summary...",
                "text": "Preview summary...",
                "content_state": "preview",
            },
        )
        row = get_article(self.owner, article_id)
        self.assertEqual(row["content_state"], "complete")
        self.assertEqual(row["text"], "Full extensive article text.")

    def test_non_downgrade_rule_transcript(self):
        """Acceptance Gate 2: Complete transcript cannot be overwritten by partial or failed."""
        video_id = "vid_transcript_test"

        upsert_transcript(
            self.owner,
            {
                "video_id": video_id,
                "language": "en",
                "is_generated": False,
                "text": "Full detailed video transcript text with every sentence.",
                "content_state": "complete",
            },
        )

        # Attempt partial overwrite
        upsert_transcript(
            self.owner,
            {
                "video_id": video_id,
                "language": "en",
                "is_generated": False,
                "text": "Partial video transcript snippet",
                "content_state": "partial",
            },
        )
        row = get_transcript(self.owner, video_id, "en", False)
        self.assertEqual(row["content_state"], "complete")
        self.assertEqual(
            row["text"], "Full detailed video transcript text with every sentence."
        )

    def test_transcript_composite_primary_key_and_sha256(self):
        """Verify (video_id, language, is_generated) composite key and sha256 computation."""
        video_id = "vid_multi_track"

        t1 = "Manual human English transcript"
        t2 = "Auto-generated English transcript"
        t3 = "Manual Spanish transcript"

        upsert_transcript(
            self.owner,
            {
                "video_id": video_id,
                "language": "en",
                "is_generated": False,
                "text": t1,
            },
        )
        upsert_transcript(
            self.owner,
            {
                "video_id": video_id,
                "language": "en",
                "is_generated": True,
                "text": t2,
            },
        )
        upsert_transcript(
            self.owner,
            {
                "video_id": video_id,
                "language": "es",
                "is_generated": False,
                "text": t3,
            },
        )

        # Verify all 3 tracks exist independently
        tracks = self.owner.fetchall(
            "SELECT language, is_generated, content_sha256, text FROM transcripts WHERE video_id = ? ORDER BY language, is_generated",
            [video_id],
        )
        self.assertEqual(len(tracks), 3)

        # Verify sha256
        for lang, is_gen, sha, text in tracks:
            expected_sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
            self.assertEqual(sha, expected_sha)

        # Verify get_transcript retrieves specific track
        row_auto_en = get_transcript(self.owner, video_id, "en", True)
        self.assertEqual(row_auto_en["text"], t2)
        row_manual_en = get_transcript(self.owner, video_id, "en", False)
        self.assertEqual(row_manual_en["text"], t1)

    def test_author_alias_management(self):
        """Acceptance Gate 2: Update author aliases without requiring a schema migration or new table."""
        author_id = "auth_aliases_test"
        upsert_author(
            self.owner,
            {
                "author_id": author_id,
                "platform": "x",
                "handle": "@main_handle",
                "name": "Main Name",
                "aliases": [],
            },
        )

        update_author_aliases(self.owner, author_id, ["alias_one", "alias_two", "alias_one"])
        author = get_author(self.owner, author_id)
        self.assertEqual(author["aliases"], ["alias_one", "alias_two"])

    def test_run_lifecycle_and_error_appending(self):
        """Verify run lifecycle management, append_run_error, and list_errors query."""
        run_id = "run_err_test_01"
        create_run(self.owner, run_id=run_id, source="x", trigger="manual")

        active_run = get_active_run(self.owner, "x")
        self.assertIsNotNone(active_run)
        self.assertEqual(active_run["run_id"], run_id)
        self.assertEqual(active_run["status"], "running")

        # Append structured errors
        err1 = {
            "source": "x",
            "stage": "show_more",
            "code": "EXPAND_FAILED",
            "message": "Show more button click timed out",
            "retry_eligible": True,
        }
        err2 = {
            "source": "x",
            "stage": "article",
            "code": "ARTICLE_NOT_FOUND",
            "message": "Article URL returned 404",
            "retry_eligible": False,
        }
        append_run_error(self.owner, run_id, err1)
        append_run_error(self.owner, run_id, err2)

        # Retrieve run and check errors JSON
        run = get_run(self.owner, run_id)
        self.assertEqual(len(run["errors"]), 2)
        self.assertEqual(run["errors"][0]["code"], "EXPAND_FAILED")
        self.assertEqual(run["errors"][1]["code"], "ARTICLE_NOT_FOUND")

        # List errors for this run
        run_errs = list_errors(self.owner, run_id)
        self.assertEqual(len(run_errs), 2)

        # List errors across all runs
        all_errs = list_errors(self.owner)
        self.assertTrue(len(all_errs) >= 2)
        self.assertEqual(all_errs[0]["run_id"], run_id)

        # Update run status
        update_run_status(
            self.owner,
            run_id,
            status="partial",
            stop_reason="Finished with warnings",
            coverage={"checked": 10, "errors": 2},
        )
        updated_run = get_run(self.owner, run_id)
        self.assertEqual(updated_run["status"], "partial")
        self.assertEqual(updated_run["stop_reason"], "Finished with warnings")
        self.assertEqual(updated_run["coverage"]["checked"], 10)

        # Verify active run is now None
        self.assertIsNone(get_active_run(self.owner, "x"))

    def test_list_channels_and_lookup_queries(self):
        """Verify listing channels with enabled_only flag and get_by_url lookups."""
        upsert_channel(
            self.owner,
            {
                "channel_id": "ch_active",
                "name": "Active Channel",
                "rss_url": "https://yt.com/active",
                "enabled": True,
            },
        )
        upsert_channel(
            self.owner,
            {
                "channel_id": "ch_disabled",
                "name": "Disabled Channel",
                "rss_url": "https://yt.com/disabled",
                "enabled": False,
            },
        )

        all_channels = list_channels(self.owner, enabled_only=False)
        self.assertEqual(len(all_channels), 2)

        enabled_channels = list_channels(self.owner, enabled_only=True)
        self.assertEqual(len(enabled_channels), 1)
        self.assertEqual(enabled_channels[0]["channel_id"], "ch_active")

        # Test URL lookups
        upsert_tweet(
            self.owner,
            {
                "tweet_id": "tw_url_test",
                "url": "https://x.com/test/status/8888",
                "raw_text": "URL lookup test",
            },
        )
        self.assertIsNotNone(get_tweet_by_url(self.owner, "https://x.com/test/status/8888"))

        upsert_article(
            self.owner,
            {
                "article_id": "art_url_test",
                "url": "https://x.com/i/article/8888",
                "raw_text": "Article URL test",
            },
        )
        self.assertIsNotNone(get_article_by_url(self.owner, "https://x.com/i/article/8888"))

        upsert_video(
            self.owner,
            {
                "video_id": "vid_url_test",
                "channel_id": "ch_active",
                "url": "https://youtube.com/watch?v=8888",
                "title": "Video URL test",
            },
        )
        self.assertIsNotNone(get_video_by_url(self.owner, "https://youtube.com/watch?v=8888"))


class TestUpsertVideoTerminalStatus(unittest.TestCase):
    """Honest terminal statuses must survive RSS re-discovery (rss.py stamps 'pending').

    The upsert_video CASE preserves both status AND transcript_error for a set
    of terminal statuses, while a real 'complete' result still overwrites.
    See work areas D notes (RECURRING NO_MATCHING_LANGUAGE RE-SELECTION) and
    ObservedFailures OF-197.
    """

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="test_ti_repo_terminal_"))
        self.db_path = self.temp_dir / "test.duckdb"
        self.owner = DatabaseOwner(self.db_path)
        self.owner.init_schema()

    def tearDown(self):
        self.owner.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @staticmethod
    def _video(status, error=None, video_id="vid_terminal"):
        return {
            "video_id": video_id,
            "channel_id": "UC_TERMINAL",
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "title": "Terminal status video",
            "transcript_status": status,
            "transcript_error": error,
        }

    def test_no_matching_language_preserved_with_error_on_rediscovery(self):
        err = "NO_MATCHING_LANGUAGE: none of [en] found"
        upsert_video(self.owner, self._video("no_matching_language", err))
        # Simulate RSS re-discovery: incoming 'pending' must not flip the row.
        row = upsert_video(self.owner, self._video("pending"))
        self.assertEqual(row["transcript_status"], "no_matching_language")
        self.assertEqual(row["transcript_error"], err)

    def test_unavailable_and_captions_disabled_requeue_on_rediscovery(self):
        # Narrow preservation set (counsel re-confirmed 9.4/10, 2026-11-23): only
        # no_matching_language is genuinely terminal. `unavailable` (premiere) must flip
        # back to pending on RSS rediscovery — that is the ONLY path by which a premiere
        # that later becomes a real video is ever fetched (not retry-eligible per
        # youtube_retries.py:11). `captions_disabled` is retry-eligible and also requeues
        # here, matching pre-broad-set behavior. See test_youtube_discovery_failures.py.
        for status, err in [
            ("unavailable", "UNAVAILABLE: premiere not started"),
            ("captions_disabled", "CAPTIONS_DISABLED: owner disabled captions"),
        ]:
            with self.subTest(status=status):
                vid = "vid_" + status
                upsert_video(self.owner, self._video(status, err, video_id=vid))
                row = upsert_video(self.owner, self._video("pending", video_id=vid))
                self.assertEqual(row["transcript_status"], "pending")
                self.assertIsNone(row["transcript_error"])

    def test_complete_overwrites_prior_pending(self):
        upsert_video(self.owner, self._video("pending", "stale pending error"))
        row = upsert_video(self.owner, self._video("complete", None))
        self.assertEqual(row["transcript_status"], "complete")
        self.assertIsNone(row["transcript_error"])

    def test_incoming_complete_overwrites_preserved_terminal_row(self):
        upsert_video(self.owner, self._video("no_matching_language", "NO_MATCHING_LANGUAGE: old"))
        row = upsert_video(self.owner, self._video("complete", None))
        self.assertEqual(row["transcript_status"], "complete")
        self.assertIsNone(row["transcript_error"])

    def test_prior_complete_still_preserved_on_rediscovery(self):
        # Original non-downgrade rule must still hold under the narrowed CASE.
        upsert_video(self.owner, self._video("complete", None))
        row = upsert_video(self.owner, self._video("pending", "new noise"))
        self.assertEqual(row["transcript_status"], "complete")
        self.assertIsNone(row["transcript_error"])

    def test_no_captions_is_not_preserved(self):
        # no_captions is retryable and intentionally NOT in the protected set:
        # re-discovery flips it back to pending (documented minor inconsistency).
        upsert_video(self.owner, self._video("no_captions", "NO_CAPTIONS"))
        row = upsert_video(self.owner, self._video("pending"))
        self.assertEqual(row["transcript_status"], "pending")
        self.assertIsNone(row["transcript_error"])

    def test_direct_requeue_update_still_flips_to_pending(self):
        # Explicit requeue (youtube_retries.py:97/99) and language-change reset
        # (core.py:2798) use direct UPDATE ... SET pending: the upsert CASE must
        # not block them.
        upsert_video(self.owner, self._video("no_matching_language", "NO_MATCHING_LANGUAGE: locked"))
        with self.owner.transaction() as conn:
            conn.execute(
                "UPDATE videos SET transcript_status='pending',transcript_error=NULL,"
                "retry_attempts=0,retry_after=NULL WHERE video_id=?",
                ["vid_terminal"],
            )
        row = get_video(self.owner, "vid_terminal")
        self.assertEqual(row["transcript_status"], "pending")
        self.assertIsNone(row["transcript_error"])


if __name__ == "__main__":
    unittest.main()
