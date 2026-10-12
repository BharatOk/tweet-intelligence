"""Tweet Intelligence - Vector 6: Crash Recovery & Durability Soak.

Tests:
1. Daemon mid-flight kill and startup recovery:
   - Active 'running' run is detected on startup and safely transitioned to 'interrupted' with stop_reason='system_restart'.
2. Outbox replay idempotency:
   - Replaying duplicate outbox queues multiple times guarantees exactly 0 duplicate rows in DuckDB.
3. Safe daily backup integrity and sole backup retention:
   - Creates verified backup in read-only mode.
   - Preserves sole verified backup against aggressive pruning.
   - Verifies disk space boundary handling.
"""

from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from starlette.testclient import TestClient

from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence import maintenance, repository, scheduler


class TestStressDurabilityAndRecovery(unittest.TestCase):
    """Vector 6 Crash Recovery & Durability Soak Test Suite."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="stress_durability_")
        self.db_path = Path(self.temp_dir) / "durability.duckdb"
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
    # 1. Daemon Mid-Flight Kill and Startup Recovery
    # ------------------------------------------------------------------

    def test_daemon_startup_recovers_running_runs_to_interrupted(self):
        """Simulate daemon mid-flight kill while run was active; verify startup marks it interrupted."""
        # Create an active running run
        run_id = "run_midflight_kill"
        repository.create_run(
            self.db,
            run_id=run_id,
            source="all",
            trigger="manual",
            status="running",
        )

        # Confirm run is active 'running'
        active_run = repository.get_run(self.db, run_id)
        self.assertIsNotNone(active_run)
        self.assertEqual(active_run["status"], "running")

        # Simulate fresh daemon startup with SchedulerManager
        sched = scheduler.SchedulerManager(db_owner=self.db, config=self.cfg)
        recovered_runs = sched.recover_interrupted_runs(self.db)
        self.assertGreaterEqual(len(recovered_runs), 1)

        # Verify run is now 'interrupted' with 'system_restart'
        post_recovery_run = repository.get_run(self.db, run_id)
        self.assertEqual(post_recovery_run["status"], "interrupted")
        self.assertEqual(post_recovery_run["stop_reason"], "system_restart")
        self.assertIsNotNone(post_recovery_run["finished_at"])

    # ------------------------------------------------------------------
    # 2. Replay IndexedDB Outbox Queue with Duplicates (Zero Duplication)
    # ------------------------------------------------------------------

    def test_outbox_queue_replays_with_zero_db_duplicates(self):
        """Replay identical batches 5 times into DuckDB; verify 0 duplicate rows."""
        run_id = "run_soak_outbox"
        repository.create_run(self.db, run_id=run_id, source="x", trigger="manual")

        batch_records = [
            {
                "id": f"outbox_rec_{i}",
                "kind": "tweet",
                "tweet_id": f"tw_soak_{i}",
                "author_id": "auth_soak_1",
                "author_handle": "SoakTester",
                "author_name": "Soak Tester",
                "raw_text": f"Durable tweet {i} under outbox replay stress.",
                "clean_text": f"Durable tweet {i} under outbox replay stress.",
                "url": f"https://x.com/SoakTester/status/tw_soak_{i}",
                "content_state": "complete",
            }
            for i in range(10)
        ]

        payload = {"run_id": run_id, "records": batch_records}

        # First ingestion
        res1 = self.client.post("/v1/x/ingest", json=payload)
        self.assertEqual(res1.status_code, 200)
        data1 = res1.json()["data"]
        self.assertEqual(data1["saved"], 10)
        self.assertEqual(data1["updated"], 0)

        # Replay 4 more times (simulating network timeouts, re-sends, restarts)
        for attempt in range(2, 6):
            res_replay = self.client.post("/v1/x/ingest", json=payload)
            self.assertEqual(res_replay.status_code, 200)
            data_replay = res_replay.json()["data"]
            self.assertTrue(data_replay['replayed'], f'Attempt {attempt} lost its original receipt')
            self.assertEqual(data_replay['saved'], data1['saved'])
            self.assertEqual(data_replay['updated'], data1['updated'])
            run = repository.get_run(self.db, run_id)
            self.assertEqual(run['counts']['saved'], 10)

        # Strict DB Verification: total count must remain exactly 10
        total_tweets = self.db.fetchone("SELECT count(*) FROM tweets WHERE tweet_id LIKE 'tw_soak_%'")[0]
        self.assertEqual(total_tweets, 10, f"Expected 10 unique tweets, found {total_tweets}!")

    # ------------------------------------------------------------------
    # 3. Safe Daily Backup Integrity & Sole Backup Retention
    # ------------------------------------------------------------------

    def test_safe_daily_backup_and_sole_backup_retention(self):
        """Verify backup creation, read-only integrity verification, and sole backup retention."""
        # 1. Run backup
        backup_file = maintenance.run_daily_backup(self.db, backup_dir=self.backup_dir, max_backups=3)
        self.assertTrue(backup_file.exists())
        self.assertTrue(backup_file.name.startswith("backup_"))
        self.assertTrue(backup_file.name.endswith(".duckdb"))

        # 2. Verify read-only backup file opens and has 8 tables
        self.assertTrue(maintenance.verify_backup_file(backup_file))

        # 3. Test sole backup retention: prune with max_backups=0
        # Prohibition X-014: NEVER prunes sole verified backup
        maintenance.prune_backups(self.backup_dir, max_backups=0)
        remaining = list(self.backup_dir.glob("backup_*.duckdb"))
        self.assertEqual(len(remaining), 1, "Sole verified backup was illegally pruned!")

        # 4. Test disk shortage check
        huge_bytes = 1024 * 1024 * 1024 * 1024 * 1024  # 1 PB
        with self.assertRaises(maintenance.InsufficientDiskSpaceError):
            maintenance.check_disk_space(self.backup_dir, min_bytes=huge_bytes)


if __name__ == "__main__":
    unittest.main()
