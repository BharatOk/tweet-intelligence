#!/usr/bin/env python3
"""Wave 72 Track 2 Unit Tests: D-128 X Bookmarks + D-129 LinkedIn + Area A Hygiene."""
from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import urllib.error
from unittest import mock

import linkedin_cloud_collector as li_mod
import x_bookmarks_collector as bm_mod
import x_cloud_collector as xc_mod


class _FakeResp:
    def __init__(self, status_code=200, text="", headers=None, url="https://x.com/i/api/graphql/qid/Bookmarks", cookies=None):
        self.status_code = status_code
        self.text = text
        self.headers = headers or {}
        self.url = url
        self.cookies = cookies or {}


class _FakeSession:
    def __init__(self, handler):
        self.handler = handler
        self.calls = []
        self.cookies = {}

    def get(self, url, headers=None, timeout=None):
        self.calls.append({"url": url, "headers": dict(headers or {})})
        return self.handler(url, headers or {})


def _make_graphql_tweet(
    tid: str,
    handle: str = "nickabraham12",
    full_text: str = "Short truncated text...",
    note_text: str | None = None,
    media_urls: list[str] | None = None,
    quoted: dict | None = None,
    sort_index: str = "1000",
) -> dict:
    media_list = []
    for idx, u in enumerate(media_urls or []):
        media_list.append({
            "type": "photo",
            "media_url_https": u,
            "ext_alt_text": f"Image {idx}",
        })
    result: dict = {
        "__typename": "Tweet",
        "rest_id": tid,
        "core": {
            "user_results": {
                "result": {
                    "rest_id": "999",
                    "legacy": {"screen_name": handle, "name": "Nick Abraham"},
                }
            }
        },
        "legacy": {
            "id_str": tid,
            "created_at": "Thu Dec 17 12:00:00 +0000 2026",
            "full_text": full_text,
            "favorite_count": 42,
            "reply_count": 5,
            "retweet_count": 7,
            "entities": {
                "urls": [
                    {"url": "https://t.co/abc123", "expanded_url": "https://example.com/playbook"}
                ]
            },
            "extended_entities": {"media": media_list},
        },
    }
    if note_text is not None:
        result["note_tweet"] = {
            "note_tweet_results": {
                "result": {
                    "text": note_text,
                    "entity_set": {
                        "urls": [
                            {"url": "https://t.co/abc123", "expanded_url": "https://example.com/playbook"}
                        ]
                    },
                }
            }
        }
    if quoted is not None:
        result["quoted_status_result"] = {"result": quoted}
    return {
        "entryId": f"tweet-{tid}",
        "sortIndex": sort_index,
        "content": {
            "itemContent": {
                "tweet_results": {"result": result}
            }
        },
    }


def _wrap_bookmarks_response(entries: list[dict], cursor: str = "CURSOR_NEXT") -> str:
    all_entries = list(entries)
    if cursor:
        all_entries.append({
            "entryId": "cursor-bottom-1",
            "sortIndex": "1",
            "content": {"cursorType": "Bottom", "value": cursor},
        })
    return json.dumps({
        "data": {
            "bookmark_timeline_v2": {
                "timeline": {
                    "instructions": [{"entries": all_entries}]
                }
            }
        }
    })


