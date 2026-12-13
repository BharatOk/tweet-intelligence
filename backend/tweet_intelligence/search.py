"""Search and retrieval engine for Tweet Intelligence.

Implements hybrid semantic and keyword retrieval over DuckDB without persistent FTS tables:
- EmbeddingEngine using CPU ONNX all-MiniLM-L6-v2 with 224-token
  chunks, 32-token overlap, preserving character spans and cue timings.
- resolve_author_filter matching authors by handle, name, and aliases (exact match first,
  then difflib SequenceMatcher >= 0.85 for inputs >= 4 chars, returning ambiguous candidates).
- search_content executing semantic branch (top 100) and keyword branch (top 100), combining
  via 0.7/0.3 Reciprocal Rank Fusion normalized by 1/61, applying 90-day exponential recency
  decay (unless days or historical=True is provided), and returning deduplicated, paginated items.
"""

from datetime import datetime, timezone, timedelta
import difflib
from bisect import bisect_left, bisect_right
import json
import logging
import math
import re
import threading
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import duckdb

logger = logging.getLogger("tweet_intelligence.search")

# Installed X-only negative probes peaked at 0.148; observed paraphrases exceed 0.27.
# Keyword retrieval remains available below this conservative noise floor.
MIN_SEMANTIC_SIMILARITY = 0.20

# Global singleton engine
_GLOBAL_EMBEDDING_ENGINE: Optional["EmbeddingEngine"] = None


class EmbeddingEngine:
    """Embedding and chunking engine using all-MiniLM-L6-v2 on CPU."""

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        device: str = "cpu",
        lazy: bool = False,
    ):
        self.model_name = model_name
        self.device = device
        self.model: Optional[Any] = None
        self.tokenizer: Optional[Any] = None
        self.degraded: bool = False

        if not lazy:
            self._load_model()

    def _load_model(self) -> None:
        """Load the pinned CPU model from cache or enter degraded state on failure."""
        try:
            from backend.tweet_intelligence.minilm import MiniLM, MODEL_REPO
            if self.device != 'cpu' or self.model_name not in ('all-MiniLM-L6-v2', MODEL_REPO):
                raise ValueError('Only CPU all-MiniLM-L6-v2 is supported.')
            self.model = MiniLM()
            self.tokenizer = self.model.tokenizer
            self.degraded = False
        except Exception as exc:
            logger.warning(
                "EmbeddingEngine failed to load model '%s': %s. Entering degraded mode.",
                self.model_name,
                exc,
            )
            self.model = None
            self.tokenizer = None
            self.degraded = True

    def chunk_text(
        self,
        text: str,
        cues: Optional[List[Dict[str, Any]]] = None,
        max_tokens: int = 224,
        overlap: int = 32,
    ) -> List[Dict[str, Any]]:
        """Split text at max_tokens word pieces with overlap, retaining character spans and cue timings."""
        if not text:
            return []

        # If tokenizer is unavailable, use word-based chunking fallback
        if self.tokenizer is None:
            return self._fallback_chunk_text(text, cues, max_tokens, overlap)

        try:
            encoded = self.tokenizer(text, return_offsets_mapping=True, add_special_tokens=False)
            input_ids = encoded["input_ids"]
            offsets = encoded["offset_mapping"]
        except Exception as exc:
            logger.warning("Tokenizer failed on text (%s): falling back to word chunking.", exc)
            return self._fallback_chunk_text(text, cues, max_tokens, overlap)

        if not input_ids:
            return []

        cue_index = self._index_cues(cues, text) if cues else None
        step = max(1, max_tokens - overlap)
        chunks: List[Dict[str, Any]] = []
        start_idx = 0

        while start_idx < len(input_ids):
            end_idx = min(start_idx + max_tokens, len(input_ids))
            span_start = offsets[start_idx][0]
            span_end = offsets[end_idx - 1][1]
            chunk_text = text[span_start:span_end]

            chunk_info: Dict[str, Any] = {
                "chunk_index": len(chunks),
                "start_token": start_idx,
                "end_token": end_idx,
                "start_char": span_start,
                "end_char": span_end,
                "text": chunk_text,
            }

            # Map cue timings if transcript cues are available
            if cues:
                overlapping_cues = self._find_overlapping_cues(cues, span_start, span_end, text, cue_index)
                if overlapping_cues:
                    chunk_info["start_ms"] = min(c.get("start_ms", int(c.get("start", 0) * 1000)) for c in overlapping_cues)
                    chunk_info["end_ms"] = max(
                        c.get("end_ms", int((c.get("start", 0) + c.get("duration", 0)) * 1000))
                        for c in overlapping_cues
                    )

            chunks.append(chunk_info)
            if end_idx == len(input_ids):
                break
            start_idx += step

        return chunks

    def _fallback_chunk_text(
        self,
        text: str,
        cues: Optional[List[Dict[str, Any]]] = None,
        max_words: int = 224,
        overlap: int = 32,
    ) -> List[Dict[str, Any]]:
        """Fallback word-based chunker if HuggingFace tokenizer is unavailable."""
        words = list(re.finditer(r"\S+", text))
        if not words:
            return []

        cue_index = self._index_cues(cues, text) if cues else None
        step = max(1, max_words - overlap)
        chunks: List[Dict[str, Any]] = []
        start_idx = 0

        while start_idx < len(words):
            end_idx = min(start_idx + max_words, len(words))
            span_start = words[start_idx].start()
            span_end = words[end_idx - 1].end()
            chunk_text = text[span_start:span_end]

            chunk_info: Dict[str, Any] = {
                "chunk_index": len(chunks),
                "start_token": start_idx,
                "end_token": end_idx,
                "start_char": span_start,
                "end_char": span_end,
                "text": chunk_text,
            }
            if cues:
                overlapping_cues = self._find_overlapping_cues(cues, span_start, span_end, text, cue_index)
                if overlapping_cues:
                    chunk_info["start_ms"] = min(c.get("start_ms", int(c.get("start", 0) * 1000)) for c in overlapping_cues)
                    chunk_info["end_ms"] = max(
                        c.get("end_ms", int((c.get("start", 0) + c.get("duration", 0)) * 1000))
                        for c in overlapping_cues
                    )

            chunks.append(chunk_info)
            if end_idx == len(words):
                break
            start_idx += step

        return chunks

    def _index_cues(self, cues: List[Dict[str, Any]], full_text: str) -> Tuple[List[int], List[int]]:
        """Locate ordered cue spans once, preserving the source fallback rules."""
        starts, ends = [], []
        char_pos = 0
        for cue in cues:
            cue_text = cue.get("text", "")
            idx = full_text.find(cue_text, char_pos)
            if idx != -1:
                c_start = idx
                c_end = idx + len(cue_text)
                char_pos = c_end
            else:
                c_start = char_pos
                c_end = char_pos + len(cue_text)
                char_pos = c_end + 1

            starts.append(c_start)
            ends.append(c_end)

        return starts, ends

    def _find_overlapping_cues(
        self,
        cues: List[Dict[str, Any]],
        span_start: int,
        span_end: int,
        full_text: str,
        cue_index: Optional[Tuple[List[int], List[int]]] = None,
    ) -> List[Dict[str, Any]]:
        """Find cues whose ordered character spans overlap the chunk."""
        starts, ends = cue_index if cue_index is not None else self._index_cues(cues, full_text)
        return cues[bisect_right(ends, span_start):bisect_left(starts, span_end)]

    def embed_chunks(self, chunks: List[Dict[str, Any]]) -> List[List[float]]:
        """Embed list of chunk dictionaries, returning list of normalized 384-dim float arrays."""
        if not chunks:
            return []
        if self.model is None:
            self.degraded = True
            return []
        texts = [c["text"] for c in chunks]
        try:
            embeddings = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            result = [list(map(float, emb)) for emb in embeddings]
        except Exception as exc:
            logger.warning("Content encoding failed; source retained without vectors: %s", exc)
            self.degraded = True
            return []
        self.degraded = False
        return result

    def embed_query(self, query: str) -> Optional[np.ndarray]:
        """Embed query string, returning normalized 384-dim numpy float array or None if degraded."""
        if not query:
            return None
        if self.model is None:
            self.degraded = True
            return None
        try:
            emb = self.model.encode([query], normalize_embeddings=True, show_progress_bar=False)[0]
            result = np.array(emb, dtype=np.float32)
        except Exception as exc:
            logger.warning("Query encoding failed; using keyword retrieval: %s", exc)
            self.degraded = True
            return None
        self.degraded = False
        return result


