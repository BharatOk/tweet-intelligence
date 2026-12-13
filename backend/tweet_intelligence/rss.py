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
import time
import urllib.error
import urllib.request
import urllib.parse
import requests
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


_TRANSIENT_BACKOFF_SECONDS = (0.5, 1.5)


def fetch_channel_feed(channel: Dict[str, Any]) -> tuple[Optional[bytes], Dict[str, Any], int]:
    """Fetch the canonical feed with transient DNS/network retry and bounded exact-host redirects."""
    url = 'https://www.youtube.com/feeds/videos.xml?' + urllib.parse.urlencode({'channel_id':channel['channel_id']})
    headers = {'User-Agent':'TweetIntelligenceRSS/1.0'}
    for field, header in [('rss_etag','If-None-Match'),('rss_last_modified','If-Modified-Since')]:
        if channel.get(field) and not channel.get('last_error'):
            headers[header] = channel[field]
    for attempt in range(4):
        response = None
        last_exc = None
        for retry_idx in range(len(_TRANSIENT_BACKOFF_SECONDS) + 1):
            try:
                response = requests.get(url, headers=headers, timeout=(5,20), allow_redirects=False)
                break
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as exc:
                last_exc = exc
                if retry_idx < len(_TRANSIENT_BACKOFF_SECONDS):
                    delay = _TRANSIENT_BACKOFF_SECONDS[retry_idx]
                    if delay > 0:
                        time.sleep(delay)
                    continue
                raise
        if response is None:
            raise last_exc or RuntimeError('RSS feed request failed')
        try:
            if response.status_code in (301,302,303,307,308):
                target = urllib.parse.urljoin(url,response.headers.get('Location',''))
                parsed = urllib.parse.urlparse(target)
                if attempt == 3 or parsed.scheme != 'https' or parsed.hostname != 'www.youtube.com' or parsed.port not in (None,443) or parsed.username or parsed.password:
                    raise ValueError('RSS redirect is outside the canonical HTTPS host or exceeds three redirects.')
                if not response.headers.get('Location'):
                    raise ValueError('RSS redirect has no destination.')
                url = target
                continue
            validators = {field:response.headers.get(header) for field,header in
                          [('rss_etag','ETag'),('rss_last_modified','Last-Modified')]}
            if response.status_code == 404:
                return None, {}, 404
            if response.status_code == 304:
                return None, validators, response.status_code
            response.raise_for_status()
            return response.content, validators, response.status_code
        finally:
            response.close()
    raise ValueError('RSS redirect limit exceeded.')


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
    if feed_channel_id and channel_id != feed_channel_id:
        raise ValueError(f"RSS entry {video_id} belongs to another channel.")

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

    # Current public feeds shorten the feed-level ID, while canonical links and
    # entry IDs retain UC. Require agreement rather than guessing a prefix.
    alternate = root.find("atom:link[@rel='alternate']", NAMESPACES)
    canonical_url = alternate.get("href", "") if alternate is not None else ""
    canonical = re.fullmatch(r"https://www\.youtube\.com/channel/(UC[a-zA-Z0-9_-]{22})", canonical_url)
    if (canonical and root.findtext("atom:author/atom:uri", namespaces=NAMESPACES) == canonical_url
            and feed_channel_id == canonical[1][2:]
            and root.findtext("atom:id", namespaces=NAMESPACES) == f"yt:channel:{feed_channel_id}"):
        feed_channel_id = canonical[1]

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
    surface: str = "videos",
) -> Dict[str, Any]:
    """Read verified channel-grid cards when its RSS endpoint returns 404.

    Relative publication labels do not establish an exact date; retain NULL.
    Unknown layouts fail explicitly rather than recording an empty success.
    """
    handle = channel.get("handle")
    channel_id = channel.get("channel_id")
    if handle:
        url = f"https://www.youtube.com/{handle}/{surface}"
    elif channel_id:
        url = f"https://www.youtube.com/channel/{channel_id}/{surface}"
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
    # Absent Shorts/Live surfaces redirect to Home; that is a verified absence,
    # never permission to scrape unrelated Home recommendations.
    selected_url = selected.get("endpoint", {}).get("commandMetadata", {}).get("webCommandMetadata", {}).get("url", "")
    if surface != 'videos' and selected_url and not selected_url.rstrip('/').endswith('/'+surface):
        return {"entries":[], "gap_detected":False}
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
        elif "shortsLockupViewModel" in content:
            card = content["shortsLockupViewModel"]
            vid = card.get("onTap", {}).get("innertubeCommand", {}).get("reelWatchEndpoint", {}).get("videoId")
            title = card.get("overlayMetadata", {}).get("primaryText", {}).get("content")
        elif "reelItemRenderer" in content:
            card = content["reelItemRenderer"]
            vid = card.get("videoId")
            title_data = card.get("headline", {})
            title = title_data.get("simpleText") or ''.join(r.get("text", '') for r in title_data.get("runs", []))
        else:
            continue
        if not isinstance(vid, str) or not re.fullmatch(r'[a-zA-Z0-9_-]{11}', vid) or not title:
            raise ValueError("Channel video card has incomplete identity/title.")
        if vid not in seen:
            seen.add(vid)
            kind = 'short' if surface == 'shorts' else ('regular' if selected_url.rstrip('/').endswith('/videos') else None)
            if surface == 'streams':
                # Both legacy and current grids expose broadcast state badges.
                badge_text = json.dumps(card.get('badges', [])) + json.dumps(card.get('thumbnailOverlays', [])) + json.dumps(card.get('contentImage', {}).get('thumbnailViewModel', {}).get('overlays', [])[:1])
                kind = 'live_pending' if card.get('upcomingEventData') or any(label in badge_text.upper() for label in ('BADGE_STYLE_TYPE_LIVE_NOW', 'BADGE_STYLE_LIVE', '"LIVE"', '"UPCOMING"')) else ('archived_live' if re.search(r'\d+:\d{2}', badge_text) else None)
            entries.append({"video_id": vid, "url": f"https://www.youtube.com/watch?v={vid}",
                            "title": title, "published_at": None, "content_kind":kind})
            if len(entries) >= max_videos:
                break
    if grid["contents"] and not entries:
        raise ValueError("Channel grid contains no recognized video cards.")

    return {
        "entries": entries,
        "gap_detected": False,
    }


