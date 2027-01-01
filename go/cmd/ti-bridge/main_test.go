package main

import (
	"bufio"
	"encoding/json"
	"io"
	"net"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestWave72PassiveHealthDoesNotWakeSleepingCore(t *testing.T) {
	// Grab a closed ephemeral TCP address so upstream is guaranteed unreachable (sleeping).
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("listen: %v", err)
	}
	closedAddr := ln.Addr().String()
	_ = ln.Close()

	b := &bridge{
		token:           "test-bridge-token-1234567890",
		upstreamHost:    closedAddr,
		upstreamBase:    "http://" + closedAddr,
		upstreamPort:    "0",
		coreExe:         "/nonexistent/ti-core-must-not-spawn.exe",
		coreIdleTimeout: 5 * time.Minute,
		autoWake:        true,
	}

	clientConn, serverConn := net.Pipe()
	defer clientConn.Close()

	done := make(chan struct{})
	go func() {
		defer close(done)
		b.handleConn(serverConn)
	}()

	_, err = io.WriteString(clientConn, "GET /health HTTP/1.1\r\nHost: localhost\r\nAuthorization: Bearer test-bridge-token-1234567890\r\n\r\n")
	if err != nil {
		t.Fatalf("write request: %v", err)
	}

	_ = clientConn.SetReadDeadline(time.Now().Add(5 * time.Second))
	rd := bufio.NewReader(clientConn)
	statusLine, err := rd.ReadString('\n')
	if err != nil {
		t.Fatalf("read status: %v", err)
	}
	if !strings.Contains(statusLine, "200 OK") {
		t.Fatalf("expected 200 OK for sleeping core passive health, got: %q", statusLine)
	}
	for {
		line, err := rd.ReadString('\n')
		if err != nil {
			t.Fatalf("read headers: %v", err)
		}
		if strings.TrimSpace(line) == "" {
			break
		}
	}
	bodyBytes, err := io.ReadAll(rd)
	if err != nil {
		t.Fatalf("read body: %v", err)
	}
	<-done

	var payload map[string]any
	if err := json.Unmarshal(bodyBytes, &payload); err != nil {
		t.Fatalf("unmarshal body %q: %v", string(bodyBytes), err)
	}
	if payload["ok"] != true || payload["status"] != "ok" || payload["bridge"] != "ready" || payload["core"] != "sleeping" {
		t.Fatalf("unexpected passive health payload: %+v", payload)
	}
	if payload["auto_woke"] != false {
		t.Fatalf("passive health must not wake core: %+v", payload)
	}
}

func sendRawBridgeReq(t *testing.T, b *bridge, rawReq string) (string, map[string]any) {
	t.Helper()
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("listen loopback: %v", err)
	}
	defer ln.Close()

	done := make(chan struct{})
	go func() {
		defer close(done)
		conn, aerr := ln.Accept()
		if aerr != nil {
			return
		}
		b.handleConn(conn)
	}()

	c, err := net.DialTimeout("tcp", ln.Addr().String(), 2*time.Second)
	if err != nil {
		t.Fatalf("dial loopback: %v", err)
	}
	defer c.Close()

	if _, err := io.WriteString(c, rawReq); err != nil {
		t.Fatalf("write req: %v", err)
	}
	_ = c.SetReadDeadline(time.Now().Add(5 * time.Second))
	rd := bufio.NewReader(c)
	statusLine, err := rd.ReadString('\n')
	if err != nil {
		t.Fatalf("read status: %v", err)
	}
	for {
		line, err := rd.ReadString('\n')
		if err != nil {
			t.Fatalf("read header: %v", err)
		}
		if strings.TrimSpace(line) == "" {
			break
		}
	}
	bodyBytes, err := io.ReadAll(rd)
	if err != nil {
		t.Fatalf("read body: %v", err)
	}
	<-done
	var payload map[string]any
	if err := json.Unmarshal(bodyBytes, &payload); err != nil {
		t.Fatalf("unmarshal %q: %v", string(bodyBytes), err)
	}
	return strings.TrimSpace(statusLine), payload
}

