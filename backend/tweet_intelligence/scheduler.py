"""Scheduler, interruption recovery, pre-attempt date persistence, and run audit manager.

Fulfills Packet 7 & Acceptance Gate 17:
- Independent schedules for X (extension) and YouTube (core) in configured local time.
- Handles sleep, restarts, DST transitions, and clock changes.
- Persists source/date atomically into settings.json before every automatic attempt.
- Startup interruption recovery: converts 'running' rows to 'interrupted' with stop_reason='system_restart'.
- Manual run coalescing without consuming scheduled date eligibility.
- Pause, resume, and cancel lifecycle with database checkpointing and data retention.
- 15-minute retry limit (up to 5 checks) for generic unavailable conditions.
"""

from datetime import date, datetime, time, timedelta, timezone
import json
import logging
import threading
import time as time_module
from typing import Any, Dict, List, Optional, Tuple, Union
import uuid

try:
    import pytz
except ImportError:
    pytz = None

try:
    import zoneinfo
except ImportError:
    zoneinfo = None

try:
    from tweet_intelligence import config as ti_config
    from tweet_intelligence import repository
except ImportError:
    from backend.tweet_intelligence import config as ti_config
    from backend.tweet_intelligence import repository

logger = logging.getLogger("tweet_intelligence.scheduler")


def _record_scheduler_error(db: Any, code: str, message: str, *,
                            exc: Optional[BaseException] = None,
                            action: str = "Check Diagnostics; the scheduler will retry on its next cycle.",
                            **extra: Any) -> None:
    """Mirror a logger-only scheduler failure into the universal error ledger.

    Never allowed to break the scheduler itself: if the ledger write fails, the
    original log line still survives and the next identical failure is deduped.
    """
    try:
        if db is None:
            return
        error = {
            "source": "scheduler", "code": code, "message": message,
            "action": action, "technical_context": repr(exc) if exc is not None else "",
            "retryable": True,
        }
        error.update(extra)
        repository.record_error(db, error, facet="scheduler")
    except Exception:
        logger.debug("Could not persist scheduler error '%s' to the universal ledger", code)


# ----------------------------------------------------------------------
# Exceptions
# ----------------------------------------------------------------------


class ScheduleDateAlreadyConsumedError(Exception):
    """Raised when an automatic attempt is requested for a date already consumed."""
    pass


class RunNotFoundError(Exception):
    """Raised when a requested run_id is not found in the repository."""
    pass


class InvalidRunStateError(Exception):
    """Raised when an invalid state transition is attempted on a run."""
    pass


# ----------------------------------------------------------------------
# Preflight & Retry Logic Definitions
# ----------------------------------------------------------------------


class PreflightCondition:
    NETWORK_UNAVAILABLE = "network_unavailable"
    CORE_UNAVAILABLE = "core_unavailable"
    UNAVAILABLE = "unavailable"
    WRONG_ACCOUNT = "wrong_account"
    CHALLENGE_REQUIRED = "challenge_required"
    RATE_LIMIT = "rate_limit"
    OK = "ok"


class PreflightDecision:
    ELIGIBLE = "eligible"
    RETRYING = "retrying"
    MAX_RETRIES_EXCEEDED = "max_retries_exceeded"
    HALT_WRONG_ACCOUNT = "halt_wrong_account"
    HALT_CHALLENGE = "halt_challenge"
    HALT_RATE_LIMIT = "halt_rate_limit"


def evaluate_preflight_retry(
    retry_count: int,
    condition: str,
    max_retries: int = 5,
    retry_interval_minutes: int = 15,
) -> Dict[str, Any]:
    """Evaluate preflight condition and determine retry or immediate halt.

    - Generic unavailable condition (network or core unavailable): retries every 15 minutes
      for at most 5 checks within the same attempt.
    - Wrong account / challenge / rate limit: halts immediately without retry,
      requiring user intervention.
    """
    cond_lower = condition.lower()

    if cond_lower in (
        PreflightCondition.NETWORK_UNAVAILABLE,
        PreflightCondition.CORE_UNAVAILABLE,
        PreflightCondition.UNAVAILABLE,
        "offline",
    ):
        if retry_count < max_retries:
            next_count = retry_count + 1
            return {
                "allowed": True,
                "status": PreflightDecision.RETRYING,
                "check_number": next_count,
                "max_checks": max_retries,
                "next_retry_in_minutes": retry_interval_minutes,
                "condition": condition,
                "action": f"Preflight retry {next_count} of {max_retries} scheduled in {retry_interval_minutes} minutes.",
            }
        else:
            return {
                "allowed": False,
                "status": PreflightDecision.MAX_RETRIES_EXCEEDED,
                "check_number": retry_count,
                "max_checks": max_retries,
                "next_retry_in_minutes": None,
                "condition": condition,
                "action": f"Service or network unavailable after {max_retries} checks ({max_retries * retry_interval_minutes}m). Automatic attempt halted. Manual retry required.",
            }

    if cond_lower in (PreflightCondition.WRONG_ACCOUNT, "account_mismatch", "incorrect_account"):
        return {
            "allowed": False,
            "status": PreflightDecision.HALT_WRONG_ACCOUNT,
            "check_number": retry_count,
            "max_checks": max_retries,
            "next_retry_in_minutes": None,
            "condition": condition,
            "action": "Logged into wrong X account. Automatic run halted. Please switch to expected account in browser.",
        }

    if cond_lower in (PreflightCondition.CHALLENGE_REQUIRED, "challenge", "captcha"):
        return {
            "allowed": False,
            "status": PreflightDecision.HALT_CHALLENGE,
            "check_number": retry_count,
            "max_checks": max_retries,
            "next_retry_in_minutes": None,
            "condition": condition,
            "action": "X challenge/captcha detected. Automatic run halted. Please solve challenge in browser.",
        }

    if cond_lower in (PreflightCondition.RATE_LIMIT, "rate_limited"):
        return {
            "allowed": False,
            "status": PreflightDecision.HALT_RATE_LIMIT,
            "check_number": retry_count,
            "max_checks": max_retries,
            "next_retry_in_minutes": None,
            "condition": condition,
            "action": "X rate limit encountered. Automatic run halted. Awaiting cooldown period.",
        }

    # Default OK / eligible
    return {
        "allowed": True,
        "status": PreflightDecision.ELIGIBLE,
        "check_number": retry_count,
        "max_checks": max_retries,
        "next_retry_in_minutes": None,
        "condition": condition,
        "action": "Preflight passed. Eligible to run.",
    }


