"""Manifest-first retrieval: search (tables of contents) -> choose -> pull (exact content) -> narrow (re-rank in hand).

Read-only. search() never returns passage text: every row's description is LLM-written (or an explicit pending fallback).
pull() takes many refs in one call under one total budget and never pays twice for the same chunk.
narrow() re-scores material already seen, using only the in-memory index (no archive-wide search).

Refs:  tweet:ID | thread:ID | article:ID | youtube:VID:lang:gen (whole transcript)
       youtube:VID:lang:gen#IDX (one chunk) | youtube:VID:lang:gen@box:bN (a Topic Box)
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from collections import OrderedDict, deque
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

try:
    from backend.tweet_intelligence import research as R
    from backend.tweet_intelligence.llm_queue import ensure_columns
    from backend.tweet_intelligence.vector_index import IndexUnavailable, get_index, tokenize
    from backend.tweet_intelligence import search as _search
except ImportError:  # pragma: no cover
    from tweet_intelligence import research as R
    from tweet_intelligence.llm_queue import ensure_columns
    from tweet_intelligence.vector_index import IndexUnavailable, get_index, tokenize
    from tweet_intelligence import search as _search

NEIGHBOR_MS = 120_000
# A family whose best row scores below this share of the top row gets no
# reserved slots: it is a weak match, not a missing perspective.
WEAK_FAMILY_REL = 0.35
# Below this absolute cosine the archive has no real coverage of the question.
# `rel` is normalised to the top row of the same query, so a nonsense question
# still shows rel 1.0 for its best row; this is the number that says so, and the
# manifest states it in words rather than leaving the agent to infer it.
WEAK_COVERAGE_SIM = 0.55
_CACHE: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()  # ref -> item (descriptions/tokens/chunk keys) for narrow()
LABEL = {"tweet": "X post", "thread": "X thread", "article": "X article", "box": "YouTube topic", "segment": "YouTube segment"}


def _remember(item: Dict[str, Any]) -> None:
    _CACHE[item["ref"]] = item
    _CACHE.move_to_end(item["ref"])
    while len(_CACHE) > 4000:
        _CACHE.popitem(last=False)


def _end_ms(snap, source: str, pos: int) -> int:
    ids = snap.by_source[source]
    c = snap.chunks[ids[pos]]
    if c.end_ms >= 0:
        return c.end_ms
    return snap.chunks[ids[pos + 1]].start_ms if pos + 1 < len(ids) else c.start_ms + 60000


def _runs(idx: Sequence[int]) -> List[Tuple[int, int]]:
    out: List[Tuple[int, int]] = []
    for i in sorted(set(idx)):
        if out and i == out[-1][1] + 1:
            out[-1] = (out[-1][0], i)
        else:
            out.append((i, i))
    return out


def _source_of(ref: str) -> str:
    return ref.split("#")[0].split("@")[0]


# ----------------------------------------------------------------------
# scoring (same hybrid logic as research(), per query)
# ----------------------------------------------------------------------
def _mask(db, snap, kind, author, days):
    mask = snap.usable.copy()
    if kind:
        wanted, err = R.normalize_kind(kind)
        if err:
            raise ValueError(err)
        if wanted is not None:
            mask &= snap.kind == wanted
    if author:
        res = _search.resolve_author_filter(db, author)
        if res.get("ambiguous"):
            return None, f"AMBIGUOUS_AUTHOR: candidates {', '.join(res.get('candidates', []))}."
        if not res.get("author_id"):
            return None, f"Author '{author}' is not in the archive. Call list_experts."
        mask &= snap.author_id == res["author_id"]
    if days is not None:
        if not 1 <= int(days) <= 36500:
            raise ValueError("days must be between 1 and 36500.")
        with np.errstate(invalid="ignore"):
            mask &= snap.date >= time.time() - int(days) * 86400
    return mask, None


def _score_query(snap, mask, q, eng, prefer_recent, author_weights=None):
    n = len(snap.chunks)
    ranked, degraded, best_sim = [], False, None
    qv = eng.embed_query(q) if eng is not None else None
    if qv is None:
        degraded = True
    else:
        sims = snap.vecs @ np.asarray(qv, dtype=np.float32)
        usable = mask & snap.has_vec
        # The best cosine anywhere in the archive answers "does this question have
        # coverage at all"; the floor only decides what may be ranked.
        best_sim = float(sims[usable].max()) if usable.any() else None
        ranked.append(R._top(np.where(usable & (sims >= R.SEMANTIC_FLOOR), sims, -np.inf), 200))
    terms = [t for t in dict.fromkeys(tokenize(q)) if t not in R.STOP]
    if terms:
        cand = [i for i in np.flatnonzero(mask) if any(t in snap.chunks[i].tokens for t in terms)]
        if cand:
            df = {t: sum(t in snap.chunks[i].tokens for i in cand) for t in terms}
            idf = {t: math.log(1 + n / (1 + df[t])) for t in terms}
            tot = sum(idf.values()) or 1.0
            lex = np.full(n, -np.inf)
            for i in cand:
                lex[i] = sum(idf[t] for t in terms if t in snap.chunks[i].tokens) / tot
            ranked.append(R._top(lex, 200))
    fused: Dict[int, float] = {}
    for order in ranked:
        for rank, i in enumerate(order, 1):
            fused[int(i)] = fused.get(int(i), 0.0) + 1.0 / (60 + rank)
    now = time.time()
    for i in fused:
        d = snap.date[i]
        decay = 0.3 if d != d else math.exp(-math.log(2) * max(0.0, now - d) / 86400 / 180)
        fused[i] *= 1 + (0.35 if prefer_recent else 0.05) * decay
        if author_weights:
            ci = snap.chunks[i]
            w = _search._author_weight(author_weights, ci.author_id, ci.author)
            if w != 1.0:
                fused[i] *= w
    return fused, degraded, best_sim


# ----------------------------------------------------------------------
# side info (threads / articles / video boxes) and item construction
# ----------------------------------------------------------------------
def _fetch_info(db, thread_ids=(), article_ids=(), sources=(), tweet_ids=()) -> Dict[str, Dict[str, Any]]:
    info: Dict[str, Dict[str, Any]] = {"threads": {}, "articles": {}, "videos": {}, "tweets": {}}
    tw = sorted(set(tweet_ids))
    for s in range(0, len(tw), 50):
        part = tw[s:s + 50]
        for tid, summ, cls in db.execute(f"SELECT tweet_id, ai_summary, COALESCE(ai_class,'') FROM tweets WHERE tweet_id IN ({','.join('?' for _ in part)})", part).fetchall():
            info["tweets"][tid] = {"summary": summ, "cls": cls}
    th = sorted(set(thread_ids))
    for s in range(0, len(th), 50):
        part = th[s:s + 50]
        for tid, members, cov, summ in db.execute(
                f"SELECT thread_id, members, coverage_state, ai_summary FROM threads WHERE thread_id IN ({','.join('?' for _ in part)})", part).fetchall():
            m = json.loads(members) if isinstance(members, str) else (members or [])
            info["threads"][tid] = {"members": m, "coverage": cov, "summary": summ}
    ar = sorted(set(article_ids))
    for s in range(0, len(ar), 50):
        part = ar[s:s + 50]
        for aid, summ, ln, title in db.execute(
                "SELECT article_id, ai_summary, length(COALESCE(NULLIF(text,''), raw_text, '')), COALESCE(title,'') FROM articles "
                f"WHERE article_id IN ({','.join('?' for _ in part)})", part).fetchall():
            info["articles"][aid] = {"summary": summ, "length": ln or 0, "title": title}
    vs = sorted(set(sources))
    for s in range(0, len(vs), 8):
        part = [x.split(":") for x in vs[s:s + 8]]
        cond = " OR ".join("(t.video_id=? AND t.language=? AND t.is_generated=?)" for _ in part)
        params = [v for _, vid, lang, gen in part for v in (vid, lang, gen == "True")]
        for vid, lang, gen, boxes, valid, title in db.execute(
                "SELECT t.video_id, t.language, t.is_generated, t.topic_boxes, "
                "t.box_sig IS NOT DISTINCT FROM md5(CAST(t.chunk_spans AS VARCHAR)), COALESCE(v.title,'') FROM transcripts t "
                f"LEFT JOIN videos v ON v.video_id=t.video_id WHERE {cond}", params).fetchall():
            doc = json.loads(boxes) if isinstance(boxes, str) else boxes
            info["videos"][f"youtube:{vid}:{lang}:{bool(gen)}"] = {
                "title": title, "boxes": (doc or {}).get("boxes") if (valid and doc) else None}
    return info


def _ai_keys(snap, parent: str) -> list:
    src = f"ai|{parent}"
    return [(src, snap.chunks[i].idx) for i in snap.by_source.get(src, [])]


def _make_item(ref: str, best: int, snap, info) -> Dict[str, Any]:
    c = snap.chunks[best]
    src = _source_of(ref)
    item: Dict[str, Any] = {"ref": ref, "author": c.author, "date": R._day(c.date), "title": c.title, "ranges": [], "best": c.ref, "prov": "verbatim"}
    if ref.startswith("thread:"):
        t = info["threads"][ref[7:]]
        texts = [str(m.get("text") or m.get("clean_text") or "") for m in t["members"]]
        keys = [(f"tweet:{m.get('tweet_id')}", i) for m in t["members"] for i in range(len(snap.by_source.get(f"tweet:{m.get('tweet_id')}", [])))]
        flag = "" if t["coverage"] == "complete" else f" [thread coverage: {t['coverage']}]"
        desc = t["summary"] or f"(AI description pending) thread starting: {R.clip_words(texts[0], 160)}"
        item.update(kind="thread", tokens=sum(R.est_tokens(x) for x in texts) + 20, chunk_keys=keys + _ai_keys(snap, ref),
                    desc=R.clip_words(desc, 900) + flag, prov=_provenance("thread", bool(t["summary"])))
    elif ref.startswith("tweet:"):
        ids = snap.by_source[src]
        txt = " ".join(snap.chunks[i].text for i in ids)
        summ = (info["tweets"].get(src[6:]) or {}).get("summary")
        item.update(kind="tweet", tokens=R.est_tokens(txt) + 15, chunk_keys=[(src, snap.chunks[i].idx) for i in ids] + _ai_keys(snap, ref),
                    desc=(R.clip_words(summ, 900) if summ else f"(unclassified; AI description pending) {R.clip_words(txt, 200)}"),
                    prov=_provenance("tweet", bool(summ)))
    elif ref.startswith("article:"):
        a = info["articles"].get(ref[8:], {})
        summ = a.get("summary") or f"(AI summary pending) {a.get('title', '')}".strip()
        item.update(kind="article", tokens=int(a.get("length", 0) / R.CHARS_PER_TOKEN) + 20, desc=R.clip_words(summ, 900),
                    chunk_keys=[(src, snap.chunks[i].idx) for i in snap.by_source[src]] + _ai_keys(snap, ref),
                    prov=_provenance("article", bool(a.get("summary"))))
    else:
        v = info["videos"].get(src, {"title": c.title, "boxes": None})
        ids = snap.by_source[src]
        if "@box:" in ref:
            box = next(b for b in v["boxes"] if b["id"] == ref.split("@box:")[1])
            pos = [p for p in box["chunks"] if p < len(ids)]
            item.update(kind="box", desc=box["description"], title=v["title"], chunk_keys=[(src, p) for p in pos] + [k for k in _ai_keys(snap, src) if snap.chunks[snap.by_source[k[0]][k[1]]].box == box["id"]],
                        tokens=sum(R.est_tokens(snap.chunks[ids[p]].text) for p in pos) + 20,
                        ranges=[(snap.chunks[ids[a]].start_ms, _end_ms(snap, src, b)) for a, b in _runs(pos)],
                        prov=_provenance("box", True))
        else:
            pos_c = next((k for k, gi in enumerate(ids) if gi == best), c.idx)
            if 0 <= pos_c < len(ids) and c.start_ms >= 0:
                lo = hi = pos_c
                while lo > 0 and snap.chunks[ids[lo - 1]].start_ms >= 0 and abs(c.start_ms - snap.chunks[ids[lo - 1]].start_ms) <= NEIGHBOR_MS:
                    lo -= 1
                while hi + 1 < len(ids) and snap.chunks[ids[hi + 1]].start_ms >= 0 and abs(snap.chunks[ids[hi + 1]].start_ms - c.start_ms) <= NEIGHBOR_MS:
                    hi += 1
                win = list(range(lo, hi + 1))
            else:
                win = [pos_c] if 0 <= pos_c < len(ids) else [c.idx]
            chunk_keys = [(src, snap.chunks[ids[k]].idx) for k in win]
            ranges = [(snap.chunks[ids[win[0]]].start_ms, _end_ms(snap, src, win[-1]))] if win and snap.chunks[ids[win[0]]].start_ms >= 0 else []
            toks = sum(R.est_tokens(snap.chunks[ids[k]].text) for k in win) + 20
            item.update(kind="segment", title=v["title"], chunk_keys=chunk_keys, tokens=toks,
                        ranges=ranges, boxes_pending=True,
                        desc=f"{v['title']} (segment; Topic Boxes not built for this video — bounded \u00b12min window)")
    return item


_X_KINDS = ("tweet", "thread", "article")
# On an identity tie the richer capture wins: an article carries the whole long
# post, a thread carries every member, a plain post is the thinnest of the three.
_X_RICHNESS = {"article": 2, "thread": 1, "tweet": 0}


def _x_identity(ref: str) -> Optional[str]:
    """The X post a ref belongs to, or None for a non-X ref.

    One long post is archived twice - as `tweet:<id>` and as `article:<id>` - and a
    thread's root is the same id as its post. All three name one source.
    """
    kind, _, rest = ref.partition(":")
    ident = rest.split("#", 1)[0]
    if kind in _X_KINDS and ident.isdigit():
        return ident
    return None


def _collapse_duplicate_sources(cand: Dict[str, Dict[str, Any]]) -> int:
    """One X post reachable under two kinds is one row, not two.

    Long posts are captured both as the post and as the article, so a manifest
    could spend two of eight rows - and ~8k tokens on pull - on identical content.
    Keep the strongest row; on a tie prefer the richer capture.
    """
    kept: Dict[str, str] = {}
    removed = 0
    for ref in list(cand):
        ident = _x_identity(ref)
        if ident is None:
            continue
        current = kept.get(ident)
        if current is None:
            kept[ident] = ref
            continue
        if (cand[ref]["raw"], _X_RICHNESS[ref.partition(":")[0]]) > \
           (cand[current]["raw"], _X_RICHNESS[current.partition(":")[0]]):
            del cand[current]
            kept[ident] = ref
        else:
            del cand[ref]
        removed += 1
    return removed


_FAMILY = {"tweet": "social", "thread": "social", "article": "article", "box": "video", "segment": "video"}
# Chunk-level kinds, as stored by the index, rolled up to the same families.
_CHUNK_FAMILY = {"tweet": "social", "youtube": "video", "article": "article"}


def _select_balanced(items: List[Dict[str, Any]], k: int) -> List[Dict[str, Any]]:
    """Take the top rows by score, but guarantee every family present is seen.

    Long video transcripts supply far more high-scoring chunks than short posts,
    so a pure score cut returned eight videos and zero posts for a question that
    174 stored posts matched. Coverage across posts, articles and video is the
    point of a manifest: an agent that only ever sees one family cannot do GTM
    work from the archive. The floor is small - it buys presence, not equal
    representation - and everything above it is still score order.
    """
    if len(items) <= k:
        return items
    by_family: Dict[str, List[Dict[str, Any]]] = {}
    for it in items:
        by_family.setdefault(_FAMILY.get(it["kind"], it["kind"]), []).append(it)
    if len(by_family) < 2:
        return items[:k]
    floor = max(1, k // len(by_family))
    chosen, taken = [], set()
    for rows in by_family.values():
        # Presence is worth a slot, junk is not: a row far below the top row is
        # context the agent has to filter out, not a missing perspective.
        for it in rows[:floor]:
            if it.get("rel", 0) < WEAK_FAMILY_REL:
                continue
            chosen.append(it)
            taken.add(id(it))
    for it in items:
        if len(chosen) >= k:
            break
        if id(it) not in taken:
            chosen.append(it)
    order = {id(it): n for n, it in enumerate(items)}
    chosen.sort(key=lambda it: order[id(it)])
    return chosen[:k]


def _chunk_order(fused: Dict[int, float], snap, limit: int = 80, per_family: int = 25) -> List[int]:
    """Ranked chunk indices: the global head, plus the head of every family.

    A long transcript contributes far more chunks than a short post, so the
    global top 80 could contain no post at all and no later stage could recover
    one - the family was unreachable before ranking even started. Every family
    therefore contributes its own best chunks as well.
    """
    order = sorted(fused, key=lambda i: -fused[i])
    head = order[:limit]
    in_head = set(head)
    taken: Dict[str, int] = {}
    extra: List[int] = []
    for i in order:
        fam = _CHUNK_FAMILY.get(snap.chunks[i].kind, snap.chunks[i].kind)
        if taken.get(fam, 0) >= per_family:
            continue
        taken[fam] = taken.get(fam, 0) + 1
        if i not in in_head:
            extra.append(i)
    return head + extra


def search(db: Any, queries: Sequence[str], *, rows_per_query: int = 8, kind: Optional[str] = None, author: Optional[str] = None,
           days: Optional[int] = None, prefer_recent: bool = True, engine: Any = None,
           author_weights: Optional[Dict[str, float]] = None) -> str:
    ensure_columns(db)
    qs = [q.strip() for q in queries if isinstance(q, str) and q.strip()][:6]
    if not qs:
        raise ValueError("Provide 1-6 non-empty queries.")
    rows_per_query = max(1, min(int(rows_per_query), 25))
    try:
        snap = get_index(db).snapshot(db)
    except IndexUnavailable as exc:
        return f"SEARCH UNAVAILABLE: {exc}\nDo not conclude the archive is empty - call again in a moment."
    mask, err = _mask(db, snap, kind, author, days)
    if err:
        return err
    eng = engine or _search.get_default_engine()
    scored = []
    for q in qs:
        fused, deg, best_sim = _score_query(snap, mask, q, eng, prefer_recent, author_weights=author_weights)
        scored.append((q, fused, _chunk_order(fused, snap), deg, best_sim))
    tids, aids, srcs, tws = set(), set(), set(), set()
    for _, _, order, _, _ in scored:
        for i in order:
            c = snap.chunks[i]
            par = c.parent if c.ai else c.source
            if par.startswith("thread:"):
                tids.add(par[7:])
            elif par.startswith("tweet:"):
                tws.add(par[6:])
                if c.thread:
                    tids.add(c.thread)
            elif par.startswith("article:"):
                aids.add(par[8:])
            elif par.startswith("youtube:"):
                srcs.add(par)
    info = _fetch_info(db, tids, aids, srcs, tws)
    seen: Dict[str, str] = {}
    out = [f"MANIFESTS for {len(qs)} queries | no passage text included | choose rows, then pull(refs=[...], budget=...)"]
    if snap.stale:
        out.append(f"INDEX STALE: the archive index could not be refreshed just now, so these results come from the last good build ({len(snap.chunks)} chunks) and may miss the newest items.")
    for qn, (q, fused, order, deg, best_sim) in enumerate(scored, 1):
        cand: Dict[str, Dict[str, Any]] = {}
        for i in order:
            c = snap.chunks[i]
            refs = []
            if c.ai:
                if c.kind == "youtube":
                    refs = [f"{c.parent}@box:{c.box}"] if c.box and any(b["id"] == c.box for b in ((info["videos"].get(c.parent) or {}).get("boxes") or [])) else []
                else:
                    refs = [c.parent]
            elif c.kind == "tweet":
                t = info["threads"].get(c.thread) if c.thread else None
                refs = [f"thread:{c.thread}" if t and len(t["members"]) >= 2 else c.source]
            elif c.kind == "article":
                refs = [c.source]
            else:
                boxes = (info["videos"].get(c.source) or {}).get("boxes")
                hit = [b for b in (boxes or []) if c.idx in b["chunks"]]
                real = [b for b in hit if not b.get("unclassified")] or hit
                refs = [f"{c.source}@box:{b['id']}" for b in real] or [c.ref]
            refs = [r for r in refs if not (r.startswith("tweet:") and (info["tweets"].get(r[6:]) or {}).get("cls") in ("ad", "story"))]
            for ref in refs:
                if ref not in cand:
                    cand[ref] = {"ref": ref, "raw": fused[i], "best": i}
        # One post captured as both a post and an article is one source, not two.
        dropped = _collapse_duplicate_sources(cand)
        items, kept_vecs, per_video = [], [], {}
        top = max((x["raw"] for x in cand.values()), default=1.0)
        # Build the whole pool, then balance it. A score-ordered cut here would
        # drop every post before the balancer ran: the question that matched 174
        # stored posts still returned eight videos.
        for x in sorted(cand.values(), key=lambda x: -x["raw"]):
            if x["ref"].startswith("youtube:") and "#" in x["ref"]:
                if per_video.get(_source_of(x["ref"]), 0) >= 2:
                    continue
                per_video[_source_of(x["ref"])] = per_video.get(_source_of(x["ref"]), 0) + 1
            it = _make_item(x["ref"], x["best"], snap, info)
            if it["kind"] in ("tweet", "thread") and snap.has_vec[x["best"]]:
                v = snap.vecs[x["best"]]
                if any(float(v @ k) > 0.93 for k in kept_vecs):
                    dropped += 1
                    continue
                kept_vecs.append(v)
            it["rel"] = round(x["raw"] / top, 2)
            it["_best_idx"] = x["best"]
            it["_raw"] = x["raw"]
            items.append(it)
        items = _select_balanced(items, rows_per_query)
        clusters = R._cluster_topics(
            [it["_best_idx"] for it in items],
            snap,
            thresh=0.82,
            scores={it["_best_idx"]: it["_raw"] for it in items},
        )
        buckets: Dict[int, deque] = {}
        for it in items:
            buckets.setdefault(it["_best_idx"], deque()).append(it)
        ordered_items: List[Dict[str, Any]] = []
        for cl in clusters:
            for idx in cl["members"]:
                if buckets.get(idx):
                    member_it = buckets[idx].popleft()
                    member_it["cluster"] = cl["label"]
                    ordered_items.append(member_it)
        for rem in items:
            rem.pop("_best_idx", None)
            rem.pop("_raw", None)
        items = ordered_items or items
        for it in items:
            _remember(it)
        quality = f" | best sem {best_sim:.2f}" if best_sim is not None else ""
        out.append(f"\nQUERY {qn}/{len(qs)}: \"{q}\" | {len(items)} rows{quality}" + (" | [semantic model unavailable: keyword only]" if deg else "") +
                   (f" | {dropped} duplicate rows hidden" if dropped else ""))
        if best_sim is not None and best_sim < WEAK_COVERAGE_SIM:
            out.append(f"  WEAK COVERAGE: best semantic similarity {best_sim:.2f} is below {WEAK_COVERAGE_SIM:.2f} - "
                       "rel is rank within this query, not match quality; reword before trusting these rows.")
        if not items:
            out.append("  (no relevant rows; try other wording, drop filters, or archive_status)")
        current_cluster = None
        for n, it in enumerate(items, 1):
            cl_label = it.get("cluster")
            if cl_label and cl_label != current_cluster:
                current_cluster = cl_label
                out.append(f"  {cl_label}")
            label = f"Q{qn}.{n}"
            same = seen.get(it["ref"])
            seen.setdefault(it["ref"], label)
            out.append(f"  {label} | rel {it['rel']} | ~{it['tokens']} tok | {LABEL[it['kind']]} | {it['author']} | {it['date']}")
            out.append(f"      ref: {it['ref']}")
            if same:
                out.append(f"      (same item as {same}; pull it once)")
                continue
            if it["kind"] in ("box", "segment"):
                out.append(f"      video: {it['title']} | at {_range_label(it['ranges'][:8])}")
            out.append(f"      desc [{it.get('prov', 'verbatim')}]: {it['desc']}")
    out.append("\nNext: pull(refs=[...]) for chosen rows; narrow(refs=[...], question=...) to re-rank what you already have.")
    return "\n".join(out)


# ----------------------------------------------------------------------
# pull
# ----------------------------------------------------------------------
def _range_label(runs: Sequence[Tuple[int, int]]) -> str:
    """Human timestamp ranges for a set of (start_ms, end_ms) runs (OF-190)."""
    return ", ".join(f"{R._mmss(a)}-{R._mmss(b)}" for a, b in runs if a is not None and b is not None)


def _provenance(kind: str, ai: bool) -> str:
    """Label a manifest row's description: AI-written summary vs verbatim (OF-187)."""
    return "AI-summary" if ai else "verbatim"


