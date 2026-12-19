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


if __name__ == "__main__":
    unittest.main()
