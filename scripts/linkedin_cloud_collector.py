#!/usr/bin/env python3
"""D-129 Free 100% Cloud LinkedIn Experts Collector (Apify REST API, stdlib only).

Zero extra pip dependencies, zero LinkedIn cookies/login required.
Uses Apify REST API calling `harvestapi~linkedin-profile-posts` (primary,
$2/1k posts = ~2,500 posts/mo on Apify's permanent $5/mo free tier) with
configurable fallback actor `apimaestro~linkedin-profile-posts`.

Computes incremental `postedLimitDate` per expert from existing linkedin_feed.json
(with configurable initial backfill cap) to stay well under $0.90/mo, extracts
100% full untruncated post text AND all images / multi-image carousels /
document slides (deduplicated by URL, order preserved), and merges/dedupes by
canonical post_id / urn.

Never logs APIFY_TOKEN.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

PRIMARY_ACTOR = "harvestapi~linkedin-profile-posts"
FALLBACK_ACTOR = "apimaestro~linkedin-profile-posts"
APIFY_API_BASE = "https://api.apify.com/v2/acts"
TIMEOUT_S = 180
DEFAULT_INITIAL_MAX_POSTS = 25
DEFAULT_INCREMENTAL_MAX_POSTS = 20
DEFAULT_OVERLAP_HOURS = 24
MAX_RECORDS = 3000

_REPO_ROOT = Path(__file__).resolve().parent.parent
_LINKEDIN_SLUG_RE = re.compile(r"linkedin\.com/in/([^/?#]+)", re.IGNORECASE)


class ApifyQuotaExceededError(RuntimeError):
    """Raised when Apify returns HTTP 402 or monthly usage quota exhaustion."""


class ApifyApiError(RuntimeError):
    """Raised on non-quota Apify HTTP/network errors."""


def normalize_expert_handle(handle_or_url: str) -> str:
    raw = str(handle_or_url or "").strip()
    m = _LINKEDIN_SLUG_RE.search(raw)
    if m:
        return m.group(1).strip().strip("/").lower()
    return raw.lstrip("@").strip("/").lower()


def load_linkedin_watchlist(path: str | Path) -> list[dict[str, Any]]:
    """Load enabled LinkedIn experts from linkedin_watchlist.json."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    raw_items = data.get("experts") if isinstance(data, dict) else data
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in raw_items or []:
        if isinstance(item, str):
            handle = normalize_expert_handle(item)
            if not handle or handle in seen:
                continue
            seen.add(handle)
            out.append(
                {
                    "handle": handle,
                    "profile_url": f"https://www.linkedin.com/in/{handle}/",
                    "display_name": handle,
                    "enabled": True,
                }
            )
            continue
        if not isinstance(item, dict):
            continue
        if item.get("enabled") is False:
            continue
        handle = normalize_expert_handle(item.get("handle") or item.get("slug") or item.get("profile_url") or "")
        if not handle or handle in seen:
            continue
        seen.add(handle)
        profile_url = str(item.get("profile_url") or f"https://www.linkedin.com/in/{handle}/").strip()
        if not profile_url.endswith("/"):
            profile_url += "/"
        out.append(
            {
                "handle": handle,
                "profile_url": profile_url,
                "display_name": str(item.get("display_name") or handle).strip(),
                "enabled": True,
            }
        )
    return out


