"""Transcript utilities for Tweet Intelligence YouTube pipeline.

Provides cue timestamp conversion (to integer milliseconds), text reconstruction,
and SHA-256 content hashing for transcripts.
"""

from __future__ import annotations

import hashlib
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
from typing import Any, Dict, List, Optional, Union


def compute_content_sha256(text: str) -> str:
    """Compute deterministic SHA-256 hex digest for full transcript text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def convert_cue(cue: Union[Dict[str, Any], Any]) -> Dict[str, Any]:
    """Convert a single cue/snippet into standardized integer millisecond format.

    Handles dicts with 'text', 'start', 'duration' as well as dataclasses/objects.
    Converts start & duration (seconds) into integer milliseconds:
      start_ms = Decimal(str(start))*1000, rounded half up
      duration_ms = Decimal(str(duration))*1000, rounded half up
      end_ms = start_ms + duration_ms
    """
    if isinstance(cue, dict):
        raw_text = cue.get("text", "")
        raw_start = cue.get("start", 0.0)
        raw_duration = cue.get("duration", 0.0)
    else:
        raw_text = getattr(cue, "text", "")
        raw_start = getattr(cue, "start", 0.0)
        raw_duration = getattr(cue, "duration", 0.0)

    timings=[]
    for value in (raw_start,raw_duration):
        try:
            seconds=Decimal(str(value))
        except (InvalidOperation,ValueError):
            raise ValueError('Cue timing must be a finite nonnegative number.') from None
        if not seconds.is_finite() or seconds < 0:
            raise ValueError('Cue timing must be a finite nonnegative number.')
        timings.append(int((seconds*1000).quantize(Decimal('1'),rounding=ROUND_HALF_UP)))
    start_ms,duration_ms=timings
    end_ms = start_ms + duration_ms

    clean_text = str(raw_text).replace("\n", " ").strip()

    return {
        "text": clean_text,
        "start_ms": start_ms,
        "duration_ms": duration_ms,
        "end_ms": end_ms,
    }


def normalize_cues(raw_cues: List[Any]) -> List[Dict[str, Any]]:
    """Normalize a list of raw cues/snippets into integer millisecond cues."""
    normalized: List[Dict[str, Any]] = []
    for c in raw_cues:
        norm = convert_cue(c)
        normalized.append(norm)  # Preserve every source cue, including blanks.
    return normalized


def reconstruct_text(cues: List[Dict[str, Any]]) -> str:
    """Reconstruct clean full text from normalized cues.

    Joins cue texts with spaces, strips superfluous whitespace,
    and returns a clean, continuous transcript text string.
    """
    texts = [c["text"] for c in cues if c.get("text")]
    if not texts:
        return ""

    joined = " ".join(texts)
    # Collapse multiple whitespace characters into single space
    clean = re.sub(r"[ \t]+", " ", joined)
    # Normalize excessive newlines
    clean = re.sub(r"\n{3,}", "\n\n", clean)
    return clean.strip()


def build_transcript_payload(
    video_id: str,
    language: str,
    is_generated: bool,
    raw_cues: List[Any],
    content_state: str = "complete",
    completion_error: Optional[str] = None,
) -> Dict[str, Any]:
    """Build full transcript record dictionary ready for staging or DuckDB upsert."""
    normalized_cues = normalize_cues(raw_cues)
    text = reconstruct_text(normalized_cues)
    content_sha256 = compute_content_sha256(text)
    source_cue_count = len(normalized_cues)
    last_cue_end_ms = normalized_cues[-1]["end_ms"] if normalized_cues else 0

    # Ensure raw_cues is serializable dicts
    serialized_raw_cues: List[Dict[str, Any]] = []
    for c in raw_cues:
        if isinstance(c, dict):
            serialized_raw_cues.append(c)
        elif hasattr(c, "__dict__"):
            serialized_raw_cues.append(c.__dict__)
        else:
            serialized_raw_cues.append({
                "text": getattr(c, "text", str(c)),
                "start": getattr(c, "start", 0.0),
                "duration": getattr(c, "duration", 0.0),
            })

    return {
        "video_id": video_id,
        "language": language,
        "is_generated": bool(is_generated),
        "content_sha256": content_sha256,
        "text": text,
        "cues": normalized_cues,
        "raw_cues": serialized_raw_cues,
        "source_cue_count": source_cue_count,
        "last_cue_end_ms": last_cue_end_ms,
        "content_state": content_state,
        "completion_error": completion_error,
    }
