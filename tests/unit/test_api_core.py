"""Unit tests for Tweet Intelligence loopback HTTP API (core.py).

Tests:
- FastAPI TestClient on /health, /v1/status, /v1/settings, /v1/runs
- 128 KiB body size limit enforcement on /v1/x/batches and /v1/x/content-chunks
- Batch ingestion: complete-envelope validation, natural key upserts, run progress counts
- Outbox failure protocol: rejection on DB failure, no commit acknowledgement
- Durable error structure and errors.log fallback when DB write fails
"""

import base64
import hashlib
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence import channels
from backend.tweet_intelligence.core import (
    MAX_REQUEST_BYTES,
    _configured_max_videos_per_channel,
    _run_manual_youtube_pipeline,
    create_app,
    log_error,
)
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence import repository
from backend.tweet_intelligence.scheduler import SchedulerManager, get_next_scheduled_time


class TestApiCore(unittest.TestCase):
    """Unit tests for core HTTP API."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="test_core_api_")
        self.db_path = Path(self.temp_dir) / "test.duckdb"
        self.config_path = Path(self.temp_dir) / "settings.json"
        self.staging_dir = Path(self.temp_dir) / "staging"
        self.errors_log = Path(self.temp_dir) / "errors.log"
        self.backup_dir = Path(self.temp_dir) / "backups"

        self.db = DatabaseOwner(self.db_path)
        self.db.init_schema()
        self.cfg = ConfigManager(self.config_path)

        self.app = create_app(
            db_owner=self.db,
            config_manager=self.cfg,
            staging_dir=self.staging_dir,
            errors_log_path=self.errors_log,
            backup_dir=self.backup_dir,
        )
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.db.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # ------------------------------------------------------------------
    # Health and Status
    # ------------------------------------------------------------------

    def test_search_rejects_malformed_pagination(self):
        for field in ('limit', 'offset'):
            for value in ('nope', None, [], {}):
                with self.subTest(field=field, value=value):
                    response = self.client.post('/v1/search', json={'query': '', field: value})
                    self.assertEqual(response.status_code, 400)
                    self.assertEqual(response.json()['error']['code'], 'INVALID_PAGINATION')

    def test_health_check(self):
        """GET /health returns 200 and standard success envelope."""
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["data"]["product"], "Tweet Intelligence")
        self.assertEqual(body["data"]["version"], "0.1.0")
        self.assertTrue(body["data"]["ready"])

    def test_status_account_comparison_does_not_invent_detection(self):
        accounts = self.client.get('/v1/status').json()['data']['accounts']
        self.assertIsNone(accounts['detected_x_handle'])
        self.assertIsNone(accounts['is_matched'])
        self.cfg.update_settings({'x': {'expected_account': '@Expected', 'detected_account': '@Actual'}})
        accounts = self.client.get('/v1/status').json()['data']['accounts']
        self.assertFalse(accounts['is_matched'])
        self.cfg.update_settings({'x': {'expected_account': 'ACTUAL'}})
        self.assertTrue(self.client.get('/v1/status').json()['data']['accounts']['is_matched'])

    def test_v1_status(self):
        """GET /v1/status returns storage state, availability, and counts."""
        resp = self.client.get("/v1/status")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["ok"])
        data = body["data"]
        self.assertTrue(data["core_available"])
        self.assertEqual(data["storage_state"], "ok")
        self.assertEqual(data["x_state"], "idle")
        self.assertEqual(data["youtube_state"], "idle")
        self.assertEqual(data["unresolved_error_count"], 0)

    def test_library_thread_search_uses_stored_thread_ids_and_coverage(self):
        now = datetime.now(timezone.utc)
        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, content_state) VALUES (?, ?, ?, ?, ?, ?)",
            ["root-1", "https://x.com/user/status/root-1", "First thread part", "First thread part", now.isoformat(), "complete"],
        )
        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, content_state) VALUES (?, ?, ?, ?, ?, ?)",
            ["standalone-1", "https://x.com/user/status/standalone-1", "Standalone post", "Standalone post", now.isoformat(), "complete"],
        )
        members = [{"tweet_id": "root-1", "ordinal": 0, "author_handle": "user", "text": "First thread part"}]
        self.db.execute(
            "INSERT INTO threads (thread_id, root_tweet_id, members, coverage_state, updated_at) VALUES (?, ?, ?, ?, ?)",
            ["root-1", "root-1", json.dumps(members), "partial", now.isoformat()],
        )

        thread_response = self.client.post("/v1/search", json={"query": "", "kind": "thread"}).json()["data"]
        self.assertEqual(thread_response["total"], 1)
        self.assertEqual([item["id"] for item in thread_response["items"]], ["root-1"])
        self.assertEqual(thread_response["items"][0]["kind"], "thread")
        self.assertEqual(thread_response["items"][0]["capture_status"], "partial")
        self.assertEqual(thread_response["items"][0]["coverage_state"], "partial")
        self.assertEqual(thread_response["items"][0]["thread_nodes"][0]["id"], "root-1")

        tweet_response = self.client.post("/v1/search", json={"query": "", "kind": "tweet"}).json()["data"]
        self.assertEqual({item["id"] for item in tweet_response["items"]}, {"root-1", "standalone-1"})
        self.assertTrue(all(item["kind"] == "tweet" for item in tweet_response["items"]))

        detail = self.client.get("/v1/threads/root-1")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["data"]["thread_id"], "root-1")

    # ------------------------------------------------------------------
    # Settings Management
    # ------------------------------------------------------------------

    def test_settings_get_and_put(self):
        """GET and PUT /v1/settings work atomically."""
        # Get default settings
        resp = self.client.get("/v1/settings")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["data"]["x"]["expected_account"], "@OverTimeBharat")

        # Put updated settings
        update_data = {
            "schedule": {
                "x_time": "10:15",
            },
            "x": {
                "expected_account": "@NewAccount",
            },
        }
        resp = self.client.put("/v1/settings", json=update_data)
        self.assertEqual(resp.status_code, 200)
        updated = resp.json()["data"]
        self.assertEqual(updated["schedule"]["x_time"], "10:15")
        self.assertEqual(updated["x"]["expected_account"], "@NewAccount")

        # Verify persisted
        reloaded = self.cfg.load_settings()
        self.assertEqual(reloaded["schedule"]["x_time"], "10:15")
        self.assertEqual(reloaded["x"]["expected_account"], "@NewAccount")

    def test_settings_schedule_times_reach_independent_due_gates(self):
        """The Settings-shaped schedule fields persist and control both source due checks."""
        update_data = {
            "schedule": {
                "enabled": True,
                "x_time": "11:15",
                "youtube_time": "14:40",
                "time_zone": "UTC",
            }
        }
        response = self.client.put("/v1/settings", json=update_data)
        self.assertEqual(response.status_code, 200)
        for settings in (response.json()["data"], self.client.get("/v1/settings").json()["data"]):
            self.assertEqual(settings["schedule"]["x_time"], "11:15")
            self.assertEqual(settings["schedule"]["youtube_time"], "14:40")
            self.assertEqual(settings["schedule"]["timezone"], "UTC")
            self.assertEqual(settings["schedule"]["time_zone"], "UTC")
            self.assertTrue(settings["schedule"]["automatic_enabled"])

        scheduler_manager = SchedulerManager(db_owner=self.db, config=self.cfg)
        before_x = datetime(2026, 9, 25, 11, 14, tzinfo=timezone.utc)
        at_x = datetime(2026, 9, 25, 11, 15, tzinfo=timezone.utc)
        before_youtube = datetime(2026, 9, 25, 14, 39, tzinfo=timezone.utc)
        at_youtube = datetime(2026, 9, 25, 14, 40, tzinfo=timezone.utc)
        self.assertFalse(scheduler_manager.is_source_due("x", before_x))
        self.assertTrue(scheduler_manager.is_source_due("x", at_x))
        self.assertFalse(scheduler_manager.is_source_due("youtube", before_youtube))
        self.assertTrue(scheduler_manager.is_source_due("youtube", at_youtube))

        # The extension's periodic alarm submits this scheduled-X request; Core
        # rejects it before X's configured time and accepts it at that time.
        with patch("backend.tweet_intelligence.scheduler.get_current_time_in_tz", return_value=before_x):
            not_due = self.client.post("/v1/runs", json={"scope": "x", "trigger": "scheduled"})
        self.assertEqual(not_due.status_code, 409)
        self.assertEqual(not_due.json()["error"]["code"], "SCHEDULE_NOT_DUE")
        with patch("backend.tweet_intelligence.scheduler.get_current_time_in_tz", return_value=at_x):
            due = self.client.post("/v1/runs", json={"scope": "x", "trigger": "scheduled"})
        self.assertEqual(due.status_code, 200)
        self.assertEqual(due.json()["data"]["trigger"], "scheduled")

        # The core's existing next-time helper uses the independently saved YT time.
        next_youtube = get_next_scheduled_time(
            self.cfg.load_settings()["schedule"]["youtube_time"], "UTC", None, before_youtube
        )
        self.assertEqual(next_youtube, datetime(2026, 9, 25, 14, 40, tzinfo=timezone.utc))

    def test_legacy_schedule_fields_map_to_x_and_preserve_youtube_time(self):
        """Old shared-time inputs remain accepted without overwriting YouTube's schedule."""
        legacy_config_path = Path(self.temp_dir) / "legacy-settings.json"
        legacy_config_path.write_text(
            json.dumps({"schedule": {"local_hour": 7, "local_minute": 5, "time_zone": "UTC"}}),
            encoding="utf-8",
        )
        legacy_cfg = ConfigManager(legacy_config_path)
        loaded = legacy_cfg.load_settings()
        self.assertEqual(loaded["schedule"]["x_time"], "07:05")
        self.assertEqual(loaded["schedule"]["youtube_time"], "09:30")
        self.assertEqual(loaded["schedule"]["timezone"], "UTC")

        updated = legacy_cfg.update_settings({"schedule": {"local_hour": 8, "local_minute": 10}})
        self.assertEqual(updated["schedule"]["x_time"], "08:10")
        self.assertEqual(updated["schedule"]["youtube_time"], "09:30")
        youtube_only_update = legacy_cfg.update_settings({"schedule": {"youtube_time": "12:25"}})
        self.assertEqual(youtube_only_update["schedule"]["x_time"], "08:10")
        self.assertEqual(youtube_only_update["schedule"]["youtube_time"], "12:25")

    def test_settings_put_rejects_invalid_schedule_updates_without_persisting(self):
        """Invalid schedule shapes/values are rejected atomically."""
        original_schedule = self.client.get("/v1/settings").json()["data"]["schedule"]
        for invalid_schedule in (
            None,
            {"x_time": ""},
            {"youtube_time": "24:00"},
            {"x_time": "9:05"},
            {"local_minute": 60},
        ):
            with self.subTest(invalid_schedule=invalid_schedule):
                response = self.client.put("/v1/settings", json={"schedule": invalid_schedule})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "INVALID_SCHEDULE")
                persisted_schedule = self.client.get("/v1/settings").json()["data"]["schedule"]
                self.assertEqual(persisted_schedule["x_time"], original_schedule["x_time"])
                self.assertEqual(persisted_schedule["youtube_time"], original_schedule["youtube_time"])
                self.assertEqual(persisted_schedule["timezone"], original_schedule["timezone"])

    def test_settings_ui_handle_update_syncs_x_account_consumer(self):
        """The UI-facing handle field stays aligned with the X account field."""
        update_data = {
            "accounts": {"expected_x_handle": "@SettingsAccount"},
            "x": {"max_posts_per_run": 200},
        }

        put_resp = self.client.put("/v1/settings", json=update_data)
        self.assertEqual(put_resp.status_code, 200)
        put_data = put_resp.json()["data"]
        self.assertEqual(put_data["accounts"]["expected_x_handle"], "@SettingsAccount")
        self.assertEqual(put_data["x"]["expected_account"], "@SettingsAccount")

        get_data = self.client.get("/v1/settings").json()["data"]
        self.assertEqual(get_data["accounts"]["expected_x_handle"], "@SettingsAccount")
        self.assertEqual(get_data["x"]["expected_account"], "@SettingsAccount")

        status_data = self.client.get("/v1/status").json()["data"]
        self.assertEqual(status_data["accounts"]["expected_x_handle"], "@SettingsAccount")

    def test_settings_ui_update_syncs_account_and_channel_aliases(self):
        """A Settings-shaped update keeps legacy aliases aligned with UI values."""
        update_data = {
            "accounts": {
                "background_policy": "warn_only",
                "max_posts_per_run": 223,
            },
            "x": {
                "background_policy": "visible_on_demand",
                "max_posts_per_run": 200,
            },
            "max_posts_per_run": 200,
            "channels": {
                "preferred_languages": ["es", "en"],
                "include_shorts": False,
                "include_live": False,
                "max_videos_per_channel": 47,
            },
            "youtube": {
                "default_languages": ["en"],
                "include_shorts": True,
                "include_live": True,
                "max_videos_per_channel": 50,
            },
            "max_videos_per_channel": 50,
        }

        put_resp = self.client.put("/v1/settings", json=update_data)
        self.assertEqual(put_resp.status_code, 200)
        put_data = put_resp.json()["data"]
        get_data = self.client.get("/v1/settings").json()["data"]

        for settings in (put_data, get_data):
            self.assertEqual(settings["accounts"]["background_policy"], "warn_only")
            self.assertEqual(settings["x"]["background_policy"], "warn_only")
            self.assertEqual(settings["accounts"]["max_posts_per_run"], 223)
            self.assertEqual(settings["x"]["max_posts_per_run"], 223)
            self.assertEqual(settings["max_posts_per_run"], 223)
            self.assertEqual(settings["channels"]["preferred_languages"], ["es", "en"])
            self.assertEqual(settings["youtube"]["default_languages"], ["es", "en"])
            self.assertFalse(settings["channels"]["include_shorts"])
            self.assertFalse(settings["youtube"]["include_shorts"])
            self.assertFalse(settings["channels"]["include_live"])
            self.assertFalse(settings["youtube"]["include_live"])
            self.assertEqual(settings["channels"]["max_videos_per_channel"], 47)
            self.assertEqual(settings["youtube"]["max_videos_per_channel"], 47)
            self.assertEqual(settings["max_videos_per_channel"], 47)

        self.assertEqual(_configured_max_videos_per_channel(self.cfg), 47)

    # ------------------------------------------------------------------
    # Request Size Bound Enforcement (128 KiB)
    # ------------------------------------------------------------------

    def test_request_size_bound_batches_rejected(self):
        """POST /v1/x/batches with body exceeding 128 KiB is rejected with 413 error envelope."""
        oversized_text = "A" * (135 * 1024)  # 135 KiB
        payload = {
            "run_id": "run_test_oversized",
            "records": [
                {
                    "kind": "tweet",
                    "tweet_id": "tweet_1",
                    "url": "https://x.com/user/status/1",
                    "raw_text": oversized_text,
                }
            ],
        }
        body_bytes = json.dumps(payload).encode("utf-8")
        self.assertGreater(len(body_bytes), MAX_REQUEST_BYTES)

        resp = self.client.post(
            "/v1/x/batches",
            content=body_bytes,
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(resp.status_code, 413)
        res_json = resp.json()
        self.assertFalse(res_json["ok"])
        self.assertEqual(res_json["error"]["code"], "PAYLOAD_TOO_LARGE")
        self.assertIn("128 KiB limit", res_json["error"]["message"])

    def test_request_size_bound_chunks_rejected(self):
        """POST /v1/x/content-chunks with body exceeding 128 KiB is rejected with 413."""
        large_bytes = b"X" * (135 * 1024)  # 135 KiB raw
        b64_str = base64.b64encode(large_bytes).decode("ascii")
        payload = {
            "run_id": "run_test_chunk_large",
            "item_key": "art_1",
            "kind": "article",
            "ordinal": 0,
            "final": False,
            "bytes_b64": b64_str,
        }
        body_bytes = json.dumps(payload).encode("utf-8")
        self.assertGreater(len(body_bytes), MAX_REQUEST_BYTES)

        resp = self.client.post(
            "/v1/x/content-chunks",
            content=body_bytes,
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(resp.status_code, 413)
        res_json = resp.json()
        self.assertFalse(res_json["ok"])
        self.assertEqual(res_json["error"]["code"], "PAYLOAD_TOO_LARGE")

    # ------------------------------------------------------------------
    # Batch Ingestion: Validation, Upsert, Run Counts
    # ------------------------------------------------------------------

    def test_batch_ingestion_size_validation(self):
        """POST /v1/x/batches rejects empty or non-array records."""
        # 0 records
        resp = self.client.post(
            "/v1/x/batches",
            json={"run_id": "run_1", "records": []},
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(resp.json()["ok"])
        self.assertEqual(resp.json()["error"]["code"], "INVALID_BATCH_SIZE")

        for records in (None, {}, 'not an array', 26):
            with self.subTest(records=records):
                resp = self.client.post('/v1/x/batches', json={'run_id':'run_1','records':records})
                self.assertEqual(resp.status_code, 400)
                self.assertEqual(resp.json()['error']['code'], 'INVALID_BATCH_SIZE')

    def test_batch_ingestion_and_run_counts(self):
        """POST /v1/x/batches ingests records, updates run counts, and handles idempotent replay."""
        # Create an active run first
        run = repository.create_run(
            self.db,
            run_id="run_batch_test",
            source="x",
            trigger="manual",
            status="running",
        )

        records = [
            {
                "kind": "tweet",
                "tweet_id": "111",
                "url": "https://x.com/user/status/111",
                "author_id": "auth_1",
                "author_handle": "author1",
                "raw_text": "First tweet text",
                "likes": 5,
            },
            {
                "kind": "tweet",
                "tweet_id": "222",
                "url": "https://x.com/user/status/222",
                "author_id": "auth_1",
                "author_handle": "author1",
                "raw_text": "Second tweet text",
                "likes": 12,
            },
            {
                "kind": "article",
                "article_id": "art_10",
                "url": "https://x.com/i/article/10",
                "title": "Article Title",
                "raw_text": "Article body content",
            },
        ]

        resp = self.client.post(
            "/v1/x/batches",
            json={"run_id": "run_batch_test", "records": records},
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["accepted"], 3)
        self.assertEqual(data["saved"], 3)
        self.assertEqual(data["updated"], 0)
        self.assertEqual(data["run_id"], "run_batch_test")

        # Verify DB content
        tw1 = repository.get_tweet(self.db, "111")
        self.assertIsNotNone(tw1)
        self.assertEqual(tw1["raw_text"], "First tweet text")
        self.assertEqual(tw1["author_handle"], "author1")

        art = repository.get_article(self.db, "art_10")
        self.assertIsNotNone(art)
        self.assertEqual(art["title"], "Article Title")

        # Verify run progress counts
        run_updated = repository.get_run(self.db, "run_batch_test")
        counts = run_updated["counts"]
        self.assertEqual(counts["records_processed"], 3)
        self.assertEqual(counts["saved"], 3)

        # Replay the same batch (idempotent outbox replay)
        resp2 = self.client.post(
            "/v1/x/batches",
            json={"run_id": "run_batch_test", "records": records},
        )
        self.assertEqual(resp2.status_code, 200)
        data2 = resp2.json()["data"]
        self.assertEqual(data2["accepted"], 3)
        self.assertTrue(data2["replayed"])
        self.assertEqual(data2["saved"], 3)
        self.assertEqual(data2["updated"], 0)
        self.assertEqual(repository.get_run(self.db, "run_batch_test")["counts"], counts)

    # ------------------------------------------------------------------
    # Outbox & DB Commit Failure Protocol (Gate 6)
    # ------------------------------------------------------------------

    def test_outbox_failure_does_not_acknowledge(self):
        """When DB commit fails, batch returns failure envelope, outbox is NOT acknowledged."""
        # Inject bad DB mock
        class FailingDB:
            def execute(self, *args, **kwargs):
                raise RuntimeError("Disk I/O error on commit")

        failing_app = create_app(
            db_owner=FailingDB(),
            config_manager=self.cfg,
            staging_dir=self.staging_dir,
            errors_log_path=self.errors_log,
        )
        failing_client = TestClient(failing_app)

        records = [
            {
                "kind": "tweet",
                "tweet_id": "999",
                "url": "https://x.com/status/999",
                "raw_text": "fail tweet",
            }
        ]

        resp = failing_client.post(
            "/v1/x/batches",
            json={"run_id": "run_fail_test", "records": records},
        )
        self.assertEqual(resp.status_code, 500)
        body = resp.json()
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "DB_COMMIT_FAILED")
        self.assertTrue(body["error"]["retryable"])
        self.assertIn("outbox", body["error"]["action"].lower())

        # Verify fallback error was written to errors.log
        self.assertTrue(self.errors_log.exists())
        log_content = self.errors_log.read_text(encoding="utf-8")
        self.assertIn("DB_COMMIT_FAILED", log_content)
        self.assertIn("run_fail_test", log_content)

    # ------------------------------------------------------------------
    # Durable Error Structure & Fallback Logging (Gate 7)
    # ------------------------------------------------------------------

    def test_log_error_durable_structure_in_db(self):
        """log_error persists structured error in runs.errors JSON array."""
        run = repository.create_run(
            self.db,
            run_id="run_err_test",
            source="x",
            trigger="manual",
            status="running",
        )

        error_data = {
            "source": "x",
            "code": "RATE_LIMITED",
            "message": "Encountered 429 rate limit from X.",
            "action": "Wait 15 minutes before retrying.",
            "technical_context": "HTTP 429 Too Many Requests",
            "retryable": True,
            "stage": "navigation",
            "item_url": "https://x.com/notifications",
        }

        log_error(self.db, "run_err_test", error_data, errors_log_path=self.errors_log)

        run_after = repository.get_run(self.db, "run_err_test")
        errors = run_after.get("errors")
        self.assertIsInstance(errors, list)
        self.assertEqual(len(errors), 1)
        err = errors[0]
        self.assertEqual(err["code"], "RATE_LIMITED")
        self.assertEqual(err["source"], "x")
        self.assertTrue(err["retryable"])
        self.assertEqual(err["stage"], "navigation")
        self.assertIn("first_seen_at", err)
        self.assertIn("last_seen_at", err)
        self.assertFalse(err["resolved"])

    def test_log_error_fallback_to_errors_log(self):
        """When DB is closed or invalid, log_error writes plain text to data/errors.log."""
        error_data = {
            "source": "x",
            "code": "FATAL_CRASH",
            "message": "Database disconnected unexpectedly.",
            "action": "Check process manager.",
            "technical_context": "ConnectionResetError",
            "retryable": False,
        }

        # Call with db=None
        log_error(None, "run_fallback", error_data, errors_log_path=self.errors_log)

        self.assertTrue(self.errors_log.exists())
        log_text = self.errors_log.read_text(encoding="utf-8")
        self.assertIn("[run_id: run_fallback]", log_text)
        self.assertIn("[source: x]", log_text)
        self.assertIn("[FATAL_CRASH]", log_text)
        self.assertIn("Database disconnected unexpectedly.", log_text)
        self.assertIn("action: Check process manager.", log_text)

    # ------------------------------------------------------------------
    # Runs Lifecycle Endpoints
    # ------------------------------------------------------------------

    def test_runs_lifecycle(self):
        """Test POST /v1/runs, GET /v1/runs/{id}, pause, resume, cancel."""
        self.cfg.update_settings({"schedule": {"x_time": "00:00", "timezone": "UTC"}})
        # Start scheduled run
        resp = self.client.post("/v1/runs", json={"scope": "x", "trigger": "scheduled"})
        self.assertEqual(resp.status_code, 200)
        run_data = resp.json()["data"]
        run_id = run_data["run_id"]
        self.assertEqual(run_data["source"], "x")
        self.assertEqual(run_data["trigger"], "scheduled")
        self.assertEqual(run_data["status"], "running")

        # Check settings recorded automatic date
        settings = self.cfg.load_settings()
        self.assertIsNotNone(settings["x"]["last_automatic_date"])

        duplicate_schedule = self.client.post("/v1/runs", json={"scope": "x", "trigger": "scheduled"})
        self.assertEqual(duplicate_schedule.status_code, 409)
        self.assertEqual(duplicate_schedule.json()["error"]["code"], "SCHEDULE_NOT_DUE")

        # Manual request coalesces with active run
        resp_coalesce = self.client.post("/v1/runs", json={"scope": "x", "trigger": "manual"})
        self.assertEqual(resp_coalesce.status_code, 200)
        self.assertEqual(resp_coalesce.json()["data"]["run_id"], run_id)

        # GET /v1/runs/{run_id}
        resp_get = self.client.get(f"/v1/runs/{run_id}")
        self.assertEqual(resp_get.status_code, 200)
        self.assertEqual(resp_get.json()["data"]["run_id"], run_id)

        # Pause run
        resp_pause = self.client.post(f"/v1/runs/{run_id}/pause")
        self.assertEqual(resp_pause.status_code, 200)
        self.assertEqual(resp_pause.json()["data"]["status"], "paused")

        # Resume run
        resp_resume = self.client.post(f"/v1/runs/{run_id}/resume")
        self.assertEqual(resp_resume.status_code, 200)
        self.assertEqual(resp_resume.json()["data"]["status"], "running")

        # Cancel run
        resp_cancel = self.client.post(f"/v1/runs/{run_id}/cancel")
        self.assertEqual(resp_cancel.status_code, 200)
        self.assertEqual(resp_cancel.json()["data"]["status"], "interrupted")
        self.assertEqual(resp_cancel.json()["data"]["stop_reason"], "user_cancelled")

    def test_manual_youtube_run_executes_pipeline_once_and_persists_summary(self):
        summary = {
            "channels_synced": 2,
            "gaps_detected": [],
            "transcripts_completed": 3,
            "transcripts_failed": 0,
        }
        with patch("backend.tweet_intelligence.core.run_youtube_pipeline", return_value=summary) as pipeline:
            response = self.client.post("/v1/runs", json={"scope": "youtube", "trigger": "manual"})

        self.assertEqual(response.status_code, 200)
        run_id = response.json()["data"]["run_id"]
        pipeline.assert_called_once_with(
            self.db, run_id=run_id, max_videos_per_channel=50, channel_ids=None, video_ids=None,
            config_manager=self.cfg, embedding_engine=self.app.state.embedding_engine,
            staging_dir=self.staging_dir / "youtube", should_stop=self.app.state.shutdown_event.is_set,
        )
        run = repository.get_run(self.db, run_id)
        self.assertEqual(run["status"], "success")
        self.assertIsNotNone(run["finished_at"])
        self.assertEqual(run["counts"], summary)

        partial_summary = {**summary, "transcripts_failed": 1}
        with patch("backend.tweet_intelligence.core.run_youtube_pipeline", return_value=partial_summary):
            partial_response = self.client.post("/v1/runs", json={"scope": "youtube", "trigger": "manual"})
        partial_run = repository.get_run(self.db, partial_response.json()["data"]["run_id"])
        self.assertEqual(partial_run["status"], "partial")
        self.assertEqual(partial_run["counts"], partial_summary)

    def test_coalesced_manual_youtube_request_does_not_schedule_pipeline_again(self):
        existing = repository.create_run(
            self.db,
            run_id="run_manual_youtube_existing",
            source="youtube",
            trigger="manual",
            status="running",
        )
        with patch("backend.tweet_intelligence.core.run_youtube_pipeline") as pipeline:
            response = self.client.post("/v1/runs", json={"scope": "youtube", "trigger": "manual"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["run_id"], existing["run_id"])
        pipeline.assert_not_called()
        self.assertEqual(repository.get_run(self.db, existing["run_id"])["status"], "running")

    def test_manual_youtube_run_failure_is_recorded_and_cancel_is_not_overwritten(self):
        with patch("backend.tweet_intelligence.core.run_youtube_pipeline", side_effect=RuntimeError("worker crashed")):
            response = self.client.post("/v1/runs", json={"scope": "youtube", "trigger": "manual"})
        failed_run = repository.get_run(self.db, response.json()["data"]["run_id"])
        self.assertEqual(failed_run["status"], "failed")
        self.assertEqual(failed_run["errors"][-1]["code"], "YOUTUBE_PIPELINE_FAILED")
        self.assertIn("worker crashed", failed_run["errors"][-1]["message"])
        self.assertEqual(failed_run["counts"], {})

        def cancel_while_running(db, run_id, **kwargs):
            repository.cancel_active_run(db, run_id, datetime.now(timezone.utc))
            return {
                "channels_synced": 1,
                "gaps_detected": [],
                "transcripts_completed": 1,
                "transcripts_failed": 0,
            }

        with patch("backend.tweet_intelligence.core.run_youtube_pipeline", side_effect=cancel_while_running):
            response = self.client.post("/v1/runs", json={"scope": "youtube", "trigger": "manual"})
        cancelled = repository.get_run(self.db, response.json()["data"]["run_id"])
        self.assertEqual(cancelled["status"], "interrupted")
        self.assertEqual(cancelled["stop_reason"], "user_cancelled")

    def test_late_youtube_pipeline_failure_retains_committed_transcript_counts(self):
        channel_id = "UC_late_failure_counts"
        channels.add_channel(self.db, channel_id=channel_id, name="Late Failure")
        for video_id, published_at in (
            ("vid_committed_first", datetime(2026, 1, 2, tzinfo=timezone.utc)),
            ("vid_fails_second", datetime(2026, 1, 1, tzinfo=timezone.utc)),
        ):
            repository.upsert_video(
                self.db,
                {
                    "video_id": video_id,
                    "channel_id": channel_id,
                    "url": f"https://www.youtube.com/watch?v={video_id}",
                    "title": video_id,
                    "published_at": published_at,
                    "transcript_status": "pending",
                },
            )
        run_id = "run_manual_youtube_late_failure"
        repository.create_run(self.db, run_id=run_id, source="youtube", trigger="manual", status="running")
        completed_result = {
            "status": "complete",
            "video_id": "vid_committed_first",
            "content_sha256": hashlib.sha256(b"Committed transcript").hexdigest(),
            "language": "en",
            "is_generated": False,
            "text": "Committed transcript",
            "cues": [{"text": "Committed transcript", "start_ms": 0, "duration_ms": 1000, "end_ms": 1000}],
            "raw_cues": [{"text": "Committed transcript", "start": 0, "duration": 1}],
            "source_cue_count": 1,
            "last_cue_end_ms": 1000,
        }

        with (
            patch("backend.tweet_intelligence.rss.sync_channel_feed", return_value={"channel_id": channel_id, "gap_detected": False}),
            patch(
                "backend.tweet_intelligence.youtube_worker.fetch_video_transcript",
                side_effect=[completed_result, RuntimeError("late worker failure")],
            ),
            patch(
                "backend.tweet_intelligence.search.generate_content_embeddings",
                return_value=([[0.0] * 384], [], "test-model"),
            ),
        ):
            _run_manual_youtube_pipeline(self.db, run_id, config_manager=self.cfg)

        run = repository.get_run(self.db, run_id)
        self.assertEqual(repository.get_transcript(self.db, "vid_committed_first", "en", False)["text"], "Committed transcript")
        self.assertEqual(run["status"], "failed")
        self.assertEqual(run["counts"], {
            "channels_synced": 1,
            "gaps_detected": [],
            "transcripts_completed": 1,
            "transcripts_failed": 0,
        })
        self.assertEqual(run["errors"][-1]["code"], "YOUTUBE_PIPELINE_FAILED")
        self.assertIn("late worker failure", run["errors"][-1]["message"])

    def test_youtube_sync_uses_configured_pending_video_limit_per_channel(self):
        channel_ids = ["UC_video_limit_a", "UC_video_limit_b"]
        expected_video_ids = set()
        for channel_id in channel_ids:
            channels.add_channel(self.db, channel_id=channel_id, name=channel_id)
            for index in range(3):
                video_id = f"{channel_id}_video_{index}"
                repository.upsert_video(
                    self.db,
                    {
                        "video_id": video_id,
                        "channel_id": channel_id,
                        "url": f"https://www.youtube.com/watch?v={video_id}",
                        "title": video_id,
                        "published_at": datetime(2026, 9, 20 + index, tzinfo=timezone.utc),
                        "transcript_status": "pending",
                    },
                )
                if index > 0:
                    expected_video_ids.add(video_id)

        self.cfg.update_settings({"max_videos_per_channel": 2})
        with (
            patch(
                "backend.tweet_intelligence.core.rss.sync_channel_feed",
                side_effect=lambda _db, channel_id: {
                    "channel_id": channel_id,
                    "gap_detected": False,
                },
            ),
            patch(
                "backend.tweet_intelligence.core.youtube_worker.fetch_video_transcript",
                return_value={"status": "no_captions", "error": "No captions available."},
            ) as fetch_transcript,
        ):
            response = self.client.post("/v1/youtube/sync", json={"channel_ids": channel_ids})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["transcripts_failed"], 4)
        fetched_video_ids = {call.args[0] for call in fetch_transcript.call_args_list}
        self.assertEqual(fetched_video_ids, expected_video_ids)
        self.assertEqual(len(fetch_transcript.call_args_list), 4)
        for channel_id in channel_ids:
            oldest_video = repository.get_video(self.db, f"{channel_id}_video_0")
            self.assertEqual(oldest_video["transcript_status"], "pending")

    def test_add_channel_background_pipeline_uses_configured_video_limit(self):
        channel_id = "UC_add_video_limit"
        expected_video_ids = {f"{channel_id}_video_{index}" for index in (1, 2)}
        self.cfg.update_settings({"max_videos_per_channel": 2})

        def seed_channel_feed(_db, synced_channel_id, **kwargs):
            self.assertEqual(synced_channel_id, channel_id)
            for index in range(3):
                video_id = f"{channel_id}_video_{index}"
                repository.upsert_video(
                    self.db,
                    {
                        "video_id": video_id,
                        "channel_id": channel_id,
                        "url": f"https://www.youtube.com/watch?v={video_id}",
                        "title": video_id,
                        "published_at": datetime(2026, 9, 20 + index, tzinfo=timezone.utc),
                        "transcript_status": "pending",
                    },
                )
            return {"channel_id": channel_id, "gap_detected": False}

        with (
            patch(
                "backend.tweet_intelligence.core.rss.sync_channel_feed",
                side_effect=seed_channel_feed,
            ),
            patch(
                "backend.tweet_intelligence.core.youtube_worker.fetch_video_transcript",
                return_value={"status": "no_captions", "error": "No captions available."},
            ) as fetch_transcript,
        ):
            response = self.client.post(
                "/v1/channels",
                json={"channel_id": channel_id, "name": "Add limit test"},
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["data"]["channel_id"], channel_id)
        fetched_video_ids = {call.args[0] for call in fetch_transcript.call_args_list}
        self.assertEqual(fetched_video_ids, expected_video_ids)
        self.assertEqual(len(fetch_transcript.call_args_list), 2)
        oldest_video = repository.get_video(self.db, f"{channel_id}_video_0")
        self.assertEqual(oldest_video["transcript_status"], "pending")

    def test_manual_x_run_finish_completed_persists_counts_and_is_idempotent(self):
        repository.create_run(
            self.db,
            run_id="run_manual_finish_complete",
            source="x",
            trigger="manual",
            status="running",
        )
        payload = {
            "status": "completed",
            "counts": {"records_processed": 12, "saved": 9, "failed": 3},
        }

        first = self.client.post("/v1/runs/run_manual_finish_complete/finish", json=payload)
        self.assertEqual(first.status_code, 200)
        first_data = first.json()["data"]
        self.assertEqual(first_data["status"], "success")
        self.assertIsNotNone(first_data["finished_at"])
        self.assertEqual(first_data["counts"], {"records_processed": 0, "saved": 0, "updated": 0, "failed": 3})
        self.assertIsNone(first_data["stop_reason"])
        self.assertFalse(first_data["idempotent"])

        replay = self.client.post("/v1/runs/run_manual_finish_complete/finish", json=payload)
        self.assertEqual(replay.status_code, 200)
        self.assertTrue(replay.json()["data"]["idempotent"])
        self.assertEqual(
            replay.json()["data"]["finished_at"],
            first_data["finished_at"],
        )

        conflicting = self.client.post(
            "/v1/runs/run_manual_finish_complete/finish",
            json={"status": "failed", "counts": {"saved": 0, "failed": 1}, "error": "late failure"},
        )
        self.assertEqual(conflicting.status_code, 409)
        self.assertEqual(conflicting.json()["error"]["code"], "RUN_ALREADY_FINISHED")

    def test_manual_x_run_finish_failed_persists_error_and_scheduled_x_can_finish(self):
        repository.create_run(
            self.db,
            run_id="run_manual_finish_failed",
            source="x",
            trigger="manual",
            status="running",
        )
        failed_payload = {
            "status": "failed",
            "counts": {"records_processed": 4, "saved": 2, "failed": 2},
            "error": {
                "code": "X_CAPTURE_FAILED",
                "message": "X capture stopped after navigation failed.",
                "action": "Review the browser session and retry.",
                "retryable": True,
            },
        }
        first = self.client.post("/v1/runs/run_manual_finish_failed/finish", json=failed_payload)
        self.assertEqual(first.status_code, 200)
        first_data = first.json()["data"]
        self.assertEqual(first_data["status"], "failed")
        self.assertIsNotNone(first_data["finished_at"])
        self.assertEqual(first_data["counts"], {"records_processed": 0, "saved": 0, "updated": 0, "failed": 2})
        self.assertEqual(first_data["stop_reason"], failed_payload["error"]["message"])
        self.assertEqual(first_data["errors"][0]["code"], "X_CAPTURE_FAILED")
        self.assertFalse(first_data["idempotent"])

        replay = self.client.post("/v1/runs/run_manual_finish_failed/finish", json=failed_payload)
        self.assertEqual(replay.status_code, 200)
        self.assertTrue(replay.json()["data"]["idempotent"])
        self.assertEqual(len(replay.json()["data"]["errors"]), 1)

        invalid_cancel_reason = self.client.post(
            "/v1/runs/run_manual_finish_failed/finish",
            json={"status": "failed", "counts": {"saved": 0, "failed": 1}, "stop_reason": "user_cancelled"},
        )
        self.assertEqual(invalid_cancel_reason.status_code, 400)

        repository.create_run(
            self.db,
            run_id="run_scheduled_finish_allowed",
            source="x",
            trigger="scheduled",
            status="running",
        )
        scheduled_finish = self.client.post(
            "/v1/runs/run_scheduled_finish_allowed/finish",
            json={"status": "completed", "counts": {"saved": 0, "failed": 0}},
        )
        self.assertEqual(scheduled_finish.status_code, 200)
        self.assertEqual(scheduled_finish.json()["data"]["status"], "success")

        repository.create_run(
            self.db,
            run_id="run_scheduled_finish_failed",
            source="x",
            trigger="scheduled",
            status="running",
        )
        scheduled_failure = self.client.post(
            "/v1/runs/run_scheduled_finish_failed/finish",
            json={"status": "failed", "counts": {"saved": 0, "failed": 0}, "error": "Browser tab unavailable."},
        )
        self.assertEqual(scheduled_failure.status_code, 200)
        self.assertEqual(scheduled_failure.json()["data"]["status"], "failed")
        self.assertEqual(scheduled_failure.json()["data"]["errors"][0]["code"], "SCHEDULED_X_RUN_FAILED")

        repository.create_run(
            self.db,
            run_id="run_scheduled_youtube_finish_rejected",
            source="youtube",
            trigger="scheduled",
            status="running",
        )
        unsupported_finish = self.client.post(
            "/v1/runs/run_scheduled_youtube_finish_rejected/finish",
            json={"status": "completed", "counts": {"saved": 0, "failed": 0}},
        )
        self.assertEqual(unsupported_finish.status_code, 409)
        self.assertEqual(unsupported_finish.json()["error"]["code"], "RUN_FINISH_NOT_ALLOWED")

        negative_count = self.client.post(
            "/v1/runs/run_scheduled_finish_allowed/finish",
            json={"status": "completed", "counts": {"saved": -1, "failed": 0}},
        )
        self.assertEqual(negative_count.status_code, 400)

    def test_scheduled_x_start_before_due_creates_no_run_or_consumed_date(self):
        self.cfg.update_settings({
            "schedule": {"x_time": "09:00", "timezone": "UTC", "automatic_enabled": True},
        })
        before_due = datetime(2026, 9, 24, 8, 59, tzinfo=timezone.utc)
        with patch("backend.tweet_intelligence.scheduler.get_current_time_in_tz", return_value=before_due):
            response = self.client.post("/v1/runs", json={"scope": "x", "trigger": "scheduled"})

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "SCHEDULE_NOT_DUE")
        self.assertIsNone(self.cfg.load_settings()["x"]["last_automatic_date"])
        run_count = self.db.execute(
            "SELECT COUNT(*) FROM runs WHERE source = 'x' AND trigger = 'scheduled'"
        ).fetchone()[0]
        self.assertEqual(run_count, 0)

        after_due = datetime(2026, 9, 24, 9, 1, tzinfo=timezone.utc)
        with patch("backend.tweet_intelligence.scheduler.get_current_time_in_tz", return_value=after_due):
            due = self.client.post("/v1/runs", json={"scope": "x", "trigger": "scheduled"})
            duplicate = self.client.post("/v1/runs", json={"scope": "x", "trigger": "scheduled"})

        self.assertEqual(due.status_code, 200)
        self.assertEqual(due.json()["data"]["relevant_date"], "2026-09-24")
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(duplicate.json()["error"]["code"], "SCHEDULE_NOT_DUE")
        run_count = self.db.execute(
            "SELECT COUNT(*) FROM runs WHERE source = 'x' AND trigger = 'scheduled'"
        ).fetchone()[0]
        self.assertEqual(run_count, 1)

    def test_scheduled_x_waits_for_active_manual_run_without_consuming_date(self):
        self.cfg.update_settings({
            "schedule": {"x_time": "09:00", "timezone": "UTC", "automatic_enabled": True},
        })
        after_due = datetime(2026, 9, 24, 9, 1, tzinfo=timezone.utc)
        with patch("backend.tweet_intelligence.scheduler.get_current_time_in_tz", return_value=after_due):
            manual = self.client.post("/v1/runs", json={"scope": "x", "trigger": "manual"})
            manual_run_id = manual.json()["data"]["run_id"]
            before_count = self.db.execute("SELECT COUNT(*) FROM runs WHERE source = 'x'").fetchone()[0]

            deferred = self.client.post("/v1/runs", json={"scope": "x", "trigger": "scheduled"})
            self.assertEqual(deferred.status_code, 409)
            self.assertEqual(deferred.json()["error"]["code"], "SCHEDULED_X_ACTIVE_RUN")
            self.assertIn(manual_run_id, deferred.json()["error"]["message"])
            self.assertEqual(self.db.execute("SELECT COUNT(*) FROM runs WHERE source = 'x'").fetchone()[0], before_count)
            self.assertIsNone(self.cfg.load_settings()["x"]["last_automatic_date"])

            finished = self.client.post(
                f"/v1/runs/{manual_run_id}/finish",
                json={"status": "completed", "counts": {"saved": 0, "failed": 0}},
            )
            self.assertEqual(finished.status_code, 200)

            scheduled = self.client.post("/v1/runs", json={"scope": "x", "trigger": "scheduled"})

        self.assertEqual(scheduled.status_code, 200)
        self.assertEqual(scheduled.json()["data"]["trigger"], "scheduled")
        self.assertEqual(scheduled.json()["data"]["relevant_date"], "2026-09-24")
        self.assertEqual(self.cfg.load_settings()["x"]["last_automatic_date"], "2026-09-24")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM runs WHERE source = 'x'").fetchone()[0], before_count + 1)

    def test_manual_x_run_finish_rolls_back_when_error_append_fails_then_retry_saves_once(self):
        repository.create_run(
            self.db,
            run_id="run_manual_finish_atomic_failure",
            source="x",
            trigger="manual",
            status="running",
        )
        payload = {
            "status": "failed",
            "counts": {"records_processed": 3, "saved": 1, "failed": 2},
            "error": {"code": "X_CAPTURE_FAILED", "message": "Capture failed."},
        }

        with self.assertRaises(TypeError):
            repository.finish_manual_run(
                self.db,
                "run_manual_finish_atomic_failure",
                status="failed",
                finished_at=datetime.now(timezone.utc),
                counts=payload["counts"],
                stop_reason=payload["error"]["message"],
                error={**payload["error"], "unserializable": object()},
            )

        rolled_back = repository.get_run(self.db, "run_manual_finish_atomic_failure")
        self.assertEqual(rolled_back["status"], "running")
        self.assertEqual(rolled_back["counts"], {})
        self.assertEqual(rolled_back["errors"], [])

        retry = self.client.post("/v1/runs/run_manual_finish_atomic_failure/finish", json=payload)
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(retry.json()["data"]["status"], "failed")
        self.assertEqual(retry.json()["data"]["counts"], {"records_processed": 0, "saved": 0, "updated": 0, "failed": 2})
        self.assertEqual(len(retry.json()["data"]["errors"]), 1)

    # ------------------------------------------------------------------
    # Item Retrieval Endpoints
    # ------------------------------------------------------------------

    def test_item_retrieval_endpoints(self):
        """Test GET /v1/tweets/{id}, /v1/articles/{id}, /v1/articles/by-url."""
        # Insert test records
        repository.upsert_tweet(
            self.db,
            {
                "tweet_id": "tweet_retrieval_1",
                "url": "https://x.com/i/status/1",
                "raw_text": "Sample tweet text",
            },
        )
        repository.upsert_article(
            self.db,
            {
                "article_id": "article_retrieval_1",
                "url": "https://x.com/i/article/sample",
                "title": "Article Sample",
                "raw_text": "Full article sample text",
            },
        )

        # Get tweet
        resp_tw = self.client.get("/v1/tweets/tweet_retrieval_1")
        self.assertEqual(resp_tw.status_code, 200)
        self.assertEqual(resp_tw.json()["data"]["tweet_id"], "tweet_retrieval_1")

        # Get article by ID
        resp_art = self.client.get("/v1/articles/article_retrieval_1")
        self.assertEqual(resp_art.status_code, 200)
        self.assertEqual(resp_art.json()["data"]["article_id"], "article_retrieval_1")

        # Get article by URL
        resp_art_url = self.client.get("/v1/articles/by-url?url=https://x.com/i/article/sample")
        self.assertEqual(resp_art_url.status_code, 200)
        self.assertEqual(resp_art_url.json()["data"]["article_id"], "article_retrieval_1")

        # 404 for nonexistent tweet
        resp_404 = self.client.get("/v1/tweets/nonexistent_tweet")
        self.assertEqual(resp_404.status_code, 404)
        self.assertFalse(resp_404.json()["ok"])
        self.assertEqual(resp_404.json()["error"]["code"], "TWEET_NOT_FOUND")

    # ------------------------------------------------------------------
    # Errors & Retry Endpoints
    # ------------------------------------------------------------------

    def test_errors_and_retry_endpoints(self):
        """Test GET /v1/errors pagination and POST /v1/errors/retry."""
        run = repository.create_run(
            self.db,
            run_id="run_err_endpoint",
            source="x",
            trigger="manual",
            status="running",
        )

        err_unresolved = {
            "source": "x",
            "code": "NAVIGATION_FAILED",
            "message": "Selector not found",
            "action": "Retry navigation",
            "resolved": False,
        }
        err_resolved = {
            "source": "x",
            "code": "TEMP_TIMEOUT",
            "message": "Temporary connection timeout",
            "action": "Auto-resolved",
            "resolved": True,
        }
        log_error(self.db, "run_err_endpoint", err_resolved, errors_log_path=self.errors_log)
        log_error(self.db, "run_err_endpoint", err_unresolved, errors_log_path=self.errors_log)

        # Query GET /v1/errors
        resp = self.client.get("/v1/errors?limit=10&offset=0")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["total"], 2)
        self.assertEqual(len(data["items"]), 2)
        # Unresolved must be first
        self.assertFalse(data["items"][0]["resolved"])
        self.assertEqual(data["items"][0]["code"], "NAVIGATION_FAILED")

        # Retry endpoint
        resp_retry = self.client.post(
            "/v1/errors/retry",
            json={"source": "x", "item_url": "https://x.com/retry"},
        )
        self.assertEqual(resp_retry.status_code, 409)
        self.assertEqual(resp_retry.json()["error"]["code"], "X_EXTENSION_REQUIRED")
        self.assertFalse(repository.get_run(self.db, "run_err_endpoint")["errors"][1]["resolved"])

    # ------------------------------------------------------------------
    # Backups Endpoint
    # ------------------------------------------------------------------

    def test_backups_endpoint(self):
        """Test POST /v1/backups creates a verified backup copy."""
        resp = self.client.post("/v1/backups")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertIn("backup_file", data)
        backup_file = Path(data["backup_file"])
        self.assertTrue(backup_file.exists())
        self.assertGreater(backup_file.stat().st_size, 0)

    # ------------------------------------------------------------------
    # Error Resolution on Matching Success (Gate 7)
    # ------------------------------------------------------------------

    def test_error_resolution_on_matching_success(self):
        """When an item that previously failed commits successfully, its error is marked resolved."""
        run = repository.create_run(
            self.db,
            run_id="run_resolve_test",
            source="x",
            trigger="manual",
            status="running",
        )

        item_key = "tweet_failed_then_succeeds"
        item_url = "https://x.com/user/status/777888"

        # 1. Log an error for this tweet
        err_obj = {
            "source": "x",
            "code": "DETAIL_CHECK_FAILED",
            "message": "Failed to fetch tweet detail",
            "action": "Retry detail check",
            "item_id": item_key,
            "item_url": item_url,
            "resolved": False,
        }
        log_error(self.db, "run_resolve_test", err_obj, errors_log_path=self.errors_log)

        # Verify error is unresolved initially
        run_before = repository.get_run(self.db, "run_resolve_test")
        errors = run_before["errors"]
        self.assertEqual(len(errors), 1)
        self.assertFalse(errors[0]["resolved"])

        # 2. Ingest batch containing the resolved tweet
        batch_payload = {
            "run_id": "run_resolve_test",
            "records": [
                {
                    "kind": "tweet",
                    "tweet_id": item_key,
                    "url": item_url,
                    "raw_text": "Successfully captured text on retry",
                }
            ],
        }
        resp = self.client.post("/v1/x/batches", json=batch_payload)
        self.assertEqual(resp.status_code, 200)

        # 3. Verify matching error is now marked resolved in DB
        run_after = repository.get_run(self.db, "run_resolve_test")
        err_after = run_after["errors"][0]
        self.assertTrue(err_after["resolved"])
        self.assertIn("resolved_at", err_after)

    # ------------------------------------------------------------------
    # Manual Coalesce With 'all' Scope
    # ------------------------------------------------------------------

    def test_manual_coalesce_with_active_all_run(self):
        """A manual request for scope='x' coalesces with an active run where source='all'."""
        run_all = repository.create_run(
            self.db,
            run_id="run_all_active",
            source="all",
            trigger="scheduled",
            status="running",
        )

        resp = self.client.post("/v1/runs", json={"scope": "x", "trigger": "manual"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"]["run_id"], "run_all_active")

    # ------------------------------------------------------------------
    # Transcripts Retrieval: All Tracks vs Single Track
    # ------------------------------------------------------------------

    def test_channel_videos_endpoint_attributes_transcript_artifacts_and_paginates(self):
        """Channel video listing is exact-channel, paginated, and omits heavy transcript payloads."""
        repository.upsert_channel(
            self.db,
            {"channel_id": "chan_attribution", "name": "Attribution", "rss_url": "https://youtube.com/rss"},
        )
        repository.upsert_channel(
            self.db,
            {"channel_id": "chan_other", "name": "Other", "rss_url": "https://youtube.com/other-rss"},
        )

        for video_id, channel_id, published_at, title in (
            ("vid_attr_new", "chan_attribution", datetime(2026, 9, 24, tzinfo=timezone.utc), "New"),
            ("vid_attr_old", "chan_attribution", datetime(2026, 9, 23, tzinfo=timezone.utc), "Old"),
            ("vid_other", "chan_other", datetime(2026, 9, 25, tzinfo=timezone.utc), "Other channel"),
        ):
            repository.upsert_video(
                self.db,
                {
                    "video_id": video_id,
                    "channel_id": channel_id,
                    "url": f"https://youtube.com/watch?v={video_id}",
                    "title": title,
                    "published_at": published_at,
                    "transcript_status": "complete" if video_id == "vid_attr_new" else "pending",
                },
            )

        spans = [
            {"chunk_index": 0, "start_char": 0, "end_char": 12, "text": "First chunk."},
            {"chunk_index": 1, "start_char": 13, "end_char": 25, "text": "Second chunk."},
        ]
        cues = [
            {"start_ms": 0, "end_ms": 1000, "text": "First cue."},
            {"start_ms": 1000, "end_ms": 2000, "text": "Second cue."},
        ]
        repository.upsert_transcript(
            self.db,
            {
                "video_id": "vid_attr_new",
                "language": "en",
                "is_generated": False,
                "text": "Full parent transcript text with both chunks.",
                "cues": cues,
                "raw_cues": cues,
                "source_cue_count": 2,
                "last_cue_end_ms": 2000,
                "content_state": "complete",
                "embeddings": [[0.0] * 384, [0.1] * 384],
                "chunk_spans": spans,
                "model_name": "test-model",
            },
        )

        first_page = self.client.get("/v1/channels/chan_attribution/videos?limit=1&offset=0")
        self.assertEqual(first_page.status_code, 200)
        page_data = first_page.json()["data"]
        self.assertEqual(page_data["total"], 2)
        self.assertEqual(page_data["channel_id"], "chan_attribution")
        self.assertEqual(len(page_data["items"]), 1)
        item = page_data["items"][0]
        self.assertEqual(item["video_id"], "vid_attr_new")
        self.assertEqual(item["transcript_status"], "complete")
        self.assertEqual(len(item["transcripts"]), 1)
        track = item["transcripts"][0]
        self.assertEqual(track["language"], "en")
        self.assertEqual(track["content_state"], "complete")
        self.assertTrue(track["has_parent_text"])
        self.assertTrue(track["has_cues"])
        self.assertEqual(track["cue_count"], 2)
        self.assertEqual(track["chunk_count"], 2)
        self.assertEqual(track["embedding_count"], 2)
        self.assertEqual(track["embedding_dimensions"], 384)
        self.assertTrue(track["chunks_match_embeddings"])
        self.assertNotIn("text", track)
        self.assertNotIn("cues", track)
        self.assertNotIn("raw_cues", track)
        self.assertNotIn("chunk_spans", track)
        self.assertNotIn("embeddings", track)

        # Existing per-video detail endpoint still exposes the parent transcript and stored artifacts.
        detail = self.client.get("/v1/transcripts/vid_attr_new")
        self.assertEqual(detail.status_code, 200)
        detail_track = detail.json()["data"][0]
        self.assertEqual(detail_track["text"], "Full parent transcript text with both chunks.")
        self.assertEqual(len(detail_track["cues"]), 2)
        self.assertEqual(len(detail_track["chunk_spans"]), 2)
        self.assertEqual(len(detail_track["embeddings"]), 2)

        second_page = self.client.get("/v1/channels/chan_attribution/videos?limit=1&offset=1")
        self.assertEqual(second_page.status_code, 200)
        second_data = second_page.json()["data"]
        self.assertEqual(second_data["total"], 2)
        self.assertEqual(second_data["items"][0]["video_id"], "vid_attr_old")
        self.assertEqual(second_data["items"][0]["transcripts"], [])

        missing = self.client.get("/v1/channels/chan_missing/videos")
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json()["error"]["code"], "CHANNEL_NOT_FOUND")

    def test_channel_page_preserves_multiple_tracks_across_large_page(self):
        repository.upsert_channel(self.db, {
            'channel_id': 'chan_page', 'name': 'Paged channel', 'rss_url': 'https://youtube.com/rss',
        })
        for index in range(11):
            video_id = f'vid_page_{index:02}'
            repository.upsert_video(self.db, {
                'video_id': video_id, 'channel_id': 'chan_page',
                'url': f'https://youtube.com/watch?v={video_id}', 'title': video_id,
            })
            for language in ('en', 'es'):
                repository.upsert_transcript(self.db, {
                    'video_id': video_id, 'language': language, 'is_generated': language == 'es',
                    'text': 'Complete parent.',
                    'cues': [{'start_ms': 0, 'end_ms': 1000, 'text': 'Complete parent.'}],
                    'chunk_spans': [{'chunk_index': 0, 'start_char': 0, 'end_char': 16, 'text': 'Complete parent.'}],
                    'embeddings': [[0.1] * 384], 'model_name': 'test-model',
                })
        response = self.client.get('/v1/channels/chan_page/videos?limit=100')
        self.assertEqual(response.status_code, 200)
        data = response.json()['data']
        self.assertEqual(data['total'], 11)
        self.assertEqual([item['video_id'] for item in data['items']], [f'vid_page_{i:02}' for i in range(11)])
        for item in data['items']:
            self.assertEqual([t['language'] for t in item['transcripts']], ['en', 'es'])
            for track in item['transcripts']:
                self.assertEqual(track['parent_text_chars'], 16)
                self.assertEqual(track['cue_count'], 1)
                self.assertEqual(track['chunk_count'], 1)
                self.assertEqual(track['embedding_count'], 1)
                self.assertTrue(track['chunks_match_embeddings'])
        empty = self.client.get('/v1/channels/chan_page/videos?limit=100&offset=11').json()['data']
        self.assertEqual(empty['items'], [])
        self.assertEqual(empty['total'], 11)

    def test_transcripts_retrieval_all_and_single_track(self):
        """GET /v1/transcripts/{id} returns all retained tracks by default, or single track with language/is_generated."""
        # Insert channel and video first
        repository.upsert_channel(
            self.db,
            {
                "channel_id": "chan_trans",
                "name": "Channel Transcript",
                "rss_url": "https://youtube.com/rss",
            },
        )
        repository.upsert_video(
            self.db,
            {
                "video_id": "vid_trans_10",
                "channel_id": "chan_trans",
                "url": "https://youtube.com/watch?v=10",
                "title": "Video 10",
            },
        )

        # Insert 2 transcript tracks for same video
        repository.upsert_transcript(
            self.db,
            {
                "video_id": "vid_trans_10",
                "language": "en",
                "is_generated": False,
                "content_sha256": "hash_en_manual",
                "text": "English manual transcript text",
            },
        )
        repository.upsert_transcript(
            self.db,
            {
                "video_id": "vid_trans_10",
                "language": "es",
                "is_generated": True,
                "content_sha256": "hash_es_auto",
                "text": "Spanish auto transcript text",
            },
        )

        # Retrieve all tracks (no query params)
        resp_all = self.client.get("/v1/transcripts/vid_trans_10")
        self.assertEqual(resp_all.status_code, 200)
        tracks = resp_all.json()["data"]
        self.assertIsInstance(tracks, list)
        self.assertEqual(len(tracks), 2)
        languages = [t["language"] for t in tracks]
        self.assertIn("en", languages)
        self.assertIn("es", languages)

        # Retrieve specific single track
        resp_single = self.client.get(
            "/v1/transcripts/vid_trans_10?language=es&is_generated=true"
        )
        self.assertEqual(resp_single.status_code, 200)
        track_es = resp_single.json()["data"]
        self.assertIsInstance(track_es, dict)
        self.assertEqual(track_es["language"], "es")
        self.assertTrue(track_es["is_generated"])
        self.assertEqual(track_es["text"], "Spanish auto transcript text")

    # ------------------------------------------------------------------
    # Malformed JSON Parsing Validation
    # ------------------------------------------------------------------

    def test_malformed_json_in_endpoints_returns_400(self):
        """POST /v1/runs and POST /v1/errors/retry reject malformed JSON with 400 Bad Request."""
        resp1 = self.client.post(
            "/v1/runs",
            content=b"not a valid json {",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(resp1.status_code, 400)
        self.assertEqual(resp1.json()["error"]["code"], "INVALID_JSON")

        resp2 = self.client.post(
            "/v1/errors/retry",
            content=b"not a valid json {",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(resp2.status_code, 400)
        self.assertEqual(resp2.json()["error"]["code"], "INVALID_JSON")


if __name__ == "__main__":
    unittest.main()