func TestWave73PassiveHealthNonWaking(t *testing.T) {
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("listen: %v", err)
	}
	closedAddr := ln.Addr().String()
	_ = ln.Close()

	wakeCalled := false
	b := &bridge{
		token:        "test-bridge-token-1234567890",
		upstreamHost: closedAddr,
		upstreamBase: "http://" + closedAddr,
		autoWake:     true,
		wakeFn: func() (bool, int64, error) {
			wakeCalled = true
			return true, 5, nil
		},
	}
	status, payload := sendRawBridgeReq(t, b, "GET /health HTTP/1.1\r\nHost: 127.0.0.1\r\nAuthorization: Bearer test-bridge-token-1234567890\r\n\r\n")
	if !strings.Contains(status, "200 OK") {
		t.Fatalf("expected 200 OK, got %q", status)
	}
	if wakeCalled {
		t.Fatalf("GET /health must remain passive and never invoke wake")
	}
	if payload["core"] != "sleeping" {
		t.Fatalf("expected core=sleeping, got %+v", payload)
	}
}

func TestWave73WakeLoopbackWithoutBearer(t *testing.T) {
	wakeCalled := false
	b := &bridge{
		token:        "secret-bridge-token-9876543210",
		upstreamHost: "127.0.0.1:1",
		upstreamBase: "http://127.0.0.1:1",
		autoWake:     true,
		wakeFn: func() (bool, int64, error) {
			wakeCalled = true
			return true, 42, nil
		},
	}
	// 1. Direct loopback POST /v1/wake succeeds without Bearer token.
	status, payload := sendRawBridgeReq(t, b, "POST /v1/wake HTTP/1.1\r\nHost: 127.0.0.1:3011\r\nContent-Length: 0\r\n\r\n")
	if !strings.Contains(status, "200 OK") {
		t.Fatalf("expected 200 OK for loopback /v1/wake, got %q payload=%+v", status, payload)
	}
	if !wakeCalled || payload["ok"] != true || payload["core"] != "ready" {
		t.Fatalf("unexpected wake payload: wakeCalled=%v payload=%+v", wakeCalled, payload)
	}
	// 2. Proxy-forwarded request (Cloudflare Tunnel) is rejected with 403.
	wakeCalled = false
	status, payload = sendRawBridgeReq(t, b, "POST /v1/wake HTTP/1.1\r\nHost: 127.0.0.1:3011\r\nCF-Connecting-IP: 203.0.113.5\r\nContent-Length: 0\r\n\r\n")
	if !strings.Contains(status, "403 Forbidden") || wakeCalled {
		t.Fatalf("expected 403 for forwarded /v1/wake without waking, got %q wakeCalled=%v", status, wakeCalled)
	}
	// 3. Wake failure returns 503 without leaking secrets.
	b.wakeFn = func() (bool, int64, error) {
		return false, 0, io.ErrUnexpectedEOF
	}
	status, payload = sendRawBridgeReq(t, b, "POST /v1/wake HTTP/1.1\r\nHost: 127.0.0.1:3011\r\nContent-Length: 0\r\n\r\n")
	if !strings.Contains(status, "503 Service Unavailable") || payload["ok"] != false {
		t.Fatalf("expected 503 on wake failure, got %q payload=%+v", status, payload)
	}
	// 4. Data routes still require Bearer auth.
	status, _ = sendRawBridgeReq(t, b, "GET /v1/status HTTP/1.1\r\nHost: 127.0.0.1:3011\r\n\r\n")
	if !strings.Contains(status, "401 Unauthorized") {
		t.Fatalf("expected 401 on /v1/status without Bearer, got %q", status)
	}
}

