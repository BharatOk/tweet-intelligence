#!/usr/bin/env python
"""Deterministic X-soak driver (no LLM, no model quota).

Run by Windows Task Scheduler every 5 minutes. Implements exactly one pass of
docs/X-SOAK-WATCHDOG.md using the t3 CLI, which is a carrier proven to work
(whereas T3 `thread:project:` scheduled runs fail instantly -- see
project intelligence / Area A 2026-11-19).

Hard rules:
  * single-flight: only ONE continuation may ever be in flight. The claim
    marker (awaitingCycle + stateVersion) is written BEFORE the send, and the
    whole pass holds an exclusive lock file.
  * never interrupt/cancel the child, never touch the browser, Core, or x.com.
  * every pass appends exactly one journal line (silence is an alert).
  * all timestamps UTC.

Exit code is always 0 so Task Scheduler never marks the job failed for a
routine no-op.
"""

import datetime
import io
import json
import os
import subprocess
import sys
import tempfile

ROOT = r"C:\Users\mohit\OneDrive\Documents\Tweet Intelligence"
T3 = r"C:\Users\mohit\.t3\bin\t3.cmd"
CHILD = (
    "thread:delegated-task:command%3Amcp%3A1d2ed0f1-4406-4902-84fe-09b1104e1499"
    "%3Adelegate-task%3A70170a13-d8ed-472f-b795-4cfe03de32c4"
)

DOCS = os.path.join(ROOT, "docs")
CLAIM = os.path.join(DOCS, "X-SOAK-CLAIM.json")
STATE = os.path.join(DOCS, "X-SOAK-STATE.json")
JOURNAL = os.path.join(DOCS, "X-SOAK-JOURNAL.jsonl")
CYCLE = os.path.join(DOCS, "X-SOAK-CYCLE-PROMPT.md")
LOCK = os.path.join(DOCS, ".soak-driver.lock")

LOG_DIR = os.path.join(os.environ.get("TEMP", r"C:\Users\mohit\AppData\Local\Temp"), "opencode")
LOG = os.path.join(LOG_DIR, "soak-driver.jsonl")

# D-071 (2026-11-19): no hours/days-away dependencies. The Windows task ticks
# every 5 min (PT5M); that tick is the natural short cooldown. Gate at 0 so a
# cycle dispatches on the next tick whenever the child is idle -> ~5-min cadence.
# Single-flight guards (active run / pending / awaitingCycle) still prevent overlap.
IDLE_GATE_MIN = 0.0
LOCK_STALE_SEC = 15 * 60
SHOW_TIMEOUT = 180
SEND_TIMEOUT = 300


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond:06d}Z"


def parse_ts(value):
    if not value:
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        dt = datetime.datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc)


def load_json(path):
    with io.open(path, "r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def atomic_write_json(path, obj):
    directory = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".tmp-", suffix=".json")
    os.close(fd)
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(obj, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(tmp, path)


def append_line(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(obj, ensure_ascii=False) + "\n")


def log(**fields):
    payload = {"ts": iso(now_utc()), "driver": "windows-task-scheduler"}
    payload.update(fields)
    try:
        append_line(LOG, payload)
    except Exception:
        pass


def journal(event, branch, **extra):
    payload = {"ts": iso(now_utc()), "event": event, "branch": branch,
               "driver": "windows-task-scheduler"}
    payload.update(extra)
    append_line(JOURNAL, payload)


def acquire_lock():
    """Exclusive lock; steals a stale lock older than LOCK_STALE_SEC."""
    for attempt in (1, 2):
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, iso(now_utc()).encode("ascii"))
            os.close(fd)
            return True
        except FileExistsError:
            try:
                age = now_utc().timestamp() - os.path.getmtime(LOCK)
            except OSError:
                age = LOCK_STALE_SEC + 1
            if age > LOCK_STALE_SEC and attempt == 1:
                try:
                    os.remove(LOCK)
                except OSError:
                    return False
                continue
            return False
    return False


def release_lock():
    try:
        os.remove(LOCK)
    except OSError:
        pass