_ENGINE_LOCK = threading.Lock()


def get_default_engine() -> EmbeddingEngine:
    """Get or create singleton EmbeddingEngine."""
    global _GLOBAL_EMBEDDING_ENGINE
    if _GLOBAL_EMBEDDING_ENGINE is None:
        with _ENGINE_LOCK:
            if _GLOBAL_EMBEDDING_ENGINE is None:
                _GLOBAL_EMBEDDING_ENGINE = EmbeddingEngine()
    return _GLOBAL_EMBEDDING_ENGINE


def set_default_engine(engine: Optional[EmbeddingEngine]) -> None:
    """Set or override singleton EmbeddingEngine (useful for unit tests)."""
    global _GLOBAL_EMBEDDING_ENGINE
    _GLOBAL_EMBEDDING_ENGINE = engine


def generate_content_embeddings(
    text: str,
    cues: Optional[List[Dict[str, Any]]] = None,
    engine: Optional[EmbeddingEngine] = None,
    fallback_text: Optional[str] = None,
) -> Tuple[List[List[float]], List[Dict[str, Any]], str]:
    """Split text into 224-token chunks and compute 384-dimensional normalized vector embeddings.

    Returns:
        Tuple of (embeddings, chunk_spans, model_name).
        embeddings: List[List[float]] with 384 dimensions per chunk.
        chunk_spans: List[Dict[str, Any]] with chunk metadata and character/token spans.
        model_name: Name of embedding model (e.g. 'all-MiniLM-L6-v2').
    """
    model_name = getattr(engine, "model_name", "all-MiniLM-L6-v2")
    embed_text = text or ""
    if not embed_text.strip():
        # Metadata is not source text; its offsets cannot refer to this parent.
        return [], [], model_name
    if engine is None:
        engine = get_default_engine()
        model_name = engine.model_name

    chunks = None
    if cues:
        # Transcripts: topic-honest semantic chunks; None (no embedder/cues) => legacy fixed-size chunking below.
        try:
            try:
                from backend.tweet_intelligence.semantic_chunking import semantic_chunk_transcript
            except (ImportError, ModuleNotFoundError):
                from tweet_intelligence.semantic_chunking import semantic_chunk_transcript
            chunks = semantic_chunk_transcript(embed_text, cues, engine)
        except Exception as exc:
            logger.warning("Semantic chunking failed (%s); using fixed-size chunks.", exc)
    if not chunks:
        chunks = engine.chunk_text(embed_text, cues=cues)
    if not chunks:
        chunks = [{
            "chunk_index": 0,
            "start_token": 0,
            "end_token": 1,
            "start_char": 0,
            "end_char": len(embed_text),
            "text": embed_text,
        }]

    embs = engine.embed_chunks(chunks)
    if embs:
        for emb in embs:
            if len(emb) != 384:
                raise ValueError(f"Embedding dimension mismatch: expected 384, got {len(emb)}")

    return embs, chunks, model_name



