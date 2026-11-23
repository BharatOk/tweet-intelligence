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
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time


def _parse_args(argv):
    model = "opencode/iceman-free"
    prompt = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--model" and i + 1 < len(argv):
            model = argv[i + 1]
            i += 2
        elif a.startswith("--model="):
            model = a.split("=", 1)[1]
            i += 1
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
    return model, prompt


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


def _clean(text):
    """Return the first valid JSON value in text, or text unchanged if none."""
    s = (text or "").strip()
    if not s:
        return s
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s)
    dec = json.JSONDecoder()
    for start, ch in enumerate(s):
        if ch not in "{[":
            continue
        try:
            obj, end = dec.raw_decode(s[start:])
            return s[start:start + end].strip()
        except ValueError:
            continue
    return text.strip()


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
    model, prompt = _parse_args(sys.argv[1:])
    # (2) Structured layers all say "Return ONLY JSON"; reinforce it because
    # big-pickle otherwise prepends "I'll read the prompt file..." narration.
    if "Return ONLY JSON" in prompt:
        prompt += ("\n\nOUTPUT RULES: Return ONLY the raw JSON object. No preamble, no narration, "
                   "no mention of files or tools, no explanation, no markdown fences. "
                   "Your entire response must begin with { and end with }.")
    opencode = os.path.join(os.environ.get("APPDATA", ""), "npm", "opencode.cmd")
    workdir = tempfile.mkdtemp(prefix="ti_oc_")
    pf = os.path.join(workdir, "prompt.txt")
    with open(pf, "w", encoding="utf-8", errors="replace") as f:
        f.write(prompt)
    err = ""
    last_rc = -1
    # (4) Retry empty/transient replies, at most 3 attempts total.
    for attempt in range(3):
        try:
            r = subprocess.run(
                [opencode, "run", "--format", "json", "--model", model, f"@{pf}"],
                cwd=workdir, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=600,
            )
            last_rc = r.returncode
            text = _extract_text(r.stdout)
            if r.returncode == 0 and text:
                # (3) first-JSON extraction + topic normalization.
                print(json.dumps({"status": "SUCCESS", "response": _normalize_topics(_clean(text), prompt)}))
                return
            err = _extract_error(r.stdout, r.stderr) or f"rc={r.returncode}: no text output"
        except Exception as e:  # transport/timeout
            err = f"{type(e).__name__}: {e}"
        if attempt < 2:
            time.sleep(2 + 3 * attempt)
    print(json.dumps({"status": "ERROR", "error": f"rc={last_rc}: {err}"}))
    sys.exit(1)


if __name__ == "__main__":
    main()
