"""Agent-facing retrieval: budgeted evidence packs, windowed reading, overviews.

Design rules (for autonomous agents such as Claude Code):
- Every function returns text bounded by an explicit token budget.
- Passages are chunk-level, diverse (per-source / per-author caps, near-duplicate
  suppression) and carry a `ref` that read_source() can expand on demand.
- Read-only. Nothing here writes to the archive.
"""
from __future__ import annotations

import json
import math
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

try:
    from backend.tweet_intelligence.vector_index import IndexUnavailable, get_index, tokenize
    from backend.tweet_intelligence.llm_queue import STANDALONE, ensure_columns
    from backend.tweet_intelligence import search as _search
except ImportError:  # pragma: no cover
    from tweet_intelligence.vector_index import IndexUnavailable, get_index, tokenize
    from tweet_intelligence.llm_queue import STANDALONE, ensure_columns
    from tweet_intelligence import search as _search

try:  # OF-185 stage 1: display-only cross-platform author hints
    from backend.tweet_intelligence import author_display as _author_display
except ImportError:  # pragma: no cover
    from tweet_intelligence import author_display as _author_display

SEMANTIC_FLOOR = getattr(_search, "MIN_SEMANTIC_SIMILARITY", 0.20)
# Mirrors manifest.WEAK_COVERAGE_SIM. Declared locally: manifest imports research,
# so importing it here would be circular; a bare backend.* import would break the
# tweet_intelligence.* fallback path Core can run under.
WEAK_COVERAGE_SIM = 0.55
CHARS_PER_TOKEN = 3.6
# D-060: a listing never shows a post's own text, and its AI description is at
# most 380 chars. Cutting at a character count produces mid-word tails, which
# he explicitly rejected, so every cut here lands on a word boundary.
DESC_MAX = 380
PENDING = "(AI description pending)"
PARTIAL = "(partial capture - no description until the post is captured whole)"
STOP = frozenset("the a an and or of to in on for with is are was were be been it this that as at by from "
                 "how what why when which who do does did can i we you they my our your not no".split())
KINDS = {"tweet": "tweet", "tweets": "tweet", "thread": "tweet", "x": "tweet", "x_post": "tweet",
         "article": "article", "articles": "article",
         "youtube": "youtube", "video": "youtube", "videos": "youtube", "transcript": "youtube", "transcripts": "youtube"}
KIND_VALUES = "tweet, article, youtube, all (aliases: x/x_post, video, transcript; 'all'/omit = no filter)"


def normalize_kind(kind):
    """Return (wanted_kind_or_None, error_or_None). 'all'/None means no filter.

    One shared vocabulary for every surface (MCP research/search, HTTP) so a
    natural input like 'x' or 'all' never dies as a generic tool error and an
    invalid input always names the accepted values (OF-191).
    """
    if kind is None:
        return None, None
    key = str(kind).strip().lower()
    if key in ("", "all", "*", "everything"):
        return None, None
    if key in KINDS:
        return KINDS[key], None
    return None, "kind must be one of: " + KIND_VALUES


def est_tokens(text: str) -> int:
    return int(len(text) / CHARS_PER_TOKEN) + 1


def _day(ts: float) -> str:
    return "unknown date" if ts != ts else datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")


def _dt(value: Any) -> str:
    return value.strftime("%Y-%m-%d") if isinstance(value, datetime) else "unknown date"


