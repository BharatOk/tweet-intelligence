#!/usr/bin/env python3
"""D-130 Remote GitHub Actions X Notifications-On Experts Watchlist Sync.

Replaces the retired Brave browser extension's `xWatchlistSync.ts` (D-121) so
Bharat's bell-enabled X experts (`user.notifications === true`) auto-sync 24/7
in GitHub Actions using the existing `X_AUTH_TOKEN` + `X_CT0` secrets and
`curl_cffi` Chrome TLS impersonation — with zero browser or extension
dependency.

Strict Safety Gates (parity with D-121):
  - Missing/expired cookies abort cleanly without touching existing watchlist.
  - Optional `X_EXPECTED_ACCOUNT` verifies signed-in handle before syncing.
  - Any non-200 HTTP response, JSON error, cursor loop, or incomplete pagination
    (not terminating at `next_cursor_str == "0"`) aborts without overwriting.
  - Empty `notifications === true` result aborts (`empty_notified_handles`).
  - Shrink guard refuses >50% handle drops when existing watchlist has >=5
    handles (unless `--force` is passed).
  - Never logs cookie or token values.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

# Public X web client bearer token (standard non-secret web bundle token).
X_WEB_BEARER = (
    "AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D"
    "1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA"
)
VERIFY_CREDENTIALS_URL = (
    "https://x.com/i/api/1.1/account/verify_credentials.json"
    "?skip_status=true&include_entities=false"
)
ACCOUNT_SETTINGS_URL = "https://x.com/i/api/1.1/account/settings.json"
FRIENDS_LIST_URL = "https://x.com/i/api/1.1/friends/list.json"
HOME_URL = "https://x.com/home"
FOLLOWING_GRAPHQL_URL = "https://x.com/i/api/graphql/{query_id}/Following"
USER_BY_REST_ID_GRAPHQL_URL = "https://x.com/i/api/graphql/{query_id}/UserByRestId"
_JS_CHUNK_RE = re.compile(r"https://abs\.twimg\.com/x-web/[^\s\"'<>]+\.js")
_MAPDEPS_RE = re.compile(r"m\.f=\[([^\]]+)\]")
_FOLLOWING_ARTIFACT_RES = (
    re.compile(r"params:\{id:`([A-Za-z0-9_-]{8,})`,metadata:\{\},name:`Following`"),
    re.compile(r"queryId\s*:\s*[`'\"]([A-Za-z0-9_-]{8,})[`'\"]\s*,\s*operationName\s*:\s*[`'\"]Following[`'\"]"),
    re.compile(r"operationName\s*:\s*[`'\"]Following[`'\"]\s*,\s*queryId\s*:\s*[`'\"]([A-Za-z0-9_-]{8,})[`'\"]"),
)
_USER_BY_REST_ID_ARTIFACT_RES = (
    re.compile(r"params:\{id:`([A-Za-z0-9_-]{8,})`,metadata:\{\},name:`UserByRestId`"),
    re.compile(r"queryId\s*:\s*[`'\"]([A-Za-z0-9_-]{8,})[`'\"]\s*,\s*operationName\s*:\s*[`'\"]UserByRestId[`'\"]"),
    re.compile(r"operationName\s*:\s*[`'\"]UserByRestId[`'\"]\s*,\s*queryId\s*:\s*[`'\"]([A-Za-z0-9_-]{8,})[`'\"]"),
)
_MAX_DISCOVERY_CHUNKS = 80

DEFAULT_PAGE_COUNT = 200
DEFAULT_MAX_PAGES = 25
TIMEOUT_S = 20
AUTH_ERROR_CODES = {32, 64, 89, 239, 326}
_CT0_COOKIE_RE = re.compile(r"(?:^|;\s*|,\s*)ct0=([^;\s,]+)", re.IGNORECASE)
_TWID_RE = re.compile(r"(?:^|u%3D|u=)(\d{4,25})", re.IGNORECASE)


class AuthExpiredError(RuntimeError):
    """Raised when X rejects credentials (401/403/auth error code)."""


class MissingDependencyError(RuntimeError):
    """Raised when curl_cffi is not installed."""


def _default_session_factory():
    try:
        from curl_cffi import requests as cffi_requests  # type: ignore
    except ImportError as exc:
        raise MissingDependencyError(
            "curl_cffi is required for x_notifications_watchlist.py. "
            "Install it with: pip install curl_cffi"
        ) from exc
    return cffi_requests.Session(impersonate="chrome")


def normalize_handle(value: Any) -> str:
    return str(value or "").strip().lstrip("@").lower()


def parse_twid_user_id(raw: str | None) -> str:
    if not raw:
        return ""
    m = _TWID_RE.search(urllib.parse.unquote(str(raw).strip()))
    return m.group(1) if m else ""


def _set_cookie_values(resp: Any, session: Any = None) -> list[str]:
    headers = getattr(resp, "headers", None) or {}
    vals: list[str] = []
    if hasattr(headers, "get_list"):
        try:
            vals.extend(headers.get_list("set-cookie") or [])
        except Exception:
            pass
    for k, v in (headers.items() if hasattr(headers, "items") else []):
        if str(k).lower() == "set-cookie":
            if isinstance(v, (list, tuple)):
                vals.extend(str(x) for x in v)
            else:
                vals.append(str(v))
    # Cookie jars exposed by the session/response (fallback for rotated values).
    for container in (getattr(resp, "cookies", None), getattr(session, "cookies", None)):
        if container is None:
            continue
        try:
            items = container.items() if hasattr(container, "items") else []
            for name, value in items:
                if value:
                    vals.append(f"{name}={value}")
        except Exception:
            pass
    return vals


_TWID_COOKIE_RE = re.compile(r"(?:^|;\s*|,\s*)twid=([^;\s,]+)", re.IGNORECASE)


def _extract_twid_from_response(resp: Any, session: Any = None) -> str:
    """Wave 95: read the rotated twid cookie (u=<user_id>) without 1.1/account endpoints."""
    for raw in _set_cookie_values(resp, session):
        m = _TWID_COOKIE_RE.search(raw)
        if m and m.group(1):
            return m.group(1).strip()
    return ""


def _extract_ct0_from_response(resp: Any, session: Any = None) -> str:
    headers = getattr(resp, "headers", None) or {}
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


def _build_api_headers(auth_token: str, ct0: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {X_WEB_BEARER}",
        "x-csrf-token": ct0,
        "x-twitter-auth-type": "OAuth2Session",
        "x-twitter-active-user": "yes",
        "x-twitter-client-language": "en",
        "Accept": "application/json",
        "Referer": "https://x.com/following",
        "Origin": "https://x.com",
        "Cookie": f"auth_token={auth_token}; ct0={ct0}",
    }


def _check_auth_payload(status: int, payload: Any) -> None:
    if status in (401, 403):
        raise AuthExpiredError(f"X API returned HTTP {status} (session cookies expired or rejected)")
    if isinstance(payload, dict):
        errors = payload.get("errors")
        if isinstance(errors, list):
            for err in errors:
                if isinstance(err, dict) and err.get("code") in AUTH_ERROR_CODES:
                    raise AuthExpiredError(f"X API auth error code {err.get('code')}")


def fetch_home_page(session: Any, auth_token: str, ct0: str) -> tuple[str, str, str]:
    """Warm up https://x.com/home; return (html, active_ct0, twid_cookie).

    Wave 94/95: the home HTML and the rotated `twid` cookie are the identity
    source (1.1/account/* endpoints are retired -> HTTP 404).
    """
    cookie_parts = [f"auth_token={auth_token}"]
    if ct0:
        cookie_parts.append(f"ct0={ct0}")
    try:
        resp = session.get(
            HOME_URL,
            headers={
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Cookie": "; ".join(cookie_parts),
            },
            timeout=TIMEOUT_S,
            allow_redirects=True,
        )
    except Exception:
        return "", ct0, ""
    final_url = str(getattr(resp, "url", "") or "").lower()
    if "/i/flow/login" in final_url or "/login" in final_url:
        raise AuthExpiredError("X redirected /home to login (auth_token expired)")
    rotated = _extract_ct0_from_response(resp, session)
    twid = _extract_twid_from_response(resp, session)
    return str(getattr(resp, "text", "") or ""), rotated or ct0, twid


def hydrate_ct0(session: Any, auth_token: str, ct0: str) -> str:
    """Warm up https://x.com/home to pick up any rotated ct0 cookie."""
    _html, active, _twid = fetch_home_page(session, auth_token, ct0)
    return active


def load_existing_watchlist(path: Path | None) -> tuple[list[str], str]:
    """Load existing handles and updated_at timestamp from a watchlist JSON file."""
    if not path or not path.exists():
        return [], ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return [], ""
    if isinstance(data, list):
        handles = sorted({normalize_handle(x) for x in data if normalize_handle(x)})
        return handles, ""
    if isinstance(data, dict):
        raw_handles = data.get("handles") or []
        handles = sorted({normalize_handle(x) for x in raw_handles if normalize_handle(x)})
        updated_at = str(data.get("updated_at") or "").strip()
        return handles, updated_at
    return [], ""


def is_within_min_interval(updated_at: str, min_interval_minutes: int, now: datetime | None = None) -> bool:
    if min_interval_minutes <= 0 or not updated_at:
        return False
    try:
        ts = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
    except Exception:
        return False
    ref = now or datetime.now(timezone.utc)
    age_minutes = (ref - ts).total_seconds() / 60.0
    return 0 <= age_minutes < min_interval_minutes


def build_friends_list_url(
    user_id: str = "",
    screen_name: str = "",
    cursor: str = "-1",
    count: int = DEFAULT_PAGE_COUNT,
) -> str:
    params: dict[str, str] = {
        "count": str(max(1, min(200, count))),
        "skip_status": "true",
        "include_user_entities": "false",
        "cursor": cursor,
    }
    if user_id:
        params["user_id"] = user_id
    elif screen_name:
        params["screen_name"] = screen_name
    return f"{FRIENDS_LIST_URL}?{urllib.parse.urlencode(params)}"


def extract_identity_from_home_html(html: str, twid: str = "") -> tuple[str, str]:
    """Wave 94: pull (user_id, screen_name) out of x.com/home HTML (no 1.1 endpoints).

    X retired `1.1/account/verify_credentials.json` and `settings.json` (HTTP 404),
    so the authenticated identity now lives in the home page payload / twid cookie.
    """
    uid = parse_twid_user_id(twid)
    if not html:
        return uid, ""
    text = str(html).replace("&quot;", '"')
    sn = ""
    if uid:
        for pat in (
            r'"rest_id"\s*:\s*"' + re.escape(uid) + r'"(.{0,4000}?)"screen_name"\s*:\s*"([A-Za-z0-9_]+)"',
            r'"screen_name"\s*:\s*"([A-Za-z0-9_]+)"(.{0,4000}?)"rest_id"\s*:\s*"' + re.escape(uid) + r'"',
            r'"user_id"\s*:\s*"' + re.escape(uid) + r'"(.{0,2500}?)"screen_name"\s*:\s*"([A-Za-z0-9_]+)"',
        ):
            m = re.search(pat, text, re.S)
            if m:
                sn = m.group(2) if m.lastindex and m.lastindex >= 2 else m.group(1)
                if sn:
                    break
    if not uid:
        mu = re.search(r'"user_id"\s*:\s*"(\d{4,25})"', text) or re.search(r'"rest_id"\s*:\s*"(\d{4,25})"', text)
        if mu:
            uid = mu.group(1)
        if uid:
            m = re.search(r'"rest_id"\s*:\s*"' + re.escape(uid) + r'"(.{0,4000}?)"screen_name"\s*:\s*"([A-Za-z0-9_]+)"', text, re.S)
            if m:
                sn = m.group(2)
    return uid, normalize_handle(sn)


def discover_following_query_id(session: Any, headers: dict[str, str], home_html: str) -> str:
    """Wave 94: bounded dynamic discovery of the 2026 GraphQL `Following` queryId.

    Mirrors scripts/x_bookmarks_collector.py: follow x.com's Vite x-web entry +
    mapDeps chunks and match the Relay artifact `params:{id:`…`,name:`Following`}`.
    Returns "" when unavailable (caller falls back to 1.1/friends/list.json).
    """
    urls = list(dict.fromkeys(_JS_CHUNK_RE.findall(home_html or "")))
    if not urls:
        return ""
    safe_headers = {k: v for k, v in (headers or {}).items() if k.lower() != "cookie"}
    texts: list[str] = []
    queue = list(urls)
    seen: set[str] = set()
    fetched = 0
    while queue and fetched < _MAX_DISCOVERY_CHUNKS:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        try:
            resp = session.get(url, headers=safe_headers, timeout=TIMEOUT_S)
            txt = getattr(resp, "text", "") or ""
        except Exception:
            continue
        fetched += 1
        texts.append(txt)
        m = _MAPDEPS_RE.search(txt)
        if m:
            for f in re.findall(r'"assets/([^"]+\.js)"', m.group(1)):
                cand = f"https://abs.twimg.com/x-web/x-web/assets/{f}"
                if cand not in seen:
                    queue.append(cand)
    for txt in texts:
        for pat in _FOLLOWING_ARTIFACT_RES:
            m = pat.search(txt)
            if m:
                return m.group(1)
    return ""


def build_following_graphql_url(query_id: str, user_id: str, count: int, cursor: str) -> str:
    variables = {
        "userId": user_id,
        "count": max(1, min(100, count)),
        "cursor": cursor or None,
        "withGrokTranslatedBio": False,
    }
    params = urllib.parse.urlencode({"variables": json.dumps(variables, separators=(",", ":"))})
    return f"{FOLLOWING_GRAPHQL_URL.format(query_id=query_id)}?{params}"


def discover_user_by_rest_id_query_id(session: Any, headers: dict[str, str], home_html: str) -> str:
    """Bounded dynamic discovery of the GraphQL `UserByRestId` queryId from X JS bundles."""
    urls = list(dict.fromkeys(_JS_CHUNK_RE.findall(home_html or "")))
    if not urls:
        return ""
    safe_headers = {k: v for k, v in (headers or {}).items() if k.lower() != "cookie"}
    texts: list[str] = []
    queue = list(urls)
    seen: set[str] = set()
    fetched = 0
    while queue and fetched < _MAX_DISCOVERY_CHUNKS:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        try:
            resp = session.get(url, headers=safe_headers, timeout=TIMEOUT_S)
            txt = getattr(resp, "text", "") or ""
        except Exception:
            continue
        fetched += 1
        texts.append(txt)
        m = _MAPDEPS_RE.search(txt)
        if m:
            for f in re.findall(r'"assets/([^"]+\.js)"', m.group(1)):
                cand = f"https://abs.twimg.com/x-web/x-web/assets/{f}"
                if cand not in seen:
                    queue.append(cand)
    for txt in texts:
        for pat in _USER_BY_REST_ID_ARTIFACT_RES:
            m = pat.search(txt)
            if m:
                return m.group(1)
    return ""


def build_user_by_rest_id_url(query_id: str, user_id: str) -> str:
    variables = {"userId": user_id, "withSafetyModeUserFields": True}
    params = urllib.parse.urlencode({"variables": json.dumps(variables, separators=(",", ":"))})
    return f"{USER_BY_REST_ID_GRAPHQL_URL.format(query_id=query_id)}?{params}"


def parse_user_by_rest_id_screen_name(payload: Any) -> str:
    """Extract screen_name from `result.core?.screen_name || result.legacy?.screen_name`."""
    if not isinstance(payload, dict):
        return ""
    data = payload.get("data") or {}
    user = data.get("user") if isinstance(data.get("user"), dict) else {}
    res = user.get("result") if isinstance(user.get("result"), dict) else {}
    core = res.get("core") if isinstance(res.get("core"), dict) else {}
    legacy = res.get("legacy") if isinstance(res.get("legacy"), dict) else {}
    return normalize_handle(core.get("screen_name") or legacy.get("screen_name") or "")


def resolve_screen_name_via_graphql(
    session: Any,
    auth_token: str,
    ct0: str,
    user_id: str,
    home_html: str = "",
    query_id: str = "",
) -> tuple[str, str]:
    """Resolve `account_screen_name` for numeric `user_id` via `UserByRestId`.

    Auto-heals `<queryId>` from X JS bundles once on HTTP 404.
    NEVER treats HTTP 404 as auth expiry; only 401/403/AUTH_ERROR_CODES raise AuthExpiredError.
    """
    uid = parse_twid_user_id(user_id)
    if not uid:
        return "", ct0
    active_ct0 = ct0
    qid = (query_id or "").strip() or discover_user_by_rest_id_query_id(
        session, _build_api_headers(auth_token, active_ct0), home_html
    )
    if not qid:
        return "", active_ct0
    for attempt in range(2):
        url = build_user_by_rest_id_url(qid, uid)
        try:
            resp = session.get(url, headers=_build_api_headers(auth_token, active_ct0), timeout=TIMEOUT_S)
        except Exception:
            return "", active_ct0
        rotated = _extract_ct0_from_response(resp, session)
        if rotated:
            active_ct0 = rotated
        status = int(getattr(resp, "status_code", 0) or 0)
        payload: Any = None
        try:
            payload = resp.json()
        except Exception:
            payload = None
        _check_auth_payload(status, payload)
        if status == 404 and attempt == 0:
            refreshed = discover_user_by_rest_id_query_id(
                session, _build_api_headers(auth_token, active_ct0), home_html
            )
            if refreshed and refreshed != qid:
                qid = refreshed
                continue
            return "", active_ct0
        if status == 200:
            return parse_user_by_rest_id_screen_name(payload), active_ct0
        return "", active_ct0
    return "", active_ct0


def parse_following_graphql(payload: Any) -> tuple[list[dict], str]:
    """Extract (users, next_cursor) from a 2026 Following GraphQL response.

    Users carry `screen_name` + `notifications` in the 1.1 shape so the caller's
    bell-on logic stays identical; `core.screen_name` / `legacy.notifications` /
    `relationship_perspectives` are read from the Relay payload.
    """
    users: list[dict] = []
    next_cursor = ""
    if not isinstance(payload, dict):
        return users, next_cursor
    data = payload.get("data") or {}
    user = ((data.get("user") or {}).get("result") or {}) if isinstance(data.get("user"), dict) else {}
    timeline = ((user.get("timeline") or {}).get("timeline") or {}) if isinstance(user.get("timeline"), dict) else {}
    instructions = timeline.get("instructions") or []
    for inst in instructions if isinstance(instructions, list) else []:
        if not isinstance(inst, dict):
            continue
        for entry in inst.get("entries") or []:
            if not isinstance(entry, dict):
                continue
            content = entry.get("content") or {}
            if isinstance(content, dict) and content.get("cursorType") == "Bottom" and content.get("value"):
                next_cursor = str(content.get("value")).strip()
            item = content.get("itemContent") if isinstance(content, dict) else None
            if not isinstance(item, dict):
                continue
            tres = ((item.get("user_results") or {}).get("result") or {}) if isinstance(item.get("user_results"), dict) else {}
            if not isinstance(tres, dict) or not tres:
                continue
            core = tres.get("core") if isinstance(tres.get("core"), dict) else {}
            legacy = tres.get("legacy") if isinstance(tres.get("legacy"), dict) else {}
            perspectives = tres.get("relationship_perspectives") if isinstance(tres.get("relationship_perspectives"), dict) else {}
            sn = core.get("screen_name") or legacy.get("screen_name") or ""
            notif = legacy.get("notifications")
            if notif is None:
                notif = perspectives.get("notifications")
            users.append({
                "id_str": str(tres.get("rest_id") or legacy.get("id_str") or ""),
                "screen_name": sn,
                "notifications": bool(notif) if notif is not None else False,
            })
    return users, next_cursor


def resolve_account_identity(
    session: Any,
    auth_token: str,
    ct0: str,
    twid: str = "",
    home_html: str = "",
    home_twid: str = "",
) -> tuple[str, str, str]:
    """Return (user_id, screen_name, active_ct0).

    Wave 94/95: home-page HTML + rotated twid cookie first (1.1/account/*
    endpoints were retired -> 404); the legacy endpoints remain a last resort.
    """
    active_ct0 = ct0
    effective_twid = twid or home_twid
    uid_home, sn_home = extract_identity_from_home_html(home_html, effective_twid)
    if uid_home or sn_home:
        return uid_home, sn_home, active_ct0
    headers = _build_api_headers(auth_token, active_ct0)
    resp = session.get(VERIFY_CREDENTIALS_URL, headers=headers, timeout=TIMEOUT_S)
    rotated = _extract_ct0_from_response(resp, session)
    if rotated:
        active_ct0 = rotated
    status = int(getattr(resp, "status_code", 0) or 0)
    payload: Any = None
    try:
        payload = resp.json()
    except Exception:
        payload = None
    _check_auth_payload(status, payload)
    if status == 200 and isinstance(payload, dict):
        uid = str(payload.get("id_str") or payload.get("id") or "").strip()
        sn = normalize_handle(payload.get("screen_name"))
        if uid or sn:
            return uid or parse_twid_user_id(twid), sn, active_ct0

    # Fallback: account/settings.json for screen_name + optional twid
    resp2 = session.get(ACCOUNT_SETTINGS_URL, headers=_build_api_headers(auth_token, active_ct0), timeout=TIMEOUT_S)
    rotated2 = _extract_ct0_from_response(resp2, session)
    if rotated2:
        active_ct0 = rotated2
    status2 = int(getattr(resp2, "status_code", 0) or 0)
    payload2: Any = None
    try:
        payload2 = resp2.json()
    except Exception:
        payload2 = None
    _check_auth_payload(status2, payload2)
    if status2 == 200 and isinstance(payload2, dict):
        sn2 = normalize_handle(payload2.get("screen_name"))
        uid2 = parse_twid_user_id(twid)
        if uid2 or sn2:
            return uid2, sn2, active_ct0

    raise RuntimeError(f"Could not resolve authenticated X account identity (HTTP {status}/{status2})")


def sync_notifications_watchlist(
    auth_token: str,
    ct0: str,
    *,
    twid: str = "",
    expected_account: str = "",
    existing_handles: list[str] | None = None,
    max_pages: int = DEFAULT_MAX_PAGES,
    page_count: int = DEFAULT_PAGE_COUNT,
    force: bool = False,
    page_delay_s: float = 0.35,
    session_factory: Callable[[], Any] = _default_session_factory,
) -> dict[str, Any]:
    """Fetch all bell-enabled X accounts (`notifications === true`) via friends/list.json."""
    auth_token = (auth_token or "").strip()
    ct0 = (ct0 or "").strip()
    existing = sorted({normalize_handle(h) for h in (existing_handles or []) if normalize_handle(h)})
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if not auth_token or not ct0:
        return {
            "ok": False,
            "aborted": True,
            "reason": "missing_cookies",
            "handles": existing,
            "updated_at": now_iso,
        }

    session = session_factory()
    home_html = ""
    try:
        home_html, active_ct0, home_twid = fetch_home_page(session, auth_token, ct0)
        user_id, screen_name, active_ct0 = resolve_account_identity(
            session, auth_token, active_ct0, twid=twid, home_html=home_html, home_twid=home_twid
        )
        if user_id and not screen_name:
            screen_name, active_ct0 = resolve_screen_name_via_graphql(
                session, auth_token, active_ct0, user_id, home_html=home_html
            )
    except AuthExpiredError as exc:
        return {
            "ok": False,
            "aborted": True,
            "reason": "auth_expired",
            "error": str(exc),
            "handles": existing,
            "updated_at": now_iso,
        }
    except Exception as exc:
        return {
            "ok": False,
            "aborted": True,
            "reason": "account_verification_failed",
            "error": str(exc),
            "handles": existing,
            "updated_at": now_iso,
        }

    exp = normalize_handle(expected_account)
    if exp and not screen_name:
        return {
            "ok": False,
            "aborted": True,
            "reason": "account_identity_unverified",
            "expected_account": exp,
            "actual_account": "",
            "user_id": user_id,
            "handles": existing,
            "updated_at": now_iso,
        }
    if exp and screen_name and screen_name != exp:
        return {
            "ok": False,
            "aborted": True,
            "reason": "wrong_account",
            "expected_account": exp,
            "actual_account": screen_name,
            "handles": existing,
            "updated_at": now_iso,
        }

    # Wave 94: prefer the 2026 GraphQL Following timeline; 1.1/friends/list.json is the fallback.
    following_query_id = discover_following_query_id(
        session, _build_api_headers(auth_token, active_ct0), home_html
    )
    use_graphql = bool(following_query_id) and bool(user_id)

    bell_on: set[str] = set()
    seen_following: set[str] = set()
    seen_cursors: set[str] = set()
    cursor = "-1"
    pages_fetched = 0
    complete_pagination = False

    for page_idx in range(max(1, max_pages)):
        if cursor in seen_cursors:
            return {
                "ok": False,
                "aborted": True,
                "reason": "cursor_loop",
                "total_following": len(seen_following),
                "pages_fetched": pages_fetched,
                "handles": existing,
                "updated_at": now_iso,
            }
        seen_cursors.add(cursor)
        if page_idx > 0 and page_delay_s > 0:
            time.sleep(page_delay_s)

        if use_graphql:
            url = build_following_graphql_url(following_query_id, user_id, page_count, cursor)
        else:
            url = build_friends_list_url(
                user_id=user_id,
                screen_name="" if user_id else screen_name,
                cursor=cursor,
                count=page_count,
            )
        try:
            resp = session.get(url, headers=_build_api_headers(auth_token, active_ct0), timeout=TIMEOUT_S)
        except Exception as exc:
            return {
                "ok": False,
                "aborted": True,
                "reason": "fetch_error",
                "error": str(exc),
                "total_following": len(seen_following),
                "pages_fetched": pages_fetched,
                "handles": existing,
                "updated_at": now_iso,
            }

        rotated = _extract_ct0_from_response(resp, session)
        if rotated:
            active_ct0 = rotated

        status = int(getattr(resp, "status_code", 0) or 0)
        payload: Any = None
        try:
            payload = resp.json()
        except Exception:
            payload = None

        try:
            _check_auth_payload(status, payload)
        except AuthExpiredError as exc:
            return {
                "ok": False,
                "aborted": True,
                "reason": "auth_expired",
                "http_status": status,
                "error": str(exc),
                "total_following": len(seen_following),
                "pages_fetched": pages_fetched,
                "handles": existing,
                "updated_at": now_iso,
            }

        if status != 200:
            return {
                "ok": False,
                "aborted": True,
                "reason": "rate_limited" if status == 429 else "http_error",
                "http_status": status,
                "total_following": len(seen_following),
                "pages_fetched": pages_fetched,
                "handles": existing,
                "updated_at": now_iso,
            }

        page_users: list = []
        next_cursor = ""
        if use_graphql:
            gql_users, gql_next = parse_following_graphql(payload)
            if gql_users or gql_next:
                page_users, next_cursor = gql_users, gql_next
            else:
                # Unexpected GraphQL shape -> fall back to 1.1 for this page.
                use_graphql = False
                try:
                    resp = session.get(
                        build_friends_list_url(
                            user_id=user_id,
                            screen_name="" if user_id else screen_name,
                            cursor=cursor,
                            count=page_count,
                        ),
                        headers=_build_api_headers(auth_token, active_ct0),
                        timeout=TIMEOUT_S,
                    )
                except Exception as exc:
                    return {
                        "ok": False,
                        "aborted": True,
                        "reason": "fetch_error",
                        "error": str(exc),
                        "total_following": len(seen_following),
                        "pages_fetched": pages_fetched,
                        "handles": existing,
                        "updated_at": now_iso,
                    }
                rotated = _extract_ct0_from_response(resp, session)
                if rotated:
                    active_ct0 = rotated
                status = int(getattr(resp, "status_code", 0) or 0)
                try:
                    payload = resp.json()
                except Exception:
                    payload = None
                try:
                    _check_auth_payload(status, payload)
                except AuthExpiredError as exc:
                    return {
                        "ok": False,
                        "aborted": True,
                        "reason": "auth_expired",
                        "error": str(exc),
                        "http_status": status,
                        "total_following": len(seen_following),
                        "pages_fetched": pages_fetched,
                        "handles": existing,
                        "updated_at": now_iso,
                    }
                if status != 200:
                    return {
                        "ok": False,
                        "aborted": True,
                        "reason": f"http_{status}",
                        "http_status": status,
                        "total_following": len(seen_following),
                        "pages_fetched": pages_fetched,
                        "handles": existing,
                        "updated_at": now_iso,
                    }
        if not use_graphql:
            if not isinstance(payload, dict) or not isinstance(payload.get("users"), list):
                return {
                    "ok": False,
                    "aborted": True,
                    "reason": "invalid_payload",
                    "total_following": len(seen_following),
                    "pages_fetched": pages_fetched,
                    "handles": existing,
                    "updated_at": now_iso,
                }
            page_users = payload["users"]
            next_cursor = str(
                payload.get("next_cursor_str")
                if payload.get("next_cursor_str") is not None
                else (payload.get("next_cursor") if payload.get("next_cursor") is not None else "")
            ).strip()

        pages_fetched += 1
        for user in page_users:
            if not isinstance(user, dict):
                continue
            handle = normalize_handle(user.get("screen_name"))
            key = str(user.get("id_str") or user.get("id") or handle)
            if key:
                seen_following.add(key)
            if user.get("notifications") is True and handle:
                bell_on.add(handle)

        if next_cursor == "0" or (use_graphql and not next_cursor):
            complete_pagination = True
            break
        if not next_cursor:
            return {
                "ok": False,
                "aborted": True,
                "reason": "missing_next_cursor",
                "total_following": len(seen_following),
                "pages_fetched": pages_fetched,
                "handles": existing,
                "updated_at": now_iso,
            }
        cursor = next_cursor

    if not complete_pagination:
        return {
            "ok": False,
            "aborted": True,
            "reason": "pagination_incomplete",
            "total_following": len(seen_following),
            "pages_fetched": pages_fetched,
            "handles": existing,
            "updated_at": now_iso,
        }

    handles = sorted(bell_on)
    if not handles:
        return {
            "ok": False,
            "aborted": True,
            "reason": "empty_notified_handles",
            "total_following": len(seen_following),
            "pages_fetched": pages_fetched,
            "handles": existing,
            "updated_at": now_iso,
        }

    # Shrink guard: protect against X API glitch wiping >50% of an established watchlist.
    if not force and len(existing) >= 5 and len(handles) < (len(existing) * 0.5):
        return {
            "ok": False,
            "aborted": True,
            "reason": "shrink_guarded",
            "shrink_guarded": True,
            "previous_count": len(existing),
            "candidate_count": len(handles),
            "total_following": len(seen_following),
            "pages_fetched": pages_fetched,
            "handles": existing,
            "updated_at": now_iso,
        }

    added = sorted(set(handles) - set(existing))
    removed = sorted(set(existing) - set(handles))
    return {
        "ok": True,
        "aborted": False,
        "generated_from": "github_actions_x_notifications_sync",
        "updated_at": now_iso,
        "account_screen_name": screen_name,
        "total_following": len(seen_following),
        "pages_fetched": pages_fetched,
        "sync_status": "ok",
        "added_count": len(added),
        "removed_count": len(removed),
        "handles": handles,
    }


def _atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".watchlist_", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sync X accounts with post notifications enabled (bell-on) to watchlist.json"
    )
    parser.add_argument("--existing", type=Path, default=None, help="Existing watchlist JSON for shrink guard + interval check")
    parser.add_argument("--output", type=Path, required=True, help="Output watchlist.json path")
    parser.add_argument("--expected-account", default=os.environ.get("X_EXPECTED_ACCOUNT", ""), help="Optional expected X screen_name")
    parser.add_argument("--min-interval-minutes", type=int, default=0, help="Skip remote sync if existing updated_at is fresher than N minutes")
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES)
    parser.add_argument("--force", action="store_true", help="Bypass shrink guard")
    args = parser.parse_args(argv)

    existing_handles, existing_updated_at = load_existing_watchlist(args.existing)
    if existing_handles and is_within_min_interval(existing_updated_at, args.min_interval_minutes):
        print(
            json.dumps(
                {
                    "ok": True,
                    "skipped": True,
                    "reason": "fresh_within_min_interval",
                    "existing_updated_at": existing_updated_at,
                    "handles_count": len(existing_handles),
                }
            )
        )
        return 0

    auth_token = os.environ.get("X_AUTH_TOKEN", "")
    ct0 = os.environ.get("X_CT0", "")
    twid = os.environ.get("X_TWID", "")

    result = sync_notifications_watchlist(
        auth_token,
        ct0,
        twid=twid,
        expected_account=args.expected_account,
        existing_handles=existing_handles,
        max_pages=args.max_pages,
        force=args.force,
    )

    summary = {k: v for k, v in result.items() if k != "handles"}
    summary["handles_count"] = len(result.get("handles") or [])
    print(json.dumps(summary))

    if not result.get("ok"):
        return 1

    out_payload = {
        "generated_from": result["generated_from"],
        "updated_at": result["updated_at"],
        "account_screen_name": result.get("account_screen_name", ""),
        "total_following": result.get("total_following", 0),
        "pages_fetched": result.get("pages_fetched", 0),
        "sync_status": "ok",
        "handles": result["handles"],
    }
    _atomic_write_json(args.output, out_payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
