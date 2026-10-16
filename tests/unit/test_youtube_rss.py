"""Unit and integration tests for YouTube RSS Discovery, Channel Resolver, and CRUD.

Tests Gates 13 & 14:
- Gate 13: Canonical resolution, soft removal without data loss, re-add deduplication.
- Gate 14: RSS discovery (Atom parsing, 7-day bootstrap, window gap detection).
"""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from backend.tweet_intelligence import channels, repository, rss, transcripts
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner

SAMPLE_ATOM_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
  <link rel="self" href="http://www.youtube.com/feeds/videos.xml?channel_id=UC_x5XG1OV2P6uZZ5FSM9Ttw"/>
  <id>yt:channel:UC_x5XG1OV2P6uZZ5FSM9Ttw</id>
  <yt:channelId>UC_x5XG1OV2P6uZZ5FSM9Ttw</yt:channelId>
  <title>Google Developers</title>
  <link rel="alternate" href="https://www.youtube.com/channel/UC_x5XG1OV2P6uZZ5FSM9Ttw"/>
  <author>
    <name>Google Developers</name>
    <uri>https://www.youtube.com/channel/UC_x5XG1OV2P6uZZ5FSM9Ttw</uri>
  </author>
  <published>2006-12-19T21:55:00+00:00</published>
  <entry>
    <id>yt:video:vid_001_new</id>
    <yt:videoId>vid_001_new</yt:videoId>
    <yt:channelId>UC_x5XG1OV2P6uZZ5FSM9Ttw</yt:channelId>
    <title>Building Next-Gen AI Applications</title>
    <link rel="alternate" href="https://www.youtube.com/watch?v=vid_001_new"/>
    <author>
      <name>Google Developers</name>
    </author>
    <published>{pub_date_new}</published>
    <updated>{pub_date_new}</updated>
    <media:group>
      <media:title>Building Next-Gen AI Applications</media:title>
      <media:description>Learn how to build AI apps.</media:description>
    </media:group>
  </entry>
  <entry>
    <id>yt:video:vid_002_mid</id>
    <yt:videoId>vid_002_mid</yt:videoId>
    <yt:channelId>UC_x5XG1OV2P6uZZ5FSM9Ttw</yt:channelId>
    <title>Deep Dive into Modern Web APIs</title>
    <link rel="alternate" href="https://www.youtube.com/watch?v=vid_002_mid"/>
    <author>
      <name>Google Developers</name>
    </author>
    <published>{pub_date_mid}</published>
    <updated>{pub_date_mid}</updated>
    <media:group>
      <media:title>Deep Dive into Modern Web APIs</media:title>
      <media:description>Exploring web capabilities.</media:description>
    </media:group>
  </entry>
  <entry>
    <id>yt:video:vid_003_old</id>
    <yt:videoId>vid_003_old</yt:videoId>
    <yt:channelId>UC_x5XG1OV2P6uZZ5FSM9Ttw</yt:channelId>
    <title>Legacy Android Best Practices</title>
    <link rel="alternate" href="https://www.youtube.com/watch?v=vid_003_old"/>
    <author>
      <name>Google Developers</name>
    </author>
    <published>{pub_date_old}</published>
    <updated>{pub_date_old}</updated>
    <media:group>
      <media:title>Legacy Android Best Practices</media:title>
      <media:description>Old Android guidelines.</media:description>
    </media:group>
  </entry>
  <entry>
    <!-- Malformed entry missing videoId and title to test fault isolation -->
    <broken>corrupt payload</broken>
  </entry>
