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
import logging
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable, Dict, List, Optional
from requests.exceptions import ConnectionError as SourceConnectionError, Timeout as SourceTimeout

try:
    from .transcripts import normalize_cues, reconstruct_text
except ImportError:
    from tweet_intelligence.transcripts import normalize_cues, reconstruct_text

logger = logging.getLogger(__name__)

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
    from youtube_transcript_api import (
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
    """Use the same lossless timestamp conversion as the Core payload utility."""
    return normalize_cues(raw_cues)


def _reconstruct_text(cues: List[Dict[str, Any]]) -> str:
    return reconstruct_text(cues)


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
    if any(cues[index]['start_ms'] < cues[index-1]['start_ms'] for index in range(1,len(cues))):
        logger.warning('Nonmonotonic source cue starts retained for %s.',video_id)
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

    stage = 'fetch_cues'
    try:
        ytt = YouTubeTranscriptApi()
        # Caption acquisition stays on the pinned library's public fetch API.
        try:
            fetched = ytt.fetch(video_id, languages=languages)
        except NoTranscriptFound as ntf:
            # Check whether other languages exist for this video
            # TranscriptList iteration is public API; exception internals are not.
            stage = 'list_transcripts'
            has_other = bool(list(ytt.list(video_id)))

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
            "language": getattr(fetched, "language_code", languages[0] if languages else "en"),
            "is_generated": bool(getattr(fetched, "is_generated", False)),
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
        err_msg = str(e)
        if "this live event will begin in a few moments" in err_msg.lower():
            _write_output(out_path, {
                "video_id": video_id,
                "status": "pending",
                "error_code": "LIVE_EVENT_PENDING",
                "error_type": type(e).__name__,
                "error": err_msg,
                "language": languages[0] if languages else "en",
                "is_generated": False,
                "text": "",
                "cues": [],
                "raw_cues": [],
                "content_sha256": _compute_sha256(""),
                "source_cue_count": 0,
                "last_cue_end_ms": 0,
            })
            return
        _write_output(out_path, {
            "video_id": video_id,
            "status": "unavailable",
            "error": err_msg,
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
            "error_code": "NETWORK_UNAVAILABLE" if isinstance(e, (SourceConnectionError, SourceTimeout)) else "FAILED",
            "error_type": type(e).__name__,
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


def cleanup_failed_staging(directory: str | Path, now: Optional[float] = None) -> None:
    """Prune expired failed candidates; complete sources await acknowledgement."""
    cutoff=(time.time() if now is None else now)-24*60*60
    for candidate in Path(directory).glob('transcript-*.json'):
        if candidate.stat().st_mtime < cutoff:
            try:
                result=json.loads(candidate.read_text(encoding='utf-8'))
                if isinstance(result,dict) and result.get('status')=='complete':
                    video_id=result.get('video_id')
                    if isinstance(video_id,str) and video_id:
                        validate_complete_payload(result,video_id)
                        continue
            except (ValueError,TypeError,KeyError,OverflowError):
                pass  # Expired corrupt candidates follow failed-staging retention.
            candidate.unlink()


def acknowledge_staged(result: Dict[str,Any], directory: str | Path) -> None:
    path=result.get('_staging_path')
    if not path:
        return
    candidate=Path(path).resolve()
    if candidate.parent != Path(directory).resolve() or not candidate.name.startswith('transcript-') or candidate.suffix!='.json':
        raise ValueError('Staged acknowledgement path is outside its owned directory.')
    candidate.unlink(missing_ok=True)


def fetch_video_transcript(
    video_id: str,
    languages: Optional[List[str]] = None,
    timeout: int = 120,
    should_cancel: Optional[Callable[[], bool]] = None,
    staging_dir: Optional[str | Path] = None,
) -> Dict[str, Any]:
    """Coordinator function to fetch a video transcript in an isolated subprocess.

    - Spawns subprocess using sys.executable.
    - Enforces strict timeout (default 120s). On timeout, terminates child and returns status='timeout'.
    - Retains staged JSON until Core acknowledges storage; failed candidates live for 24 hours.
    """
    langs = languages or ["en"]

    directory = Path(staging_dir) if staging_dir is not None else Path(__file__).resolve().parents[2] / "data" / "staging" / "youtube"
    directory.mkdir(parents=True,exist_ok=True)
    cleanup_failed_staging(directory)
    if should_cancel and should_cancel():
        return {'video_id':video_id,'status':'cancelled','error':'Transcript fetch cancelled'}
    # A validated complete candidate may outlive its Core owner. Reuse it before
    # making another source request, while respecting current language policy.
    for candidate in directory.glob('transcript-*.json'):
        try:
            result=json.loads(candidate.read_text(encoding='utf-8'))
            if not isinstance(result, dict):
                continue
            if result.get('status')!='complete' or result.get('video_id')!=video_id or result.get('language') not in langs:
                continue
            validate_complete_payload(result,video_id)
        except (ValueError,TypeError,KeyError,OverflowError):
            continue  # Retain corrupt/failed candidates for diagnosis, never reuse.
        result['_staging_path']=str(candidate)
        result['resumed_from_staging']=True
        return result
    with tempfile.NamedTemporaryFile(delete=False, prefix="transcript-", suffix=".json",dir=directory) as tf:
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

    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
    except OSError as error:
        result = {'video_id': video_id, 'status': 'failed',
                  'error': f'Transcript worker could not start: {error}'}
        _write_output(out_path, result)
        result['_staging_path'] = out_path
        return result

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
        if stop_status == 'cancelled' and os.path.exists(out_path):
            os.remove(out_path)
        result = {
            'video_id':video_id, 'status':stop_status,
            'error':('Transcript fetch cancelled' if stop_status == 'cancelled'
                     else f'Transcript fetch timed out after {timeout} seconds'),
        }
        if stop_status != 'cancelled':
            _write_output(out_path,result)
            result['_staging_path']=out_path
        return result

    # If worker finished, read the staged JSON
    if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
        try:
            with open(out_path, "r", encoding="utf-8") as f:
                result = json.load(f)
            result["_staging_path"]=out_path
            return result
        except Exception as read_err:
            return {
                "video_id": video_id,
                "status": "failed",
                "_staging_path":out_path,
                "error": f"Failed to read staged transcript output: {read_err}",
            }
    else:
        err_msg = stderr.decode("utf-8", errors="replace").strip()
        result = {
            "video_id": video_id,
            "status": "failed",
            "error": f"Transcript worker exited with code {proc.returncode}: {err_msg}",
        }
        _write_output(out_path,result)
        result["_staging_path"]=out_path
        return result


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
