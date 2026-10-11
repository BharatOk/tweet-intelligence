"""Isolated Subprocess Transcript Worker for Tweet Intelligence.

Implements Gate 15 & Gate 16 requirements:
- Strictly isolated Python subprocess per video with zero DuckDB imports or connections.
- Pinned youtube-transcript-api 1.2.4 usage.
- Strict 120-second timeout enforcement.
- Exact error mappings:
    * NoTranscriptFound -> no_captions (or no_matching_language if other languages present)
    * TranscriptsDisabled -> captions_disabled
    * RequestBlocked / IpBlocked -> blocked
    * VideoUnavailable -> unavailable
    * timeout -> timeout
    * unexpected errors -> failed
- Extracts full cues with integer milliseconds and computes SHA-256 hash.
- Staged JSON output to designated out_path.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable, Dict, List, Optional

# Gate 16 Strict Isolation Check:
# DO NOT import DuckDB or any DuckDB-related modules in this file!
# Subprocess communicates purely through staged JSON files.

try:
    from youtube_transcript_api import (
        IpBlocked,
        NoTranscriptFound,
        RequestBlocked,
        TranscriptsDisabled,
        VideoUnavailable,
        YouTubeTranscriptApi,
    )
    from youtube_transcript_api._errors import (
        AgeRestricted,
        CouldNotRetrieveTranscript,
        PoTokenRequired,
        VideoUnplayable,
    )
except ImportError:  # pragma: no cover
    YouTubeTranscriptApi = None  # type: ignore
    NoTranscriptFound = None  # type: ignore
    TranscriptsDisabled = None  # type: ignore
    RequestBlocked = None  # type: ignore
    IpBlocked = None  # type: ignore
    VideoUnavailable = None  # type: ignore
    VideoUnplayable = None  # type: ignore
    AgeRestricted = None  # type: ignore
    PoTokenRequired = None  # type: ignore
    CouldNotRetrieveTranscript = None  # type: ignore


def _compute_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _convert_cues(raw_cues: List[Any]) -> List[Dict[str, Any]]:
    """Convert raw cue snippets into standardized cues with integer milliseconds."""
    cues: List[Dict[str, Any]] = []
    for c in raw_cues:
        if isinstance(c, dict):
            raw_text = c.get("text", "")
            raw_start = c.get("start", 0.0)
            raw_duration = c.get("duration", 0.0)
        else:
            raw_text = getattr(c, "text", "")
            raw_start = getattr(c, "start", 0.0)
            raw_duration = getattr(c, "duration", 0.0)

        try:
            start_sec = float(raw_start)
        except (ValueError, TypeError):
            start_sec = 0.0

        try:
            duration_sec = float(raw_duration)
        except (ValueError, TypeError):
            duration_sec = 0.0

        start_ms = int(round(start_sec * 1000))
        duration_ms = int(round(duration_sec * 1000))
        if duration_ms < 0:
            duration_ms = 0
        end_ms = start_ms + duration_ms

        clean_text = str(raw_text).replace("\n", " ").strip()
        if clean_text:
            cues.append({
                "text": clean_text,
                "start_ms": start_ms,
                "duration_ms": duration_ms,
                "end_ms": end_ms,
            })
    return cues


def _reconstruct_text(cues: List[Dict[str, Any]]) -> str:
    """Reconstruct clean full transcript text from normalized cues."""
    texts = [c["text"] for c in cues if c.get("text")]
    if not texts:
        return ""
    joined = " ".join(texts)
    clean = re.sub(r"[ \t]+", " ", joined)
    return clean.strip()


def validate_complete_payload(result: Dict[str, Any], video_id: str) -> None:
    """Reject mismatched or truncated staged data before Core archives it."""
    if result.get('video_id') != video_id:
        raise ValueError('Staged transcript video identity mismatch.')
    raw = result.get('raw_cues')
    if not isinstance(raw, list) or not raw or any(not isinstance(cue, dict) for cue in raw):
        raise ValueError('Staged transcript has no valid source cues.')
    cues = _convert_cues(raw)
    if not cues or cues != result.get('cues'):
        raise ValueError('Staged normalized cues do not match source cues.')
    if any(cue['start_ms'] < 0 for cue in cues) or any(
        cues[index]['start_ms'] < cues[index-1]['start_ms'] for index in range(1, len(cues))
    ):
        raise ValueError('Staged cue timestamps are invalid or unordered.')
    text = _reconstruct_text(cues)
    if not text or text != result.get('text') or _compute_sha256(text) != result.get('content_sha256'):
        raise ValueError('Staged transcript text/hash does not match its full cues.')
    if result.get('source_cue_count') != len(cues) or result.get('last_cue_end_ms') != cues[-1]['end_ms']:
        raise ValueError('Staged transcript count/end does not match its full cues.')
    if not isinstance(result.get('language'), str) or not result['language'] or type(result.get('is_generated')) is not bool:
        raise ValueError('Staged transcript language/generated metadata is invalid.')


def run_worker(video_id: str, languages: List[str], out_path: str) -> None:
    """Execute transcript retrieval for a single video and write staged JSON to out_path."""
    if YouTubeTranscriptApi is None:
        result = {
            "video_id": video_id,
            "status": "failed",
            "error": "youtube_transcript_api is not installed",
            "language": languages[0] if languages else "en",
            "is_generated": False,
            "text": "",
            "cues": [],
            "raw_cues": [],
            "content_sha256": _compute_sha256(""),
            "source_cue_count": 0,
            "last_cue_end_ms": 0,
        }
        _write_output(out_path, result)
        return

    stage = 'list_transcripts'
    try:
        ytt = YouTubeTranscriptApi()
        transcript_list = ytt.list(video_id)

        # Try to find transcript in requested languages
        try:
            transcript = transcript_list.find_transcript(languages)
        except NoTranscriptFound as ntf:
            # Check whether other languages exist for this video
            has_other = False
            try:
                available = list(ntf._transcript_data)
                has_other = len(available) > 0
            except Exception:
                has_other = False

            status = "no_matching_language" if has_other else "no_captions"
            result = {
                "video_id": video_id,
                "status": status,
                "error": str(ntf),
                "language": languages[0] if languages else "en",
                "is_generated": False,
                "text": "",
                "cues": [],
                "raw_cues": [],
                "content_sha256": _compute_sha256(""),
                "source_cue_count": 0,
                "last_cue_end_ms": 0,
            }
            _write_output(out_path, result)
            return

        # Fetch transcript content
        stage = 'fetch_cues'
        fetched = transcript.fetch()
        raw_cues: List[Dict[str, Any]]
        if hasattr(fetched, "to_raw_data"):
            raw_cues = fetched.to_raw_data()
        elif isinstance(fetched, list):
            raw_cues = [c if isinstance(c, dict) else c.__dict__ for c in fetched]
        else:
            raw_cues = []

        normalized_cues = _convert_cues(raw_cues)
        full_text = _reconstruct_text(normalized_cues)
        if not normalized_cues or not full_text:
            raise ValueError("Fetched transcript is empty; refusing complete status.")
        content_sha256 = _compute_sha256(full_text)
        last_cue_end_ms = normalized_cues[-1]["end_ms"] if normalized_cues else 0

        result = {
            "video_id": video_id,
            "status": "complete",
            "language": getattr(transcript, "language_code", languages[0] if languages else "en"),
            "is_generated": bool(getattr(transcript, "is_generated", False)),
            "text": full_text,
            "cues": normalized_cues,
            "raw_cues": raw_cues,
            "content_sha256": content_sha256,
            "source_cue_count": len(normalized_cues),
            "last_cue_end_ms": last_cue_end_ms,
            "error": None,
        }
        _write_output(out_path, result)

    except TranscriptsDisabled as e:
        _write_output(out_path, {
            "video_id": video_id,
            "status": "captions_disabled",
            "error": str(e),
            "language": languages[0] if languages else "en",
            "is_generated": False,
            "text": "",
            "cues": [],
            "raw_cues": [],
            "content_sha256": _compute_sha256(""),
            "source_cue_count": 0,
            "last_cue_end_ms": 0,
        })
    except (RequestBlocked, IpBlocked, PoTokenRequired) as e:
        _write_output(out_path, {
            "video_id": video_id,
            "status": "blocked",
            "error": str(e),
            "error_type": type(e).__name__,
            "stage": stage,
            "language": languages[0] if languages else "en",
            "is_generated": False,
            "text": "",
            "cues": [],
            "raw_cues": [],
            "content_sha256": _compute_sha256(""),
            "source_cue_count": 0,
            "last_cue_end_ms": 0,
        })
    except (VideoUnavailable, VideoUnplayable, AgeRestricted) as e:
        _write_output(out_path, {
            "video_id": video_id,
            "status": "unavailable",
            "error": str(e),
            "language": languages[0] if languages else "en",
            "is_generated": False,
            "text": "",
            "cues": [],
            "raw_cues": [],
            "content_sha256": _compute_sha256(""),
            "source_cue_count": 0,
            "last_cue_end_ms": 0,
        })
    except NoTranscriptFound as e:
        _write_output(out_path, {
            "video_id": video_id,
            "status": "no_captions",
            "error": str(e),
            "language": languages[0] if languages else "en",
            "is_generated": False,
            "text": "",
            "cues": [],
            "raw_cues": [],
            "content_sha256": _compute_sha256(""),
            "source_cue_count": 0,
            "last_cue_end_ms": 0,
        })
    except Exception as e:
        _write_output(out_path, {
            "video_id": video_id,
            "status": "failed",
            "error": str(e),
            "language": languages[0] if languages else "en",
            "is_generated": False,
            "text": "",
            "cues": [],
            "raw_cues": [],
            "content_sha256": _compute_sha256(""),
            "source_cue_count": 0,
            "last_cue_end_ms": 0,
        })


def _write_output(out_path: str, data: Dict[str, Any]) -> None:
    """Safely write JSON to target path."""
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def fetch_video_transcript(
    video_id: str,
    languages: Optional[List[str]] = None,
    timeout: int = 120,
    should_cancel: Optional[Callable[[], bool]] = None,
) -> Dict[str, Any]:
    """Coordinator function to fetch a video transcript in an isolated subprocess.

    - Spawns subprocess using sys.executable.
    - Enforces strict timeout (default 120s). On timeout, terminates child and returns status='timeout'.
    - Reads staged JSON from temp file and cleans it up.
    """
    langs = languages or ["en"]

    with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tf:
        out_path = tf.name

    env = os.environ.copy()
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    pythonpath = env.get("PYTHONPATH", "")
    if backend_dir not in pythonpath.split(os.pathsep):
        env["PYTHONPATH"] = f"{backend_dir}{os.pathsep}{pythonpath}" if pythonpath else backend_dir

    cmd = [
        sys.executable,
        "-m",
        "tweet_intelligence.youtube_worker",
        video_id,
        json.dumps(langs),
        out_path,
    ]

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )

    deadline = time.monotonic() + timeout
    stop_status = None
    while True:
        remaining = deadline - time.monotonic()
        if should_cancel and should_cancel():
            stop_status = 'cancelled'
            break
        if remaining <= 0:
            stop_status = 'timeout'
            break
        try:
            stdout, stderr = proc.communicate(timeout=min(0.5, remaining))
            break
        except subprocess.TimeoutExpired:
            if remaining <= 0.5:
                stop_status = 'timeout'
                break
    if stop_status:
        proc.kill()
        try:
            proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        if os.path.exists(out_path):
            os.remove(out_path)
        return {
            'video_id':video_id, 'status':stop_status,
            'error':('Transcript fetch cancelled' if stop_status == 'cancelled'
                     else f'Transcript fetch timed out after {timeout} seconds'),
        }

    # If worker finished, read the staged JSON
    if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
        try:
            with open(out_path, "r", encoding="utf-8") as f:
                result = json.load(f)
            os.remove(out_path)
            return result
        except Exception as read_err:
            if os.path.exists(out_path):
                os.remove(out_path)
            return {
                "video_id": video_id,
                "status": "failed",
                "error": f"Failed to read staged transcript output: {read_err}",
            }
    else:
        if os.path.exists(out_path):
            os.remove(out_path)
        err_msg = stderr.decode("utf-8", errors="replace").strip()
        return {
            "video_id": video_id,
            "status": "failed",
            "error": f"Transcript worker exited with code {proc.returncode}: {err_msg}",
        }


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python -m tweet_intelligence.youtube_worker <video_id> <languages_json> <out_path>", file=sys.stderr)
        sys.exit(1)

    v_id = sys.argv[1]
    raw_langs = sys.argv[2]
    o_path = sys.argv[3]

    try:
        parsed_langs = json.loads(raw_langs)
        if isinstance(parsed_langs, str):
            parsed_langs = [parsed_langs]
    except Exception:
        parsed_langs = [l.strip() for l in raw_langs.split(",") if l.strip()]

    if not parsed_langs:
        parsed_langs = ["en"]

    run_worker(v_id, parsed_langs, o_path)
