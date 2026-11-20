"""Display-only cross-platform author hints (OF-185 stage 1).

STRICTLY PRESENTATIONAL. This module never filters, merges, resolves or changes
any retrieval result. It only turns a list of *already-resolved* ambiguous
candidate handles into an honest, human-readable line that names each handle's
platform and its live row count, so an agent/user can pick one and re-run.

Design rules from the D-063 batched Littlebird ruling (rider d) and counsel
9.6 hash-out:
  - Curated identity set only; NEVER fuzzy name matching.
  - The 8 high-confidence cross-platform people below are keyed on matching
    handles (case-insensitive). The lower-confidence Harsh/Harshbir pair is
    deliberately absent.
  - The two different "Christian" people stay separate rows. A name-based
    fuzzy merge of them would corrupt four source rows - the documented trap.
  - Honest wording: rows are NOT merged; re-run with a specific handle.
"""
from __future__ import annotations

from typing import Any, List, Optional, Tuple


# Curated cross-platform identities, keyed on matching handles. Values:
# (other-platform handle, canonical person name). Harsh/Harshbir is intentionally
# NOT here. The two Christians are two separate entries keyed on their own handles.
_CURATED_X_TO_YT: dict = {
    "mitchellkeller_": ("mitchellkeller_", "Mitchell Keller"),
    "coldemailchris": ("coldemailchris", "Christian Plascencia"),
    "cbwritescopy": ("cbwritescopy", "Christian Bonnier"),
    "nickabraham12": ("nickabraham12", "Nick Abraham"),
    "deanfiacco": ("dean_fiacco", "Dean Fiacco"),
    "enowoslawski": ("ericnowoslawski", "Eric Nowoslawski"),
    "tharrowofapollo": ("tayloraharen", "Taylor Haren"),
    "codyschneider": ("codyschneiderx", "Cody Schneider"),
}
_CURATED_YT_TO_X: dict = {yt: (x, name) for x, (yt, name) in _CURATED_X_TO_YT.items()}


def _norm(handle: Any) -> str:
    return str(handle or "").lstrip("@").strip().lower()


def _count(db: Any, sql: str, handle: str) -> int:
    try:
        row = db.execute(sql, [_norm(handle)]).fetchone()
        return int(row[0]) if row and row[0] is not None else 0
    except Exception:
        return 0


_X_COUNT_SQL = (
    "SELECT count(*) FROM tweets "
    "WHERE lower(ltrim(COALESCE(author_handle,''),'@')) = ?"
)
_YT_COUNT_SQL = (
    "SELECT count(*) FROM videos v JOIN youtube_channels y ON v.channel_id=y.channel_id "
    "WHERE lower(ltrim(COALESCE(y.handle,''),'@')) = ? AND v.transcript_status='complete'"
)


def describe_candidates(db: Any, candidates: Optional[List[str]]) -> str:
    """Return a factual 'X @h (N posts), YouTube @h (N transcripts)' string for the
    given ambiguous candidate handles, using LIVE counts. '' if none resolve.

    Pure read; identical candidates always produce identical text for a given DB
    state. No identity is asserted - every candidate is shown as its own row.
    """
    parts: List[str] = []
    for raw in candidates or []:
        h = _norm(raw)
        if not h:
            continue
        x_n = _count(db, _X_COUNT_SQL, h)
        y_n = _count(db, _YT_COUNT_SQL, h)
        shown = f"@{str(raw).lstrip('@').strip()}"
        if x_n and not y_n:
            parts.append(f"X {shown} ({x_n} posts)")
        elif y_n and not x_n:
            parts.append(f"YouTube {shown} ({y_n} transcripts)")
        elif x_n and y_n:
            parts.append(f"X+YouTube {shown} ({x_n} posts / {y_n} transcripts)")
        else:
            parts.append(f"{shown} (no saved rows found)")
    return ", ".join(parts)


def cross_platform_note(handle: Any, *, on_youtube: bool = False) -> str:
    """Return a short curated alias note for one list_experts row, or ''.

    on_youtube=False -> the row is an X author; look up its YouTube alias.
    on_youtube=True  -> the row is a YouTube channel; look up its X alias.
    Never returns anything for a handle outside the curated 8.
    """
    h = _norm(handle)
    table = _CURATED_YT_TO_X if on_youtube else _CURATED_X_TO_YT
    hit = table.get(h)
    if not hit:
        return ""
    other, name = hit
    other_platform = "X" if on_youtube else "YouTube"
    return f" | also on {other_platform} @{other} ({name})"