def _parse_ts(value: str) -> Optional[int]:
    """Convert M:SS / H:MM:SS (or bare seconds like '90s') to milliseconds."""
    v = (value or "").strip()
    if v.endswith("s"):
        return int(v[:-1]) * 1000 if v[:-1].isdigit() else None
    parts = v.split(":")
    if len(parts) == 2 and all(p.isdigit() for p in parts):
        return (int(parts[0]) * 60 + int(parts[1])) * 1000
    if len(parts) == 3 and all(p.isdigit() for p in parts):
        return (int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])) * 1000
    return None


def _timestamp_hit(spans: List[dict], boxes: List[dict], ts_ms: int):
    """Resolve a timestamp to (kind, id, containing_chunk_index).

    Containment is against the real chunk_spans: if the containing chunk is a
    member of a saved Topic Box, return the whole box; dead zones return the
    containing chunk (OF-186 + Littlebird rider)."""
    spans = spans or []
    idx = None
    for i, s in enumerate(spans):
        a, b = s.get("start_ms", 0), s.get("end_ms", s.get("start_ms", 0))
        if a <= ts_ms < b:
            idx = i
            break
    if idx is None:
        cands = [i for i, s in enumerate(spans) if s.get("start_ms", 0) <= ts_ms]
        idx = cands[-1] if cands else (0 if spans else None)
    for box in (boxes or []):
        if idx is not None and idx in (box.get("chunks") or []):
            return ("box", box["id"], idx)
    return ("chunk", idx, idx)


