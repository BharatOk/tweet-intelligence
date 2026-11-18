"""The daily brief: the morning-newspaper pass over the niche.

Bharat's product definition, in his words: "the morning-newspaper pass over my
niche without me scrolling anything." This module is the whole of that pass.

Two halves, deliberately separated:

1. `gather()` is deterministic. It selects what actually arrived in the window
   from the archive and always succeeds, even with no LLM, no embeddings and a
   half-built index. It never invents, never summarises and never hides a gap.
2. `compose()` may use the configured LLM to turn that material into prose. Every
   citation it emits is checked against the material it was given, so the model
   cannot manufacture a source.

Read-only. Nothing here writes to the archive.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

BRIEF_LAYER = "daily_brief"
MAX_HOURS = 24 * 14
DEFAULT_HOURS = 24
ITEM_LIMIT = 40
QUICK_LIMIT = 8
# Long posts and articles are the brief's body; shorter posts get the short column.
MIN_TWEET_CHARS = 240
# A front page, not a feed: the caps are the editorial decision.
SECTION_CAPS = {"articles": 6, "posts": 8, "quick": 8, "threads": 6, "videos": 3}

# What his niche actually talks about. Scoring, never a whitelist: an off-topic
# post can still make the paper, it just has to earn the line.
NICHE_TERMS = (
    "cold email", "cold outreach", "outbound", "lead gen", "leadgen", "lead generation",
    "prospecting", "pipeline", "deliverability", "inbox", "sender", "domain", "warmup",
    "appointment setting", "booked call", "book calls", "reply rate", "positive repl",
    "sequence", "campaign", "copywriting", "offer", "icp", "list building", "clay",
    "instantly", "smartlead", "lemlist", "apollo", "gtm", "sdr", "bdr", "agency",
    "client", "retainer", "churn", "personalization", "follow-up", "subject line",
)
# Noise that never earns a line on a front page. It is scored down, not censored,
# so a genuinely load-bearing post that happens to say "followers" still ships.
NOISE_TERMS = (
    "follow me", "follow back", "like and retweet", "giveaway", "congrats", "lol",
    "haha", "gm ", "good morning", "year_progress", "link in bio", "ticket price",
    "go to:", "dm me", "subscribe",
)
# A thread's closing call-to-action is not what the thread lands on.
CTA_TERMS = ("follow me", "follow @", "drop me a follow", "link in bio", "dm me",
             "subscribe", "sign up", "go to:", "http", "want us to", "book a call",
             "join my", "join us", "register", "limited spots")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _day(value: Any) -> str:
    return value.strftime("%Y-%m-%d") if isinstance(value, datetime) else "unknown date"


def _clip(text: Optional[str], n: int) -> str:
    """Clip on a sentence or word boundary - never mid-word on his front page."""
    flat = " ".join((text or "").split())
    if len(flat) <= n:
        return flat
    window = flat[:n]
    cut = max(window.rfind(". "), window.rfind("? "), window.rfind("! "))
    if cut >= int(n * 0.5):
        return window[: cut + 1]
    cut = window.rfind(" ")
    if cut <= 0:
        return window.rstrip() + "\u2026"
    return window[:cut].rstrip(" ,;:-") + "\u2026"


def _norm(text: Optional[str]) -> str:
    return re.sub(r"[^a-z0-9 ]+", "", " ".join((text or "").lower().split()))


def _score(kind: str, text: str, age_hours: float, author_key: str, author_counts: Dict[str, int]) -> float:
    """Deterministic importance, in his terms: does this change what he'd do today?

    Recency and depth matter, but the niche does the ranking work. Nothing here
    needs an LLM, a vector or a network call, so the plain edition ranks exactly
    like the written one.
    """
    base = {"articles": 30.0, "posts": 20.0, "threads": 24.0, "videos": 18.0, "quick": 6.0}.get(kind, 10.0)
    low = " " + text.lower() + " "
    niche = sum(1 for term in NICHE_TERMS if term in low)
    noise = sum(1 for term in NOISE_TERMS if term in low)
    depth = min(10.0, len(text) / 600.0)
    fresh = max(0.0, 12.0 - age_hours / 2.0)
    # An author who posted eight times this morning is not eight times as important.
    repetition = max(0.0, (author_counts.get(author_key, 1) - 1) * 1.5)
    return base + 8.0 * min(niche, 3) + depth + fresh - 10.0 * noise - repetition


def _age_hours(value: Any) -> float:
    if not isinstance(value, datetime):
        return 72.0
    stamp = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return max(0.0, (_now() - stamp).total_seconds() / 3600.0)


def _dedupe(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """One story, one line. Promo posts for an article already in the paper are dropped."""
    seen_urls, seen_text, out = set(), [], []
    for it in items:
        url = (it.get("url") or "").split("?")[0]
        key = _norm(it.get("summary") or it.get("excerpt") or it.get("title"))[:70]
        if url and url in seen_urls:
            continue
        if key and any(key[:50] == other[:50] for other in seen_text):
            continue
        if url:
            seen_urls.add(url)
        if key:
            seen_text.append(key)
        out.append(it)
    return out



def _ensure(db: Any) -> None:
    try:
        from backend.tweet_intelligence import llm_queue as Q
    except ImportError:  # pragma: no cover
        from tweet_intelligence import llm_queue as Q
    Q.ensure_columns(db)


# ----------------------------------------------------------------------
# 1. Gather - deterministic, always succeeds
# ----------------------------------------------------------------------
def _epoch(value: Any) -> float:
    if not isinstance(value, datetime):
        return 0.0
    stamp = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return stamp.timestamp()


def _rank(items: List[Dict[str, Any]], cap: int) -> List[Dict[str, Any]]:
    """Best first, then cut. Ordering by arrival time is what made it a feed."""
    items.sort(key=lambda it: (it.get("_score", 0.0), it.get("_when", 0.0)), reverse=True)
    out = items[:cap]
    for it in out:
        it.pop("_score", None)
        it.pop("_when", None)
    return out


def gather(db: Any, hours: int = DEFAULT_HOURS) -> Dict[str, Any]:
    """What actually arrived in the window, ranked, deduped and capped.

    Sections are chosen by *kind of thing* so the brief reads like a newspaper
    rather than a search result page, and ordered by importance to his niche
    rather than by clock, so a case study outranks a joke posted a minute later.
    """
    hours = max(1, min(int(hours), MAX_HOURS))
    cutoff = _now() - timedelta(hours=hours)
    _ensure(db)

    articles, posts, quick, threads, videos = [], [], [], [], []
    author_counts: Dict[str, int] = {}

    def keep(bucket: List[Dict[str, Any]], kind: str, item: Dict[str, Any], when: Any,
             text: str, author_key: str) -> None:
        item["_score"] = _score(kind, text, _age_hours(when), author_key, author_counts)
        item["_when"] = _epoch(when)
        bucket.append(item)

    for aid, url, handle, title, published, collected, state, summary, text in db.execute(
        "SELECT article_id, url, author_handle, title, published_at, collected_at, content_state, ai_summary, "
        "COALESCE(NULLIF(text,''), raw_text) FROM articles "
        "WHERE COALESCE(published_at, collected_at) >= ? ORDER BY COALESCE(published_at, collected_at) DESC LIMIT ?",
        [cutoff, ITEM_LIMIT],
    ).fetchall():
        key = (handle or "").lower()
        author_counts[key] = author_counts.get(key, 0) + 1
        keep(articles, "articles", {
            "ref": f"article:{aid}", "url": url, "author": handle, "title": title or "",
            "date": _day(published or collected), "state": state,
            "summary": _clip(summary, 400), "excerpt": _clip(text, 300),
        }, published or collected, f"{title or ''} {summary or ''} {text or ''}", key)

    # A post that only announces an article already on the page is not a second story.
    article_keys = [k for k in (_norm(a.get("title"))[:60] for a in articles) if len(k) >= 20]

    for tid, url, handle, posted, state, summary, ai_class, text in db.execute(
        "SELECT tweet_id, url, author_handle, posted_at, content_state, ai_summary, ai_class, "
        "COALESCE(NULLIF(clean_text,''), raw_text) FROM tweets "
        "WHERE COALESCE(posted_at, collected_at) >= ? AND (ai_class IS NULL OR ai_class='keep') "
        # A thread root is told once, in THREADS, with its opening post - not twice.
        "AND (thread_id IS NULL OR thread_id NOT IN (SELECT thread_id FROM threads)) "
        "ORDER BY COALESCE(posted_at, collected_at) DESC LIMIT ?",
        [cutoff, ITEM_LIMIT * 2],
    ).fetchall():
        flat = " ".join((text or "").split())
        if article_keys and _norm(flat).startswith(tuple(article_keys)):
            continue
        key = (handle or "").lower()
        author_counts[key] = author_counts.get(key, 0) + 1
        item = {"ref": f"tweet:{tid}", "url": url, "author": handle, "date": _day(posted),
                "state": state, "summary": _clip(summary, 400), "excerpt": _clip(text, 300)}
        # Long-form is the brief's body; one-liners still belong, as the paper's
        # short column, or the brief stops standing in for the whole feed.
        if len(flat) >= MIN_TWEET_CHARS:
            keep(posts, "posts", item, posted, f"{summary or ''} {text or ''}", key)
        else:
            keep(quick, "quick", item, posted, f"{summary or ''} {text or ''}", key)

    for tid, root, coverage, updated, author, excerpt, members_json in db.execute(
        "SELECT t.thread_id, t.root_tweet_id, t.coverage_state, t.updated_at, tw.author_handle, "
        "COALESCE(NULLIF(tw.clean_text,''), tw.raw_text), t.members "
        "FROM threads t LEFT JOIN tweets tw ON tw.tweet_id = t.root_tweet_id "
        "WHERE t.updated_at >= ? ORDER BY t.updated_at DESC LIMIT ?", [cutoff, ITEM_LIMIT]
    ).fetchall():
        # A thread is worth a line only if its opening post can be quoted.
        try:
            members = json.loads(members_json) if isinstance(members_json, str) else (members_json or [])
        except (TypeError, ValueError):
            members = []
        key = (author or "").lower()
        author_counts[key] = author_counts.get(key, 0) + 1
        member_ids = []
        for member in members:
            mid = member.get("tweet_id") if isinstance(member, dict) else member
            if mid:
                member_ids.append(str(mid))
        item = {"ref": f"thread:{tid}", "url": f"https://x.com/i/status/{root}",
                "author": author, "date": _day(updated), "state": coverage,
                "members": len(members), "excerpt": _clip(excerpt, 300), "_members": member_ids}
        keep(threads, "threads", item, updated, excerpt or "", key)

    for vid, title, channel, published, status in db.execute(
        "SELECT v.video_id, v.title, y.name, COALESCE(v.published_at, v.discovered_at), v.transcript_status "
        "FROM videos v LEFT JOIN youtube_channels y ON y.channel_id = v.channel_id "
        "WHERE COALESCE(v.published_at, v.discovered_at) >= ? "
        "ORDER BY COALESCE(v.published_at, v.discovered_at) DESC LIMIT ?",
        [cutoff, ITEM_LIMIT],
    ).fetchall():
        keep(videos, "videos", {
            "ref": f"youtube:{vid}", "url": f"https://www.youtube.com/watch?v={vid}",
            "title": title or "", "channel": channel, "date": _day(published), "state": status,
        }, published, f"{title or ''} {channel or ''}", (channel or "").lower())

    threads = _rank(_dedupe(threads), SECTION_CAPS["threads"])
    for it in threads:
        # The payoff: the most substantive thing the thread says, not its closing plug.
        ids, it["_members"] = it.pop("_members", []), None
        if not ids:
            continue
        marks = ",".join("?" * len(ids))
        rows = db.execute(
            f"SELECT tweet_id, COALESCE(NULLIF(clean_text,''), raw_text) FROM tweets WHERE tweet_id IN ({marks})",
            ids,
        ).fetchall()
        root = (it.get("url") or "").rstrip("/").split("/")[-1]
        candidates = []
        for mid, body in rows:
            text = " ".join((body or "").split())
            low = text.lower()
            if str(mid) == root or len(text) < 40:
                continue
            if any(cta in low for cta in CTA_TERMS):
                continue
            candidates.append(text)
        if candidates:
            it["payoff"] = _clip(max(candidates, key=len), 220)

    sections = {
        "articles": _rank(_dedupe(articles), SECTION_CAPS["articles"]),
        "posts": _rank(_dedupe(posts), SECTION_CAPS["posts"]),
        "quick": _rank(_dedupe(quick), QUICK_LIMIT),
        "threads": threads,
        "videos": _rank(_dedupe(videos), SECTION_CAPS["videos"]),
    }
    gaps = _gaps(db, cutoff)
    return {"generated_at": _now().isoformat(), "hours": hours, "cutoff": cutoff.isoformat(),
            "sections": sections,
            "gaps": gaps,
            "counts": {k: len(v) for k, v in sections.items()}}


def _gaps(db: Any, cutoff: datetime) -> List[str]:
    """Things that arrived but are not fully stored. The brief says so; it never pretends."""
    out = []
    for table in ("tweets", "articles"):
        for state, n in db.execute(
            f"SELECT content_state, count(*) FROM {table} WHERE collected_at >= ? "
            "AND content_state <> 'complete' GROUP BY 1 ORDER BY 2 DESC", [cutoff]
        ).fetchall():
            out.append(f"{n} {table} stored {state}, not complete")
    for status, n in db.execute(
        "SELECT transcript_status, count(*) FROM videos WHERE discovered_at >= ? "
        "AND transcript_status NOT IN ('complete','pending','fetching') GROUP BY 1 ORDER BY 2 DESC", [cutoff]
    ).fetchall():
        out.append(f"{n} videos ended {status} with no transcript")
    return out


# ----------------------------------------------------------------------
# 2. Compose - optional LLM prose, citation-checked
# ----------------------------------------------------------------------
def _material(g: Dict[str, Any]) -> str:
    """The exact material the model may talk about, one line per item, ref first."""
    lines = []
    for key, label in (("articles", "ARTICLE"), ("posts", "POST"), ("quick", "ONE-LINER"),
                       ("threads", "THREAD"), ("videos", "VIDEO")):
        for it in g["sections"][key]:
            body = it.get("summary") or it.get("excerpt") or it.get("title") or ""
            who = it.get("author") or it.get("channel") or ""
            head = " | ".join(x for x in (label, who, it.get("date", ""), it.get("title", "")) if x)
            lines.append(f"{it['ref']} :: {head} :: {body}")
    return "\n".join(lines) if lines else "(nothing arrived in this window)"


def _allowed_refs(g: Dict[str, Any]) -> set:
    return {it["ref"] for key in ("articles", "posts", "quick", "threads", "videos") for it in g["sections"][key]}


def compose(db: Any, cfg: Optional[Dict[str, Any]], hours: int = DEFAULT_HOURS) -> Dict[str, Any]:
    """Gather, then optionally let the LLM write it. Falls back to the plain edition."""
    g = gather(db, hours)
    g["mode"] = "plain"
    if not _allowed_refs(g):
        g["text"] = _render_plain(g)
        return g
    try:
        from backend.tweet_intelligence import llm
    except ImportError:  # pragma: no cover
        from tweet_intelligence import llm
    if not cfg or not llm.configured(cfg):
        g["text"] = _render_plain(g)
        return g
    try:
        raw = llm.call_llm(cfg, BRIEF_LAYER, {"date": _day(_now()), "hours": str(g["hours"]),
                                              "material": _material(g), "gaps": "; ".join(g["gaps"]) or "none"})
        g["edition"] = _parse_edition(raw, _allowed_refs(g))
        g["mode"] = "llm"
    except Exception as exc:  # provider down, quota, bad JSON - the brief still ships
        g["llm_error"] = _clip(str(exc), 300)
    g["text"] = _render_plain(g)
    return g


def _parse_edition(raw: str, allowed: set) -> Dict[str, Any]:
    """Validate the model's edition. Any citation it invented is dropped, not shown."""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", (raw or "").strip())
    data = json.loads(text)
    headline = _clip(str(data.get("headline", "")), 200)
    sections = []
    for sec in (data.get("sections") or [])[:8]:
        if not isinstance(sec, dict):
            continue
        items = []
        for it in (sec.get("items") or [])[:12]:
            if not isinstance(it, dict):
                continue
            body = _clip(str(it.get("text", "")), 700)
            refs = [r for r in (it.get("refs") or []) if isinstance(r, str) and r in allowed]
            if body and refs:
                items.append({"text": body, "refs": refs})
        if items:
            sections.append({"title": _clip(str(sec.get("title", "")), 80) or "Untitled", "items": items})
    if not sections:
        raise ValueError("edition contained no usable, cited sections")
    return {"headline": headline, "sections": sections}


