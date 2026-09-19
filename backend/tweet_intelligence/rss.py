"""YouTube Atom RSS Discovery for Tweet Intelligence.

Implements Gate 14 requirements:
- XML ElementTree parsing with Atom, yt, media namespaces
- Video extraction: video_id, channel_id, title, url, published_at, description
- Entry fault isolation (skips malformed entries without crashing feed)
- 7-day bootstrap for newly added channels
- Window gap detection against channel's last_checked_at
"""

from __future__ import annotations

import logging
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional, Set, Union

try:
    from backend.tweet_intelligence import repository
except ImportError:
    from tweet_intelligence import repository


logger = logging.getLogger(__name__)

ATOM_NS = "http://www.w3.org/2005/Atom"
YT_NS = "http://www.youtube.com/xml/schemas/2015"
MEDIA_NS = "http://search.yahoo.com/mrss/"

NAMESPACES = {
    "atom": ATOM_NS,
    "yt": YT_NS,
    "media": MEDIA_NS,
}


def _parse_iso_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    """Parse ISO 8601 string into UTC datetime."""
    if not dt_str:
        return None
    try:
        clean_str = dt_str.strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(clean_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _parse_entry(
    entry_elem: ET.Element,
    feed_channel_id: Optional[str],
) -> Optional[Dict[str, Any]]:
    """Extract video details from a single <entry> element with fault isolation."""
    # video_id
    video_id_elem = entry_elem.find("yt:videoId", NAMESPACES)
    video_id: Optional[str] = None
    if video_id_elem is not None and video_id_elem.text:
        video_id = video_id_elem.text.strip()
    else:
        # Fallback to <id> tag like yt:video:VIDEO_ID
        id_elem = entry_elem.find("atom:id", NAMESPACES)
        if id_elem is not None and id_elem.text:
            text = id_elem.text.strip()
            if text.startswith("yt:video:"):
                video_id = text[9:].strip()

    if not video_id:
        raise ValueError("Missing videoId in RSS entry.")

    # channel_id
    channel_id_elem = entry_elem.find("yt:channelId", NAMESPACES)
    channel_id: Optional[str] = None
    if channel_id_elem is not None and channel_id_elem.text:
        channel_id = channel_id_elem.text.strip()
    else:
        channel_id = feed_channel_id

    if not channel_id:
        raise ValueError(f"Missing channelId in RSS entry for video {video_id}.")

    # title
    title_elem = entry_elem.find("atom:title", NAMESPACES)
    title = title_elem.text.strip() if (title_elem is not None and title_elem.text) else ""
    if not title:
        media_title = entry_elem.find("media:group/media:title", NAMESPACES)
        if media_title is not None and media_title.text:
            title = media_title.text.strip()
    if not title:
        title = f"YouTube Video {video_id}"

    # url
    link_elem = entry_elem.find("atom:link[@rel='alternate']", NAMESPACES)
    if link_elem is not None and link_elem.get("href"):
        url = link_elem.get("href", "").strip()
    else:
        url = f"https://www.youtube.com/watch?v={video_id}"

    # published_at
    pub_elem = entry_elem.find("atom:published", NAMESPACES)
    published_at: Optional[datetime] = None
    if pub_elem is not None and pub_elem.text:
        published_at = _parse_iso_datetime(pub_elem.text)

    # description
    desc_elem = entry_elem.find("media:group/media:description", NAMESPACES)
    description = desc_elem.text.strip() if (desc_elem is not None and desc_elem.text) else None

    return {
        "video_id": video_id,
        "channel_id": channel_id,
        "title": title,
        "url": url,
        "published_at": published_at,
        "description": description,
    }


def parse_channel_rss(
    xml_content: Union[str, bytes],
    last_checked_at: Optional[datetime] = None,
    is_new_channel: bool = False,
    bootstrap_days: int = 7,
    known_video_ids: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """Parse Atom XML feed from YouTube channel.

    Features:
    - Namespace handling (atom, yt, media)
    - Isolates entry failures (skips invalid entries, does not fail whole feed)
    - 7-day bootstrap: filters to videos published within bootstrap_days if is_new_channel=True
    - Window gap detection: flags gap_detected if oldest feed video > last_checked_at with no overlapping video

    Returns:
    {
        "channel_id": "UC...",
        "title": "Channel Name",
        "entries": [...],
        "gap_detected": bool,
        "total_feed_entries": int,
        "retained_entries": int
    }
    """
    if isinstance(xml_content, str):
        xml_bytes = xml_content.encode("utf-8")
    else:
        xml_bytes = xml_content

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as e:
        raise ValueError(f"Malformed Atom XML: {e}")

    # Feed-level channel_id
    feed_channel_id: Optional[str] = None
    yt_chan = root.find("yt:channelId", NAMESPACES)
    if yt_chan is not None and yt_chan.text:
        feed_channel_id = yt_chan.text.strip()

    # Feed title
    feed_title = ""
    title_elem = root.find("atom:title", NAMESPACES)
    if title_elem is not None and title_elem.text:
        feed_title = title_elem.text.strip()

    parsed_entries: List[Dict[str, Any]] = []
    total_found = 0

    for entry_elem in root.findall("atom:entry", NAMESPACES):
        total_found += 1
        try:
            video_dict = _parse_entry(entry_elem, feed_channel_id)
            if video_dict:
                parsed_entries.append(video_dict)
        except Exception as err:
            # Isolate entry failure: skip malformed entry without aborting feed
            logger.warning(f"Skipping malformed feed entry: {err}")
            continue

    now_utc = datetime.now(timezone.utc)
    gap_detected = False

    # Window gap detection (Gate 14)
    # If channel was previously checked, check if the feed window has drifted past last_checked_at
    if last_checked_at is not None and parsed_entries:
        valid_pubs = [e["published_at"] for e in parsed_entries if e.get("published_at")]
        if valid_pubs:
            oldest_pub = min(valid_pubs)
            has_overlap = any(
                (e.get("published_at") and e["published_at"] <= last_checked_at)
                or (known_video_ids and e["video_id"] in known_video_ids)
                for e in parsed_entries
            )
            if oldest_pub > last_checked_at and not has_overlap:
                gap_detected = True

    # 7-day bootstrap filter for newly added channels (Gate 14)
    if is_new_channel:
        cutoff_date = now_utc - timedelta(days=bootstrap_days)
        filtered = [
            e for e in parsed_entries
            if e.get("published_at") is None or e["published_at"] >= cutoff_date
        ]
        retained_entries = filtered
    else:
        retained_entries = parsed_entries

    return {
        "channel_id": feed_channel_id,
        "title": feed_title,
        "entries": retained_entries,
        "gap_detected": gap_detected,
        "total_feed_entries": total_found,
        "retained_entries": len(retained_entries),
    }


def parse_channel_videos_html(
    channel: Dict[str, Any],
    known_video_ids: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """Fallback when YouTube RSS feed returns 404: parses recent videos from channel page."""
    handle = channel.get("handle")
    channel_id = channel.get("channel_id")
    if handle:
        url = f"https://www.youtube.com/{handle}/videos"
    elif channel_id:
        url = f"https://www.youtube.com/channel/{channel_id}/videos"
    else:
        return {"entries": [], "gap_detected": False}

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"},
    )
    entries = []
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="replace")

        # Extract video IDs from HTML
        found_ids = []
        for vid in re.findall(r'\"videoId\":\s*\"([a-zA-Z0-9_-]{11})\"', html):
            if vid not in found_ids:
                found_ids.append(vid)

        known = known_video_ids or set()
        for vid in found_ids[:15]:
            if vid not in known:
                entries.append({
                    "video_id": vid,
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "title": f"Video {vid}",
                    "published_at": datetime.now(timezone.utc),
                })
    except Exception:
        pass

    return {
        "entries": entries,
        "gap_detected": False,
    }


def sync_channel_feed(
    db: Any,
    channel_id: str,
    xml_content: Optional[Union[str, bytes]] = None,
    http_fetcher: Optional[Callable[[str], Union[str, bytes]]] = None,
    bootstrap_days: int = 7,
) -> Dict[str, Any]:
    """Fetch and sync YouTube channel RSS feed into DuckDB.

    - Retrieves channel from DB to check last_checked_at and enabled status.
    - Parses Atom XML feed with gap detection and bootstrap filtering.
    - Upserts new video entries into 'videos' table with transcript_status='pending'.
    - Updates channel record with last_checked_at and last_full_success_at.
    """
    channel = repository.get_channel(db, channel_id)
    if not channel:
        raise ValueError(f"Channel '{channel_id}' not found in database.")

    rss_url = channel.get("rss_url") or f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    last_checked_at = channel.get("last_checked_at")
    is_new = last_checked_at is None

    # Known video IDs for overlap detection
    res = repository._execute(db, "SELECT video_id FROM videos WHERE channel_id = ?", [channel_id])
    known_ids: Set[str] = {row[0] for row in res.fetchall() if row and row[0]}

    # Get XML content
    feed_xml: Optional[Union[str, bytes]] = None
    if xml_content is not None:
        feed_xml = xml_content
    elif http_fetcher is not None:
        try:
            feed_xml = http_fetcher(rss_url)
        except Exception:
            feed_xml = None
    else:
        try:
            req = urllib.request.Request(
                rss_url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TweetIntelligenceRSS/1.0"},
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                feed_xml = resp.read()
        except Exception:
            feed_xml = None

    if feed_xml is not None:
        parsed = parse_channel_rss(
            feed_xml,
            last_checked_at=last_checked_at,
            is_new_channel=is_new,
            bootstrap_days=bootstrap_days,
            known_video_ids=known_ids,
        )
    else:
        # Fallback to direct HTML scrape of channel videos page when RSS returns 404 or fails
        parsed = parse_channel_videos_html(
            channel,
            known_video_ids=known_ids,
        )

    now = datetime.now(timezone.utc)
    upserted_videos: List[Dict[str, Any]] = []

    for item in parsed["entries"]:
        vid_id = item["video_id"]
        v_data = {
            "video_id": vid_id,
            "channel_id": channel_id,
            "url": item["url"],
            "title": item["title"],
            "description": item.get("description"),
            "published_at": item.get("published_at"),
            "discovered_at": now,
            "transcript_status": "pending",
        }
        upserted = repository.upsert_video(db, v_data)
        upserted_videos.append(upserted)

    # Update channel timestamps
    channel_update = dict(channel)
    channel_update["last_checked_at"] = now
    channel_update["last_full_success_at"] = now
    channel_update["last_error"] = None
    repository.upsert_channel(db, channel_update)

    return {
        "channel_id": channel_id,
        "gap_detected": parsed["gap_detected"],
        "videos_found": len(parsed["entries"]),
        "videos": upserted_videos,
    }