def _parse(ref: str) -> Dict[str, Any]:
    ref = (ref or "").strip()
    chunk = box = ts = anchor = None
    main = ref
    if "@box:" in main:
        main, box = main.split("@box:", 1)
    elif "#" in main:
        main, frag = main.split("#", 1)
        if "@" in frag:
            c, anchor = frag.split("@", 1)
            anchor = anchor.strip() or None
        else:
            c = frag
        chunk = int(c) if c.isdigit() else None
    elif "@" in main:
        main, t = main.split("@", 1)
        ts = _parse_ts(t)
        if ts is None:
            raise ValueError(f"Bad timestamp '@{t}' in ref '{ref}'.")
    if "#" in main:
        main, c = main.split("#", 1)
        chunk = int(c) if c.isdigit() else None
    parts = main.split(":")
    if len(parts) < 2 or parts[0] not in ("tweet", "thread", "article", "youtube") or not parts[1]:
        raise ValueError(f"Bad ref '{ref}'.")
    return {"kind": parts[0], "parts": parts[1:], "chunk": chunk, "box": box, "ts": ts, "anchor": anchor}


def _video_row(db, vid, lang=None, gen=None):
    where, params = "t.video_id=?", [vid]
    if lang is not None:
        where += " AND t.language=? AND t.is_generated=?"
        params += [lang, gen == "True"]
    return db.execute(
        "SELECT t.language, t.is_generated, t.chunk_spans, t.topic_boxes, t.box_sig IS NOT DISTINCT FROM md5(CAST(t.chunk_spans AS VARCHAR)), "
        "COALESCE(v.title,''), COALESCE(v.url,''), COALESCE(y.name,''), v.published_at FROM transcripts t LEFT JOIN videos v ON v.video_id=t.video_id "
        f"LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE {where} ORDER BY t.is_generated, t.fetched_at DESC LIMIT 1", params).fetchone()