func TestWave73ProbeHealthTimeoutDeadline(t *testing.T) {
	if probeHealthTimeout != 500*time.Millisecond {
		t.Fatalf("expected default probeHealthTimeout=500ms, got %v", probeHealthTimeout)
	}
	prev := probeHealthTimeout
	probeHealthTimeout = 150 * time.Millisecond
	defer func() { probeHealthTimeout = prev }()

	// Listener accepts TCP connection and deliberately never writes a response.
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("listen: %v", err)
	}
	defer ln.Close()
	accepted := make(chan net.Conn, 1)
	go func() {
		if c, aerr := ln.Accept(); aerr == nil {
			accepted <- c
		}
	}()

	b := &bridge{
		upstreamHost: ln.Addr().String(),
		upstreamBase: "http://" + ln.Addr().String(),
	}
	t0 := time.Now()
	ok, detail := b.probeHealth()
	elapsed := time.Since(t0)
	select {
	case c := <-accepted:
		_ = c.Close()
	default:
	}
	if ok {
		t.Fatalf("expected probeHealth=false on stalled upstream, got ok=true detail=%q", detail)
	}
	if elapsed > 2*time.Second {
		t.Fatalf("probeHealth did not honor deadline: elapsed=%v detail=%q", elapsed, detail)
	}
}

func TestWave74WakeRejectsRFC7239ForwardedAndBudget(t *testing.T) {
	if wakeTimeout < 12*time.Second {
		t.Fatalf("expected cold-wake budget >= 12s, got %v", wakeTimeout)
	}
	wakeCalled := false
	b := &bridge{
		token:        "secret-bridge-token-9876543210",
		upstreamHost: "127.0.0.1:1",
		upstreamBase: "http://127.0.0.1:1",
		autoWake:     true,
		wakeFn: func() (bool, int64, error) {
			wakeCalled = true
			return true, 10, nil
		},
	}
	status, payload := sendRawBridgeReq(t, b, "POST /v1/wake HTTP/1.1\r\nHost: 127.0.0.1:3011\r\nForwarded: for=203.0.113.9;proto=https\r\nContent-Length: 0\r\n\r\n")
	if !strings.Contains(status, "403 Forbidden") || wakeCalled {
		t.Fatalf("expected 403 Forbidden for RFC 7239 Forwarded header without waking, got status=%q wakeCalled=%v payload=%+v", status, wakeCalled, payload)
	}
	if payload["error"] != "FORBIDDEN_PROXY_HEADER" {
		t.Fatalf("expected error=FORBIDDEN_PROXY_HEADER, got %+v", payload)
	}
}

func sendRawBridgeReqRaw(t *testing.T, b *bridge, rawReq string) (string, string, string) {
	t.Helper()
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("listen loopback: %v", err)
	}
	defer ln.Close()
	done := make(chan struct{})
	go func() {
		defer close(done)
		conn, aerr := ln.Accept()
		if aerr != nil {
			return
		}
		b.handleConn(conn)
	}()
	c, err := net.DialTimeout("tcp", ln.Addr().String(), 2*time.Second)
	if err != nil {
		t.Fatalf("dial loopback: %v", err)
	}
	defer c.Close()
	if _, err := io.WriteString(c, rawReq); err != nil {
		t.Fatalf("write req: %v", err)
	}
	_ = c.SetReadDeadline(time.Now().Add(5 * time.Second))
	rd := bufio.NewReader(c)
	statusLine, err := rd.ReadString('\n')
	if err != nil {
		t.Fatalf("read status: %v", err)
	}
	var hdrs strings.Builder
	for {
		line, err := rd.ReadString('\n')
		if err != nil {
			t.Fatalf("read header: %v", err)
		}
		if strings.TrimSpace(line) == "" {
			break
		}
		hdrs.WriteString(line)
	}
	bodyBytes, err := io.ReadAll(rd)
	if err != nil {
		t.Fatalf("read body: %v", err)
	}
	<-done
	return strings.TrimSpace(statusLine), hdrs.String(), string(bodyBytes)
}

