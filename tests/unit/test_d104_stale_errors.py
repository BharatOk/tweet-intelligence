"""D-104 / OF-195: derived, zero-write 'stale' marking of the error ledger.

A stale row is unresolved AND not on an active/latest run per source - the same
set /v1/status uses for actionable_unresolved. Stale is a read-only derivation:
no ledger writes, no new mutation endpoint, no suppression of live defects.
"""
import asyncio
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from backend.tweet_intelligence import mcp_research_tools, mcp_server, repository
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.core import _error_is_stale, _live_error_run_ids, create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner

NOW = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)
OLD = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)


def _err(code, resolved=False):
    return {
        "code": code,
        "message": f"message for {code}",
        "source": "scheduler",
        "resolved": resolved,
        "retryable": True,
        "first_seen_at": OLD.isoformat(),
        "last_seen_at": OLD.isoformat(),
    }


def _seed(db):
    """Two live runs, one old terminal run, one unresolved sentinel bucket."""
    repository.create_run(db, "run_live_x", "x", status="running", started_at=NOW,
                           errors=[_err("LIVE_X")])
    repository.create_run(db, "run_live_y", "youtube", status="running", started_at=NOW,
                           errors=[_err("LIVE_Y")])
    repository.create_run(db, "run_old_x", "x", status="failed", started_at=OLD,
                           finished_at=OLD + timedelta(hours=1),
                           errors=[_err("OLD_X"), _err("RESOLVED_OLD", resolved=True)])
    repository.record_error(db, {
        "source": "llm", "code": "SENTINEL_LLM",
        "message": "historical llm failure", "retryable": True,
    }, facet="llm")


def _live_ids(db):
    return _live_error_run_ids(
        repository.get_active_runs(db),
        {
            "x": repository.get_latest_run(db, "x"),
            "youtube": repository.get_latest_run(db, "youtube"),
        },
    )


def _by_code(db):
    return {e["code"]: e for e in repository.list_errors(db) if isinstance(e, dict) and "code" in e}


