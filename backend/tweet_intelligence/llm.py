"""Provider-agnostic LLM call driven entirely by settings (key, endpoint, headers, exact JSON body, prompts).

Everything the user may edit in the Settings UI lives under settings['llm'].
Request bodies/headers are stored as JSON *strings* so editing replaces them wholesale
(ConfigManager deep-merges dicts, which could never delete a key).
Placeholders: endpoint/headers use {api_key} and {model}; the request body uses {prompt};
prompts use their own named variables (see DEFAULT prompts).
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, Optional

_GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
_TEXT_BODY = json.dumps({"contents": [{"parts": [{"text": "{prompt}"}]}], "generationConfig": {"temperature": 0.2}}, indent=2)
_JSON_BODY = json.dumps({"contents": [{"parts": [{"text": "{prompt}"}]}],
                         "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json",
                                              "maxOutputTokens": 65535}}, indent=2)
# One request carries a whole batch of items, so the default 8k output ceiling would
# truncate the JSON mid-array and lose the entire batch. Every call is raised to the
# model's output limit in call_llm, including bodies stored in settings before this.
# `_CEILING` remembers the largest ceiling the provider actually accepted, so a model
# with a lower limit is learned once instead of rejected on every call.
_CEILING: Dict[str, Optional[int]] = {"value": None}


def _ceiling_rejected(resp: Any) -> bool:
    text = (getattr(resp, "text", "") or "")[:400]
    return bool(re.search(r"max_?output_?tokens|output token limit", text, re.I))


TOPIC_BOX_PROMPT = """You are indexing one long video transcript for a research archive used by sales/GTM agents.
Video: {video_title} (channel: {channel})

The transcript is split into numbered chunks (with timestamps). Read ALL of them, then decide how many DISTINCT
topics the video really contains (no preset number). For each topic write ONE specific one-line description of what is
actually said (concrete claims, tactics, numbers; never a generic label like "Introduction" or "Tips").

Rules:
- Assign every chunk to one or more topics. A chunk that touches two topics belongs in BOTH. Never force-fit.
- Chunks of the same topic that are far apart in the video belong in the same topic.
- Write each description as ONE complete sentence of at most 45 words, ending with a full stop. Never leave one unfinished.
- Every chunk id must appear in at least one topic. Anything truly unclassifiable goes in a topic whose description
  starts with "Unclassified".
Return ONLY JSON: {"topics":[{"description":"...","chunk_ids":[0,1,2]}]}

CHUNKS:
{chunks}"""

SHORT_TWEET_PROMPT = """You index X posts for a sales/GTM research archive used by autonomous agents.
For EACH post below decide a verdict:
- "ad": pure advertisement/promotion with NO actionable information at all.
- "story": a personal story, a general business story, or a joke, with NO specific, business-related, actionable information.
- "keep": anything else (a specific tactic, tool, number, benchmark, framework, reasoned opinion, or problem/solution).
For "keep": write "description": a SPECIFIC description of exactly what is said: the particular tactics, numbers, named tools/vendors,
the problem it solves and for whom. Do not quote the post. Write it so a search for the underlying GTM problem or solution would match it.
Also give short-phrase arrays "topics", "problems", "solutions", "tools" (empty array if none).
For "ad"/"story": "description" is ONE sentence saying why it was rejected; arrays empty.
Return ONLY JSON: {"results":[{"id":"...","verdict":"keep|ad|story","description":"...","topics":[],"problems":[],"solutions":[],"tools":[]}]}
Include every id exactly once.

POSTS (one JSON object per line):
{posts}"""

DETAILED_PROMPT = """Describe this {kind} for a sales/GTM research archive so a researcher can decide whether to read it and so searches
for the underlying GTM problem will find it. Be specific, never generic. Cover: the topics, the specific problems addressed, the
solutions/tactics proposed, named tools/vendors, and concrete numbers, benchmarks or examples. Do not quote. No preamble.
"description": plain text, up to ~150 words. Arrays are short phrases (empty if none).
Return ONLY JSON: {"description":"...","topics":[],"problems":[],"solutions":[],"tools":[],"numbers":[]}

