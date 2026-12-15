#!/usr/bin/env python3
"""Stage 2 adapter (D-092): drive the `opencode.cmd` CLI as the `agy` binary.

Durable replacement for the Antigravity CLI path (`llm.py::_call_agy` contract):
accepts the same argv (`--model <id> [--input-format text --output-format json]`),
runs `opencode.cmd run --format json --model <id> <@promptfile>`, and emits the
envelope the queue expects: {"status":"SUCCESS","response":...} or an ERROR status.

Invoked through the COMMITTED wrapper `scripts/agy_adapter.cmd` (Windows cannot
exec a .py directly as argv[0] -> WinError 193). All hardening lives HERE so it
holds regardless of wrapper:
  1. encoding=replace on stdin/stdout/stderr + prompt file (kills lone surrogates
     coming from stored DB text) - the .cmd also sets
     PYTHONIOENCODING=utf-8:replace as a belt-and-braces measure.
  2. SUCCESS response is the FIRST valid JSON value in the model output; models
     like big-pickle narrate before the JSON ("I'll read the prompt file...").
  3. topic-box replies: coerce string chunk_ids to ints and remap global->local
     indices so llm.parse_topics can use them.
  4. up to 3 attempts on empty/transient replies (never hammer further).
  5. OF-198 Option B: per-layer model routing INSIDE the adapter. Core passes one
     global --model for every layer; we detect the layer from the live prompt
     signature and re-resolve the model from settings.json (llm.layers.<layer>.model,
     falling back to the hardcoded SPEC-4 map). Zero protected-file edits.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

# OF-198 / SPEC 4. The global default is inverted to the hydrogen-class model; the
# classifier (short_tweet) is the flash-lite equivalent. Detailed + topic boxes are
# hydrogen-class. These are the fallback when settings.json carries no per-layer model.
GLOBAL_DEFAULT_MODEL = "opencode/big-pickle"
SPEC_LAYER_MODEL = {
    "short_tweet": "opencode/iceman-free",
    "topic_boxes": "opencode/big-pickle",
    "detailed_description": "opencode/big-pickle",
    "detailed_batch": "opencode/big-pickle",
    "media_vision": "opencode/muse-ember-1.1-free",
}


def _llm_settings_path():
    override = os.environ.get("TI_SETTINGS_PATH")
    if override:
        return override
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(root, "data", "settings.json")


def _load_llm_settings():
    """Read the llm block fresh each process. Never raises - degrade to the map."""
    try:
        with open(_llm_settings_path(), encoding="utf-8") as f:
            data = json.load(f)
        return data.get("llm") if isinstance(data, dict) else None
    except Exception:
        return None


def detect_layer(prompt):
    """Return the SPEC layer whose exact live prompt signature is present, else None.

    Every marker is taken from the installed prompt templates in llm.py and the
    topic-box MERGE pass in llm_queue.py:334. Core fences prompts with a
    'Do not use any tools' prefix, so markers are searched anywhere in the text.
    """
    p = prompt or ""
    signatures = (
        ("topic_boxes", ("You are merging topic boxes produced from consecutive windows", "INPUT_TOPICS:")),
        ("topic_boxes", ("You are indexing one long video transcript for a research archive", "CHUNKS:")),
        ("short_tweet", ("You index X posts for a sales/GTM research archive", "POSTS (one JSON object per line):")),
        ("detailed_batch", ("Describe EACH item below for a sales/GTM research archive", "ITEMS (one JSON object per line):")),
        ("detailed_description", ("for a sales/GTM research archive so a researcher can decide whether to read it", "TITLE:", "CONTENT:")),
        ("media_vision", ("vision_summary", "ocr_text")),
        ("test", ("Reply with the single word OK.",)),
    )
    for layer, markers in signatures:
        if all(m in p for m in markers):
            return layer
    return None


def _route(prompt, argv_model, explicit, llm_cfg):
    """Resolve the model this call actually uses -> {model, layer, source}."""
    cfg = llm_cfg if isinstance(llm_cfg, dict) else {}
    global_model = str(cfg.get("model") or "").strip() or GLOBAL_DEFAULT_MODEL
    if not global_model.startswith("opencode/"):
        global_model = GLOBAL_DEFAULT_MODEL
    layer = detect_layer(prompt)

    # Guardrail 1: an explicit non-default opencode/* argv from the caller WINS.
    if explicit and argv_model and argv_model.startswith("opencode/") and argv_model != global_model:
        return {"model": argv_model, "layer": layer, "source": "caller"}
    # Guardrail 2: a non-OpenCode ID (the bogus HTTP gemini-3.8-flash fallback) is
    # neutralised to the global model - it can never be passed to this CLI.
    if explicit and argv_model and not argv_model.startswith("opencode/"):
        return {"model": global_model, "layer": layer, "source": "global"}

    # Normal Core path: argv == global default, so route per detected layer.
    if layer:
        lay = (cfg.get("layers") or {}).get(layer) or {}
        configured = str(lay.get("model") or "").strip()
        if configured.startswith("opencode/"):
            return {"model": configured, "layer": layer, "source": "settings"}
        mapped = SPEC_LAYER_MODEL.get(layer)
        if mapped:
            return {"model": mapped, "layer": layer, "source": "spec"}
    # Guardrail 3: unrecognised prompt (or no settings/map entry) keeps the global model.
    return {"model": global_model, "layer": layer, "source": "global"}


def _parse_args(argv):
    model = GLOBAL_DEFAULT_MODEL
    explicit = False
    prompt = None
    image_path = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--model" and i + 1 < len(argv):
            model = argv[i + 1]
            explicit = True
            i += 2
        elif a.startswith("--model="):
            model = a.split("=", 1)[1]
            explicit = True
            i += 1
        elif a == "--image" and i + 1 < len(argv):
            image_path = argv[i + 1]
            i += 2
        elif a in ("--input-format", "--output-format", "--input"):
            if a == "--input-format" and i + 1 < len(argv):
                i += 2
            elif a == "--output-format" and i + 1 < len(argv):
                i += 2
            elif a == "--input" and i + 1 < len(argv):
                prompt = open(argv[i + 1], encoding="utf-8", errors="replace").read()
                i += 2
            else:
                i += 1
        elif a.startswith("-"):
            i += 1
        else:
            if prompt is None:
                prompt = a
            i += 1
    if prompt is None:
        # Core's _call_agy hands the prompt via stdin with --input-format text.
        try:
            prompt = sys.stdin.read()
        except Exception:
            prompt = ""
    if not prompt or not prompt.strip():
        prompt = "Say ok."
    return model, prompt, explicit, image_path


def _extract_text(stdout):
    texts = []
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        part = (d.get("part") or {})
        if part.get("type") == "text" and part.get("text"):
            texts.append(part["text"])
    return "\n".join(texts).strip()


def _extract_error(stdout, stderr):
    """Pull the most actionable error out of opencode --format json output."""
    msgs = []
    for raw in ((stdout or "") + "\n" + (stderr or "")).splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        # stream event: {"type":"error","error":{...}} or {"type":"error",...}
        if d.get("type") == "error":
            e = d.get("error") if isinstance(d.get("error"), dict) else d
            if isinstance(e, dict):
                msg = e.get("message") or e.get("name") or "opencode error"
                status = e.get("status")
                retry = e.get("retryAfterMs")
                extra = []
                if status is not None:
                    extra.append(f"status={status}")
                if retry is not None:
                    extra.append(f"retryAfterMs={retry}")
                body = ((e.get("response") or {}).get("body") or "")
                if body and body not in str(msg):
                    extra.append(f"body={str(body)[:200]}")
                msgs.append(str(msg) + (f" ({', '.join(extra)})" if extra else ""))
    if msgs:
        # keep first and last if different - first often has root cause
        uniq = []
        for m in msgs:
            if m not in uniq:
                uniq.append(m)
        return " | ".join(uniq[:2])[:500]
    return ((stderr or stdout or "")[:500]).strip()


def _clean(text, prompt=None):
    """Return the best schema-matching JSON value in text, or text unchanged if none."""
    s = (text or "").strip()
    if not s:
        return s
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s)
    dec = json.JSONDecoder()
    candidates = []
    pos = 0
    while pos < len(s):
        ch = s[pos]
        if ch not in "{[":
            pos += 1
            continue
        try:
            obj, end = dec.raw_decode(s[pos:])
            candidates.append((obj, s[pos:pos + end].strip()))
            pos += max(1, end)
        except ValueError:
            pos += 1
    if not candidates:
        return text.strip()
    layer = detect_layer(prompt) if prompt else None
    if layer == "topic_boxes":
        for obj, raw in candidates:
            if isinstance(obj, dict) and any(k in obj for k in ("topics", "topic_boxes", "boxes")):
                return raw
    elif layer in ("short_tweet", "detailed_batch"):
        for obj, raw in candidates:
            if isinstance(obj, dict) and any(k in obj for k in ("results", "items", "posts", "descriptions")):
                return raw
            if isinstance(obj, list) and obj and isinstance(obj[0], dict):
                return raw
    elif layer == "detailed_description":
        for obj, raw in candidates:
            if isinstance(obj, dict) and "description" in obj:
                return raw
    # Avoid returning an echoed input item ({id, kind, title, content}) if another candidate exists.
    for obj, raw in candidates:
        if isinstance(obj, dict) and "content" in obj and ("kind" in obj or "title" in obj) and "description" not in obj:
            continue
        return raw
    return candidates[0][1]


def _normalize_topics(cleaned: str, prompt: str) -> str:
    """Harden topic-box replies: coerce string chunk_ids and remap global->local."""
    try:
        data = json.loads(cleaned)
    except ValueError:
        return cleaned
    if not (isinstance(data, dict) and isinstance(data.get("topics"), list)):
        return cleaned
    idx = [int(m.group(1)) for m in re.finditer(r"^\[(\d+)\]", prompt, re.M)]
    n = max(idx) + 1 if idx else None
    changed = False
    for t in data["topics"]:
        if not isinstance(t, dict):
            continue
        cids = t.get("chunk_ids")
        if not isinstance(cids, list):
            continue
        fixed = []
        for c in cids:
            if isinstance(c, bool):
                continue
            if isinstance(c, int):
                fixed.append(c)
            elif isinstance(c, str) and c.strip().lstrip("-").isdigit():
                fixed.append(int(c.strip()))
            else:
                fixed.append(c)
        ints = [c for c in fixed if isinstance(c, int)]
        if n and ints and all(isinstance(c, int) and c >= n for c in fixed):
            fixed = [c % n if isinstance(c, int) else c for c in fixed]
        if fixed != cids:
            t["chunk_ids"] = fixed
            changed = True
    return json.dumps(data, ensure_ascii=False) if changed else cleaned


def main():
    # (1) Encoding hardening: stored text can carry lone surrogates; never let a
    # decode/encode error abort an otherwise good reply.
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    argv_model, prompt, explicit, image_path = _parse_args(sys.argv[1:])
    # OF-198: resolve the per-layer model before spawning the CLI.
    route = _route(prompt, argv_model, explicit, _load_llm_settings())
    model = route["model"]
    # (2) Structured layers all say "Return ONLY JSON"; reinforce it because
    # big-pickle otherwise prepends "I'll read the prompt file..." narration or echoes input keys.
    if "Return ONLY JSON" in prompt:
        extra_rule = ""
        if route["layer"] == "detailed_batch":
            extra_rule = (' Return {"results":[{"id":"...","description":"...","topics":[],"problems":[],"solutions":[],"tools":[],"numbers":[]}]}. '
                          'Never echo input keys like "kind" or "content".')
        elif route["layer"] == "topic_boxes":
            extra_rule = ' Return {"topics":[{"description":"...","chunk_ids":[0,1]}]}.'
        elif route["layer"] == "short_tweet":
            extra_rule = ' Return {"results":[{"id":"...","verdict":"keep|ad|story","description":"...","topics":[],"problems":[],"solutions":[],"tools":[]}]}.'
        prompt += ("\n\nOUTPUT RULES: Return ONLY the raw JSON object. No preamble, no narration, "
                   "no mention of files or tools, no explanation, no markdown fences. "
                   "Your entire response must begin with { and end with }." + extra_rule)
    opencode = os.path.join(os.environ.get("APPDATA", ""), "npm", "opencode.cmd")
    workdir = tempfile.mkdtemp(prefix="ti_oc_")
    pf = os.path.join(workdir, "prompt.txt")
    with open(pf, "w", encoding="utf-8", errors="replace") as f:
        f.write(prompt)
    err = ""
    last_rc = -1
    # (4) Retry empty/transient replies, at most 2 attempts total (2 * 450s < 1800s agy_timeout).
    # Never retry 429/FreeUsageLimitError/quota exhaustion.
    for attempt in range(2):
        try:
            cmd = [opencode, "run", "--format", "json", "--model", model]
            if image_path and os.path.isfile(image_path):
                cmd.extend(["--file", image_path])
            cmd.append(f"@{pf}")
            r = subprocess.run(
                cmd,
                cwd=workdir, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=450,
            )
            last_rc = r.returncode
            text = _extract_text(r.stdout)
            if r.returncode == 0 and text:
                # (3) schema-aware JSON extraction + topic normalization.
                # OF-198: emit the resolved model/layer in the envelope for observability.
                print(json.dumps({"status": "SUCCESS", "response": _normalize_topics(_clean(text, prompt), prompt),
                                  "model": model, "layer": route["layer"], "route": route["source"]}))
                return
            err = _extract_error(r.stdout, r.stderr) or f"rc={r.returncode}: no text output"
            if re.search(r"429|freeusagelimiterror|usage limit|rate.?limit|quota", err, re.I):
                break
        except Exception as e:  # transport/timeout
            err = f"{type(e).__name__}: {e}"
        if attempt < 1:
            time.sleep(2 + 3 * attempt)
    print(json.dumps({"status": "ERROR", "error": f"rc={last_rc}: {err}",
                      "model": model, "layer": route["layer"], "route": route["source"]}))
    sys.exit(1)


if __name__ == "__main__":
    main()