# ----------------------------------------------------------------------
# Timezone and DST Helpers
# ----------------------------------------------------------------------


def get_tz(tz_name: str) -> Any:
    """Retrieve timezone object supporting pytz and zoneinfo, falling back to UTC."""
    if pytz is not None:
        try:
            return pytz.timezone(tz_name)
        except Exception:
            pass
    if zoneinfo is not None:
        try:
            return zoneinfo.ZoneInfo(tz_name)
        except Exception:
            pass
    return timezone.utc


def get_current_time_in_tz(tz_name: str, now: Optional[datetime] = None) -> datetime:
    """Return current datetime localized to specified timezone."""
    if now is None:
        now = datetime.now(timezone.utc)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    tz = get_tz(tz_name)
    if pytz is not None and isinstance(tz, getattr(pytz, "BaseTzInfo", type(None))):
        return now.astimezone(tz)
    return now.astimezone(tz)


def get_today_date_in_tz(tz_name: str, now: Optional[datetime] = None) -> str:
    """Return today's calendar date string (YYYY-MM-DD) in specified timezone."""
    return get_current_time_in_tz(tz_name, now).strftime("%Y-%m-%d")


def is_schedule_due(
    time_str: str,
    tz_name: str,
    last_automatic_date: Optional[str] = None,
    current_time: Optional[datetime] = None,
) -> bool:
    """Evaluate whether scheduled time has arrived in specified timezone, handling DST.

    Returns True if:
    - Current local time has reached or passed `time_str` ("HH:MM"), AND
    - Today's calendar date has not already been consumed (`last_automatic_date != today`).
    """
    now_in_tz = get_current_time_in_tz(tz_name, current_time)
    today_str = now_in_tz.strftime("%Y-%m-%d")

    # If today was already consumed, it is not due
    if last_automatic_date == today_str:
        return False

    try:
        parts = time_str.strip().split(":")
        target_hour = int(parts[0])
        target_minute = int(parts[1])
    except Exception:
        target_hour = 9
        target_minute = 0

    tz = get_tz(tz_name)
    naive_target = datetime.combine(now_in_tz.date(), time(target_hour, target_minute))

    if pytz is not None and hasattr(tz, "localize"):
        scheduled_dt = tz.localize(naive_target)
    else:
        scheduled_dt = naive_target.replace(tzinfo=tz)

    return now_in_tz >= scheduled_dt


def get_next_scheduled_time(
    time_str: str,
    tz_name: str,
    last_automatic_date: Optional[str] = None,
    current_time: Optional[datetime] = None,
) -> datetime:
    """Calculate the next scheduled local datetime, properly taking DST transitions into account."""
    now_in_tz = get_current_time_in_tz(tz_name, current_time)
    today_str = now_in_tz.strftime("%Y-%m-%d")

    try:
        parts = time_str.strip().split(":")
        target_hour = int(parts[0])
        target_minute = int(parts[1])
    except Exception:
        target_hour = 9
        target_minute = 0

    tz = get_tz(tz_name)
    naive_today = datetime.combine(now_in_tz.date(), time(target_hour, target_minute))

    if pytz is not None and hasattr(tz, "localize"):
        today_scheduled = tz.localize(naive_today)
    else:
        today_scheduled = naive_today.replace(tzinfo=tz)

    # If today already ran or scheduled time already passed today, next is tomorrow
    if last_automatic_date == today_str or now_in_tz >= today_scheduled:
        tomorrow_date = now_in_tz.date() + timedelta(days=1)
        naive_tomorrow = datetime.combine(tomorrow_date, time(target_hour, target_minute))
        if pytz is not None and hasattr(tz, "localize"):
            return tz.localize(naive_tomorrow)
        else:
            return naive_tomorrow.replace(tzinfo=tz)

    return today_scheduled


# ----------------------------------------------------------------------
# Core Scheduling & Interruption Recovery Functions
# ----------------------------------------------------------------------


def recover_interrupted_runs(db: Any) -> List[str]:
    """Startup interruption recovery.

    Recover running jobs; retain manually paused YouTube jobs with a replacement driver.
    X paused checkpoints remain owned by the extension. Marks recovered jobs as:
    - status = 'interrupted'
    - finished_at = now (UTC)
    - stop_reason = 'system_restart'
    Returns list of recovered run_ids.
    """
    now_utc = datetime.now(timezone.utc)
    res = db.execute("SELECT run_id FROM runs WHERE status = 'running' OR (source = 'youtube' AND status = 'paused')")
    rows = res.fetchall()
    recovered_ids = [r[0] for r in rows]

    # X continuation belongs to the extension's committed checkpoint. Preserve
    # the same run and reserve automatic resume only for restart-created pauses.
    for run_id in recovered_ids:
        run = repository.get_run(db, run_id)
        if run['source'] == 'youtube' and run['status'] == 'paused':
            coverage = dict(run.get('coverage') or {})
            pause = dict(coverage.get('collector_pause') or {})
            pause['worker_lost'] = True
            coverage['collector_pause'] = pause
            repository.update_run_status(db, run_id, status='paused', coverage=coverage)
            continue
        if run['source'] != 'x':
            continue
        coverage = dict(run.get('coverage') or {})
        network = coverage.get('network_wait') or {}
        since = network.get('last_seen') if not network.get('waiting') else None
        pause = dict(coverage.get('collector_pause') or {})
        pause.update(since=since or now_utc.isoformat(), recovery_required=True)
        coverage['collector_pause'] = pause
        repository.update_run_status(db, run_id, status='paused', coverage=coverage)

    if recovered_ids:
        logger.warning(
            f"Startup recovery: found {len(recovered_ids)} interrupted runs: {recovered_ids}"
        )
        db.execute(
            """
            UPDATE runs
            SET status = 'interrupted',
                finished_at = ?,
                stop_reason = 'system_restart'
            WHERE status = 'running' AND source != 'x'
            """,
            [now_utc],
        )
        if hasattr(db, "checkpoint"):
            try:
                db.checkpoint()
            except Exception:
                pass

    # An old subprocess cannot commit through a new Core owner.
    # Keep complete parents untouched; interrupted work is eligible again.
    db.execute("UPDATE videos SET transcript_status = 'pending' WHERE transcript_status = 'fetching'")

    return recovered_ids


