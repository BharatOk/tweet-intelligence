"""Unit tests for D-130 scripts/x_notifications_watchlist.py."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import x_notifications_watchlist as xnw  # noqa: E402


class _FakeResp:
    def __init__(self, status_code: int, payload=None, headers=None, url: str = "https://x.com/home", text: str = ""):
        self.status_code = status_code
        self._payload = payload
        self.headers = headers or {}
        self.url = url
        self.cookies = {}
        self.text = text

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

    def test_home_html_identity_without_legacy_endpoints(self):
        home = '<script>{"user":{"rest_id":"777777","core":{"screen_name":"BharatOk"}}}</script>'
        sess = _FakeSession(
            [
                _FakeResp(200, {}, text=home),
                _FakeResp(200, {"users": [{"id_str": "1", "screen_name": "bell_user", "notifications": True}], "next_cursor_str": "0"}),
            ]
        )
        res = xnw.sync_notifications_watchlist(
            "secret_auth", "ct0_val", twid="u%3D777777", page_delay_s=0, session_factory=lambda: sess
        )
        self.assertTrue(res["ok"])
        self.assertEqual(res["account_screen_name"], "bharatok")
        self.assertIn("user_id=777777", sess.calls[1][0])
        self.assertFalse(any("verify_credentials" in c[0] or "settings.json" in c[0] for c in sess.calls))

    def test_home_twid_cookie_identity_without_legacy_endpoints(self):
        sess = _FakeSession(
            [
                _FakeResp(200, {}, headers={"set-cookie": "twid=u%3D888888; Path=/; Secure; HttpOnly"}),
                _FakeResp(200, {"users": [{"id_str": "1", "screen_name": "bell_user", "notifications": True}], "next_cursor_str": "0"}),
            ]
        )
        res = xnw.sync_notifications_watchlist(
            "secret_auth", "ct0_val", page_delay_s=0, session_factory=lambda: sess
        )
        self.assertTrue(res["ok"])
        self.assertEqual(res["handles"], ["bell_user"])
        self.assertIn("user_id=888888", sess.calls[1][0])
        self.assertFalse(any("verify_credentials" in c[0] or "settings.json" in c[0] for c in sess.calls))

    def test_parse_following_graphql_reads_bell_and_cursor(self):
        payload = {
            "data": {
                "user": {
                    "result": {
                        "timeline": {
                            "timeline": {
                                "instructions": [
                                    {
                                        "entries": [
                                            {"content": {"itemContent": {"user_results": {"result": {
                                                "rest_id": "1", "core": {"screen_name": "AlphaDev"},
                                                "legacy": {"notifications": True}}}}}},
                                            {"content": {"itemContent": {"user_results": {"result": {
                                                "rest_id": "2", "core": {"screen_name": "QuietUser"},
                                                "relationship_perspectives": {"notifications": True}}}}}},
                                            {"content": {"itemContent": {"user_results": {"result": {
                                                "rest_id": "3", "legacy": {"screen_name": "NoBell", "notifications": False}}}}}},
                                            {"content": {"cursorType": "Bottom", "value": "12345"}},
                                        ]
                                    }
                                ]
                            }
                        }
                    }
                }
            }
        }
        users, cur = xnw.parse_following_graphql(payload)
        self.assertEqual(cur, "12345")
        by_handle = {u["screen_name"]: u["notifications"] for u in users}
        self.assertEqual(by_handle, {"AlphaDev": True, "QuietUser": True, "NoBell": False})

    def test_graphql_following_path_when_query_id_discovered(self):
        home = '<script>{"user":{"rest_id":"424242","core":{"screen_name":"BharatOk"}}}</script>'
        gql_payload = {
            "data": {
                "user": {
                    "result": {
                        "timeline": {
                            "timeline": {
                                "instructions": [
                                    {
                                        "entries": [
                                            {"content": {"itemContent": {"user_results": {"result": {"rest_id": "9", "core": {"screen_name": "GqlBell"}, "legacy": {"notifications": True}}}}}},
                                            {"content": {"cursorType": "Bottom", "value": "0"}},
                                        ]
                                    }
                                ]
                            }
                        }
                    }
                }
            }
        }
        sess = _FakeSession([_FakeResp(200, {}, text=home), _FakeResp(200, gql_payload)])
        with mock.patch.object(xnw, "discover_following_query_id", return_value="QID123"):
            res = xnw.sync_notifications_watchlist(
                "secret_auth", "ct0_val", twid="u%3D424242", page_delay_s=0, session_factory=lambda: sess
            )
        self.assertTrue(res["ok"])
        self.assertEqual(res["handles"], ["gqlbell"])
        self.assertIn("/graphql/QID123/Following", sess.calls[1][0])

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

    def test_user_by_rest_id_core_screen_name(self):
        payload = {"data": {"user": {"result": {"core": {"screen_name": "BharatCore"}}}}}
        sess = _FakeSession([_FakeResp(200, payload)])
        sn, _ = xnw.resolve_screen_name_via_graphql(sess, "tok", "ct0", "123456", query_id="QID_OLD")
        self.assertEqual(sn, "bharatcore")
        self.assertIn("/graphql/QID_OLD/UserByRestId", sess.calls[0][0])

    def test_user_by_rest_id_legacy_screen_name(self):
        payload = {"data": {"user": {"result": {"legacy": {"screen_name": "BharatLegacy"}}}}}
        sess = _FakeSession([_FakeResp(200, payload)])
        sn, _ = xnw.resolve_screen_name_via_graphql(sess, "tok", "ct0", "u%3D123456", query_id="QID_OK")
        self.assertEqual(sn, "bharatlegacy")

    def test_user_by_rest_id_404_refreshes_query_id_and_retries(self):
        payload = {"data": {"user": {"result": {"core": {"screen_name": "HealedHandle"}}}}}
        sess = _FakeSession([_FakeResp(404, {}), _FakeResp(200, payload)])
        with mock.patch.object(
            xnw, "discover_user_by_rest_id_query_id", side_effect=["QID_STALE", "QID_FRESH"]
        ) as disc:
            sn, _ = xnw.resolve_screen_name_via_graphql(sess, "tok", "ct0", "123456", home_html="<html/>")
        self.assertEqual(sn, "healedhandle")
        self.assertEqual(disc.call_count, 2)
        self.assertIn("/graphql/QID_STALE/UserByRestId", sess.calls[0][0])
        self.assertIn("/graphql/QID_FRESH/UserByRestId", sess.calls[1][0])

    def test_user_by_rest_id_404_is_not_auth_expiry(self):
        sess = _FakeSession([_FakeResp(404, {}), _FakeResp(404, {})])
        with mock.patch.object(
            xnw, "discover_user_by_rest_id_query_id", side_effect=["QID_1", "QID_2"]
        ):
            sn, _ = xnw.resolve_screen_name_via_graphql(sess, "tok", "ct0", "123456", home_html="<html/>")
        self.assertEqual(sn, "")

    def test_user_by_rest_id_invalid_or_missing_twid_skips_http(self):
        sess = _FakeSession([])
        for bad in ("", "not-a-user-id", "u="):
            sn, _ = xnw.resolve_screen_name_via_graphql(sess, "tok", "ct0", bad, query_id="QID_X")
            self.assertEqual(sn, "")
        self.assertEqual(len(sess.calls), 0)

    def test_sync_resolves_screen_name_via_user_by_rest_id_when_home_omits_it(self):
        home = "<html><body>no embedded screen name</body></html>"
        gql_user = {"data": {"user": {"result": {"core": {"screen_name": "ResolvedBharat"}}}}}
        gql_following = {
            "data": {
                "user": {
                    "result": {
                        "timeline": {
                            "timeline": {
                                "instructions": [
                                    {
                                        "entries": [
                                            {"content": {"itemContent": {"user_results": {"result": {"rest_id": "9", "core": {"screen_name": "BellOne"}, "legacy": {"notifications": True}}}}}},
                                            {"content": {"cursorType": "Bottom", "value": "0"}},
                                        ]
                                    }
                                ]
                            }
                        }
                    }
                }
            }
        }
        sess = _FakeSession([_FakeResp(200, {}, text=home), _FakeResp(200, gql_user), _FakeResp(200, gql_following)])
        with (
            mock.patch.object(xnw, "discover_user_by_rest_id_query_id", return_value="QID_UBR"),
            mock.patch.object(xnw, "discover_following_query_id", return_value="QID_FOL"),
        ):
            res = xnw.sync_notifications_watchlist(
                "secret_auth",
                "ct0_val",
                twid="u%3D424242",
                expected_account="resolvedbharat",
                page_delay_s=0,
                session_factory=lambda: sess,
            )
        self.assertTrue(res["ok"])
        self.assertEqual(res["account_screen_name"], "resolvedbharat")
        self.assertEqual(res["handles"], ["bellone"])


if __name__ == "__main__":
    unittest.main()
