"""Unit tests for diagnostics collection and sanitized export.

Verifies Gate 19:
- Comprehensive diagnostic report (environment, disk, port 3010, DuckDB tables, active runs, errors, outbox).
- Robust sanitization of cookies, auth headers, Bearer tokens, and secrets.
- Export of diagnostics report to local JSON file.
- FastAPI endpoints: GET /v1/diagnostics and POST /v1/diagnostics/export.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner, EXPECTED_TABLES
from backend.tweet_intelligence.diagnostics import (
    collect_diagnostic_report,
    export_diagnostics,
    sanitize_value,
)


class TestDiagnostics(unittest.TestCase):
    """Test suite for diagnostics reporting and sanitized export."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="test_diag_")
        self.temp_path = Path(self.temp_dir)
        self.db_path = self.temp_path / "tweet_intelligence.duckdb"
        self.errors_log = self.temp_path / "errors.log"
        self.staging_dir = self.temp_path / "staging"
        self.staging_dir.mkdir(parents=True, exist_ok=True)

        self.db = DatabaseOwner(self.db_path)
        self.db.init_schema()

    def tearDown(self):
        if hasattr(self, "db") and self.db is not None:
            self.db.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_active_pauses_require_current_collector_pause_protocol(self):
        now = datetime.now(timezone.utc)
        for run_id, coverage in [('legacy', '{}'), ('held', '{"collector_pause":{"since":"2026-10-10T00:00:00Z"}}')]:
            self.db.execute('INSERT INTO runs (run_id,source,trigger,relevant_date,status,started_at,coverage) VALUES (?,?,?,?,?,?,?)',
                            [run_id,'x','manual',now.date(),'paused',now,coverage])
        report=collect_diagnostic_report(db_owner=self.db,data_dir=self.temp_path,errors_log_path=self.errors_log,staging_dir=self.staging_dir)
        self.assertEqual([r['run_id'] for r in report['active_runs']], ['held'])
        self.assertEqual(self.db.execute("SELECT status FROM runs WHERE run_id='legacy'").fetchone()[0], 'paused')

    def test_latest_attempt_reports_failed_channel_job_after_terminalization(self):
        from datetime import timedelta
        now=datetime.now(timezone.utc)
        for run_id,source,state,started in [('old','youtube','success',now-timedelta(hours=1)),('channel_add','youtube','failed',now),('x_latest','x','success',now)]:
            self.db.execute('INSERT INTO runs (run_id,source,trigger,relevant_date,status,started_at,finished_at) VALUES (?,?,?,?,?,?,?)',
                            [run_id,source,'manual',now.date(),state,started,now])
        report=collect_diagnostic_report(db_owner=self.db,data_dir=self.temp_path,errors_log_path=self.errors_log,staging_dir=self.staging_dir)
        self.assertEqual({row['run_id'] for row in report['latest_runs']},{'channel_add','x_latest'})
        self.assertEqual(next(row for row in report['latest_runs'] if row['source']=='youtube')['status'],'failed')
        self.assertEqual(report['active_runs'],[])
        self.assertTrue(export_diagnostics(report,self.temp_path).is_file())

    def test_backup_receipt_only_reports_retained_matching_file(self):
        folder=self.temp_path/'backups';backup=self.db.backup(folder)
        def report():return collect_diagnostic_report(self.db,data_dir=self.temp_path,backup_dir=folder)['backup']
        self.assertEqual(report()['path'],str(backup))
        self.assertIsNotNone(report()['last_verified_at'])
        backup.unlink()
        self.assertIsNone(report()['last_verified_at'])

    def test_backup_failure_returns_actionable_error_instead_of_missing_exception_type(self):
        from unittest.mock import patch
        from backend.tweet_intelligence.maintenance import InsufficientDiskSpaceError
        app=create_app(db_owner=self.db,config_manager=ConfigManager(self.temp_path/'settings.json'),backup_dir=self.temp_path/'backups')
        with patch('backend.tweet_intelligence.core.maintenance.run_daily_backup',side_effect=InsufficientDiskSpaceError('Not enough disk space')):
            response=TestClient(app).post('/v1/backups')
        self.assertEqual(response.status_code,500)
        self.assertEqual(response.json()['error']['code'],'BACKUP_FAILED')
        self.assertTrue(response.json()['error']['retryable'])

    def test_collect_diagnostic_report_structure(self):
        """Diagnostic report contains all required sections and 8 DuckDB tables."""
        # Insert a sample active run and an error into runs
        now = datetime.now(timezone.utc)
        self.db.execute(
            "INSERT INTO runs (run_id, source, trigger, relevant_date, status, started_at, errors) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                "diag_run_1",
                "x",
                "manual",
                now.date(),
                "running",
                now,
                json.dumps([{"code": "RATE_LIMIT", "message": "Rate limited on X"}]),
            ],
        )

        # Write emergency errors.log line
        self.errors_log.write_text("2026-09-18T00:00:00Z - [EMERGENCY] Storage failure\n", encoding="utf-8")

        # Create a staged batch in staging dir
        (self.staging_dir / "batch_1.json").write_text("{}", encoding="utf-8")

        report = collect_diagnostic_report(
            db_owner=self.db,
            data_dir=self.temp_path,
            errors_log_path=self.errors_log,
            staging_dir=self.staging_dir,
        )

        self.assertIn("timestamp", report)
        self.assertIn("environment", report)
        self.assertIn("disk_space", report)
        self.assertIn("port_3010", report)
        self.assertIn("duckdb_tables", report)
        self.assertIn("active_runs", report)
        self.assertIn("recent_errors", report)
        self.assertIn("outbox", report)

        # Check all 8 tables are present
        for tbl in EXPECTED_TABLES:
            self.assertIn(tbl, report["duckdb_tables"])

        # Check active runs
        active_runs = report["active_runs"]
        self.assertEqual(len(active_runs), 1)
        self.assertEqual(active_runs[0]["run_id"], "diag_run_1")

        # Check recent errors
        recent_errs = report["recent_errors"]
        self.assertEqual(len(recent_errs["from_runs"]), 1)
        self.assertTrue(len(recent_errs["from_errors_log"]) > 0)

        # Check outbox size
        self.assertEqual(report["outbox"]["pending_batches_count"], 1)

    def test_sanitize_value_redacts_tokens_and_cookies(self):
        """Sanitization redacts Bearer tokens, cookies, and sensitive keys."""
        dirty_payload = {
            "header": "Bearer secret_bearer_token_12345",
            "raw_text": "auth_token=super_secret_auth; ct0=csrf_token_xyz; other=ok",
            "api_key": "my-secret-key-abcdef",
            "password": "my-password",
            "safe_field": "This is harmless data",
            "nested": {
                "user_token": "token_val_999",
                "normal": "hello",
            },
            "items": [
                "Bearer sensitive_in_list_999",
                {"session_secret": "xyz"},
            ],
        }

        clean = sanitize_value(dirty_payload)

        self.assertEqual(clean["header"], "Bearer [REDACTED]")
        self.assertIn("auth_token=[REDACTED]", clean["raw_text"])
        self.assertIn("ct0=[REDACTED]", clean["raw_text"])
        self.assertEqual(clean["api_key"], "[REDACTED]")
        self.assertEqual(clean["password"], "[REDACTED]")
        self.assertEqual(clean["safe_field"], "This is harmless data")
        self.assertEqual(clean["nested"]["user_token"], "[REDACTED]")
        self.assertEqual(clean["nested"]["normal"], "hello")
        self.assertEqual(clean["items"][0], "Bearer [REDACTED]")
        self.assertEqual(clean["items"][1]["session_secret"], "[REDACTED]")

    def test_export_diagnostics_writes_clean_json(self):
        """export_diagnostics creates sanitized JSON file on disk."""
        report = {
            "environment": {"system": "Windows"},
            "secret_token": "should-be-redacted",
        }

        export_file = export_diagnostics(report, export_dir=self.temp_path)

        self.assertTrue(export_file.is_file())
        self.assertTrue(export_file.name.startswith("diagnostics_export_"))
        self.assertTrue(export_file.name.endswith(".json"))

        content = json.loads(export_file.read_text(encoding="utf-8"))
        self.assertEqual(content["secret_token"], "[REDACTED]")
        self.assertEqual(content["environment"]["system"], "Windows")

    def test_core_api_diagnostics_endpoints(self):
        """FastAPI GET /v1/diagnostics and POST /v1/diagnostics/export endpoints work cleanly."""
        settings_path = self.temp_path / "settings.json"
        config = ConfigManager(settings_path)

        app = create_app(
            db_owner=self.db,
            config_manager=config,
            staging_dir=self.staging_dir,
            errors_log_path=self.errors_log,
            backup_dir=self.temp_path / "backups",
        )
        client = TestClient(app)

        # 1. GET /v1/diagnostics
        get_res = client.get("/v1/diagnostics")
        self.assertEqual(get_res.status_code, 200)
        get_data = get_res.json()
        self.assertTrue(get_data["ok"])
        self.assertIn("duckdb_tables", get_data["data"])
        self.assertIn("environment", get_data["data"])

        # 2. POST /v1/diagnostics/export
        post_res = client.post("/v1/diagnostics/export")
        self.assertEqual(post_res.status_code, 200)
        post_data = post_res.json()
        self.assertTrue(post_data["ok"])
        export_file = Path(post_data["data"]["export_file"])
        self.assertTrue(export_file.is_file())


if __name__ == "__main__":
    unittest.main()
