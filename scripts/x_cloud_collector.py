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
import json
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

USER_AGENT = "tweet-intelligence-cloud/1.0 (+https://github.com/BharatOk/tweet-intelligence)"
TIMEOUT_S = 15
MAX_RECORDS = 2000
MAX_AGE_DAYS = 14

_REPO_ROOT = Path(__file__).resolve().parent.parent


def fetch_text(url: str, timeout: float = TIMEOUT_S) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xml,application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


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


def discover_ids(handle: str, fetch=fetch_text) -> list:
    """Newest-visible tweet IDs for one handle. Profile page first (proven live)."""
    ids: list = []
    try:
        ids = extract_status_ids(fetch(f"https://fxtwitter.com/{handle}"), handle)
    except Exception:
        ids = []
    if not ids:
        try:
            body = fetch(f"https://fxtwitter.com/{handle}/feed.xml")
            if body.lstrip().startswith("<"):
                ids = extract_rss_status_ids(body)
        except Exception:
            ids = []
    return ids


def _posted_at_iso(tweet: dict) -> str:
    ts = tweet.get("created_timestamp")
    if ts:
        try:
            return datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat()
        except (TypeError, ValueError, OSError):
            pass
    raw = tweet.get("created_at") or ""
    try:
        dt = parsedate_to_datetime(raw)
        if dt is not None:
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
    quote = tweet.get("quote") if isinstance(tweet.get("quote"), dict) else {}
    quote_id = quote.get("id") or tweet.get("quoted_status_id_str") or ""
    media_raw = tweet.get("media") or []
    if isinstance(media_raw, dict):
        media = media_raw.get("all") or media_raw.get("videos") or media_raw.get("photos") or []
    else:
        media = media_raw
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
        "media": media,
        "hashtags": _unique(re.findall(r"#(\w+)", text)),
        "links": [u.rstrip(")]}>,.'\"") for u in re.findall(r"https?://[^\s]+", text)],
        "content_state": "complete",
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
        return {str(r["tweet_id"]): r for r in (data.get("records") or []) if r.get("tweet_id")}
    except Exception:
        return {}


def collect(watchlist_path, output_path, max_enrich=200, max_records=MAX_RECORDS,
            max_age_days=MAX_AGE_DAYS, fetch=fetch_text, workers=5, now=None) -> dict:
    handles = load_watchlist(watchlist_path)
    existing = load_existing(output_path)
    now = now or datetime.now(timezone.utc)
    errors = []
    discovered: dict = {}  # tweet_id -> handle

    def _discover(handle):
        try:
            return handle, discover_ids(handle, fetch=fetch), None
        except Exception as exc:  # discover_ids already guards; belt and braces
            return handle, [], str(exc)

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(_discover, h): h for h in handles}
        for fut in as_completed(futures):
            handle, ids, err = fut.result()
            if err:
                errors.append({"handle": handle, "error": err})
            for tid in ids:
                discovered.setdefault(str(tid), handle)

    # Newest first (snowflake ids sort by time), capped so a run finishes fast.
    candidates = sorted((tid for tid in discovered if tid not in existing), key=lambda s: int(s), reverse=True)
    to_enrich = candidates[:max(0, max_enrich)]

    records = dict(existing)
    enriched = 0
    for tid in to_enrich:
        handle = discovered[tid]
        try:
            payload = json.loads(fetch(f"https://api.fxtwitter.com/{handle}/status/{tid}"))
            record = map_status(handle, payload)
            if record["tweet_id"]:
                records[record["tweet_id"]] = record
                enriched += 1
        except Exception as exc:
            errors.append({"handle": handle, "tweet_id": tid, "error": str(exc)[:200]})
        time.sleep(0.05)

    cutoff = now - timedelta(days=max_age_days)
    kept = []
    for rec in records.values():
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
    kept.sort(key=lambda r: (r.get("posted_at") or "", str(r.get("tweet_id") or "")), reverse=True)
    kept = kept[:max_records]

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    feed = {"generated_at": now.isoformat(), "handles_polled": len(handles), "records": kept}
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    tmp.write_text(json.dumps(feed, ensure_ascii=False), encoding="utf-8")
    tmp.replace(out_path)

    return {
        "handles_polled": len(handles),
        "discovered": len(discovered),
        "enriched": enriched,
        "skipped_existing": len(candidates) - len(to_enrich),
        "capped": len(candidates) > len(to_enrich),
        "records_total": len(kept),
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