class TestXBookmarksCollector(unittest.TestCase):
    def test_graphql_parsing_notetweet_quote_and_multiple_media(self):
        long_note = (
            "Full untruncated NoteTweet body with deep cold email playbook "
            "and link https://t.co/abc123 plus #coldemail insights."
        ) * 5
        quoted_raw = {
            "__typename": "Tweet",
            "rest_id": "7770001",
            "core": {
                "user_results": {
                    "result": {
                        "rest_id": "555",
                        "legacy": {"screen_name": "quotedauthor", "name": "Quoted Author"},
                    }
                }
            },
            "legacy": {
                "id_str": "7770001",
                "created_at": "Thu Dec 17 10:00:00 +0000 2026",
                "full_text": "Quoted original claim",
                "extended_entities": {
                    "media": [{"type": "photo", "media_url_https": "https://pbs.twimg.com/media/q1.jpg"}]
                },
            },
        }
        entry = _make_graphql_tweet(
            "9000001",
            full_text="Truncated preview...",
            note_text=long_note,
            media_urls=[
                "https://pbs.twimg.com/media/img1.jpg",
                "https://pbs.twimg.com/media/img2.png",
                "https://pbs.twimg.com/media/img1.jpg",  # duplicate should be deduped
            ],
            quoted=quoted_raw,
            sort_index="2000",
        )
        payload = json.loads(_wrap_bookmarks_response([entry]))
        records, cursor = bm_mod.parse_bookmarks_timeline(payload, bookmarked_at="2026-12-18T00:00:00+00:00")
        self.assertEqual(len(records), 1)
        self.assertEqual(cursor, "CURSOR_NEXT")
        rec = records[0]
        self.assertEqual(rec["tweet_id"], "9000001")
        self.assertTrue(rec["is_bookmarked"])
        self.assertEqual(rec["source"], "bookmark")
        self.assertIn("https://example.com/playbook", rec["clean_text"])
        self.assertNotIn("https://t.co/abc123", rec["clean_text"])
        self.assertGreater(len(rec["clean_text"]), 300)
        self.assertEqual(rec["media_count"], 2)
        self.assertEqual([m["url"] for m in rec["media"]], [
            "https://pbs.twimg.com/media/img1.jpg",
            "https://pbs.twimg.com/media/img2.png",
        ])
        self.assertEqual(rec["quote_tweet_id"], "7770001")
        self.assertEqual(rec["quoted_tweet"]["author_handle"], "quotedauthor")
        self.assertEqual(rec["quoted_tweet"]["media_count"], 1)

    def test_watermark_stops_immediately_and_merges(self):
        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / "bookmarks_feed.json"
            existing = {
                "generated_at": "2026-12-17T00:00:00+00:00",
                "collector_status": "ok",
                "records": [
                    {
                        "tweet_id": "200",
                        "author_handle": "oldauthor",
                        "clean_text": "Already archived bookmark",
                        "bookmark_sort_index": "1500",
                        "bookmarked_at": "2026-12-17T00:00:00+00:00",
                    }
                ],
            }
            out_path.write_text(json.dumps(existing), encoding="utf-8")

            entries = [
                _make_graphql_tweet("300", full_text="Brand new bookmark", sort_index="2000"),
                _make_graphql_tweet("200", full_text="Old watermark", sort_index="1500"),
                _make_graphql_tweet("100", full_text="Older than watermark — should not ingest", sort_index="1000"),
            ]
            session = _FakeSession(lambda url, hdrs: _FakeResp(200, _wrap_bookmarks_response(entries)))
            feed = bm_mod.collect_bookmarks(
                out_path,
                auth_token="secret_auth_tok",
                ct0="secret_ct0_tok",
                max_pages=3,
                session_factory=lambda: session,
            )
            self.assertEqual(feed["collector_status"], "ok")
            self.assertTrue(feed["watermark_hit"])
            self.assertEqual(feed["pages_fetched"], 1)
            self.assertEqual(feed["new_bookmarks"], 1)
            ids = [r["tweet_id"] for r in feed["records"]]
            self.assertEqual(ids, ["300", "200"])
            self.assertNotIn("100", ids)
            self.assertEqual(len(session.calls), 1)

    def test_auth_expired_401_and_403_preserve_prior_records(self):
        for status_code in (401, 403):
            with self.subTest(status_code=status_code), tempfile.TemporaryDirectory() as td:
                out_path = Path(td) / "bookmarks_feed.json"
                existing = {
                    "collector_status": "ok",
                    "records": [{"tweet_id": "555", "clean_text": "Preserved bookmark"}],
                }
                out_path.write_text(json.dumps(existing), encoding="utf-8")
                session = _FakeSession(lambda url, hdrs: _FakeResp(status_code, '{"errors":[{"code":32}]}'))
                feed = bm_mod.collect_bookmarks(
                    out_path,
                    auth_token="expired_tok",
                    ct0="expired_ct0",
                    session_factory=lambda: session,
                )
                self.assertEqual(feed["collector_status"], "BOOKMARKS_AUTH_EXPIRED")
                self.assertEqual(feed["bookmarks_status"], "auth_expired")
                self.assertEqual(len(feed["records"]), 1)
                self.assertEqual(feed["records"][0]["tweet_id"], "555")
                self.assertNotIn("expired_tok", str(feed.get("error") or ""))
                # Disk file also preserves prior record
                saved = json.loads(out_path.read_text(encoding="utf-8"))
                self.assertEqual(saved["collector_status"], "BOOKMARKS_AUTH_EXPIRED")
                self.assertEqual(len(saved["records"]), 1)

    def test_dynamic_query_id_regex_and_self_healing_retry(self):
        sample_js = '...foo:{queryId:"AbC123_XyZ-9",operationName:"Bookmarks",operationType:"query"}...'
        self.assertEqual(bm_mod.extract_bookmarks_query_id_from_js(sample_js), "AbC123_XyZ-9")

        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / "bookmarks_feed.json"
            entry = _make_graphql_tweet("808", full_text="Recovered via new queryId")

            def handler(url, hdrs):
                if "/i/bookmarks" in url:
                    return _FakeResp(
                        200,
                        '<script src="https://abs.twimg.com/responsive-web/client-web/main.abc123.js"></script>',
                        headers={"Set-Cookie": "ct0=fresh_ct0_val; Path=/; Secure"},
                    )
                if "main.abc123.js" in url:
                    return _FakeResp(200, sample_js)
                if "AbC123_XyZ-9/BookmarkTimeline" in url:
                    self.assertEqual(hdrs.get("x-csrf-token"), "fresh_ct0_val")
                    return _FakeResp(200, _wrap_bookmarks_response([entry], cursor=""))
                # Initial stale queryId returns 404
                return _FakeResp(404, "Not Found")

            session = _FakeSession(handler)
            feed = bm_mod.collect_bookmarks(
                out_path,
                auth_token="valid_tok",
                ct0="",  # forces dynamic ct0 hydration too!
                session_factory=lambda: session,
            )
            self.assertEqual(feed["collector_status"], "ok")
            self.assertEqual(feed["bookmarks_query_id"], "AbC123_XyZ-9")
            self.assertEqual(feed["new_bookmarks"], 1)
            self.assertEqual(feed["records"][0]["tweet_id"], "808")

    def test_wave80_reverse_query_id_and_chunk_bundle_discovery(self):
        rev_js = '...op:{operationName:"Bookmarks",queryId:"RevQid_80-Zz",operationType:"query"}...'
        self.assertEqual(bm_mod.extract_bookmarks_query_id_from_js(rev_js), "RevQid_80-Zz")

        page_html = (
            '<script src="https://abs.twimg.com/responsive-web/client-web/api.111aaa.js"></script>'
            '<script src="https://abs.twimg.com/responsive-web/client-web/bundle.Bookmarks.222bbb.js"></script>'
            '<script src="https://abs.twimg.com/responsive-web/client-web/shared~loader.333ccc.js"></script>'
        )
        urls = bm_mod.extract_main_bundle_urls(page_html)
        self.assertEqual(len(urls), 3)

        seen_cookies = []

        def handler(url, hdrs):
            if url == "https://x.com/home":
                seen_cookies.append(hdrs.get("Cookie", ""))
                return _FakeResp(200, page_html)
            if "bundle.Bookmarks.222bbb.js" in url:
                return _FakeResp(200, rev_js)
            return _FakeResp(200, "var x = 1;")

        session = _FakeSession(handler)
        qid = bm_mod.discover_bookmarks_query_id(session, auth_token="tok_80", ct0="csrf_80")
        self.assertEqual(qid, "RevQid_80-Zz")
        self.assertIn("auth_token=tok_80; ct0=csrf_80", seen_cookies)

    def test_wave80_transaction_id_header_injection(self):
        seen_calls = []

        class _MockTxClient:
            def generate_transaction_id(self, *, method: str, path: str) -> str:
                seen_calls.append((method, path))
                return "mock-tx-id-w80"

        entry = _make_graphql_tweet("909", full_text="Tx header verified")
        session = _FakeSession(lambda url, hdrs: _FakeResp(200, _wrap_bookmarks_response([entry], cursor="")))
        status, payload, _ = bm_mod._fetch_bookmarks_page(
            session, "QidTx80", "tok_80", "csrf_80", tx_client=_MockTxClient()
        )
        self.assertEqual(status, 200)
        self.assertEqual(session.calls[0]["headers"].get("x-client-transaction-id"), "mock-tx-id-w80")
        self.assertEqual(seen_calls, [("GET", "/i/api/graphql/QidTx80/BookmarkTimeline")])

        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / "bookmarks_feed.json"
            session2 = _FakeSession(lambda url, hdrs: _FakeResp(200, _wrap_bookmarks_response([entry], cursor="")))
            with mock.patch.object(bm_mod, "_build_transaction_client", return_value=_MockTxClient()):
                feed = bm_mod.collect_bookmarks(
                    out_path,
                    auth_token="tok_80",
                    ct0="csrf_80",
                    session_factory=lambda: session2,
                )
            self.assertEqual(feed["collector_status"], "ok")
            self.assertEqual(session2.calls[0]["headers"].get("x-client-transaction-id"), "mock-tx-id-w80")

    def test_wave83_http_422_missing_features_self_heal(self) -> None:
        """HTTP 422 missing feature flags are parsed, defaulted to False, and retried."""
        feats = bm_mod._extract_missing_features_from_422(
            {
                "errors": [
                    {
                        "message": "The following features cannot be null: responsive_web_grok_bio_auto_translation_is_enabled, rweb_video_timestamps_enabled",
                        "code": 366,
                    }
                ]
            }
        )
        self.assertEqual(
            feats,
            [
                "responsive_web_grok_bio_auto_translation_is_enabled",
                "rweb_video_timestamps_enabled",
            ],
        )

        class _FakeResp:
            def __init__(self, status_code: int, body: dict, url: str = "https://x.com/i/api/graphql/qid/Bookmarks"):
                self.status_code = status_code
                self.text = json.dumps(body)
                self.url = url
                self.cookies = {"ct0": "csrf_tok"}
                self.headers = {}

        calls = []

        class _FakeSession:
            cookies = {"ct0": "csrf_tok"}
            def get(self, url, headers=None, timeout=None):
                calls.append(url)
                if len(calls) == 1:
                    return _FakeResp(
                        422,
                        {
                            "errors": [
                                {"message": "The following features cannot be null: x_new_flag_2026"}
                            ]
                        },
                    )
                return _FakeResp(
                    200,
                    {
                        "data": {
                            "bookmark_timeline_v2": {
                                "timeline": {
                                    "instructions": []
                                }
                            }
                        }
                    },
                )

        sess = _FakeSession()
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "bookmarks_feed.json"
            feed = bm_mod.collect_bookmarks(
                out,
                auth_token="tok",
                ct0="csrf_tok",
                session_factory=lambda: sess,
                dry_run=True,
            )
            self.assertEqual(feed["collector_status"], "ok")
            self.assertEqual(len(calls), 2)
            self.assertIn("x_new_flag_2026", calls[1])

    def test_wave85_bookmark_timeline_provided_variables_and_params(self) -> None:
        """BookmarkTimeline sends all 14 Relay providedVariables inside variables and omits features."""
        seen_urls = []
        class _FakeResp:
            status_code = 200
            text = json.dumps({"data": {"bookmark_timeline_v2": {"timeline": {"instructions": []}}}})
            url = "https://x.com/i/api/graphql/rghRTHwjOcm9lSMWjHmpBg/BookmarkTimeline"
            cookies = {"ct0": "csrf_tok"}
            headers = {}

        class _FakeSession:
            cookies = {"ct0": "csrf_tok"}
            def get(self, url, headers=None, timeout=None):
                seen_urls.append((url, headers or {}))
                return _FakeResp()

        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "bookmarks_feed.json"
            feed = bm_mod.collect_bookmarks(
                out,
                auth_token="tok",
                ct0="csrf_tok",
                session_factory=lambda: _FakeSession(),
                dry_run=True,
            )
            self.assertEqual(feed["collector_status"], "ok")
            self.assertEqual(len(seen_urls), 1)
            req_url, req_hdrs = seen_urls[0]
            self.assertIn("/BookmarkTimeline?", req_url)
            self.assertNotIn("features=", req_url)
            self.assertEqual(req_hdrs.get("Content-Type"), "application/json")
            import urllib.parse
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(req_url).query)
            vars_obj = json.loads(qs["variables"][0])
            self.assertTrue(vars_obj["__relay_internal__pv__xclientsfeaturesappviewerisloggedinrelayprovider"])
            self.assertEqual(len([k for k in vars_obj if k.startswith("__relay_internal__pv__")]), 14)

    def test_wave86_2026_xweb_tweet_schema_parsing(self) -> None:
        """2026 x-web BookmarkTimeline Tweet shape (details.full_text, created_at_ms, media_entities2, counts, quoted_tweet_results)."""
        xweb_tweet = {
            "__typename": "Tweet",
            "rest_id": "2132627568260182416",
            "created_at_ms": 1797609600000,
            "details": {"full_text": "2026 x-web regular tweet text with https://t.co/abc"},
            "counts": {"favorite_count": 42, "reply_count": 5, "retweet_count": 11, "quote_count": 2},
            "core": {
                "user_results": {
                    "result": {
                        "rest_id": "999",
                        "core": {"screen_name": "canadaquant", "name": "Canada Quant"},
                    }
                }
            },
            "legacy": {
                "entities": {
                    "urls": [{"url": "https://t.co/abc", "expanded_url": "https://example.com/post"}]
                }
            },
            "media_entities2": [
                {"type": "photo", "media_url_https": "https://pbs.twimg.com/media/test2026.jpg", "ext_alt_text": "Chart"}
            ],
            "quoted_tweet_results": {
                "result": {
                    "rest_id": "2130000000000000001",
                    "created_at_ms": 1797523200000,
                    "details": {"full_text": "Quoted 2026 text"},
                    "core": {"user_results": {"result": {"core": {"screen_name": "quoteduser", "name": "Quoted"}}}},
                }
            },
        }
        rec = bm_mod.parse_graphql_tweet(xweb_tweet, sort_index="123", bookmarked_at="2026-12-18T17:00:00Z")
        self.assertIsNotNone(rec)
        self.assertEqual(rec["author_handle"], "canadaquant")
        self.assertEqual(rec["clean_text"], "2026 x-web regular tweet text with https://example.com/post")
        self.assertEqual(rec["posted_at"], "2026-12-18T16:00:00Z")
        self.assertEqual(rec["likes"], 42)
        self.assertEqual(rec["replies"], 5)
        self.assertEqual(rec["reposts"], 11)
        self.assertEqual(rec["media_count"], 1)
        self.assertEqual(rec["media"][0]["url"], "https://pbs.twimg.com/media/test2026.jpg")
        self.assertEqual(rec["quote_tweet_id"], "2130000000000000001")
        self.assertEqual(rec["quoted_tweet"]["clean_text"], "Quoted 2026 text")

    def test_snowflake_posted_at_fallback_when_no_created_fields(self):
        tid = "2132627568260182416"
        tweet = {
            "__typename": "Tweet",
            "rest_id": tid,
            "details": {"full_text": "Snowflake dated bookmark text"},
            "core": {
                "user_results": {
                    "result": {
                        "rest_id": "999",
                        "core": {"screen_name": "canadaquant", "name": "Canada Quant"},
                    }
                }
            },
            "legacy": {"id_str": tid},
        }
        rec = bm_mod.parse_graphql_tweet(tweet, sort_index="1", bookmarked_at="2026-12-18T17:00:00Z")
        self.assertIsNotNone(rec)
        ms = (int(tid) >> 22) + 1288834974657
        expected = datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertEqual(rec["posted_at"], expected)
        self.assertEqual(rec["clean_text"], "Snowflake dated bookmark text")

    def test_watermark_page1_refresh_repairs_later_incomplete_records(self):
        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / "bookmarks_feed.json"
            existing = {
                "generated_at": "2026-12-17T00:00:00+00:00",
                "collector_status": "ok",
                "records": [
                    {
                        "tweet_id": "200",
                        "author_handle": "oldauthor",
                        "clean_text": "Already archived bookmark",
                        "posted_at": "2026-12-17T12:00:00+00:00",
                        "bookmark_sort_index": "1500",
                        "bookmarked_at": "2026-12-17T00:00:00+00:00",
                    },
                    {
                        "tweet_id": "100",
                        "author_handle": "oldauthor",
                        "clean_text": "",
                        "posted_at": "",
                        "bookmark_sort_index": "1000",
                        "bookmarked_at": "2026-12-16T00:00:00+00:00",
                    },
                ],
            }
            out_path.write_text(json.dumps(existing), encoding="utf-8")
            entries = [
                _make_graphql_tweet("200", full_text="Already archived bookmark", sort_index="1500"),
                _make_graphql_tweet("100", full_text="Repaired page one text", sort_index="1000"),
            ]
            session = _FakeSession(lambda url, hdrs: _FakeResp(200, _wrap_bookmarks_response(entries)))
            feed = bm_mod.collect_bookmarks(
                out_path,
                auth_token="secret_auth_tok",
                ct0="secret_ct0_tok",
                max_pages=3,
                session_factory=lambda: session,
            )
            self.assertTrue(feed["watermark_hit"])
            self.assertEqual(feed["new_bookmarks"], 0)
            self.assertEqual(feed["pages_fetched"], 1)
            by_id = {r["tweet_id"]: r for r in feed["records"]}
            self.assertIn("Repaired page one text", by_id["100"]["clean_text"])
            self.assertTrue(str(by_id["100"].get("posted_at") or "").strip())
            self.assertEqual(by_id["100"]["bookmarked_at"], "2026-12-16T00:00:00+00:00")
            self.assertEqual(by_id["200"]["bookmarked_at"], "2026-12-17T00:00:00+00:00")