def load_existing_linkedin_feed(path: str | Path | None) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Load prior linkedin_feed.json metadata and records keyed by post_id."""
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
            if isinstance(rec, dict) and rec.get("post_id"):
                by_id[str(rec["post_id"])] = rec
        return data, by_id
    except Exception:
        return {}, {}


def _parse_iso_dt(raw: Any) -> datetime | None:
    if raw is None or raw == "":
        return None
    if isinstance(raw, (int, float)):
        ts = float(raw)
        if ts > 1e12:
            ts /= 1000.0
        try:
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        except (OSError, OverflowError, ValueError):
            return None
    if isinstance(raw, dict):
        for k in ("date", "timestamp", "iso"):
            if raw.get(k) is not None:
                dt = _parse_iso_dt(raw[k])
                if dt:
                    return dt
        return None
    s = str(raw).strip()
    if not s:
        return None
    if s.isdigit():
        return _parse_iso_dt(int(s))
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def compute_posted_limit_date(
    existing_records: dict[str, dict[str, Any]],
    expert_handle: str,
    *,
    overlap_hours: int = DEFAULT_OVERLAP_HOURS,
) -> str | None:
    """Compute incremental postedLimitDate (YYYY-MM-DD) for an expert from existing records."""
    target = normalize_expert_handle(expert_handle)
    latest: datetime | None = None
    for rec in existing_records.values():
        rec_handle = normalize_expert_handle(rec.get("expert_handle") or rec.get("expert_slug") or "")
        if rec_handle != target:
            continue
        dt = _parse_iso_dt(rec.get("posted_at") or rec.get("posted_ts"))
        if dt is not None and (latest is None or dt > latest):
            latest = dt
    if latest is None:
        return None
    limit_dt = latest - timedelta(hours=max(0, overlap_hours))
    return limit_dt.strftime("%Y-%m-%d")


def extract_full_post_text(item: dict[str, Any]) -> str:
    """Extract 100% full untruncated post text from any LinkedIn actor schema."""
    candidates: list[str] = []
    for key in ("content", "text", "commentary", "postText", "fullText", "body", "description"):
        val = item.get(key)
        if isinstance(val, str) and val.strip():
            candidates.append(val)
        elif isinstance(val, dict):
            nested = val.get("text") or val.get("content")
            if isinstance(nested, str) and nested.strip():
                candidates.append(nested)
    if not candidates:
        return ""
    # Pick the longest text representation so a truncated summary never wins over full content.
    return max(candidates, key=len)


def _extract_url_from_media_obj(obj: Any) -> tuple[str, str, str]:
    """Return (url, media_type, alt_text) from a media string or dict."""
    if isinstance(obj, str):
        u = obj.strip()
        return (u if u.startswith("http") else "", "image", "")
    if not isinstance(obj, dict):
        return "", "image", ""
    url = ""
    for k in ("url", "imageUrl", "image_url", "src", "mediaUrl", "originalUrl", "rootUrl", "thumbnailUrl"):
        v = obj.get(k)
        if isinstance(v, str) and v.strip().startswith("http"):
            url = v.strip()
            break
    if not url and isinstance(obj.get("artifacts"), list):
        # LinkedIn vectorImage shape
        root = str(obj.get("rootUrl") or "")
        arts = [a for a in obj["artifacts"] if isinstance(a, dict) and a.get("fileIdentifyingUrlPathSegment")]
        if root and arts:
            arts.sort(key=lambda a: int(a.get("width") or 0), reverse=True)
            url = root + str(arts[0]["fileIdentifyingUrlPathSegment"])
    mtype = str(obj.get("type") or obj.get("mediaType") or "image").strip().lower()
    if mtype in ("photo", "img", "picture"):
        mtype = "image"
    alt = str(obj.get("alt") or obj.get("altText") or obj.get("alt_text") or obj.get("title") or "").strip()
    return url, mtype, alt


def extract_all_media(item: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract ALL images, multi-image carousels, and document slides (deduped by URL, ordered)."""
    raw_sources: list[tuple[str, Any]] = [
        ("image", item.get("postImages")),
        ("image", item.get("images")),
        ("carousel_slide", item.get("carouselImages")),
        ("document", item.get("documentSlides")),
        ("image", item.get("media")),
        ("image", item.get("mediaItems")),
        ("image", item.get("attachments")),
    ]
    doc = item.get("document")
    if isinstance(doc, dict):
        raw_sources.append(("document", doc.get("slides") or doc.get("images") or doc.get("pages")))
        if doc.get("coverPages"):
            raw_sources.append(("document", doc.get("coverPages")))
    if item.get("image"):
        raw_sources.append(("image", [item.get("image")]))

    out: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    for default_type, container in raw_sources:
        if not container:
            continue
        entries = container if isinstance(container, list) else [container]
        for entry in entries:
            url, mtype, alt = _extract_url_from_media_obj(entry)
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            final_type = default_type if mtype == "image" and default_type != "image" else (mtype or default_type)
            rec: dict[str, Any] = {
                "index": len(out),
                "type": final_type,
                "url": url,
            }
            if alt:
                rec["alt_text"] = alt
            out.append(rec)
    return out


def _extract_post_id(item: dict[str, Any], expert_handle: str, text: str, posted_at: str) -> str:
    for key in ("urn", "activityUrn", "post_id", "postId", "id", "shareUrn", "entityId"):
        val = item.get(key)
        if val is not None and str(val).strip():
            return str(val).strip()
    url = str(item.get("linkedinUrl") or item.get("postUrl") or item.get("url") or "").strip()
    if url:
        m = re.search(r"activity[:\-](\d+)", url)
        if m:
            return f"urn:li:activity:{m.group(1)}"
        return url
    digest = hashlib.sha256(f"{expert_handle}|{posted_at}|{text[:200]}".encode("utf-8")).hexdigest()[:20]
    return f"li:{expert_handle}:{digest}"


