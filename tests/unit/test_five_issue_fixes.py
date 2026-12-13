"""Regression tests for the 5 verified MCP ledger fixes."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from youtube_transcript_api import VideoUnplayable

from backend.tweet_intelligence import (
    core,
    llm,
    llm_queue as Q,
    opencode_cli_adapter as adapter,
    repository,
    youtube_worker,
)
from backend.tweet_intelligence.db_owner import DatabaseOwner


class SchemaAndAdapterTests(unittest.TestCase):
    def test_parse_detailed_batch_wraps_single_valid_object(self):
        raw = json.dumps({
            "id": "tweet:123",
            "description": "Use custom tracking domains with warm DNS records before ramping volume.",
            "topics": ["deliverability"],
            "tools": ["Smartlead"],
        })
        got = llm.parse_detailed_batch(raw, ["tweet:123"])
        self.assertEqual(list(got), ["tweet:123"])
        self.assertIn("tracking domains", got["tweet:123"]["description"])
        self.assertEqual(got["tweet:123"]["facets"]["tools"], ["Smartlead"])

    def test_parse_detailed_batch_rejects_input_echo_object(self):
        raw = json.dumps({
            "id": "tweet:123",
            "kind": "X post",
            "title": "",
            "content": "Raw tweet text that must never become an AI description.",
        })
        with self.assertRaises(llm.LLMError) as ctx:
            llm.parse_detailed_batch(raw, ["tweet:123"])
        self.assertIn("no valid descriptions", str(ctx.exception))

    def test_parse_detailed_batch_single_item_without_id_or_with_tweet_id_alias(self):
        got1 = llm.parse_detailed_batch(json.dumps({"description": "Exact tactics.", "tools": ["Clay"]}), ["tweet:42"])
        self.assertEqual(got1["tweet:42"]["description"], "Exact tactics.")
        got2 = llm.parse_detailed_batch(json.dumps({"results": [{"tweet_id": "42", "description": "Alias match."}]}), ["tweet:42"])
        self.assertEqual(got2["tweet:42"]["description"], "Alias match.")

    def test_parse_topics_accepts_boxes_alias_chunks_and_single_dict(self):
        boxes = llm.parse_topics(json.dumps({"boxes": [{"description": "Cold email setup.", "chunks": ["0", 1]}]}), 2)
        self.assertEqual(boxes[0]["chunks"], [0, 1])
        single = llm.parse_topics(json.dumps({"description": "Single box.", "chunk_ids": [0]}), 1)
        self.assertEqual(single[0]["chunks"], [0])

    def test_call_agy_extracts_retry_after_ms(self):
        env = {
            "status": "ERROR",
            "error": 'rc=1: Free usage limit reached. (status=429, retryAfterMs=18938000, body={"type":"error"})',
        }
        proc = MagicMock(returncode=1, stdout=json.dumps(env) + "\n", stderr="")
        with patch("subprocess.run", return_value=proc):
            with self.assertRaises(llm.LLMError) as ctx:
                llm._call_agy({"agy_bin": "agy", "model": "opencode/iceman-free"}, "hi")
        self.assertEqual(ctx.exception.status, 429)
        self.assertAlmostEqual(ctx.exception.retry_after, 18938.0, places=2)

    def test_adapter_clean_prefers_layer_schema_over_quoted_input_echo(self):
        prompt = llm.fill(llm.DETAILED_BATCH_PROMPT, {"items": '{"id":"tweet:1","kind":"X post","title":"","content":"hi"}'})
        model_text = (
            'Processing {"id": "tweet:1", "kind": "X post", "title": "", "content": "hi"}\n'
            '{"results": [{"id": "tweet:1", "description": "Real AI description."}]}'
        )
        cleaned = adapter._clean(model_text, prompt)
        self.assertEqual(json.loads(cleaned)["results"][0]["description"], "Real AI description.")

    def test_adapter_does_not_retry_on_429_free_usage_limit(self):
        err_event = json.dumps({"type": "error", "error": {"message": "Free usage limit reached", "status": 429, "retryAfterMs": 5000}})
        proc = MagicMock(returncode=1, stdout=err_event + "\n", stderr="")
        with patch("subprocess.run", return_value=proc) as run_mock, patch("sys.argv", ["adapter", "--model", "opencode/iceman-free"]):
            with patch("sys.stdin", new=MagicMock(read=lambda: "Say ok.")):
                with self.assertRaises(SystemExit) as exit_ctx:
                    adapter.main()
        self.assertEqual(exit_ctx.exception.code, 1)
        self.assertEqual(run_mock.call_count, 1)


class LedgerReconciliationTests(unittest.TestCase):
    def setUp(self):
        Q._ENSURED.clear()
        Q.clear_provider_gate()
        self.db = DatabaseOwner(":memory:")
        self.db.init_schema()
        Q.ensure_columns(self.db)
        self.cfg = {**llm.DEFAULT_LLM_SETTINGS, "enabled": True, "api_key": "K", "box_min_minutes": 13}

    def tearDown(self):
        self.db.close()

    def test_reconcile_llm_errors_resolves_drained_buckets(self):
        repository.record_error(self.db, {
            "source": "llm", "code": "LLM_SHORT_TWEET_FAILED", "message": "429", "item_id": "3 posts", "stage": "short_tweet",
        }, facet="llm")
        repository.record_error(self.db, {
            "source": "llm", "code": "LLM_DETAILED_BATCH_FAILED", "message": "schema", "item_id": "2 items", "stage": "detailed_batch",
        }, facet="llm")
        repository.record_error(self.db, {
            "source": "llm", "code": "LLM_TOPIC_BOXES_FAILED", "message": "timeout", "item_id": "youtube:vid1:en:True", "stage": "topic_boxes",
        }, facet="llm")

        resolved = Q.reconcile_llm_errors(self.db, self.cfg)
        self.assertEqual(resolved, 3)
        errs = repository.list_errors(self.db, run_id="system:llm")
        self.assertTrue(all(e.get("resolved") for e in errs))

    def test_backfill_resolves_embedding_failed_for_already_indexed_transcripts(self):
        from backend.tweet_intelligence import indexing, transcripts
        repository.create_run(self.db, "yt_run", "youtube", "scheduled")
        repository.append_run_error(self.db, "yt_run", {
            "source": "youtube", "stage": "embedding", "code": "EMBEDDING_FAILED",
            "item_id": "vid_indexed", "item_kind": "video", "resolved": False,
        })
        payload = transcripts.build_transcript_payload("vid_indexed", "en", True, [{"text": "Saved text", "start": 0, "duration": 1}])
        repository.upsert_transcript(self.db, {
            **payload,
            "embeddings": [[1.0] + [0.0] * 383],
            "chunk_spans": [{"text": "Saved text", "start_char": 0, "end_char": 10}],
            "model_name": "all-MiniLM-L6-v2",
        }, embed_if_missing=False)
        res = indexing.backfill_embeddings(self.db, engine=MagicMock(model_name="all-MiniLM-L6-v2"))
        self.assertEqual(res["remaining"]["transcripts"], 0)
        self.assertTrue(repository.get_run(self.db, "yt_run")["errors"][0]["resolved"])


class UpcomingLivestreamTests(unittest.TestCase):
    def test_youtube_worker_maps_upcoming_live_event_to_pending(self):
        with tempfile.TemporaryDirectory() as folder:
            out_path = os.path.join(folder, "live.json")
            with patch("backend.tweet_intelligence.youtube_worker.YouTubeTranscriptApi") as api:
                api.return_value.fetch.side_effect = VideoUnplayable(
                    "bOXXksb_5_Q",
                    "This live event will begin in a few moments.",
                    [],
                )
                youtube_worker.run_worker("bOXXksb_5_Q", ["en"], out_path)
            data = json.loads(open(out_path, encoding="utf-8").read())
            self.assertEqual(data["status"], "pending")
            self.assertEqual(data["error_code"], "LIVE_EVENT_PENDING")

    def test_pipeline_sets_24h_backoff_without_logging_error_and_skips_early_sync(self):
        db = DatabaseOwner(":memory:")
        db.init_schema()
        try:
            repository.upsert_channel(db, {
                "channel_id": "UC1",
                "name": "Chan",
                "rss_url": "https://www.youtube.com/feeds/videos.xml?channel_id=UC1",
                "enabled": True,
            })
            repository.upsert_video(db, {
                "video_id": "bOXXksb_5_Q",
                "channel_id": "UC1",
                "url": "https://www.youtube.com/watch?v=bOXXksb_5_Q",
                "title": "Upcoming Stream",
                "content_kind": "regular",
                "transcript_status": "unavailable",
            })
            repository.create_run(db, "old_run", "youtube", "scheduled")
            repository.append_run_error(db, "old_run", {
                "source": "youtube", "code": "UNAVAILABLE", "item_id": "bOXXksb_5_Q", "resolved": False,
            })
            # Re-arm pending for a retry
            db.execute("UPDATE videos SET transcript_status='pending' WHERE video_id='bOXXksb_5_Q'")

            repository.create_run(db, "run_1", "youtube", "scheduled")
            pending_reply = {
                "video_id": "bOXXksb_5_Q",
                "status": "pending",
                "error_code": "LIVE_EVENT_PENDING",
                "error": "This live event will begin in a few moments.",
            }
            with patch.object(core.rss, "sync_channel_feed", return_value={"channel_id": "UC1", "gap_detected": False}), \
                 patch.object(core.youtube_worker, "fetch_video_transcript", return_value=pending_reply) as fetch_mock:
                res = core.run_youtube_pipeline(db, run_id="run_1")
            self.assertEqual(fetch_mock.call_count, 1)
            self.assertEqual(res["transcripts_failed"], 0)
            self.assertEqual(repository.get_run(db, "run_1")["errors"], [])
            self.assertTrue(repository.get_run(db, "old_run")["errors"][0]["resolved"])
            vid = repository.get_video(db, "bOXXksb_5_Q")
            self.assertEqual(vid["transcript_status"], "pending")
            self.assertTrue((vid["transcript_error"] or "").startswith("LIVE_EVENT_PENDING:"))
            self.assertIsNotNone(vid["retry_after"])
            retry_after = vid["retry_after"]
            if retry_after.tzinfo is None:
                retry_after = retry_after.replace(tzinfo=timezone.utc)
            self.assertGreater(retry_after, datetime.now(timezone.utc) + timedelta(hours=23))

            # Second sync before 24h backoff expires skips fetching bOXXksb_5_Q
            with patch.object(core.rss, "sync_channel_feed", return_value={"channel_id": "UC1", "gap_detected": False}), \
                 patch.object(core.youtube_worker, "fetch_video_transcript") as fetch_mock2:
                core.run_youtube_pipeline(db, run_id="run_1")
            fetch_mock2.assert_not_called()
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