class D104StaleErrors(unittest.TestCase):
    def setUp(self):
        self.db = DatabaseOwner(':memory:')
        self.db.init_schema()
        self.tmp = tempfile.TemporaryDirectory(prefix="d104_stale_")
        self.app = create_app(
            db_owner=self.db,
            config_manager=ConfigManager(Path(self.tmp.name) / "settings.json"),
        )
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()
        self.db.close()

    # (a) active / latest run -> stale False
    def test_a_error_on_active_or_latest_run_is_not_stale(self):
        _seed(self.db)
        live_ids = _live_ids(self.db)
        by_code = _by_code(self.db)
        self.assertFalse(_error_is_stale(by_code["LIVE_X"], live_ids), "active x run")
        self.assertFalse(_error_is_stale(by_code["LIVE_Y"], live_ids), "active youtube run")

        # No active run: the source's latest run still counts as live.
        db2 = DatabaseOwner(':memory:')
        db2.init_schema()
        try:
            repository.create_run(db2, "run_latest_x", "x", status="failed", started_at=NOW,
                                   finished_at=NOW + timedelta(minutes=5), errors=[_err("LATEST_X")])
            repository.create_run(db2, "run_old_x", "x", status="failed", started_at=OLD,
                                   finished_at=OLD + timedelta(minutes=5), errors=[_err("OLD_X")])
            live2 = _live_ids(db2)
            self.assertEqual(live2, {"run_latest_x"})
            self.assertFalse(_error_is_stale(_by_code(db2)["LATEST_X"], live2))
        finally:
            db2.close()

    # (b) old terminal run -> stale True
    def test_b_error_on_old_terminal_run_is_stale(self):
        _seed(self.db)
        live_ids = _live_ids(self.db)
        self.assertIn("run_old_x", {e["run_id"] for e in repository.list_errors(self.db)})
        self.assertNotIn("run_old_x", live_ids)
        self.assertTrue(_error_is_stale(_by_code(self.db)["OLD_X"], live_ids))

    # (c) resolved -> stale False regardless of run
    def test_c_resolved_error_is_never_stale(self):
        _seed(self.db)
        live_ids = _live_ids(self.db)
        resolved_old = _by_code(self.db)["RESOLVED_OLD"]
        self.assertEqual(resolved_old["run_id"], "run_old_x")
        self.assertFalse(_error_is_stale(resolved_old, live_ids))

    # (d) sentinel system:<facet> row -> stale True
    def test_d_sentinel_system_facet_row_is_stale(self):
        _seed(self.db)
        sentinel = _by_code(self.db)["SENTINEL_LLM"]
        self.assertEqual(sentinel["run_id"], "system:llm")
        self.assertNotIn("system:llm", _live_ids(self.db))
        self.assertTrue(_error_is_stale(sentinel, _live_ids(self.db)))

    # (e) /v1/errors response: additive stale field + counts
    def test_e_v1_errors_response_includes_stale_fields_and_counts(self):
        _seed(self.db)
        data = self.client.get("/v1/errors?limit=50").json()["data"]
        self.assertEqual(data["total"], 5)
        self.assertEqual(data["stale_total"], 2)
        self.assertIn("has_more", data)
        stale_by_code = {item["code"]: item["stale"] for item in data["items"]}
        self.assertEqual(stale_by_code, {
            "LIVE_X": False,
            "LIVE_Y": False,
            "OLD_X": True,
            "RESOLVED_OLD": False,
            "SENTINEL_LLM": True,
        })
        # Filtered reads still carry run_id + a correct stale flag (additive only).
        filtered = self.client.get("/v1/errors?run_id=run_live_x&limit=10").json()["data"]
        self.assertEqual(len(filtered["items"]), 1)
        self.assertEqual(filtered["items"][0]["run_id"], "run_live_x")
        self.assertFalse(filtered["items"][0]["stale"])

    # (f) /v1/status ledger_stale count
    def test_f_v1_status_ledger_stale_count(self):
        _seed(self.db)
        counts = self.client.get("/v1/status").json()["data"]["error_counts"]
        self.assertEqual(counts["ledger_total"], 5)
        self.assertEqual(counts["ledger_unresolved"], 4)  # all unresolved, honest
        self.assertEqual(counts["ledger_stale"], 2)
        self.assertEqual(counts["actionable_unresolved"], 2)  # unchanged

    # (g) MCP errors() marks stale rows
    def test_g_mcp_errors_marks_stale_rows(self):
        _seed(self.db)
        previous = mcp_server._ACTIVE_DB
        try:
            mcp_server.set_active_db(self.db)
            text = asyncio.run(mcp_research_tools.errors(unresolved_only=False))
        finally:
            mcp_server.set_active_db(previous)

        self.assertIn("2 stale", text)
        self.assertIn("UNRESOLVED [stale]", text)
        self.assertIn("OLD_X: message for OLD_X", text)
        self.assertIn("SENTINEL_LLM: historical llm failure", text)
        self.assertIn("- [UNRESOLVED] [scheduler] LIVE_X: message for LIVE_X", text)
        self.assertIn("- [resolved] [scheduler] RESOLVED_OLD", text)

        # Optional filter narrows to just the stale rows.
        try:
            mcp_server.set_active_db(self.db)
            stale_only = asyncio.run(mcp_research_tools.errors(stale_only=True))
        finally:
            mcp_server.set_active_db(previous)
        self.assertIn("OLD_X", stale_only)
        self.assertIn("SENTINEL_LLM", stale_only)
        self.assertNotIn("LIVE_X", stale_only)

    # (h) stale rows are NOT hidden by default
    def test_h_stale_rows_not_hidden_by_default(self):
        _seed(self.db)
        previous = mcp_server._ACTIVE_DB
        try:
            mcp_server.set_active_db(self.db)
            default = asyncio.run(mcp_research_tools.errors())
        finally:
            mcp_server.set_active_db(previous)
        self.assertIn("OLD_X", default)  # default unresolved_only=True still shows stale
        self.assertIn("SENTINEL_LLM", default)
        self.assertIn("UNRESOLVED [stale]", default)
        # And the REST ledger never suppresses them either.
        codes = {item["code"] for item in self.client.get("/v1/errors?limit=50").json()["data"]["items"]}
        self.assertIn("OLD_X", codes)
        self.assertIn("SENTINEL_LLM", codes)


if __name__ == "__main__":
    unittest.main()