def _int_stat(item: dict[str, Any], *keys: str) -> int:
    engagement = item.get("engagement") if isinstance(item.get("engagement"), dict) else {}
    stats = item.get("stats") if isinstance(item.get("stats"), dict) else {}
    for src in (item, engagement, stats):
        for k in keys:
            val = src.get(k)
            if val is not None and val != "":
                try:
                    return int(val)
                except (TypeError, ValueError):
                    pass
    return 0


def map_linkedin_post(item: dict[str, Any], expert: dict[str, Any]) -> dict[str, Any]:
    """Normalize a single Apify LinkedIn post item into our canonical linkedin_feed schema."""
    handle = normalize_expert_handle(expert.get("handle") or "")
    text = extract_full_post_text(item)
    media = extract_all_media(item)

    posted_dt = _parse_iso_dt(
        item.get("postedAt")
        or item.get("posted_at")
        or item.get("publishedAt")
        or item.get("createdAt")
        or item.get("time")
    )
    posted_at = posted_dt.isoformat() if posted_dt else ""
    posted_ts = int(posted_dt.timestamp()) if posted_dt else 0

    post_id = _extract_post_id(item, handle, text, posted_at)
    post_url = str(
        item.get("linkedinUrl")
        or item.get("postUrl")
        or item.get("url")
        or expert.get("profile_url")
        or f"https://www.linkedin.com/in/{handle}/"
    ).strip()

    author_obj = item.get("author") if isinstance(item.get("author"), dict) else {}
    author_name = str(
        author_obj.get("name")
        or item.get("authorName")
        or expert.get("display_name")
        or handle
    ).strip()

    is_repost = bool(item.get("isRepost") or item.get("reposted") or item.get("resharedPost"))
    repost_author = ""
    if isinstance(item.get("repostAuthor"), dict):
        repost_author = str(item["repostAuthor"].get("name") or "").strip()
    elif isinstance(item.get("repostAuthor"), str):
        repost_author = item["repostAuthor"].strip()

    return {
        "kind": "linkedin_post",
        "source": "linkedin",
        "post_id": post_id,
        "urn": post_id,
        "expert_handle": handle,
        "expert_slug": handle,
        "author_name": author_name,
        "post_url": post_url,
        "text": text,
        "raw_text": text,
        "clean_text": text,
        "posted_at": posted_at,
        "posted_ts": posted_ts,
        "is_repost": is_repost,
        "repost_author": repost_author,
        "likes": _int_stat(item, "likes", "numLikes", "totalReactionCount", "reactions"),
        "comments": _int_stat(item, "comments", "numComments", "commentsCount"),
        "reposts": _int_stat(item, "reposts", "shares", "numShares", "repostsCount"),
        "media": media,
        "media_count": len(media),
        "content_state": "complete" if (text.strip() or len(media) > 0) else "incomplete",
    }


def _default_apify_run_actor(
    actor_id: str,
    token: str,
    run_input: dict[str, Any],
    timeout: float = TIMEOUT_S,
) -> list[dict[str, Any]]:
    """Invoke Apify run-sync-get-dataset-items via stdlib urllib.request (token in header)."""
    url = f"{APIFY_API_BASE}/{urllib.parse.quote(actor_id, safe='~')}/run-sync-get-dataset-items?format=json&clean=true"
    body = json.dumps(run_input).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "TweetIntel-LinkedInCloudCollector/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            parsed = json.loads(raw) if raw.strip() else []
            if not isinstance(parsed, list):
                raise ApifyApiError(f"Apify actor {actor_id} returned non-list JSON payload.")
            return [x for x in parsed if isinstance(x, dict)]
    except urllib.error.HTTPError as exc:
        err_body = ""
        try:
            err_body = exc.read().decode("utf-8", errors="ignore")[:400]
        except Exception:
            pass
        lower_body = err_body.lower()
        if exc.code == 402 or "usage limit" in lower_body or "monthly" in lower_body and "limit" in lower_body:
            raise ApifyQuotaExceededError(
                f"Apify monthly free quota exceeded (HTTP {exc.code})."
            ) from exc
        raise ApifyApiError(f"Apify actor {actor_id} HTTP {exc.code}: {err_body[:200]}") from exc
    except urllib.error.URLError as exc:
        raise ApifyApiError(f"Apify network error for {actor_id}: {exc.reason}") from exc