def _expand(ids: List[int], spans: List[dict], boxes: List[dict], bid: str) -> List[int]:
    member: Dict[int, set] = {}
    for b in boxes:
        for i in b["chunks"]:
            member.setdefault(i, set()).add(b["id"])
    chosen = set(ids)
    end = lambda k: spans[k].get("end_ms", spans[k + 1].get("start_ms", 0) if k + 1 < len(spans) else spans[k].get("start_ms", 0))
    for a, b in _runs(ids):
        for origin, step in ((a, -1), (b, 1)):
            prev, k = origin, origin + step
            while 0 <= k < len(spans):
                gap = (spans[origin].get("start_ms", 0) - end(k)) if step < 0 else (spans[k].get("start_ms", 0) - end(origin))
                if gap > NEIGHBOR_MS or not ((member.get(k, set()) & member.get(prev, set())) - {bid}):
                    break
                chosen.add(k)
                prev, k = k, k + step
    return sorted(chosen)


def _render(db, ref: str, emitted: set) -> Tuple[str, str, bool, int]:
    """-> (header, body, is_whole_transcript, est_tokens). Body is ready except for budget truncation."""
    p = _parse(ref)
    k, a = p["kind"], p["parts"]
    if k == "tweet":
        r = db.execute("SELECT url, author_handle, posted_at, content_state, COALESCE(NULLIF(clean_text,''), raw_text, '') FROM tweets WHERE tweet_id=?", [a[0]]).fetchone()
        if not r:
            return ref, "(not found)", False, 5
        return f"[{ref}] X post | {r[1]} | {R._dt(r[2])} | {r[3]} | {r[0]}", r[4], False, R.est_tokens(r[4])
    if k == "thread":
        r = db.execute("SELECT members, coverage_state FROM threads WHERE thread_id=? OR root_tweet_id=?", [a[0], a[0]]).fetchone()
        if not r:
            return ref, "(not found)", False, 5
        m = json.loads(r[0]) if isinstance(r[0], str) else (r[0] or [])
        body = "\n\n".join(f"({i + 1}/{len(m)}) {x.get('text') or x.get('clean_text') or ''}" for i, x in enumerate(m))
        return f"[{ref}] X thread | {len(m)} posts | coverage {r[1]}", body, False, R.est_tokens(body)
    if k == "article":
        r = db.execute("SELECT COALESCE(title,''), url, author_handle, published_at, content_state, COALESCE(NULLIF(text,''), raw_text, ''), chunk_spans FROM articles WHERE article_id=?", [a[0]]).fetchone()
        if not r:
            return ref, "(not found)", False, 5
        body = r[5]
        if p.get("anchor") or p.get("chunk") is not None:
            art_spans = json.loads(r[6]) if isinstance(r[6], str) else (r[6] or [])
            ai_idx = R._resolve_anchor_idx(art_spans, p["chunk"], p.get("anchor"), kind="article")
            if ai_idx is not None:
                start_char = art_spans[ai_idx].get("start_char", 0)
                if start_char > 0:
                    body = body[start_char:]
        return f"[{ref}] X article | {r[0]} | {r[2]} | {R._dt(r[3])} | {r[4]} | {r[1]}", body, False, R.est_tokens(body)
    row = _video_row(db, a[0], a[1] if len(a) > 2 else None, a[2] if len(a) > 2 else None)
    if not row:
        return ref, "(no saved transcript)", False, 5
    lang, gen, spans, boxes, valid, title, url, chan, pub = row
    spans = json.loads(spans) if isinstance(spans, str) else (spans or [])
    head = f"[{ref}] YouTube | {title} | {chan} | {R._dt(pub)} | transcript {lang}{' (auto)' if gen else ''}"
    bdoc = json.loads(boxes) if isinstance(boxes, str) else boxes
    bl = (bdoc or {}).get("boxes") if valid else None
    if p["ts"] is not None:
        # OF-186: resolve timestamp against real chunk_spans; enclosing box wins,
        # dead zones fall back to the containing chunk (never "(no saved transcript)").
        hit = _timestamp_hit(spans, bl, p["ts"])
        ci = hit[2]
        if ci is not None and ci < len(spans):
            head += f" | at {_range_label([(spans[ci].get('start_ms', 0), spans[ci].get('end_ms', spans[ci].get('start_ms', 0)))])}"
        if hit[0] == "box":
            p["box"], p["chunk"] = hit[1], None
        else:
            p["box"], p["chunk"] = None, ci
    if p["chunk"] is None and p["box"] is None and p.get("anchor") is None:
        n = db.execute("SELECT length(text) FROM transcripts WHERE video_id=? AND language=? AND is_generated=?", [a[0], lang, gen]).fetchone()[0] or 0
        return head, "", True, int(n / R.CHARS_PER_TOKEN)
    src = f"youtube:{a[0]}:{lang}:{bool(gen)}"
    if p["box"] is not None:
        box = next((b for b in (bl or []) if b["id"] == p["box"]), None)
        if not box:
            return head, "(Topic Box not found or stale; pull a chunk ref or the manifest row again)", False, 20
        ids = _expand([i for i in box["chunks"] if i < len(spans)], spans, bl, box["id"])
        core = set(box["chunks"])
    else:
        ci = R._resolve_anchor_idx(spans, p["chunk"], p.get("anchor"), kind="youtube")
        if ci is not None and not bl and spans[ci].get("start_ms") is not None:
            center_ms = spans[ci]["start_ms"]
            lo = hi = ci
            while lo > 0 and spans[lo - 1].get("start_ms") is not None and abs(center_ms - spans[lo - 1]["start_ms"]) <= NEIGHBOR_MS:
                lo -= 1
            while hi + 1 < len(spans) and spans[hi + 1].get("start_ms") is not None and abs(spans[hi + 1]["start_ms"] - center_ms) <= NEIGHBOR_MS:
                hi += 1
            ids, core = list(range(lo, hi + 1)), None
        else:
            ids, core = ([ci] if ci is not None else []), None
    new = [i for i in ids if (src, i) not in emitted]
    lines = []
    for x, y in _runs(new):
        ctx = core is not None and not all(i in core for i in range(x, y + 1))
        text = " ".join(spans[i].get("text", "") for i in range(x, y + 1))
        lines.append(f"[{R._mmss(spans[x].get('start_ms', 0))}-{R._mmss(spans[y].get('end_ms', spans[y].get('start_ms', 0)))}{' +context' if ctx else ''}] {text}")
        emitted.update((src, i) for i in range(x, y + 1))
    skipped = len(ids) - len(new)
    if skipped:
        lines.append(f"({skipped} chunk(s) already shown under an earlier ref in this call were omitted)")
    body = "\n".join(lines)
    return head, body, False, R.est_tokens(body)