func TestWave93LocalhostStaticUIServingAndRemoteGuard(t *testing.T) {
	tmp := t.TempDir()
	if err := os.MkdirAll(filepath.Join(tmp, "assets"), 0o755); err != nil {
		t.Fatalf("mkdir: %v", err)
	}
	if err := os.WriteFile(filepath.Join(tmp, "app.html"), []byte("<!doctype html><html><body>TI Dashboard</body></html>"), 0o644); err != nil {
		t.Fatalf("write app.html: %v", err)
	}
	if err := os.WriteFile(filepath.Join(tmp, "assets", "app.js"), []byte("console.log('ok');"), 0o644); err != nil {
		t.Fatalf("write app.js: %v", err)
	}

	wakeCalled := false
	b := &bridge{
		token:        "secret-bridge-token-9876543210",
		upstreamHost: "127.0.0.1:1",
		upstreamBase: "http://127.0.0.1:1",
		uiDir:        tmp,
		autoWake:     true,
		wakeFn: func() (bool, int64, error) {
			wakeCalled = true
			return true, 5, nil
		},
	}

	// 1. Loopback GET / serves app.html without Bearer and without waking core.
	status, hdrs, body := sendRawBridgeReqRaw(t, b, "GET / HTTP/1.1\r\nHost: 127.0.0.1:3011\r\n\r\n")
	if !strings.Contains(status, "200 OK") || !strings.Contains(hdrs, "text/html") || !strings.Contains(body, "TI Dashboard") {
		t.Fatalf("expected 200 HTML for loopback GET /, got status=%q hdrs=%q body=%q", status, hdrs, body)
	}
	if wakeCalled {
		t.Fatalf("serving static UI must not wake sleeping core")
	}

	// 2. Loopback GET /assets/app.js serves JS.
	status, hdrs, body = sendRawBridgeReqRaw(t, b, "GET /assets/app.js HTTP/1.1\r\nHost: 127.0.0.1:3011\r\n\r\n")
	if !strings.Contains(status, "200 OK") || !strings.Contains(hdrs, "application/javascript") || !strings.Contains(body, "console.log") {
		t.Fatalf("expected 200 JS for /assets/app.js, got status=%q hdrs=%q body=%q", status, hdrs, body)
	}

	// 3. Path traversal is blocked.
	status, _, _ = sendRawBridgeReqRaw(t, b, "GET /assets/../../etc/passwd HTTP/1.1\r\nHost: 127.0.0.1:3011\r\n\r\n")
	if !strings.Contains(status, "403 Forbidden") && !strings.Contains(status, "404 Not Found") {
		t.Fatalf("expected 403/404 for traversal, got %q", status)
	}

	// 4. Proxy-forwarded GET / (Cloudflare Tunnel) is rejected with 403 before auth (Wave 98A, matches :3010).
	status, _, body = sendRawBridgeReqRaw(t, b, "GET / HTTP/1.1\r\nHost: 127.0.0.1:3011\r\nCF-Connecting-IP: 203.0.113.5\r\n\r\n")
	if !strings.Contains(status, "403 Forbidden") || !strings.Contains(body, "FORBIDDEN_PROXY_HEADER") {
		t.Fatalf("expected 403 FORBIDDEN_PROXY_HEADER for proxied GET /, got status=%q body=%q", status, body)
	}

	// 5. Loopback OPTIONS /v1/wake echoes only validated loopback Origin (no *, no prefix bypass).
	status, hdrs, _ = sendRawBridgeReqRaw(t, b, "OPTIONS /v1/wake HTTP/1.1\r\nHost: localhost:3011\r\nOrigin: http://127.0.0.1:3011\r\n\r\n")
	if !strings.Contains(status, "204 No Content") ||
		!strings.Contains(hdrs, "Access-Control-Allow-Origin: http://127.0.0.1:3011") ||
		strings.Contains(hdrs, "Access-Control-Allow-Origin: *") {
		t.Fatalf("expected 204 + echoed CORS for OPTIONS /v1/wake, got status=%q hdrs=%q", status, hdrs)
	}
	// 5b. Prefix-bypass, arbitrary-port, portless, and retired chrome-extension:// origins must return 403 with no CORS headers.
	for _, badOrigin := range []string{
		"https://evil.example",
		"http://127.0.0.1.evil.example",
		"http://127.0.0.1:3011.evil.example",
		"http://localhost.evil.example",
		"http://[::1].evil.example",
		"http://127.0.0.1:9999",
		"http://127.0.0.1",
		"chrome-extension://abcdefghijklmnop",
	} {
		status, hdrs, _ = sendRawBridgeReqRaw(t, b, "OPTIONS /v1/wake HTTP/1.1\r\nHost: localhost:3011\r\nOrigin: "+badOrigin+"\r\n\r\n")
		if !strings.Contains(status, "403 Forbidden") || strings.Contains(hdrs, "Access-Control-Allow-Origin") {
			t.Fatalf("OPTIONS /v1/wake bad origin %q must return 403 without ACAO, got status=%q hdrs=%q", badOrigin, status, hdrs)
		}
		status, hdrs, _ = sendRawBridgeReqRaw(t, b, "OPTIONS /mcp HTTP/1.1\r\nHost: localhost:3011\r\nOrigin: "+badOrigin+"\r\n\r\n")
		if !strings.Contains(status, "403 Forbidden") || strings.Contains(hdrs, "Access-Control-Allow-Origin") {
			t.Fatalf("OPTIONS /mcp bad origin %q must return 403 without ACAO, got status=%q hdrs=%q", badOrigin, status, hdrs)
		}
		status, _, _ = sendRawBridgeReqRaw(t, b, "POST /v1/wake HTTP/1.1\r\nHost: localhost:3011\r\nOrigin: "+badOrigin+"\r\nContent-Length: 0\r\n\r\n")
		if !strings.Contains(status, "403 Forbidden") {
			t.Fatalf("POST /v1/wake with bad origin %q must return 403, got %q", badOrigin, status)
		}
	}
	// 5c. Unauthenticated OPTIONS /mcp returns 204 with :3010-parity MCP CORS headers (Area E P1-4).
	status, hdrs, _ = sendRawBridgeReqRaw(t, b, "OPTIONS /mcp HTTP/1.1\r\nHost: localhost:3011\r\nOrigin: http://127.0.0.1:3011\r\n\r\n")
	if !strings.Contains(status, "204 No Content") ||
		!strings.Contains(hdrs, "Access-Control-Allow-Origin: http://127.0.0.1:3011") ||
		!strings.Contains(hdrs, "MCP-Protocol-Version: 2025-03-26") ||
		!strings.Contains(hdrs, "Access-Control-Expose-Headers: Mcp-Session-Id, MCP-Protocol-Version") ||
		!strings.Contains(hdrs, "Allow: POST, DELETE, OPTIONS") ||
		!strings.Contains(hdrs, "Access-Control-Allow-Methods: POST, DELETE, OPTIONS") ||
		!strings.Contains(hdrs, "Access-Control-Allow-Headers: Authorization, Content-Type, Mcp-Session-Id, MCP-Protocol-Version") ||
		!strings.Contains(hdrs, "Vary: Origin") {
		t.Fatalf("expected 204 + full MCP CORS parity on OPTIONS /mcp, got status=%q hdrs=%q", status, hdrs)
	}
	// 5d. Proxy headers are rejected with 403 on every path, authed or not (Wave 98A).
	for _, hdr := range []string{"CF-Connecting-IP: 1.2.3.4", "X-Forwarded-For: 1.2.3.4"} {
		for _, reqPath := range []string{"OPTIONS /mcp", "POST /v1/wake", "GET /"} {
			status, _, body = sendRawBridgeReqRaw(t, b, reqPath+" HTTP/1.1\r\nHost: 127.0.0.1:3011\r\n"+hdr+"\r\nOrigin: http://127.0.0.1:3011\r\nContent-Length: 0\r\n\r\n")
			if !strings.Contains(status, "403 Forbidden") || !strings.Contains(body, "FORBIDDEN_PROXY_HEADER") {
				t.Fatalf("%s with %q must return 403 FORBIDDEN_PROXY_HEADER, got status=%q body=%q", reqPath, hdr, status, body)
			}
		}
	}
}

