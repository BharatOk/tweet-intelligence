"""Unit tests for Wave 8A: settings mtime cache, event-driven workers, RSS DNS retry, and YT summary resolution."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

import requests

from backend.tweet_intelligence import (
    config as cfg_mod,
    llm,
    llm_queue as Q,
    repository,
    research as R,
    rss,
    scheduler,
)
from backend.tweet_intelligence.db_owner import DatabaseOwner


class Wave8ATests(unittest.TestCase):
    def test_config_manager_caches_by_mtime_and_invalidates_on_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            mgr = cfg_mod.ConfigManager(path)
            mgr.load_settings()

            with patch.object(mgr, "_read_existing", wraps=mgr._read_existing) as spy:
                s1 = mgr.load_settings()
                s2 = mgr.load_settings()
                self.assertEqual(spy.call_count, 0)  # served directly from mtime_ns+size cache
                s1["schedule"]["x_time"] = "01:23"
                self.assertNotEqual(mgr.load_settings()["schedule"]["x_time"], "01:23")

                mgr.update_settings({"schedule": {"x_time": "11:15"}})
                calls_before = spy.call_count
                s3 = mgr.load_settings()
                s4 = mgr.load_settings()
                self.assertEqual(s3["schedule"]["x_time"], "11:15")
                self.assertEqual(s4["schedule"]["x_time"], "11:15")
                # Invalidation forces 1 re-read for s3; s4 is served from refreshed cache
                self.assertEqual(spy.call_count, calls_before + 1)

    def test_queue_worker_wake_interrupts_idle_park(self):
        with tempfile.TemporaryDirectory() as tmp:
            owner = DatabaseOwner(Path(tmp) / "q.duckdb")
            owner.init_schema()
            Q.ensure_columns(owner)
            cfg = cfg_mod.ConfigManager(Path(tmp) / "settings.json")
            cfg.update_settings({"llm": {"enabled": False}})
            step_calls = threading.Event()
            call_count = 0

            worker = Q.QueueWorker(owner, lambda: cfg, tmp, lambda: None)
            orig_step = worker.step

            def counting_step():
                nonlocal call_count
                res = orig_step()
                call_count += 1
                if call_count >= 2:
                    step_calls.set()
                return res

            worker.step = counting_step
            worker.IDLE_WAIT_SECONDS = 60.0
            try:
                worker.start()
                deadline = time.monotonic() + 3.0
                while call_count < 1 and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertGreaterEqual(call_count, 1)
                worker.wake()
                self.assertTrue(step_calls.wait(3.0), "QueueWorker.wake() must wake an idle worker promptly")
            finally:
                worker.stop()
                owner.close()

    def test_scheduler_delays_when_idle_and_polls_fast_when_active(self):
        with tempfile.TemporaryDirectory() as tmp:
            owner = DatabaseOwner(Path(tmp) / "s.duckdb")
            owner.init_schema()
            try:
                cfg = cfg_mod.ConfigManager(Path(tmp) / "settings.json")
                cfg.update_settings({"schedule": {"automatic_enabled": False}})
                mgr = scheduler.SchedulerManager(db_owner=owner, config=cfg)

                # Idle -> long sleep (>30s), active watchdog -> 30s, idle watchdog -> long sleep
                self.assertGreater(mgr._next_schedule_delay(30.0), 30.0)
                self.assertGreater(mgr._next_watchdog_delay(30.0, active_x=False), 30.0)
                self.assertEqual(mgr._next_watchdog_delay(30.0, active_x=True), 30.0)

                repository.create_run(owner, "yt-active", "youtube", "manual", status="running")
                self.assertEqual(mgr._next_schedule_delay(30.0), 30.0)
            finally:
                owner.close()

    def test_rss_fetch_channel_feed_retries_transient_dns_then_succeeds(self):
        ok_resp = Mock(status_code=200, headers={}, content=b"<feed/>")
        calls = 0

        def flaky_get(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls < 3:
                raise requests.exceptions.ConnectionError("[Errno 11001] getaddrinfo failed")
            return ok_resp

        with patch.object(rss, "_TRANSIENT_BACKOFF_SECONDS", (0.0, 0.0)), patch.object(
            rss.requests, "get", side_effect=flaky_get
        ):
            content, _, status = rss.fetch_channel_feed({"channel_id": "UC_test"})
        self.assertEqual(status, 200)
        self.assertEqual(content, b"<feed/>")
        self.assertEqual(calls, 3)

    def test_resolve_completed_youtube_run_errors_only_when_no_unresolved_children(self):
        with tempfile.TemporaryDirectory() as tmp:
            owner = DatabaseOwner(Path(tmp) / "r.duckdb")
            owner.init_schema()
            try:
                repository.create_run(owner, "yt-clean", "youtube", "manual", status="partial")
                repository.append_run_error(owner, "yt-clean", {"source": "youtube", "code": "RSS_SYNC_FAILED", "item_id": "UC1", "resolved": True})
                repository.append_run_error(owner, "yt-clean", {"source": "youtube", "code": "YOUTUBE_SYNC_ERRORS", "message": "sync errors", "resolved": False})

                repository.create_run(owner, "yt-dirty", "youtube", "manual", status="partial")
                repository.append_run_error(owner, "yt-dirty", {"source": "youtube", "code": "RSS_SYNC_FAILED", "item_id": "UC2", "resolved": False})
                repository.append_run_error(owner, "yt-dirty", {"source": "youtube", "code": "YOUTUBE_SYNC_ERRORS", "message": "sync errors", "resolved": False})

                resolved = repository.resolve_completed_youtube_run_errors(owner)
                self.assertEqual(resolved, 1)
                clean_errs = repository.list_errors(owner, "yt-clean")
                dirty_errs = repository.list_errors(owner, "yt-dirty")
                self.assertTrue(all(e.get("resolved") for e in clean_errs))
                self.assertFalse(all(e.get("resolved") for e in dirty_errs))
            finally:
                owner.close()

    def test_archive_status_excludes_empty_text_rows_from_missing_embeddings(self):
        with tempfile.TemporaryDirectory() as tmp:
            owner = DatabaseOwner(Path(tmp) / "arch.duckdb")
            owner.init_schema()
            try:
                owner.execute(
                    "INSERT INTO tweets (tweet_id, url, author_handle, raw_text, clean_text, collected_at, content_state, model_name) "
                    "VALUES ('t_empty', 'https://x.com/a/1', '@a', '', '', NOW(), 'complete', NULL)"
                )
                out = R.archive_status(owner)
                self.assertIn("tweets: complete=1 | without embeddings: 0", out)
            finally:
                owner.close()


if __name__ == "__main__":
    unittest.main()
