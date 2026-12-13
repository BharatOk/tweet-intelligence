"""Tier 1 cloud collector: FxEmbed discovery/parsing/dedup (no network in tests)."""
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.x_cloud_collector import (
    collect,
    extract_rss_status_ids,
    extract_status_ids,
    load_watchlist,
    map_status,
)


def _status_payload(tid="2000000000000000001", text="hello world #gtm https://example.com/x"):
    return {
        "code": 200,
        "tweet": {
            "id": int(tid),
            "text": text,
            "likes": 7,
            "retweets": 2,
            "replies": 3,
            "created_at": "Mon Nov 23 19:14:05 +0000 2026",
            "created_timestamp": 1795461245,
            "url": f"https://x.com/coldemailchris/status/{tid}",
            "author": {"id": 1453116713759772676, "screen_name": "coldemailchris", "name": "Christian"},
            "quote": {"id": 1999999999999999999},
            "media": {"all": [{"type": "photo", "url": "https://pbs.twimg.com/x.jpg"}]},
        },
    }


class TestDiscoveryParsing(unittest.TestCase):
    def test_extract_status_ids_from_profile_html(self):
        html = (
            '<a href="/coldemailchris/status/2000000000000000002">a</a>'
            '<a href="/ColdEmailChris/status/2000000000000000001">b</a>'
            '<a href="/coldemailchris/status/2000000000000000002">dup</a>'
            '<a href="/someoneelse/status/2000000000000000009">other</a>'
        )
        self.assertEqual(
            extract_status_ids(html, "coldemailchris"),
            ["2000000000000000002", "2000000000000000001"],
        )

    def test_extract_rss_status_ids(self):
        xml = "<rss><item><link>https://x.com/a/status/2000000000000000005</link></item></rss>"
        self.assertEqual(extract_rss_status_ids(xml), ["2000000000000000005"])


class TestMapStatus(unittest.TestCase):
    def test_record_is_upsert_schema_compatible(self):
        rec = map_status("coldemailchris", _status_payload())
        self.assertEqual(rec["kind"], "tweet")
        self.assertEqual(rec["tweet_id"], "2000000000000000001")
        self.assertEqual(rec["author_handle"], "coldemailchris")
        self.assertEqual(rec["author_name"], "Christian")
        self.assertEqual(rec["author_id"], "1453116713759772676")
        self.assertEqual(rec["likes"], 7)
        self.assertEqual(rec["reposts"], 2)
        self.assertEqual(rec["replies"], 3)
        self.assertEqual(rec["quote_tweet_id"], "1999999999999999999")
        self.assertEqual(rec["content_state"], "complete")
        self.assertEqual(rec["hashtags"], ["gtm"])
        self.assertEqual(rec["links"], ["https://example.com/x"])
        self.assertEqual(len(rec["media"]), 1)
        self.assertTrue(rec["posted_at"].startswith("2026-11-23T"))

    def test_note_tweet_text_wins(self):
        payload = _status_payload()
        payload["tweet"]["note_tweet"] = {"text": "the long form text"}
        rec = map_status("coldemailchris", payload)
        self.assertEqual(rec["clean_text"], "the long form text")


class TestCollect(unittest.TestCase):
    def test_collect_dedupes_caps_and_prunes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            watchlist = root / "watchlist.json"
            watchlist.write_text(json.dumps({"handles": ["ColdEmailChris", "MitchellKeller_"]}), encoding="utf-8")
            output = root / "feed.json"
            existing = {
                "generated_at": "2026-11-23T00:00:00+00:00",
                "handles_polled": 2,
                "records": [
                    {"tweet_id": "2000000000000000001", "posted_at": "2026-11-23T19:14:05+00:00", "clean_text": "old"},
                    {"tweet_id": "1999999999999999990", "posted_at": "2026-10-01T00:00:00+00:00", "clean_text": "expired"},
                ],
            }
            output.write_text(json.dumps(existing), encoding="utf-8")

            def fake_fetch(url, timeout=15):
                if url == "https://fxtwitter.com/coldemailchris":
                    return '<a href="/coldemailchris/status/2000000000000000001">a</a><a href="/coldemailchris/status/2000000000000000002">b</a>'
                if url == "https://fxtwitter.com/mitchellkeller_":
                    return '<a href="/MitchellKeller_/status/2000000000000000003">c</a>'
                if "/status/" in url:
                    tid = url.rsplit("/", 1)[-1]
                    return json.dumps(_status_payload(tid))
                raise AssertionError(f"unexpected url {url}")

            summary = collect(watchlist, output, max_enrich=30, fetch=fake_fetch,
                              now=datetime(2026, 11, 23, tzinfo=timezone.utc))
            self.assertEqual(summary["handles_polled"], 2)
            self.assertEqual(summary["enriched"], 2)  # ...002 (new), ...003 (new); ...001 already existing
            feed = json.loads(output.read_text(encoding="utf-8"))
            ids = {r["tweet_id"] for r in feed["records"]}
            self.assertEqual(ids, {"2000000000000000001", "2000000000000000002", "2000000000000000003"})
            self.assertEqual(len(feed["records"]), 3)  # expired record pruned by 14-day window

    def test_load_watchlist_dedupes_lowercase(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "w.json"
            p.write_text(json.dumps({"handles": ["@Foo", "foo", "BAR"]}), encoding="utf-8")
            self.assertEqual(load_watchlist(p), ["foo", "bar"])


if __name__ == "__main__":
    unittest.main()