def _build_actor_input(
    actor_id: str,
    expert: dict[str, Any],
    *,
    posted_limit_date: str | None,
    max_posts: int,
) -> dict[str, Any]:
    """Construct actor-specific input payload for harvestapi or apimaestro."""
    url = expert["profile_url"]
    if "apimaestro" in actor_id.lower():
        payload: dict[str, Any] = {
            "username": expert["handle"],
            "profileUrl": url,
            "limit": max_posts,
        }
        if posted_limit_date:
            payload["postedLimitDate"] = posted_limit_date
        return payload
    # Default: harvestapi~linkedin-profile-posts
    payload = {
        "targetUrls": [url],
        "maxPosts": max_posts,
        "includeReposts": True,
        "scrapeReactions": False,
        "scrapeComments": False,
    }
    if posted_limit_date:
        payload["postedLimitDate"] = posted_limit_date
    return payload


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


def _merge_record(old: dict[str, Any], new: dict[str, Any]) -> dict[str, Any]:
    merged = dict(old)
    merged.update(new)
    if len(str(old.get("text") or "").strip()) > len(str(new.get("text") or "").strip()):
        merged["text"] = old["text"]
        merged["raw_text"] = old.get("raw_text", old["text"])
        merged["clean_text"] = old.get("clean_text", old["text"])
    if len(old.get("media") or []) > len(new.get("media") or []):
        merged["media"] = old["media"]
        merged["media_count"] = len(old["media"])
    merged["content_state"] = "complete" if (str(merged.get("text") or "").strip() or len(merged.get("media") or []) > 0) else "incomplete"
    return merged


