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
from unittest.mock import patch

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

    # (d) sentinel system:<facet> row -> NEVER stale (a fresh facet failure is live)
    def test_d_sentinel_system_facet_row_is_never_stale(self):
        _seed(self.db)
        sentinel = _by_code(self.db)["SENTINEL_LLM"]
        self.assertEqual(sentinel["run_id"], "system:llm")
        self.assertNotIn("system:llm", _live_ids(self.db))
        # Unconditionally non-stale: no run linkage does not mean "no activity".
        self.assertFalse(_error_is_stale(sentinel, _live_ids(self.db)))
        self.assertFalse(_error_is_stale(sentinel, set()))
        # Also false even if a malformed live-id set contained the sentinel.
        self.assertFalse(_error_is_stale(sentinel, {"system:llm"}))
        # End-to-end: REST and MCP both keep the fresh sentinel unmarked.
        data = self.client.get("/v1/errors?limit=50").json()["data"]
        self.assertFalse({i["code"]: i["stale"] for i in data["items"]}["SENTINEL_LLM"])
        previous = mcp_server._ACTIVE_DB
        try:
            mcp_server.set_active_db(self.db)
            text = asyncio.run(mcp_research_tools.errors(unresolved_only=False))
        finally:
            mcp_server.set_active_db(previous)
        self.assertIn("SENTINEL_LLM: historical llm failure", text)
        self.assertFalse(any("SENTINEL_LLM" in line and "[stale]" in line for line in text.splitlines()))

    # (e) /v1/errors response: additive stale field + counts
    def test_e_v1_errors_response_includes_stale_fields_and_counts(self):
        _seed(self.db)
        data = self.client.get("/v1/errors?limit=50").json()["data"]
        self.assertEqual(data["total"], 5)
        self.assertEqual(data["stale_total"], 1)
        self.assertIn("has_more", data)
        stale_by_code = {item["code"]: item["stale"] for item in data["items"]}
        self.assertEqual(stale_by_code, {
            "LIVE_X": False,
            "LIVE_Y": False,
            "OLD_X": True,
            "RESOLVED_OLD": False,
            "SENTINEL_LLM": False,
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
        self.assertEqual(counts["ledger_stale"], 1)  # sentinel is never stale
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

        self.assertIn("1 stale", text)
        self.assertIn("UNRESOLVED [stale]", text)
        self.assertIn("OLD_X: message for OLD_X", text)
        self.assertIn("SENTINEL_LLM: historical llm failure", text)
        self.assertFalse(any("SENTINEL_LLM" in line and "[stale]" in line for line in text.splitlines()))
        self.assertIn("- [UNRESOLVED] [scheduler] LIVE_X: message for LIVE_X", text)
        self.assertIn("- [resolved] [scheduler] RESOLVED_OLD", text)

        # Optional filter narrows to just the stale rows.
        try:
            mcp_server.set_active_db(self.db)
            stale_only = asyncio.run(mcp_research_tools.errors(stale_only=True))
        finally:
            mcp_server.set_active_db(previous)
        self.assertIn("OLD_X", stale_only)
        self.assertNotIn("SENTINEL_LLM", stale_only)  # fresh sentinel is never stale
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

    # (i) fail-open: a live-id derivation error must never mark anything stale.
    def test_i_fail_open_when_live_derivation_raises(self):
        _seed(self.db)
        with patch.object(repository, "get_active_runs", side_effect=OSError("controlled live-id failure")):
            data = self.client.get("/v1/errors?limit=50").json()["data"]
            counts = self.client.get("/v1/status").json()["data"]["error_counts"]
        self.assertTrue(data["items"])
        self.assertTrue(all(item["stale"] is False for item in data["items"]))
        self.assertEqual(data["stale_total"], 0)
        self.assertIsNone(counts["ledger_stale"])

    # (j) scoping: only ledger_stale may be nulled by a stale-derivation failure.
    def test_j_status_honest_counts_survive_stale_derivation_failure(self):
        _seed(self.db)
        from backend.tweet_intelligence import core as core_module
        with patch.object(core_module, "_live_error_run_ids", side_effect=OSError("controlled stale failure")):
            counts = self.client.get("/v1/status").json()["data"]["error_counts"]
        self.assertIsNone(counts["ledger_stale"])
        self.assertEqual(counts["ledger_total"], 5)
        self.assertEqual(counts["ledger_unresolved"], 4)
        self.assertEqual(counts["actionable_unresolved"], 2)

    # (k) a running run with source='all' counts as live for both sources.
    def test_k_all_source_active_run_is_not_stale(self):
        repository.create_run(self.db, "run_all_live", "all", status="running", started_at=NOW,
                              errors=[_err("ALL_SOURCE_LIVE")])
        live_ids = _live_ids(self.db)
        self.assertIn("run_all_live", live_ids)
        self.assertFalse(_error_is_stale(_by_code(self.db)["ALL_SOURCE_LIVE"], live_ids))
        data = self.client.get("/v1/errors?limit=10").json()["data"]
        self.assertEqual(data["stale_total"], 0)
        self.assertFalse(data["items"][0]["stale"])

    # (l) no live runs at all -> every unresolved row is stale (empty run set).
    def test_l_no_live_runs_marks_every_unresolved_row_stale(self):
        rows = [
            {"code": "GHOST_A", "message": "a", "source": "x", "resolved": False,
             "run_id": "run_ghost_a", "first_seen_at": OLD.isoformat()},
            {"code": "GHOST_B", "message": "b", "source": "youtube", "resolved": False,
             "run_id": "run_ghost_b", "first_seen_at": OLD.isoformat()},
            {"code": "RESOLVED_GHOST", "message": "c", "source": "x", "resolved": True,
             "run_id": "run_ghost_a", "first_seen_at": OLD.isoformat()},
        ]
        with patch.object(repository, "get_active_runs", return_value=[]), \
             patch.object(repository, "get_latest_run", return_value=None), \
             patch.object(repository, "list_errors", return_value=rows):
            data = self.client.get("/v1/errors?limit=10").json()["data"]
        self.assertEqual(data["stale_total"], 2)
        stale_by_code = {item["code"]: item["stale"] for item in data["items"]}
        self.assertEqual(stale_by_code, {"GHOST_A": True, "GHOST_B": True, "RESOLVED_GHOST": False})

    # (m) a run_id-filtered historical read marks every returned row stale.
    def test_m_historical_run_id_filter_marks_all_items_stale(self):
        repository.create_run(self.db, "run_newer_x", "x", status="failed", started_at=NOW,
                              finished_at=NOW + timedelta(minutes=5), errors=[_err("NEWER_X")])
        repository.create_run(self.db, "run_hist_x", "x", status="failed", started_at=OLD,
                              finished_at=OLD + timedelta(minutes=5), errors=[_err("HIST_X")])
        data = self.client.get("/v1/errors?run_id=run_hist_x&limit=10").json()["data"]
        self.assertEqual(len(data["items"]), 1)
        self.assertEqual(data["stale_total"], len(data["items"]))
        self.assertTrue(all(item["stale"] for item in data["items"]))

    # (n) MCP fail-open: derivation error -> no row marked [stale].
    def test_n_mcp_fail_open_marks_nothing_stale(self):
        _seed(self.db)
        previous = mcp_server._ACTIVE_DB
        try:
            mcp_server.set_active_db(self.db)
            with patch.object(repository, "get_active_runs", side_effect=OSError("controlled live-id failure")):
                text = asyncio.run(mcp_research_tools.errors(unresolved_only=False))
        finally:
            mcp_server.set_active_db(previous)
        self.assertIn("0 stale", text)
        self.assertNotIn("[stale]", text)
        self.assertIn("OLD_X: message for OLD_X", text)  # still shown, just unmarked

    # (o) duplicate identity across runs must not double-count the ledger.
    def test_o_duplicate_identity_across_runs_keeps_ledger_honest(self):
        repository.create_run(self.db, "run_live_x", "x", status="running", started_at=NOW,
                              errors=[_err("DUP")])
        repository.create_run(self.db, "run_old_x", "x", status="failed", started_at=OLD,
                              finished_at=OLD + timedelta(minutes=5), errors=[_err("DUP")])
        data = self.client.get("/v1/errors?limit=50").json()["data"]
        counts = self.client.get("/v1/status").json()["data"]["error_counts"]
        self.assertGreaterEqual(counts["ledger_unresolved"], 2)
        self.assertLessEqual(data["stale_total"] + counts["actionable_unresolved"],
                             counts["ledger_unresolved"])

    # (p) a malformed active run with run_id=None must not make other rows live.
    def test_p_none_run_id_on_active_run_does_not_make_others_falsely_live(self):
        malformed = [{"source": "x", "status": "running", "run_id": None}]
        self.assertNotIn(None, _live_error_run_ids(malformed, {}))
        self.assertEqual(_live_error_run_ids([], {"x": {"run_id": None}}), set())
        ghost = [{"code": "MISSING_RUN", "message": "m", "source": "x", "resolved": False,
                  "run_id": None, "first_seen_at": OLD.isoformat()}]
        with patch.object(repository, "get_active_runs", return_value=malformed), \
             patch.object(repository, "get_latest_run", return_value=None), \
             patch.object(repository, "list_errors", return_value=ghost):
            data = self.client.get("/v1/errors?limit=10").json()["data"]
            self.assertEqual(data["stale_total"], 1)
            self.assertTrue(data["items"][0]["stale"])
            previous = mcp_server._ACTIVE_DB
            try:
                mcp_server.set_active_db(self.db)
                text = asyncio.run(mcp_research_tools.errors(unresolved_only=False))
            finally:
                mcp_server.set_active_db(previous)
        self.assertIn("MISSING_RUN", text)
        self.assertTrue(any("MISSING_RUN" in line and "[stale]" in line for line in text.splitlines()))


if __name__ == "__main__":
    unittest.main()
