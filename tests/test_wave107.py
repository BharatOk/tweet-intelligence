import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import x_bookmarks_collector as bm
import x_notifications_watchlist as wl


class TestWave107Collectors(unittest.TestCase):
    def test_parse_bookmarks_timeline_null_safe(self):
        recs, cursor = bm.parse_bookmarks_timeline({"data": {"bookmark_timeline_v2": None}})
        self.assertEqual(recs, [])
        self.assertIsNone(cursor)

    def test_extract_bookmarks_endpoint_returns_op_name(self):
        legacy_js = 'queryId:"abc123XYZ_99",operationName:"Bookmarks"'
        self.assertEqual(bm.extract_bookmarks_endpoint_from_js(legacy_js), ("abc123XYZ_99", "Bookmarks"))
        relay_js = 'params:{id:"def456UVW_88",metadata:{},name:"BookmarkTimeline",operationKind:"query"}'
        self.assertEqual(bm.extract_bookmarks_endpoint_from_js(relay_js), ("def456UVW_88", "BookmarkTimeline"))

    def test_watchlist_aborts_when_expected_account_unverified(self):
        class _FakeResp:
            def __init__(self, status=200, text="<html></html>", headers=None):
                self.status_code = status
                self.text = text
                self.headers = headers or {}
                self.cookies = {}
            def json(self):
                return {}

        class _FakeSess:
            def get(self, url, **kwargs):
                return _FakeResp(200, '<html></html>')

        res = wl.sync_notifications_watchlist(
            auth_token="tok",
            ct0="csrf",
            twid="u%3D123456",
            expected_account="BharatOk",
            existing_handles=["a", "b"],
            session_factory=lambda: _FakeSess(),
        )
        self.assertFalse(res["ok"])
        self.assertTrue(res["aborted"])
        self.assertEqual(res["reason"], "account_identity_unverified")

    def test_wave108_empty_article_and_linkedin_content_state_incomplete(self):
        import x_cloud_collector as xc
        import linkedin_cloud_collector as li
        art = xc.map_article("alice", {"tweet": {"id": "123", "article": {"id": "art1", "content": {"blocks": []}}}})
        self.assertEqual(art["content_state"], "incomplete")
        post = li.map_linkedin_post({"urn": "urn:li:activity:999", "text": ""}, {"handle": "bob"})
        self.assertEqual(post["content_state"], "incomplete")


    def test_wave109_whitespace_blocks_empty_status_and_linkedin_merge(self):
        import linkedin_cloud_collector as li
        import x_cloud_collector as xc
        # Area A: whitespace-only article blocks must be incomplete
        art = xc.map_article("alice", {"tweet": {"id": "124", "article": {"id": "a2", "content": {"blocks": [{"text": "   "}]}}}})
        self.assertIsNotNone(art)
        self.assertEqual(art["content_state"], "incomplete")
        # Area A: empty status text + 0 media must be incomplete
        st = xc.map_status("alice", {"tweet": {"id": "125", "text": "   "}})
        self.assertEqual(st["content_state"], "incomplete")
        # Area J: _merge_record recomputes content_state when restoring old text/media
        old = {"post_id": "p1", "text": "Full body", "media": [{"url": "https://img/1.jpg"}], "content_state": "complete"}
        new = {"post_id": "p1", "text": "", "media": [], "content_state": "incomplete"}
        merged = li._merge_record(old, new)
        self.assertEqual(merged["text"], "Full body")
        self.assertEqual(merged["content_state"], "complete")

    def test_wave109_bookmarks_422_self_heal_preserves_non_default_op_name(self):
        from unittest import mock
        import tempfile
        import x_bookmarks_collector as xb
        seen_ops = []

        def fake_fetch(session, qid, auth, ct0, operation_name="Bookmarks", count=20, cursor=None, tx_client=None, features=None):
            seen_ops.append(operation_name)
            if len(seen_ops) == 1:
                return 422, {"errors": [{"message": "The following features cannot be null: x_wave109_flag"}]}, ct0
            return 200, {"data": {"bookmark_timeline_v2": {"timeline": {"instructions": []}}}}, ct0

        with mock.patch.object(xb, "discover_bookmarks_endpoint", return_value=("QID109", "bookmarkCollectionQuery")), \
             mock.patch.object(xb, "_fetch_bookmarks_page", side_effect=fake_fetch):
            with tempfile.TemporaryDirectory() as td:
                out_path = Path(td) / "bm.json"
                res = xb.collect_bookmarks(out_path, auth_token="tok", ct0="ct0", max_pages=1, session_factory=lambda: mock.MagicMock(), dry_run=True)
                self.assertEqual(res.get("collector_status"), "ok")
        self.assertEqual(len(seen_ops), 2)
        self.assertEqual(seen_ops[0], seen_ops[1])
        self.assertNotEqual(seen_ops[1], "Bookmarks")


    def test_wave110_bookmarks_persists_operation_name_and_linkedin_strip_merge(self):
        import tempfile
        from pathlib import Path
        import linkedin_cloud_collector as li
        import x_bookmarks_collector as xbm

        # 1. LinkedIn _merge_record compares stripped text length so whitespace-only old never overwrites real new text.
        merged = li._merge_record(
            {"post_id": "li_ws", "text": "                    ", "media": []},
            {"post_id": "li_ws", "text": "Short real post", "media": []},
        )
        self.assertEqual(merged["text"], "Short real post")
        self.assertEqual(merged["content_state"], "complete")

        # 2. x_bookmarks_collector persists discovered bookmarks_operation_name and reuses it on next run.
        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / "bookmarks_feed.json"
            seen_ops_run1 = []
            seen_ops_run2 = []

            def fake_fetch_run1(session, query_id, token, csrf, *, operation_name, **kwargs):
                seen_ops_run1.append(operation_name)
                if operation_name != "CustomBookmarksOp":
                    return 404, {"errors": [{"message": "not found"}]}, csrf
                return 200, {"data": {"bookmark_timeline_v2": {"timeline": {"instructions": []}}}}, csrf

            orig_fetch = xbm._fetch_bookmarks_page
            orig_discover = xbm.discover_bookmarks_endpoint
            orig_hydrate = xbm.hydrate_ct0
            orig_tx = xbm._build_transaction_client
            try:
                xbm.hydrate_ct0 = lambda s, t, c: c or "ct0"
                xbm._build_transaction_client = lambda s, t, c: None
                xbm.discover_bookmarks_endpoint = lambda s, **kw: ("QID_CUSTOM", "CustomBookmarksOp")
                xbm._fetch_bookmarks_page = fake_fetch_run1
                feed1 = xbm.collect_bookmarks(
                    out_path,
                    auth_token="tok",
                    ct0="ct0",
                    session_factory=lambda: object(),
                    max_pages=1,
                )
                self.assertEqual(feed1["collector_status"], "ok")
                self.assertEqual(feed1["bookmarks_operation_name"], "CustomBookmarksOp")

                def fake_fetch_run2(session, query_id, token, csrf, *, operation_name, **kwargs):
                    seen_ops_run2.append(operation_name)
                    return 200, {"data": {"bookmark_timeline_v2": {"timeline": {"instructions": []}}}}, csrf

                xbm._fetch_bookmarks_page = fake_fetch_run2
                feed2 = xbm.collect_bookmarks(
                    out_path,
                    existing_path=out_path,
                    auth_token="tok",
                    ct0="ct0",
                    session_factory=lambda: object(),
                    max_pages=1,
                )
                self.assertEqual(feed2["collector_status"], "ok")
                self.assertEqual(seen_ops_run2, ["CustomBookmarksOp"])
            finally:
                xbm._fetch_bookmarks_page = orig_fetch
                xbm.discover_bookmarks_endpoint = orig_discover
                xbm.hydrate_ct0 = orig_hydrate
                xbm._build_transaction_client = orig_tx

if __name__ == "__main__":
    unittest.main()