def fetch_video_content_kind(video_id: str, timeout: int = 15) -> Optional[str]:
    """Classify a YouTube video kind from its watch page.

    Returns one of: short, live_pending, archived_live, regular, or None when
    classification cannot be verified. This is conservative: unknown stays
    unknown rather than guessing, so policy gates remain enforceable.
    """
    if not isinstance(video_id, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{11}", video_id):
        return None
    request = urllib.request.Request(
        f"https://www.youtube.com/watch?v={video_id}",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            html = response.read().decode("utf-8", errors="replace")
    except Exception:
        return None

    canonical = None
    match = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    if match:
        canonical = match.group(1)
    if canonical and f"/shorts/{video_id}" in canonical:
        return "short"
    og = re.search(r'<meta property="og:url" content="([^"]+)"', html)
    if og and f"/shorts/{video_id}" in og.group(1):
        return "short"

    player_match = re.search(r'(?:var\s+)?ytInitialPlayerResponse\s*=\s*', html)
    if not player_match:
        return None
    try:
        player = json.JSONDecoder().raw_decode(html[player_match.end():])[0]
    except Exception:
        return None
    details = player.get("videoDetails", {}) if isinstance(player, dict) else {}
    micro = player.get("microformat", {}).get("playerMicroformatRenderer", {}) if isinstance(player, dict) else {}
    is_live_now = bool(details.get("isLive"))
    is_live_content = bool(details.get("isLiveContent"))
    live_broadcast = micro.get("liveBroadcastDetails") if isinstance(micro, dict) else None
    if is_live_now:
        return "live_pending"
    if isinstance(live_broadcast, dict) and not live_broadcast.get("endTimestamp"):
        # Upcoming/live broadcast without end timestamp is not a replay.
        return "live_pending"
    if is_live_content:
        return "archived_live"
    return "regular"


def discover_channel_surfaces(channel: Dict[str, Any], known_video_ids: Set[str], max_videos: int) -> Dict[str, Any]:
    """Merge bounded grids without letting regular videos starve other kinds."""
    surfaces = ['videos']
    if channel.get('include_shorts', True):
        surfaces.append('shorts')
    if channel.get('include_live', True) and channel.get('include_archived_live', True):
        surfaces.append('streams')
    pages, warnings = [], []
    for surface in surfaces:
        try:
            pages.append(parse_channel_videos_html(channel, known_video_ids, max_videos, surface=surface)['entries'])
        except (OSError, ValueError) as exc:
            warnings.append(f'{surface} discovery: {exc}')
    if not pages:
        raise ValueError('; '.join(warnings))
    kinds = {item['video_id']:item.get('content_kind') for page in pages for item in page if item.get('content_kind')}
    entries, seen = [], set()
    for index in range(max((len(page) for page in pages), default=0)):
        for page in pages:
            if index < len(page) and page[index]['video_id'] not in seen:
                item = dict(page[index])
                item['content_kind'] = kinds.get(item['video_id'], item.get('content_kind'))
                entries.append(item);seen.add(item['video_id'])
                if len(entries) == max_videos:
                    return {'entries':entries, 'gap_detected':False, 'warnings':warnings}
    return {'entries':entries, 'gap_detected':False, 'warnings':warnings}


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
    policy: Optional[Dict[str, Any]] = None,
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

    stored_channel = dict(channel)
    channel = dict(channel)
    for key in ('include_shorts', 'include_live', 'include_archived_live'):
        channel[key] = bool(channel.get(key, True) and (policy or {}).get(key, True))
    rss_url = channel.get("rss_url") or f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    last_checked_at = channel.get("last_checked_at")
    is_new = last_checked_at is None

    # Known video IDs for overlap detection
    res = repository._execute(db, "SELECT video_id FROM videos WHERE channel_id = ?", [channel_id])
    known_ids: Set[str] = {row[0] for row in res.fetchall() if row and row[0]}

    # A 404 or mismatched feed may use independently verified channel grids.
    try:
        feed_xml = xml_content
        validators = {}
        if feed_xml is None:
            try:
                if http_fetcher is not None:
                    feed_xml = http_fetcher(rss_url)
                else:
                    feed_xml, validators, response_status = fetch_channel_feed(stored_channel)
                    if response_status == 304:
                        repository.upsert_channel(db,dict(stored_channel,**validators,last_checked_at=datetime.now(timezone.utc)))
                        repository._execute(db,'UPDATE youtube_channels SET last_error=NULL WHERE channel_id=?',[channel_id])
                        return {'channel_id':channel_id,'gap_detected':False,'videos_found':0,'videos':[],'not_modified':True}
                if feed_xml is None and (http_fetcher is not None):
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
                # Discard the entire mismatched feed. A separately verified
                # canonical grid can still establish this channel's source.
                logger.warning('Discarding RSS identity mismatch: expected=%s observed=%s', channel_id, parsed['channel_id'])
                validators = {}  # Never cache validators from another channel's feed.
                parsed = discover_channel_surfaces(channel, known_ids, max_videos)
            elif xml_content is None and http_fetcher is None and parsed['entries']:
                all_kinds = dict(channel, include_shorts=True, include_live=True, include_archived_live=True)
                try:
                    grid = discover_channel_surfaces(all_kinds, known_ids, max_videos)
                except (OSError, ValueError) as exc:
                    # The independently verified feed remains usable metadata.
                    grid = {'entries':[], 'warnings':[f'Classification unavailable: {exc}']}
                parsed['warnings'] = list(grid.get('warnings', []))
                source_entries = {item['video_id']:item for item in grid['entries']}
                for item in parsed['entries']:
                    item['content_kind'] = source_entries.get(item['video_id'], {}).get('content_kind')
                    if not item['content_kind'] and not (repository.get_video(db, item['video_id']) or {}).get('content_kind'):
                        # Feed entries are regular videos by definition (Shorts/Live
                        # never appear in videos.xml feeds). If the grid cannot
                        # classify these, they must not be stranded as kind-NULL
                        # ("video type unverified"). Classify as regular.
                        item['content_kind'] = 'regular'
                seen = {item['video_id'] for item in parsed['entries']}
                parsed['entries'].extend(item for item in grid['entries'] if item['video_id'] not in seen)
                parsed['entries'] = [item for item in parsed['entries'] if not (
                    item.get('content_kind') == 'short' and not channel['include_shorts']
                    or item.get('content_kind') in ('archived_live', 'live_pending') and not (channel['include_live'] and channel['include_archived_live'])
                )][:max_videos]
        else:
            parsed = discover_channel_surfaces(channel, known_ids, max_videos)
        if is_new:
            cutoff = datetime.now(timezone.utc) - timedelta(days=bootstrap_days)
            eligible = []
            for item in parsed['entries']:
                if item.get('published_at') is None:
                    try:
                        item['published_at'] = video_publication_date(item['video_id'], channel_id)
                    except (OSError, ValueError) as exc:
                        parsed.setdefault('warnings', []).append(f"Bootstrap date unverified for {item['video_id']}: {exc}")
                        continue  # Do not invent recency or discard independently dated items.
                if item['published_at'] >= cutoff:
                    eligible.append(item)
            parsed['entries'] = eligible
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
        if item.get("published_at") is None and item.get("content_kind") == "regular":
            # YouTube dropped feed-level publication dates; take the authoritative
            # watch-page source date (same as the bootstrap path).
            try:
                item["published_at"] = video_publication_date(vid_id, channel_id)
            except (OSError, ValueError):
                parsed.setdefault("warnings", []).append(f"Bootstrap date unverified for {vid_id}")
        v_data = {
            "video_id": vid_id,
            "channel_id": channel_id,
            "url": item["url"],
            "title": item["title"],
            "description": item.get("description"),
            "content_kind": item.get("content_kind"),
            "published_at": item.get("published_at"),
            "discovered_at": now,
            "transcript_status": "pending",
        }
        upserted = repository.upsert_video(db, v_data)
        upserted_videos.append(upserted)

    # Update channel timestamps
    channel_update = dict(stored_channel, **validators)
    channel_update["last_checked_at"] = now
    warnings = parsed.get('warnings', [])
    channel_update["last_error"] = 'DISCOVERY_PARTIAL: ' + '; '.join(warnings) if warnings else None
    repository.upsert_channel(db, channel_update)
    repository._execute(db, "UPDATE youtube_channels SET last_error = ? WHERE channel_id = ?", [channel_update['last_error'], channel_id])

    return {
        "channel_id": channel_id,
        "gap_detected": parsed["gap_detected"],
        "videos_found": len(parsed["entries"]),
        "videos": upserted_videos,
        "warnings": warnings,
    }