def collect_linkedin(
    watchlist_path: str | Path,
    output_path: str | Path,
    *,
    existing_path: str | Path | None = None,
    apify_token: str | None = None,
    primary_actor: str = PRIMARY_ACTOR,
    fallback_actor: str = FALLBACK_ACTOR,
    initial_max_posts: int = DEFAULT_INITIAL_MAX_POSTS,
    incremental_max_posts: int = DEFAULT_INCREMENTAL_MAX_POSTS,
    overlap_hours: int = DEFAULT_OVERLAP_HOURS,
    max_records: int = MAX_RECORDS,
    dry_run: bool = False,
    run_actor: Callable[[str, str, dict[str, Any]], list[dict[str, Any]]] = _default_apify_run_actor,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Poll Apify for enabled LinkedIn experts and write normalized linkedin_feed.json."""
    now = now or datetime.now(timezone.utc)
    now_iso = now.isoformat()
    out_p = Path(output_path)
    experts = load_linkedin_watchlist(watchlist_path)
    _prior_meta, existing_by_id = load_existing_linkedin_feed(existing_path or out_p)

    token = (apify_token if apify_token is not None else os.environ.get("APIFY_TOKEN", "")).strip()

    def _finalize(
        collector_status: str,
        records_map: dict[str, dict[str, Any]],
        *,
        actor_used: str = primary_actor,
        posts_fetched: int = 0,
        expert_stats: dict[str, Any] | None = None,
        errors: list[dict[str, Any]] | None = None,
        error: str | None = None,
    ) -> dict[str, Any]:
        ordered = sorted(
            records_map.values(),
            key=lambda r: (str(r.get("posted_at") or ""), str(r.get("post_id") or "")),
            reverse=True,
        )[:max_records]
        feed: dict[str, Any] = {
            "generated_at": now_iso,
            "collector_status": collector_status,
            "actor_used": actor_used,
            "experts_polled": len(experts),
            "posts_fetched": posts_fetched,
            "records_total": len(ordered),
            "expert_stats": expert_stats or {},
            "errors": errors or [],
            "error": error,
            "records": ordered,
        }
        if not dry_run:
            _atomic_write_json(out_p, feed)
        return feed

    if not token:
        return _finalize(
            "APIFY_TOKEN_MISSING",
            existing_by_id,
            error="APIFY_TOKEN is not configured. Add your free Apify Personal API Token in GitHub Secrets.",
        )

    if not experts:
        return _finalize(
            "empty_watchlist",
            existing_by_id,
            error="No enabled LinkedIn experts configured in linkedin_watchlist.json.",
        )

    merged = dict(existing_by_id)
    expert_stats: dict[str, Any] = {}
    errors: list[dict[str, Any]] = []
    posts_fetched = 0
    actors_used: set[str] = set()
    quota_exceeded = False
    wall_start = time.monotonic()
    max_wall_s = 660.0

    for expert in experts:
        if (time.monotonic() - wall_start) >= max_wall_s:
            errors.append({"handle": expert["handle"], "error": "wall_budget_exceeded"})
            break
        handle = expert["handle"]
        limit_date = compute_posted_limit_date(existing_by_id, handle, overlap_hours=overlap_hours)
        max_posts = incremental_max_posts if limit_date else initial_max_posts
        stats = {
            "handle": handle,
            "profile_url": expert["profile_url"],
            "posted_limit_date": limit_date,
            "max_posts": max_posts,
            "fetched": 0,
            "actor": primary_actor,
            "error": None,
        }

        items: list[dict[str, Any]] | None = None
        last_err: str | None = None
        actor_chain = [primary_actor] + ([fallback_actor] if fallback_actor and fallback_actor != primary_actor else [])

        for actor_id in actor_chain:
            run_input = _build_actor_input(
                actor_id, expert, posted_limit_date=limit_date, max_posts=max_posts
            )
            try:
                items = run_actor(actor_id, token, run_input)
                stats["actor"] = actor_id
                actors_used.add(actor_id)
                last_err = None
                break
            except ApifyQuotaExceededError as exc:
                quota_exceeded = True
                last_err = str(exc)
                stats["error"] = last_err
                errors.append({"handle": handle, "actor": actor_id, "error": last_err})
                break
            except Exception as exc:
                last_err = f"{type(exc).__name__}: {str(exc)[:250]}"
                continue

        if quota_exceeded:
            expert_stats[handle] = stats
            break

        if items is None:
            stats["error"] = last_err or "Unknown Apify error"
            errors.append({"handle": handle, "error": stats["error"]})
            expert_stats[handle] = stats
            continue

        for raw_item in items:
            rec = map_linkedin_post(raw_item, expert)
            pid = rec["post_id"]
            if pid in merged:
                merged[pid] = _merge_record(merged[pid], rec)
            else:
                merged[pid] = rec
            stats["fetched"] += 1
            posts_fetched += 1
        expert_stats[handle] = stats

    if quota_exceeded:
        status = "APIFY_QUOTA_EXCEEDED"
        top_err = "Apify free monthly quota exceeded; preserving existing LinkedIn records."
    elif errors and len(errors) < max(1, len(experts)):
        status = "degraded_partial"
        top_err = f"{len(errors)}/{len(experts)} LinkedIn experts failed during collection."
    elif errors:
        status = "degraded_all_failed"
        top_err = f"All {len(errors)} LinkedIn experts encountered errors during collection."
    else:
        status = "ok"
        top_err = None

    actor_summary = ",".join(sorted(actors_used)) if actors_used else primary_actor
    return _finalize(
        status,
        merged,
        actor_used=actor_summary,
        posts_fetched=posts_fetched,
        expert_stats=expert_stats,
        errors=errors,
        error=top_err,
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="D-129 Free 100% Cloud LinkedIn Experts Collector (Apify REST API, stdlib only)"
    )
    ap.add_argument("--watchlist", default=str(_REPO_ROOT / "config" / "linkedin_watchlist.json"))
    ap.add_argument("--output", default=str(_REPO_ROOT / "scratch" / "linkedin_feed.json"))
    ap.add_argument("--existing", default=None, help="Existing linkedin_feed.json for watermark & preservation")
    ap.add_argument("--primary-actor", default=PRIMARY_ACTOR)
    ap.add_argument("--fallback-actor", default=FALLBACK_ACTOR)
    ap.add_argument("--initial-max-posts", type=int, default=DEFAULT_INITIAL_MAX_POSTS)
    ap.add_argument("--incremental-max-posts", type=int, default=DEFAULT_INCREMENTAL_MAX_POSTS)
    ap.add_argument("--overlap-hours", type=int, default=DEFAULT_OVERLAP_HOURS)
    ap.add_argument("--max-records", type=int, default=MAX_RECORDS)
    ap.add_argument("--dry-run", action="store_true", help="Do not write output file")
    args = ap.parse_args(argv)

    feed = collect_linkedin(
        args.watchlist,
        args.output,
        existing_path=args.existing,
        primary_actor=args.primary_actor,
        fallback_actor=args.fallback_actor,
        initial_max_posts=args.initial_max_posts,
        incremental_max_posts=args.incremental_max_posts,
        overlap_hours=args.overlap_hours,
        max_records=args.max_records,
        dry_run=args.dry_run,
    )
    summary = {k: v for k, v in feed.items() if k != "records"}
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