def prepare_automatic_attempt(
    db: Any,
    config: Any,
    source: str,
    date_str: Optional[str] = None,
) -> str:
    """Prepare and record an automatic scheduled attempt.

    1. Checks if today's calendar date in local timezone is already consumed in settings.
       If already consumed, raises ScheduleDateAlreadyConsumedError.
    2. Atomically writes last_automatic_date into settings via config.record_automatic_attempt(source, today).
    3. Creates matching runs row with source=source, trigger='scheduled', relevant_date=today, status='running'.
    4. Returns run_id.

    Guarantee: Pre-attempt date is persisted to disk BEFORE run record creation and execution.
    Any failure or crash thereafter keeps the date consumed.
    """
    if source not in ("x", "youtube", "all"):
        raise ValueError(f"Invalid source '{source}': expected 'x', 'youtube', or 'all'")

    settings = config.load_settings()
    tz_name = settings.get("schedule", {}).get("timezone", "America/New_York")

    if date_str is None:
        today = get_today_date_in_tz(tz_name)
    else:
        today = date_str

    # Eligibility check
    if source == "x":
        last_date = settings.get("x", {}).get("last_automatic_date")
        if last_date == today:
            raise ScheduleDateAlreadyConsumedError(
                f"Automatic scheduled attempt for 'x' already consumed on {today}"
            )
    elif source == "youtube":
        last_date = settings.get("youtube", {}).get("last_automatic_date")
        if last_date == today:
            raise ScheduleDateAlreadyConsumedError(
                f"Automatic scheduled attempt for 'youtube' already consumed on {today}"
            )
    elif source == "all":
        last_x = settings.get("x", {}).get("last_automatic_date")
        last_yt = settings.get("youtube", {}).get("last_automatic_date")
        if last_x == today and last_yt == today:
            raise ScheduleDateAlreadyConsumedError(
                f"Automatic scheduled attempt for all sources already consumed on {today}"
            )

    # 1. Atomically record pre-attempt date in settings.json BEFORE creating run row
    if source in ("x", "youtube"):
        config.record_automatic_attempt(source, today)
    else:
        config.record_automatic_attempt("x", today)
        config.record_automatic_attempt("youtube", today)

    # 2. Create matching runs row in DuckDB
    run_id = f"run_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
    repository.create_run(
        db=db,
        run_id=run_id,
        source=source,
        trigger="scheduled",
        relevant_date=today,
        status="running",
    )

    return run_id


def execute_manual_run(db: Any, config: Any, source: str) -> Dict[str, Any]:
    """Execute a manual run request.

    - Checks for an active run (for source or 'all'). If active, coalesces and returns existing active run.
    - If none, creates a new runs row with trigger='manual', status='running'.
    - Crucial: Does NOT record last_automatic_date, preserving scheduled eligibility!
    """
    if source not in ("x", "youtube", "all"):
        raise ValueError(f"Invalid source '{source}': expected 'x', 'youtube', or 'all'")

    with db.transaction():
        # Coalescing check
        active = repository.get_active_run(db, source if source != "all" else None)
        if active:
            logger.info(f"Manual run request for '{source}' coalesced with active run {active['run_id']}")
            return {"run": active, "coalesced": True, "run_id": active["run_id"]}

        settings = config.load_settings()
        tz_name = settings.get("schedule", {}).get("timezone", "America/New_York")
        today = get_today_date_in_tz(tz_name)

        run_id = f"run_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        run_record = repository.create_run(
            db=db,
            run_id=run_id,
            source=source,
            trigger="manual",
            relevant_date=today,
            status="running",
        )
        return {"run": run_record, "coalesced": False, "run_id": run_id}

def queue_youtube_channel(db: Any, run_id: str, channel_id: str) -> None:
    """Persist an Add request with the active job, including paused jobs."""
    with db.transaction():
        run = repository.get_run(db, run_id)
        if not run or run['status'] not in ('running', 'paused'):
            raise InvalidRunStateError('Cannot queue a channel on a terminal run.')
        coverage = dict(run.get('coverage') or {})
        queue = dict(coverage.get('youtube_channels') or {})
        requested = list(queue.get('requested') or [])
        if channel_id not in requested:
            requested.append(channel_id)
        queue['requested'] = requested
        queue.setdefault('processed', [])
        coverage['youtube_channels'] = queue
        repository.update_run_status(db, run_id, status=run['status'], coverage=coverage)


class RunShutdown(Exception):
    """Producer shutdown preserves durable run state for restart recovery."""


