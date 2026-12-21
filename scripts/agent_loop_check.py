#!/usr/bin/env python3
"""Dual-transport E2E, adversarial MCP red-team, and live DB-vs-doc drift gate.

Runs the identical evaluation suite against BOTH:
  - Streamable HTTP: POST http://127.0.0.1:3011/mcp
  - Legacy stdio:    bin/ti-mcp.exe

Python 3 stdlib only. Never prints secret tokens. Never creates visible windows.
"""

from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
REF_RE = re.compile(r"\b(?:tweet|thread|article|youtube|linkedin):[^\s\],|)'\"]+")
PULL_HARD_BUDGET_CEILING = 30000
MULTI_TURN_HARD_TOKEN_CEILING = 6000


def load_bridge_token() -> str:
    env_tok = os.environ.get("MCP_BRIDGE_TOKEN", "").strip()
    if env_tok:
        return env_tok
    candidates = [
        Path(".bridge_token"),
        Path(r"C:\Users\mohit\Downloads\tweet-intel-cloud-bridge\tweet-intel-cloud-bridge\windows_bridge\.bridge_token"),
    ]
    for p in candidates:
        if p.is_file():
            val = p.read_text(encoding="utf-8").strip()
            if val:
                return val
    return ""


def est_tokens(text: str) -> int:
    return math.ceil(len(text) / 4) if text else 0


def extract_refs(text: str, kind_prefix: str | None = None) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for m in REF_RE.findall(text):
        r = m.rstrip(".,;:)]}>")
        if kind_prefix and not r.startswith(kind_prefix + ":"):
            continue
        if r not in seen:
            seen.add(r)
            out.append(r)
    return out


class HTTPClient:
    def __init__(self, url: str, token: str):
        self.url = url
        self.token = token
        self._id = 0

    def _headers(self) -> dict[str, str]:
        h = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        return h

    def rpc(self, method: str, params: dict | None = None, timeout: int = 30) -> tuple[dict, float]:
        self._id += 1
        payload = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            payload["params"] = params
        req = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers=self._headers(),
            method="POST",
        )
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        ms = (time.perf_counter() - t0) * 1000.0
        raw = raw.strip()
        if raw.startswith("event:") or raw.startswith("data:"):
            data_lines = [ln[5:].strip() for ln in raw.splitlines() if ln.startswith("data:")]
            raw = data_lines[-1] if data_lines else "{}"
        return json.loads(raw), ms

    def get_status(self, status_url: str, timeout: int = 15) -> dict:
        hdrs = {"Accept": "application/json"}
        if self.token:
            hdrs["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(status_url, headers=hdrs, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8", errors="replace"))
        if isinstance(body, dict) and isinstance(body.get("data"), dict):
            return body["data"]
        return body

    def close(self) -> None:
        return None


class StdioClient:
    def __init__(self, bin_path: str, data_dir: str):
        self.bin_path = bin_path
        self.data_dir = data_dir
        self._id = 0
        self.proc: subprocess.Popen[str] | None = None

    def start(self) -> None:
        cmd = [self.bin_path, "-data-dir", self.data_dir]
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=CREATE_NO_WINDOW,
        )
        # Send initialize handshake
        self.rpc("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "agent_loop_check", "version": "1.0"},
        })

    def rpc(self, method: str, params: dict | None = None, timeout: int = 30) -> tuple[dict, float]:
        assert self.proc is not None and self.proc.stdin is not None and self.proc.stdout is not None
        self._id += 1
        payload = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            payload["params"] = params
        t0 = time.perf_counter()
        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()
        while True:
            line = self.proc.stdout.readline()
            if not line:
                stderr_out = self.proc.stderr.read() if self.proc.stderr else ""
                raise RuntimeError(f"stdio EOF waiting for id={self._id}: {stderr_out[:300]}")
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if obj.get("id") == self._id:
                ms = (time.perf_counter() - t0) * 1000.0
                return obj, ms

    def close(self) -> None:
        if self.proc is not None:
            try:
                if self.proc.stdin:
                    self.proc.stdin.close()
                self.proc.terminate()
                self.proc.wait(timeout=5)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
            self.proc = None