def list_boxes(db: Any, video_id: str) -> str:
    """Enumerate a video's saved Topic Boxes with refs and exact timestamp ranges (OF-186).

    Read-only helper over existing topic-box data. Use it when no manifest row is
    in hand; then pull(refs=[...]) the box to read the verbatim transcript.
    """
    row = _video_row(db, video_id)
    if not row:
        return f"No saved transcript for video {video_id}."
    lang, gen, spans, boxes, valid, title, url, chan, pub = row
    spans = json.loads(spans) if isinstance(spans, str) else (spans or [])
    bdoc = json.loads(boxes) if isinstance(boxes, str) else boxes
    bl = (bdoc or {}).get("boxes") if valid else None
    if not bl:
        return f"No Topic Boxes saved for video {video_id} (pull a chunk ref or the whole transcript instead)."
    base = f"youtube:{video_id}:{lang}:{bool(gen)}"
    out = [f"TOPIC BOXES | {title} | {chan} | {len(bl)} boxes | pull(refs=[...]) to read verbatim"]
    for b in bl:
        idx = [i for i in b.get("chunks", []) if i < len(spans)]
        ranges = [(spans[i].get("start_ms", 0), spans[i].get("end_ms", spans[i].get("start_ms", 0))) for i in idx]
        out.append(f"  {base}@box:{b['id']} | {b.get('description', '')} | at {_range_label(ranges)}")
    return "\n".join(out)


