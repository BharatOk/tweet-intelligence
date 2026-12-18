"""Unit tests for D-130 scripts/x_notifications_watchlist.py."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import x_notifications_watchlist as xnw  # noqa: E402


class _FakeResp:
    def __init__(self, status_code: int, payload=None, headers=None, url: str = "https://x.com/home"):
        self.status_code = status_code
        self._payload = payload
        self.headers = headers or {}
        self.url = url
        self.cookies = {}

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class _FakeSession:
    def __init__(self, routes):
        self.routes = list(routes)
        self.calls = []
        self.cookies = {}

    def get(self, url, headers=None, timeout=None, allow_redirects=True):
        self.calls.append((url, headers or {}))
        if not self.routes:
            raise AssertionError(f"Unexpected GET {url}")
        return self.routes.pop(0)


class TestXNotificationsWatchlist(unittest.TestCase):
    def test_full_pagination_extracts_only_bell_on_handles_and_rotates_ct0(self):
        sess = _FakeSession(
            [
                _FakeResp(200, {}, headers={"set-cookie": "ct0=rotated_ct0_val; Path=/"}),
                _FakeResp(200, {"id_str": "424242", "screen_name": "BharatOk"}),
                _FakeResp(
                    200,
                    {
                        "users": [
                            {"id_str": "1", "screen_name": "AlphaDev", "notifications": True},
                            {"id_str": "2", "screen_name": "QuietUser", "notifications": False},
                        ],
                        "next_cursor_str": "999",
                    },
                ),
                _FakeResp(
                    200,
                    {
                        "users": [
                            {"id_str": "3", "screen_name": "BetaFounder", "notifications": True},
                            {"id_str": "4", "screen_name": "AlphaDev", "notifications": True},
                        ],
                        "next_cursor_str": "0",
                    },
                ),
            ]
        )
        res = xnw.sync_notifications_watchlist(
            "secret_auth",
            "initial_ct0",
            expected_account="bharatok",
            page_delay_s=0,
            session_factory=lambda: sess,
        )
        self.assertTrue(res["ok"])
        self.assertEqual(res["handles"], ["alphadev", "betafounder"])
        self.assertEqual(res["total_following"], 4)
        self.assertEqual(res["pages_fetched"], 2)
        # Rotated ct0 must be used on API calls
        self.assertEqual(sess.calls[1][1]["x-csrf-token"], "rotated_ct0_val")
        self.assertIn("user_id=424242", sess.calls[2][0])

    def test_wrong_account_aborts_without_wiping_existing(self):
        sess = _FakeSession(
            [
                _FakeResp(200, {}),
                _FakeResp(200, {"id_str": "99", "screen_name": "someone_else"}),
            ]
        )
        res = xnw.sync_notifications_watchlist(
            "secret_auth",
            "ct0_val",
            expected_account="bharatok",
            existing_handles=["expert1", "expert2"],
            page_delay_s=0,
            session_factory=lambda: sess,
        )
        self.assertFalse(res["ok"])
        self.assertEqual(res["reason"], "wrong_account")
        self.assertEqual(res["handles"], ["expert1", "expert2"])

    def test_auth_expired_401_aborts_and_preserves_existing(self):
        sess = _FakeSession(
            [
                _FakeResp(200, {}),
                _FakeResp(401, {"errors": [{"code": 32, "message": "Could not authenticate"}]}),
            ]
        )
        res = xnw.sync_notifications_watchlist(
            "secret_auth",
            "ct0_val",
            existing_handles=["keep_me"],
            page_delay_s=0,
            session_factory=lambda: sess,
        )
        self.assertFalse(res["ok"])
        self.assertEqual(res["reason"], "auth_expired")
        self.assertEqual(res["handles"], ["keep_me"])

    def test_incomplete_pagination_aborts(self):
        sess = _FakeSession(
            [
                _FakeResp(200, {}),
                _FakeResp(200, {"id_str": "42", "screen_name": "bharatok"}),
                _FakeResp(
                    200,
                    {
                        "users": [{"id_str": "1", "screen_name": "only_one", "notifications": True}],
                        "next_cursor_str": "12345",
                    },
                ),
            ]
        )
        res = xnw.sync_notifications_watchlist(
            "secret_auth",
            "ct0_val",
            max_pages=1,
            existing_handles=["keep_a", "keep_b"],
            page_delay_s=0,
            session_factory=lambda: sess,
        )
        self.assertFalse(res["ok"])
        self.assertEqual(res["reason"], "pagination_incomplete")
        self.assertEqual(res["handles"], ["keep_a", "keep_b"])

    def test_shrink_guard_blocks_large_drop_unless_forced(self):
        def make_sess():
            return _FakeSession(
                [
                    _FakeResp(200, {}),
                    _FakeResp(200, {"id_str": "42", "screen_name": "bharatok"}),
                    _FakeResp(
                        200,
                        {
                            "users": [{"id_str": "1", "screen_name": "e1", "notifications": True}],
                            "next_cursor_str": "0",
                        },
                    ),
                ]
            )

        existing = [f"e{i}" for i in range(1, 11)]
        blocked = xnw.sync_notifications_watchlist(
            "secret_auth",
            "ct0_val",
            existing_handles=existing,
            page_delay_s=0,
            session_factory=make_sess,
        )
        self.assertFalse(blocked["ok"])
        self.assertEqual(blocked["reason"], "shrink_guarded")
        self.assertEqual(blocked["handles"], sorted(existing))

        forced = xnw.sync_notifications_watchlist(
            "secret_auth",
            "ct0_val",
            existing_handles=existing,
            force=True,
            page_delay_s=0,
            session_factory=make_sess,
        )
        self.assertTrue(forced["ok"])
        self.assertEqual(forced["handles"], ["e1"])

    def test_min_interval_check_skips_fresh_watchlist(self):
        now = datetime(2026, 12, 19, 1, 0, 0, tzinfo=timezone.utc)
        fresh = (now - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
        stale = (now - timedelta(minutes=65)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertTrue(xnw.is_within_min_interval(fresh, 50, now=now))
        self.assertFalse(xnw.is_within_min_interval(stale, 50, now=now))

        with tempfile.TemporaryDirectory() as td:
            existing_path = Path(td) / "existing.json"
            out_path = Path(td) / "out.json"
            existing_path.write_text(
                json.dumps(
                    {
                        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "handles": ["alpha", "beta"],
                    }
                ),
                encoding="utf-8",
            )
            rc = xnw.main(
                [
                    "--existing",
                    str(existing_path),
                    "--output",
                    str(out_path),
                    "--min-interval-minutes",
                    "50",
                ]
            )
            self.assertEqual(rc, 0)
            self.assertFalse(out_path.exists())


if __name__ == "__main__":
    unittest.main()
