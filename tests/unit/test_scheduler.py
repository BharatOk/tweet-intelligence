"""Unit tests for SchedulerManager, interruption recovery, pre-attempt persistence, and run audit.

Verifies Packet 7 & Acceptance Gate 17:
- Pre-attempt date persistence (date is consumed before attempt, survives run failure).
- Attempt cannot run twice on the same calendar day for scheduled trigger.
- Manual Run Now coalescing with active run without consuming scheduled eligibility.
- Startup interruption recovery (runs left in 'running' converted to 'interrupted' with 'system_restart').
- Pause, resume, cancel lifecycle (data retained, status transitions).
- DST and timezone calculations (EST/EDT boundary handling).
- 15-minute unavailable retry limit (up to 5 checks, halt on challenge/wrong account).
- Evidence verifying Gate 17.
"""

from datetime import datetime, timedelta, timezone, time
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence import repository
from backend.tweet_intelligence import scheduler
from backend.tweet_intelligence.scheduler import (
    PreflightCondition,
    PreflightDecision,
    RunNotFoundError,
    ScheduleDateAlreadyConsumedError,
    SchedulerManager,
    evaluate_preflight_retry,
    execute_manual_run,
    get_next_scheduled_time,
    is_schedule_due,
    pause_run,
    prepare_automatic_attempt,
    recover_interrupted_runs,
    resume_run,
    cancel_run,
)
from fastapi.testclient import TestClient