def complete_youtube_run(db: Any, run_id: str, pipeline: Any, *, should_stop: Any = None, initial_counts: Optional[Dict[str, Any]] = None, **kwargs) -> Dict[str, Any]:
    """Drain persisted channel requests before atomically finalizing the job.

    The owner lock serializes Add against the final queue check. Requests arriving
    after finalization create a new job instead of disappearing into this one.
    Source blocks retain unprocessed requests without repeatedly hitting YouTube.
    """
    summary = {'channels_synced':0, 'transcripts_completed':0, 'transcripts_failed':0, 'gaps_detected':[]}
    if initial_counts:
        summary.update({key:initial_counts.get(key, value) for key,value in summary.items()})
        kwargs['_progress_base'] = dict(summary)
    selected = kwargs.get('channel_ids')
    processed = list(selected) if selected is not None else [
        row['channel_id'] for row in repository.list_channels(db, enabled_only=True)
    ]
    def check_shutdown():
        if should_stop is not None and should_stop():
            raise RunShutdown()

    while True:
        check_shutdown()
        result = pipeline(db, run_id=run_id, **kwargs)
        for key in ('channels_synced', 'transcripts_completed', 'transcripts_failed'):
            summary[key] += int(result.get(key, result.get('transcripts_committed', 0) if key == 'transcripts_completed' else 0) or 0)
        if result.get('errors'):
            summary.setdefault('errors', []).extend(result['errors'])
        summary['gaps_detected'] = list(dict.fromkeys(summary['gaps_detected'] + result.get('gaps_detected', [])))
        while True:
            while (repository.get_run(db, run_id) or {}).get('status') == 'paused':
                check_shutdown()
                time_module.sleep(0.25)
            with db.transaction():
                check_shutdown()
                run = repository.get_run(db, run_id) or {}
                if run.get('status') == 'paused':
                    continue
                if run.get('status') != 'running':
                    return summary
                coverage = dict(run.get('coverage') or {})
                queue = dict(coverage.get('youtube_channels') or {})
                queue['processed'] = list(dict.fromkeys((queue.get('processed') or []) + processed))
                coverage['youtube_channels'] = queue
                errors = [error for error in (run.get('errors') or []) if not error.get('resolved', False)]
                pending = [cid for cid in queue.get('requested', []) if cid not in queue['processed']]
                blocked = any(error.get('code') in ('BLOCKED','YOUTUBE_SOURCE_COOLDOWN','NETWORK_UNAVAILABLE') for error in errors)
                repository.update_run_status(db, run_id, status=run['status'], counts=summary, coverage=coverage)
                retry=coverage.get('youtube_retry_pending') or {}
                if (pending or retry.get('channel_ids')) and not blocked:
                    if retry:
                        coverage.pop('youtube_retry_pending',None)
                        repository.update_run_status(db,run_id,run['status'],coverage=coverage)
                    kwargs['channel_ids'] = list(dict.fromkeys(pending+retry.get('channel_ids',[])))
                    kwargs['video_ids'] = None if pending or retry.get('all_videos') else retry.get('video_ids')
                    kwargs['_progress_base'] = dict(summary)
                    processed = kwargs['channel_ids']
                    break
                has_errors = bool(errors or summary.get('errors') or summary['transcripts_failed'] or summary['gaps_detected'])
                status = ('partial' if summary['transcripts_completed'] else 'failed') if has_errors else 'success'
                repository.update_run_status(db, run_id, status=status,
                                             finished_at=datetime.now(timezone.utc), counts=summary)
                return summary


class RunStateError(Exception):
    """Requested transition cannot preserve this run's state."""


def pause_run(db: Any, run_id: str) -> Dict[str, Any]:
    """Pause an active run, retaining its original start and coverage."""
    with db.transaction():
        run = repository.get_run(db, run_id)
        if not run:
            raise RunNotFoundError(f"Run '{run_id}' not found.")
        if run['status'] == 'paused':
            coverage = dict(run.get('coverage') or {})
            pause = dict(coverage.get('collector_pause') or {})
            if pause.pop('recovery_required', None):
                coverage['collector_pause'] = pause
                repository.update_run_status(db,run_id,status='paused',coverage=coverage)
                return repository.get_run(db,run_id)
            return run
        if run['status'] != 'running':
            raise RunStateError('Only a running run can be paused.')
        now = datetime.now(timezone.utc)
        if run['source'] == 'x':
            repository.record_x_network_state(db, run_id, False, now)
            run = repository.get_run(db, run_id)
        coverage = dict(run.get('coverage') or {})
        pause = dict(coverage.get('collector_pause') or {})
        pause['since'] = now.isoformat()
        coverage['collector_pause'] = pause
        repository.update_run_status(db, run_id, status='paused', coverage=coverage)
        return repository.get_run(db, run_id)


def resume_run(db: Any, run_id: str, recovery: bool = False) -> Dict[str, Any]:
    """Resume the same paused run without charging pause time to its deadline."""
    with db.transaction():
        run = repository.get_run(db, run_id)
        if not run:
            raise RunNotFoundError(f"Run '{run_id}' not found.")
        if run['status'] == 'running':
            return run
        if run['status'] != 'paused':
            raise RunStateError('Only a paused run can be resumed.')
        coverage = dict(run.get('coverage') or {})
        pause = dict(coverage.get('collector_pause') or {})
        if recovery and not pause.get('recovery_required'):
            raise RunStateError('This run was paused by the user; automatic resume is not permitted.')
        pause.pop('recovery_required', None)
        since = pause.pop('since', None)
        if since:
            elapsed = (datetime.now(timezone.utc) - datetime.fromisoformat(since)).total_seconds() * 1000
            pause['paused_ms'] = pause.get('paused_ms', 0) + max(0, elapsed)
        coverage['collector_pause'] = pause
        repository.update_run_status(db, run_id, status='running', coverage=coverage)
        return repository.get_run(db, run_id)