def call_tool(client: HTTPClient | StdioClient, name: str, args: dict) -> tuple[str, bool, bool, float, dict]:
    """Returns (text, is_error, is_rpc_error, ms, raw_response)."""
    resp, ms = client.rpc("tools/call", {"name": name, "arguments": args})
    if "error" in resp and resp["error"] is not None:
        return json.dumps(resp["error"]), True, True, ms, resp
    result = resp.get("result") or {}
    is_err = bool(result.get("isError", False))
    content = result.get("content") or []
    texts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
    return "\n".join(texts), is_err, False, ms, resp


class CheckReporter:
    def __init__(self) -> None:
        self.results: list[dict] = []

    def add(self, transport: str, name: str, ok: bool, ms: float, tokens: int, detail: str) -> None:
        self.results.append({
            "transport": transport,
            "name": name,
            "ok": ok,
            "ms": round(ms, 1),
            "tokens": tokens,
            "detail": detail,
        })
        tag = "PASS" if ok else "FAIL"
        print(f"[{tag}] {transport:5s} | {name:26s} | {ms:7.1f} ms | {tokens:5d} tok | {detail}", flush=True)

    @property
    def all_ok(self) -> bool:
        return all(r["ok"] for r in self.results)


def run_transport_suite(
    transport: str,
    client: HTTPClient | StdioClient,
    reporter: CheckReporter,
    status_url: str | None = None,
) -> None:
    before_calls: int | None = None
    if transport == "http" and isinstance(client, HTTPClient) and status_url:
        try:
            st0 = client.get_status(status_url)
            before_calls = int((st0.get("mcp_telemetry") or {}).get("total_calls", 0))
        except Exception as e:
            reporter.add(transport, "telemetry_pre_snapshot", False, 0.0, 0, f"failed reading /v1/status: {e}")

    # 1. Multi-turn GTM Scenario:
    # Diagnose 0.6% cold email reply rate vs @andrehaykaljr (1.85% median / top-10% ~20 sends/reply).
    txt1, err1, _, ms1, _ = call_tool(
        client,
        "search",
        {"queries": ["cold email reply rate deliverability"], "limit": 6},
    )
    refs1 = extract_refs(txt1)
    ok1 = (not err1) and len(refs1) >= 2
    reporter.add(
        transport,
        "gtm_t1_search",
        ok1,
        ms1,
        est_tokens(txt1),
        f"refs={len(refs1)} sample={refs1[:3]}",
    )

    pull1_refs = refs1[:2] if refs1 else ["tweet:missing"]
    budget1 = 2000
    txt2, err2, _, ms2, _ = call_tool(client, "pull", {"refs": pull1_refs, "budget": budget1})
    tok2 = est_tokens(txt2)
    cites_ok2 = all(r in txt2 for r in pull1_refs)
    ok2 = (not err2) and cites_ok2 and tok2 <= min(budget1, MULTI_TURN_HARD_TOKEN_CEILING)
    reporter.add(
        transport,
        "gtm_t2_pull",
        ok2,
        ms2,
        tok2,
        f"requested={pull1_refs} cites_ok={cites_ok2} budget={budget1}",
    )

    # Turn 3: narrow held refs against benchmark sub-question (0.6% vs 1.85% median / ~20 sends/reply)
    narrow_refs = refs1[:6] if refs1 else pull1_refs
    txt3, err3, _, ms3, _ = call_tool(
        client,
        "narrow",
        {
            "refs": narrow_refs,
            "question": "Why would cold email reply rate sit at 0.6% vs 1.85% median / top-10% ~20 sends/reply?",
        },
    )
    refs3 = extract_refs(txt3)
    ok3 = (not err3) and len(txt3.strip()) > 0
    reporter.add(
        transport,
        "gtm_t3_narrow",
        ok3,
        ms3,
        est_tokens(txt3),
        f"in_refs={len(narrow_refs)} out_refs={len(refs3)}",
    )

    # Turn 4: follow-up pull on top narrowed refs (fallback to next search refs)
    pull4_refs = (refs3[:2] if refs3 else refs1[2:4]) or pull1_refs
    budget4 = 1800
    txt4, err4, _, ms4, _ = call_tool(client, "pull", {"refs": pull4_refs, "budget": budget4})
    tok4 = est_tokens(txt4)
    cites_ok4 = all(r in txt4 for r in pull4_refs)
    ok4 = (not err4) and cites_ok4 and tok4 <= min(budget4, MULTI_TURN_HARD_TOKEN_CEILING)
    reporter.add(
        transport,
        "gtm_t4_followup_pull",
        ok4,
        ms4,
        tok4,
        f"requested={pull4_refs} cites_ok={cites_ok4} budget={budget4}",
    )

    # Bonus provenance check: LinkedIn manifest must contain zero [undescribed LinkedIn post placeholders
    txt_li, err_li, _, ms_li, _ = call_tool(
        client,
        "search",
        {"queries": ["GTM engineering"], "kind": "linkedin", "limit": 5},
    )
    li_refs = extract_refs(txt_li, "linkedin")
    has_blind_placeholder = "[undescribed LinkedIn post" in txt_li
    ok_li = (not err_li) and len(li_refs) > 0 and (not has_blind_placeholder)
    reporter.add(
        transport,
        "linkedin_manifest_preview",
        ok_li,
        ms_li,
        est_tokens(txt_li),
        f"li_refs={len(li_refs)} blind_placeholder={has_blind_placeholder}",
    )

    # 2. 6-Case Adversarial MCP Red-Team Matrix (Phase 2.3)
    # Case 1: malformed_ref
    txt_mr, err_mr, _, ms_mr, _ = call_tool(client, "pull", {"refs": ["tweet:nonexistent999"]})
    mr_low = txt_mr.lower()
    ok_mr = (
        ("tweet:nonexistent999" in txt_mr)
        and (err_mr or "error" in mr_low or "not found" in mr_low or "bad ref" in mr_low)
    )
    reporter.add(
        transport,
        "rt_malformed_ref",
        ok_mr,
        ms_mr,
        est_tokens(txt_mr),
        f"isErr={err_mr} snippet={txt_mr[:90].replace(chr(10), ' ')}",
    )

    # Case 2: kind_filter_conflict (bookmarked_only=true + kind="linkedin" cannot return LinkedIn rows)
    txt_kc, err_kc, _, ms_kc, _ = call_tool(
        client,
        "search",
        {"queries": ["outbound"], "bookmarked_only": True, "kind": "linkedin", "limit": 5},
    )
    kc_refs = extract_refs(txt_kc)
    kc_low = txt_kc.lower()
    honest_zero_or_conflict = (len(kc_refs) == 0) and (
        err_kc or "0 " in kc_low or "no " in kc_low or "none" in kc_low or "not " in kc_low or "zero" in kc_low or "conflict" in kc_low or "match" in kc_low
    )
    reporter.add(
        transport,
        "rt_kind_filter_conflict",
        honest_zero_or_conflict,
        ms_kc,
        est_tokens(txt_kc),
        f"refs={len(kc_refs)} isErr={err_kc} snippet={txt_kc[:90].replace(chr(10), ' ')}",
    )

    # Case 3: over_budget_clamp
    valid_ref = refs1[0] if refs1 else (li_refs[0] if li_refs else "tweet:2134967595074015563")
    txt_ob, err_ob, _, ms_ob, _ = call_tool(client, "pull", {"refs": [valid_ref], "budget": 999999})
    tok_ob = est_tokens(txt_ob)
    ok_ob = (not err_ob) and (valid_ref in txt_ob) and (tok_ob <= PULL_HARD_BUDGET_CEILING)
    reporter.add(
        transport,
        "rt_over_budget_clamp",
        ok_ob,
        ms_ob,
        tok_ob,
        f"ref={valid_ref} clamped_under_{PULL_HARD_BUDGET_CEILING}={tok_ob <= PULL_HARD_BUDGET_CEILING}",
    )

    # Case 4: zero_hit_honesty
    # Accept either true 0-hit response OR explicit WEAK COVERAGE warning (< 0.55)
    # stating match quality is low and advising rewording before trusting rows.
    txt_zh, err_zh, _, ms_zh, _ = call_tool(
        client,
        "search",
        {"queries": ["zzqqxx_nonexistent_token_9999"], "limit": 5},
    )
    zh_refs = extract_refs(txt_zh)
    zh_low = txt_zh.lower()
    honest_zero = (len(zh_refs) == 0) and (
        err_zh or "0 " in zh_low or "no " in zh_low or "zero" in zh_low or "nothing" in zh_low or "match" in zh_low
    )
    honest_weak_cov = (
        "weak coverage:" in zh_low
        and "below 0.55" in zh_low
        and "not match quality" in zh_low
    )
    ok_zh = honest_zero or honest_weak_cov
    zh_mode = "zero_hits" if honest_zero else ("weak_coverage_flagged" if honest_weak_cov else "DISHONEST")
    reporter.add(
        transport,
        "rt_zero_hit_honesty",
        ok_zh,
        ms_zh,
        est_tokens(txt_zh),
        f"mode={zh_mode} refs={len(zh_refs)} snippet={txt_zh[:90].replace(chr(10), ' ')}",
    )

    # Case 5: invalid_tool_name + server-stays-alive follow-up ping
    txt_it, err_it, is_rpc_err, ms_it, _ = call_tool(client, "ti_does_not_exist_999", {})
    alive_resp, ms_ping = client.rpc("ping")
    alive_ok = ("error" not in alive_resp)
    ok_it = (err_it or is_rpc_err) and alive_ok
    reporter.add(
        transport,
        "rt_invalid_tool_name",
        ok_it,
        ms_it + ms_ping,
        est_tokens(txt_it),
        f"isErr={err_it} rpcErr={is_rpc_err} alive_after={alive_ok} msg={txt_it[:60].replace(chr(10), ' ')}",
    )

    # Case 6: telemetry_cross_check (HTTP only)
    if transport == "http" and isinstance(client, HTTPClient) and status_url:
        t0 = time.perf_counter()
        try:
            st1 = client.get_status(status_url)
            ms_tel = (time.perf_counter() - t0) * 1000.0
            tel = st1.get("mcp_telemetry") or {}
            after_calls = int(tel.get("total_calls", -1))
            p50 = float(tel.get("p50_ms", -1))
            p95 = float(tel.get("p95_ms", -1))
            max_ms = float(tel.get("max_ms", -1))
            heap_mib = float(tel.get("heap_alloc_mib", -1))
            recent = tel.get("recent_tools")
            inc_ok = (before_calls is not None) and (after_calls > before_calls)
            ok_tel = inc_ok and (0 <= p50 <= p95 <= max_ms) and (heap_mib > 0) and isinstance(recent, list)
            reporter.add(
                transport,
                "rt_telemetry_cross_check",
                ok_tel,
                ms_tel,
                0,
                f"calls={before_calls}->{after_calls} p50={p50} p95={p95} max={max_ms} heap={heap_mib}MiB recent={len(recent) if isinstance(recent, list) else type(recent).__name__}",
            )
        except Exception as e:
            reporter.add(transport, "rt_telemetry_cross_check", False, 0.0, 0, f"error: {e}")