def read_child():
    """Authoritative child state via the t3 CLI (read-only)."""
    result = subprocess.run(
        [T3, "thread", "show", CHILD, "--json"],
        capture_output=True, text=True, timeout=SHOW_TIMEOUT,
        encoding="utf-8", errors="replace",
    )
    if result.returncode != 0:
        raise RuntimeError(f"thread show exit {result.returncode}: {(result.stderr or result.stdout)[:400]}")
    data = json.loads(result.stdout)
    thread = data.get("thread") if isinstance(data, dict) else None
    if not isinstance(thread, dict):
        raise RuntimeError(f"unexpected thread show payload: {str(result.stdout)[:300]}")
    return {
        "status": thread.get("status"),
        "activeRunId": thread.get("activeRunId"),
        "pendingRequestCount": thread.get("pendingRequestCount") or 0,
        "runCount": thread.get("runCount"),
        "latestRunId": thread.get("latestRunId"),
        "model": thread.get("model"),
    }


def send_cycle():
    """Send the cycle prompt from a file via stdin; returns (run_id, raw)."""
    with io.open(CYCLE, "r", encoding="utf-8-sig") as handle:
        message = handle.read()
    if not message.strip():
        raise RuntimeError("cycle prompt file is empty")
    result = subprocess.run(
        [T3, "thread", "send", CHILD, "-", "--json"],
        input=message, capture_output=True, text=True, timeout=SEND_TIMEOUT,
        encoding="utf-8", errors="replace",
    )
    raw = (result.stdout or "").strip()
    if result.returncode != 0:
        raise RuntimeError(f"thread send exit {result.returncode}: {(result.stderr or raw)[:500]}")
    run_id = None
    try:
        payload = json.loads(raw)
        if isinstance(payload, dict):
            for key in ("runId", "run_id", "id", "activeRunId"):
                if isinstance(payload.get(key), str):
                    run_id = payload[key]
                    break
    except Exception:
        pass
    return run_id, raw[:500]