def cancel_run(db: Any, run_id: str) -> Dict[str, Any]:
    """Cancel a run, retaining all already-saved data and marking status='interrupted'."""
    run = repository.cancel_active_run(db, run_id, datetime.now(timezone.utc))
    if not run:
        raise RunNotFoundError(f"Run '{run_id}' not found.")

    if run.get('source')=='youtube':
        claimed=(run.get('coverage') or {}).get('youtube_retry',{}).get('video_ids',[])
        for vid in claimed:
            db.execute("UPDATE videos SET retry_after=NULL WHERE video_id=? AND transcript_status!='complete'",[vid])
        for cid in (run.get('coverage') or {}).get('youtube_retry',{}).get('channel_ids',[]):
            db.execute("UPDATE youtube_channels SET retry_after=NULL WHERE channel_id=?",[cid])

    if hasattr(db, "checkpoint"):
        try:
            db.checkpoint()
        except Exception:
            pass
    return repository.get_run(db, run_id)  # type: ignore


# ----------------------------------------------------------------------
# SchedulerManager Class
# ----------------------------------------------------------------------


def expire_overdue_x_runs(db: Any, now: Optional[datetime] = None) -> List[str]:
    """Recover a lost collector after its 30-minute limit plus startup allowance."""
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=35)
    expired = []
    # Keep the deadline check and terminal transition under the single-owner lock.
    with db.transaction():
        rows = db.execute(
            "SELECT run_id FROM runs WHERE source = 'x' AND status = 'running' AND started_at <= ?",
            [cutoff],
        ).fetchall()
        for (run_id,) in rows:
            run = repository.get_run(db, run_id)
            network = (run.get('coverage') or {}).get('network_wait') or {}
            paused_ms = max(0, network.get('paused_ms', 0)) + max(0, (run.get('coverage') or {}).get('collector_pause', {}).get('paused_ms', 0))
            if network.get('waiting'):
                last_seen = datetime.fromisoformat(network['last_seen'])
                since = datetime.fromisoformat(network['since'])
                # A live collector renews this every15s. A lost worker cannot
                # leave an offline exemption forever; retain only observed time.
                if now - last_seen <= timedelta(seconds=90):
                    continue
                paused_ms += max(0, (last_seen - since).total_seconds() * 1000)
            started = run['started_at']
            if isinstance(started, str):
                started = datetime.fromisoformat(started)
            if started.tzinfo is None:
                started = started.replace(tzinfo=timezone.utc)
            if now - started - timedelta(milliseconds=paused_ms) < timedelta(minutes=35):
                continue
            error = {
                'source': 'x', 'code': 'X_COLLECTOR_LOST',
                'message': 'X collection exceeded its 35-minute deadline; the browser collector may have stopped responding.',
                'action': 'Check the signed-in X tab and retry Run now.',
                'first_seen_at': now.isoformat(), 'last_seen_at': now.isoformat(),
                'resolved': False, 'retryable': True,
            }
            outcome, _ = repository.finish_manual_run(
                db, run_id, status='failed', finished_at=now,
                counts=run.get('counts') or {}, stop_reason='collector_deadline_exceeded', error=error,
            )
            if outcome == 'finished':
                expired.append(run_id)
    return expired


# D-101: a collector can stay alive (heartbeat renewing, Core status 'running')
# while the content script is wedged on an expansion/detail read and emits no
# explicit miss. Core observes committed batch counters, so it is the one place
# that can deterministically detect that silent class of miss.
X_PROGRESS_STALL_SECONDS = 180
X_PROGRESS_STALL_CODE = 'X_COLLECTOR_PROGRESS_STALLED'


def _parse_run_time(value: Any) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    else:
        parsed = datetime.fromisoformat(str(value))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _json_object(value: Any) -> Dict[str, Any]:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except (ValueError, TypeError):
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def detect_stalled_x_runs(db: Any, now: Optional[datetime] = None,
                          stall_seconds: int = X_PROGRESS_STALL_SECONDS) -> List[str]:
    """Notify + pause (never finish) an X collector that stops committing progress.

    A progress signal is `counts.records_processed`, which Core advances on every
    acknowledged batch. The observer state lives in `coverage.progress_watch`, so
    detection survives Core restarts and cannot be reset by a liveness heartbeat.
    On detection: append a structured error to the run (main + subagent notification
    channel), then pause the SAME run with a sticky reason so a fix can be applied
    and RESUME_RUN continues from the committed cursor. No item-zero restart.
    """
    now = now or datetime.now(timezone.utc)
    flagged: List[str] = []
    # Keep the shared DB lock to short reads/writes. Request paths deliberately
    # hold that lock while testing responsiveness; a watchdog transaction spanning
    # the whole scan would become a stall of its own.
    # A run started less than the stall window ago cannot be stalled yet; excluding
    # it avoids touching fresh runs (and their locks) on every watchdog tick.
    rows = db.fetchall(
        "SELECT run_id, started_at, coverage, counts FROM runs "
        "WHERE source = 'x' AND status = 'running' AND started_at <= ?",
        [now - timedelta(seconds=stall_seconds)],
    )
    for run_id, started_at, raw_coverage, raw_counts in rows:
        coverage = _json_object(raw_coverage)
        network = coverage.get('network_wait') or {}
        last_seen = network.get('last_seen')
        if last_seen:
            if now - _parse_run_time(last_seen) <= timedelta(seconds=90):
                # Fresh network/content heartbeat: collector is alive (waiting or
                # actively scrolling/skipping). Not a silent stall.
                continue
        counts = _json_object(raw_counts)
        records = max(0, int(counts.get('records_processed', 0) or 0))
        watch = dict(coverage.get('progress_watch') or {})
        last_records = int(watch.get('records_processed', 0) or 0)

        if records > last_records:
            watch = {'records_processed': records, 'last_progress_at': now.isoformat(), 'stall_reported': False}
        elif not watch:
            # Anchor at the run's real start, not at this watchdog tick, so a
            # slow first batch cannot buy extra silent time.
            watch = {'records_processed': records,
                     'last_progress_at': _parse_run_time(started_at or now).isoformat(),
                     'stall_reported': False}
        elif watch.get('stall_reported'):
            continue  # One notification per stall episode; the run is paused already.

        elapsed = now - _parse_run_time(watch['last_progress_at'])
        if elapsed < timedelta(seconds=stall_seconds):
            coverage['progress_watch'] = watch
            with db.transaction():
                repository.update_run_status(db, run_id, 'running', coverage=coverage)
            continue

        with db.transaction():
            repository.append_run_error(db, run_id, {
                'source': 'x', 'stage': 'capture', 'code': X_PROGRESS_STALL_CODE,
                'message': (f'X collector made no committed progress for {int(elapsed.total_seconds())}s '
                            f'(records_processed stayed at {records}); Core still reports this run as running. '
                            'Paused for fix/resume: apply the collector fix, then Resume this same run from its committed cursor.'),
                'action': 'Inspect the run-owned X tab for a stuck expansion/detail read, fix it, then Resume (never restart from item zero).',
                'technical_context': json.dumps({'run_id': run_id, 'records_processed': records,
                                                 'last_progress_at': watch['last_progress_at'],
                                                 'elapsed_seconds': int(elapsed.total_seconds())}),
                'retryable': True, 'resolved': False,
                'first_seen_at': now.isoformat(), 'last_seen_at': now.isoformat(),
            })
            pause = dict(coverage.get('collector_pause') or {})
            pause.update(since=now.isoformat(), reason='progress_stalled')
            coverage['collector_pause'] = pause
            watch['stall_reported'] = True
            coverage['progress_watch'] = watch
            # Deliberately no stop_reason/finished_at: this is a pause, not a stop.
            repository.update_run_status(db, run_id, 'paused', coverage=coverage)
        flagged.append(run_id)
    return flagged