func TestBridgeTokenInjectionLoopbackUI(t *testing.T) {
	tmp := t.TempDir()
	if err := os.MkdirAll(filepath.Join(tmp, "assets"), 0o755); err != nil {
		t.Fatalf("mkdir: %v", err)
	}
	html := "<!doctype html><html><head><title>TI Dashboard</title></head><body>root</body></html>"
	if err := os.WriteFile(filepath.Join(tmp, "app.html"), []byte(html), 0o644); err != nil {
		t.Fatalf("write app.html: %v", err)
	}
	b := &bridge{
		token:        "secret-bridge-token-9876543210",
		upstreamHost: "127.0.0.1:1",
		upstreamBase: "http://127.0.0.1:1",
		uiDir:        tmp,
		wakeFn: func() (bool, int64, error) {
			t.Fatal("static UI serving must not wake core")
			return false, 0, nil
		},
	}

	// (a) Loopback GET / -> 200, Cache-Control: no-store, token injected before </head>.
	status, hdrs, body := sendRawBridgeReqRaw(t, b, "GET / HTTP/1.1\r\nHost: 127.0.0.1:3011\r\n\r\n")
	if !strings.Contains(status, "200 OK") {
		t.Fatalf("(a) expected 200 for loopback GET /, got status=%q hdrs=%q body=%q", status, hdrs, body)
	}
	if !strings.Contains(hdrs, "Cache-Control: no-store") {
		t.Fatalf("(a) expected Cache-Control: no-store, got hdrs=%q", hdrs)
	}
	if !strings.Contains(body, "window.__TI_BRIDGE_TOKEN__=") || !strings.Contains(body, "secret-bridge-token-9876543210") {
		t.Fatalf("(a) expected injected __TI_BRIDGE_TOKEN__, got body=%q", body)
	}
	if idx := strings.Index(body, "window.__TI_BRIDGE_TOKEN__="); idx < 0 || idx > strings.Index(body, "</head>") {
		t.Fatalf("(a) token script must be injected before </head>, got body=%q", body)
	}

	// (b) GET / with X-Forwarded-For -> rejected (403 proxy guard) and NO token leaked.
	status, _, body = sendRawBridgeReqRaw(t, b, "GET / HTTP/1.1\r\nHost: 127.0.0.1:3011\r\nX-Forwarded-For: 1.2.3.4\r\n\r\n")
	if !strings.Contains(status, "403 Forbidden") {
		t.Fatalf("(b) expected 403 for proxied GET /, got status=%q body=%q", status, body)
	}
	if strings.Contains(body, "secret-bridge-token-9876543210") || strings.Contains(body, "__TI_BRIDGE_TOKEN__") {
		t.Fatalf("(b) proxied GET / must not leak token, got body=%q", body)
	}

	// (c) Unauth GET /health -> 401; Bearer GET /health -> 200.
	status, _, _ = sendRawBridgeReqRaw(t, b, "GET /health HTTP/1.1\r\nHost: 127.0.0.1:3011\r\n\r\n")
	if !strings.Contains(status, "401 Unauthorized") {
		t.Fatalf("(c) expected 401 for unauth GET /health, got status=%q", status)
	}
	status, _, _ = sendRawBridgeReqRaw(t, b, "GET /health HTTP/1.1\r\nHost: 127.0.0.1:3011\r\nAuthorization: Bearer secret-bridge-token-9876543210\r\n\r\n")
	if !strings.Contains(status, "200 OK") {
		t.Fatalf("(c) expected 200 for Bearer GET /health, got status=%q", status)
	}
}

func TestWave102HealthRespondsUnderOneSecondWhenUpstreamClosed(t *testing.T) {
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("listen: %v", err)
	}
	closedAddr := ln.Addr().String()
	_ = ln.Close()

	b := &bridge{
		token:        "test-bridge-token-1234567890",
		upstreamHost: closedAddr,
		upstreamBase: "http://" + closedAddr,
	}
	start := time.Now()
	status, payload := sendRawBridgeReq(t, b, "GET /health HTTP/1.1\r\nHost: 127.0.0.1\r\nAuthorization: Bearer test-bridge-token-1234567890\r\n\r\n")
	elapsed := time.Since(start)
	if !strings.Contains(status, "200 OK") {
		t.Fatalf("expected 200 OK, got %q", status)
	}
	if elapsed >= time.Second {
		t.Fatalf("GET /health took %s with upstream closed, want < 1s", elapsed)
	}
	if payload["upstream_reachable"] != false {
		t.Fatalf("expected upstream_reachable=false, got %+v", payload)
	}
}