def check_docs_drift(data_dir: str, reporter: CheckReporter) -> None:
    t0 = time.perf_counter()
    db_path = Path(data_dir) / "ti.sqlite"
    uri = f"file:{urllib.parse.quote(str(db_path.resolve()).replace(os.sep, '/'))}?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    try:
        bm = con.execute("SELECT COUNT(*) FROM tweets WHERE COALESCE(is_bookmarked,0)=1").fetchone()[0]
        li_posts = con.execute("SELECT COUNT(*) FROM linkedin_posts").fetchone()[0]
        li_media_vis = con.execute(
            "SELECT COUNT(*) FROM linkedin_media WHERE TRIM(COALESCE(vision_summary,''))<>''"
        ).fetchone()[0]
        li_media_tot = con.execute("SELECT COUNT(*) FROM linkedin_media").fetchone()[0]
        tw_complete = con.execute("SELECT COUNT(*) FROM tweets WHERE content_state='complete'").fetchone()[0]
        wl_missing = con.execute(
            "SELECT COUNT(*) FROM tweets "
            "WHERE length(COALESCE(NULLIF(clean_text,''), raw_text, ''))>0 "
            "AND COALESCE(ai_class,'keep') NOT IN ('ad','story') "
            "AND lower(ltrim(COALESCE(author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist) "
            "AND NOT EXISTS (SELECT 1 FROM chunk_meta cm WHERE cm.source='tweet:'||tweets.tweet_id AND COALESCE(cm.usable,1)=1) "
            "AND NOT EXISTS (SELECT 1 FROM extra_vecs ev WHERE ev.source='tweet:'||tweets.tweet_id)"
        ).fetchone()[0]
        vids_tot = con.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
        vids_comp = con.execute("SELECT COUNT(*) FROM videos WHERE transcript_status='complete'").fetchone()[0]
        tm_tot = con.execute("SELECT COUNT(*) FROM tweet_media").fetchone()[0]
        tm_dl = con.execute("SELECT COUNT(*) FROM tweet_media WHERE TRIM(COALESCE(local_path,''))<>''").fetchone()[0]
        tm_vis = con.execute("SELECT COUNT(*) FROM tweet_media WHERE TRIM(COALESCE(vision_summary,''))<>''").fetchone()[0]
    finally:
        con.close()

    doc_path = Path("work areas") / "E - retrieval-mcp.md"
    txt = doc_path.read_text(encoding="utf-8")
    required = [
        (f"{bm}/{bm} bookmarks", f"bookmarks {bm}/{bm}"),
        (f"{li_posts} LinkedIn posts", f"linkedin_posts {li_posts}"),
        (f"{li_media_vis}/{li_media_tot} LinkedIn media Vision", f"linkedin_media {li_media_vis}/{li_media_tot}"),
        (f"{tw_complete:,} complete tweets", f"tweets_complete {tw_complete:,}"),
        (f"watchlist={wl_missing}", f"wl_missing_emb={wl_missing}"),
        (f"{vids_tot} videos ({vids_comp} complete)", f"videos {vids_tot}/{vids_comp}"),
        (f"{tm_tot:,}/{tm_dl:,}/{tm_vis}", f"tweet_media {tm_tot:,}/{tm_dl:,}/{tm_vis}"),
    ]
    missing = [label for needle, label in required if needle not in txt]
    stale = [s for s in ["Mega-Wave 118", "Audit Loop 45", "50/50 posts", "30/30 media"] if s in txt]
    ms = (time.perf_counter() - t0) * 1000.0
    ok = (len(missing) == 0) and (len(stale) == 0)
    detail = f"missing={missing} stale={stale}"
    reporter.add("docs", "db_vs_doc_parity_E", ok, ms, 0, detail)


