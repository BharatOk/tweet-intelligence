"""Wave 111 unit tests: $0/mo Apify X watchlist + Brave CDP cookie self-heal + Bookmarks alt_op fallback."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scripts import x_bookmarks_collector as bm
from scripts import x_cloud_collector as xc
from scripts import x_cookie_self_heal as sh


class TestWave111ApifyWatchlist(unittest.TestCase):
    def test_apify_primary_actor_and_budget_throttle(self):
        with tempfile.TemporaryDirectory() as td:
            wl = Path(td) / "watchlist.json"
            out = Path(td) / "feed.json"
            wl.write_text(json.dumps({"handles": ["alice", "bob"]}), encoding="utf-8")

            calls: list[tuple[str, dict]] = []

            def fake_apify(actor: str, payload: dict, token: str):
                calls.append((actor, payload))
                return [
                    {
                        "id": "1900000000000000001",
                        "fullText": "Cold email deliverability breakdown #coldemail",
                        "createdAt": "2026-12-19T18:00:00Z",
                        "author": {"id": "42", "userName": "alice", "name": "Alice"},
                        "likeCount": 120,
                        "replyCount": 14,
                        "retweetCount": 33,
                        "media": [{"type": "photo", "media_url_https": "https://pbs.twimg.com/media/abc.jpg"}],
                    },
                    {
                        "id": "1900000000000000002",
                        "fullText": "Noise from unwatched handle",
                        "createdAt": "2026-12-19T18:05:00Z",
                        "author": {"userName": "stranger", "name": "Stranger"},
                    },
                ]

            now = datetime(2026, 12, 19, 20, 0, 0, tzinfo=timezone.utc)
            res = xc.collect(
                wl, out, now=now, apify_token="apify_test_tok",
                apify_min_interval_minutes=210, apify_caller=fake_apify,
            )
            self.assertEqual(res["collector_status"], "ok")
            self.assertEqual(res["provider"], "apify:hyperbach~x-tweet-scraper")
            self.assertEqual(res["records_total"], 1)
            self.assertEqual(len(calls), 1)
            saved = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(saved["records"][0]["author_handle"], "alice")
            self.assertEqual(saved["records"][0]["media_count"], 1)
            self.assertEqual(saved["records"][0]["content_state"], "complete")

            # Second run 30 minutes later must throttle without calling Apify again
            res2 = xc.collect(
                wl, out, now=now + timedelta(minutes=30), apify_token="apify_test_tok",
                apify_min_interval_minutes=210, apify_caller=fake_apify,
            )
            self.assertEqual(res2["provider"], "apify_throttled")
            self.assertEqual(res2["collector_status"], "ok")
            self.assertEqual(len(calls), 1)

    def test_apify_actor_fallback_cascade(self):
        with tempfile.TemporaryDirectory() as td:
            wl = Path(td) / "watchlist.json"
            out = Path(td) / "feed.json"
            wl.write_text(json.dumps({"handles": ["alice"]}), encoding="utf-8")

            tried: list[str] = []

            def fake_apify(actor: str, payload: dict, token: str):
                tried.append(actor)
                if actor.startswith("hyperbach~"):
                    raise RuntimeError("HTTP 503 upstream")
                return [
                    {
                        "id": "1900000000000000099",
                        "text": "Fallback actor tweet",
                        "createdAt": "2026-12-19T19:00:00Z",
                        "author": {"userName": "alice", "name": "Alice"},
                    }
                ]

            res = xc.collect(
                wl, out, now=datetime(2026, 12, 19, 20, 0, 0, tzinfo=timezone.utc),
                apify_token="apify_test_tok", apify_min_interval_minutes=0, apify_caller=fake_apify,
            )
            self.assertEqual(tried, ["hyperbach~x-tweet-scraper", "feedminer~x-tweet-scraper"])
            self.assertEqual(res["provider"], "apify:feedminer~x-tweet-scraper")
            self.assertEqual(res["records_total"], 1)


class TestWave111CookieSelfHealAndBookmarksAltOp(unittest.TestCase):
    def test_extract_x_cookies_prefers_x_com_over_twitter(self):
        cookies = [
            {"name": "auth_token", "value": "old_tw", "domain": ".twitter.com"},
            {"name": "auth_token", "value": "fresh_x", "domain": ".x.com"},
            {"name": "ct0", "value": "fresh_ct0", "domain": "x.com"},
            {"name": "auth_token", "value": "evil", "domain": "evilx.com"},
        ]
        self.assertEqual(sh.extract_x_cookies_from_list(cookies), ("fresh_x", "fresh_ct0"))

    def test_local_cookie_cache_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            cache = Path(td) / ".x_cookies.json"
            self.assertTrue(sh.save_local_x_cookies(cache, "tok123", "ct0456"))
            self.assertEqual(sh.load_local_x_cookies(cache), ("tok123", "ct0456"))

    def test_probe_cdp_endpoint_reports_non_cdp_404(self):
        class E404(Exception):
            code = 404

        def fake_http(url, timeout_s):
            raise E404("not found")

        orig = sh._http_json
        sh._http_json = fake_http
        try:
            self.assertEqual(sh.probe_cdp_endpoint(6726, 0.1), "non_cdp_404")
            self.assertEqual(sh.probe_brave_cdp_ports((9222, 9223, 6726), 0.1),
                             {9222: "non_cdp_404", 9223: "non_cdp_404", 6726: "non_cdp_404"})
        finally:
            sh._http_json = orig

    def test_probe_cdp_endpoint_ok_and_unreachable(self):
        def fake_http(url, timeout_s):
            if url.endswith("/json/version"):
                return {"webSocketDebuggerUrl": "ws://127.0.0.1/devtools/browser/1"}
            raise RuntimeError("connection refused")

        orig = sh._http_json
        sh._http_json = fake_http
        try:
            self.assertEqual(sh.probe_cdp_endpoint(6726, 0.1), "ok")
        finally:
            sh._http_json = orig

    def test_refresh_prefers_page_target_network_get_all_cookies(self):
        def fake_http(url, timeout_s):
            if url.endswith("/json/list"):
                return [
                    {"type": "page", "url": "https://example.com", "webSocketDebuggerUrl": "ws://127.0.0.1:6726/devtools/page/1"},
                    {"type": "page", "url": "https://x.com/home", "webSocketDebuggerUrl": "ws://127.0.0.1:6726/devtools/page/2"},
                    {"type": "service_worker", "webSocketDebuggerUrl": "ws://127.0.0.1:6726/sw"},
                ]
            if url.endswith("/json/version"):
                return {"webSocketDebuggerUrl": "ws://127.0.0.1:6726/devtools/browser/1"}
            return {}

        calls = []

        def fake_caller(ws_url, method, params=None, timeout_s=5.0):
            calls.append((ws_url, method))
            if method == "Network.getAllCookies":
                return {"result": {"cookies": [
                    {"name": "auth_token", "value": "tok", "domain": ".x.com"},
                    {"name": "ct0", "value": "c", "domain": ".x.com"}]}}
            return {"result": {"cookies": []}}

        orig = sh._http_json
        sh._http_json = fake_http
        try:
            got = sh.refresh_x_cookies_via_brave_cdp(9333, 1.0, cdp_caller=fake_caller)
        finally:
            sh._http_json = orig
        self.assertEqual(got, ("tok", "c"))
        self.assertEqual(calls[0], ("ws://127.0.0.1:6726/devtools/page/2", "Network.getAllCookies"))

    def test_refresh_falls_back_to_version_storage_get_cookies(self):
        def fake_http(url, timeout_s):
            if url.endswith("/json/list"):
                return [{"type": "page", "url": "https://example.com", "webSocketDebuggerUrl": "ws://127.0.0.1:6726/devtools/page/1"}]
            if url.endswith("/json/version"):
                return {"webSocketDebuggerUrl": "ws://127.0.0.1:6726/devtools/browser/1"}
            return {}

        calls = []

        def fake_caller(ws_url, method, params=None, timeout_s=5.0):
            calls.append((ws_url, method))
            if ws_url.endswith("/devtools/browser/1") and method == "Storage.getCookies":
                return {"result": {"cookies": [
                    {"name": "auth_token", "value": "tok2", "domain": ".twitter.com"},
                    {"name": "ct0", "value": "c2", "domain": ".twitter.com"}]}}
            return {"result": {"cookies": []}}

        orig = sh._http_json
        sh._http_json = fake_http
        try:
            got = sh.refresh_x_cookies_via_brave_cdp(9333, 1.0, cdp_caller=fake_caller)
        finally:
            sh._http_json = orig
        self.assertEqual(got, ("tok2", "c2"))
        self.assertIn(("ws://127.0.0.1:6726/devtools/browser/1", "Storage.getCookies"), calls)

    def test_relay_port_defaults_and_honors_bu_cdp_url(self):
        import os
        orig = os.environ.get("BU_CDP_URL")
        try:
            os.environ.pop("BU_CDP_URL", None)
            self.assertEqual(sh.DEFAULT_CDP_PORT, 9333)
            self.assertEqual(sh.resolve_cdp_relay_port(), 9333)
            os.environ["BU_CDP_URL"] = "http://127.0.0.1:9444"
            self.assertEqual(sh.resolve_cdp_relay_port(), 9444)
            # Explicit port overrides env; non-loopback env falls back to 9333
            self.assertEqual(sh.resolve_cdp_relay_port(9555), 9555)
            os.environ["BU_CDP_URL"] = "http://example.com:9999"
            self.assertEqual(sh.resolve_cdp_relay_port(), 9333)
        finally:
            if orig is None:
                os.environ.pop("BU_CDP_URL", None)
            else:
                os.environ["BU_CDP_URL"] = orig

    def test_extract_twid_prefers_x_com_over_twitter(self):
        cookies = [
            {"name": "twid", "value": "u%3D111", "domain": ".twitter.com"},
            {"name": "twid", "value": "u%3D222", "domain": ".x.com"},
        ]
        self.assertEqual(sh.extract_twid_from_list(cookies), "u%3D222")
        self.assertEqual(sh.extract_twid_from_list([]), "")

    def test_refresh_never_reads_devtools_active_port_directly(self):
        self.assertFalse(hasattr(sh, "devtools_active_port_ws_url"))

    def test_bookmarks_auto_refresh_via_brave_cdp_on_401(self):
        class _Resp:
            def __init__(self, status_code: int, text: str):
                self.status_code = status_code
                self.text = text
                self.cookies = {}

        class _Sess:
            def __init__(self):
                self.calls = 0

            def get(self, url, headers=None, params=None, timeout=None, allow_redirects=True):
                self.calls += 1
                cookie_hdr = (headers or {}).get("Cookie", "")
                if "auth_token=stale_tok" in cookie_hdr:
                    return _Resp(401, '{"errors":[{"message":"Could not authenticate you","code":32}]}')
                return _Resp(200, json.dumps({"data": {"bookmark_timeline_v2": {"timeline": {"instructions": []}}}}))

        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "bookmarks_feed.json"
            cache = Path(td) / ".x_cookies.json"
            refreshed_ports: list[int] = []

            def fake_cdp_refresh(port: int):
                refreshed_ports.append(port)
                return ("fresh_tok", "fresh_ct0")

            orig_tx = bm._build_transaction_client
            bm._build_transaction_client = lambda *a, **kw: None
            try:
                feed = bm.collect_bookmarks(
                    out,
                    auth_token="stale_tok",
                    ct0="stale_ct0",
                    session_factory=_Sess,
                    auto_refresh_cdp_port=6726,
                    cookie_cache_path=cache,
                    cdp_refresher=fake_cdp_refresh,
                )
            finally:
                bm._build_transaction_client = orig_tx

            self.assertEqual(refreshed_ports, [6726])
            self.assertEqual(feed["collector_status"], "ok")
            self.assertEqual(sh.load_local_x_cookies(cache), ("fresh_tok", "fresh_ct0"))

    def test_bookmarks_alt_op_runs_even_when_discovery_unchanged(self):
        class _Resp:
            def __init__(self, status_code: int, text: str):
                self.status_code = status_code
                self.text = text
                self.cookies = {}

        ops_tried: list[str] = []

        class _Sess:
            def get(self, url, headers=None, params=None, timeout=None, allow_redirects=True):
                if "/Bookmarks" in url and "/BookmarksTimeline" not in url:
                    ops_tried.append("Bookmarks")
                    return _Resp(200, json.dumps({"data": {"bookmark_timeline_v2": {"timeline": {"instructions": []}}}}))
                ops_tried.append("other")
                return _Resp(404, "{}")

        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "bookmarks_feed.json"
            orig_tx = bm._build_transaction_client
            orig_disc = bm.discover_bookmarks_endpoint
            bm._build_transaction_client = lambda *a, **kw: None
            # Discovery returns the exact same (query_id, op_name) that just 404'd
            bm.discover_bookmarks_endpoint = lambda *a, **kw: (bm.DEFAULT_BOOKMARKS_QUERY_ID, bm.DEFAULT_BOOKMARKS_OP_NAME)
            try:
                feed = bm.collect_bookmarks(out, auth_token="tok", ct0="ct0", session_factory=_Sess)
            finally:
                bm._build_transaction_client = orig_tx
                bm.discover_bookmarks_endpoint = orig_disc

            self.assertEqual(feed["collector_status"], "ok")
            self.assertEqual(feed["bookmarks_operation_name"], "Bookmarks")
            self.assertIn("Bookmarks", ops_tried)


if __name__ == "__main__":
    unittest.main()
