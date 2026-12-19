#!/usr/bin/env python3
"""Tier 1 cloud pre-collector: poll FxEmbed for watchlist handles, emit a rolling JSON feed.

Zero X cookies, zero third-party packages (stdlib only), safe to run anywhere
(GitHub Actions, local cron): one failing handle never aborts the run.

Discovery (empirical, 2026-12-13): https://fxtwitter.com/<handle>/feed.xml
currently returns HTTP 500/404, while the profile page SSR HTML reliably
contains /<handle>/status/<id> links. We therefore discover IDs from the
profile page (feed.xml is still tried when the profile yields nothing), then
enrich each new ID via https://api.fxtwitter.com/<handle>/status/<id>.

Output records are schema-compatible with repository.upsert_tweet.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import random
import re
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

# Wave 75 Area A P1-3: Realistic browser User-Agent rotation pool for FxEmbed 403 resilience
USER_AGENTS = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
)
USER_AGENT = USER_AGENTS[0]
_RETRYABLE_HTTP_CODES = (403, 429, 500, 502, 503, 504)
_UA_LOCK = threading.Lock()
_UA_INDEX = 0
TIMEOUT_S = 15
MAX_RECORDS = 2000
MAX_AGE_DAYS = 14

_REPO_ROOT = Path(__file__).resolve().parent.parent
_RATE_LIMIT_LOCK = threading.Lock()
_RATE_LIMIT_UNTIL = 0.0
_MAX_RETRY_DELAY_S = 15.0


def _parse_retry_after(raw: str | None) -> float | None:
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None
    try:
        return max(0.0, float(s))
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(s)
        if dt is not None:
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return max(0.0, (dt - datetime.now(timezone.utc)).total_seconds())
    except Exception:
        pass
    return None


def _wait_rate_limit() -> None:
    with _RATE_LIMIT_LOCK:
        wait = _RATE_LIMIT_UNTIL - time.monotonic()
    if wait > 0:
        time.sleep(min(wait, _MAX_RETRY_DELAY_S))


def _record_rate_limit(delay: float) -> None:
    global _RATE_LIMIT_UNTIL
    clamped = min(_MAX_RETRY_DELAY_S, max(0.5, delay))
    target = time.monotonic() + clamped
    with _RATE_LIMIT_LOCK:
        if target > _RATE_LIMIT_UNTIL:
            _RATE_LIMIT_UNTIL = target


def _next_user_agent() -> str:
    global _UA_INDEX
    with _UA_LOCK:
        ua = USER_AGENTS[_UA_INDEX % len(USER_AGENTS)]
        _UA_INDEX += 1
        return ua


try:  # Wave 92A: optional Chrome TLS impersonation (falls back to urllib seamlessly).
    from curl_cffi import requests as _curl_requests  # type: ignore
except Exception:  # pragma: no cover - depends on install
    _curl_requests = None

_TLS_SESSIONS = threading.local()


def _tls_session():
    """Thread-local curl_cffi Chrome-impersonating session (one per worker thread)."""
    sess = getattr(_TLS_SESSIONS, "session", None)
    if sess is None:
        sess = _curl_requests.Session(impersonate="chrome")
        _TLS_SESSIONS.session = sess
    return sess


_BLOCK_BACKOFF_S = (1.2, 2.5, 5.0)


def fetch_text(url: str, timeout: float = TIMEOUT_S) -> str:
    last_exc = None
    for attempt in range(3):
        _wait_rate_limit()
        # Wave 94: curl_cffi already sends a Chrome UA + Sec-CH-UA matching its
        # TLS/HTTP2 fingerprint - overriding it with a Firefox/Safari UA causes
        # instant Cloudflare 403. Only the urllib fallback rotates UAs.
        if _curl_requests is not None:
            headers = {
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7",
                "Accept-Language": "en-US,en;q=0.9",
            }
        else:
            headers = {
                "User-Agent": _next_user_agent(),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7",
                "Accept-Language": "en-US,en;q=0.9",
                "Cache-Control": "no-cache",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
            }
        req = urllib.request.Request(url, headers=headers)
        try:
            if _curl_requests is not None:
                resp = _tls_session().get(url, headers=headers, timeout=timeout, allow_redirects=True)
                if resp.status_code >= 400:
                    # Keep the exact urllib retry/rate-limit semantics.
                    raise urllib.error.HTTPError(url, resp.status_code, f"HTTP {resp.status_code}", getattr(resp, "headers", None), None)
                return resp.text
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="ignore")
        except urllib.error.HTTPError as exc:
            last_exc = exc
            if exc.code in _RETRYABLE_HTTP_CODES and attempt < 2:
                ra = _parse_retry_after(exc.headers.get("Retry-After") if exc.headers else None)
                # Wave 94: Cloudflare 403 bursts share the 429 cooldown path.
                if exc.code in (403, 429):
                    delay = _BLOCK_BACKOFF_S[min(attempt, len(_BLOCK_BACKOFF_S) - 1)]
                    if ra is not None:
                        delay = min(_MAX_RETRY_DELAY_S, max(delay, ra))
                    delay = min(_MAX_RETRY_DELAY_S, delay + random.uniform(0.15, 0.55))
                    _record_rate_limit(delay)
                else:
                    delay = 0.6 * (2 ** attempt)
                    if ra is not None:
                        delay = min(_MAX_RETRY_DELAY_S, max(delay, ra))
                    delay = min(_MAX_RETRY_DELAY_S, delay + random.uniform(0.15, 0.55))
                time.sleep(delay)
                continue
            raise
        except Exception as exc:
            last_exc = exc
            if attempt < 2:
                time.sleep(0.4 * (attempt + 1) + random.uniform(0.0, 0.25))
                continue
            raise
    raise last_exc


def extract_status_ids(html: str, handle: str) -> list:
    """Status IDs linked from a profile page for exactly this handle (order-preserved, deduped)."""
    pattern = re.compile(rf"/{re.escape(handle)}/status/(\d{{15,25}})", re.IGNORECASE)
    seen: dict = {}
    for m in pattern.finditer(html or ""):
        seen.setdefault(m.group(1), None)
    return list(seen.keys())


def extract_rss_status_ids(xml_text: str) -> list:
    """Status IDs from RSS item links (used only if a feed ever answers XML again)."""
    seen: dict = {}
    for m in re.finditer(r"/[\w]+/status/(\d{15,25})", xml_text or ""):
        seen.setdefault(m.group(1), None)
    return list(seen.keys())


def discover_ids_with_status(handle: str, fetch=fetch_text):
    """(ids, error_or_None) for one handle. Profile first, feed.xml fallback.

    The error string is the first fetch failure when no IDs could be
    discovered at all, so per-handle silent failures stay visible (P1-7).
    """
    err = None
    try:
        ids = extract_status_ids(fetch(f"https://fxtwitter.com/{handle}"), handle)
        if ids:
            return ids, None
    except Exception as exc:
        err = str(exc)[:300]
    try:
        body = fetch(f"https://fxtwitter.com/{handle}/feed.xml")
        if body.lstrip().startswith("<"):
            ids = extract_rss_status_ids(body)
            if ids:
                return ids, None
    except Exception as exc:
        err = err or str(exc)[:300]
    try:
        ids = extract_status_ids(fetch(f"https://vxtwitter.com/{handle}"), handle)
        if ids:
            return ids, None
    except Exception as exc:
        err = err or str(exc)[:300]
    try:
        syn = fetch(f"https://syndication.twitter.com/srv/timeline-profile/screen-name/{handle}")
        ids = extract_status_ids(syn, handle)
        if not ids:
            seen_s: dict = {}
            for m in re.finditer(r'"id_str"\s*:\s*"(\d{15,25})"', syn or ""):
                seen_s.setdefault(m.group(1), None)
            ids = list(seen_s.keys())
        if ids:
            return ids, None
    except Exception as exc:
        err = err or str(exc)[:300]
    return [], err


def discover_ids(handle: str, fetch=fetch_text) -> list:
    """Newest-visible tweet IDs for one handle. Profile page first (proven live)."""
    ids, _err = discover_ids_with_status(handle, fetch=fetch)
    return ids


def _posted_at_iso(tweet: dict) -> str:
    ts = tweet.get("created_timestamp")
    if ts:
        try:
            return datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat()
        except (TypeError, ValueError, OSError):
            pass
    raw = str(tweet.get("created_at") or "").strip()
    if not raw:
        return ""
    try:
        dt = parsedate_to_datetime(raw)
        if dt is not None:
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).isoformat()
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except Exception:
        pass
    return ""


def _unique(seq):
    seen = set()
    out = []
    for item in seq:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _expansion_map(tweet):
    """t.co short URL -> expanded URL from FxEmbed entities/facets (defensive).

    FxEmbed payloads may carry urls under tweet.entities.urls,
    note_tweet.entities.urls, raw_text.entities.urls, or raw_text.facets.
    Every shape is probed; missing shapes simply yield no expansion.
    """
    out = {}

    def absorb(entities):
        if isinstance(entities, dict):
            for u in entities.get("urls") or []:
                if isinstance(u, dict) and u.get("url") and u.get("expanded_url"):
                    out.setdefault(str(u["url"]), str(u["expanded_url"]))

    absorb(tweet.get("entities") if isinstance(tweet, dict) else None)
    note = tweet.get("note_tweet") if isinstance(tweet, dict) else None
    if isinstance(note, dict):
        absorb(note.get("entities"))
    raw = tweet.get("raw_text") if isinstance(tweet, dict) else None
    if isinstance(raw, dict):
        absorb(raw.get("entities"))
        for f in raw.get("facets") or []:
            if isinstance(f, dict) and f.get("url") and f.get("expanded_url"):
                out.setdefault(str(f["url"]), str(f["expanded_url"]))
    return out


def _expand_links(text, tweet):
    """Replace t.co URLs in text with their expanded targets.

    Returns (expanded_text, links). When no expansion data exists the
    original text is returned with links regex-extracted as before.
    """
    mapping = _expansion_map(tweet)
    if not mapping:
        links = [u.rstrip(")]}>,.'\"") for u in re.findall(r"https?://[^\s]+", text or "")]
        return text, links
    expanded = text or ""
    for short in sorted(mapping, key=len, reverse=True):
        expanded = expanded.replace(short, mapping[short])
    links = _unique(u.rstrip(")]}>,.'\"") for u in re.findall(r"https?://[^\s]+", expanded))
    return expanded, links


def map_status(handle: str, payload: dict) -> dict:
    """Map one FxEmbed status payload to an upsert_tweet-compatible record."""
    tweet = (payload or {}).get("tweet") or {}
    tid = str(tweet.get("id") or "")
    author = tweet.get("author") or {}
    text = ""
    note = tweet.get("note_tweet")
    if isinstance(note, dict):
        text = note.get("text") or ""
    if not text:
        text = tweet.get("text") or ""
    if not text and isinstance(tweet.get("raw_text"), dict):
        text = tweet["raw_text"].get("text") or ""
    text, expanded_links = _expand_links(text, tweet)
    quote = tweet.get("quote") if isinstance(tweet.get("quote"), dict) else {}
    quote_id = quote.get("id") or tweet.get("quoted_status_id_str") or ""
    replying_to = tweet.get("replying_to") or ""
    replying_to_status = str(tweet.get("replying_to_status") or "")
    _author_handle = author.get("screen_name") or handle
    is_self_reply = bool(
        replying_to_status
        and replying_to
        and str(replying_to).lower().lstrip("@") == str(_author_handle).lower().lstrip("@")
    )
    media_raw = tweet.get("media") or []
    if isinstance(media_raw, dict):
        media = media_raw.get("all") or media_raw.get("videos") or media_raw.get("photos") or []
    else:
        media = media_raw
    text = html.unescape(text)
    stripped = text.strip()
    is_trunc_stub = (stripped.endswith("…") or stripped.endswith("...")) and (
        (stripped.startswith("RT @") and len(stripped) <= 150)
        or (255 <= len(stripped) <= 295)
    )
    return {
        "kind": "tweet",
        "tweet_id": tid,
        "url": tweet.get("url") or f"https://x.com/{handle}/status/{tid}",
        "author_id": str(author["id"]) if author.get("id") is not None else None,
        "author_handle": author.get("screen_name") or handle,
        "author_name": author.get("name") or "",
        "raw_text": text,
        "clean_text": text,
        "posted_at": _posted_at_iso(tweet),
        "likes": int(tweet.get("likes") or 0),
        "replies": int(tweet.get("replies") or 0),
        "reposts": int(tweet.get("retweets") or 0),
        "quote_tweet_id": str(quote_id) if quote_id else None,
        "reply_to_tweet_id": replying_to_status if replying_to_status else None,
        "replying_to_status": replying_to_status if replying_to_status else None,
        "replying_to": replying_to or None,
        "thread_id": replying_to_status if is_self_reply else None,
        "is_thread_root": False,
        "media": media,
        "media_count": len(media) if isinstance(media, list) else 0,
        "hashtags": _unique(re.findall(r"#(\w+)", text)),
        "links": expanded_links,
        "content_state": "partial" if is_trunc_stub else ("complete" if (text.strip() or (isinstance(media, list) and len(media) > 0)) else "incomplete"),
    }


def _find_cover_url(obj, depth=0):
    if depth > 6:
        return ""
    if isinstance(obj, dict):
        for k in ("original_img_url", "url", "media_url_https"):
            v = obj.get(k)
            if isinstance(v, str) and v.startswith("http"):
                return v
        for v in obj.values():
            r = _find_cover_url(v, depth + 1)
            if r:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find_cover_url(v, depth + 1)
            if r:
                return r
    return ""


def map_article(handle, payload):
    """Map an FxEmbed tweet-with-article payload to a kind=article record."""
    tweet = (payload or {}).get("tweet") or {}
    art = tweet.get("article") if isinstance(tweet.get("article"), dict) else {}
    if not art or not art.get("id"):
        return None
    author = tweet.get("author") or {}
    content = art.get("content") if isinstance(art.get("content"), dict) else {}
    blocks = content.get("blocks") or []
    text = "\n".join(str(b.get("text") or "") for b in blocks if isinstance(b, dict))
    tid = str(tweet.get("id") or "")
    return {
        "kind": "article",
        "article_id": str(art.get("id") or ""),
        "tweet_id": tid,
        "url": tweet.get("url") or f"https://x.com/{handle}/status/{tid}",
        "title": art.get("title") or "",
        "author_id": str(author["id"]) if author.get("id") is not None else None,
        "author_handle": author.get("screen_name") or handle,
        "author_name": author.get("name") or "",
        "raw_text": text,
        "text": text,
        "clean_text": text,
        "blocks": blocks,
        "cover_url": _find_cover_url(art.get("cover_media") or {}),
        "published_at": _posted_at_iso(tweet),
        "posted_at": _posted_at_iso(tweet),
        "content_state": "complete" if (text.strip() or any(isinstance(b, dict) and str(b.get("text") or "").strip() for b in blocks)) else "incomplete",
    }


def load_watchlist(path) -> list:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    handles = data.get("handles") if isinstance(data, dict) else data
    out, seen = [], set()
    for h in handles or []:
        h = str(h).lstrip("@").strip().lower()
        if h and h not in seen:
            seen.add(h)
            out.append(h)
    return out


def load_existing(output_path) -> dict:
    p = Path(output_path)
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        out = {}
        for r in data.get("records") or []:
            if r.get("kind") == "article" and r.get("article_id"):
                out[f"article:{r['article_id']}"] = r
            elif r.get("tweet_id"):
                out[str(r["tweet_id"])] = r
        return out
    except Exception:
        return {}


def _record_richness(rec: dict) -> int:
    text = str(rec.get("clean_text") or rec.get("raw_text") or rec.get("text") or "")
    score = min(len(text), 10000)
    score += 500 * len(rec.get("blocks") or [])
    score += 200 * len(rec.get("media") or [])
    for field in ("links", "hashtags", "thread_id", "quote_tweet_id",
                  "reply_to_tweet_id", "cover_url", "title", "url"):
        if rec.get(field):
            score += 50
    return score


def _dedupe_records(records) -> list:
    """Kind-aware ranked dedupe preserving both Wave 32 (tweet+article pairs)
    and origin/master 8c4470f (non-quote-parent > richest > latest posted_at).

    Tweet+article pairs share a tweet_id by design (the article's announcing
    tweet) and are both kept because the dedupe key is (kind, tweet_id).
    Within the same (kind, tweet_id), non-quote-parent beats is_quote_parent,
    then richest record beats stub, then latest posted_at wins.
    Records without a tweet_id are kept as-is.
    """
    best = {}
    order = []
    for rec in records:
        tid = str(rec.get("tweet_id") or "")
        if not tid:
            order.append(rec)
            continue
        key = (rec.get("kind"), tid)
        rank = (
            0 if rec.get("is_quote_parent") else 1,
            _record_richness(rec),
            str(rec.get("posted_at") or ""),
        )
        if key not in best or rank > best[key][0]:
            if key not in best:
                order.append(key)
            best[key] = (rank, rec)
    return [best[k][1] if isinstance(k, tuple) and k in best else k for k in order]


# Backward-compatible alias for origin/master 8c4470f callers.
dedupe_records = _dedupe_records


def _is_http_403(exc: Exception) -> bool:
    if isinstance(exc, urllib.error.HTTPError) and exc.code == 403:
        return True
    msg = str(exc)
    return "403" in msg and ("forbidden" in msg.lower() or "http" in msg.lower())


def _normalize_fallback_status(handle: str, tweet_id: str, raw: dict) -> dict:
    """Normalize VxTwitter or cdn.syndication.twimg.com status JSON into FxEmbed shape."""
    if not isinstance(raw, dict):
        return {"tweet": {}}
    if isinstance(raw.get("tweet"), dict):
        return raw

    # VxTwitter shape: tweetID, text, user_screen_name, user_name, date_epoch, media_extended
    if "tweetID" in raw or "user_screen_name" in raw or "date_epoch" in raw:
        tid = str(raw.get("tweetID") or tweet_id)
        screen_name = str(raw.get("user_screen_name") or handle).lstrip("@")
        media = []
        for item in raw.get("media_extended") or []:
            if isinstance(item, dict) and item.get("url"):
                media.append({
                    "url": item["url"],
                    "type": item.get("type") or "photo",
                    "altText": item.get("altText") or "",
                })
        if not media:
            for u in raw.get("mediaURLs") or []:
                if isinstance(u, str) and u.startswith("http"):
                    media.append({"url": u, "type": "photo"})
        tweet_obj = {
            "id": tid,
            "url": raw.get("tweetURL") or f"https://x.com/{screen_name}/status/{tid}",
            "text": raw.get("text") or "",
            "created_timestamp": raw.get("date_epoch"),
            "created_at": raw.get("date") or "",
            "likes": int(raw.get("likes") or 0),
            "replies": int(raw.get("replies") or 0),
            "retweets": int(raw.get("retweets") or 0),
            "author": {
                "id": raw.get("user_id") or None,
                "screen_name": screen_name,
                "name": raw.get("user_name") or "",
            },
            "replying_to": raw.get("replyingTo") or "",
            "replying_to_status": str(raw.get("replyingToID") or ""),
            "media": media,
        }
        qrt = raw.get("qrt")
        if isinstance(qrt, dict) and (qrt.get("tweetID") or qrt.get("id")):
            tweet_obj["quote"] = _normalize_fallback_status(handle, str(qrt.get("tweetID") or qrt.get("id")), qrt).get("tweet")
        return {"tweet": tweet_obj}

    # Twitter syndication shape: id_str, text, created_at, user, favorite_count, mediaDetails
    if "id_str" in raw or "user" in raw:
        user = raw.get("user") if isinstance(raw.get("user"), dict) else {}
        tid = str(raw.get("id_str") or tweet_id)
        screen_name = str(user.get("screen_name") or handle).lstrip("@")
        media = []
        for item in raw.get("mediaDetails") or []:
            if isinstance(item, dict) and item.get("media_url_https"):
                media.append({
                    "url": item["media_url_https"],
                    "type": item.get("type") or "photo",
                })
        tweet_obj = {
            "id": tid,
            "url": f"https://x.com/{screen_name}/status/{tid}",
            "text": raw.get("text") or "",
            "created_at": raw.get("created_at") or "",
            "likes": int(raw.get("favorite_count") or 0),
            "replies": int(raw.get("conversation_count") or 0),
            "retweets": int(raw.get("retweet_count") or 0),
            "entities": raw.get("entities") if isinstance(raw.get("entities"), dict) else {},
            "author": {
                "id": user.get("id_str") or user.get("id"),
                "screen_name": screen_name,
                "name": user.get("name") or "",
            },
            "replying_to": raw.get("in_reply_to_screen_name") or "",
            "replying_to_status": str(raw.get("in_reply_to_status_id_str") or ""),
            "media": media,
        }
        quoted = raw.get("quoted_tweet")
        if isinstance(quoted, dict) and quoted.get("id_str"):
            tweet_obj["quote"] = _normalize_fallback_status(handle, str(quoted["id_str"]), quoted).get("tweet")
        return {"tweet": tweet_obj}

    return {"tweet": raw}


def fetch_status_payload(handle: str, tweet_id: str, fetch=fetch_text) -> dict:
    """Fetch a single tweet status payload with 403 fallback to VxTwitter & Syndication."""
    primary_url = f"https://api.fxtwitter.com/{handle}/status/{tweet_id}"
    try:
        return json.loads(fetch(primary_url))
    except Exception as primary_exc:
        err_low = str(primary_exc).lower()
        retryable_fallback = _is_http_403(primary_exc) or any(
            code in err_low for code in ("429", "500", "502", "503", "504")
        )
        if not retryable_fallback:
            raise
        fallback_urls = (
            f"https://api.vxtwitter.com/{handle}/status/{tweet_id}",
            f"https://cdn.syndication.twimg.com/tweet-result?id={tweet_id}&token=x",
        )
        last_err: Exception = primary_exc
        for fb_url in fallback_urls:
            try:
                raw = json.loads(fetch(fb_url))
                normalized = _normalize_fallback_status(handle, tweet_id, raw)
                if isinstance(normalized.get("tweet"), dict) and normalized["tweet"].get("id"):
                    return normalized
            except Exception as fb_exc:
                last_err = fb_exc
        raise last_err


def collect(watchlist_path, output_path, max_enrich=200, max_records=MAX_RECORDS,
            max_age_days=MAX_AGE_DAYS, fetch=fetch_text, workers=2, now=None,
            max_wall_s=450.0) -> dict:
    handles = load_watchlist(watchlist_path)
    if not handles:
        raise ValueError(f"Watchlist {watchlist_path} contains no valid handles.")
    existing = load_existing(output_path)
    now = now or datetime.now(timezone.utc)
    wall_start = time.monotonic()
    errors = []
    discovered: dict = {}  # tweet_id -> handle
    handle_stats = {h: {"discovered": 0, "enriched": 0, "error": None} for h in handles}
    stop_event = threading.Event()

    def _discover(handle):
        if stop_event.is_set() or (max_wall_s > 0 and (time.monotonic() - wall_start) >= max_wall_s):
            return handle, [], "wall_budget_exceeded"
        try:
            ids, err = discover_ids_with_status(handle, fetch=fetch)
            return handle, ids, err
        except Exception as exc:  # belt and braces
            return handle, [], str(exc)[:300]
        finally:
            if not stop_event.is_set():
                # Wave 94: gentler pacing between handle requests to avoid 403 bursts.
                time.sleep(random.uniform(0.35, 0.75))

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(_discover, h): h for h in handles}
        for fut in as_completed(futures):
            handle, ids, err = fut.result()
            handle_stats[handle]["discovered"] += len(ids)
            if err:
                handle_stats[handle]["error"] = err
                errors.append({"handle": handle, "error": err})
            for tid in ids:
                discovered.setdefault(str(tid), handle)
            if max_wall_s > 0 and (time.monotonic() - wall_start) >= max_wall_s:
                stop_event.set()

    # Newest first (snowflake ids sort by time), capped so a run finishes fast.
    candidates = sorted((tid for tid in discovered if tid not in existing), key=lambda s: int(s), reverse=True)
    to_enrich = candidates[:max(0, max_enrich)]

    records = dict(existing)
    enriched = 0
    # Wave 46: 4-worker concurrent FxTwitter prefetch before main-thread chain resolution
    prefetched: dict[str, dict] = {}
    prefetch_errs: dict[str, str] = {}
    if to_enrich:
        def _fetch_one(tid_handle: tuple[str, str]):
            t_id, h = tid_handle
            try:
                return t_id, fetch_status_payload(h, t_id, fetch=fetch), None
            except Exception as exc:
                return t_id, None, str(exc)[:200]
        prefetch_workers = max(4, min(8, workers)) if workers >= 1 else 4
        with ThreadPoolExecutor(max_workers=prefetch_workers) as pool:
            for t_id, pl, err_s in pool.map(_fetch_one, [(t, discovered[t]) for t in to_enrich]):
                if err_s:
                    prefetch_errs[t_id] = err_s
                elif pl is not None:
                    prefetched[t_id] = pl

    for tid in to_enrich:
        if tid in records:
            continue
        handle = discovered[tid]
        if tid in prefetch_errs:
            errors.append({"handle": handle, "tweet_id": tid, "error": prefetch_errs[tid]})
            continue
        try:
            if tid in prefetched:
                payload = prefetched.pop(tid)
            else:
                payload = fetch_status_payload(handle, tid, fetch=fetch)
            record = map_status(handle, payload)
            if record["tweet_id"]:
                records[record["tweet_id"]] = record
                enriched += 1
                handle_stats.setdefault(handle, {"discovered": 0, "enriched": 0, "error": None})["enriched"] += 1
                arec = map_article(handle, payload)
                if arec and arec["article_id"]:
                    akey = f"article:{arec['article_id']}"
                    if akey not in records:
                        records[akey] = arec
                qtweet = (payload.get("tweet") or {}).get("quote")
                if isinstance(qtweet, dict) and qtweet.get("id"):
                    qauthor = qtweet.get("author") if isinstance(qtweet.get("author"), dict) else {}
                    qhandle = qauthor.get("screen_name") or handle
                    qrec = map_status(qhandle, {"tweet": qtweet})
                    qrec["is_quote_parent"] = True
                    if qrec.get("tweet_id") and qrec["tweet_id"] not in records:
                        records[qrec["tweet_id"]] = qrec
                    # Quoted X Articles: capture the article record too, not
                    # just the quoted tweet (whose text is only the article URL).
                    qarec = map_article(qhandle, {"tweet": qtweet})
                    if qarec and qarec["article_id"]:
                        qakey = f"article:{qarec['article_id']}"
                        if qakey not in records:
                            records[qakey] = qarec
                chain = [record]
                cur = record
                root_id = None
                for _hop in range(20):
                    parent_id = cur.get("reply_to_tweet_id")
                    replying_to = cur.get("replying_to") or ""
                    cur_handle = str(cur.get("author_handle") or handle).lower().lstrip("@")
                    if not parent_id or str(replying_to).lower().lstrip("@") != cur_handle:
                        root_id = cur.get("tweet_id")
                        break
                    if parent_id in records:
                        root_id = records[parent_id].get("thread_id") or parent_id
                        if records[parent_id].get("thread_id") is None:
                            records[parent_id]["thread_id"] = root_id
                        break
                    try:
                        ppayload = fetch_status_payload(cur_handle, parent_id, fetch=fetch)
                        prec = map_status(cur_handle, ppayload)
                    except Exception as exc:
                        errors.append({"handle": handle, "tweet_id": parent_id, "error": str(exc)[:200]})
                        root_id = parent_id
                        break
                    if not prec.get("tweet_id"):
                        root_id = parent_id
                        break
                    records[prec["tweet_id"]] = prec
                    chain.append(prec)
                    handle_stats.setdefault(cur_handle, {"discovered": 0, "enriched": 0, "error": None})["enriched"] += 1
                    cur = prec
                if root_id and (len(chain) > 1 or record.get("thread_id")):
                    for r in chain:
                        r["thread_id"] = root_id
                        if r.get("tweet_id") == root_id:
                            r["is_thread_root"] = True
        except Exception as exc:
            errors.append({"handle": handle, "tweet_id": tid, "error": str(exc)[:200]})

    watched_set = {str(h).lower().lstrip("@") for h in handles if str(h).strip()}
    # Wave 66 (P0-3): Build context IDs strictly from direct quote_tweet_id of watched-author
    # records only (never non-watched thread_id self-authorization).
    watched_context_ids: set[str] = set()
    for rec in records.values():
        ah = str(rec.get("author_handle") or "").lower().lstrip("@")
        if ah in watched_set:
            if rec.get("quote_tweet_id"):
                watched_context_ids.add(str(rec["quote_tweet_id"]))

    cutoff = now - timedelta(days=max_age_days)
    kept = []
    for rec in records.values():
        ah = str(rec.get("author_handle") or "").lower().lstrip("@")
        tid_s = str(rec.get("tweet_id") or rec.get("linked_tweet_id") or "")
        if watched_set and ah not in watched_set and tid_s not in watched_context_ids:
            continue
        posted = rec.get("posted_at") or ""
        try:
            dt = datetime.fromisoformat(posted.replace("Z", "+00:00")) if posted else None
        except ValueError:
            dt = None
        if dt is not None and dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        if dt is not None and dt < cutoff:
            continue
        kept.append(rec)
    kept = _dedupe_records(kept)
    kept.sort(key=lambda r: (r.get("posted_at") or "", str(r.get("tweet_id") or "")), reverse=True)
    kept = kept[:max_records]

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    strict_handle_stats = {h: handle_stats[h] for h in handles if h in handle_stats}
    zero_disc_handles = [h for h in handles if strict_handle_stats.get(h, {}).get("discovered", 0) == 0]
    err_handles = [h for h in handles if strict_handle_stats.get(h, {}).get("error")]
    if len(handles) > 0 and len(discovered) == 0:
        collector_status = "degraded_all_failed"
    elif len(err_handles) >= 5 or len(zero_disc_handles) >= max(5, len(handles) // 3):
        collector_status = "degraded_partial"
    else:
        collector_status = "ok"
    feed = {"generated_at": now.isoformat(), "handles_polled": len(handles),
            "collector_status": collector_status,
            "zero_discovery_handles": zero_disc_handles,
            "handle_stats": strict_handle_stats, "errors": errors, "records": kept}
    tmp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(out_path.parent),
            prefix=f".{out_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as f:
            tmp_name = f.name
            json.dump(feed, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, out_path)
    except Exception:
        if tmp_name:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
        raise

    return {
        "handles_polled": len(handles),
        "collector_status": collector_status,
        "discovered": len(discovered),
        "enriched": enriched,
        "skipped_existing": len(candidates) - len(to_enrich),
        "capped": len(candidates) > len(to_enrich),
        "records_total": len(kept),
        "handle_stats": handle_stats,
        "errors": errors,
        "output": str(out_path),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Tier 1 cloud X pre-collector (FxEmbed, zero cookies)")
    ap.add_argument("--watchlist", default=str(_REPO_ROOT / "config" / "x_watchlist.json"))
    ap.add_argument("--output", default=str(_REPO_ROOT / "scratch" / "cloud_feed.json"))
    ap.add_argument("--max-enrich", type=int, default=200)
    ap.add_argument("--max-records", type=int, default=MAX_RECORDS)
    ap.add_argument("--max-age-days", type=int, default=MAX_AGE_DAYS)
    args = ap.parse_args(argv)
    summary = collect(args.watchlist, args.output, max_enrich=args.max_enrich,
                      max_records=args.max_records, max_age_days=args.max_age_days)
    print(json.dumps(summary, indent=2)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