def resolve_author_filter(db: Any, author_input: str) -> Dict[str, Any]:
    """Resolve author input against authors table: handle, name, and aliases.

    Matches after casefolding and stripping '@'.
    1. Exact match first.
    2. If none, uses difflib.SequenceMatcher with ratio >= 0.85 on inputs >= 4 chars.
    3. If multiple matches found: returns {"ambiguous": True, "candidates": [handle1, handle2]}.
    4. If exactly one match: returns {"ambiguous": False, "author_id": author_id}.
    5. If none found: returns {"ambiguous": False, "author_id": None}.
    """
    if not author_input or not isinstance(author_input, str):
        return {"ambiguous": False, "author_id": None}

    clean_input = author_input.lstrip("@").strip().lower()
    if not clean_input:
        return {"ambiguous": False, "author_id": None}

    # Query all authors
    rows = db.execute("SELECT author_id, handle, name, aliases FROM authors").fetchall()
    if not rows:
        return {"ambiguous": False, "author_id": None}

    authors = []
    for r in rows:
        author_id, handle, name, raw_aliases = r[0], r[1], r[2], r[3]
        clean_handle = (handle or "").lstrip("@").strip().lower()
        clean_name = (name or "").strip().lower()
        aliases_list = []
        if raw_aliases:
            if isinstance(raw_aliases, str):
                try:
                    aliases_list = json.loads(raw_aliases)
                except Exception:
                    aliases_list = []
            elif isinstance(raw_aliases, list):
                aliases_list = list(raw_aliases)
        clean_aliases = [str(a).lstrip("@").strip().lower() for a in aliases_list]

        authors.append({
            "author_id": author_id,
            "handle": handle or "",
            "clean_handle": clean_handle,
            "name": name or "",
            "clean_name": clean_name,
            "aliases": clean_aliases,
        })

    # 1. Exact match check
    exact_matches = []
    for a in authors:
        if (
            clean_input == a["clean_handle"]
            or clean_input == a["clean_name"]
            or clean_input in a["aliases"]
        ):
            exact_matches.append(a)

    if len(exact_matches) == 1:
        return {"ambiguous": False, "author_id": exact_matches[0]["author_id"]}
    elif len(exact_matches) > 1:
        # Multiple rows can share one handle (duplicate author_ids). If every exact match is
        # the same handle, the input is not actually ambiguous - collapse to those ids
        # instead of dead-ending the UI's "enter the suggested handle" guidance.
        handles = {a["clean_handle"] for a in exact_matches}
        if len(handles) == 1:
            return {
                "ambiguous": False,
                "author_id": exact_matches[0]["author_id"],
                "author_ids": [a["author_id"] for a in exact_matches],
            }
        candidates = sorted(list({a["handle"] or a["name"] for a in exact_matches}))
        return {"ambiguous": True, "candidates": candidates, "error": "AMBIGUOUS_AUTHOR"}

    # 2. Fuzzy match with difflib SequenceMatcher >= 0.85 on inputs >= 4 chars
    if len(clean_input) >= 4:
        fuzzy_matches = []
        for a in authors:
            targets = [a["clean_handle"], a["clean_name"]] + a["aliases"]
            best_ratio = 0.0
            for t in targets:
                if t:
                    ratio = difflib.SequenceMatcher(None, clean_input, t).ratio()
                    if ratio > best_ratio:
                        best_ratio = ratio

            if best_ratio >= 0.85:
                fuzzy_matches.append(a)

        if len(fuzzy_matches) == 1:
            return {"ambiguous": False, "author_id": fuzzy_matches[0]["author_id"]}
        elif len(fuzzy_matches) > 1:
            candidates = sorted(list({a["handle"] or a["name"] for a in fuzzy_matches}))
            return {"ambiguous": True, "candidates": candidates, "error": "AMBIGUOUS_AUTHOR"}

    return {"ambiguous": False, "author_id": None}


