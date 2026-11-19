#!/usr/bin/env python
"""Deterministic post-drain restore + one-shot embedding backfill.

Run by Windows Task Scheduler every 10 minutes. T3 scheduled tasks cannot be
used as carriers (see D-070 / Area A). This is intentionally NOT a model-driven
agent: it performs only the two HTTP steps already prescribed by the exit plan,
each guarded by a durable marker so it can never run twice.

Steps, only when the processable box backlog is empty (pending==0 AND waiting==0):
  1. PUT /v1/settings  {"llm":{"provider":"http","model":"gemini-4-hydrogen"}}
  2. POST /v1/maintenance/backfill-embeddings  (no body, idempotent by design)

Honest terminal rows (needs_attention>0) are a genuinely-bad item surfaced by the
queue, not unfinished work. They are journaled/reported, never requeued, and never
block the chain: requiring needs_attention==0 would deadlock forever because the
worker never picks terminal rows (D-070 counsel, confidence 9.5).

The memory ceiling step-down is deliberately NOT automated: it needs a clean
backup + build + restart with measured numbers and stays a main-agent action.
Never opens production DuckDB directly; Core is the only writer.
"""

import datetime
import io
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request

ROOT = r"C:\Users\mohit\OneDrive\Documents\Tweet Intelligence"
BASE = "http://127.0.0.1:3010"
STATE = os.path.join(ROOT, "docs", "POST-DRAIN-STATE.json")
JOURNAL = os.path.join(ROOT, "docs", "POST-DRAIN-JOURNAL.jsonl")
LOCK = os.path.join(ROOT, "docs", ".post-drain.lock")

LOG_DIR = os.path.join(os.environ.get("TEMP", r"C:\Users\mohit\AppData\Local\Temp"), "opencode")
LOG = os.path.join(LOG_DIR, "post-drain-chain.jsonl")
HTTP_TIMEOUT = 60


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def iso(dt=None):
    dt = dt or now_utc()
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond:06d}Z"


def load_json(path, default):
    if not os.path.exists(path):
        return dict(default)
    try:
        with io.open(path, "r", encoding="utf-8-sig") as handle:
            return json.load(handle)
    except Exception:
        return dict(default)


def atomic_write_json(path, obj):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-", suffix=".json")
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
    payload = {"ts": iso(), "driver": "windows-task-scheduler"}
    payload.update(fields)
    try:
        append_line(LOG, payload)
    except Exception:
        pass


def journal(event, **extra):
    payload = {"ts": iso(), "event": event, "driver": "windows-task-scheduler"}
    payload.update(extra)
    append_line(JOURNAL, payload)


def acquire_lock():
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, iso().encode("ascii"))
        os.close(fd)
        return True
    except FileExistsError:
        try:
            age = now_utc().timestamp() - os.path.getmtime(LOCK)
        except OSError:
            age = 0
        if age > 15 * 60:
            try:
                os.remove(LOCK)
                return acquire_lock()
            except OSError:
                return False
        return False


def release_lock():
    try:
        os.remove(LOCK)
    except OSError:
        pass


def request(method, path, payload=None):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        BASE + path,
        data=body,
        method=method,
        headers={"Content-Type": "application/json"} if body else {},
    )
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as response:
        raw = response.read().decode("utf-8", "replace")
    try:
        return json.loads(raw)
    except Exception:
        return {"raw": raw[:500]}


def main():
    if not acquire_lock():
        log(action="skip", reason="lock_held")
        return 0
    try:
        status = request("GET", "/v1/llm/status")
        data = status.get("data", {}) if isinstance(status, dict) else {}
        queue = (data.get("queue") or {}).get("boxes") or {}
        pending = queue.get("pending")
        waiting = queue.get("waiting")
        attention = queue.get("needs_attention")
        gate = data.get("provider_gate") or {}
        paused = gate.get("paused")

        if pending is None or waiting is None:
            journal("chain_wait", reason="no_box_status", pending=pending, waiting=waiting)
            return 0
        # Only processable work gates the drain. Terminal rows are honest surfacings
        # that the worker will never pick; requiring needs_attention==0 deadlocks.
        if pending > 0 or waiting > 0 or paused or not data.get("worker_alive"):
            log(action="wait", pending=pending, waiting=waiting, terminal=attention,
                paused=paused, worker_alive=data.get("worker_alive"))
            return 0

        state = load_json(STATE, {"settings_restored_at": None, "backfill_submitted_at": None})

        if attention and not state.get("terminal_rows_reported"):
            state["terminal_rows_reported"] = iso()
            state["terminal_count_at_drain"] = attention
            state["terminal_last_error"] = str(data.get("last_error"))[:400]
            atomic_write_json(STATE, state)
            journal("terminal_rows_reported", terminal_count=attention,
                    last_error=str(data.get("last_error"))[:300],
                    note="honest terminal rows left untouched, never requeued")
            log(action="terminal_rows_reported", terminal_count=attention)

        if not state.get("settings_restored_at"):
            try:
                request("PUT", "/v1/settings", {"llm": {
                    "provider": "http", "model": "gemini-4-hydrogen"}})
                settings = request("GET", "/v1/settings")
                llm = (settings.get("data") or {}).get("llm") or {}
                if llm.get("provider") != "http" or llm.get("model") != "gemini-4-hydrogen":
                    raise RuntimeError(f"settings did not stick: {llm.get('provider')}/{llm.get('model')}")
                state["settings_restored_at"] = iso()
                atomic_write_json(STATE, state)
                journal("settings_restored", provider="http", model="gemini-4-hydrogen")
                log(action="settings_restored")
            except Exception as exc:
                journal("settings_restore_failed", error=str(exc)[:400])
                log(action="settings_restore_failed", error=str(exc)[:400])
                return 0

        if not state.get("backfill_submitted_at"):
            try:
                result = request("POST", "/v1/maintenance/backfill-embeddings")
                state["backfill_submitted_at"] = iso()
                state["backfill_result"] = str(result)[:800]
                atomic_write_json(STATE, state)
                journal("backfill_submitted", result=str(result)[:500])
                log(action="backfill_submitted", result=str(result)[:300])
            except Exception as exc:
                journal("backfill_submit_failed", error=str(exc)[:400])
                log(action="backfill_submit_failed", error=str(exc)[:400])
                return 0

        if not state.get("ceiling_note_written"):
            state["ceiling_note_written"] = iso()
            state["ceiling_status"] = "PENDING main-agent measured step-down 512->384->256 (backup+build+restart)"
            atomic_write_json(STATE, state)
            journal("ceiling_pending", note=state["ceiling_status"])
        return 0
    except Exception as exc:
        try:
            journal("chain_error", error=str(exc)[:400])
            log(action="chain_error", error=str(exc)[:400])
        except Exception:
            pass
        return 0
    finally:
        release_lock()


if __name__ == "__main__":
    sys.exit(main())