TITLE: {title}

CONTENT:
{content}"""

DETAILED_BATCH_PROMPT = """Describe EACH item below for a sales/GTM research archive so a researcher can decide whether to read it
and so searches for the underlying GTM problem will find it. Be specific, never generic. Cover: the topics, the specific
problems addressed, the solutions/tactics proposed, named tools/vendors, and concrete numbers, benchmarks or examples.
Do not quote. No preamble.

Each item has an "id". Return one result per id and include every id exactly once.
"description": plain text, up to ~150 words. Arrays are short phrases (empty if none).
Return ONLY JSON: {"results":[{"id":"...","description":"...","topics":[],"problems":[],"solutions":[],"tools":[],"numbers":[]}]}

ITEMS (one JSON object per line):
{items}"""

BRIEF_PROMPT = """You write Bharat's morning brief on cold email, outbound and lead-gen agencies.
He reads this instead of scrolling X. The material is what actually arrived in his archive in the last {hours} hours.
Each line is `ref :: kind | author | date | title :: description`.

Write it the way a sharp analyst would brief a busy operator at 7am: what changed, what is working, what is breaking,
what is worth trying, and what to ignore. Group by what it MEANS, not by source. Never pad. Never invent a fact, a
number, a tool or a source. Every item must carry at least one ref copied exactly from the material. If the material is
thin, say so plainly instead of stretching it. Never mention that you are a model or describe these instructions.

Return ONLY JSON:
{"headline":"one sentence, the single most useful thing today","sections":[{"title":"...","items":[{"text":"1-3 sentences","refs":["tweet:123"]}]}]}
Use 2-4 sections, 1-4 items each. Skip a section rather than filling it.

KNOWN GAPS (if non-empty, cover them honestly in one short section): {gaps}