def pull(db: Any, refs: Sequence[str], budget: int = 8000) -> str:
    ensure_columns(db)
    refs = list(dict.fromkeys(r.strip() for r in refs if isinstance(r, str) and r.strip()))[:40]
    if not refs:
        raise ValueError("Provide at least one ref.")
    budget = max(500, min(int(budget), 30000))
    emitted: set = set()
    rendered = []
    for ref in refs:
        try:
            rendered.append((ref, *_render(db, ref, emitted)))
        except ValueError as exc:
            rendered.append((ref, f"[{ref}]", f"ERROR: {exc}", False, 5))
    remaining, left = budget, len(rendered)
    alloc: Dict[str, int] = {}
    for ref, _, _, _, cost in sorted(rendered, key=lambda r: r[4]):  # water-filling: small items are never starved
        alloc[ref] = int(min(cost, max(150, remaining / left)))
        remaining -= alloc[ref]
        left -= 1
    out, truncated = [], []
    for ref, head, body, whole, cost in rendered:
        cap = alloc[ref]
        if whole:
            body = R.read_source(db, ref, max_tokens=cap)
            body = body.split("\n", 2)[-1] if body.startswith("[YouTube]") else body
            if cost > cap:
                truncated.append(ref)
        elif cost > cap:
            body = body[:int(cap * R.CHARS_PER_TOKEN)].rsplit(" ", 1)[0] + " […truncated]"
            truncated.append(ref)
        out.append(f"{head}\n{body}")
    total = sum(min(c, alloc[r]) for r, _, _, _, c in rendered)
    head = f"PULL | {len(refs)} refs | ~{total}/{budget} tokens"
    if truncated:
        head += f" | truncated (over their share): {', '.join(truncated)}; re-pull them alone with a larger budget"
    return head + "\n\n" + "\n\n---\n\n".join(out)