def trace_missed_x_runs(
    db: Any, config: Any, now: Optional[datetime] = None
) -> List[Dict[str, Any]]:
    """G6 trace: record scheduled X attempts consumed with no live run.

    A scheduled attempt is consumed when settings x.last_automatic_date == today,
    but no X run is active and no scheduled X run was created for the date. Each
    trace row is appended to DATA_DIR/X-MISSED-RUN-TRACE.jsonl, deduped per date.
    Returns the trace records produced this pass.
    """
    missed: List[Dict[str, Any]] = []
    now = now or datetime.now(timezone.utc)
    try:
        settings = config.load_settings()
        sched = settings.get("schedule", {}) or {}
        if not sched.get("automatic_enabled", True):
            return missed
        tz_name = sched.get("timezone", "America/New_York")
        today = get_today_date_in_tz(tz_name, now)
        if not is_schedule_due(sched.get("x_time", "09:00"), tz_name, None, now):
            return missed
        last_date = settings.get("x", {}).get("last_automatic_date")
        if last_date != today:
            return missed  # Not yet consumed: the attempt can still run today.
        if repository.get_active_run(db, "x"):
            return missed  # A run is active; nothing missed.
        scheduled_row = db.execute(
            "SELECT run_id FROM runs WHERE source = 'x' AND trigger = 'scheduled' AND relevant_date = ? LIMIT 1",
            [today],
        ).fetchone()
        if scheduled_row:
            return missed  # A scheduled run exists for the date.

        trace_row = {
            "ts": now.isoformat(),
            "source": "x",
            "event": "X_MISSED_SCHEDULED_RUN",
            "date": today,
            "last_automatic_date": last_date,
            "detail": "Scheduled X attempt consumed today, but no X run is active and none was created for the date (checked runs table).",
        }
        missed.append(trace_row)
        trace_path = config.get_settings_path().parent / "X-MISSED-RUN-TRACE.jsonl"
        try:
            with open(trace_path, "r", encoding="utf-8-sig") as fh:
                existing = [json.loads(line) for line in fh if line.strip()]
        except (OSError, ValueError):
            existing = []
        if not any(
            row.get("source") == "x" and row.get("date") == today for row in existing
        ):
            with open(trace_path, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(trace_row, ensure_ascii=False) + "\n")
        logger.warning(
            f"G6 trace: X_MISSED_SCHEDULED_RUN date={today} last_automatic_date={last_date}"
        )
    except Exception as exc:  # trace failure must never disturb the watchdog
        logger.warning(f"G6 trace check failed: {exc}")
    return missed