class TestLinkedInCloudCollector(unittest.TestCase):
    def test_full_untruncated_text_and_multi_image_carousel_deduped(self):
        long_text = ("Line of deep B2B outbound teardown with exact metrics and copy. " * 60).strip()
        raw_item = {
            "urn": "urn:li:activity:7200000000000000001",
            "content": long_text,
            "text": long_text[:120] + "...",  # shorter preview must NOT win
            "postedAt": "2026-12-17T14:30:00Z",
            "linkedinUrl": "https://www.linkedin.com/feed/update/urn:li:activity:7200000000000000001/",
            "author": {"name": "Nick Abraham"},
            "likes": 312,
            "comments": 48,
            "reposts": 19,
            "postImages": [
                {"url": "https://media.licdn.com/dms/image/slide1.jpg", "altText": "Slide 1"},
                {"url": "https://media.licdn.com/dms/image/slide2.jpg", "altText": "Slide 2"},
            ],
            "carouselImages": [
                "https://media.licdn.com/dms/image/slide2.jpg",  # duplicate across fields
                "https://media.licdn.com/dms/image/slide3.jpg",
                "https://media.licdn.com/dms/image/slide4.jpg",
            ],
        }
        expert = {"handle": "nick-abraham", "profile_url": "https://www.linkedin.com/in/nick-abraham/", "display_name": "Nick Abraham"}
        rec = li_mod.map_linkedin_post(raw_item, expert)
        self.assertEqual(rec["post_id"], "urn:li:activity:7200000000000000001")
        self.assertEqual(rec["text"], long_text)
        self.assertGreater(len(rec["text"]), 3000)
        self.assertEqual(rec["media_count"], 4)
        self.assertEqual([m["index"] for m in rec["media"]], [0, 1, 2, 3])
        self.assertEqual([m["url"] for m in rec["media"]], [
            "https://media.licdn.com/dms/image/slide1.jpg",
            "https://media.licdn.com/dms/image/slide2.jpg",
            "https://media.licdn.com/dms/image/slide3.jpg",
            "https://media.licdn.com/dms/image/slide4.jpg",
        ])
        self.assertEqual(rec["likes"], 312)
        self.assertEqual(rec["comments"], 48)
        self.assertEqual(rec["reposts"], 19)

    def test_incremental_posted_limit_date_and_actor_fallback(self):
        with tempfile.TemporaryDirectory() as td:
            wl_path = Path(td) / "linkedin_watchlist.json"
            out_path = Path(td) / "linkedin_feed.json"
            wl_path.write_text(
                json.dumps({
                    "experts": [
                        {"handle": "nick-abraham", "profile_url": "https://www.linkedin.com/in/nick-abraham/", "display_name": "Nick Abraham", "enabled": True},
                        {"handle": "outboundphd", "profile_url": "https://www.linkedin.com/in/outboundphd/", "display_name": "Outbound PhD", "enabled": True},
                    ]
                }),
                encoding="utf-8",
            )
            # Pre-seed one existing post for nick-abraham, none for outboundphd
            out_path.write_text(
                json.dumps({
                    "records": [
                        {
                            "post_id": "urn:li:activity:100",
                            "expert_handle": "nick-abraham",
                            "text": "Earlier post",
                            "posted_at": "2026-12-16T18:00:00+00:00",
                            "media": [],
                        }
                    ]
                }),
                encoding="utf-8",
            )

            seen_calls = []

            def fake_run_actor(actor_id, token, run_input):
                seen_calls.append((actor_id, run_input))
                # Force fallback to apimaestro for outboundphd
                if actor_id == li_mod.PRIMARY_ACTOR and "outboundphd" in str(run_input):
                    raise li_mod.ApifyApiError("Simulated primary actor outage")
                if "nick-abraham" in str(run_input):
                    return [{"urn": "urn:li:activity:101", "content": "New incremental post", "postedAt": "2026-12-17T12:00:00Z"}]
                return [{"urn": "urn:li:activity:201", "postText": "Fallback actor post", "postedAt": "2026-12-17T15:00:00Z"}]

            feed = li_mod.collect_linkedin(
                wl_path,
                out_path,
                apify_token="apify_secret_123",
                initial_max_posts=25,
                incremental_max_posts=15,
                overlap_hours=24,
                run_actor=fake_run_actor,
                now=datetime(2026, 12, 18, 0, 0, tzinfo=timezone.utc),
            )
            self.assertEqual(feed["collector_status"], "ok")
            self.assertEqual(feed["experts_polled"], 2)
            self.assertEqual(feed["records_total"], 3)
            # nick-abraham had existing post on 2026-12-16 -> postedLimitDate = 2026-12-15, maxPosts = 15
            nick_call = [inp for aid, inp in seen_calls if "nick-abraham" in str(inp)][0]
            self.assertEqual(nick_call["postedLimitDate"], "2026-12-15")
            self.assertEqual(nick_call["maxPosts"], 15)
            # outboundphd had no existing posts -> no postedLimitDate, initial cap = 25, fell back to apimaestro
            phd_fallback = [inp for aid, inp in seen_calls if aid == li_mod.FALLBACK_ACTOR][0]
            self.assertNotIn("postedLimitDate", phd_fallback)
            self.assertEqual(phd_fallback["limit"], 25)

    def test_apify_token_missing_graceful_preservation(self):
        with tempfile.TemporaryDirectory() as td:
            wl_path = Path(td) / "linkedin_watchlist.json"
            out_path = Path(td) / "linkedin_feed.json"
            wl_path.write_text(json.dumps({"experts": [{"handle": "nick-abraham", "enabled": True}]}), encoding="utf-8")
            out_path.write_text(json.dumps({"records": [{"post_id": "urn:li:activity:99", "text": "Keep me"}]}), encoding="utf-8")

            feed = li_mod.collect_linkedin(wl_path, out_path, apify_token="")
            self.assertEqual(feed["collector_status"], "APIFY_TOKEN_MISSING")
            self.assertEqual(len(feed["records"]), 1)
            self.assertEqual(feed["records"][0]["post_id"], "urn:li:activity:99")


