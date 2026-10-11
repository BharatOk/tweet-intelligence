"""YouTube Channel Resolver and Management for Tweet Intelligence.

Implements Gate 13 requirements:
- resolve_channel_input: URL validation, credentials rejection, handle/channel URL resolution
- Channel CRUD: add_channel (deduplication), list_channels, update_channel, soft_remove_channel (retains data)
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

try:
    from backend.tweet_intelligence import repository
except ImportError:
    from tweet_intelligence import repository


MAX_INPUT_LENGTH = 2048
ALLOWED_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com"}


def _parse_html_metadata(html: str) -> Dict[str, Optional[str]]:
    """Extract channel_id, display_name, handle from YouTube channel HTML."""
    channel_id: Optional[str] = None
    name: Optional[str] = None
    handle: Optional[str] = None

    # 1. Channel ID extraction
    # Patterns: itemprop="identifier" or itemprop="channelId" or canonical link or ytInitialData
    id_match = re.search(r'<meta\s+itemprop=["\']identifier["\']\s+content=["\'](UC[\w-]{22})["\']', html)
    if not id_match:
        id_match = re.search(r'<meta\s+itemprop=["\']channelId["\']\s+content=["\'](UC[\w-]{22})["\']', html)
    if not id_match:
        id_match = re.search(r'<meta\s+property=["\']og:url["\']\s+content=["\']https://(?:www\.)?youtube\.com/channel/(UC[\w-]{22})["\']', html)
    if not id_match:
        id_match = re.search(r'<link\s+rel=["\']canonical["\']\s+href=["\']https://(?:www\.)?youtube\.com/channel/(UC[\w-]{22})["\']', html)
    if not id_match:
        id_match = re.search(r'["\']channelId["\']:\s*["\'](UC[\w-]{22})["\']', html)
    if not id_match:
        id_match = re.search(r'["\']externalId["\']:\s*["\'](UC[\w-]{22})["\']', html)

    if id_match:
        channel_id = id_match.group(1)

    # 2. Display Name extraction
    title_match = re.search(r'<meta\s+property=["\']og:title["\']\s+content=["\']([^"\']+)["\']', html)
    if not title_match:
        title_match = re.search(r'<meta\s+name=["\']title["\']\s+content=["\']([^"\']+)["\']', html)
    if not title_match:
        title_match = re.search(r'<title>([^<]+)</title>', html)

    if title_match:
        raw_title = title_match.group(1).strip()
        # Clean up "- YouTube" suffix if present
        if raw_title.endswith(" - YouTube"):
            raw_title = raw_title[:-10].strip()
        name = raw_title

    # 3. Handle extraction
    handle_match = re.search(r'<meta\s+property=["\']og:url["\']\s+content=["\']https://(?:www\.)?youtube\.com/@([\w.-]+)["\']', html)
    if not handle_match:
        handle_match = re.search(r'["\']vanityChannelUrl["\']:\s*["\'](?:http://|https://)?(?:www\.)?youtube\.com/@([\w.-]+)["\']', html)
    if not handle_match:
        handle_match = re.search(r'["\']canonicalBaseUrl["\']:\s*["\']/@([\w.-]+)["\']', html)

    if handle_match:
        handle = f"@{handle_match.group(1)}"

    return {
        "channel_id": channel_id,
        "name": name,
        "handle": handle,
    }


def resolve_channel_input(
    input_str: str,
    html_fetcher: Optional[Callable[[str], str]] = None,
) -> Dict[str, Any]:
    """Validate and resolve channel input into canonical channel metadata.

    Accepts:
    - Bare `@handle` (e.g. `@mkbhd`)
    - HTTPS canonical channel URL (e.g. `https://www.youtube.com/@handle` or `https://www.youtube.com/channel/UC...`)

    Rejects:
    - Inputs exceeding 2048 chars or empty
    - URLs containing credentials (e.g. `https://user:pass@youtube.com`)
    - Video links (`youtube.com/watch?v=...`, `youtu.be/...`, `/shorts/...`) with "Paste a channel link, not a video link"
    - Non-HTTPS or non-YouTube domains

    Returns:
    {
        "channel_id": "UC...",
        "name": "Channel Name",
        "handle": "@handle",
        "canonical_url": "https://www.youtube.com/channel/UC...",
        "rss_url": "https://www.youtube.com/feeds/videos.xml?channel_id=UC..."
    }
    """
    if not input_str or not isinstance(input_str, str):
        raise ValueError("Channel input cannot be empty.")

    cleaned = input_str.strip()
    if not cleaned:
        raise ValueError("Channel input cannot be empty.")

    if len(cleaned) > MAX_INPUT_LENGTH:
        raise ValueError(f"Channel input exceeds maximum length of {MAX_INPUT_LENGTH} characters.")

    # Reject credentials early
    if re.search(r"https?://[^/\s@]+:[^/\s@]+@", cleaned):
        raise ValueError("URL must not contain credentials.")

    # Detect and reject video links
    video_patterns = [
        r"youtube\.com/watch\?",
        r"youtu\.be/",
        r"youtube\.com/shorts/",
        r"youtube\.com/live/",
        r"youtube\.com/embed/",
    ]
    for vp in video_patterns:
        if re.search(vp, cleaned, re.IGNORECASE):
            raise ValueError("Paste a channel link, not a video link")

    target_url: str
    target_handle: Optional[str] = None
    direct_channel_id: Optional[str] = None

    if cleaned.startswith("@"):
        # Bare handle format
        handle_name = cleaned[1:].strip()
        if not re.match(r"^[\w.-]+$", handle_name):
            raise ValueError(f"Invalid YouTube handle format: {cleaned}")
        target_handle = f"@{handle_name}"
        target_url = f"https://www.youtube.com/{target_handle}"
    elif cleaned.startswith("UC") and len(cleaned) == 24 and re.match(r"^UC[\w-]{22}$", cleaned):
        # Bare channel ID
        direct_channel_id = cleaned
        target_url = f"https://www.youtube.com/channel/{direct_channel_id}"
    else:
        # URL format
        parsed = urllib.parse.urlparse(cleaned)
        if parsed.scheme.lower() != "https":
            raise ValueError("Only HTTPS URLs are accepted.")

        if parsed.username or parsed.password:
            raise ValueError("URL must not contain credentials.")

        host = (parsed.netloc or "").lower().split(":")[0]
        if host not in ALLOWED_HOSTS:
            raise ValueError(f"Unsupported host '{host}'. Only youtube.com domains are accepted.")

        path = parsed.path.rstrip("/")
        # Check if path is channel ID
        channel_id_match = re.match(r"^/channel/(UC[\w-]{22})(?:/.*)?$", path)
        if channel_id_match:
            direct_channel_id = channel_id_match.group(1)
            target_url = f"https://www.youtube.com/channel/{direct_channel_id}"
        elif path.startswith("/@"):
            # Handle URL
            h_name = path[2:].split("/")[0]
            target_handle = f"@{h_name}"
            target_url = f"https://www.youtube.com/{target_handle}"
        elif path.startswith("/c/") or path.startswith("/user/"):
            target_url = f"https://www.youtube.com{path}"
        else:
            raise ValueError(f"Invalid YouTube channel URL path: {path}")

    # Fetch HTML metadata if fetcher or urlopen available
    html_content: Optional[str] = None
    if html_fetcher is not None:
        try:
            html_content = html_fetcher(target_url)
        except Exception as e:
            raise ValueError(f"Failed to fetch channel page: {e}")
    else:
        try:
            req = urllib.request.Request(
                target_url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                html_content = resp.read().decode("utf-8", errors="replace")
        except Exception:
            # Fallback if network fetch fails but we already have direct_channel_id
            html_content = None

    extracted_id: Optional[str] = direct_channel_id
    extracted_name: Optional[str] = None
    extracted_handle: Optional[str] = target_handle

    if html_content:
        meta = _parse_html_metadata(html_content)
        if meta.get("channel_id"):
            extracted_id = meta["channel_id"]
        if meta.get("name"):
            extracted_name = meta["name"]
        if meta.get("handle"):
            extracted_handle = meta["handle"]

    if not extracted_id:
        raise ValueError(f"Could not resolve canonical YouTube channel ID from '{cleaned}'.")

    canonical_name = extracted_name or extracted_handle or extracted_id
    canonical_handle = extracted_handle or target_handle
    rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={extracted_id}"
    canonical_url = f"https://www.youtube.com/channel/{extracted_id}"

    return {
        "channel_id": extracted_id,
        "name": canonical_name,
        "title": canonical_name,
        "handle": canonical_handle,
        "canonical_url": canonical_url,
        "rss_url": rss_url,
        "verified_at": datetime.now(timezone.utc).isoformat(),
    }


def add_channel(
    db: Any,
    channel_id: str,
    preferred_languages: Optional[List[str]] = None,
    name: Optional[str] = None,
    handle: Optional[str] = None,
    rss_url: Optional[str] = None,
    enabled: bool = True,
) -> Dict[str, Any]:
    """Add a YouTube channel to tracking with re-add deduplication (Gate 13).

    If channel already exists:
    - If disabled/paused, re-enables it and updates settings without duplicate key errors.
    - Preserves all historical videos and transcripts.
    If new:
    - Creates author record with platform='youtube'.
    - Upserts new channel record into youtube_channels table.
    """
    channel_id = channel_id.strip()
    if not channel_id:
        raise ValueError("Channel ID cannot be empty.")

    existing = repository.get_channel(db, channel_id)
    langs = preferred_languages or ["en"]

    if existing:
        # Re-add deduplication: update existing channel to active/enabled
        update_data = dict(existing)
        update_data["enabled"] = enabled
        update_data["status"] = ("partial" if existing.get("last_error") else "idle") if enabled else "paused"
        if preferred_languages is not None:
            update_data["preferred_languages"] = langs
        if name:
            update_data["name"] = name
        if handle:
            update_data["handle"] = handle
        if rss_url:
            update_data["rss_url"] = rss_url

        # Ensure author exists or is updated
        author_id = existing.get("author_id") or f"youtube:{channel_id}"
        repository.upsert_author(
            db,
            {
                "author_id": author_id,
                "platform": "youtube",
                "handle": update_data.get("handle"),
                "name": update_data.get("name"),
            },
        )
        return repository.upsert_channel(db, update_data)

    # New channel
    computed_rss = rss_url or f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    computed_name = name or handle or channel_id
    author_id = f"youtube:{channel_id}"

    repository.upsert_author(
        db,
        {
            "author_id": author_id,
            "platform": "youtube",
            "handle": handle,
            "name": computed_name,
        },
    )

    channel_data = {
        "channel_id": channel_id,
        "author_id": author_id,
        "handle": handle,
        "name": computed_name,
        "rss_url": computed_rss,
        "enabled": enabled,
        "preferred_languages": langs,
        "include_shorts": True,
        "include_live": True,
        "include_archived_live": True,
        "status": "idle" if enabled else "paused",
    }
    return repository.upsert_channel(db, channel_data)


def list_channels(
    db: Any,
    limit: int = 50,
    offset: int = 0,
    enabled_only: bool = False,
) -> List[Dict[str, Any]]:
    """List YouTube channels with limit and offset pagination."""
    if enabled_only:
        query = "SELECT * FROM youtube_channels WHERE enabled = TRUE ORDER BY name ASC LIMIT ? OFFSET ?"
    else:
        query = "SELECT * FROM youtube_channels ORDER BY name ASC LIMIT ? OFFSET ?"

    res = repository._execute(db, query, [limit, offset])
    cols = [col[0] for col in res.description]
    rows = res.fetchall()
    return [repository._row_to_dict(cols, r) for r in rows if r is not None]  # type: ignore


def update_channel(
    db: Any,
    channel_id: str,
    enabled: Optional[bool] = None,
    preferred_languages: Optional[List[str]] = None,
    status: Optional[str] = None,
    include_shorts: Optional[bool] = None,
    include_live: Optional[bool] = None,
    include_archived_live: Optional[bool] = None,
) -> Dict[str, Any]:
    """Update channel configuration and status."""
    existing = repository.get_channel(db, channel_id)
    if not existing:
        raise ValueError(f"Channel '{channel_id}' not found.")

    update_data = dict(existing)
    if enabled is not None:
        update_data["enabled"] = bool(enabled)
        if status is None:
            update_data["status"] = ("partial" if existing.get("last_error") else "idle") if enabled else "paused"
    if preferred_languages is not None:
        update_data["preferred_languages"] = preferred_languages
    if status is not None:
        update_data["status"] = status
    for field, value in [('include_shorts',include_shorts),('include_live',include_live),('include_archived_live',include_archived_live)]:
        if value is not None:
            update_data[field] = value

    return repository.upsert_channel(db, update_data)


def soft_remove_channel(db: Any, channel_id: str) -> Dict[str, Any]:
    """Soft remove channel by setting status='paused' and enabled=False.

    Gate 13 & Prohibition X-012: Does NOT delete videos, transcripts, or historical data!
    """
    existing = repository.get_channel(db, channel_id)
    if not existing:
        raise ValueError(f"Channel '{channel_id}' not found.")

    update_data = dict(existing)
    update_data["enabled"] = False
    update_data["status"] = "paused"

    # Save paused status, keeping all foreign key rows untouched
    return repository.upsert_channel(db, update_data)