# ----------------------------------------------------------------------
# narrow
# ----------------------------------------------------------------------
def narrow(db: Any, refs: Sequence[str], question: str, engine: Any = None) -> str:
    refs = list(dict.fromkeys(r.strip() for r in refs if isinstance(r, str) and r.strip()))[:60]
    if not refs or not (question or "").strip():
        raise ValueError("Provide refs and a new sub-question.")
    ensure_columns(db)
    try:
        snap = get_index(db).snapshot(db, max_age=1e9)  # in-memory only; no archive-wide search
    except IndexUnavailable as exc:
        return f"NARROW UNAVAILABLE: {exc}\nDo not conclude the archive is empty - call again in a moment."
    eng = engine or _search.get_default_engine()
    qv = eng.embed_query(question) if eng is not None else None
    terms = [t for t in dict.fromkeys(tokenize(question)) if t not in R.STOP]
    missing = [r for r in refs if r not in _CACHE]
    if missing:  # refs not seen in a manifest: build their rows with point lookups
        tids = [r[7:] for r in missing if r.startswith("thread:")]
        aids = [r[8:] for r in missing if r.startswith("article:")]
        vids = [_source_of(r) for r in missing if r.startswith("youtube:")]
        info = _fetch_info(db, tids, aids, vids, [r[6:] for r in missing if r.startswith("tweet:")])
        for r in missing:
            src = _source_of(r)
            idx = snap.by_source.get(src) or (snap.by_source.get(f"tweet:{info['threads'][r[7:]]['members'][0].get('tweet_id')}") if r.startswith("thread:") and r[7:] in info["threads"] else None)
            if idx:
                try:
                    _remember(_make_item(r, idx[0], snap, info))
                except (KeyError, StopIteration, TypeError):
                    pass
    rows = []
    for r in refs:
        it = _CACHE.get(r)
        if not it:
            rows.append({"ref": r, "sem": None, "kw": 0.0, "desc": "(not in the index; pull it directly)", "tokens": 0, "kind": "tweet", "best": r, "author": "", "date": ""})
            continue
        ids = [snap.by_source[s][p] for s, p in it["chunk_keys"] if s in snap.by_source and p < len(snap.by_source[s])]
        sem, best = None, ids[0] if ids else None
        if qv is not None and ids:
            sims = snap.vecs[ids] @ np.asarray(qv, dtype=np.float32)
            sims = np.where(snap.has_vec[ids], sims, -1.0)
            j = int(np.argmax(sims))
            sem, best = (float(sims[j]) if sims[j] > -1 else None), ids[j]
        kw = max((sum(t in snap.chunks[i].tokens for t in terms) / len(terms) for i in ids), default=0.0) if terms else 0.0
        # OF-195: a box is a citation UNIT (possibly non-contiguous ranges). Keep its
        # @box:bN identity so downstream pull/read_source/related_content still resolve it;
        # the best constituent chunk remains the score source. Segments keep the old rewrite.
        bref = r if it["kind"] == "box" else (snap.chunks[best].ref if best is not None else r)
        rows.append({**{k: it[k] for k in ("ref", "desc", "tokens", "kind", "author", "date")}, "sem": sem, "kw": round(kw, 2), "best": bref,
                     "prov": it.get("prov", "verbatim"),
                     "at": _range_label(it["ranges"][:8]) if it["kind"] in ("box", "segment") and it.get("ranges") else ""})
    rows.sort(key=lambda x: -(0.75 * (x["sem"] or 0) + 0.25 * x["kw"]))
    top_sem = max((x["sem"] for x in rows if x["sem"] is not None), default=None)
    top_kw = max((x["kw"] for x in rows), default=0.0)
    if top_sem is not None:
        verdict = ("STRONG: the answer is probably already in hand; pull the top rows." if top_sem >= 0.45 else
                   "PARTIAL: related material in hand; pull the top rows, then consider a fresh search." if top_sem >= 0.30 else
                   "WEAK: nothing in hand covers this; a fresh search() is warranted.")
    else:
        verdict = "STRONG (keyword)" if top_kw >= 0.6 else "WEAK (keyword only; semantic model unavailable): a fresh search() is likely warranted."
    out = [f"NARROW \"{question}\" | {len(rows)} refs re-scored locally | best sem {top_sem if top_sem is None else round(top_sem, 2)} kw {top_kw} | {verdict}"]
    if snap.stale:
        out.append(f"INDEX STALE: re-scored against the last good build ({len(snap.chunks)} chunks); the newest items may be missing.")
    for n, x in enumerate(rows, 1):
        sem = "n/a" if x["sem"] is None else f"{x['sem']:.2f}"
        out.append(f"  {n}. sem {sem} | kw {x['kw']} | ~{x['tokens']} tok | {LABEL.get(x['kind'], x['kind'])} | {x['author']} | {x['date']}"
                   + (f" | best at {x['at']}" if x.get("at") else ""))
        out.append(f"      ref: {x['best']}")
        out.append(f"      desc [{x.get('prov', 'verbatim')}]: {R.clip_words(x['desc'], 240)}")
    return "\n".join(out)
