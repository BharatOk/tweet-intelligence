#!/usr/bin/env python3
"""Stage 2 adapter (D-092): drive the `opencode.cmd` CLI for the backlog phase.

Replaces the `agy` binary path (`backend/tweet_intelligence/llm.py` `_call_agy` contract):
accepts the same argv shape (`--model <id> [--input-format text --output-format json]`),
runs `opencode.cmd run --format json --model <id> <prompt>`, and emits the same
envelope the queue expects: `{"status":"SUCCESS","response":...}` or a non-SUCCESS status.

Scope note (counseled): this is a separate *unprotected* wrapper file (no llm*.py edits).
Quota for backlog models (classifier=opencode/iceman-free, hydrogen=opencode/big-pickle)
was verified live with the transport probe; end-to-end LLM generation via the free models
was still quota-limited at the time of writing - treat the first real generation as the
validation point, not assume it works from this probe alone.
"""
import json
import os
import subprocess
import sys
import tempfile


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
                prompt = open(argv[i + 1], encoding="utf-8").read()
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
        # Read it there so the real topic-box / description prompt is used.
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


def main():
    model, prompt = _parse_args(sys.argv[1:])
    opencode = os.path.join(os.environ.get("APPDATA", ""), "npm", "opencode.cmd")
    workdir = tempfile.mkdtemp(prefix="ti_oc_")
    # opencode.cmd accepts `run --format json --model <id> <prompt>`; write prompt
    # to a file to avoid argv-length limits.
    pf = os.path.join(workdir, "prompt.txt")
    with open(pf, "w", encoding="utf-8") as f:
        f.write(prompt)
    try:
        r = subprocess.run(
            [opencode, "run", "--format", "json", "--model", model, f"@{pf}"],
            cwd=workdir, capture_output=True, text=True, timeout=600,
        )
    except Exception as e:  # transport/timeout
        print(json.dumps({"status": "ERROR", "error": f"{type(e).__name__}: {e}"}))
        sys.exit(1)
    text = _extract_text(r.stdout)
    if r.returncode == 0 and text:
        print(json.dumps({"status": "SUCCESS", "response": text}))
    else:
        err = (r.stderr or "")[:400]
        print(json.dumps({"status": "ERROR", "error": f"rc={r.returncode}: {err}"}))
        sys.exit(1)


if __name__ == "__main__":
    main()