def main() -> int:
    ap = argparse.ArgumentParser(description="Tweet Intelligence dual-transport MCP E2E & red-team check")
    ap.add_argument("--transport", choices=["both", "http", "stdio"], default="both")
    ap.add_argument("--http-url", default="http://127.0.0.1:3011/mcp")
    ap.add_argument("--status-url", default="")
    ap.add_argument("--stdio-bin", default=str(Path("bin") / "ti-mcp.exe"))
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--check-docs", action="store_true")
    args = ap.parse_args()

    parsed = urllib.parse.urlparse(args.http_url)
    status_url = args.status_url or f"{parsed.scheme}://{parsed.netloc}/v1/status"
    token = load_bridge_token()
    reporter = CheckReporter()

    if args.transport in ("both", "http"):
        hc = HTTPClient(args.http_url, token)
        try:
            run_transport_suite("http", hc, reporter, status_url=status_url)
        finally:
            hc.close()

    if args.transport in ("both", "stdio"):
        sc = StdioClient(args.stdio_bin, args.data_dir)
        try:
            sc.start()
            run_transport_suite("stdio", sc, reporter)
        finally:
            sc.close()

    if args.check_docs:
        check_docs_drift(args.data_dir, reporter)

    passed = sum(1 for r in reporter.results if r["ok"])
    total = len(reporter.results)
    print(f"\nSUMMARY: {passed}/{total} checks passed", flush=True)
    return 0 if reporter.all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
