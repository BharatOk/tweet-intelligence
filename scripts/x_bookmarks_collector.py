#!/usr/bin/env python3
"""D-128 Remote GitHub Actions X Account Bookmarks Collector (zero Brave dependency).

Uses curl_cffi Chrome TLS/JA3/HTTP2 impersonation with encrypted GitHub Secrets
(X_AUTH_TOKEN, X_CT0), dynamic ct0 hydration/rotation, self-healing GraphQL
Bookmarks queryId discovery from X's main.*.js bundle, gentle single-page
incremental watermark polling, full NoteTweet + quoted tweet + all media
preservation, and honest BOOKMARKS_AUTH_EXPIRED detection without wiping prior
records.

Never logs secret cookie/token values.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import tempfile
import urllib.parse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Callable

# Public X web client bearer token (standard non-secret web bundle token).
X_WEB_BEARER = (
    "AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D"
    "1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA"
)
DEFAULT_BOOKMARKS_QUERY_ID = "rghRTHwjOcm9lSMWjHmpBg"
DEFAULT_BOOKMARKS_OP_NAME = "BookmarkTimeline"

# 2026 Vite x-web Relay providedVariables required in `variables` for BookmarkTimeline.
BOOKMARK_TIMELINE_PROVIDED_VARS: dict[str, bool] = {
    "__relay_internal__pv__xclientsfeaturesappviewerisloggedinrelayprovider": True,
    "__relay_internal__pv__xclientsfeaturestweetcomponentssupplementaryframeenabledrelayprovider": False,
    "__relay_internal__pv__replydownvoteenabledrelayprovider": False,
    "__relay_internal__pv__xclientsfeaturestweetcomponentspostctapostctafetchenabledrelayprovider": False,
    "__relay_internal__pv__xclientsfeaturestweetcomponentsgrokanalyzepostrelayprovider": False,
    "__relay_internal__pv__xclientsfeaturestranslationgroktranslatedpostenabledrelayprovider": False,
    "__relay_internal__pv__xclientsfeaturestranslationnoteautotranslationenabledrelayprovider": False,
    "__relay_internal__pv__brandpartnerlabelenabledrelayprovider": False,
    "__relay_internal__pv__brandpartnerreviewenabledrelayprovider": False,
    "__relay_internal__pv__xclientsfeaturestweetcomponentsmediavideochaptersfetchenabledrelayprovider": False,
    "__relay_internal__pv__composerv2enabledrelayprovider": False,
    "__relay_internal__pv__xclientsfeaturestweetliveeventpostcontextliveeventpostcontextenabledrelayprovider": False,
    "__relay_internal__pv__xclientsfeaturestweetsportspostcontextenabledrelayprovider": False,
    "__relay_internal__pv__timelineuserbioautotranslationrelayprovider": False,
}
TIMEOUT_S = 20
DEFAULT_COUNT = 20
DEFAULT_MAX_PAGES = 1
MAX_RECORDS = 2000

_REPO_ROOT = Path(__file__).resolve().parent.parent

BOOKMARKS_FEATURES: dict[str, bool] = {
    "graphql_timeline_v2_bookmark_timeline": True,
    "rweb_tipjar_consumption_enabled": True,
    "responsive_web_graphql_exclude_directive_enabled": True,
    "verified_phone_label_enabled": False,
    "creator_subscriptions_tweet_preview_api_enabled": True,
    "responsive_web_graphql_timeline_navigation_enabled": True,
    "responsive_web_graphql_skip_user_profile_image_extensions_enabled": False,
    "communities_web_enable_tweet_community_results_fetch": True,
    "c9s_tweet_anatomy_moderator_badge_enabled": True,
    "articles_preview_enabled": True,
    "responsive_web_edit_tweet_api_enabled": True,
    "graphql_is_translatable_rweb_tweet_is_translatable_enabled": True,
    "view_counts_everywhere_api_enabled": True,
    "longform_notetweets_consumption_enabled": True,
    "responsive_web_twitter_article_tweet_consumption_enabled": True,
    "tweet_awards_web_tipping_enabled": False,
    "creator_subscriptions_quote_tweet_preview_enabled": False,
    "freedom_of_speech_not_reach_fetch_enabled": True,
    "standardized_nudges_misinfo": True,
    "tweet_with_visibility_results_prefer_gql_limited_actions_policy_enabled": True,
    "rweb_video_timestamps_enabled": True,
    "longform_notetweets_rich_text_read_enabled": True,
    "longform_notetweets_inline_media_enabled": True,
    "responsive_web_enhance_cards_enabled": False,
}

_QUERY_ID_RE = re.compile(
    r'queryId\s*:\s*["\'`]([A-Za-z0-9_-]+)["\'`]\s*,\s*operationName\s*:\s*["\'`]Bookmarks["\'`]'
)
_QUERY_ID_REV_RE = re.compile(
    r'operationName\s*:\s*["\'`]Bookmarks["\'`][^}]{0,120}?queryId\s*:\s*["\'`]([A-Za-z0-9_-]+)["\'`]'
)
# 2026 Vite x-web Relay persisted-query artifacts: params:{id:`...`,metadata:{},name:`bookmarkCollectionQuery`,...}
_RELAY_ANY_BOOKMARK_ID_FIRST_RE = re.compile(
    r'params\s*:\s*\{(?:[^{}]|\{[^{}]*\}){0,180}?\bid\s*:\s*["\'`]([A-Za-z0-9_-]{12,64})["\'`]'
    r'(?:[^{}]|\{[^{}]*\}){0,180}?\bname\s*:\s*["\'`]([A-Za-z0-9_]*[Bb]ookmark[A-Za-z0-9_]*)["\'`]'
)
_RELAY_ANY_BOOKMARK_NAME_FIRST_RE = re.compile(
    r'params\s*:\s*\{(?:[^{}]|\{[^{}]*\}){0,180}?\bname\s*:\s*["\'`]([A-Za-z0-9_]*[Bb]ookmark[A-Za-z0-9_]*)["\'`]'
    r'(?:[^{}]|\{[^{}]*\}){0,180}?\bid\s*:\s*["\'`]([A-Za-z0-9_-]{12,64})["\'`]'
)
_RELAY_EXCLUDE_SUBSTRS = (
    "addtofolder", "folder", "create", "delete", "remove", "mutation", "search", "edit", "rename"
)
_MAIN_JS_RE = re.compile(
    r'https://abs\.twimg\.com/responsive-web/client-web(?:-[a-z]+)?/(?:main|api|bundle\.Bookmarks|shared~[^"\'\s]+)\.[A-Za-z0-9._-]+\.js'
)
_XWEB_JS_RE = re.compile(
    r'https://abs\.twimg\.com/x-web/x-web/(?:assets/)?[A-Za-z0-9._-]+\.js'
)
_XWEB_ASSET_BASE = "https://abs.twimg.com/x-web/x-web/assets/"
_VITE_JS_CHUNK_RE = re.compile(r'["\'`](?:\.?/)?(?:assets/)?([A-Za-z0-9._-]+\.js)["\'`]')
_ONDEMAND_S_RE = re.compile(
    r'["\']ondemand\.s["\']\s*:\s*["\']([A-Za-z0-9_-]+)["\']'
)
_CT0_COOKIE_RE = re.compile(r'(?:^|;\s*|,\s*)ct0=([^;\s,]+)', re.IGNORECASE)


class AuthExpiredError(RuntimeError):
    """Raised when X rejects credentials (401/403/login redirect/auth error code)."""


class MissingDependencyError(RuntimeError):
    """Raised when curl_cffi is not installed in the runtime environment."""


def _default_session_factory():
    try:
        from curl_cffi import requests as cffi_requests  # type: ignore
    except ImportError as exc:
        raise MissingDependencyError(
            "curl_cffi is required for x_bookmarks_collector.py. "
            "Install it with: pip install curl_cffi"
        ) from exc
    return cffi_requests.Session(impersonate="chrome")


def _unique(seq):
    seen = set()
    out = []
    for item in seq:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _extract_ct0_from_response(resp: Any, session: Any = None) -> str:
    """Extract a rotated ct0 cookie from response headers or session cookies."""
    headers = getattr(resp, "headers", None) or {}
    # Handle case-insensitive or plain dict headers.
    set_cookie_vals: list[str] = []
    if hasattr(headers, "get_list"):
        try:
            set_cookie_vals.extend(headers.get_list("set-cookie") or [])
        except Exception:
            pass
    for k, v in (headers.items() if hasattr(headers, "items") else []):
        if str(k).lower() == "set-cookie":
            if isinstance(v, (list, tuple)):
                set_cookie_vals.extend(str(x) for x in v)
            else:
                set_cookie_vals.append(str(v))
    for raw in set_cookie_vals:
        m = _CT0_COOKIE_RE.search(raw)
        if m and m.group(1):
            return m.group(1).strip()

    for container in (getattr(resp, "cookies", None), getattr(session, "cookies", None)):
        if container is None:
            continue
        try:
            val = container.get("ct0")
            if val:
                return str(val).strip()
        except Exception:
            pass
    return ""


def _extract_relay_bookmark_ops(js_text: str) -> list[tuple[str, str]]:
    """Return list of (query_id, operation_name) for Relay bookmark artifacts in JS."""
    found: list[tuple[str, str]] = []
    if not js_text:
        return found
    for m in _RELAY_ANY_BOOKMARK_ID_FIRST_RE.finditer(js_text):
        found.append((m.group(1), m.group(2)))
    for m in _RELAY_ANY_BOOKMARK_NAME_FIRST_RE.finditer(js_text):
        found.append((m.group(2), m.group(1)))
    return _unique(found)


def extract_bookmarks_endpoint_from_js(js_text: str) -> tuple[str, str] | None:
    """Extract (query_id, operation_name) for Bookmarks GraphQL from an X JS bundle."""
    if not js_text:
        return None
    m = _QUERY_ID_RE.search(js_text) or _QUERY_ID_REV_RE.search(js_text)
    if m:
        return m.group(1), "Bookmarks"
    ops = _extract_relay_bookmark_ops(js_text)
    if not ops:
        return None
    # Prefer exact 2026 Vite x-web "BookmarkTimeline" first, then legacy "Bookmarks", then clean timeline queries.
    for qid, name in ops:
        if name == "BookmarkTimeline":
            return qid, name
    for qid, name in ops:
        if name == "Bookmarks":
            return qid, name
    for qid, name in ops:
        low = name.lower()
        if any(bad in low for bad in _RELAY_EXCLUDE_SUBSTRS):
            continue
        if "bookmark" in low:
            return qid, name
    return None


def extract_bookmarks_query_id_from_js(js_text: str) -> str | None:
    """Extract the Bookmarks GraphQL queryId from an X JS bundle (legacy or Vite x-web Relay)."""
    ep = extract_bookmarks_endpoint_from_js(js_text)
    return ep[0] if ep else None


def extract_main_bundle_urls(page_html: str) -> list[str]:
    """Find X web JS bundle URLs (both legacy client-web and 2026 Vite x-web) in HTML."""
    if not page_html:
        return []
    return _unique(_XWEB_JS_RE.findall(page_html) + _MAIN_JS_RE.findall(page_html))


def _extract_xweb_priority_chunks(entry_js: str) -> list[str]:
    """Extract prioritized x-web asset chunk URLs from an entry-client or startup JS file."""
    if not entry_js:
        return []
    names = _unique(_VITE_JS_CHUNK_RE.findall(entry_js))
    priority: list[str] = []
    rest: list[str] = []
    for name in names:
        low = name.lower()
        if low.startswith("startup") or "bookmark" in low or "graphql" in low or "timeline" in low:
            priority.append(_XWEB_ASSET_BASE + name)
        else:
            rest.append(_XWEB_ASSET_BASE + name)
    return _unique(priority + rest)


def _extract_bookmark_adjacent_chunks(startup_js: str) -> list[str]:
    """Find chunk filenames referenced near Bookmark/IBookmarksIndexRoute/history-bookmarks in startup JS."""
    if not startup_js:
        return []
    out: list[str] = []
    # Also resolve __vite__mapDeps([...]) indices when present in startup-dynamic.
    dep_list: list[str] = []
    dm = re.search(r'm\.f=\[([^\]]+)\]', startup_js)
    if dm:
        dep_list = re.findall(r'["\'`]assets/([A-Za-z0-9._-]+\.js)["\'`]', dm.group(1))
    for m in re.finditer(r'(?:IBookmarks|Bookmarks|bookmarks|bookmark-timelines)', startup_js):
        start = max(0, m.start() - 400)
        end = min(len(startup_js), m.end() + 400)
        window = startup_js[start:end]
        for fname in _VITE_JS_CHUNK_RE.findall(window):
            out.append(_XWEB_ASSET_BASE + fname)
        if dep_list:
            for im in re.finditer(r'__vite__mapDeps\(\[([0-9,\s]+)\]\)', window):
                for raw_i in im.group(1).split(","):
                    raw_i = raw_i.strip()
                    if raw_i.isdigit():
                        idx = int(raw_i)
                        if 0 <= idx < len(dep_list):
                            out.append(_XWEB_ASSET_BASE + dep_list[idx])
    return _unique(out)


def discover_bookmarks_endpoint(
    session: Any,
    timeout: float = TIMEOUT_S,
    auth_token: str = "",
    ct0: str = "",
) -> tuple[str, str] | None:
    """Fetch x.com -> client-web / Vite x-web JS bundles and extract (queryId, operationName)."""
    req_headers = {"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"}
    if auth_token:
        req_headers["Cookie"] = _build_cookie_header(auth_token, ct0)
    seen_js: set[str] = set()
    debug_ops: list[tuple[str, str]] = []
    for landing in ("https://x.com/home", "https://x.com/i/bookmarks", "https://x.com"):
        try:
            resp = session.get(
                landing,
                headers=req_headers,
                timeout=timeout,
            )
            status = int(getattr(resp, "status_code", 0) or 0)
            if status != 200:
                print(f"[x_bookmarks_discovery] landing={landing} status={status}", file=sys.stderr)
                continue
            html_text = getattr(resp, "text", "") or ""
            urls = extract_main_bundle_urls(html_text)
            print(f"[x_bookmarks_discovery] landing={landing} html_len={len(html_text)} entry_urls={urls[:5]}", file=sys.stderr)
            queue: list[str] = list(urls[:10])
            idx = 0
            max_fetch = 60
            fetched = 0
            while idx < len(queue) and fetched < max_fetch:
                js_url = queue[idx]
                idx += 1
                if js_url in seen_js:
                    continue
                seen_js.add(js_url)
                fetched += 1
                js_resp = session.get(js_url, timeout=timeout)
                if int(getattr(js_resp, "status_code", 0) or 0) != 200:
                    continue
                js_text = getattr(js_resp, "text", "") or ""
                ep = extract_bookmarks_endpoint_from_js(js_text)
                if ep:
                    print(f"[x_bookmarks_discovery] FOUND queryId={ep[0]} op={ep[1]} in {js_url}", file=sys.stderr)
                    return ep
                for op in _extract_relay_bookmark_ops(js_text):
                    if op not in debug_ops:
                        debug_ops.append(op)
                # Expand Vite x-web entry-client / startup chunks dynamically.
                if "/x-web/x-web/" in js_url:
                    fname = js_url.rsplit("/", 1)[-1]
                    if fname.startswith("entry-client"):
                        for ch in _extract_xweb_priority_chunks(js_text)[:15]:
                            if ch not in seen_js and ch not in queue:
                                queue.append(ch)
                    elif fname.startswith("startup"):
                        for ch in _extract_bookmark_adjacent_chunks(js_text)[:35]:
                            if ch not in seen_js and ch not in queue:
                                queue.append(ch)
        except Exception as exc:
            print(f"[x_bookmarks_discovery] landing={landing} exc={type(exc).__name__}", file=sys.stderr)
            continue
    if debug_ops:
        print(f"[x_bookmarks_discovery] candidate_bookmark_ops={debug_ops[:10]}", file=sys.stderr)
    return None


def discover_bookmarks_query_id(
    session: Any,
    timeout: float = TIMEOUT_S,
    auth_token: str = "",
    ct0: str = "",
) -> str | None:
    """Backward-compatible wrapper returning only the discovered Bookmarks queryId."""
    ep = discover_bookmarks_endpoint(session, timeout=timeout, auth_token=auth_token, ct0=ct0)
    return ep[0] if ep else None


def _build_api_headers(ct0: str) -> dict[str, str]:
    headers = {
        "Authorization": f"Bearer {X_WEB_BEARER}",
        "x-twitter-auth-type": "OAuth2Session",
        "x-twitter-active-user": "yes",
        "x-twitter-client-language": "en",
        "Accept": "*/*",
        "Referer": "https://x.com/i/bookmarks",
    }
    if ct0:
        headers["x-csrf-token"] = ct0
    return headers


def _build_cookie_header(auth_token: str, ct0: str) -> str:
    parts = [f"auth_token={auth_token}"]
    if ct0:
        parts.append(f"ct0={ct0}")
    return "; ".join(parts)


def _build_transaction_client(
    session: Any,
    auth_token: str,
    ct0: str,
    timeout: float = TIMEOUT_S,
) -> Any:
    """Best-effort X ClientTransaction helper for x-client-transaction-id header."""
    try:
        import bs4  # type: ignore
        from x_client_transaction import ClientTransaction  # type: ignore
        try:
            from x_client_transaction.utils import get_ondemand_file_url  # type: ignore
        except ImportError:
            from x_client_transaction import get_ondemand_file_url  # type: ignore
    except Exception:
        return None
    try:
        req_headers = {"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"}
        if auth_token:
            req_headers["Cookie"] = _build_cookie_header(auth_token, ct0)
        home_resp = session.get("https://x.com/home", headers=req_headers, timeout=timeout)
        if int(getattr(home_resp, "status_code", 0) or 0) != 200:
            return None
        home_html = getattr(home_resp, "text", "") or ""
        if not home_html:
            return None
        soup = bs4.BeautifulSoup(home_html, "html.parser")
        ondemand_url = ""
        try:
            ondemand_url = str(get_ondemand_file_url(response=soup) or "").strip()
        except Exception:
            ondemand_url = ""
        if not ondemand_url:
            m = _ONDEMAND_S_RE.search(home_html)
            if m and m.group(1):
                ondemand_url = (
                    f"https://abs.twimg.com/responsive-web/client-web/"
                    f"ondemand.s.{m.group(1)}a.js"
                )
        if not ondemand_url:
            return None
        od_resp = session.get(ondemand_url, timeout=timeout)
        if int(getattr(od_resp, "status_code", 0) or 0) != 200:
            return None
        ondemand_text = getattr(od_resp, "text", "") or ""
        if not ondemand_text:
            return None
        return ClientTransaction(
            home_page_response=soup,
            ondemand_file_response=ondemand_text,
        )
    except Exception:
        return None


def hydrate_ct0(session: Any, auth_token: str, ct0: str, timeout: float = TIMEOUT_S) -> str:
    """Ensure a valid ct0 CSRF token is available, hydrating from x.com if empty."""
    if ct0:
        return ct0
    resp = session.get(
        "https://x.com/i/bookmarks",
        headers={
            "Cookie": _build_cookie_header(auth_token, ""),
            "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        },
        timeout=timeout,
    )
    final_url = str(getattr(resp, "url", "") or "")
    status = int(getattr(resp, "status_code", 0) or 0)
    if status in (401, 403) or "/i/flow/login" in final_url or final_url.rstrip("/").endswith("/login"):
        raise AuthExpiredError(
            f"X rejected auth_token during ct0 hydration (HTTP {status}, url={final_url or 'login'})."
        )
    new_ct0 = _extract_ct0_from_response(resp, session=session)
    return new_ct0


def _unwrap_tweet_result(node: Any) -> dict[str, Any]:
    """Unwrap Tweet / TweetWithVisibilityResults / 2026 x-web tweetWithVisibility wrappers."""
    if not isinstance(node, dict):
        return {}
    cur = node
    for _ in range(3):
        if isinstance(cur.get("tweet"), dict):
            cur = cur["tweet"]
            continue
        twv = cur.get("tweetWithVisibility")
        if isinstance(twv, dict) and isinstance(twv.get("tweet"), dict):
            cur = twv["tweet"]
            continue
        break
    return cur


def _parse_x_created_at(raw: str | None) -> str:
    if not raw:
        return ""
    s = str(raw).strip()
    try:
        dt = parsedate_to_datetime(s)
        if dt is not None:
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).isoformat()
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except Exception:
        return ""


def _expand_tco_urls(text: str, legacy: dict, note_result: dict) -> tuple[str, list[str]]:
    mapping: dict[str, str] = {}

    def _absorb(entities: Any) -> None:
        if isinstance(entities, dict):
            for u in entities.get("urls") or []:
                if isinstance(u, dict) and u.get("url") and u.get("expanded_url"):
                    mapping.setdefault(str(u["url"]), str(u["expanded_url"]))

    _absorb(legacy.get("entities"))
    _absorb(note_result.get("entity_set"))
    expanded = text or ""
    for short in sorted(mapping, key=len, reverse=True):
        expanded = expanded.replace(short, mapping[short])
    links = _unique(u.rstrip(")]}>,.'\"") for u in re.findall(r"https?://[^\s]+", expanded))
    return expanded, links


def _extract_media(legacy: dict, tw: dict | None = None) -> list[dict[str, Any]]:
    tw_media = tw.get("media_entities2") if isinstance(tw, dict) and isinstance(tw.get("media_entities2"), list) else []
    ext = legacy.get("extended_entities") if isinstance(legacy.get("extended_entities"), dict) else {}
    ent = legacy.get("entities") if isinstance(legacy.get("entities"), dict) else {}
    raw_media = tw_media or ext.get("media") or ent.get("media") or []
    if not isinstance(raw_media, list):
        return []
    out: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    for item in raw_media:
        if not isinstance(item, dict):
            continue
        mtype = str(item.get("type") or "photo")
        url = str(item.get("media_url_https") or item.get("media_url") or item.get("url") or "").strip()
        video_url = ""
        vinfo = item.get("video_info")
        if isinstance(vinfo, dict):
            variants = [
                v for v in (vinfo.get("variants") or [])
                if isinstance(v, dict) and v.get("url") and "mp4" in str(v.get("content_type") or "")
            ]
            if variants:
                variants.sort(key=lambda v: int(v.get("bitrate") or 0), reverse=True)
                video_url = str(variants[0]["url"])
        dedupe_key = url or video_url
        if not dedupe_key or dedupe_key in seen_urls:
            continue
        seen_urls.add(dedupe_key)
        entry: dict[str, Any] = {
            "index": len(out),
            "type": mtype,
            "url": url or video_url,
        }
        if video_url and video_url != entry["url"]:
            entry["video_url"] = video_url
        alt = item.get("ext_alt_text")
        if isinstance(alt, str) and alt.strip():
            entry["alt_text"] = alt.strip()
        out.append(entry)
    return out


def parse_graphql_tweet(
    tweet_obj: dict[str, Any],
    *,
    sort_index: str = "",
    bookmarked_at: str = "",
    include_quote: bool = True,
) -> dict[str, Any] | None:
    """Convert a GraphQL Tweet result object into a schema-compatible record."""
    tw = _unwrap_tweet_result(tweet_obj)
    if not isinstance(tw, dict):
        return None
    legacy = tw.get("legacy") if isinstance(tw.get("legacy"), dict) else {}
    tid = str(tw.get("rest_id") or legacy.get("id_str") or "").strip()
    if not tid:
        return None

    # Author extraction
    core = tw.get("core") if isinstance(tw.get("core"), dict) else {}
    user_res = (core.get("user_results") or {}).get("result") if isinstance(core.get("user_results"), dict) else {}
    if not isinstance(user_res, dict):
        user_res = {}
    user_legacy = user_res.get("legacy") if isinstance(user_res.get("legacy"), dict) else {}
    user_core = user_res.get("core") if isinstance(user_res.get("core"), dict) else {}
    author_id = str(user_res.get("rest_id") or legacy.get("user_id_str") or "").strip() or None
    author_handle = str(
        user_legacy.get("screen_name") or user_core.get("screen_name") or "unknown"
    ).strip().lstrip("@")
    author_name = str(user_legacy.get("name") or user_core.get("name") or "").strip()

    # Prefer full untruncated NoteTweet text over legacy.full_text
    note_wrap = tw.get("note_tweet") if isinstance(tw.get("note_tweet"), dict) else {}
    note_res = (
        (note_wrap.get("note_tweet_results") or {}).get("result")
        if isinstance(note_wrap.get("note_tweet_results"), dict)
        else {}
    )
    if not isinstance(note_res, dict):
        note_res = {}
    details = tw.get("details") if isinstance(tw.get("details"), dict) else {}
    raw_text = str(
        note_res.get("text")
        or details.get("full_text")
        or legacy.get("full_text")
        or legacy.get("text")
        or ""
    )
    expanded_text, links = _expand_tco_urls(raw_text, legacy, note_res)
    clean_text = html.unescape(expanded_text)
    if not clean_text.strip() and include_quote:
        print(
            f"[x-bookmarks] blank_text_debug tid={tid} outer_keys={sorted(tweet_obj.keys())[:15]} "
            f"tw_keys={sorted(tw.keys())[:25]} legacy_keys={sorted(legacy.keys())[:15]} "
            f"details_keys={sorted(details.keys())[:15]}",
            file=sys.stderr,
        )

    media = _extract_media(legacy, tw=tw)

    # Quoted tweet extraction (2026 quoted_tweet_results + legacy quoted_status_result)
    quoted_record = None
    quote_id = str(legacy.get("quoted_status_id_str") or "").strip() or None
    if include_quote:
        q_wrap = tw.get("quoted_tweet_results") or tw.get("quoted_status_result")
        if isinstance(q_wrap, dict) and isinstance(q_wrap.get("result"), dict):
            quoted_record = parse_graphql_tweet(
                q_wrap["result"],
                sort_index="",
                bookmarked_at="",
                include_quote=False,
            )
            if quoted_record:
                quote_id = quote_id or quoted_record.get("tweet_id")

    reply_to_id = str(legacy.get("in_reply_to_status_id_str") or "").strip() or None
    reply_to_user = str(legacy.get("in_reply_to_screen_name") or "").strip() or None
    if not reply_to_id:
        r_wrap = tw.get("reply_to_results")
        if isinstance(r_wrap, dict) and isinstance(r_wrap.get("result"), dict):
            r_tw = _unwrap_tweet_result(r_wrap["result"])
            if isinstance(r_tw, dict):
                r_id = str(r_tw.get("rest_id") or "").strip()
                if r_id:
                    reply_to_id = r_id
                if not reply_to_user:
                    r_core = r_tw.get("core") if isinstance(r_tw.get("core"), dict) else {}
                    r_ures = (r_core.get("user_results") or {}).get("result") if isinstance(r_core.get("user_results"), dict) else {}
                    if isinstance(r_ures, dict):
                        r_ucore = r_ures.get("core") if isinstance(r_ures.get("core"), dict) else {}
                        r_uleg = r_ures.get("legacy") if isinstance(r_ures.get("legacy"), dict) else {}
                        r_sn = str(r_ucore.get("screen_name") or r_uleg.get("screen_name") or "").strip().lstrip("@")
                        if r_sn:
                            reply_to_user = r_sn
    conv_id = str(legacy.get("conversation_id_str") or "").strip() or None
    is_self_reply = bool(
        reply_to_id
        and reply_to_user
        and reply_to_user.lower().lstrip("@") == author_handle.lower()
    )

    posted_at = ""
    _cms = tw.get("created_at_ms") or details.get("created_at_ms")
    if _cms is not None:
        try:
            ms = int(_cms)
            if ms > 0:
                posted_at = datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except (TypeError, ValueError, OSError):
            posted_at = ""
    if not posted_at:
        posted_at = _parse_x_created_at(legacy.get("created_at"))
    if not posted_at and tid.isdigit():
        try:
            tid_int = int(tid)
            if tid_int > 4194304:
                ms = (tid_int >> 22) + 1288834974657
                posted_at = datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except (TypeError, ValueError, OSError):
            posted_at = ""

    counts = tw.get("counts") if isinstance(tw.get("counts"), dict) else {}
    likes_val = int(counts.get("favorite_count") if counts.get("favorite_count") is not None else (legacy.get("favorite_count") or 0))
    replies_val = int(counts.get("reply_count") if counts.get("reply_count") is not None else (legacy.get("reply_count") or 0))
    reposts_val = int(counts.get("retweet_count") if counts.get("retweet_count") is not None else (legacy.get("retweet_count") or 0))

    record: dict[str, Any] = {
        "kind": "tweet",
        "source": "bookmark",
        "is_bookmarked": True,
        "tweet_id": tid,
        "url": f"https://x.com/{author_handle}/status/{tid}",
        "author_id": author_id,
        "author_handle": author_handle,
        "author_name": author_name,
        "raw_text": clean_text,
        "clean_text": clean_text,
        "posted_at": posted_at,
        "bookmarked_at": bookmarked_at,
        "bookmark_sort_index": str(sort_index or ""),
        "likes": likes_val,
        "replies": replies_val,
        "reposts": reposts_val,
        "quote_tweet_id": quote_id,
        "reply_to_tweet_id": reply_to_id,
        "replying_to_status": reply_to_id,
        "replying_to": reply_to_user,
        "thread_id": conv_id if is_self_reply else None,
        "is_thread_root": False,
        "media": media,
        "media_count": len(media),
        "hashtags": _unique(re.findall(r"#(\w+)", clean_text)),
        "links": links,
        "content_state": "complete",
    }
    if quoted_record:
        record["quoted_tweet"] = quoted_record
    return record


def parse_bookmarks_timeline(
    payload: dict[str, Any],
    *,
    bookmarked_at: str = "",
) -> tuple[list[dict[str, Any]], str | None]:
    """Parse GraphQL Bookmarks response into (records, bottom_cursor)."""
    bm_v2 = ((payload or {}).get("data") or {}).get("bookmark_timeline_v2") or {}
    timeline = bm_v2.get("timeline") if isinstance(bm_v2, dict) else None
    if not isinstance(timeline, dict):
        return [], None
    instructions = timeline.get("instructions") or []
    records: list[dict[str, Any]] = []
    bottom_cursor: str | None = None

    for instr in instructions:
        if not isinstance(instr, dict):
            continue
        entries = instr.get("entries") or []
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            entry_id = str(entry.get("entryId") or "")
            sort_index = str(entry.get("sortIndex") or "")
            content = entry.get("content") if isinstance(entry.get("content"), dict) else {}
            if entry_id.startswith("cursor-bottom-") or content.get("cursorType") == "Bottom":
                val = content.get("value")
                if isinstance(val, str) and val:
                    bottom_cursor = val
                continue
            item_content = content.get("itemContent") if isinstance(content.get("itemContent"), dict) else {}
            tweet_results = item_content.get("tweet_results") if isinstance(item_content.get("tweet_results"), dict) else {}
            result = tweet_results.get("result")
            if isinstance(result, dict):
                rec = parse_graphql_tweet(
                    result,
                    sort_index=sort_index,
                    bookmarked_at=bookmarked_at,
                )
                if rec:
                    records.append(rec)
    return records, bottom_cursor


def load_existing_feed(path: str | Path | None) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Load prior bookmarks_feed.json metadata and records keyed by tweet_id."""
    if not path:
        return {}, {}
    p = Path(path)
    if not p.exists():
        return {}, {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {}, {}
        by_id: dict[str, dict[str, Any]] = {}
        for rec in data.get("records") or []:
            if isinstance(rec, dict) and rec.get("tweet_id"):
                by_id[str(rec["tweet_id"])] = rec
        return data, by_id
    except Exception:
        return {}, {}


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(path.parent),
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as f:
            tmp_name = f.name
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if tmp_name:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
        raise


def _check_auth_failure(resp: Any, parsed_json: Any = None) -> None:
    status = int(getattr(resp, "status_code", 0) or 0)
    final_url = str(getattr(resp, "url", "") or "")
    if status in (401, 403):
        raise AuthExpiredError(
            f"X Bookmarks authentication failed (HTTP {status}). "
            "Refresh X_AUTH_TOKEN and X_CT0 GitHub Secrets."
        )
    if "/i/flow/login" in final_url or final_url.rstrip("/").endswith("/login"):
        raise AuthExpiredError(
            "X redirected Bookmarks request to login page. "
            "Refresh X_AUTH_TOKEN and X_CT0 GitHub Secrets."
        )
    if isinstance(parsed_json, dict) and isinstance(parsed_json.get("errors"), list):
        for err in parsed_json["errors"]:
            if not isinstance(err, dict):
                continue
            code = err.get("code")
            if code in (32, 64, 239):
                msg = str(err.get("message") or "Authentication error")
                raise AuthExpiredError(
                    f"X Bookmarks API returned auth error code {code}: {msg}. "
                    "Refresh X_AUTH_TOKEN and X_CT0 GitHub Secrets."
                )


def _extract_missing_features_from_422(payload: dict[str, Any]) -> list[str]:
    """Extract missing GraphQL feature flag names from an X HTTP 422/400 error payload."""
    if not isinstance(payload, dict):
        return []
    errors = payload.get("errors")
    if not isinstance(errors, list):
        return []
    found: list[str] = []
    for err in errors:
        if not isinstance(err, dict):
            continue
        msg = str(err.get("message") or "")
        m = re.search(r"features?\s+cannot\s+be\s+null:\s*(.+)", msg, re.IGNORECASE)
        if not m:
            continue
        raw = m.group(1).strip().rstrip(".")
        for part in raw.split(","):
            name = part.strip().strip("'\"` ")
            if name and re.fullmatch(r"[A-Za-z0-9_.-]+", name):
                found.append(name)
    return _unique(found)


def _format_graphql_error(status: int, payload: dict[str, Any]) -> str:
    """Format a compact, safe GraphQL error summary for feed metadata and logs."""
    detail = ""
    if isinstance(payload, dict):
        errs = payload.get("errors")
        if isinstance(errs, list) and errs:
            msgs = []
            for e in errs[:3]:
                if isinstance(e, dict):
                    code = e.get("code")
                    msg = str(e.get("message") or "").strip()
                    if msg:
                        msgs.append(f"[{code}] {msg}" if code is not None else msg)
            if msgs:
                detail = "; ".join(msgs)
        elif payload.get("message"):
            detail = str(payload.get("message")).strip()
    if detail:
        return f"X Bookmarks GraphQL returned HTTP {status}: {detail[:300]}"
    return f"X Bookmarks GraphQL returned HTTP {status}."


def _fetch_bookmarks_page(
    session: Any,
    query_id: str,
    auth_token: str,
    ct0: str,
    *,
    operation_name: str = DEFAULT_BOOKMARKS_OP_NAME,
    count: int = DEFAULT_COUNT,
    cursor: str | None = None,
    timeout: float = TIMEOUT_S,
    tx_client: Any = None,
    features: dict[str, Any] | None = None,
    provided_variables: dict[str, bool] | None = None,
) -> tuple[int, dict[str, Any], str]:
    op = (operation_name or DEFAULT_BOOKMARKS_OP_NAME).strip()
    variables: dict[str, Any] = {"count": count}
    if cursor:
        variables["cursor"] = cursor
    if op == "BookmarkTimeline":
        pv = provided_variables if provided_variables is not None else BOOKMARK_TIMELINE_PROVIDED_VARS
        variables.update(pv)
        query_params: dict[str, str] = {
            "variables": json.dumps(variables, separators=(",", ":")),
        }
        # Only pass features if explicitly augmented by 422 self-heal
        if features is not None and features != BOOKMARKS_FEATURES:
            query_params["features"] = json.dumps(features, separators=(",", ":"))
    else:
        variables["includePromotedContent"] = False
        active_features = features if features is not None else BOOKMARKS_FEATURES
        query_params = {
            "variables": json.dumps(variables, separators=(",", ":")),
            "features": json.dumps(active_features, separators=(",", ":")),
        }
    params = urllib.parse.urlencode(query_params)
    path = f"/i/api/graphql/{query_id}/{op}"
    url = f"https://x.com{path}?{params}"
    headers = _build_api_headers(ct0)
    headers["Content-Type"] = "application/json"
    headers["Cookie"] = _build_cookie_header(auth_token, ct0)
    if tx_client is not None:
        try:
            tid = tx_client.generate_transaction_id(
                method="GET",
                path=path,
            )
            if tid:
                headers["x-client-transaction-id"] = str(tid)
        except Exception:
            pass
    resp = session.get(url, headers=headers, timeout=timeout)
    rotated_ct0 = _extract_ct0_from_response(resp, session=session) or ct0
    status = int(getattr(resp, "status_code", 0) or 0)
    parsed: dict[str, Any] = {}
    text = getattr(resp, "text", "") or ""
    if text:
        try:
            obj = json.loads(text)
            if isinstance(obj, dict):
                parsed = obj
        except ValueError:
            parsed = {}
    _check_auth_failure(resp, parsed)
    return status, parsed, rotated_ct0


def _try_brave_cdp_refresh(
    cdp_port: int | None,
    cookie_cache: str | Path | None = None,
    refresher: Callable[[int], tuple[str, str] | None] | None = None,
) -> tuple[str, str] | None:
    if not cdp_port or int(cdp_port) <= 0:
        return None
    try:
        if refresher is not None:
            pair = refresher(int(cdp_port))
        else:
            from scripts.x_cookie_self_heal import refresh_x_cookies_via_brave_cdp, save_local_x_cookies
            pair = refresh_x_cookies_via_brave_cdp(int(cdp_port))
            if pair and cookie_cache:
                save_local_x_cookies(cookie_cache, pair[0], pair[1])
            return pair
        if pair and cookie_cache:
            from scripts.x_cookie_self_heal import save_local_x_cookies
            save_local_x_cookies(cookie_cache, pair[0], pair[1])
        return pair
    except Exception:
        return None


def collect_bookmarks(
    output_path: str | Path,
    *,
    existing_path: str | Path | None = None,
    auth_token: str | None = None,
    ct0: str | None = None,
    count: int = DEFAULT_COUNT,
    max_pages: int = DEFAULT_MAX_PAGES,
    max_records: int = MAX_RECORDS,
    dry_run: bool = False,
    session_factory: Callable[[], Any] = _default_session_factory,
    now: datetime | None = None,
    auto_refresh_cdp_port: int | None = None,
    cookie_cache_path: str | Path | None = None,
    cdp_refresher: Callable[[int], tuple[str, str] | None] | None = None,
    _cdp_retried: bool = False,
) -> dict[str, Any]:
    """Run incremental X Bookmarks collection and write bookmarks_feed.json."""
    now = now or datetime.now(timezone.utc)
    now_iso = now.isoformat()
    out_p = Path(output_path)
    prior_meta, existing_by_id = load_existing_feed(existing_path or out_p)

    if auto_refresh_cdp_port is None:
        env_port = os.environ.get("TI_BRAVE_CDP_PORT", "").strip()
        if env_port.isdigit():
            auto_refresh_cdp_port = int(env_port)

    token = (auth_token if auth_token is not None else os.environ.get("X_AUTH_TOKEN", "")).strip()
    csrf = (ct0 if ct0 is not None else os.environ.get("X_CT0", "")).strip()
    if not token and cookie_cache_path:
        try:
            from scripts.x_cookie_self_heal import load_local_x_cookies
            c_tok, c_ct0 = load_local_x_cookies(cookie_cache_path)
            if c_tok:
                token, csrf = c_tok, (csrf or c_ct0)
        except Exception:
            pass
    if not token and auto_refresh_cdp_port and not _cdp_retried:
        refreshed = _try_brave_cdp_refresh(auto_refresh_cdp_port, cookie_cache_path, cdp_refresher)
        if refreshed and refreshed[0]:
            token, csrf = refreshed[0], refreshed[1]

    def _finalize(
        collector_status: str,
        bookmarks_status: str,
        records_map: dict[str, dict[str, Any]],
        *,
        query_id_used: str = "",
        operation_name_used: str = "",
        new_count: int = 0,
        pages_fetched: int = 0,
        watermark_hit: bool = False,
        error: str | None = None,
    ) -> dict[str, Any]:
        ordered = sorted(
            records_map.values(),
            key=lambda r: (
                str(r.get("bookmark_sort_index") or ""),
                str(r.get("bookmarked_at") or ""),
                str(r.get("posted_at") or ""),
                str(r.get("tweet_id") or ""),
            ),
            reverse=True,
        )[:max_records]
        feed: dict[str, Any] = {
            "generated_at": now_iso,
            "collector_status": collector_status,
            "bookmarks_status": bookmarks_status,
            "bookmarks_query_id": query_id_used or str(prior_meta.get("bookmarks_query_id") or DEFAULT_BOOKMARKS_QUERY_ID),
            "bookmarks_operation_name": operation_name_used or str(prior_meta.get("bookmarks_operation_name") or DEFAULT_BOOKMARKS_OP_NAME),
            "pages_fetched": pages_fetched,
            "new_bookmarks": new_count,
            "watermark_hit": watermark_hit,
            "records_total": len(ordered),
            "error": error,
            "records": ordered,
        }
        if not dry_run:
            _atomic_write_json(out_p, feed)
        return feed

    if not token:
        return _finalize(
            "BOOKMARKS_AUTH_MISSING",
            "auth_missing",
            existing_by_id,
            error="X_AUTH_TOKEN is not configured. Set X_AUTH_TOKEN (and optionally X_CT0) in GitHub Secrets.",
        )

    try:
        session = session_factory()
    except MissingDependencyError as exc:
        return _finalize(
            "DEPENDENCY_MISSING",
            "error",
            existing_by_id,
            error=str(exc),
        )

    query_id = str(prior_meta.get("bookmarks_query_id") or "").strip() or DEFAULT_BOOKMARKS_QUERY_ID
    op_name = str(prior_meta.get("bookmarks_operation_name") or "").strip() or DEFAULT_BOOKMARKS_OP_NAME
    merged = dict(existing_by_id)
    new_count = 0
    pages_fetched = 0
    watermark_hit = False

    try:
        csrf = hydrate_ct0(session, token, csrf)
        try:
            tx_client = _build_transaction_client(session, token, csrf)
        except Exception:
            tx_client = None
        cursor: str | None = None
        active_features: dict[str, Any] = dict(BOOKMARKS_FEATURES)
        for page_idx in range(max(1, max_pages)):
            status, payload, csrf = _fetch_bookmarks_page(
                session,
                query_id,
                token,
                csrf,
                operation_name=op_name,
                count=count,
                cursor=cursor,
                tx_client=tx_client,
                features=active_features,
            )
            # Self-healing (queryId, operationName) re-discovery on HTTP 400/404
            if status in (400, 404):
                discovered = discover_bookmarks_endpoint(session, auth_token=token, ct0=csrf)
                if discovered and (discovered[0] != query_id or discovered[1] != op_name):
                    query_id, op_name = discovered
                    status, payload, csrf = _fetch_bookmarks_page(
                        session,
                        query_id,
                        token,
                        csrf,
                        operation_name=op_name,
                        count=count,
                        cursor=cursor,
                        tx_client=tx_client,
                        features=active_features,
                    )
                if status in (400, 404):
                    alt_op = DEFAULT_BOOKMARKS_OP_NAME if op_name != DEFAULT_BOOKMARKS_OP_NAME else "Bookmarks"
                    alt_status, alt_payload, alt_csrf = _fetch_bookmarks_page(
                        session,
                        query_id,
                        token,
                        csrf,
                        operation_name=alt_op,
                        count=count,
                        cursor=cursor,
                        tx_client=tx_client,
                        features=active_features,
                    )
                    if alt_status not in (400, 404):
                        op_name = alt_op
                        status, payload, csrf = alt_status, alt_payload, alt_csrf
            # Self-healing missing feature flags on HTTP 422/400 (up to 3 rounds)
            for _heal_round in range(3):
                if status not in (400, 422):
                    break
                missing_feats = _extract_missing_features_from_422(payload)
                added = [f for f in missing_feats if f not in active_features]
                if not added:
                    break
                for feat in added:
                    active_features[feat] = False
                print(
                    f"[x-bookmarks] HTTP {status} self-heal round {_heal_round + 1}: "
                    f"added {len(added)} missing features: {', '.join(added[:12])}",
                    file=sys.stderr,
                )
                status, payload, csrf = _fetch_bookmarks_page(
                    session,
                    query_id,
                    token,
                    csrf,
                    operation_name=op_name,
                    count=count,
                    cursor=cursor,
                    tx_client=tx_client,
                    features=active_features,
                )
            if status != 200:
                err_msg = _format_graphql_error(status, payload)
                print(f"[x-bookmarks] GraphQL failure: {err_msg}", file=sys.stderr)
                return _finalize(
                    "degraded_error",
                    "error",
                    merged,
                    query_id_used=query_id,
                    operation_name_used=op_name,
                    new_count=new_count,
                    pages_fetched=pages_fetched,
                    watermark_hit=watermark_hit,
                    error=err_msg,
                )

            pages_fetched += 1
            page_records, next_cursor = parse_bookmarks_timeline(payload, bookmarked_at=now_iso)
            for rec in page_records:
                tid = str(rec.get("tweet_id") or "")
                if not tid:
                    continue
                if tid in existing_by_id:
                    prev = existing_by_id[tid]
                    new_si = str(rec.get("bookmark_sort_index") or "")
                    prev_si = str(prev.get("bookmark_sort_index") or "")
                    rebookmarked = bool(new_si.isdigit() and prev_si.isdigit() and int(new_si) > int(prev_si))
                    if not rebookmarked:
                        watermark_hit = True
                    refreshed = dict(rec)
                    if prev.get("bookmarked_at") and not rebookmarked:
                        refreshed["bookmarked_at"] = prev["bookmarked_at"]
                    if not str(refreshed.get("clean_text") or "").strip() and prev.get("clean_text"):
                        refreshed["clean_text"] = prev["clean_text"]
                    if not str(refreshed.get("raw_text") or "").strip() and prev.get("raw_text"):
                        refreshed["raw_text"] = prev["raw_text"]
                    merged[tid] = refreshed
                    continue
                if watermark_hit:
                    continue
                if tid not in merged:
                    merged[tid] = rec
                    new_count += 1
            if watermark_hit or not next_cursor or not page_records:
                break
            cursor = next_cursor
    except AuthExpiredError as exc:
        if auto_refresh_cdp_port and not _cdp_retried:
            refreshed = _try_brave_cdp_refresh(auto_refresh_cdp_port, cookie_cache_path, cdp_refresher)
            if refreshed and refreshed[0] and (refreshed[0] != token or refreshed[1] != csrf):
                print("[x-bookmarks] Auto-refreshed X cookies via local Brave CDP; retrying once.", file=sys.stderr)
                return collect_bookmarks(
                    output_path,
                    existing_path=existing_path,
                    auth_token=refreshed[0],
                    ct0=refreshed[1],
                    count=count,
                    max_pages=max_pages,
                    max_records=max_records,
                    dry_run=dry_run,
                    session_factory=session_factory,
                    now=now,
                    auto_refresh_cdp_port=auto_refresh_cdp_port,
                    cookie_cache_path=cookie_cache_path,
                    cdp_refresher=cdp_refresher,
                    _cdp_retried=True,
                )
        return _finalize(
            "BOOKMARKS_AUTH_EXPIRED",
            "auth_expired",
            merged,
            query_id_used=query_id,
            operation_name_used=op_name,
            new_count=new_count,
            pages_fetched=pages_fetched,
            watermark_hit=watermark_hit,
            error=str(exc),
        )
    except Exception as exc:
        return _finalize(
            "degraded_error",
            "error",
            merged,
            query_id_used=query_id,
            operation_name_used=op_name,
            new_count=new_count,
            pages_fetched=pages_fetched,
            watermark_hit=watermark_hit,
            error=f"Bookmarks collection error: {type(exc).__name__}: {str(exc)[:300]}",
        )

    return _finalize(
        "ok",
        "ok",
        merged,
        query_id_used=query_id,
        operation_name_used=op_name,
        new_count=new_count,
        pages_fetched=pages_fetched,
        watermark_hit=watermark_hit,
        error=None,
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="D-128 Remote X Account Bookmarks Collector (curl_cffi Chrome impersonation)"
    )
    ap.add_argument("--output", default=str(_REPO_ROOT / "scratch" / "bookmarks_feed.json"))
    ap.add_argument("--existing", default=None, help="Existing bookmarks_feed.json for watermark & preservation")
    ap.add_argument("--count", type=int, default=DEFAULT_COUNT)
    ap.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES)
    ap.add_argument("--max-records", type=int, default=MAX_RECORDS)
    ap.add_argument("--dry-run", action="store_true", help="Do not write output file")
    ap.add_argument(
        "--auto-refresh-cdp-port",
        type=int,
        default=None,
        help="Local Brave CDP port (e.g. 6726) for automatic cookie self-heal on HTTP 401/403",
    )
    ap.add_argument(
        "--cookie-cache",
        default=None,
        help="Optional local gitignored JSON path to cache refreshed X cookies",
    )
    ap.add_argument(
        "--fail-on-auth-expired",
        action="store_true",
        help="Exit with non-zero code (2) if collector_status is BOOKMARKS_AUTH_EXPIRED",
    )
    args = ap.parse_args(argv)

    feed = collect_bookmarks(
        args.output,
        existing_path=args.existing,
        count=args.count,
        max_pages=args.max_pages,
        max_records=args.max_records,
        dry_run=args.dry_run,
        auto_refresh_cdp_port=args.auto_refresh_cdp_port,
        cookie_cache_path=args.cookie_cache,
    )
    summary = {k: v for k, v in feed.items() if k != "records"}
    print(json.dumps(summary, indent=2))
    if args.fail_on_auth_expired and feed.get("collector_status") == "BOOKMARKS_AUTH_EXPIRED":
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