def _deduplicate_sources(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """A root tweet and its thread share an X identity; other source kinds do not."""
    sources = {}
    for item in items:
        family = 'tweet' if item['kind'] == 'thread' else item['kind']
        key = (family, item['canonical_id'])
        previous = sources.get(key)
        if previous is None:
            sources[key] = item
            continue
        winner = max((previous, item), key=lambda row: (
            row['final_score'], bool(row.get('thread_nodes')),
            (row.get('rank_components', {}).get('semantic_similarity') or 0.0) if family == 'youtube' else 0.0,
        ))
        if family != 'youtube':
            winner['unread_media'] = bool(previous['unread_media'] or item['unread_media'])
        sources[key] = winner
    return list(sources.values())


def _indexed_source_scores(db: Any, q_emb: Any) -> Optional[Dict[str, Tuple[float, int, str]]]:
    """Best stored-chunk cosine per source, taken from the in-memory chunk index.

    Returns ``{chunk.source: (similarity, chunk_idx, chunk_text)}`` across tweets,
    articles, and youtube transcripts in one matrix-vector product, avoiding DuckDB
    buffer pool thrash on nested ``FLOAT[384][]`` and ``chunk_spans`` JSON columns.
    Returns ``None`` when the index is unavailable or empty so callers can fall
    back to SQL embeddings and spans.
    """
    try:
        from backend.tweet_intelligence.vector_index import get_index
    except ImportError:  # pragma: no cover - installed layout
        from tweet_intelligence.vector_index import get_index
    try:
        snapshot = get_index(db).snapshot(db)
    except Exception as exc:  # keyword ranking / SQL fallback must still work
        logger.warning('Archive vector index unavailable: %s: %s', type(exc).__name__, exc)
        return None
    if not snapshot.chunks:
        logger.warning('Archive vector index is empty; falling back from indexed scores.')
        return None
    scores = snapshot.vecs @ q_emb
    best: Dict[str, Tuple[float, int, str]] = {}
    for position, chunk in enumerate(snapshot.chunks):
        if chunk.ai or chunk.kind not in ('tweet', 'article', 'youtube') or not snapshot.has_vec[position]:
            continue
        score = float(scores[position])
        current = best.get(chunk.source)
        if current is None or score > current[0]:
            best[chunk.source] = (score, chunk.idx, chunk.text)
    if not best:
        youtube = int((snapshot.kind == 'youtube').sum())
        embedded = int(snapshot.has_vec[snapshot.kind == 'youtube'].sum())
        logger.warning('Archive vector index produced no scores: %d chunks, %d youtube, %d embedded.',
                       len(snapshot.chunks), youtube, embedded)
    return best


BRANCH_SLOTS = 100
# Every kind present keeps this share of a branch's slots before the rest fill
# in score order. Small on purpose: it buys coverage, not equal representation.
BRANCH_FLOOR_DIVISOR = 5


def _branch_ranks(keys: Any, candidates: Dict[str, Dict[str, Any]]) -> Dict[str, int]:
    """Rank one retrieval branch, guaranteeing every kind present a few slots.

    A kind with many long documents used to consume every slot in score order,
    so the other kinds got no rank at all and never reached the fusion step:
    asking about deliverability returned 20 videos and zero tweets against
    1,293 stored tweets. The leftovers still fill in score order, so a balanced
    archive uses all BRANCH_SLOTS.
    """
    # Alternate caption tracks do not consume separate video ranks/slots.
    ordered, keys_by_source = [], {}
    for key in keys:
        item = candidates[key]
        source = ('youtube', item['canonical_id']) if item['kind'] == 'youtube' else key
        if source in keys_by_source:
            keys_by_source[source].append(key)
            continue
        keys_by_source[source] = [key]
        ordered.append((source, item['kind']))

    kinds = {kind for _, kind in ordered}
    floor = max(2, BRANCH_SLOTS // (max(1, len(kinds)) * BRANCH_FLOOR_DIVISOR))
    chosen, taken, deferred = [], {}, []
    for source, kind in ordered:
        if taken.get(kind, 0) < floor:
            taken[kind] = taken.get(kind, 0) + 1
            chosen.append(source)
        else:
            deferred.append(source)
    for source in deferred:
        if len(chosen) >= BRANCH_SLOTS:
            break
        chosen.append(source)

    ranks = {}
    for position, source in enumerate(chosen, start=1):
        for key in keys_by_source[source]:
            ranks[key] = position
    return ranks


def _table_columns(db: Any, table: str) -> set[str]:
    """Return column names for a table without raising on minimal mock DBs."""
    try:
        return {str(row[0]) for row in db.execute(
            "SELECT column_name FROM duckdb_columns() WHERE table_name = ?", [table]
        ).fetchall()}
    except Exception:
        return set()


def _author_weight(weights: Optional[Dict[str, Any]], author_id: Any = None, author: Any = None) -> float:
    """Return clamped [0.25, 4.0] opt-in boost multiplier; 1.0 when unset or invalid."""
    if not weights or not isinstance(weights, dict):
        return 1.0
    raw_val = None
    if author_id is not None and str(author_id) in weights:
        raw_val = weights[str(author_id)]
    else:
        handle = str(author or "").strip().lstrip("@").lower()
        if handle:
            for key, val in weights.items():
                if str(key).strip().lstrip("@").lower() == handle:
                    raw_val = val
                    break
    if raw_val is None or isinstance(raw_val, bool):
        return 1.0
    try:
        val = float(raw_val)
    except (TypeError, ValueError):
        return 1.0
    if not math.isfinite(val) or val < 0:
        return 1.0
    return max(0.25, min(4.0, val))


def search_content(
    db: Any,
    query: str,
    kind: Optional[str] = None,
    author: Optional[str] = None,
    days: Optional[int] = None,
    historical: bool = False,
    limit: int = 50,
    offset: int = 0,
    engine: Optional[EmbeddingEngine] = None,
    allow_empty: bool = False,
    capture_status: Optional[str] = None,
    author_weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Execute hybrid semantic + keyword retrieval across DuckDB tables.

    - Validates query length <= 1000 chars, days 1-36500.
    - Resolves author if provided; handles ambiguity.
    - Semantic branch: cosine similarity between query embedding and stored chunk embeddings (top 100).
    - Keyword branch: parameterized whole-word / phrase scan across clean_text, text, raw_text (top 100).
    - Rank fusion: fused_score = 0.7 / (60 + semantic_rank) + 0.3 / (60 + keyword_rank), normalized by 1/61.
    - Recency weighting: 0.9 * normalized + 0.1 * exp(-ln(2)*age/90) only when neither days nor historical=True.
    - Deduplicates, sorts ties by date desc then ID asc, applies LIMIT / OFFSET.
    - Returns items with matched spans, source URL, date, capture status, rank components, warnings.
    """
    if not allow_empty and (query is None or not isinstance(query, str) or len(query.strip()) == 0):
        raise ValueError("Query string cannot be empty.")
    if query and len(query) > 1000:
        raise ValueError("Query exceeds maximum length of 1000 characters.")
    if days is not None and not (1 <= days <= 36500):
        raise ValueError("Days must be between 1 and 36500.")
    if capture_status is not None and (not isinstance(capture_status, str) or capture_status not in ('complete', 'partial', 'preview', 'unavailable', 'failed')):
        raise ValueError("Capture status must be complete, partial, preview, unavailable, or failed.")

    limit = max(1, min(limit, 100))
    offset = max(0, offset)

    engine = engine or get_default_engine()
    now_utc = datetime.now(timezone.utc)

    # 1. Author resolution
    author_id: Optional[str] = None
    author_ids: Optional[list] = None
    if author:
        resolved = resolve_author_filter(db, author)
        if resolved.get("ambiguous"):
            return {
                "ambiguous": True,
                "error": "AMBIGUOUS_AUTHOR",
                "candidates": resolved.get("candidates", []),
                "items": [],
                "total": 0,
                "limit": limit,
                "offset": offset,
                "degraded": engine.degraded,
                "query": query,
            }
        author_id = resolved.get("author_id")
        author_ids = resolved.get("author_ids") or ([author_id] if author_id else None)
        if author_id is None:
            # Author filter specified but author not found -> empty result
            return {
                "ambiguous": False,
                "items": [],
                "total": 0,
                "limit": limit,
                "offset": offset,
                "degraded": engine.degraded,
                "query": query,
            }

    # 2. Date cutoff
    cutoff_dt: Optional[datetime] = None
    if days is not None:
        cutoff_dt = now_utc - timedelta(days=days)

    # 3. Determine sources to search
    normalized_kind = (kind or "").strip().lower()
    include_tweets = normalized_kind in ("", "all", "tweet", "tweets")
    include_threads = normalized_kind in ("", "all", "thread", "threads")
    include_articles = normalized_kind in ("", "all", "article", "articles")
    include_youtube = normalized_kind in ("", "all", "transcript", "transcripts", "youtube", "video", "videos")

    candidates: Dict[str, Dict[str, Any]] = {}
    semantic_scores: Dict[str, Tuple[float, int]] = {}
    q_emb = engine.embed_query(query) if query and query.strip() else None
    indexed_scores = _indexed_source_scores(db, q_emb) if (
        q_emb is not None and (include_tweets or include_articles or include_youtube)
    ) else None

    exact_phrase = (query or "").strip().lower()
    phrase_regex = re.compile(r"(?<!\w)" + re.escape(exact_phrase) + r"(?!\w)", re.IGNORECASE)
    # Case-insensitive substring search for snippet positioning: same first
    # occurrence as lower().find(...) without copying/lowering the whole text.
    phrase_substring_re = re.compile(re.escape(exact_phrase), re.IGNORECASE) if exact_phrase else None
    query_words = [w.lower() for w in re.findall(r"\b\w+\b", query or "") if len(w) >= 2]
    if not query_words and exact_phrase:
        query_words = [exact_phrase]

    # One scan of each source, not one per query word. Measured live: a 30-word query
    # over the transcripts took 28.4 s (1 word 7.4 s, 12 words 16.5 s, 30 words
    # 28.4 s) while the extension aborts a search at 30 s, so a longer query was
    # answered by a timeout. A single alternation over the same whole-word patterns
    # is one pass and produces the same counts.
    unique_words = list(dict.fromkeys(query_words))
    word_union = (re.compile(r"\b(?:" + "|".join(re.escape(w) for w in unique_words) + r")\b", re.IGNORECASE)
                  if unique_words else None)

    keyword_scored_items: List[Tuple[str, int, int, int, int, Optional[datetime]]] = []
    # (key, tier, exact_count, word_hits, total_occurrences, date)
    # Tier 1 = exact phrase match
    # Tier 2 = whole-word match


    def add_candidate(key: str, item: Dict[str, Any]) -> None:
        if capture_status is not None and item['capture_status'] != capture_status:
            return
        # Keep only the score/span needed for ranking, never archive-wide vectors.
        embs = item.pop('embeddings', None)
        spans = item.pop('chunk_spans', [])
        semantic = item.pop('semantic', None)
        if semantic is not None:
            # Score already computed from the in-memory chunk index (no SQL vectors).
            max_sim, best_idx = semantic[0], semantic[1]
            if max_sim >= MIN_SEMANTIC_SIMILARITY:
                semantic_scores[key] = (max_sim, 0)
                if len(semantic) >= 3 and semantic[2] and not spans:
                    item['chunk_spans'] = [{'text': semantic[2]}]
                else:
                    item['chunk_spans'] = spans[best_idx:best_idx + 1]
        elif q_emb is not None and embs is not None and len(embs) > 0:
            try:
                arr = np.array(embs, dtype=np.float32)
                if arr.ndim == 2 and arr.shape[1] == 384:
                    norms = np.linalg.norm(arr, axis=1, keepdims=True)
                    norms[norms == 0] = 1.0
                    sims = np.dot(arr / norms, q_emb)
                    best_idx = int(np.argmax(sims))
                    max_sim = float(sims[best_idx])
                    if max_sim >= MIN_SEMANTIC_SIMILARITY:
                        semantic_scores[key] = (max_sim, 0)
                        item['chunk_spans'] = spans[best_idx:best_idx + 1]
            except Exception as exc:
                logger.debug('Error computing cosine similarity for item %s: %s', key, exc)
        search_txt = item.pop("search_text", "")
        if search_txt and exact_phrase:
            counts: Dict[str, int] = {}
            if word_union is not None:
                for match in word_union.finditer(search_txt):
                    hit = match.group().lower()
                    counts[hit] = counts.get(hit, 0) + 1
            # Counted per query word, so a repeated word still counts twice, exactly
            # as the per-word scan did.
            word_hits = sum(1 for w in query_words if counts.get(w))
            total_occurrences = sum(counts.get(w, 0) for w in query_words)
            # Exact-phrase occurrences imply every query word is present, so the
            # phrase pass only runs when the union pass found them all. The count
            # itself is unchanged (same regex over the same text).
            exact_count = (len(phrase_regex.findall(search_txt))
                           if all(counts.get(w) for w in unique_words) else 0)

            if exact_count > 0:
                tier = 1
                keyword_scored_items.append((key, tier, exact_count, word_hits, total_occurrences, item.get("date")))
            elif word_hits > 0:
                tier = 2
                keyword_scored_items.append((key, tier, 0, word_hits, total_occurrences, item.get("date")))

        parent = item.get("clean_text") or item.get("raw_text") or ""
        _m = phrase_substring_re.search(parent) if phrase_substring_re is not None else None
        match_pos = _m.start() if _m else -1
        item['keyword_snippet'] = (
            parent[max(0, match_pos - 40):match_pos + len(exact_phrase) + 80]
            if match_pos != -1 else parent[:200]
        )
        # Complete parents remain in storage; candidate ranking needs excerpts only.
        item['clean_text'] = (item.get('clean_text') or '')[:200]
        item['raw_text'] = (item.get('raw_text') or '')[:200]
        candidates[key] = item

    def iter_rows(sql: str, parameters=None):
        # Listing/keyword-only retrieval does not need to deserialize vectors.
        if q_emb is None:
            sql = re.sub(r'\b(?:t\.)?embeddings,', 'NULL AS embeddings,', sql)
            sql = re.sub(r'\b(?:t\.)?chunk_spans\b', 'NULL AS chunk_spans', sql)
        if not query or not query.strip():
            # A listing only needs the same200character excerpt it returns.
            sql = re.sub(r'\b(t\.text|clean_text|raw_text|text)\b',
                         lambda match: f"substring({match.group()}, 1, 200) AS {match.group().split('.')[-1]}", sql)
        result = db.execute(sql, parameters)
        try:
            while batch := result.fetchmany(8):
                yield from batch
        finally:
            result.close()

    # Fetch tweets
    if include_tweets:
        tw_cols = _table_columns(db, "tweets")
        emb_col = "NULL AS embeddings, NULL AS chunk_spans" if indexed_scores is not None else "embeddings, chunk_spans"
        ai_sum_col = "ai_summary" if "ai_summary" in tw_cols else "NULL AS ai_summary"
        ai_cls_col = "ai_class" if "ai_class" in tw_cols else "NULL AS ai_class"
        sql = f"""
        SELECT tweet_id, url, author_id, author_handle, author_name,
               clean_text, raw_text, posted_at, media, content_state,
               {emb_col}, model_name, {ai_sum_col}, {ai_cls_col}
        FROM tweets
        """
        rows = iter_rows(sql)
        for r in rows:
            t_id, url, a_id, handle, name, clean_txt, raw_txt, posted, media_raw, state, embs, spans, model_name, ai_summary, ai_class = r
            if author_ids and a_id not in author_ids:
                continue
            if cutoff_dt and (posted is None or posted < cutoff_dt):
                continue

            media_list = []
            if media_raw:
                if isinstance(media_raw, str):
                    try:
                        media_list = json.loads(media_raw)
                    except Exception:
                        pass
                elif isinstance(media_list, list):
                    media_list = media_raw

            spans_list = []
            if spans:
                if isinstance(spans, str):
                    try:
                        spans_list = json.loads(spans)
                    except Exception:
                        pass
                elif isinstance(spans, list):
                    spans_list = spans

            has_unread_media = bool(media_list)
            semantic = indexed_scores.get(f"tweet:{t_id}") if (indexed_scores is not None and model_name == engine.model_name) else None

            add_candidate(f"tweet:{t_id}", {
                "id": t_id,
                "canonical_id": t_id,
                "kind": "tweet",
                "url": url,
                "author": handle or name or "unknown",
                "author_id": a_id,
                "clean_text": clean_txt or "",
                "raw_text": raw_txt or "",
                "search_text": clean_txt or raw_txt or "",
                "date": posted,
                "capture_status": state or "complete",
                "semantic": semantic,
                "embeddings": embs if (indexed_scores is None and model_name == engine.model_name) else None,
                "chunk_spans": spans_list,
                "unread_media": has_unread_media,
                "ai_summary": ai_summary or None,
                "ai_class": ai_class or None,
                "warnings": [f"Capture state: {state}"] if state != "complete" else [],
            })

    # Thread results come from stored thread records only. A thread row is the
    # authoritative source for thread identity and traversal coverage; tweets
    # are used only for root metadata when that root was also stored.
    if include_threads:
        th_cols = _table_columns(db, "threads")
        th_ai_col = "th.ai_summary" if "ai_summary" in th_cols else "NULL AS ai_summary"
        member_vectors = {}
        compatible_tweet_ids = (
            {str(r[0]) for r in db.execute("SELECT tweet_id FROM tweets WHERE model_name = ?", [engine.model_name]).fetchall()}
            if q_emb is not None and indexed_scores is not None else None
        )
        rows = db.execute(
            f"""
            SELECT th.thread_id, th.root_tweet_id, th.members, th.coverage_state,
                   th.coverage, th.updated_at, tw.url, tw.author_id,
                   tw.author_handle, tw.author_name, tw.clean_text, tw.posted_at, tw.media,
                   {th_ai_col}
            FROM threads th
            LEFT JOIN tweets tw ON tw.tweet_id = th.root_tweet_id
            """
        ).fetchall()
        for row in rows:
            (thread_id, root_tweet_id, members_raw, coverage_state, coverage_raw,
             updated_at, url, a_id, handle, name, root_text, posted, root_media, th_ai_summary) = row
            if author_ids and a_id not in author_ids:
                continue
            thread_date = posted  # Archive update time is not a source publication date.
            if cutoff_dt and (thread_date is None or thread_date < cutoff_dt):
                continue

            def _json_value(value: Any, fallback: Any) -> Any:
                if isinstance(value, str):
                    try:
                        return json.loads(value)
                    except Exception:
                        return fallback
                return value if value is not None else fallback

            members = _json_value(members_raw, [])
            members = members if isinstance(members, list) else []
            unread_media = bool(_json_value(root_media, [])) or any(
                isinstance(member, dict) and bool(_json_value(member.get('media'), [])) for member in members
            )
            coverage = _json_value(coverage_raw, {})
            coverage = coverage if isinstance(coverage, dict) else {}
            thread_nodes = []
            for index, member in enumerate(members):
                if not isinstance(member, dict):
                    continue
                member_id = member.get("tweet_id") or member.get("id")
                text = member.get("text") or member.get("clean_text") or ""
                if not member_id and not text:
                    continue
                thread_nodes.append({
                    "id": str(member_id or f"{thread_id}:{index}"),
                    "ordinal": int(member.get("ordinal", index) or 0),
                    "parent_id": member.get("parent_tweet_id") or member.get("parent_id"),
                    "author_handle": (member.get("author_handle") or handle or "unknown").lstrip("@"),
                    "text": text,
                    "url": member.get("url") or "",
                })
            if not thread_nodes and root_text:
                thread_nodes.append({
                    "id": str(root_tweet_id), "ordinal": 0, "author_handle": (handle or "unknown").lstrip("@"),
                    "text": root_text, "url": url or "",
                })
            thread_text = "\n".join(node["text"] for node in thread_nodes if node.get("text"))
            thread_semantic = None
            thread_embeddings, thread_spans = [], []
            if q_emb is not None and indexed_scores is not None:
                for node in thread_nodes:
                    nid = node['id']
                    if compatible_tweet_ids is not None and nid not in compatible_tweet_ids:
                        continue
                    entry = indexed_scores.get(f"tweet:{nid}")
                    if entry is not None and (thread_semantic is None or entry[0] > thread_semantic[0]):
                        thread_semantic = entry
            else:
                member_vectors.clear()
                if q_emb is not None:
                    member_ids = list(dict.fromkeys(node['id'] for node in thread_nodes))
                    for start in range(0, len(member_ids), 8):
                        ids = member_ids[start:start + 8]
                        for tweet_id, vectors, spans in iter_rows(
                            f"SELECT tweet_id, embeddings, chunk_spans FROM tweets WHERE tweet_id IN ({','.join('?' for _ in ids)}) AND model_name = ?",
                            [*ids, engine.model_name],
                        ):
                            member_vectors[str(tweet_id)] = (vectors, spans)
                char_offset = 0
                for node in thread_nodes:
                    vectors, spans_raw = member_vectors.get(node['id'], ([], []))
                    spans = _json_value(spans_raw, [])
                    for index, vector in enumerate(vectors or []):
                        span = spans[index] if index < len(spans) and isinstance(spans[index], dict) else {'text': node['text'], 'start_char': 0, 'end_char': len(node['text'])}
                        thread_embeddings.append(vector)
                        thread_spans.append({**span, 'tweet_id': node['id'], 'start_char': char_offset + span.get('start_char', 0), 'end_char': char_offset + span.get('end_char', len(node['text']))})
                    if node['text']:
                        char_offset += len(node['text']) + 1
            state = str(coverage_state or "unknown")
            capture_state = "complete" if state == "complete" else "partial"
            warnings = [] if state == "complete" else [f"Thread coverage: {state}"]
            if coverage:
                warnings.append(f"Coverage details: {json.dumps(coverage, sort_keys=True)}")
            add_candidate(f"thread:{thread_id}", {
                "id": str(thread_id), "canonical_id": str(thread_id), "kind": "thread",
                "url": url or (f"https://x.com/i/status/{root_tweet_id}" if root_tweet_id else ""),
                "author": handle or name or "unknown", "author_id": a_id,
                "clean_text": thread_text, "raw_text": thread_text, "search_text": thread_text,
                "date": thread_date, "capture_status": capture_state,
                "semantic": thread_semantic,
                "embeddings": thread_embeddings, "chunk_spans": thread_spans, "unread_media": unread_media,
                "warnings": warnings, "thread_nodes": thread_nodes,
                "coverage_state": state,
                "ai_summary": th_ai_summary or None,
            })
        del member_vectors

    # Fetch articles
    if include_articles:
        art_cols = _table_columns(db, "articles")
        art_ai_col = "ai_summary" if "ai_summary" in art_cols else "NULL AS ai_summary"
        emb_col = "NULL AS embeddings, NULL AS chunk_spans" if indexed_scores is not None else "embeddings, chunk_spans"
        sql = f"""
        SELECT article_id, url, author_id, author_handle, author_name,
               title, text, raw_text, published_at, blocks, content_state,
               {emb_col}, model_name, {art_ai_col}
        FROM articles
        """
        rows = iter_rows(sql)
        for r in rows:
            a_id_val, url, a_id, handle, name, title, txt, raw_txt, pub, blocks_raw, state, embs, spans, model_name, art_ai_summary = r
            if author_ids and a_id not in author_ids:
                continue
            if cutoff_dt and (pub is None or pub < cutoff_dt):
                continue

            blocks_list = []
            if blocks_raw:
                if isinstance(blocks_raw, str):
                    try:
                        blocks_list = json.loads(blocks_raw)
                    except Exception:
                        pass
                elif isinstance(blocks_raw, list):
                    blocks_list = blocks_raw

            spans_list = []
            if spans:
                if isinstance(spans, str):
                    try:
                        spans_list = json.loads(spans)
                    except Exception:
                        pass
                elif isinstance(spans, list):
                    spans_list = spans

            has_unread_media = any(isinstance(b, dict) and b.get("type") in ("image", "media", "video") for b in blocks_list)
            semantic = indexed_scores.get(f"article:{a_id_val}") if (indexed_scores is not None and model_name == engine.model_name) else None

            add_candidate(f"article:{a_id_val}", {
                "id": a_id_val,
                "canonical_id": a_id_val,
                "kind": "article",
                "url": url,
                "author": handle or name or "unknown",
                "author_id": a_id,
                "title": title or "",
                "clean_text": txt or "",
                "raw_text": raw_txt or "",
                "search_text": f"{title or ''} {txt or ''} {raw_txt or ''}",
                "date": pub,
                "capture_status": state or "complete",
                "semantic": semantic,
                "embeddings": embs if (indexed_scores is None and model_name == engine.model_name) else None,
                "chunk_spans": spans_list,
                "unread_media": has_unread_media,
                "ai_summary": art_ai_summary or None,
                "warnings": [f"Capture state: {state}"] if state != "complete" else [],
            })

    # Fetch YouTube transcripts
    if include_youtube:
        # Deliberately no embeddings column: re-reading the archive's FLOAT[384][]
        # vectors through SQL needs the whole nested column inside DuckDB's 256MB
        # budget and fails on a large archive. The semantic score comes from the
        # in-memory chunk index below, which already holds those same vectors.
        spans_col = "NULL AS chunk_spans" if indexed_scores is not None else "t.chunk_spans"
        sql = f"""
        SELECT t.video_id, v.url, y.author_id, y.handle, y.name,
               v.title, t.text, v.published_at, t.content_state,
               {spans_col}, v.transcript_status, t.language, t.is_generated, t.model_name
        FROM transcripts t
        JOIN videos v ON t.video_id = v.video_id
        JOIN youtube_channels y ON v.channel_id = y.channel_id
        """
        yt_scores = indexed_scores or {}
        # Keep normal batched reads fast, but fully collect each bounded batch
        # before yielding: a failed fetch must not be scored twice on recovery.
        # With indexed scores the chunk_spans column is already NULLed, so one
        # streaming scan replaces ~110 eight-row OR-clause probes (measured
        # 4.57s batched vs 0.08s single-scan on the live archive shape). The
        # batched path remains the fallback when the index is unavailable.
        keys = db.execute("SELECT video_id, language, is_generated FROM transcripts").fetchall()
        def transcript_rows():
            if indexed_scores is not None:
                yield from iter_rows(sql)
                return
            read_tracks_individually = False
            for start in range(0, len(keys), 8):
                batch = keys[start:start + 8]
                if not read_tracks_individually:
                    clauses = ' OR '.join('(t.video_id=? AND t.language=? AND t.is_generated=?)' for _ in batch)
                    try:
                        batch_rows = list(iter_rows(
                            sql + f" WHERE ({clauses})",
                            [value for key in batch for value in key],
                        ))
                    except duckdb.OutOfMemoryException:
                        # Do not repeat an unsupported allocation on every batch.
                        read_tracks_individually = True
                    else:
                        yield from batch_rows
                        del batch_rows
                        continue
                # Same complete tracks and fields, with a smaller SQL projection.
                # Other storage failures still propagate; no fields are omitted.
                for key in batch:
                    yield from iter_rows(
                        sql + " WHERE t.video_id=? AND t.language=? AND t.is_generated=?",
                        key,
                    )

        rows = transcript_rows()
        for r in rows:
            v_id, url, a_id, handle, name, title, txt, pub, state, spans, t_status, language, is_generated, model_name = r
            if author_ids and a_id not in author_ids:
                continue
            if cutoff_dt and (pub is None or pub < cutoff_dt):
                continue

            semantic = None
            entry = yt_scores.get(f"youtube:{v_id}:{language}:{is_generated}")
            if entry is not None and model_name == engine.model_name:
                semantic = entry

            spans_list = []
            if spans:
                if isinstance(spans, str):
                    try:
                        spans_list = json.loads(spans)
                    except Exception:
                        pass
                elif isinstance(spans, list):
                    spans_list = spans

            has_unread_media = state != "complete"

            add_candidate(f"youtube:{v_id}:{language}:{is_generated}", {
                "id": v_id,
                "canonical_id": v_id,
                "kind": "youtube",
                "url": url,
                "author": handle or name or "YouTube",
                "author_id": a_id,
                "title": title or "",
                "language": language,
                "is_generated": is_generated,
                "clean_text": txt or "",
                "raw_text": txt or "",
                "search_text": f"{title or ''} {txt or ''}",
                "date": pub,
                "capture_status": state or "partial",
                "semantic": semantic,
                "chunk_spans": spans_list,
                "unread_media": has_unread_media,
                "warnings": [f"Another transcript fetch is {t_status}; this saved {language} transcript is {state}."] if t_status != "complete" else [],
            })

    # If query is empty and allow_empty is True, return all matching candidates sorted by date desc
    if not query or len(query.strip()) == 0:
        empty_results = []
        for c_key, item in candidates.items():
            source_date = item.get("date")
            date_str = (
                source_date.isoformat()
                if source_date and isinstance(source_date, datetime)
                else "unknown"
            )
            clean_txt = item.get("clean_text") or item.get("raw_text") or ""
            snippet = clean_txt[:200] if clean_txt else ""
            empty_entry = {
                "id": item["id"],
                "canonical_id": item["canonical_id"],
                "author_id": item.get("author_id"),
                "kind": item["kind"],
                "url": item["url"],
                "date": date_str,
                "raw_date": source_date,
                "author": item["author"],
                "capture_status": item["capture_status"],
                "thread_nodes": item.get("thread_nodes"),
                "coverage_state": item.get("coverage_state"),
                "clean_text": snippet,
                "ai_summary": item.get("ai_summary"),
                "language": item.get("language"),
                "is_generated": item.get("is_generated"),
                "title": item.get("title", ""),
                "matched_spans": [snippet] if snippet else [],
                "unread_media": item["unread_media"],
                "coverage_warnings": item["warnings"],
                "rank_components": {
                    "semantic_rank": None,
                    "keyword_rank": None,
                    "fused_score": 1.0,
                    "normalized_fusion": 1.0,
                    "recency_decay": None,
                    "author_weight": 1.0,
                    "final_score": 1.0,
                },
                "final_score": 1.0,
            }
            if item.get("ai_class") is not None:
                empty_entry["ai_class"] = item["ai_class"]
            empty_results.append(empty_entry)

        def _empty_q_sort(it):
            dt = it.get("raw_date")
            dt_ts = dt.timestamp() if dt and isinstance(dt, datetime) else -1e12
            return (-dt_ts, str(it["canonical_id"]))

        empty_results = _deduplicate_sources(empty_results)
        empty_results.sort(key=_empty_q_sort)
        total_matches = len(empty_results)
        paged_items = empty_results[offset : offset + limit]
        for it in paged_items:
            it.pop("raw_date", None)

        return {
            "items": paged_items,
            "total": total_matches,
            "limit": limit,
            "offset": offset,
            "degraded": engine.degraded if engine else False,
            "query": "",
        }

    # -----------------------------------------------------------------
    # 4. Semantic Retrieval Branch
    # -----------------------------------------------------------------
    # Sort semantic branch top 100
    def branch_ranks(keys):
        return _branch_ranks(keys, candidates)

    sorted_semantic = sorted(semantic_scores.items(), key=lambda x: (-x[1][0], x[0]))
    semantic_ranks = branch_ranks(k for k, _ in sorted_semantic)

    # -----------------------------------------------------------------
    # 5. Keyword Retrieval Branch
    # -----------------------------------------------------------------
    # Sort keyword branch candidates: tier asc (1 before 2), exact_count desc, word_hits desc, total desc, date desc
    def _kw_sort_key(entry):
        c_key, tier, exact_cnt, w_hits, total_occ, dt = entry
        dt_ts = dt.timestamp() if dt and isinstance(dt, datetime) else -1e12
        return (tier, -exact_cnt, -w_hits, -total_occ, -dt_ts, c_key)

    keyword_scored_items.sort(key=_kw_sort_key)
    keyword_ranks = branch_ranks(entry[0] for entry in keyword_scored_items)

    # -----------------------------------------------------------------
    # 6. Rank Fusion (0.7 / 0.3 Reciprocal Rank Fusion)
    # -----------------------------------------------------------------
    all_keys = set(semantic_ranks.keys()) | set(keyword_ranks.keys())

    fused_results = []
    for c_key in all_keys:
        item = candidates[c_key]
        sem_rank = semantic_ranks.get(c_key)
        kw_rank = keyword_ranks.get(c_key)

        sem_term = (0.7 / (60.0 + sem_rank)) if sem_rank is not None else 0.0
        kw_term = (0.3 / (60.0 + kw_rank)) if kw_rank is not None else 0.0
        fused_score = sem_term + kw_term
        # Normalized by 1 / 61
        normalized_fusion = fused_score / (1.0 / 61.0)

        # -----------------------------------------------------------------
        # 7. Recency Weighting
        # -----------------------------------------------------------------
        source_date = item.get("date")
        apply_recency = (days is None) and (not historical) and (source_date is not None)

        if apply_recency and isinstance(source_date, datetime):
            # Ensure source_date is timezone-aware UTC
            if source_date.tzinfo is None:
                src_dt = source_date.replace(tzinfo=timezone.utc)
            else:
                src_dt = source_date.astimezone(timezone.utc)

            age_days = max(0.0, (now_utc - src_dt).total_seconds() / 86400.0)
            recency_decay = math.exp(-math.log(2.0) * age_days / 90.0)
            final_score = 0.9 * normalized_fusion + 0.1 * recency_decay
        else:
            recency_decay = None
            final_score = normalized_fusion

        aw = 1.0
        if author_weights:
            aw = _author_weight(author_weights, item.get("author_id"), item.get("author"))
            if aw != 1.0:
                final_score *= aw

        # Extract matched spans / snippet
        matched_spans = []
        spans_list = item.get("chunk_spans", [])
        if c_key in semantic_scores and spans_list:
            _, best_chunk_idx = semantic_scores[c_key]
            if 0 <= best_chunk_idx < len(spans_list):
                best_span = spans_list[best_chunk_idx]
                snippet = best_span.get("text", "") if isinstance(best_span, dict) else str(best_span)
                matched_spans.append(snippet[:280])

        if not matched_spans and item.get('keyword_snippet'):
            matched_spans.append(item['keyword_snippet'])

        date_str = (
            source_date.isoformat()
            if source_date and isinstance(source_date, datetime)
            else "unknown"
        )

        fused_entry = {
            "id": item["id"],
            "canonical_id": item["canonical_id"],
                "author_id": item.get("author_id"),
            "kind": item["kind"],
            "url": item["url"],
            "date": date_str,
            "raw_date": source_date,
            "author": item["author"],
            "capture_status": item["capture_status"],
            "thread_nodes": item.get("thread_nodes"),
            "coverage_state": item.get("coverage_state"),
            "clean_text": matched_spans[0] if matched_spans else "",
            "ai_summary": item.get("ai_summary"),
            "language": item.get("language"),
            "is_generated": item.get("is_generated"),
            "title": item.get("title", ""),
            "matched_spans": matched_spans,
            "unread_media": item["unread_media"],
            "coverage_warnings": item["warnings"],
            "rank_components": {
                "semantic_similarity": round(semantic_scores[c_key][0], 6) if c_key in semantic_scores else None,
                "semantic_rank": sem_rank,
                "keyword_rank": kw_rank,
                "fused_score": round(fused_score, 6),
                "normalized_fusion": round(normalized_fusion, 6),
                "recency_decay": round(recency_decay, 6) if recency_decay is not None else None,
                "author_weight": round(aw, 4),
                "final_score": round(final_score, 6),
            },
            "final_score": final_score,
        }
        if item.get("ai_class") is not None:
            fused_entry["ai_class"] = item["ai_class"]
        fused_results.append(fused_entry)

    # -----------------------------------------------------------------
    # 8. Deduplication, Sorting, and Pagination
    # -----------------------------------------------------------------
    unique_results = _deduplicate_sources(fused_results)

    def _final_sort_key(item: Dict[str, Any]):
        f_score = item["final_score"]
        dt = item.get("raw_date")
        dt_ts = dt.timestamp() if dt and isinstance(dt, datetime) else -1e12
        cid = str(item["canonical_id"])
        return (-f_score, -dt_ts, cid, item['kind'])

    unique_results.sort(key=_final_sort_key)
    total_matches = len(unique_results)

    paged_items = unique_results[offset : offset + limit]

    # Clean up internal raw_date
    for it in paged_items:
        it.pop("raw_date", None)

    return {
        "items": paged_items,
        "total": total_matches,
        "limit": limit,
        "offset": offset,
        "degraded": engine.degraded,
        "query": query,
    }