</feed>"""


class TestYouTubeRSSAndChannels(unittest.TestCase):
    def setUp(self):
        # Canonical-ID fallback is deterministic; these unit tests do not probe YouTube.
        self.network_patch = patch('backend.tweet_intelligence.channels.urllib.request.urlopen', side_effect=OSError('fixture offline'))
        self.network_patch.start()
        self.addCleanup(self.network_patch.stop)
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.duckdb")
        self.owner = DatabaseOwner(self.db_path)
        self.owner.init_schema()
        self.db = self.owner

        self.app = create_app(db_owner=self.owner, staging_dir=self.temp_dir)
        self.client = TestClient(self.app)
        self.background_patch = patch("backend.tweet_intelligence.core._run_manual_youtube_pipeline")
        self.background_patch.start()

    def tearDown(self):
        self.background_patch.stop()
        self.owner.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # ------------------------------------------------------------------
    # Channel Resolver Tests (Gate 13)
    # ------------------------------------------------------------------

    def test_resolve_channel_input_canonical_channel_id(self):
        """Resolves direct canonical channel ID."""
        chan_id = "UC_x5XG1OV2P6uZZ5FSM9Ttw"
        res = channels.resolve_channel_input(chan_id)
        self.assertEqual(res["channel_id"], chan_id)
        self.assertEqual(res["rss_url"], f"https://www.youtube.com/feeds/videos.xml?channel_id={chan_id}")
        self.assertEqual(res["canonical_url"], f"https://www.youtube.com/channel/{chan_id}")

    def test_resolve_channel_input_canonical_channel_url(self):
        """Resolves HTTPS canonical channel URL."""
        url = "https://www.youtube.com/channel/UC_x5XG1OV2P6uZZ5FSM9Ttw"
        res = channels.resolve_channel_input(url)
        self.assertEqual(res["channel_id"], "UC_x5XG1OV2P6uZZ5FSM9Ttw")
        self.assertEqual(res["rss_url"], "https://www.youtube.com/feeds/videos.xml?channel_id=UC_x5XG1OV2P6uZZ5FSM9Ttw")

    def test_resolve_channel_input_handle_with_mock_html(self):
        """Resolves bare handle or handle URL via HTML metadata parsing."""
        mock_html = """
        <!DOCTYPE html>
        <html>
        <head>
          <meta itemprop="identifier" content="UCuAXFkgsw1L7xaCfnd5JJOw">
          <meta property="og:title" content="Rick Astley">
          <meta property="og:url" content="https://www.youtube.com/@RickAstleyYT">
          <title>Rick Astley - YouTube</title>
        </head>
        <body></body>
        </html>
        """
        fetcher = lambda url: mock_html

        # Test bare handle
        res_bare = channels.resolve_channel_input("@RickAstleyYT", html_fetcher=fetcher)
        self.assertEqual(res_bare["channel_id"], "UCuAXFkgsw1L7xaCfnd5JJOw")
        self.assertEqual(res_bare["name"], "Rick Astley")
        self.assertEqual(res_bare["handle"], "@RickAstleyYT")
        self.assertEqual(res_bare["rss_url"], "https://www.youtube.com/feeds/videos.xml?channel_id=UCuAXFkgsw1L7xaCfnd5JJOw")

        # Test URL with handle and /videos suffix
        res_url = channels.resolve_channel_input("https://www.youtube.com/@RickAstleyYT/videos", html_fetcher=fetcher)
        self.assertEqual(res_url["channel_id"], "UCuAXFkgsw1L7xaCfnd5JJOw")

    def test_resolve_channel_input_rejects_credentials(self):
        """Rejects URLs with credentials."""
        with self.assertRaises(ValueError) as ctx:
            channels.resolve_channel_input("https://user:pass@www.youtube.com/@handle")
        self.assertIn("credentials", str(ctx.exception).lower())

    def test_resolve_channel_input_rejects_video_links(self):
        """Rejects video links with actionable message: 'Paste a channel link, not a video link'."""
        video_links = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ",
            "https://www.youtube.com/shorts/abcdef12345",
            "https://m.youtube.com/watch?v=12345678901",
        ]
        for vlink in video_links:
            with self.assertRaises(ValueError) as ctx:
                channels.resolve_channel_input(vlink)
            self.assertEqual(str(ctx.exception), "Paste a channel link, not a video link")

    def test_resolve_channel_input_boundary_validation(self):
        """Rejects empty string, whitespace only, or input > 2048 characters."""
        with self.assertRaises(ValueError):
            channels.resolve_channel_input("")
        with self.assertRaises(ValueError):
            channels.resolve_channel_input("   ")
        with self.assertRaises(ValueError):
            channels.resolve_channel_input("https://www.youtube.com/@" + "a" * 2050)

    # ------------------------------------------------------------------
    # Channel CRUD & Soft-Removal (Gate 13)
    # ------------------------------------------------------------------

    def test_channel_crud_and_soft_removal_preserves_data(self):
        """Gate 13: add channel, insert video/transcript, soft-remove, prove zero data loss."""
        chan_id = "UC_test_chan_123456789"
        # 1. Add channel
        added = channels.add_channel(
            self.db,
            channel_id=chan_id,
            name="Test Channel",
            handle="@testchan",
            preferred_languages=["en", "es"],
        )
        self.assertEqual(added["channel_id"], chan_id)
        self.assertEqual(added["status"], "idle")
        self.assertTrue(added["enabled"])

        # Check author entity created
        author = repository.get_author(self.db, f"youtube:{chan_id}")
        self.assertIsNotNone(author)
        self.assertEqual(author["platform"], "youtube")
        self.assertEqual(author["name"], "Test Channel")

        # 2. Add video and transcript under this channel
        vid_id = "v_sample_001"
        repository.upsert_video(
            self.db,
            {
                "video_id": vid_id,
                "channel_id": chan_id,
                "url": f"https://www.youtube.com/watch?v={vid_id}",
                "title": "Sample Video",
                "transcript_status": "complete",
            },
        )
        repository.upsert_transcript(
            self.db,
            {
                "video_id": vid_id,
                "language": "en",
                "is_generated": False,
                "content_sha256": "abcdef123456",
                "text": "Full transcript test text",
            },
        )

        # 3. Soft remove channel (Gate 13)
        removed = channels.soft_remove_channel(self.db, chan_id)
        self.assertFalse(removed["enabled"])
        self.assertEqual(removed["status"], "paused")

        # 4. PROOF: Videos and transcripts MUST NOT be deleted!
        stored_video = repository.get_video(self.db, vid_id)
        self.assertIsNotNone(stored_video, "Video must be retained after channel soft-removal")
        self.assertEqual(stored_video["title"], "Sample Video")

        stored_transcript = repository.get_transcript(self.db, vid_id, language="en", is_generated=False)
        self.assertIsNotNone(stored_transcript, "Transcript must be retained after channel soft-removal")
        self.assertEqual(stored_transcript["text"], "Full transcript test text")

        # 5. Re-add deduplication (Gate 13)
        # Re-adding a soft-removed channel re-enables it without duplicate key error
        re_added = channels.add_channel(
            self.db,
            channel_id=chan_id,
            preferred_languages=["en"],
        )
        self.assertTrue(re_added["enabled"])
        self.assertEqual(re_added["status"], "idle")

        # Retained video and transcript still intact
        self.assertIsNotNone(repository.get_video(self.db, vid_id))
        self.assertIsNotNone(repository.get_transcript(self.db, vid_id, "en", False))

    def test_list_and_update_channels(self):
        """Tests pagination and updates for channels."""
        for i in range(5):
            channels.add_channel(
                self.db,
                channel_id=f"UC_page_{i:02d}",
                name=f"Channel {i:02d}",
                enabled=(i % 2 == 0),
            )

        # Pagination
        p1 = channels.list_channels(self.db, limit=2, offset=0)
        self.assertEqual(len(p1), 2)
        p2 = channels.list_channels(self.db, limit=2, offset=2)
        self.assertEqual(len(p2), 2)
        self.assertNotEqual(p1[0]["channel_id"], p2[0]["channel_id"])

        # Enabled only
        enabled_list = channels.list_channels(self.db, enabled_only=True)
        self.assertTrue(all(c["enabled"] for c in enabled_list))

        # Update channel
        updated = channels.update_channel(
            self.db,
            channel_id="UC_page_00",
            preferred_languages=["fr"],
            status="partial",
        )
        self.assertEqual(updated["status"], "partial")

    # ------------------------------------------------------------------
    # RSS Discovery Tests (Gate 14)
    # ------------------------------------------------------------------

    def test_rss_feed_parsing_and_entry_fault_isolation(self):
        """Gate 14: Atom XML parsing extracts entries and isolates corrupt entries."""
        now = datetime.now(timezone.utc)
        pub_new = (now - timedelta(days=1)).isoformat()
        pub_mid = (now - timedelta(days=4)).isoformat()
        pub_old = (now - timedelta(days=14)).isoformat()

        xml = SAMPLE_ATOM_FEED.format(
            pub_date_new=pub_new,
            pub_date_mid=pub_mid,
            pub_date_old=pub_old,
        )

        parsed = rss.parse_channel_rss(xml)
        self.assertEqual(parsed["channel_id"], "UC_x5XG1OV2P6uZZ5FSM9Ttw")
        self.assertEqual(parsed["total_feed_entries"], 4)
        # Corrupt entry was safely skipped -> 3 entries retained
        self.assertEqual(parsed["retained_entries"], 3)

        entries = parsed["entries"]
        self.assertEqual(entries[0]["video_id"], "vid_001_new")
        self.assertEqual(entries[0]["title"], "Building Next-Gen AI Applications")
        self.assertEqual(entries[0]["description"], "Learn how to build AI apps.")
        self.assertEqual(entries[1]["video_id"], "vid_002_mid")
        self.assertEqual(entries[2]["video_id"], "vid_003_old")

    def test_rss_7_day_bootstrap_for_new_channel(self):
        """Gate 14: Newly added channel filters videos to published within last 7 days."""
        now = datetime.now(timezone.utc)
        pub_new = (now - timedelta(days=2)).isoformat()
        pub_mid = (now - timedelta(days=5)).isoformat()
        pub_old = (now - timedelta(days=20)).isoformat()

        xml = SAMPLE_ATOM_FEED.format(
            pub_date_new=pub_new,
            pub_date_mid=pub_mid,
            pub_date_old=pub_old,
        )

        # Run with is_new_channel = True
        parsed = rss.parse_channel_rss(xml, is_new_channel=True, bootstrap_days=7)
        # vid_003_old (20 days old) must be filtered out; vid_001_new and vid_002_mid retained
        self.assertEqual(parsed["retained_entries"], 2)
        v_ids = [e["video_id"] for e in parsed["entries"]]
        self.assertIn("vid_001_new", v_ids)
        self.assertIn("vid_002_mid", v_ids)
        self.assertNotIn("vid_003_old", v_ids)

    def test_rss_window_gap_detection(self):
        """Gate 14: Detects window gap when oldest feed video > last_checked_at with no overlap."""
        now = datetime.now(timezone.utc)
        pub_new = (now - timedelta(hours=2)).isoformat()
        pub_mid = (now - timedelta(hours=5)).isoformat()
        pub_old = (now - timedelta(hours=10)).isoformat()

        xml = SAMPLE_ATOM_FEED.format(
            pub_date_new=pub_new,
            pub_date_mid=pub_mid,
            pub_date_old=pub_old,
        )

        # Case 1: last_checked_at was 24 hours ago.
        # Oldest video in feed is 10 hours ago. Feed drifted past last_checked_at with NO overlap!
        last_checked_long_ago = now - timedelta(hours=24)
        parsed_gap = rss.parse_channel_rss(xml, last_checked_at=last_checked_long_ago)
        self.assertTrue(parsed_gap["gap_detected"], "Window gap must be detected when feed drifted past last_checked_at")

        # Case 2: last_checked_at was 6 hours ago.
        # Oldest video is 10 hours ago, which is <= last_checked_at (6h ago). Overlap exists!
        last_checked_recent = now - timedelta(hours=6)
        parsed_overlap = rss.parse_channel_rss(xml, last_checked_at=last_checked_recent)
        self.assertFalse(parsed_overlap["gap_detected"], "No gap should be detected when overlap is present")

    # ------------------------------------------------------------------
    # FastAPI HTTP Endpoints
    # ------------------------------------------------------------------

    def test_api_channel_resolve_endpoint(self):
        """Tests POST and GET /v1/channels/resolve."""
        # Success resolution
        resp = self.client.post("/v1/channels/resolve", json={"input": "UC_x5XG1OV2P6uZZ5FSM9Ttw"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"]["channel_id"], "UC_x5XG1OV2P6uZZ5FSM9Ttw")

        # GET query param
        resp_get = self.client.get("/v1/channels/resolve?input_str=UC_x5XG1OV2P6uZZ5FSM9Ttw")
        self.assertEqual(resp_get.status_code, 200)

        # Video link rejection
        resp_vid = self.client.post("/v1/channels/resolve", json={"input": "https://youtu.be/dQw4w9WgXcQ"})
        self.assertEqual(resp_vid.status_code, 400)
        self.assertEqual(resp_vid.json()["error"]["code"], "VIDEO_LINK_REJECTED")

        # Credentials rejection
        resp_cred = self.client.post("/v1/channels/resolve", json={"input": "https://admin:pass@youtube.com/@test"})
        self.assertEqual(resp_cred.status_code, 400)
        self.assertEqual(resp_cred.json()["error"]["code"], "CREDENTIALS_REJECTED")

    def test_api_channels_crud_endpoints(self):
        """Tests POST, GET, PATCH, DELETE /v1/channels."""
        # 1. POST /v1/channels
        resp_create = self.client.post(
            "/v1/channels",
            json={
                "channel_id": "UC_api_channel_1",
                "name": "API Channel",
                "preferred_languages": ["en"],
            },
        )
        self.assertEqual(resp_create.status_code, 201)
        self.assertEqual(resp_create.json()["data"]["channel_id"], "UC_api_channel_1")

        # 2. GET /v1/channels
        resp_list = self.client.get("/v1/channels")
        self.assertEqual(resp_list.status_code, 200)
        self.assertGreaterEqual(len(resp_list.json()["data"]), 1)

        # 3. GET /v1/channels/{channel_id}
        resp_get = self.client.get("/v1/channels/UC_api_channel_1")
        self.assertEqual(resp_get.status_code, 200)
        self.assertEqual(resp_get.json()["data"]["name"], "API Channel")

        # 4. PATCH /v1/channels/{channel_id}
        resp_patch = self.client.patch(
            "/v1/channels/UC_api_channel_1",
            json={"status": "running"},
        )
        self.assertEqual(resp_patch.status_code, 200)
        self.assertEqual(resp_patch.json()["data"]["status"], "running")

        # 5. DELETE /v1/channels/{channel_id} (soft remove)
        resp_del = self.client.delete("/v1/channels/UC_api_channel_1")
        self.assertEqual(resp_del.status_code, 200)
        self.assertFalse(resp_del.json()["data"]["enabled"])
        self.assertEqual(resp_del.json()["data"]["status"], "paused")

    def test_youtube_pipeline_coordinator_and_sync_endpoint(self):
        """Tests coordinator discovers videos from RSS and triggers isolated transcript fetching."""
        import unittest.mock
        chan_id = "UC_pipe_test_01"
        channels.add_channel(
            self.db,
            channel_id=chan_id,
            name="Pipeline Channel",
            preferred_languages=["en"],
        )

        sample_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
          <yt:channelId>{chan_id}</yt:channelId>
          <title>Pipeline Channel</title>
          <entry>
            <yt:videoId>vid_sync_01</yt:videoId>
            <title>Sync Test Video</title>
            <link rel="alternate" href="https://www.youtube.com/watch?v=vid_sync_01"/>
            <published>{datetime.now(timezone.utc).isoformat()}</published>
          </entry>
        </feed>"""

        mock_worker_result = dict(transcripts.build_transcript_payload(
            'vid_sync_01', 'en', False,
            [{'text':'Staged transcript text from subprocess worker','start':0.0,'duration':1.0}],
        ), status='complete')

        with unittest.mock.patch("backend.tweet_intelligence.rss.requests.get") as mock_url:
            mock_resp = unittest.mock.MagicMock(status_code=200,headers={})
            mock_resp.content = sample_xml.encode("utf-8")
            mock_url.return_value = mock_resp
            self.grid_patch = patch("backend.tweet_intelligence.rss.discover_channel_surfaces", return_value={"entries":[{'video_id':'vid_sync_01','content_kind':'regular'}],"gap_detected":False})
            self.grid_patch.start()
            self.addCleanup(self.grid_patch.stop)

            with unittest.mock.patch(
                "backend.tweet_intelligence.youtube_worker.fetch_video_transcript",
                return_value=mock_worker_result,
            ):
                resp = self.client.post("/v1/youtube/sync", json={"channel_ids": [chan_id]})
                self.assertEqual(resp.status_code, 200)
                summary = resp.json()["data"]
                self.assertEqual(summary["channels_synced"], 1)
                self.assertEqual(summary["transcripts_completed"], 1)

        # Verify DuckDB commits
        stored_video = repository.get_video(self.db, "vid_sync_01")
        self.assertIsNotNone(stored_video)
        self.assertEqual(stored_video["transcript_status"], "complete")
        # Adversarial Fix 1: Authentic RSS title must NOT be overwritten with "Video {vid_id}"
        self.assertEqual(stored_video["title"], "Sync Test Video")

        stored_t = repository.get_transcript(self.db, "vid_sync_01", "en", False)
        self.assertIsNotNone(stored_t)
        self.assertEqual(stored_t["text"], "Staged transcript text from subprocess worker")

    def test_youtube_pipeline_channel_scoping_and_gap_logging(self):
        """Tests coordinator scopes pending transcripts to requested channel_ids and logs window gaps."""
        import unittest.mock
        chan_a = "UC_scope_A"
        chan_b = "UC_scope_B"

        channels.add_channel(self.db, channel_id=chan_a, name="Channel A")
        channels.add_channel(self.db, channel_id=chan_b, name="Channel B")

        # Insert pending videos for both channels
        repository.upsert_video(
            self.db,
            {
                "video_id": "vid_scope_a1",
                "content_kind": "regular",
                "channel_id": chan_a,
                "url": "https://youtube.com/watch?v=vid_scope_a1",
                "title": "Video Scope A1",
                "transcript_status": "pending",
            },
        )
        repository.upsert_video(
            self.db,
            {
                "video_id": "vid_scope_b1",
                "content_kind": "regular",
                "channel_id": chan_b,
                "url": "https://youtube.com/watch?v=vid_scope_b1",
                "title": "Video Scope B1",
                "transcript_status": "pending",
            },
        )

        run = repository.create_run(self.db, run_id="run_yt_scope", source="youtube", trigger="manual")

        # Sync only channel A
        with unittest.mock.patch("backend.tweet_intelligence.rss.sync_channel_feed") as mock_feed:
            mock_feed.return_value = {"channel_id": chan_a, "gap_detected": True, "videos": []}
            with unittest.mock.patch(
                "backend.tweet_intelligence.youtube_worker.fetch_video_transcript",
                return_value=dict(transcripts.build_transcript_payload("vid_scope_a1","en",False,[{"text":"Transcript A","start":0.0,"duration":1.0}]),status="complete"),
            ):
                from backend.tweet_intelligence.core import run_youtube_pipeline
                summary = run_youtube_pipeline(self.db, run_id="run_yt_scope", channel_ids=[chan_a])

        # Adversarial Fix 2 & 3:
        # Channel A video was processed to complete, while Channel B video remains pending!
        video_a = repository.get_video(self.db, "vid_scope_a1")
        video_b = repository.get_video(self.db, "vid_scope_b1")
        self.assertEqual(video_a["transcript_status"], "complete")
        self.assertEqual(video_b["transcript_status"], "pending", "Channel B must not be touched when scoping to Channel A")

        # Gaps detected surfaced in summary and recorded in runs.errors
        self.assertIn(chan_a, summary["gaps_detected"])
        run_record = repository.get_run(self.db, "run_yt_scope")
        err_codes = [e["code"] for e in run_record.get("errors", [])]
        self.assertIn("WINDOW_GAP_DETECTED", err_codes)

    def test_transcripts_single_language_filter_endpoint(self):
        """Tests GET /v1/transcripts/{id}?language=es filters specifically by language."""
        vid = "vid_multi_lang"
        repository.upsert_channel(self.db, {"channel_id": "chan_ml", "name": "MultiLang", "rss_url": "https://yt.com"})
        repository.upsert_video(self.db, {"video_id": vid, "channel_id": "chan_ml", "url": f"https://yt.com/{vid}", "title": "MultiLang Vid"})

        repository.upsert_transcript(self.db, {"video_id": vid, "language": "en", "is_generated": False, "content_sha256": "h_en", "text": "English text"})
        repository.upsert_transcript(self.db, {"video_id": vid, "language": "es", "is_generated": False, "content_sha256": "h_es", "text": "Spanish text"})

        # Query with language=es alone
        resp = self.client.get(f"/v1/transcripts/{vid}?language=es")
        self.assertEqual(resp.status_code, 200)
        tracks = resp.json()["data"]
        self.assertEqual(len(tracks), 1)
        self.assertEqual(tracks[0]["language"], "es")
        self.assertEqual(tracks[0]["text"], "Spanish text")


    def test_conditional_feed_preserves_channel_policy_and_304_does_not_erase_archive(self):
        cid='UC_x5XG1OV2P6uZZ5FSM9Ttw';channels.add_channel(self.db,cid)
        response=MagicMock(status_code=200,headers={'ETag':'"source-etag"','Last-Modified':'Mon, 05 Oct 2026 12:00:00 GMT'})
        response.content=f'<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"><yt:channelId>{cid}</yt:channelId></feed>'.encode()
        with patch.object(rss.requests,'get',return_value=response) as request,patch.object(rss,'discover_channel_surfaces') as grid:
            rss.sync_channel_feed(self.db,cid,policy={'include_shorts':False,'include_live':False})
        grid.assert_not_called()
        row=repository.get_channel(self.db,cid)
        self.assertTrue(row['include_shorts']);self.assertTrue(row['include_live']);self.assertEqual(row['rss_etag'],'"source-etag"')
        self.assertEqual(request.call_args.kwargs['timeout'],(5,20));self.assertFalse(request.call_args.kwargs['allow_redirects'])
        repository.upsert_video(self.db,{'video_id':'existing','channel_id':cid,'title':'Retained','url':'https://www.youtube.com/watch?v=existing','transcript_status':'complete'})
        response=MagicMock(status_code=304,headers={})
        with patch.object(rss.requests,'get',return_value=response) as request,patch.object(rss,'discover_channel_surfaces') as grid:
            result=rss.sync_channel_feed(self.db,cid)
        self.assertTrue(result['not_modified']);grid.assert_not_called()
        self.assertEqual(request.call_args.kwargs['headers']['If-None-Match'],'"source-etag"')
        self.assertEqual(repository.get_video(self.db,'existing')['transcript_status'],'complete')

    def test_feed_redirects_cannot_reach_other_hosts_http_credentials_or_unbounded_chains(self):
        for url in ['https://evil.example/feed','http://www.youtube.com/feed','https://user:pass@www.youtube.com/feed','https://www.youtube.com:444/feed']:
            with self.subTest(url=url),patch.object(rss.requests,'get',return_value=MagicMock(status_code=302,headers={'Location':url})) as request:
                with self.assertRaises(ValueError):rss.fetch_channel_feed({'channel_id':'UC_test','rss_url':'http://127.0.0.1/private'})
                self.assertEqual(request.call_count,1)
                self.assertTrue(request.call_args.args[0].startswith('https://www.youtube.com/feeds/videos.xml?'))
        with patch.object(rss.requests,'get',return_value=MagicMock(status_code=302,headers={'Location':'/feeds/videos.xml?channel_id=UC_test'})) as request:
            with self.assertRaises(ValueError):rss.fetch_channel_feed({'channel_id':'UC_test'})
            self.assertEqual(request.call_count,4)

    def test_missing_feed_does_not_cache_a_404_validator(self):
        response=MagicMock(status_code=404,headers={'ETag':'"missing-feed"'})
        with patch.object(rss.requests,'get',return_value=response):
            content,validators,status=rss.fetch_channel_feed({'channel_id':'UC_test'})
        self.assertIsNone(content);self.assertEqual(status,404);self.assertEqual(validators,{})
        response.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