class TestScheduler(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="test_ti_sched_"))
        self.db_path = self.temp_dir / "test.duckdb"
        self.settings_path = self.temp_dir / "settings.json"

        self.owner = DatabaseOwner(self.db_path)
        self.owner.init_schema()

        self.cfg = ConfigManager(self.settings_path)
        self.scheduler_manager = SchedulerManager(db_owner=self.owner, config=self.cfg)

    def tearDown(self):
        self.owner.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # ------------------------------------------------------------------
    # 1. Pre-Attempt Date Persistence & Crash Survival
    # ------------------------------------------------------------------

    def test_pre_attempt_date_persisted_atomically_before_run_execution(self):
        """Pre-attempt date must be atomically written into settings.json before run begins.

        If a crash or failure happens immediately downstream, settings still has the date consumed.
        """
        # Call prepare_automatic_attempt for 'x' on '2026-09-18'
        run_id = self.scheduler_manager.prepare_automatic_attempt("x", date_str="2026-09-18")
        self.assertIsNotNone(run_id)

        # Verify settings.json on disk immediately records the date
        settings = self.cfg.load_settings()
        self.assertEqual(settings["x"]["last_automatic_date"], "2026-09-18")

        # Verify runs table contains the matching active run
        run = repository.get_run(self.owner, run_id)
        self.assertIsNotNone(run)
        self.assertEqual(run["status"], "running")
        self.assertEqual(run["trigger"], "scheduled")
        self.assertEqual(str(run["relevant_date"]), "2026-09-18")

        # Simulate immediate crash/failure of the run
        repository.update_run_status(
            self.owner, run_id, status="failed", stop_reason="simulated_fatal_crash"
        )

        # Even though the run failed, the date in settings remains consumed!
        settings_after_failure = self.cfg.load_settings()
        self.assertEqual(settings_after_failure["x"]["last_automatic_date"], "2026-09-18")

    def test_attempt_cannot_run_twice_on_same_calendar_day_for_scheduled_trigger(self):
        """A scheduled attempt cannot be triggered twice on the same calendar date."""
        today = "2026-09-18"
        # First scheduled attempt succeeds
        run_id = self.scheduler_manager.prepare_automatic_attempt("youtube", date_str=today)
        self.assertIsNotNone(run_id)

        # Second scheduled attempt on same calendar date must raise ScheduleDateAlreadyConsumedError
        with self.assertRaises(ScheduleDateAlreadyConsumedError):
            self.scheduler_manager.prepare_automatic_attempt("youtube", date_str=today)

        # On a new day, scheduled attempt must succeed
        next_day = "2026-09-19"
        run_id_2 = self.scheduler_manager.prepare_automatic_attempt("youtube", date_str=next_day)
        self.assertIsNotNone(run_id_2)
        self.assertNotEqual(run_id, run_id_2)

    # ------------------------------------------------------------------
    # 2. Manual Run Coalescing & Scheduled Eligibility Preservation
    # ------------------------------------------------------------------

    def test_manual_run_coalescing_and_preserves_scheduled_eligibility(self):
        """Manual Run Now coalesces with an active matching source and does NOT consume scheduled date."""
        # 1. Start manual run for source='x'
        manual_res1 = self.scheduler_manager.execute_manual_run("x")
        self.assertFalse(manual_res1["coalesced"])
        run_id_1 = manual_res1["run_id"]

        run1 = repository.get_run(self.owner, run_id_1)
        self.assertEqual(run1["trigger"], "manual")
        self.assertEqual(run1["status"], "running")

        # Verify last_automatic_date in settings is STILL None (not consumed by manual run!)
        settings = self.cfg.load_settings()
        self.assertIsNone(settings["x"]["last_automatic_date"])

        # 2. Second manual request for source='x' while first is still running -> COALESCES!
        manual_res2 = self.scheduler_manager.execute_manual_run("x")
        self.assertTrue(manual_res2["coalesced"])
        self.assertEqual(manual_res2["run_id"], run_id_1)

        # 3. Third manual request for source='all' while 'x' is running -> COALESCES with active run!
        manual_res3 = self.scheduler_manager.execute_manual_run("all")
        self.assertTrue(manual_res3["coalesced"])
        self.assertEqual(manual_res3["run_id"], run_id_1)

        # Complete manual run
        repository.update_run_status(self.owner, run_id_1, status="success")

        # Verify scheduled eligibility is intact: can run scheduled attempt for today!
        today = "2026-09-18"
        scheduled_run_id = self.scheduler_manager.prepare_automatic_attempt("x", date_str=today)
        self.assertIsNotNone(scheduled_run_id)
        self.assertNotEqual(scheduled_run_id, run_id_1)

        # Now settings has recorded the scheduled date
        settings = self.cfg.load_settings()
        self.assertEqual(settings["x"]["last_automatic_date"], today)

    # ------------------------------------------------------------------
    # 3. Startup Interruption Recovery
    # ------------------------------------------------------------------

    def test_startup_interruption_recovery(self):
        """Core restart preserves X for continuation and marks dead YouTube workers interrupted."""
        # Create multiple runs with different statuses
        r1 = repository.create_run(self.owner, run_id="run_active_1", source="x", status="running")
        r2 = repository.create_run(self.owner, run_id="run_active_2", source="youtube", status="running")
        r3 = repository.create_run(self.owner, run_id="run_success", source="x", status="success")
        r4 = repository.create_run(self.owner, run_id="run_paused", source="all", status="paused")

        # Execute recovery
        recovered = recover_interrupted_runs(self.owner)
        self.assertEqual(len(recovered), 2)
        self.assertIn("run_active_1", recovered)
        self.assertIn("run_active_2", recovered)

        # Verify r1 and r2 are now 'interrupted' with stop_reason='system_restart'
        rec_r1 = repository.get_run(self.owner, "run_active_1")
        self.assertEqual(rec_r1["status"], "paused")
        self.assertTrue(rec_r1['coverage']['collector_pause']['recovery_required'])
        self.assertIsNone(rec_r1['finished_at'])

        rec_r2 = repository.get_run(self.owner, "run_active_2")
        self.assertEqual(rec_r2["status"], "interrupted")
        self.assertEqual(rec_r2["stop_reason"], "system_restart")

        # Verify r3 (success) and r4 (paused) remain untouched
        rec_r3 = repository.get_run(self.owner, "run_success")
        self.assertEqual(rec_r3["status"], "success")

        rec_r4 = repository.get_run(self.owner, "run_paused")
        self.assertEqual(rec_r4["status"], "paused")

    def test_core_lifespan_executes_startup_recovery(self):
        """FastAPI lifespan automatically recovers interrupted runs on startup."""
        repository.create_run(self.owner, run_id="run_left_running", source="x", status="running")

        app = create_app(
            db_owner=self.owner,
            config_manager=self.cfg,
            staging_dir=self.temp_dir / "staging",
            errors_log_path=self.temp_dir / "errors.log",
            backup_dir=self.temp_dir / "backups",
        )

        with TestClient(app) as client:
            resp = client.get("/v1/runs/run_left_running")
            self.assertEqual(resp.status_code, 200)
            data = resp.json()["data"]
            self.assertEqual(data["status"], "paused")
            self.assertTrue(data['coverage']['collector_pause']['recovery_required'])

    # ------------------------------------------------------------------
    # 4. Pause, Resume, and Cancel Lifecycle
    # ------------------------------------------------------------------

    def test_pause_resume_cancel_lifecycle(self):
        """Pause checkpoints database; resume returns to running; cancel retains saved data with user_cancelled."""
        run_record = repository.create_run(
            self.owner, run_id="run_lifecycle_test", source="x", status="running"
        )
        self.assertEqual(run_record["status"], "running")

        # 1. Pause
        paused = self.scheduler_manager.pause_run("run_lifecycle_test")
        self.assertEqual(paused["status"], "paused")

        # 2. Resume
        resumed = self.scheduler_manager.resume_run("run_lifecycle_test")
        self.assertEqual(resumed["status"], "running")

        # 3. Cancel (must retain all saved data!)
        cancelled = self.scheduler_manager.cancel_run("run_lifecycle_test")
        self.assertEqual(cancelled["status"], "interrupted")
        self.assertEqual(cancelled["stop_reason"], "user_cancelled")
        self.assertIsNotNone(cancelled["finished_at"])

        # Check non-existent run raises RunNotFoundError
        with self.assertRaises(RunNotFoundError):
            self.scheduler_manager.pause_run("non_existent_run_id")

    def test_cancel_does_not_overwrite_a_run_finished_before_cancel(self):
        """A stale cancel attempt must preserve a concurrently completed terminal state."""
        run_id = "run_finish_cancel_race"
        repository.create_run(self.owner, run_id=run_id, source="x", trigger="manual")
        repository.update_run_status(self.owner, run_id, status="running", counts={"saved": 1, "updated": 0, "records_processed": 1})
        finished_at = datetime.now(timezone.utc)
        outcome, _ = repository.finish_manual_run(
            self.owner,
            run_id,
            status="success",
            finished_at=finished_at,
            counts={"saved": 1},
        )
        self.assertEqual(outcome, "finished")

        cancelled = self.scheduler_manager.cancel_run(run_id)

        self.assertEqual(cancelled["status"], "success")
        self.assertEqual(cancelled["finished_at"], finished_at)
        self.assertEqual(cancelled["counts"], {"saved": 1, "updated": 0, "records_processed": 1})

    # ------------------------------------------------------------------
    # 5. Timezone & DST Schedule Evaluator
    # ------------------------------------------------------------------

    def test_timezone_and_dst_schedule_evaluation(self):
        """Clock & timezone evaluator correctly evaluates schedule across normal days and DST changes."""
        tz_name = "America/New_York"
        scheduled_time = "09:00"

        # Winter (EST - UTC-5): 2026-01-15
        # 08:30 EST is 13:30 UTC -> NOT due
        t_before = datetime(2026, 1, 15, 13, 30, tzinfo=timezone.utc)
        self.assertFalse(is_schedule_due(scheduled_time, tz_name, None, t_before))

        # 09:05 EST is 14:05 UTC -> IS due
        t_after = datetime(2026, 1, 15, 14, 5, tzinfo=timezone.utc)
        self.assertTrue(is_schedule_due(scheduled_time, tz_name, None, t_after))

        # If already run on 2026-01-15 -> NOT due
        self.assertFalse(is_schedule_due(scheduled_time, tz_name, "2026-01-15", t_after))

        # Summer (EDT - UTC-4): 2026-07-15
        # 08:30 EDT is 12:30 UTC -> NOT due
        t_summer_before = datetime(2026, 7, 15, 12, 30, tzinfo=timezone.utc)
        self.assertFalse(is_schedule_due(scheduled_time, tz_name, None, t_summer_before))

        # 09:05 EDT is 13:05 UTC -> IS due
        t_summer_after = datetime(2026, 7, 15, 13, 5, tzinfo=timezone.utc)
        self.assertTrue(is_schedule_due(scheduled_time, tz_name, None, t_summer_after))

        # DST Boundary Transition (Spring forward: 2026-03-08 in US)
        # On 2026-03-07 10:00 EST (UTC-5), next scheduled time is 2026-03-08 09:00 EDT (UTC-4)
        t_day_before_dst = datetime(2026, 3, 7, 15, 0, tzinfo=timezone.utc)  # 10:00 EST
        next_time = get_next_scheduled_time(scheduled_time, tz_name, "2026-03-07", t_day_before_dst)
        self.assertEqual(next_time.strftime("%Y-%m-%d %H:%M"), "2026-03-08 09:00")
        # In EDT, offset is -04:00 (or -14400 seconds)
        self.assertEqual(next_time.utcoffset().total_seconds(), -14400)

        # DST Boundary Transition (Fall back: 2026-11-01 in US)
        # On 2026-10-31 10:00 EDT (UTC-4), next scheduled time is 2026-11-01 09:00 EST (UTC-5)
        t_day_before_fall = datetime(2026, 10, 31, 14, 0, tzinfo=timezone.utc)  # 10:00 EDT
        next_fall = get_next_scheduled_time(scheduled_time, tz_name, "2026-10-31", t_day_before_fall)
        self.assertEqual(next_fall.strftime("%Y-%m-%d %H:%M"), "2026-11-01 09:00")
        # In EST, offset is -05:00 (or -18000 seconds)
        self.assertEqual(next_fall.utcoffset().total_seconds(), -18000)

    # ------------------------------------------------------------------
    # 6. 15-Minute Unavailable Retry Limit
    # ------------------------------------------------------------------

    def test_15_minute_unavailable_retry_limit(self):
        """Generic unavailable condition retries every 15 minutes up to 5 checks; wrong account and challenge halt immediately."""
        # Check 1 on core unavailable: retry scheduled in 15m
        r1 = evaluate_preflight_retry(retry_count=0, condition="core_unavailable")
        self.assertTrue(r1["allowed"])
        self.assertEqual(r1["status"], PreflightDecision.RETRYING)
        self.assertEqual(r1["check_number"], 1)
        self.assertEqual(r1["next_retry_in_minutes"], 15)

        # Checks 2, 3, 4
        for c in (1, 2, 3):
            res = evaluate_preflight_retry(retry_count=c, condition="core_unavailable")
            self.assertTrue(res["allowed"])
            self.assertEqual(res["check_number"], c + 1)
            self.assertEqual(res["next_retry_in_minutes"], 15)

        # Check 5 (retry_count=4 -> check 5 allowed)
        r5 = evaluate_preflight_retry(retry_count=4, condition="core_unavailable")
        self.assertTrue(r5["allowed"])
        self.assertEqual(r5["check_number"], 5)

        # Check 6 (retry_count=5 -> 5 checks already completed, MAX RETRIES EXCEEDED!)
        r6 = evaluate_preflight_retry(retry_count=5, condition="core_unavailable")
        self.assertFalse(r6["allowed"])
        self.assertEqual(r6["status"], PreflightDecision.MAX_RETRIES_EXCEEDED)
        self.assertIsNone(r6["next_retry_in_minutes"])
        self.assertIn("Manual retry required", r6["action"])

        # Immediate Halt on Wrong Account
        r_acc = evaluate_preflight_retry(retry_count=0, condition=PreflightCondition.WRONG_ACCOUNT)
        self.assertFalse(r_acc["allowed"])
        self.assertEqual(r_acc["status"], PreflightDecision.HALT_WRONG_ACCOUNT)
        self.assertIsNone(r_acc["next_retry_in_minutes"])
        self.assertIn("wrong X account", r_acc["action"])

        # Immediate Halt on Challenge Required
        r_chal = evaluate_preflight_retry(retry_count=0, condition=PreflightCondition.CHALLENGE_REQUIRED)
        self.assertFalse(r_chal["allowed"])
        self.assertEqual(r_chal["status"], PreflightDecision.HALT_CHALLENGE)
        self.assertIsNone(r_chal["next_retry_in_minutes"])
        self.assertIn("solve challenge", r_chal["action"])

        # Immediate Halt on Rate Limit
        r_rate = evaluate_preflight_retry(retry_count=0, condition=PreflightCondition.RATE_LIMIT)
        self.assertFalse(r_rate["allowed"])
        self.assertEqual(r_rate["status"], PreflightDecision.HALT_RATE_LIMIT)
        self.assertIn("cooldown", r_rate["action"])

    # ------------------------------------------------------------------
    # 7. Gate 17 Acceptance Verification
    # ------------------------------------------------------------------

    def test_acceptance_gate_17_compliance(self):
        """Audit verifying Acceptance Gate 17:

        1. Independent schedules for X and YouTube.
        2. Atomic pre-attempt dates surviving interruption.
        3. No double scheduled attempts on same day.
        4. Manual run coalescing without consuming scheduled date.
        5. Interruption recovery on startup (running -> interrupted).
        6. Pause, resume, cancel lifecycle.
        7. Bounded 15-minute retry limit (up to 5 checks).
        """
        # Independent schedules configured in settings
        settings = self.cfg.load_settings()
        self.assertIn("x_time", settings["schedule"])
        self.assertIn("youtube_time", settings["schedule"])
        self.assertNotEqual(settings["schedule"]["x_time"], settings["schedule"]["youtube_time"])

        # Pre-attempt date persists before attempt
        run_id = self.scheduler_manager.prepare_automatic_attempt("youtube", date_str="2026-09-18")
        self.assertEqual(self.cfg.load_settings()["youtube"]["last_automatic_date"], "2026-09-18")

        # Double scheduled run rejected
        with self.assertRaises(ScheduleDateAlreadyConsumedError):
            self.scheduler_manager.prepare_automatic_attempt("youtube", date_str="2026-09-18")

        # Manual run coalescing without consuming scheduled eligibility
        manual_run = self.scheduler_manager.execute_manual_run("x")
        self.assertFalse(manual_run["coalesced"])
        self.assertIsNone(self.cfg.load_settings()["x"]["last_automatic_date"])

        # Startup recovery
        recovered = recover_interrupted_runs(self.owner)
        self.assertIn(run_id, recovered)
        self.assertEqual(repository.get_run(self.owner, run_id)["status"], "interrupted")
        self.assertEqual(repository.get_run(self.owner, run_id)["stop_reason"], "system_restart")


if __name__ == "__main__":
    unittest.main()
