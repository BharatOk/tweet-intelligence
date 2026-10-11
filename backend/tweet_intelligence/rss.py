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
import json
import re
import urllib.error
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
    max_videos: int = 50,
) -> Dict[str, Any]:
    """Read verified channel-grid cards when its RSS endpoint returns 404.

    Relative publication labels do not establish an exact date; retain NULL.
    Unknown layouts fail explicitly rather than recording an empty success.
    """
    handle = channel.get("handle")
    channel_id = channel.get("channel_id")
    if handle:
        url = f"https://www.youtube.com/{handle}/videos"
    elif channel_id:
        url = f"https://www.youtube.com/channel/{channel_id}/videos"
    else:
        raise ValueError("Channel has no handle or canonical ID for discovery.")

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        html = resp.read().decode("utf-8", errors="replace")
    match = re.search(r'(?:var\s+)?ytInitialData\s*=\s*', html)
    if not match:
        raise ValueError("Channel page has no discovery data.")
    data = json.JSONDecoder().raw_decode(html[match.end():])[0]
    source_id = data.get("metadata", {}).get("channelMetadataRenderer", {}).get("externalId")
    if source_id != channel_id:
        raise ValueError("Channel discovery identity mismatch.")
    tabs = data.get("contents", {}).get("twoColumnBrowseResultsRenderer", {}).get("tabs", [])
    selected = next((t["tabRenderer"] for t in tabs if t.get("tabRenderer", {}).get("selected")), {})
    grid = selected.get("content", {}).get("richGridRenderer")
    if not isinstance(grid, dict) or not isinstance(grid.get("contents"), list):
        raise ValueError("Channel video grid is unavailable or unrecognized.")
    entries = []
    seen = set()
    tokens = set()
    previous_page_count = 0
    items = list(grid["contents"])
    for item in items:
        if "continuationItemRenderer" in item:
            token = item["continuationItemRenderer"].get("continuationEndpoint", {}).get("continuationCommand", {}).get("token")
            if not token or token in tokens or len(entries) <= previous_page_count:
                raise ValueError("Channel discovery continuation made no progress.")
            previous_page_count = len(entries)
            tokens.add(token)
            context = None
            for config_match in re.finditer(r'ytcfg\.set\(\s*', html):
                try:
                    config = json.JSONDecoder().raw_decode(html[config_match.end():])[0]
                except json.JSONDecodeError:
                    continue  # JS variable/function arguments are not literal config data.
                if isinstance(config, dict) and "INNERTUBE_CONTEXT" in config:
                    context = config["INNERTUBE_CONTEXT"]
                    break
            if not context:
                raise ValueError("Channel discovery continuation context unavailable.")
            request = urllib.request.Request(
                "https://www.youtube.com/youtubei/v1/browse",
                data=json.dumps({"context": context, "continuation": token}).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
            )
            with urllib.request.urlopen(request, timeout=15) as response:
                page = json.load(response)
            following = [card for action in page.get("onResponseReceivedActions", [])
                         for card in action.get("appendContinuationItemsAction", {}).get("continuationItems", [])]
            if not following:
                raise ValueError("Channel discovery continuation response unavailable.")
            items.extend(following)
            continue
        content = item.get("richItemRenderer", {}).get("content", {})
        if "videoRenderer" in content:
            card = content["videoRenderer"]
            vid = card.get("videoId")
            title_data = card.get("title", {})
            title = title_data.get("simpleText") or ''.join(r.get("text", '') for r in title_data.get("runs", []))
        elif "lockupViewModel" in content:
            card = content["lockupViewModel"]
            if card.get("contentType") != "LOCKUP_CONTENT_TYPE_VIDEO":
                continue
            vid = card.get("contentId")
            title = card.get("metadata", {}).get("lockupMetadataViewModel", {}).get("title", {}).get("content")
        else:
            continue
        if not isinstance(vid, str) or not re.fullmatch(r'[a-zA-Z0-9_-]{11}', vid) or not title:
            raise ValueError("Channel video card has incomplete identity/title.")
        if vid not in seen:
            seen.add(vid)
            entries.append({"video_id": vid, "url": f"https://www.youtube.com/watch?v={vid}",
                            "title": title, "published_at": None})
            if len(entries) >= max_videos:
                break
    if grid["contents"] and not entries:
        raise ValueError("Channel grid contains no recognized video cards.")

    return {
        "entries": entries,
        "gap_detected": False,
    }


def video_publication_date(video_id: str, channel_id: str) -> datetime:
    """Use the watch page's source date, never its relative channel-card label."""
    request = urllib.request.Request(f"https://www.youtube.com/watch?v={video_id}",
                                     headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=15) as response:
        html = response.read().decode("utf-8", errors="replace")
    match = re.search(r'(?:var\s+)?ytInitialPlayerResponse\s*=\s*', html)
    if not match:
        raise ValueError(f"Publication date unavailable for {video_id}.")
    player = json.JSONDecoder().raw_decode(html[match.end():])[0]
    details = player.get("videoDetails", {})
    if details.get("videoId") != video_id or details.get("channelId") != channel_id:
        raise ValueError(f"Publication-date source identity mismatch for {video_id}.")
    date = _parse_iso_datetime(player.get("microformat", {}).get("playerMicroformatRenderer", {}).get("publishDate"))
    if date is None:
        raise ValueError(f"Publication date unavailable for {video_id}.")
    return date


def sync_channel_feed(
    db: Any,
    channel_id: str,
    xml_content: Optional[Union[str, bytes]] = None,
    http_fetcher: Optional[Callable[[str], Union[str, bytes]]] = None,
    bootstrap_days: int = 7,
    max_videos: int = 50,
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

    # Only an actual RSS404 permits channel-page discovery.
    try:
        feed_xml = xml_content
        if feed_xml is None:
            try:
                if http_fetcher is not None:
                    feed_xml = http_fetcher(rss_url)
                else:
                    req = urllib.request.Request(
                        rss_url,
                        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TweetIntelligenceRSS/1.0"},
                    )
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        feed_xml = resp.read()
                if feed_xml is None:
                    raise ValueError("RSS request returned no content.")
            except urllib.error.HTTPError as exc:
                if exc.code != 404:
                    raise
        if feed_xml is not None:
            parsed = parse_channel_rss(
                feed_xml, last_checked_at=last_checked_at, is_new_channel=is_new,
                bootstrap_days=bootstrap_days, known_video_ids=known_ids,
            )
            if parsed["channel_id"] != channel_id:
                raise ValueError("RSS channel discovery identity mismatch.")
        else:
            parsed = parse_channel_videos_html(channel, known_video_ids=known_ids, max_videos=max_videos)
            if is_new:
                cutoff = datetime.now(timezone.utc) - timedelta(days=bootstrap_days)
                for item in parsed["entries"]:
                    item["published_at"] = video_publication_date(item["video_id"], channel_id)
                parsed["entries"] = [item for item in parsed["entries"] if item["published_at"] >= cutoff]
    except Exception as exc:
        repository._execute(
            db, "UPDATE youtube_channels SET last_attempt_at = ?, last_error = ? WHERE channel_id = ?",
            [datetime.now(timezone.utc), str(exc), channel_id],
        )
        raise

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
    repository._execute(db, "UPDATE youtube_channels SET last_error = NULL WHERE channel_id = ?", [channel_id])

    return {
        "channel_id": channel_id,
        "gap_detected": parsed["gap_detected"],
        "videos_found": len(parsed["entries"]),
        "videos": upserted_videos,
    }