def _render_plain(g: Dict[str, Any]) -> str:
    """The edition that cannot fail. Also the fallback whenever the LLM does not answer."""
    out = [f"THE BRIEF - last {g['hours']}h - {_day(_now())}"]
    if g.get("edition"):
        ed = g["edition"]
        if ed["headline"]:
            out.append(ed["headline"])
        out.append("")
        for sec in ed["sections"]:
            out.append(sec["title"].upper())
            for it in sec["items"]:
                out.append(f"  - {it['text']}  [{', '.join(it['refs'])}]")
            out.append("")
    else:
        for key, title in (("articles", "LONG-FORM"), ("posts", "WHAT EXPERTS ARE SAYING"),
                           ("quick", "IN BRIEF"), ("threads", "THREADS"), ("videos", "NEW VIDEOS")):
            items = g["sections"][key]
            if not items:
                continue
            out.append(title)
            for it in items:
                who = it.get("author") or it.get("channel") or "unknown"
                body = it.get("summary") or it.get("title") or it.get("excerpt") or ""
                flag = "" if it.get("state") in ("complete", "keep", None) else f" [{it['state']}]"
                # The short column stays one line per item; the body may wrap.
                out.append(f"  - {who} ({it['date']}){flag}: {_clip(body, 300 if key != 'quick' else 140)}  [{it['ref']}]")
                if key == "threads" and it.get("payoff"):
                    out.append(f"      lands on: {_clip(it['payoff'], 200)}")
            out.append("")
    if g["gaps"]:
        out.append("GAPS (stored but not complete)")
        out.extend(f"  - {line}" for line in g["gaps"])
        out.append("")
    c = g["counts"]
    out.append(f"-- {c['articles']} articles, {c['posts']} long posts, {c['quick']} in brief, "
               f"{c['threads']} threads, {c['videos']} videos.")
    if g.get("llm_error"):
        out.append(f"-- plain edition: the writing model did not answer ({g['llm_error']}).")
    return "\n".join(out).strip()
