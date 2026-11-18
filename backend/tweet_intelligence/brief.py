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
QUICK_LIMIT = 12
# Long posts and articles are the brief's body; shorter posts get the short column.
MIN_TWEET_CHARS = 240


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _day(value: Any) -> str:
    return value.strftime("%Y-%m-%d") if isinstance(value, datetime) else "unknown date"


def _clip(text: Optional[str], n: int) -> str:
    flat = " ".join((text or "").split())
    return flat if len(flat) <= n else flat[: n - 1].rstrip() + "\u2026"


def _ensure(db: Any) -> None:
    try:
        from backend.tweet_intelligence import llm_queue as Q
    except ImportError:  # pragma: no cover
        from tweet_intelligence import llm_queue as Q
    Q.ensure_columns(db)


# ----------------------------------------------------------------------
# 1. Gather - deterministic, always succeeds
# ----------------------------------------------------------------------
def gather(db: Any, hours: int = DEFAULT_HOURS) -> Dict[str, Any]:
    """What actually arrived in the window, grouped, with a ref for every item.

    Sections are chosen by *kind of thing*, not by ranking, so the brief reads
    like a newspaper rather than a search result page.
    """
    hours = max(1, min(int(hours), MAX_HOURS))
    cutoff = _now() - timedelta(hours=hours)
    _ensure(db)

    posts, quick, articles, threads, videos = [], [], [], [], []

    for tid, url, handle, posted, state, summary, ai_class, text in db.execute(
        "SELECT tweet_id, url, author_handle, posted_at, content_state, ai_summary, ai_class, "
        "COALESCE(NULLIF(clean_text,''), raw_text) FROM tweets "
        "WHERE COALESCE(posted_at, collected_at) >= ? AND (ai_class IS NULL OR ai_class='keep') "
        # A thread root is told once, in THREADS, with its opening post - not twice.
        "AND (thread_id IS NULL OR thread_id NOT IN (SELECT thread_id FROM threads)) "
        "ORDER BY COALESCE(posted_at, collected_at) DESC LIMIT ?",
        [cutoff, ITEM_LIMIT * 2],
    ).fetchall():
        item = {"ref": f"tweet:{tid}", "url": url, "author": handle, "date": _day(posted),
                "state": state, "summary": _clip(summary, 400), "excerpt": _clip(text, 300)}
        # Long-form is the brief's body; one-liners still belong, as the paper's
        # short column, or the brief stops standing in for the whole feed.
        (posts if len(" ".join((text or "").split())) >= MIN_TWEET_CHARS else quick).append(item)
    quick = quick[:QUICK_LIMIT]

    for aid, url, handle, title, published, collected, state, summary, text in db.execute(
        "SELECT article_id, url, author_handle, title, published_at, collected_at, content_state, ai_summary, "
        "COALESCE(NULLIF(text,''), raw_text) FROM articles "
        "WHERE COALESCE(published_at, collected_at) >= ? ORDER BY COALESCE(published_at, collected_at) DESC LIMIT ?",
        [cutoff, ITEM_LIMIT],
    ).fetchall():
        articles.append({"ref": f"article:{aid}", "url": url, "author": handle, "title": title or "",
                         "date": _day(published or collected), "state": state,
                         "summary": _clip(summary, 400), "excerpt": _clip(text, 300)})

    for tid, root, coverage, updated, author, excerpt, members in db.execute(
        "SELECT t.thread_id, t.root_tweet_id, t.coverage_state, t.updated_at, tw.author_handle, "
        "COALESCE(NULLIF(tw.clean_text,''), tw.raw_text), json_array_length(t.members) "
        "FROM threads t LEFT JOIN tweets tw ON tw.tweet_id = t.root_tweet_id "
        "WHERE t.updated_at >= ? ORDER BY t.updated_at DESC LIMIT ?", [cutoff, ITEM_LIMIT]
    ).fetchall():
        # A thread is worth a line only if its opening post can be quoted.
        threads.append({"ref": f"thread:{tid}", "url": f"https://x.com/i/status/{root}",
                        "author": author, "date": _day(updated), "state": coverage,
                        "members": members, "excerpt": _clip(excerpt, 300)})

    for vid, title, channel, published, status in db.execute(
        "SELECT v.video_id, v.title, y.name, COALESCE(v.published_at, v.discovered_at), v.transcript_status "
        "FROM videos v LEFT JOIN youtube_channels y ON y.channel_id = v.channel_id "
        "WHERE COALESCE(v.published_at, v.discovered_at) >= ? "
        "ORDER BY COALESCE(v.published_at, v.discovered_at) DESC LIMIT ?",
        [cutoff, ITEM_LIMIT],
    ).fetchall():
        videos.append({"ref": f"youtube:{vid}", "url": f"https://www.youtube.com/watch?v={vid}",
                       "title": title or "", "channel": channel, "date": _day(published), "state": status})

    gaps = _gaps(db, cutoff)
    return {"generated_at": _now().isoformat(), "hours": hours, "cutoff": cutoff.isoformat(),
            "sections": {"articles": articles, "posts": posts, "quick": quick,
                         "threads": threads, "videos": videos},
            "gaps": gaps,
            "counts": {k: len(v) for k, v in (("articles", articles), ("posts", posts), ("quick", quick),
                                              ("threads", threads), ("videos", videos))}}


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
            out.append("")
    if g["gaps"]:
        out.append("GAPS (stored but not complete)")
        out.extend(f"  - {line}" for line in g["gaps"])
        out.append("")
    c = g["counts"]
    out.append(f"-- {c['articles']} articles, {c['posts']} long posts, {c['quick']} short, "
               f"{c['threads']} threads, {c['videos']} videos. "
               "Expand any item with read_source(ref).")
    if g.get("llm_error"):
        out.append(f"-- plain edition: the writing model did not answer ({g['llm_error']}).")
    return "\n".join(out).strip()