class TestAreaAWorkflowAndWatchlistHygiene(unittest.TestCase):
    def test_all_workflows_preserve_sibling_cloud_files(self):
        wf_dir = REPO_ROOT / ".github" / "workflows"
        expected_siblings = [
            "feed.json",
            "watchlist.json",
            "bookmarks_feed.json",
            "linkedin_feed.json",
            "linkedin_watchlist.json",
        ]
        for wf_name in ("x-cloud-collector.yml", "x-bookmarks-collector.yml", "linkedin-cloud-collector.yml"):
            text = (wf_dir / wf_name).read_text(encoding="utf-8")
            for fname in expected_siblings:
                self.assertIn(fname, text, f"{wf_name} must preserve {fname}")

    def test_seed_watchlists_valid(self):
        li_wl = json.loads((REPO_ROOT / "config" / "linkedin_watchlist.json").read_text(encoding="utf-8"))
        handles = [e["handle"] for e in li_wl["experts"]]
        self.assertEqual(handles, ["nick-abraham", "outboundphd"])
        self.assertTrue(all(e["enabled"] for e in li_wl["experts"]))

        x_wl = json.loads((REPO_ROOT / "config" / "x_watchlist.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(x_wl["handles"]), 33)
        self.assertIn("blackhatwizardd", x_wl["handles"])
        self.assertIn("danielfazio", x_wl["handles"])
        self.assertIn("maxmaxionlabs", x_wl["handles"])


    def test_wave81_xweb_vite_relay_backtick_discovery(self):
        """Wave 81: discover Bookmarks queryId from 2026 Vite x-web entry-client -> startup -> chunk."""
        html = (
            '<html><script type="module" '
            'src="https://abs.twimg.com/x-web/x-web/entry-client-abc123.js"></script></html>'
        )
        entry_js = 'const deps=["assets/startup-111.js","assets/startup-dynamic-222.js"];'
        startup_js = 'params:{id:`dtlRz5MqxjwWNFevJierMw`,name:`bookmarksAddToFolderFoldersQuery`,text:null}'
        startup_dyn_js = 'IBookmarksIndexRoute:()=>import("./bm-chunk-999.js")'
        bm_chunk_js = 'const op={params:{id:`LiveViteBmQid2026XYZ`,metadata:{},name:`bookmarkCollectionQuery`,operationKind:`query`,text:null}};'

        class FakeSession:
            def __init__(self):
                self.cookies = {}
                self.urls = []

            def get(self, url, headers=None, timeout=20):
                self.urls.append(url)
                if url == "https://x.com/home":
                    return _FakeResp(200, text=html, url=url)
                if url.endswith("entry-client-abc123.js"):
                    return _FakeResp(200, text=entry_js, url=url)
                if url.endswith("startup-111.js"):
                    return _FakeResp(200, text=startup_js, url=url)
                if url.endswith("startup-dynamic-222.js"):
                    return _FakeResp(200, text=startup_dyn_js, url=url)
                if url.endswith("bm-chunk-999.js"):
                    return _FakeResp(200, text=bm_chunk_js, url=url)
                return _FakeResp(404, text="", url=url)

        sess = FakeSession()
        qid = bm_mod.discover_bookmarks_query_id(
            sess, auth_token="tok", ct0="csrf"
        )
        self.assertEqual(qid, "LiveViteBmQid2026XYZ")
        # Ensure bookmarksAddToFolderFoldersQuery is NOT mistaken for Bookmarks
        self.assertIsNone(bm_mod.extract_bookmarks_query_id_from_js(startup_js))


class TestXCloudCollector403Fallback(unittest.TestCase):
    def _make_403(self, url: str) -> urllib.error.HTTPError:
        return urllib.error.HTTPError(url, 403, "Forbidden", hdrs=None, fp=None)

    def test_fxembed_403_falls_back_to_vxtwitter_and_syndication(self):
        called_urls = []

        def fake_fetch_vx(url: str) -> str:
            called_urls.append(url)
            if "api.fxtwitter.com" in url:
                raise self._make_403(url)
            if "api.vxtwitter.com" in url:
                return json.dumps({
                    "tweetID": "1900000000000000001",
                    "tweetURL": "https://x.com/nickabraham12/status/1900000000000000001",
                    "text": "Recovered cleanly from VxTwitter after FxEmbed 403.",
                    "user_screen_name": "nickabraham12",
                    "user_name": "Nick Abraham",
                    "date_epoch": 1797508800,
                    "likes": 88,
                    "replies": 9,
                    "retweets": 14,
                    "media_extended": [{"url": "https://pbs.twimg.com/media/vx1.jpg", "type": "image"}],
                })
            raise AssertionError(f"Unexpected URL: {url}")

        payload_vx = xc_mod.fetch_status_payload("nickabraham12", "1900000000000000001", fetch=fake_fetch_vx)
        rec_vx = xc_mod.map_status("nickabraham12", payload_vx)
        self.assertEqual(rec_vx["tweet_id"], "1900000000000000001")
        self.assertEqual(rec_vx["author_handle"], "nickabraham12")
        self.assertEqual(rec_vx["likes"], 88)
        self.assertEqual(rec_vx["media_count"], 1)
        self.assertIn("VxTwitter", rec_vx["clean_text"])
        self.assertTrue(any("api.vxtwitter.com" in u for u in called_urls))

        # When both FxEmbed and VxTwitter return 403, fall back to cdn.syndication.twimg.com
        called_syn = []

        def fake_fetch_syn(url: str) -> str:
            called_syn.append(url)
            if "api.fxtwitter.com" in url or "api.vxtwitter.com" in url:
                raise self._make_403(url)
            if "cdn.syndication.twimg.com/tweet-result" in url:
                return json.dumps({
                    "id_str": "1900000000000000002",
                    "text": "Recovered cleanly from Syndication after double 403.",
                    "created_at": "2026-12-17T12:00:00.000Z",
                    "user": {"id_str": "42", "screen_name": "nickabraham12", "name": "Nick Abraham"},
                    "favorite_count": 31,
                    "conversation_count": 4,
                    "mediaDetails": [{"media_url_https": "https://pbs.twimg.com/media/syn1.jpg", "type": "photo"}],
                })
            raise AssertionError(f"Unexpected URL: {url}")

        payload_syn = xc_mod.fetch_status_payload("nickabraham12", "1900000000000000002", fetch=fake_fetch_syn)
        rec_syn = xc_mod.map_status("nickabraham12", payload_syn)
        self.assertEqual(rec_syn["tweet_id"], "1900000000000000002")
        self.assertEqual(rec_syn["likes"], 31)
        self.assertEqual(rec_syn["posted_at"], "2026-12-17T12:00:00+00:00")
        self.assertEqual(rec_syn["media_count"], 1)
        self.assertTrue(any("cdn.syndication.twimg.com" in u for u in called_syn))

    def test_all_endpoints_403_preserves_prior_records(self):
        with tempfile.TemporaryDirectory() as td:
            wl_path = Path(td) / "watchlist.json"
            out_path = Path(td) / "feed.json"
            wl_path.write_text(json.dumps({"handles": ["nickabraham12"]}), encoding="utf-8")
            prior_record = {
                "kind": "tweet",
                "tweet_id": "1900000000000000099",
                "author_handle": "nickabraham12",
                "clean_text": "Prior record preserved during 403 wave",
                "raw_text": "Prior record preserved during 403 wave",
                "posted_at": "2026-12-17T10:00:00+00:00",
            }
            out_path.write_text(json.dumps({"records": [prior_record]}), encoding="utf-8")

            def always_403(url: str) -> str:
                if "fxtwitter.com/nickabraham12" in url and "/status/" not in url and not url.endswith(".xml"):
                    return '<a href="/nickabraham12/status/1900000000000000100">post</a>'
                raise self._make_403(url)

            summary = xc_mod.collect(
                wl_path,
                out_path,
                fetch=always_403,
                workers=1,
                now=datetime(2026, 12, 18, 0, 0, tzinfo=timezone.utc),
            )
            self.assertEqual(summary["records_total"], 1)
            self.assertGreaterEqual(len(summary["errors"]), 1)
            saved = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(len(saved["records"]), 1)
            self.assertEqual(saved["records"][0]["tweet_id"], "1900000000000000099")

    def test_fetch_text_retries_403_with_rotated_user_agents(self):
        seen_uas = []
        sleeps = []

        class _FakeUrlopenResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b'{"ok": true}'

        def fake_urlopen(req, timeout=None):
            seen_uas.append(req.get_header("User-agent"))
            if len(seen_uas) < 3:
                raise self._make_403(req.full_url)
            return _FakeUrlopenResp()

        with mock.patch.object(xc_mod.urllib.request, "urlopen", side_effect=fake_urlopen),              mock.patch.object(xc_mod.time, "sleep", side_effect=lambda s: sleeps.append(s)):
            body = xc_mod.fetch_text("https://api.fxtwitter.com/nickabraham12/status/123")

        self.assertEqual(body, '{"ok": true}')
        self.assertEqual(len(seen_uas), 3)
        self.assertEqual(len(set(seen_uas)), 3)
        # Wave 94: 403 also records a shared rate-limit cooldown, so _wait_rate_limit
        # may add extra sleeps on top of the 2 retry backoffs.
        self.assertGreaterEqual(len(sleeps), 2)
        self.assertTrue(all(s > 0 for s in sleeps))

    def test_curl_cffi_sends_no_mismatched_user_agent(self):
        captured = {}
        ua_calls = []

        class _FakeResp:
            status_code = 200
            text = "<html>ok</html>"
            headers = {}

        class _FakeSession:
            def get(self, url, headers=None, timeout=None, allow_redirects=True):
                captured["headers"] = dict(headers or {})
                return _FakeResp()

        class _FakeCurlRequests:
            @staticmethod
            def Session(impersonate=None):
                captured["impersonate"] = impersonate
                return _FakeSession()

        def _fake_ua():
            ua_calls.append(1)
            return "Mozilla/5.0 Firefox/131"

        with mock.patch.object(xc_mod, "_curl_requests", _FakeCurlRequests), \
             mock.patch.object(xc_mod, "_TLS_SESSIONS", threading.local()), \
             mock.patch.object(xc_mod, "_wait_rate_limit", lambda: None), \
             mock.patch.object(xc_mod, "_next_user_agent", _fake_ua):
            body = xc_mod.fetch_text("https://fxtwitter.com/nickabraham12")

        self.assertEqual(body, "<html>ok</html>")
        self.assertEqual(ua_calls, [], "curl_cffi path must not rotate/override User-Agent")
        hdrs = {k.lower() for k in captured["headers"]}
        self.assertNotIn("user-agent", hdrs)
        self.assertFalse(any(h.startswith("sec-fetch") for h in hdrs))
        self.assertIn("accept", hdrs)
        self.assertIn("accept-language", hdrs)
        self.assertEqual(captured["impersonate"], "chrome")

    def test_403_triggers_rate_limit_backoff(self):
        recorded = []

        class _FakeResp:
            status_code = 403
            text = ""
            headers = {}

        class _FakeSession:
            def get(self, *a, **k):
                return _FakeResp()

        class _FakeCurlRequests:
            @staticmethod
            def Session(impersonate=None):
                return _FakeSession()

        with mock.patch.object(xc_mod, "_curl_requests", _FakeCurlRequests), \
             mock.patch.object(xc_mod, "_TLS_SESSIONS", threading.local()), \
             mock.patch.object(xc_mod, "_wait_rate_limit", lambda: None), \
             mock.patch.object(xc_mod, "_record_rate_limit", recorded.append), \
             mock.patch.object(xc_mod.time, "sleep", lambda s: None):
            with self.assertRaises(urllib.error.HTTPError):
                xc_mod.fetch_text("https://fxtwitter.com/nickabraham12")

        self.assertEqual(len(recorded), 2, f"403 must record backoff on each retry, got {recorded}")
        for d in recorded:
            self.assertGreaterEqual(d, 1.2)


if __name__ == "__main__":
    unittest.main()