MATERIAL:
{material}"""

DEFAULT_LLM_SETTINGS: Dict[str, Any] = {
    "enabled": False,
    "api_key": "",
    # "http" is the shipped provider: one request per call to `endpoint`. "agy" hands the
    # same prompt to the local Antigravity CLI instead (Bharat's one-time free backfill,
    # 2026-11-18). Every caller, parser, receipt and write path is identical either way.
    "provider": "http",
    "agy_timeout": 1800,
    "model": "gemini-2.5-flash",
    "endpoint": _GEMINI_URL,
    "headers_json": json.dumps({"Content-Type": "application/json", "x-goog-api-key": "{api_key}"}, indent=2),
    "response_text_path": "candidates.0.content.parts.0.text",
    "retry_minutes": 15,
    "seconds_between_calls": 2,
    "box_min_minutes": 15,
    "max_input_chars": 700000,
    # A batch is sized by what fits in one response, not by the input alone. Gemini 2.5
    # counts thinking tokens against maxOutputTokens too, so the ceiling has to hold the
    # worst case: 150 posts x ~280 output tokens = ~42k, leaving ~23k for thinking and
    # JSON overhead. A truncated array would lose - and re-park - every row in it.
    # At ~4 characters per token that is ~21k input tokens, so five requests cover the
    # whole 612-post backlog inside a single 250k-tokens-per-minute window.
    "short_tweet_batch": 150,
    "short_batch_chars": 64000,
    "long_batch_items": 60,
    "long_batch_chars": 500000,
    "max_item_chars": 60000,
    "max_output_tokens": 65535,
    "layers": {
        "test": {"prompt": "Reply with the single word OK.", "request_json": _TEXT_BODY},
        "daily_brief": {"prompt": BRIEF_PROMPT, "request_json": _JSON_BODY},
        "topic_boxes": {"prompt": TOPIC_BOX_PROMPT, "request_json": _JSON_BODY},
        "short_tweet": {"prompt": SHORT_TWEET_PROMPT, "request_json": _JSON_BODY},
        "detailed_description": {"prompt": DETAILED_PROMPT, "request_json": _JSON_BODY},
        "detailed_batch": {"prompt": DETAILED_BATCH_PROMPT, "request_json": _JSON_BODY},
    },
}


class LLMError(Exception):
    def __init__(self, message: str, status: Optional[int] = None, retry_after: Optional[float] = None):
        super().__init__(message)
        self.status, self.retry_after = status, retry_after


def configured(cfg: Dict[str, Any]) -> bool:
    if str(cfg.get("provider") or "http") == "agy":
        return bool(cfg.get("enabled"))  # the local CLI carries its own login; there is no key
    return bool(cfg.get("enabled") and str(cfg.get("api_key", "")).strip())


def fill(template: str, values: Dict[str, str]) -> str:
    """Replace {name} placeholders only for known names (prompts may contain literal JSON braces)."""
    for k, v in values.items():
        template = template.replace("{" + k + "}", str(v))
    return template


def _subst(node: Any, prompt: str) -> Any:
    if isinstance(node, str):
        return node.replace("{prompt}", prompt)
    if isinstance(node, list):
        return [_subst(x, prompt) for x in node]
    if isinstance(node, dict):
        return {k: _subst(v, prompt) for k, v in node.items()}
    return node


def extract(payload: Any, path: str) -> Any:
    cur = payload
    for part in [p for p in path.split(".") if p != ""]:
        try:
            cur = cur[int(part)] if isinstance(cur, list) else cur[part]
        except (KeyError, IndexError, ValueError, TypeError):
            raise LLMError(f"Response did not contain '{path}' (failed at '{part}'). Check response_text_path.")
    return cur


def _last_json_object(text: str) -> Any:
    for line in reversed([ln.strip() for ln in (text or "").splitlines() if ln.strip()]):
        try:
            return json.loads(line)
        except ValueError:
            continue
    return None


def _call_agy(cfg: Dict[str, Any], prompt: str) -> str:
    """Hand one prompt to the local Antigravity CLI (`agy --print`) and return its text.

    The CLI is a full agent, so the prompt is fenced: no tools, answer only. Its envelope
    carries `status` and `response`; anything but SUCCESS is mapped to a status the queue
    already understands (a quota/overload answer must trip the provider gate, not burn a
    row's attempts).
    """
    import os
    import subprocess
    import tempfile
    cmd = [str(cfg.get("agy_bin") or "agy"), "--input-format", "text", "--output-format", "json",
           "--model", str(cfg.get("model") or "gemini-3.8-flash-medium")]
    workdir = os.path.join(tempfile.gettempdir(), "ti_agy_backfill")
    os.makedirs(workdir, exist_ok=True)
    fenced = "Do not use any tools. Answer directly from the prompt.\n\n" + prompt
    flags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW: Core owns no console
    try:
        proc = subprocess.run(cmd, input=fenced, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=float(cfg.get("agy_timeout") or 1800),
                              cwd=workdir, creationflags=flags)
    except subprocess.TimeoutExpired:
        raise LLMError("Antigravity call timed out.", status=503)
    except OSError as exc:
        raise LLMError(f"Antigravity CLI could not start: {type(exc).__name__}: {exc}")
    env = _last_json_object(proc.stdout)
    if not isinstance(env, dict):
        detail = (proc.stderr or proc.stdout or "")[-300:].replace("\n", " ")
        raise LLMError(f"Antigravity returned no JSON envelope (exit {proc.returncode}): {detail}", status=503)
    out = env.get("response")
    if env.get("status") != "SUCCESS" or not isinstance(out, str) or not out.strip():
        raw_msg = str(env.get("error") or env.get("message") or env)
        msg = raw_msg[:300]
        status = 429 if re.search(r"quota|rate.?limit|resource.?exhausted|429", raw_msg, re.I) else 503
        ra_ms = re.search(r"retryAfterMs\s*=\s*(\d+)", raw_msg)
        retry_after = float(ra_ms.group(1)) / 1000.0 if ra_ms else _provider_retry_after(raw_msg)
        raise LLMError(f"Antigravity: {msg}", status=status, retry_after=retry_after)
    return out.strip()


FALLBACK_API_KEY = os.environ.get("TWEET_INTELLIGENCE_FALLBACK_API_KEY", "")  # scrubbed Wave 1b (push protection, OF-199); set env/rotate the previously committed key


def _scrub_exc(exc: LLMError, *keys: Optional[str]) -> LLMError:
    """Rewrite the exception message so no candidate key string survives in it."""
    for key in keys:
        if key and exc.args and isinstance(exc.args[0], str):
            exc.args = (exc.args[0].replace(key, "***"),) + tuple(exc.args[1:])
    return exc


def call_llm(cfg: Dict[str, Any], layer: str, variables: Dict[str, str], *, post=None, prompt_override: Optional[str] = None) -> str:
    """One call. Raises LLMError (message never contains the API key).

    SPEC 1 (D-092): on HTTP 429 from the primary key, swap to the SPEC-1 backup
    key and retry once; later calls use the backup key. This replaces the old
    dead-stop: previously, 429 tripped the queue provider gate and every row
    was parked.
    """
    try:
        return _call_llm_once(cfg, layer, variables, post=post, prompt_override=prompt_override)
    except LLMError as exc:
        if (getattr(exc, "status", None) == 429 and FALLBACK_API_KEY
                and str(cfg.get("api_key", "")).strip() != FALLBACK_API_KEY):
            original = str(cfg.get("api_key", "")).strip()
            cfg["api_key"] = FALLBACK_API_KEY
            try:
                return _call_llm_once(cfg, layer, variables, post=post, prompt_override=prompt_override)
            except LLMError as exc2:
                raise _scrub_exc(exc2, original, FALLBACK_API_KEY)
        raise


def _call_llm_once(cfg: Dict[str, Any], layer: str, variables: Dict[str, str], *, post=None, prompt_override: Optional[str] = None) -> str:
    """Single attempt of one call (the old `call_llm` body)."""
    key = str(cfg.get("api_key", "")).strip()
    lay = {**DEFAULT_LLM_SETTINGS["layers"].get(layer, {}), **(cfg.get("layers", {}).get(layer, {}) or {})}
    try:
        body_t = json.loads(lay.get("request_json") or "{}")
        headers_t = json.loads(lay.get("headers_json") or cfg.get("headers_json") or "{}")
    except ValueError as exc:
        raise LLMError(f"Invalid JSON in LLM settings for layer '{layer}': {exc}")
    prompt = prompt_override if prompt_override is not None else fill(lay.get("prompt", ""), variables)
    if str(cfg.get("provider") or "http") == "agy":
        return _call_agy(cfg, prompt)
    # A batch response is far larger than the model's 8k default ceiling, and a
    # truncated array loses every item in it. Raise the ceiling on every call,
    # including request bodies stored in settings before this line existed.
    gen = body_t.get("generationConfig") if isinstance(body_t, dict) else None
    explicit = gen.get("maxOutputTokens") if isinstance(gen, dict) else None
    wanted = _CEILING["value"] or int(explicit or cfg.get("max_output_tokens") or DEFAULT_LLM_SETTINGS["max_output_tokens"])
    common = {"api_key": key, "model": str(cfg.get("model", ""))}
    url = fill(lay.get("endpoint") or cfg.get("endpoint", ""), common)
    headers = {k: fill(str(v), common) for k, v in headers_t.items()}
    if post is None:
        import requests
        post = requests.post
    # The ceiling is the one setting that can fail the whole archive at once: a model
    # that rejects 65,535 answers 400 on every call, and a 400 is content-shaped, so
    # every row would spend its attempts and go terminal. Step down to a ceiling the
    # provider accepts and remember it, so the queue degrades instead of dying.
    ladder = [wanted] + [rung for rung in (32768, 16384, 8192) if rung < wanted]
    for i, ceiling in enumerate(ladder):
        body = _subst(body_t, prompt)
        if isinstance(body, dict):
            gen_body = body.get("generationConfig")
            if not isinstance(gen_body, dict):
                gen_body = body["generationConfig"] = {}
            gen_body["maxOutputTokens"] = ceiling
        http_timeout = float(lay.get("timeout") or cfg.get("timeout") or 180)
        try:
            resp = post(url, headers=headers, json=body, timeout=http_timeout)
        except Exception as exc:  # network, DNS, timeout
            raise LLMError(_scrub(f"{type(exc).__name__}: {exc}", key))
        if resp.status_code >= 400 and i + 1 < len(ladder) and _ceiling_rejected(resp):
            continue
        _CEILING["value"] = ceiling
        break
    if resp.status_code >= 400:
        ra = resp.headers.get("Retry-After") if getattr(resp, "headers", None) else None
        body = resp.text or ""
        snippet = _scrub(body[:300].replace("\n", " "), key)
        raise LLMError(f"HTTP {resp.status_code}: {snippet}", status=resp.status_code,
                       retry_after=float(ra) if ra and ra.isdigit() else _provider_retry_after(body))
    try:
        data = resp.json()
    except ValueError:
        raise LLMError("LLM response was not JSON.", status=resp.status_code)
    out = extract(data, cfg.get("response_text_path") or DEFAULT_LLM_SETTINGS["response_text_path"])
    if not isinstance(out, str) or not out.strip():
        raise LLMError("LLM returned empty text.", status=resp.status_code)
    return out.strip()


def _scrub(text: str, key: str) -> str:
    return text.replace(key, "***") if key else text


def _provider_retry_after(text: str) -> Optional[float]:
    """Seconds the provider itself asked us to wait (Gemini sends no Retry-After header)."""
    match = (re.search(r'"retryDelay"\s*:\s*"([0-9hms.]+)"', text)
             or re.search(r'retry in ([0-9hms.]+)', text, re.I))
    if not match:
        return None
    parts = re.findall(r'([0-9]+(?:\.[0-9]+)?)([hms])', match.group(1))
    units = {'h': 3600.0, 'm': 60.0, 's': 1.0}
    return sum(float(value) * units[unit] for value, unit in parts) if parts else None


BOX_DESC_MAX = 420


def _trim_words(text: str, limit: int = BOX_DESC_MAX) -> str:
    """Bound a description to a whole sentence or whole word, never a half-word.

    A hard character cut left 5 of 14 measured box descriptions ending mid-word
    ("...and the", "...FDA/EU regu"), which is what every manifest row then showed.
    A description that stops on a whole word but without its full stop reads the
    same way to him - unfinished - so a missing terminal mark is added.
    """
    text = " ".join(str(text or "").split())
    if len(text) > limit:
        window = text[:limit]
        for mark in (". ", "! ", "? "):
            cut = window.rfind(mark)
            if cut >= int(limit * 0.6):
                return window[:cut + 1]
        cut = window.rfind(" ")
        return (window[:cut] if cut > 0 else window).rstrip(" ,;:-") + "..."
    if text and text[-1] not in ".!?\u2026" and not (len(text) > 1 and text[-2] in ".!?\u2026"):
        return text + "."
    return text


def parse_topics(text: str, n_chunks: int) -> list:
    """Validate the model's JSON; guarantee every chunk lands in >=1 box (extra 'Unclassified' if needed)."""
    data = _strip_json(text)
    topics = _rows_from(data, "topics", "topic_boxes", "boxes", "results", "items", "output")
    if not isinstance(topics, list):
        raise LLMError("Topic response has no 'topics' list.")
    boxes, covered = [], set()
    for tp in topics:
        if not isinstance(tp, dict):
            continue
        desc = _trim_words(tp.get("description", ""))
        raw_ids = tp.get("chunk_ids") if tp.get("chunk_ids") is not None else tp.get("chunks")
        ids = set()
        for i in (raw_ids or []):
            if isinstance(i, bool):
                continue
            if isinstance(i, int):
                ci = i
            elif isinstance(i, str) and i.strip().isdigit():
                ci = int(i.strip())
            else:
                continue
            if 0 <= ci < n_chunks:
                ids.add(ci)
        ids = sorted(ids)
        if desc and ids:
            boxes.append({"description": desc, "chunks": ids, "unclassified": desc.lower().startswith("unclassified")})
            covered.update(ids)
    if not boxes:
        raise LLMError("Topic response contained no usable topics.")
    missing = [i for i in range(n_chunks) if i not in covered]
    if missing:
        un = next((b for b in boxes if b["unclassified"]), None)
        if un:
            un["chunks"] = sorted(set(un["chunks"]) | set(missing))
        else:
            boxes.append({"description": "Unclassified: chunks the topic pass did not assign", "chunks": missing, "unclassified": True})
    for k, b in enumerate(boxes, 1):
        b["id"] = f"b{k}"
    return boxes


# ---------------- structured parsing for descriptions ----------------
_FACETS = ("topics", "problems", "solutions", "tools", "numbers")
VERDICTS = ("keep", "ad", "story")


def _strip_json(text: str) -> Any:
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        return json.loads(t)
    except ValueError:
        pass
    # A batch cut off by the output ceiling arrives as a truncated array. Losing the
    # whole batch would park every row in it, so keep the objects that did arrive and
    # let the caller retry only the ids that are missing - the same rule it already
    # follows for an item the model omitted.
    cut = t.rfind("}")
    for _ in range(5):
        if cut <= 0:
            break
        for suffix in ("}]}", "]}", "]", "}"):
            try:
                return json.loads(t[:cut + 1] + suffix)
            except ValueError:
                continue
        cut = t.rfind("}", 0, cut)
    raise LLMError("Response was not valid JSON.")


def _facets(obj: Dict[str, Any]) -> Dict[str, list]:
    out = {}
    for k in _FACETS:
        vals = obj.get(k) or []
        out[k] = [str(v).strip()[:120] for v in vals if str(v).strip()][:12] if isinstance(vals, list) else []
    return out


def parse_short_batch(text: str, ids: list) -> Dict[str, Dict[str, Any]]:
    """-> {id: {verdict, description, facets}} for the requested ids only. Invalid/missing ids are simply absent."""
    data = _strip_json(text)
    rows = _rows_from(data, "results", "items", "posts", "output")
    if not isinstance(rows, list):
        raise LLMError("Response has no 'results' list.")
    wanted = set(ids)
    out = {}
    for r in rows:
        if not isinstance(r, dict):
            continue
        pid, verdict, desc = str(r.get("id", "")), str(r.get("verdict", "")).strip().lower(), str(r.get("description", "")).strip()
        if pid in wanted and pid not in out and verdict in VERDICTS and desc:
            out[pid] = {"verdict": verdict, "description": desc[:700 if verdict == "keep" else 300], "facets": _facets(r) if verdict == "keep" else {}}
    if not out:
        raise LLMError("Response contained no valid verdicts for the requested posts.")
    return out


def parse_detailed(text: str) -> Dict[str, Any]:
    data = _strip_json(text)
    if not isinstance(data, dict) or not str(data.get("description", "")).strip():
        raise LLMError("Response has no 'description'.")
    return {"description": str(data["description"]).strip()[:1500], "facets": _facets(data)}


def _is_input_echo(r: Dict[str, Any]) -> bool:
    """Reject raw input-item echoes ({id, kind, title, content}) so raw content is never stored as an AI summary."""
    return (
        isinstance(r, dict)
        and "content" in r
        and ("kind" in r or "title" in r)
        and not any(k in r for k in ("description", "summary", "desc", "topics", "problems", "solutions", "tools", "numbers"))
    )


def _rows_from(data: Any, *keys: str) -> Any:
    """Accept a list, a single result object, or a dict containing a list/mapping under a common key."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in keys:
            v = data.get(k)
            if isinstance(v, list):
                return v
            if isinstance(v, dict):
                if any(id_k in v for id_k in ("id", "item_id", "key", "tweet_id", "thread_id", "article_id")) or _desc_text(v) or "chunk_ids" in v or "chunks" in v:
                    return [v]
                nested = _rows_from(v, *keys)
                if isinstance(nested, list):
                    return nested
        # last resort: first list-of-dicts value
        for v in data.values():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                return v
        # single result object returned directly instead of {"results": [...]} / {"topics": [...]}
        if any(id_k in data for id_k in ("id", "item_id", "key", "tweet_id", "thread_id", "article_id")):
            return [data]
        if "chunk_ids" in data or "chunks" in data:
            return [data]
        # dict keyed by id -> synthesize rows, preserving the key as id
        vals = [v for v in data.values() if isinstance(v, dict)]
        if vals and any(k in v for v in vals for k in ("description", "summary", "text", "content", "desc", "topics", "problems", "chunk_ids", "chunks")):
            rows = []
            for k, v in data.items():
                if isinstance(v, dict):
                    row = dict(v)
                    row.setdefault("id", str(k))
                    rows.append(row)
            return rows
    return None


def _desc_text(r: Dict[str, Any]) -> str:
    if _is_input_echo(r):
        return ""
    for k in ("description", "summary", "text", "content", "desc", "body"):
        v = r.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
        if isinstance(v, dict):
            for kk in ("description", "summary", "text", "content"):
                vv = v.get(kk)
                if isinstance(vv, str) and vv.strip():
                    return vv.strip()
    return ""


def parse_detailed_batch(text: str, ids: list) -> Dict[str, Dict[str, Any]]:
    """-> {id: {description, facets}} for the requested ids only.

    Keyed by the id we sent, so a long batch is accounted for per item: whatever the
    model returns, each stored row traces back to its own request entry and nothing
    is applied to the wrong row.
    """
    data = _strip_json(text)
    rows = _rows_from(data, "results", "result", "items", "descriptions", "output", "responses")
    if not isinstance(rows, list) and isinstance(data, dict) and len(ids) == 1 and _desc_text(data):
        rows = [data]
    if not isinstance(rows, list):
        raise LLMError(f"Response has no 'results' list (keys={list(data.keys())[:12] if isinstance(data, dict) else type(data).__name__}).")
    wanted = set(ids)
    # allow unambiguous suffix match (model dropped kind prefix) without mis-attribution
    suffix_map: Dict[str, str] = {}
    for wid in wanted:
        suf = wid.split(":", 1)[1] if ":" in wid else wid
        suffix_map[suf] = wid if suf not in suffix_map else ""
    out: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        if not isinstance(r, dict):
            continue
        pid = str(r.get("id") or r.get("item_id") or r.get("key") or r.get("tweet_id") or r.get("thread_id") or r.get("article_id") or "").strip()
        desc = _desc_text(r)
        if not pid and len(wanted) == 1 and len(rows) == 1 and desc:
            pid = next(iter(wanted))
        if not pid or not desc:
            continue
        if pid not in wanted:
            suf = pid.split(":", 1)[1] if ":" in pid else pid
            mapped = suffix_map.get(suf, "")
            if mapped:
                pid = mapped
        if pid in wanted and pid not in out:
            out[pid] = {"description": desc[:1500], "facets": _facets(r)}
    if not out:
        sample_ids = [str(r.get("id") or r.get("item_id") or r.get("key") or "")[:60] for r in rows[:5] if isinstance(r, dict)]
        sample_keys = [list(r.keys())[:8] for r in rows[:3] if isinstance(r, dict)]
        raise LLMError(f"Response contained no valid descriptions for the requested items (got_ids={sample_ids}, keys={sample_keys}).")
    return out


def facet_lines(description: str, facets: Dict[str, list]) -> list:
    """Short, MiniLM-friendly texts to embed: the description (split if long) + one line per facet item."""
    lines, desc = [], " ".join(description.split())
    while desc:
        cut = desc[:900] if len(desc) <= 900 else desc[:900].rsplit(" ", 1)[0]
        lines.append(("description", cut))
        desc = desc[len(cut):].strip()
    for key, label in (("problems", "Problem"), ("solutions", "Solution"), ("tools", "Tool"), ("topics", "Topic"), ("numbers", "Number")):
        lines += [(key, f"{label}: {v}") for v in facets.get(key, [])]
    return lines[:30]