def main():
    started = now_utc()

    if not acquire_lock():
        log(action="skip", reason="lock_held", now=iso(started))
        return 0

    try:
        claim = load_json(CLAIM)
        state = load_json(STATE)

        child = read_child()
        status = child["status"]
        active = child["activeRunId"]
        pending = child["pendingRequestCount"]

        finished = parse_ts(claim.get("lastCycleFinishedAt"))
        heartbeat = parse_ts(claim.get("lastHeartbeatAt"))
        delta_min = None
        if finished is not None:
            delta_min = round((started - finished).total_seconds() / 60.0, 1)
        beat_min = None
        if heartbeat is not None:
            beat_min = round((started - heartbeat).total_seconds() / 60.0, 1)

        common = {
            "now": iso(started),
            "delta_since_lastCycleFinished_min": delta_min,
            "heartbeat_age_min": beat_min,
            "status": status,
            "activeRunId": active,
            "pendingRequestCount": pending,
            "stateVersion": claim.get("stateVersion"),
        }

        # 1. terminal -- only if the main agent deliberately marked COMPLETE
        if str(state.get("status")) == "COMPLETE":
            journal("watchdog_pass", "terminal", **common)
            log(action="pass", branch="terminal", **common)
            return 0

        # 2. a run is in flight
        if active or status == "running":
            branch = "healthy_active"
            if beat_min is not None and beat_min > 30:
                branch = "stalled_active"
            journal("watchdog_pass", branch, **common)
            log(action="pass", branch=branch, **common)
            return 0

        # 3. something already queued but not started
        if pending and pending > 0:
            journal("watchdog_pass", "queued", **common)
            log(action="pass", branch="queued", **common)
            return 0

        # 4. explicit quota backoff
        paused_until = parse_ts(claim.get("quotaPausedUntil"))
        if paused_until is not None and started < paused_until:
            common["quotaPausedUntil"] = iso(paused_until)
            journal("watchdog_pass", "quota_paused", **common)
            log(action="pass", branch="quota_paused", **common)
            return 0

        # 5. failed run left the guard held -> clear it, do not re-queue same pass
        if status == "failed" and claim.get("awaitingCycle"):
            claim["awaitingCycle"] = False
            claim["queuedRunId"] = None
            claim["lastHeartbeatAt"] = iso(started)
            claim["stateVersion"] = int(claim.get("stateVersion") or 0) + 1
            atomic_write_json(CLAIM, claim)
            journal("watchdog_pass", "failed_recovery", **common)
            log(action="pass", branch="failed_recovery", **common)
            return 0

        # 6. single-trigger guard / stale-await recovery (checkpoint-hijack class)
        if claim.get("awaitingCycle"):
            def _ordinal(rid):
                try:
                    return int(str(rid).rsplit(":ordinal:", 1)[1])
                except Exception:
                    return -1

            latest_ord = _ordinal(child.get("latestRunId"))
            if latest_ord < 0:
                latest_ord = int(child.get("runCount") or -1)
            queued_ord = _ordinal(claim.get("queuedRunId"))  # None/crash-window -> -1

            # Only hold if the dispatched run has not even been created/consumed.
            # awaitingCycle=True proves step 1 never ran (no cycle_finished possible).
            if latest_ord < 0 or latest_ord < queued_ord:
                journal("watchdog_pass", "guard_held", **common)
                log(action="pass", branch="guard_held", **common)
                return 0

            # Dispatched run WAS consumed but the guard stayed held (checkpoint hijack).
            # Clear atomically, then fall through to 7/8 to re-dispatch in this same
            # pass; branch 8 re-reads the claim = second single-flight layer.
            claim["awaitingCycle"] = False
            claim["currentRunId"] = None
            claim["queuedRunId"] = None
            claim["lastHeartbeatAt"] = iso(started)
            claim["stateVersion"] = int(claim.get("stateVersion") or 0) + 1
            atomic_write_json(CLAIM, claim)
            journal("watchdog_pass", "stale_await_recovery", **common)
            log(action="pass", branch="stale_await_recovery", **common)
            # fall through -> idle gate (7) -> re-dispatch (8)

        # 7. idle gate
        if delta_min is None:
            journal("watchdog_pass", "driver_error", note="no lastCycleFinishedAt", **common)
            log(action="pass", branch="driver_error", note="no lastCycleFinishedAt", **common)
            return 0
        if delta_min < IDLE_GATE_MIN:
            journal("watchdog_pass", "too_soon", **common)
            log(action="pass", branch="too_soon", **common)
            return 0

        # 8. queue exactly one cycle: marker BEFORE the send (single-flight)
        claim = load_json(CLAIM)
        if claim.get("awaitingCycle") or claim.get("currentRunId"):
            journal("watchdog_pass", "guard_held", note="re-read before send", **common)
            log(action="pass", branch="guard_held", note="re-read", **common)
            return 0

        claim["awaitingCycle"] = True
        claim["queuedRunId"] = None
        claim["lastHeartbeatAt"] = iso(started)
        claim["stateVersion"] = int(claim.get("stateVersion") or 0) + 1
        atomic_write_json(CLAIM, claim)

        try:
            run_id, raw = send_cycle()
        except Exception as exc:
            claim = load_json(CLAIM)
            claim["awaitingCycle"] = False
            claim["queuedRunId"] = None
            claim["stateVersion"] = int(claim.get("stateVersion") or 0) + 1
            atomic_write_json(CLAIM, claim)
            journal("watchdog_send_failed", "driver_error", error=str(exc)[:400], **common)
            log(action="pass", branch="driver_error", error=str(exc)[:400], **common)
            return 0

        claim = load_json(CLAIM)
        claim["queuedRunId"] = run_id or claim.get("queuedRunId")
        atomic_write_json(CLAIM, claim)
        journal("watchdog_queued", "cycle_dispatched", runId=run_id, send=raw, **common)
        log(action="pass", branch="cycle_dispatched", runId=run_id, **common)
        return 0
    except Exception as exc:  # never let the scheduler see a crash traceback
        try:
            journal("watchdog_driver_error", "driver_error", error=str(exc)[:400])
            log(action="pass", branch="driver_error", error=str(exc)[:400])
        except Exception:
            pass
        return 0
    finally:
        release_lock()


if __name__ == "__main__":
    sys.exit(main())