class SchedulerManager:
    """Manages independent schedules, interruption recovery, and run auditing."""

    def __init__(self, db_owner: Any = None, config: Optional[Any] = None):
        self.db_owner = db_owner
        self.config = config or ti_config.get_config_manager()
        self._stop_event = threading.Event()
        self._wake_event = threading.Event()
        self._watchdog_wake = threading.Event()
        self._runner_thread: Optional[threading.Thread] = None
        self._watchdog_thread: Optional[threading.Thread] = None
        self._backup_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

    def wake(self) -> None:
        """Wake scheduler/watchdog loops immediately after settings or run changes."""
        self._wake_event.set()
        self._watchdog_wake.set()

    def _next_schedule_delay(self, poll_interval_seconds: float) -> float:
        """Compute event-driven wait until next due YouTube work (capped at 15m safety wake)."""
        if poll_interval_seconds < 5.0:
            return poll_interval_seconds
        max_wait = 900.0
        try:
            settings = self.config.load_settings()
        except Exception:
            return poll_interval_seconds
        if not isinstance(settings, dict):
            return poll_interval_seconds
        if self.db_owner is not None:
            try:
                if repository.get_active_run(self.db_owner, "youtube") is not None:
                    return poll_interval_seconds
            except Exception:
                return poll_interval_seconds
        now = datetime.now(timezone.utc)
        candidates: List[float] = []
        sched = settings.get("schedule") or {}
        if isinstance(sched, dict) and sched.get("automatic_enabled", True):
            tz_name = str(sched.get("timezone", "America/New_York"))
            time_str = str(sched.get("youtube_time", "09:30"))
            last_date = (settings.get("youtube") or {}).get("last_automatic_date")
            if is_schedule_due(time_str, tz_name, last_date, now):
                return poll_interval_seconds
            nxt = get_next_scheduled_time(time_str, tz_name, last_date, now)
            candidates.append(max(1.0, (nxt.astimezone(timezone.utc) - now).total_seconds()))
        if self.db_owner is not None:
            try:
                for sql in (
                    "SELECT min(retry_after) FROM videos WHERE retry_after IS NOT NULL AND transcript_status NOT IN ('complete','fetching')",
                    "SELECT min(retry_after) FROM youtube_channels WHERE enabled AND retry_after IS NOT NULL",
                ):
                    row = self.db_owner.execute(sql).fetchone()
                    dt = row[0] if row else None
                    if isinstance(dt, datetime):
                        if dt.tzinfo is None:
                            dt = dt.replace(tzinfo=timezone.utc)
                        candidates.append(max(1.0, (dt.astimezone(timezone.utc) - now).total_seconds()))
            except Exception:
                pass
        return min(max_wait, min(candidates)) if candidates else max_wait

    def _next_watchdog_delay(self, poll_interval_seconds: float, active_x: bool) -> float:
        """Run watchdog every poll_interval_seconds during active X runs; sleep when idle."""
        if active_x or poll_interval_seconds < 5.0:
            return poll_interval_seconds
        try:
            settings = self.config.load_settings()
        except Exception:
            return poll_interval_seconds
        if not isinstance(settings, dict):
            return poll_interval_seconds
        sched = settings.get("schedule") or {}
        if isinstance(sched, dict) and sched.get("automatic_enabled", True):
            tz_name = str(sched.get("timezone", "America/New_York"))
            time_str = str(sched.get("x_time", "09:00"))
            last_date = (settings.get("x") or {}).get("last_automatic_date")
            now = datetime.now(timezone.utc)
            nxt = get_next_scheduled_time(time_str, tz_name, last_date, now)
            return min(900.0, max(1.0, (nxt.astimezone(timezone.utc) - now).total_seconds()))
        return 900.0

    def get_db(self) -> Any:
        return self.db_owner

    def recover_interrupted_runs(self, db: Optional[Any] = None) -> List[str]:
        target_db = db or self.db_owner
        if target_db is None:
            return []
        return recover_interrupted_runs(target_db)

    def prepare_automatic_attempt(
        self, source: str, date_str: Optional[str] = None, db: Optional[Any] = None
    ) -> str:
        target_db = db or self.db_owner
        if target_db is None:
            raise RuntimeError("No database available for scheduler.")
        return prepare_automatic_attempt(target_db, self.config, source, date_str)

    def execute_manual_run(self, source: str, db: Optional[Any] = None) -> Dict[str, Any]:
        target_db = db or self.db_owner
        if target_db is None:
            raise RuntimeError("No database available for scheduler.")
        return execute_manual_run(target_db, self.config, source)

    def pause_run(self, run_id: str, db: Optional[Any] = None) -> Dict[str, Any]:
        target_db = db or self.db_owner
        if target_db is None:
            raise RuntimeError("No database available for scheduler.")
        return pause_run(target_db, run_id)

    def resume_run(self, run_id: str, db: Optional[Any] = None, recovery: bool = False) -> Dict[str, Any]:
        target_db = db or self.db_owner
        if target_db is None:
            raise RuntimeError("No database available for scheduler.")
        return resume_run(target_db, run_id, recovery=recovery)

    def cancel_run(self, run_id: str, db: Optional[Any] = None) -> Dict[str, Any]:
        target_db = db or self.db_owner
        if target_db is None:
            raise RuntimeError("No database available for scheduler.")
        return cancel_run(target_db, run_id)

    def is_source_due(
        self, source: str, current_time: Optional[datetime] = None
    ) -> bool:
        """Check if automatic schedule for source ('x' or 'youtube') is currently due."""
        settings = self.config.load_settings()
        sched = settings.get("schedule", {})
        if not sched.get("automatic_enabled", True):
            return False

        tz_name = sched.get("timezone", "America/New_York")
        if source == "x":
            time_str = sched.get("x_time", "09:00")
            last_date = settings.get("x", {}).get("last_automatic_date")
        elif source == "youtube":
            time_str = sched.get("youtube_time", "09:30")
            last_date = settings.get("youtube", {}).get("last_automatic_date")
        else:
            return False

        return is_schedule_due(time_str, tz_name, last_date, current_time)

    def trigger_scheduled_youtube_if_due(
        self, youtube_pipeline_func: Any, db: Optional[Any] = None
    ) -> Optional[str]:
        """Check YouTube schedule and execute pipeline if due."""
        if not self.is_source_due("youtube"):
            return None

        target_db = db or self.db_owner
        if target_db is None:
            return None

        if repository.get_active_run(target_db, "youtube"):
            return None

        try:
            run_id = self.prepare_automatic_attempt("youtube", db=target_db)
        except ScheduleDateAlreadyConsumedError:
            return None
        except Exception as exc:
            logger.error(f"Failed to prepare YouTube automatic attempt: {exc}")
            _record_scheduler_error(target_db, "SCHEDULE_PREP_FAILED",
                                    f"Failed to prepare YouTube automatic attempt: {exc}", exc=exc)
            return None

        logger.info(f"Triggering scheduled YouTube attempt with run_id {run_id}")
        try:
            complete_youtube_run(target_db, run_id, youtube_pipeline_func, should_stop=self._stop_event.is_set)
            return run_id
        except RunShutdown:
            return run_id
        except Exception as exc:
            logger.error(f"YouTube scheduled pipeline execution error: {exc}")
            _record_scheduler_error(target_db, "YOUTUBE_SCHEDULED_RUN_FAILED",
                                    f"YouTube scheduled pipeline execution error: {exc}", exc=exc,
                                    item_id=run_id, item_kind="run")
            with target_db.transaction():
                run = repository.get_run(target_db, run_id) or {}
                if run.get("status") == "running":
                    repository.update_run_status(
                        target_db,
                        run_id=run_id,
                        status="failed",
                        stop_reason=str(exc),
                        finished_at=datetime.now(timezone.utc),
                    )
            return run_id

    def start_background_runner(
        self, youtube_pipeline_func: Any, poll_interval_seconds: float = 30.0, backup_func: Optional[Any] = None
    ) -> None:
        """Start background runner checking independent schedule and triggering YouTube pipeline."""
        with self._lock:
            if any(thread is not None and thread.is_alive() for thread in
                   (self._runner_thread, self._watchdog_thread, self._backup_thread)):
                if self._stop_event.is_set():
                    raise RuntimeError("Scheduler producers are still stopping.")
                return
            self._stop_event.clear()

            def _watchdog_loop():
                while not self._stop_event.is_set():
                    self._watchdog_wake.clear()
                    active_x = False
                    if self.db_owner is not None:
                        try:
                            active_x = repository.get_active_run(self.db_owner, "x") is not None
                        except Exception:
                            active_x = False
                    if active_x:
                        try:
                            expire_overdue_x_runs(self.db_owner)
                        except Exception as exc:
                            logger.exception('X collector deadline check failed')
                            _record_scheduler_error(self.db_owner, 'X_DEADLINE_CHECK_FAILED',
                                                    'X collector deadline check failed', exc=exc)
                        try:
                            detect_stalled_x_runs(self.db_owner)
                        except Exception as exc:
                            logger.exception('X progress stall check failed')
                            _record_scheduler_error(self.db_owner, 'X_STALL_CHECK_FAILED',
                                                    'X progress stall check failed', exc=exc)
                    try:
                        trace_missed_x_runs(self.db_owner, self.config)
                    except Exception as exc:
                        logger.exception('G6 missed-run trace failed')
                        _record_scheduler_error(self.db_owner, 'X_MISSED_RUN_TRACE_FAILED',
                                                'G6 missed-run trace failed', exc=exc)
                    if self._stop_event.is_set():
                        break
                    self._watchdog_wake.wait(self._next_watchdog_delay(poll_interval_seconds, active_x))

            # YouTube work can block the scheduling loop; recovery must remain independent.
            self._watchdog_thread = threading.Thread(target=_watchdog_loop, name='TweetIntelligence-XWatchdog', daemon=True)
            self._watchdog_thread.start()

            if backup_func is not None:
                def _backup_loop():
                    while not self._stop_event.is_set():
                        try:
                            backup_func()
                        except Exception as exc:
                            logger.exception('Daily backup failed; retrying after15minutes')
                            _record_scheduler_error(self.db_owner, 'BACKUP_FAILED',
                                                    'Daily backup failed; retrying after 15 minutes', exc=exc)
                        self._stop_event.wait(15 * 60)
                self._backup_thread = threading.Thread(target=_backup_loop, name='TweetIntelligence-Backup', daemon=True)
                self._backup_thread.start()

            def _loop():
                while not self._stop_event.is_set():
                    self._wake_event.clear()
                    try:
                        from .youtube_retries import dispatch_due
                        # Recreate only the lost driver. The durable pause is kept;
                        # no acquisition occurs until an explicit Resume succeeds.
                        held = repository.get_active_run(self.db_owner, 'youtube')
                        coverage = (held or {}).get('coverage') or {}
                        if held and held['status'] == 'paused' and coverage.get('collector_pause', {}).get('worker_lost'):
                            while (repository.get_run(self.db_owner, held['run_id']) or {}).get('status') == 'paused':
                                if self._stop_event.wait(0.25):
                                    return
                            current = repository.get_run(self.db_owner, held['run_id']) or {}
                            if current.get('status') == 'running':
                                queue = coverage.get('youtube_channels') or {}
                                retry = coverage.get('youtube_retry') or {}
                                pending = [cid for cid in queue.get('requested', []) if cid not in queue.get('processed', [])]
                                selected = pending if 'requested' in queue else retry.get('channel_ids') or None
                                complete_youtube_run(self.db_owner, held['run_id'], youtube_pipeline_func,
                                    channel_ids=selected, video_ids=None if retry.get('channel_ids') else retry.get('video_ids'),
                                    initial_counts=current.get('counts'), should_stop=self._stop_event.is_set)
                            if self._stop_event.is_set():
                                break
                        dispatch_due(self.db_owner,self.config,youtube_pipeline_func, should_stop=self._stop_event.is_set)
                        if self._stop_event.is_set():
                            break
                        self.trigger_scheduled_youtube_if_due(youtube_pipeline_func)
                    except Exception as e:
                        logger.error(f"Scheduler background runner error: {e}")
                    if self._stop_event.is_set():
                        break
                    self._wake_event.wait(self._next_schedule_delay(poll_interval_seconds))

            self._runner_thread = threading.Thread(
                target=_loop, name="TweetIntelligence-Scheduler", daemon=True
            )
            self._runner_thread.start()
            logger.info("Scheduler background runner started.")

    def stop_background_runner(self) -> bool:
        """Request shutdown; retain every live handle until its producer exits."""
        with self._lock:
            self._stop_event.set()
            self._wake_event.set()
            self._watchdog_wake.set()
            deadline = time_module.monotonic() + 5.0
            for attribute in ('_runner_thread', '_watchdog_thread', '_backup_thread'):
                thread = getattr(self, attribute)
                if thread is None:
                    continue
                thread.join(timeout=max(0.0, deadline - time_module.monotonic()))
                if not thread.is_alive():
                    setattr(self, attribute, None)
            drained = all(getattr(self, attribute) is None for attribute in
                          ('_runner_thread', '_watchdog_thread', '_backup_thread'))
            if drained:
                logger.info("Scheduler producers stopped.")
            else:
                logger.warning("Scheduler producers are still stopping; storage must remain open.")
            return drained