def _mmss(ms: int) -> str:
    s = max(0, int(ms) // 1000)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def _link(url: str, ms: int) -> str:
    if ms is None or ms < 0 or not url:
        return url
    return f"{url}{'&' if '?' in url else '?'}t={int(ms) // 1000}s"


def clip_words(text: Any, limit: int = DESC_MAX) -> str:
    """Cut text at a word boundary, never mid-word (his explicit rejection)."""
    flat = " ".join(str(text or "").split())
    if len(flat) <= limit:
        return flat
    head = flat[:limit]
    cut = head.rsplit(" ", 1)[0] if " " in head else flat.split(" ", 1)[0]
    return cut.rstrip(" ,;:-") + "..."


def _describe(summary: Any, fallback: Any = None) -> str:
    """D-060: a listing shows the AI description, never the post's own text."""
    text = clip_words(summary) if summary else ""
    if text:
        return text
    return clip_words(fallback) if fallback else PENDING


def _stateful(summary: Any, state: Any, fallback: Any = None) -> str:
    """"Pending" is a promise; a row that cannot be described yet says why instead.

    Measured live: 31 rows read "(AI description pending)" while the queue said no
    description work was outstanding, because a partial capture is never eligible.
    """
    if summary or fallback:
        return _describe(summary, fallback)
    return PENDING if str(state or "") == "complete" else PARTIAL


def _engine(engine: Any) -> Any:
    return engine or _search.get_default_engine()


def _top(scores: np.ndarray, k: int) -> np.ndarray:
    idx = np.flatnonzero(np.isfinite(scores))
    if len(idx) > k:
        idx = idx[np.argpartition(-scores[idx], k)[:k]]
    return idx[np.argsort(-scores[idx])]


# ----------------------------------------------------------------------
# research: the flagship evidence-pack retrieval
# ----------------------------------------------------------------------
def research(db: Any, queries: Sequence[str], *, max_tokens: int = 6000, kind: Optional[str] = None,
             author: Optional[str] = None, days: Optional[int] = None, per_source: int = 2, per_author: int = 4,
             prefer_recent: bool = True, engine: Any = None, seed_source: Optional[str] = None) -> Dict[str, Any]:
    queries = [q.strip() for q in queries if isinstance(q, str) and q.strip()][:8]
    if not queries and not seed_source:
        raise ValueError("Provide at least one non-empty query.")
    max_tokens = max(500, min(int(max_tokens), 20000))
    per_source, per_author = max(1, min(per_source, 5)), max(1, min(per_author, 20))
    try:
        snap = get_index(db).snapshot(db)
    except IndexUnavailable as exc:
        return {"queries": queries, "passages": [], "index_chunks": 0, "degraded": True,
                "index_unavailable": str(exc), "not_shown": 0, "tokens": 0, "max_tokens": max_tokens}
    n = len(snap.chunks)
    result: Dict[str, Any] = {"queries": queries, "passages": [], "index_chunks": n, "degraded": bool(snap.stale),
                              "not_shown": 0, "tokens": 0, "max_tokens": max_tokens}
    if snap.stale:
        result["index_stale"] = True
    mask = snap.usable.copy()
    if kind:
        wanted, err = normalize_kind(kind)
        if err:
            raise ValueError(err)
        if wanted is not None:
            mask &= snap.kind == wanted
    if author:
        resolved = _search.resolve_author_filter(db, author)
        if resolved.get("ambiguous"):
            result["ambiguous"] = resolved.get("candidates", [])
            # OF-185 stage 1 (display-only): name each candidate's platform and live
            # row count so an agent/user can pick one and re-run. No identity merge.
            result["ambiguous_detail"] = _author_display.describe_candidates(db, result["ambiguous"])
            return result
        if not resolved.get("author_id"):
            result["author_not_found"] = author
            return result
        mask &= snap.author_id == resolved["author_id"]
    if days is not None:
        if not 1 <= int(days) <= 36500:
            raise ValueError("days must be between 1 and 36500.")
        cutoff = time.time() - int(days) * 86400
        with np.errstate(invalid="ignore"):
            mask &= snap.date >= cutoff  # NaN compares False: unknown dates excluded, as in search_content
    if seed_source:
        mask &= np.array([False] * n) if n == 0 else mask
        for i in snap.by_source.get(seed_source, []):
            mask[i] = False
    if n == 0 or not mask.any():
        return result

    ranked: List[np.ndarray] = []
    best_sem = 0.0
    eng = _engine(engine) if queries else None
    for q in queries:
        qv = eng.embed_query(q) if eng is not None else None
        if qv is None:
            result["degraded"] = True
        else:
            qv = np.asarray(qv, dtype=np.float32)
            sims = snap.vecs @ qv
            sims = np.where(mask & snap.has_vec & (sims >= SEMANTIC_FLOOR), sims, -np.inf)
            if np.isfinite(sims).any():
                best_sem = max(best_sem, float(np.nanmax(sims[sims > -np.inf])))
            ranked.append(_top(sims, 200))
        terms = [t for t in dict.fromkeys(tokenize(q)) if t not in STOP]
        if terms:
            cand = [i for i in np.flatnonzero(mask) if any(t in snap.chunks[i].tokens for t in terms)]
            if cand:
                df = {t: sum(t in snap.chunks[i].tokens for i in cand) for t in terms}
                idf = {t: math.log(1 + n / (1 + df[t])) for t in terms}
                total = sum(idf.values()) or 1.0
                lex = np.full(n, -np.inf)
                for i in cand:
                    lex[i] = sum(idf[t] for t in terms if t in snap.chunks[i].tokens) / total
                ranked.append(_top(lex, 200))
    if seed_source:
        seed = [i for i in snap.by_source.get(seed_source, []) if snap.has_vec[i]]
        for i in seed[:6]:
            sims = np.where(mask & snap.has_vec, snap.vecs @ snap.vecs[i], -np.inf)
            sims = np.where(sims >= max(SEMANTIC_FLOOR, 0.35), sims, -np.inf)
            ranked.append(_top(sims, 100))

    fused: Dict[int, float] = {}
    for order in ranked:
        for rank, i in enumerate(order, 1):
            fused[int(i)] = fused.get(int(i), 0.0) + 1.0 / (60 + rank)
    now = time.time()
    for i in fused:
        d = snap.date[i]
        decay = 0.3 if d != d else math.exp(-math.log(2) * max(0.0, now - d) / 86400 / 180)
        fused[i] *= 1 + (0.35 if prefer_recent else 0.05) * decay
    order = sorted(fused, key=lambda i: -fused[i])[:400]
    if not order:
        return result
    top = fused[order[0]]

    per_src: Dict[str, int] = {}
    per_auth: Dict[Any, int] = {}
    chosen: List[int] = []
    used = 0
    skipped = 0
    for i in order:
        c = snap.chunks[i]
        cost = est_tokens(c.text) + 45
        if per_src.get(c.source, 0) >= per_source or per_auth.get(c.author_id, 0) >= per_author:
            skipped += 1
            continue
        if snap.has_vec[i] and chosen and any(snap.has_vec[j] and float(snap.vecs[i] @ snap.vecs[j]) > 0.93 for j in chosen):
            skipped += 1  # near-duplicate of a passage already shown
            continue
        if used + cost > max_tokens:
            skipped += 1
            continue
        chosen.append(i)
        used += cost
        per_src[c.source] = per_src.get(c.source, 0) + 1
        per_auth[c.author_id] = per_auth.get(c.author_id, 0) + 1
    for i in chosen:
        c = snap.chunks[i]
        result["passages"].append({"ref": c.ref, "source": c.source, "kind": c.kind, "author": c.author,
                                   "date": _day(c.date), "title": c.title, "url": c.url, "text": c.text,
                                   "start_ms": c.start_ms, "state": c.state, "thread": c.thread,
                                   "score": round(fused[i] / top, 3)})
    result["tokens"] = used
    result["not_shown"] = max(0, len(order) - len(chosen))
    result["best_sem"] = best_sem
    return result


def format_pack(res: Dict[str, Any]) -> str:
    if res.get("ambiguous"):
        detail = res.get("ambiguous_detail", "")
        extra = f" These are separate author rows on different platforms: {detail}." if detail else ""
        return (f"AMBIGUOUS_AUTHOR: candidates {', '.join(res['ambiguous'])}."
                f"{extra} Re-run with a specific handle.")
    if res.get("author_not_found"):
        return f"Author '{res['author_not_found']}' is not in the archive. Call list_experts to see who is."
    passages = res["passages"]
    if not passages:
        note = " Semantic model unavailable; keyword matching only." if res.get("degraded") else ""
        return (f"No relevant passages for {res['queries']} (index: {res['index_chunks']} chunks).{note} "
                "Try different wording, drop filters, or call archive_status to check coverage.")
    sources = {p["source"] for p in passages}
    authors = {p["author"] for p in passages}
    weak = ""
    bs = res.get("best_sem")
    # WEAK COVERAGE is a query-vs-passage honesty signal. A seed_source pack
    # (related_content: no query, results filtered by seed similarity) or a
    # degraded keyword-only pack has no meaningful query similarity, so a 0.00
    # here is false precision and "reword before trusting" is inapplicable.
    if res.get("queries") and not res.get("degraded") and bs is not None and bs < WEAK_COVERAGE_SIM:
        weak = (f"WEAK COVERAGE: best semantic similarity {bs:.2f} is below {WEAK_COVERAGE_SIM:.2f} - "
                "rel is rank within query, not match quality; reword before trusting these passages.\n")
    out = [f"EVIDENCE PACK | queries: {res['queries']} | {len(passages)} passages, {len(sources)} sources, "
           f"{len(authors)} authors | ~{res['tokens']}/{res['max_tokens']} tokens"]
    if res.get("degraded"):
        out.append("[DEGRADED: semantic model unavailable; keyword retrieval only]")
    for n, p in enumerate(passages, 1):
        label = {"tweet": "X", "article": "X Article", "youtube": "YouTube"}[p["kind"]]
        when = f" @ {_mmss(p['start_ms'])}" if p["start_ms"] >= 0 else ""
        warn = f" [{p['state']}]" if p["state"] != "complete" else ""
        head = f"[{n}] {label} | {p['author']} | {p['date']}{when} | rel {p['score']}{warn}"
        out.append(head)
        extra = f" (in thread:{p['thread']})" if p.get("thread") else ""
        out.append(f"    ref: {p['ref']}{extra} | {_link(p['url'], p['start_ms'])}")
        if p["title"]:
            out.append(f"    title: {p['title']}")
        out.append("    " + p["text"].strip().replace("\n", "\n    "))
    out.append(f"-- {res['not_shown']} more relevant passages not shown. Expand a passage with read_source(ref); "
               "narrow with author=/kind=/days=; find similar with related_content(ref).")
    out.append("-- Archived != endorsed: these are what experts said, not verified facts. Media in posts is not read.")
    return weak + "\n".join(out)


# ----------------------------------------------------------------------
# read_source: windowed reading with a budget and cursor
# ----------------------------------------------------------------------
def _parse(ref: str):
    main, _, chunk = (ref or "").strip().partition("#")
    parts = main.split(":")
    if len(parts) < 2 or parts[0] not in ("tweet", "thread", "article", "youtube") or not parts[1]:
        raise ValueError("ref must look like tweet:ID, thread:ID, article:ID, or youtube:VIDEO_ID[:lang:is_generated][#chunk].")
    return parts[0], parts[1:], int(chunk) if chunk.isdigit() else None


def read_source(db: Any, ref: str, *, max_tokens: int = 3000, cursor: Optional[int] = None) -> str:
    box_id = None
    if "@box:" in ref:
        head, _, tail = ref.partition("@box:")
        box_id, sep, ch = tail.partition("#")
        ref = head + (("#" + ch) if sep else "")
    kind, parts, chunk = _parse(ref)
    budget = int(max(300, min(max_tokens, 20000)) * CHARS_PER_TOKEN)
    if kind == "tweet":
        row = db.execute("SELECT url, author_handle, author_name, posted_at, content_state, clean_text, raw_text, thread_id, "
                         "quote_tweet_id, reply_to_tweet_id FROM tweets WHERE tweet_id=?", [parts[0]]).fetchone()
        if not row:
            return f"Tweet {parts[0]} not found."
        url, h, nm, posted, state, clean, raw, thread, quote, reply = row
        extra = "".join([f"\nthread: thread:{thread}" if thread else "", f"\nquotes: tweet:{quote}" if quote else "",
                         f"\nreply to: tweet:{reply}" if reply else ""])
        return (f"[Tweet] {h or nm} | {_dt(posted)} | {state}\n{url}{extra}\n\n{clean or raw or ''}")[:budget + 400]
    if kind == "thread":
        row = db.execute("SELECT thread_id, members, coverage_state FROM threads WHERE thread_id=? OR root_tweet_id=?",
                         [parts[0], parts[0]]).fetchone()
        if not row:
            return f"Thread {parts[0]} not found."
        members = row[1]
        members = json.loads(members) if isinstance(members, str) else (members or [])
        start, lines, used, i = cursor or 0, [], 0, cursor or 0
        while i < len(members):
            m = members[i]
            line = f"({i + 1}/{len(members)}) @{str(m.get('author_handle', '')).lstrip('@')}: {m.get('text') or m.get('clean_text') or ''}"
            if lines and used + len(line) > budget:
                break
            lines.append(line)
            used += len(line)
            i += 1
        more = f"\n-- more: read_source('{ref.split('#')[0]}', cursor={i})" if i < len(members) else ""
        return f"[Thread {row[0]}] coverage: {row[2]} | {len(members)} posts\n\n" + "\n\n".join(lines) + more
    if kind == "article":
        row = db.execute("SELECT title, url, author_handle, author_name, published_at, content_state, "
                         "COALESCE(NULLIF(text,''), raw_text, ''), chunk_spans FROM articles WHERE article_id=?",
                         [parts[0]]).fetchone()
        if not row:
            return f"Article {parts[0]} not found."
        title, url, h, nm, pub, state, text, spans = row
        start = cursor
        if start is None:
            spans = json.loads(spans) if isinstance(spans, str) else (spans or [])
            start = spans[chunk].get("start_char", 0) if chunk is not None and chunk < len(spans) else 0
        end = min(len(text), start + budget)
        if end < len(text):
            nl = text.find("\n", end, end + 300)
            end = nl if nl != -1 else end
        more = f"\n-- more: read_source('{ref.split('#')[0]}', cursor={end}) [{len(text) - end} chars left]" if end < len(text) else ""
        return f"[Article] {title} | {h or nm} | {_dt(pub)} | {state}\n{url}\n\n{text[start:end]}{more}"
    vid = parts[0]
    rows = db.execute("SELECT language, is_generated, content_state, cues, chunk_spans FROM transcripts WHERE video_id=? "
                      "ORDER BY is_generated ASC, fetched_at DESC", [vid]).fetchall()
    if len(parts) >= 3:
        rows = [r for r in rows if r[0] == parts[1] and str(bool(r[1])) == parts[2]] or rows
    if not rows:
        return f"No saved transcript for video {vid}."
    lang, gen, state, cues, spans = rows[0]
    cues = json.loads(cues) if isinstance(cues, str) else (cues or [])
    meta = db.execute("SELECT v.title, v.url, v.published_at, y.name FROM videos v JOIN youtube_channels y "
                      "ON y.channel_id=v.channel_id WHERE v.video_id=?", [vid]).fetchone() or ("", "", None, "")
    i = cursor
    t1 = None
    if i is None:
        i = 0
        if chunk is not None or box_id is not None:
            spans = json.loads(spans) if isinstance(spans, str) else (spans or [])
        t0 = None
        if box_id:
            brow = db.execute("SELECT topic_boxes FROM transcripts WHERE video_id=? ORDER BY is_generated ASC, fetched_at DESC", [vid]).fetchone()
            bdoc = json.loads(brow[0]) if brow and brow[0] else {}
            box = next((x for x in (bdoc.get("boxes") or []) if x.get("id") == box_id), None)
            if box:
                pos = [p for p in box.get("chunks", []) if p < len(spans)]
                if pos:
                    t0 = spans[pos[0]].get("start_ms")
                    if pos[-1] + 1 < len(spans):
                        t1 = spans[pos[-1] + 1].get("start_ms")
        if t0 is None and chunk is not None and chunk < len(spans):
            t0 = spans[chunk].get("start_ms")
        if t0 is not None:
            i = next((k for k, c in enumerate(cues) if c.get("start_ms", 0) >= t0), 0)
    lines, used = [], 0
    while i < len(cues) and (t1 is None or cues[i].get("start_ms", 0) < t1):
        j, first, buf = i, cues[i].get("start_ms", 0), []
        while j < len(cues) and (t1 is None or cues[j].get("start_ms", 0) < t1) and (not buf or cues[j].get("start_ms", 0) - first < 25000):
            buf.append(cues[j].get("text", ""))
            j += 1
        line = f"[{_mmss(first)}] {' '.join(buf)}"
        if lines and used + len(line) > budget:
            break
        lines.append(line)
        used += len(line)
        i = j
    first_ms = cues[0].get("start_ms", 0) if cues else 0
    more = f"\n-- more: read_source('{ref.split('#')[0]}', cursor={i}) [{len(cues) - i} cues left]" if i < len(cues) else ""
    return (f"[YouTube] {meta[0]} | {meta[3]} | {_dt(meta[2])} | transcript {lang}{' (auto)' if gen else ''}, {state}\n"
            f"{meta[1]}\n\n" + "\n".join(lines) + more)


# ----------------------------------------------------------------------
# Overviews
# ----------------------------------------------------------------------
def list_experts(db: Any, limit: int = 40) -> str:
    limit = max(1, min(limit, 200))
    x = db.execute("SELECT author_handle, any_value(author_name), count(*), max(posted_at) FROM tweets "
                   "WHERE author_handle IS NOT NULL GROUP BY author_handle ORDER BY count(*) DESC LIMIT ?", [limit]).fetchall()
    yt = db.execute("SELECT y.name, y.handle, count(*) FILTER (WHERE v.transcript_status='complete'), count(v.video_id), "
                    "max(v.published_at), y.enabled FROM youtube_channels y LEFT JOIN videos v ON v.channel_id=y.channel_id "
                    "GROUP BY y.channel_id, y.name, y.handle, y.enabled ORDER BY 3 DESC LIMIT ?", [limit]).fetchall()
    out = ["X AUTHORS (handle | name | posts saved | latest)"]
    out += [f"  {h} | {n or ''} | {c} | {_dt(m)}{_author_display.cross_platform_note(h)}" for h, n, c, m in x] or ["  (none)"]
    out.append("YOUTUBE CHANNELS (name | handle | transcripts complete/discovered | latest | tracking)")
    out += [f"  {n} | {h or ''} | {c}/{t} | {_dt(m)} | {'on' if e else 'off'}{_author_display.cross_platform_note(h, on_youtube=True)}" for n, h, c, t, m, e in yt] or ["  (none)"]
    out.append("Use these names/handles in the author= filter of research().")
    return "\n".join(out)


def whats_new(db: Any, days: int = 7, max_tokens: int = 3000) -> str:
    days = max(1, min(days, 365))
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    budget = int(max(500, min(max_tokens, 12000)) * CHARS_PER_TOKEN)
    ensure_columns(db)
    items = []
    # D-060: descriptions, never the post's own text; pure ads and
    # non-actionable stories were already rejected by the classifier and are
    # not "new material" an agent should spend budget on.
    # A thread member is described through its thread row, so listing it alone
    # said "(AI description pending)" for content that already has a description.
    for h, d, desc, i, state in db.execute("SELECT author_handle, posted_at, ai_summary, tweet_id, content_state FROM tweets "
                                           "WHERE posted_at >= ? AND length(COALESCE(clean_text,'')) >= 140 "
                                           "AND COALESCE(ai_class,'keep')='keep' AND " + STANDALONE +
                                           " ORDER BY posted_at DESC LIMIT 200", [cutoff]).fetchall():
        items.append((d, f"X {h} {_dt(d)} tweet:{i}: {_stateful(desc, state)}"))
    for i, h, d, desc in db.execute("SELECT th.thread_id, COALESCE(t.author_handle,''), "
                                    "COALESCE(t.posted_at, th.updated_at), th.ai_summary "
                                    "FROM threads th LEFT JOIN tweets t ON t.tweet_id = th.root_tweet_id "
                                    "WHERE th.coverage_state='complete' AND json_array_length(th.members) >= 2 "
                                    "AND COALESCE(t.posted_at, th.updated_at) >= ? ORDER BY 3 DESC LIMIT 200",
                                    [cutoff]).fetchall():
        items.append((d, f"X thread {h} {_dt(d)} thread:{i}: {_stateful(desc, 'complete')}"))
    for ttl, auth, d, desc, i, state in db.execute("SELECT title, author_handle, published_at, ai_summary, article_id, "
                                                   "content_state FROM articles WHERE COALESCE(published_at, collected_at) >= ?",
                                                   [cutoff]).fetchall():
        items.append((d, f"Article {auth} {_dt(d)} article:{i}: {_stateful(desc, state, ttl)}"))
    for ttl, ch, d, i, st in db.execute("SELECT v.title, y.name, COALESCE(v.published_at, v.discovered_at), v.video_id, v.transcript_status "
                                        "FROM videos v JOIN youtube_channels y ON y.channel_id=v.channel_id "
                                        "WHERE COALESCE(v.published_at, v.discovered_at) >= ?", [cutoff]).fetchall():
        items.append((d, f"Video {ch} {_dt(d)} youtube:{i} [{st}]: {ttl}"))
    items.sort(key=lambda p: p[0].timestamp() if isinstance(p[0], datetime) else 0, reverse=True)
    out, used = [f"NEW IN THE LAST {days} DAYS (long-form posts only; use research() or read_source(ref) to go deeper)"], 0
    for _, line in items:
        if used + len(line) > budget:
            out.append(f"... {len(items) - (len(out) - 1)} more items; narrow with a smaller days value.")
            break
        out.append("- " + line.replace("\n", " "))
        used += len(line)
    return "\n".join(out) if items else f"Nothing new in the last {days} days."


def archive_status(db: Any) -> str:
    q = lambda sql: db.execute(sql).fetchall()
    lines = ["ARCHIVE STATUS"]
    for table, col in (("tweets", "content_state"), ("articles", "content_state"), ("transcripts", "content_state")):
        dist = ", ".join(f"{s}={c}" for s, c in q(f"SELECT {col}, count(*) FROM {table} GROUP BY 1 ORDER BY 2 DESC")) or "empty"
        # Reading nested FLOAT[384][] arrays scans hundreds of MB on cold/warm calls;
        # when model_name is present, Core writes and clears it atomically with embeddings.
        has_model = False
        try:
            has_model = any(
                r[0] == "model_name"
                for r in q(f"SELECT column_name FROM duckdb_columns() WHERE table_name='{table}'")
            )
        except Exception:
            has_model = False
        if has_model:
            miss = q(f"SELECT count(*) FROM {table} WHERE model_name IS NULL")[0][0]
        else:
            miss = q(f"SELECT count(*) FROM {table} WHERE embeddings IS NULL OR array_length(embeddings)=0")[0][0]
        lines.append(f"{table}: {dist} | without embeddings: {miss}")
    lines.append("video transcript status: " + (", ".join(f"{s}={c}" for s, c in q(
        "SELECT transcript_status, count(*) FROM videos GROUP BY 1 ORDER BY 2 DESC")) or "none"))
    lo, hi = q("SELECT min(posted_at), max(posted_at) FROM tweets")[0]
    lines.append(f"tweet date range: {_dt(lo)} .. {_dt(hi)}")
    idx = get_index(db)
    snap = idx.peek_snapshot()
    if snap is None:
        lines.append("search index: warming in background (not built yet; builds on first search)")
    else:
        stale = " - STALE, newest items may be missing" if snap.stale else ""
        lines.append(f"search index: {len(snap.chunks)} chunks (last refresh {idx.last_refresh_seconds:.2f}s){stale}")
    lines.append("Items without embeddings are keyword-searchable only. Non-complete items are flagged in results.")
    return "\n".join(lines)
