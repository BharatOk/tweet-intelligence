#!/usr/bin/env python3
"""Zero-dependency local cdp-share relay cookie self-heal helper for X Bookmarks & Bell Sync.

When Windows 11 Chromium v20 App-Bound Encryption blocks reading Brave's SQLite
Cookies file directly off disk, this helper connects ONLY through the shared
`cdp-share` relay (`BU_CDP_URL`, default `http://127.0.0.1:9333`) and sends a
single `Storage.getCookies` (or `Network.getAllCookies`) command over a minimal
stdlib RFC 6455 WebSocket connection.

NEVER connects directly to Brave's `DevToolsActivePort` endpoint (6726/9222/etc.),
so it triggers ZERO Brave "Allow remote debugging?" prompts. Zero tabs opened,
zero clicks, zero UI flash, zero extra pip dependencies, and cookie values are
NEVER printed or logged.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import socket
import struct
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_CDP_PORT = 9333
_WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def resolve_cdp_relay_port(cdp_port: int | None = None) -> int:
    """Return the local cdp-share relay port (explicit > BU_CDP_URL > 9333)."""
    if cdp_port is not None and int(cdp_port) > 0:
        return int(cdp_port)
    env_url = os.environ.get("BU_CDP_URL", "").strip()
    if env_url:
        try:
            parsed = urllib.parse.urlparse(env_url)
            if parsed.hostname in ("127.0.0.1", "localhost", "::1") and parsed.port:
                return int(parsed.port)
        except Exception:
            pass
    return DEFAULT_CDP_PORT


def _ws_build_client_frame(payload: bytes, opcode: int = 0x1) -> bytes:
    """Build a masked RFC 6455 client frame."""
    mask_key = os.urandom(4)
    header = bytearray([0x80 | (opcode & 0x0F)])
    n = len(payload)
    if n < 126:
        header.append(0x80 | n)
    elif n < 65536:
        header.append(0x80 | 126)
        header.extend(struct.pack("!H", n))
    else:
        header.append(0x80 | 127)
        header.extend(struct.pack("!Q", n))
    header.extend(mask_key)
    masked = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
    return bytes(header) + masked


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise EOFError("WebSocket closed unexpectedly")
        buf.extend(chunk)
    return bytes(buf)


def _ws_read_frame(sock: socket.socket) -> tuple[int, bytes]:
    """Read a single RFC 6455 frame from a server (handles fragmented text frames)."""
    fragments = bytearray()
    first_opcode = 0
    while True:
        b0, b1 = _recv_exact(sock, 2)
        fin = (b0 & 0x80) != 0
        opcode = b0 & 0x0F
        masked = (b1 & 0x80) != 0
        length = b1 & 0x7F
        if length == 126:
            (length,) = struct.unpack("!H", _recv_exact(sock, 2))
        elif length == 127:
            (length,) = struct.unpack("!Q", _recv_exact(sock, 8))
        mask_key = _recv_exact(sock, 4) if masked else b""
        data = _recv_exact(sock, length) if length else b""
        if masked and data:
            data = bytes(b ^ mask_key[i % 4] for i, b in enumerate(data))
        if opcode == 0x9:  # Ping -> reply Pong
            sock.sendall(_ws_build_client_frame(data, opcode=0xA))
            continue
        if opcode == 0x8:  # Close
            return 0x8, data
        if opcode != 0x0:
            first_opcode = opcode
        fragments.extend(data)
        if fin:
            return first_opcode, bytes(fragments)


def _cdp_call(ws_url: str, method: str, params: dict[str, Any] | None = None, timeout_s: float = 5.0) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(ws_url)
    host = parsed.hostname or "127.0.0.1"
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError(f"Refusing non-loopback CDP WebSocket host: {host}")
    port = parsed.port or (443 if parsed.scheme == "wss" else 80)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query

    ws_key = base64.b64encode(os.urandom(16)).decode("ascii")
    expected_accept = base64.b64encode(hashlib.sha1((ws_key + _WS_GUID).encode("ascii")).digest()).decode("ascii")

    req_lines = [
        f"GET {path} HTTP/1.1",
        f"Host: {host}:{port}",
        "Upgrade: websocket",
        "Connection: Upgrade",
        f"Sec-WebSocket-Key: {ws_key}",
        "Sec-WebSocket-Version: 13",
        "",
        "",
    ]
    with socket.create_connection((host, port), timeout=timeout_s) as sock:
        sock.settimeout(timeout_s)
        sock.sendall("\r\n".join(req_lines).encode("ascii"))
        resp_buf = bytearray()
        while b"\r\n\r\n" not in resp_buf:
            chunk = sock.recv(4096)
            if not chunk:
                raise EOFError("CDP HTTP upgrade closed early")
            resp_buf.extend(chunk)
            if len(resp_buf) > 65536:
                raise ValueError("CDP HTTP upgrade header too large")
        header_bytes, _ = resp_buf.split(b"\r\n\r\n", 1)
        header_text = header_bytes.decode("latin-1")
        if " 101 " not in header_text.splitlines()[0]:
            raise RuntimeError(f"CDP WebSocket upgrade failed: {header_text.splitlines()[0]}")
        accept_ok = False
        for line in header_text.splitlines()[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                if k.strip().lower() == "sec-websocket-accept" and v.strip() == expected_accept:
                    accept_ok = True
                    break
        if not accept_ok:
            raise RuntimeError("CDP WebSocket Sec-WebSocket-Accept mismatch")

        msg = json.dumps({"id": 1, "method": method, "params": params or {}}).encode("utf-8")
        sock.sendall(_ws_build_client_frame(msg, opcode=0x1))
        for _ in range(32):
            opcode, payload = _ws_read_frame(sock)
            if opcode == 0x8:
                break
            if opcode == 0x1:
                obj = json.loads(payload.decode("utf-8", errors="replace"))
                if obj.get("id") == 1:
                    return obj
    raise RuntimeError(f"CDP call {method} did not receive a matching response")


def extract_x_cookies_from_list(cookies: list[dict[str, Any]]) -> tuple[str, str] | None:
    """Extract (auth_token, ct0) from a CDP cookies list, preferring x.com over twitter.com."""
    best_auth: tuple[int, str] = (-1, "")
    best_ct0: tuple[int, str] = (-1, "")
    for c in cookies or []:
        if not isinstance(c, dict):
            continue
        name = str(c.get("name") or "").strip()
        if name not in ("auth_token", "ct0"):
            continue
        val = str(c.get("value") or "").strip()
        if not val:
            continue
        dom = str(c.get("domain") or "").strip().lower().lstrip(".")
        if dom == "x.com" or dom.endswith(".x.com"):
            prio = 2
        elif dom == "twitter.com" or dom.endswith(".twitter.com"):
            prio = 1
        else:
            continue
        if name == "auth_token" and prio > best_auth[0]:
            best_auth = (prio, val)
        elif name == "ct0" and prio > best_ct0[0]:
            best_ct0 = (prio, val)
    if not best_auth[1]:
        return None
    return best_auth[1], best_ct0[1]


def extract_twid_from_list(cookies: list[dict[str, Any]]) -> str:
    """Extract X `twid` cookie from a CDP cookies list, preferring x.com over twitter.com."""
    best: tuple[int, str] = (-1, "")
    for c in cookies or []:
        if not isinstance(c, dict):
            continue
        if str(c.get("name") or "").strip().lower() != "twid":
            continue
        val = str(c.get("value") or "").strip()
        if not val:
            continue
        dom = str(c.get("domain") or "").strip().lower().lstrip(".")
        if dom == "x.com" or dom.endswith(".x.com"):
            prio = 2
        elif dom == "twitter.com" or dom.endswith(".twitter.com"):
            prio = 1
        else:
            continue
        if prio > best[0]:
            best = (prio, val)
    return best[1]


def _http_json(url: str, timeout_s: float) -> Any:
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _cookies_via_ws(caller, ws_url: str, methods: tuple[str, ...], timeout_s: float) -> tuple[str, str] | None:
    for method in methods:
        try:
            res = caller(ws_url, method, {}, timeout_s=timeout_s)
        except Exception:
            continue
        cookies = ((res or {}).get("result") or {}).get("cookies") or []
        found = extract_x_cookies_from_list(cookies)
        if found:
            return found
    return None


def refresh_x_cookies_via_brave_cdp(
    cdp_port: int | None = None,
    timeout_s: float = 5.0,
    cdp_caller=None,
) -> tuple[str, str] | None:
    """Query the shared cdp-share relay for fresh x.com auth_token & ct0 cookies.

    Uses `BU_CDP_URL` (default `http://127.0.0.1:9333`). Never reads Brave's
    `DevToolsActivePort` directly (zero per-attach Allow prompts). Prefers an
    existing page target (Network.getAllCookies), then /json/version
    (Storage.getCookies). Never logs cookie values.
    """
    port = resolve_cdp_relay_port(cdp_port)
    if port <= 0 or port > 65535:
        return None
    caller = cdp_caller or _cdp_call
    base = f"http://127.0.0.1:{port}"
    try:
        targets = _http_json(base + "/json/list", timeout_s)
    except Exception:
        targets = []
    pages: list[dict[str, Any]] = []
    if isinstance(targets, list):
        for tgt in targets:
            if isinstance(tgt, dict) and tgt.get("type") == "page" and str(tgt.get("webSocketDebuggerUrl") or "").strip():
                pages.append(tgt)
    pages.sort(key=lambda tgt: 0 if "x.com" in str(tgt.get("url") or "").lower() else 1)
    for tgt in pages:
        found = _cookies_via_ws(caller, str(tgt["webSocketDebuggerUrl"]).strip(),
                               ("Network.getAllCookies", "Storage.getCookies"), timeout_s)
        if found:
            return found
    try:
        meta = _http_json(base + "/json/version", timeout_s)
        ws_url = str(meta.get("webSocketDebuggerUrl") or "").strip()
        if ws_url:
            return _cookies_via_ws(caller, ws_url, ("Storage.getCookies",), timeout_s)
    except Exception:
        return None
    return None


def probe_cdp_endpoint(cdp_port: int, timeout_s: float = 2.0) -> str:
    """Classify a local CDP endpoint without opening tabs or reading cookie values."""
    base = f"http://127.0.0.1:{int(cdp_port)}"
    saw_404 = False
    saw_other = False
    for path in ("/json/list", "/json/version"):
        try:
            _http_json(base + path, timeout_s)
            return "ok"
        except Exception as e:
            if getattr(e, "code", None) == 404:
                saw_404 = True
            else:
                saw_other = True
    return "non_cdp_404" if saw_404 and not saw_other else "unreachable"


def probe_brave_cdp_ports(ports: tuple[int, ...] = (9333,), timeout_s: float = 2.0) -> dict[int, str]:
    """Probe the shared cdp-share relay port and return {{port: cdp_status}}.

    Never probes Brave's direct DevToolsActivePort endpoints (6726/9222/etc.).
    """
    return {int(p): probe_cdp_endpoint(int(p), timeout_s) for p in ports}


def load_local_x_cookies(cache_path: str | Path | None) -> tuple[str, str]:
    """Load cached (auth_token, ct0) from a local gitignored JSON file."""
    if not cache_path:
        return "", ""
    p = Path(cache_path)
    if not p.exists():
        return "", ""
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return "", ""
        return str(data.get("auth_token") or "").strip(), str(data.get("ct0") or "").strip()
    except Exception:
        return "", ""


def save_local_x_cookies(cache_path: str | Path | None, auth_token: str, ct0: str) -> bool:
    """Atomically persist (auth_token, ct0) to a local gitignored JSON file."""
    if not cache_path or not str(auth_token or "").strip():
        return False
    p = Path(cache_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(
        {"auth_token": str(auth_token).strip(), "ct0": str(ct0 or "").strip()},
        indent=2,
    )
    fd, tmp_name = tempfile.mkstemp(prefix=".x_cookies_", suffix=".tmp", dir=str(p.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        try:
            os.chmod(tmp_name, 0o600)
        except OSError:
            pass
        os.replace(tmp_name, p)
        return True
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        return False
