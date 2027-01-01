package main

// Ultra-lightweight Zero-TLS/Zero-Crypto Authenticated Reverse Proxy & Auto-Wake Bridge.
// Avoids net/http & crypto/* so Go 1.26 does not allocate the 32 MiB fips140 drbg.memory BSS:
// stays under ~5-8 MiB total OS RAM while idle or streaming SSE.

import (
	"bufio"
	"bytes"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"runtime/debug"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"
)

var hopHeaders = map[string]bool{
	"connection":          true,
	"keep-alive":          true,
	"proxy-authenticate":  true,
	"proxy-authorization": true,
	"te":                  true,
	"trailers":            true,
	"transfer-encoding":   true,
	"upgrade":             true,
	"host":                true,
	// Wave 71: preserve caller Origin header so upstream sees caller's Origin when provided.
	"authorization": true,
}

type bridge struct {
	token           string
	upstreamHost    string
	upstreamBase    string
	upstreamPort    string
	coreExe         string
	dataDir         string
	uiDir           string
	coreIdleTimeout time.Duration
	autoWake        bool
	wakeMu          sync.Mutex
	lastSpawn       time.Time
	lastSpawnDone   chan struct{}
	wakeFn          func() (bool, int64, error)
	spawnCoreFn     func(args []string) (*exec.Cmd, chan struct{}, error)
}

var probeHealthTimeout = 500 * time.Millisecond
var probeReadTimeout = 1500 * time.Millisecond
var wakeTimeout = 60 * time.Second
var proxyReadTimeout = 120 * time.Second
var proxyWriteTimeout = 120 * time.Second

func isLoopbackAddr(addr net.Addr) bool {
	if addr == nil {
		return false
	}
	if ta, ok := addr.(*net.TCPAddr); ok {
		return ta.IP != nil && ta.IP.IsLoopback()
	}
	host, _, err := net.SplitHostPort(addr.String())
	if err != nil {
		host = addr.String()
	}
	ip := net.ParseIP(strings.Trim(host, "[]"))
	return ip != nil && ip.IsLoopback()
}

// isAllowedCORSOrigin permits ONLY exact loopback http:// web origins on ports 3010/3011.
// Wave 96/103: strict host+port parsing prevents prefix bypasses like http://127.0.0.1.evil.example
// or http://127.0.0.1:3011.evil.example, and supports IPv6 loopback [::1].
func isAllowedCORSOrigin(origin string) bool {
	o := strings.ToLower(strings.TrimSpace(origin))
	if !strings.HasPrefix(o, "http://") {
		return false
	}
	hostPort := strings.TrimPrefix(o, "http://")
	if hostPort == "" || strings.ContainsAny(hostPort, "/?#@ \t\r\n") {
		return false
	}
	var host, port string
	if strings.HasPrefix(hostPort, "[") {
		closeIdx := strings.IndexByte(hostPort, ']')
		if closeIdx < 0 {
			return false
		}
		host = hostPort[1:closeIdx]
		rest := hostPort[closeIdx+1:]
		if rest != "" {
			if !strings.HasPrefix(rest, ":") {
				return false
			}
			port = rest[1:]
		}
	} else if colon := strings.LastIndexByte(hostPort, ':'); colon >= 0 {
		host = hostPort[:colon]
		port = hostPort[colon+1:]
	} else {
		host = hostPort
	}
	if host != "127.0.0.1" && host != "localhost" && host != "::1" {
		return false
	}
	if port == "3010" || port == "3011" {
		return true
	}
	return false
}

func constantTimeEq(a, b string) bool {
	if len(a) == 0 || len(a) != len(b) {
		return false
	}
	var diff byte
	for i := 0; i < len(a); i++ {
		diff |= a[i] ^ b[i]
	}
	return diff == 0
}

func resolveToken(tokenFile string) (string, error) {
	if tok := strings.TrimSpace(os.Getenv("MCP_BRIDGE_TOKEN")); len(tok) >= 16 {
		return tok, nil
	}
	cands := []string{}
	if tokenFile != "" {
		cands = append(cands, tokenFile)
	}
	cands = append(cands, ".bridge_token")
	if exe, err := os.Executable(); err == nil {
		dir := filepath.Dir(exe)
		cands = append(cands,
			filepath.Join(dir, ".bridge_token"),
			filepath.Join(dir, "..", ".bridge_token"),
		)
	}
	if home, err := os.UserHomeDir(); err == nil {
		cands = append(cands,
			filepath.Join(home, "Downloads", "tweet-intel-cloud-bridge", "tweet-intel-cloud-bridge", "windows_bridge", ".bridge_token"),
		)
	}
	for _, p := range cands {
		b, err := os.ReadFile(p)
		if err == nil {
			tok := strings.TrimSpace(string(b))
			if len(tok) >= 16 {
				return tok, nil
			}
		}
	}
	return "", fmt.Errorf("bridge token not found (>=16 chars in MCP_BRIDGE_TOKEN or .bridge_token)")
}

func resolveCoreExe(explicit string) string {
	if explicit != "" {
		return explicit
	}
	if env := os.Getenv("TI_CORE_EXE"); env != "" {
		return env
	}
	if exe, err := os.Executable(); err == nil {
		cand := filepath.Join(filepath.Dir(exe), "ti-core.exe")
		if _, err := os.Stat(cand); err == nil {
			return cand
		}
	}
	return filepath.Join("bin", "ti-core.exe")
}

func resolveUIDir(explicit string) string {
	cands := []string{}
	if explicit != "" {
		cands = append(cands, explicit)
	}
	if env := strings.TrimSpace(os.Getenv("TI_UI_DIR")); env != "" {
		cands = append(cands, env)
	}
	if exe, err := os.Executable(); err == nil {
		dir := filepath.Dir(exe)
		cands = append(cands,
			filepath.Join(dir, "..", "dist"),
			filepath.Join(dir, "dist"),
		)
	}
	cands = append(cands, "dist")
	for _, c := range cands {
		if c == "" {
			continue
		}
		if _, err := os.Stat(filepath.Join(c, "app.html")); err == nil {
			return c
		}
		if _, err := os.Stat(filepath.Join(c, "index.html")); err == nil {
			return c
		}
	}
	return ""
}

func contentTypeForExt(ext string) string {
	switch strings.ToLower(ext) {
	case ".html", ".htm":
		return "text/html; charset=utf-8"
	case ".js", ".mjs":
		return "application/javascript; charset=utf-8"
	case ".css":
		return "text/css; charset=utf-8"
	case ".json":
		return "application/json; charset=utf-8"
	case ".svg":
		return "image/svg+xml"
	case ".png":
		return "image/png"
	case ".jpg", ".jpeg":
		return "image/jpeg"
	case ".ico":
		return "image/x-icon"
	case ".woff2":
		return "font/woff2"
	default:
		return "application/octet-stream"
	}
}

func writeStaticResp(w io.Writer, status int, reason, contentType, cacheControl string, body []byte, headOnly bool) {
	_, _ = fmt.Fprintf(w, "HTTP/1.1 %d %s\r\nContent-Type: %s\r\nCache-Control: %s\r\nX-Content-Type-Options: nosniff\r\nContent-Length: %d\r\nConnection: close\r\n\r\n",
		status, reason, contentType, cacheControl, len(body))
	if !headOnly && len(body) > 0 {
		_, _ = w.Write(body)
	}
}

// tryServeStaticUI serves the D-130 standalone localhost Dashboard UI on loopback
// without waking ti-core or requiring Bearer auth. Never called for proxied/remote traffic.
func (b *bridge) tryServeStaticUI(client net.Conn, method, pathOnly string) bool {
	if method != "GET" && method != "HEAD" {
		return false
	}
	var rel string
	cacheControl := "no-cache"
	switch {
	case pathOnly == "/" || pathOnly == "/index.html" || pathOnly == "/app.html":
		rel = "app.html"
	case pathOnly == "/favicon.ico":
		rel = "favicon.ico"
	case strings.HasPrefix(pathOnly, "/assets/"):
		rel = strings.TrimPrefix(pathOnly, "/")
		cacheControl = "public, max-age=31536000, immutable"
	default:
		return false
	}
	if b.uiDir == "" {
		return false
	}
	absBase, err := filepath.Abs(b.uiDir)
	if err != nil {
		return false
	}
	cleaned := filepath.Clean(rel)
	if strings.HasPrefix(cleaned, "..") || filepath.IsAbs(cleaned) {
		writeJSONResp(client, 403, "Forbidden", map[string]any{"error": "invalid_path"})
		return true
	}
	full := filepath.Join(absBase, cleaned)
	if full != absBase && !strings.HasPrefix(full, absBase+string(filepath.Separator)) {
		writeJSONResp(client, 403, "Forbidden", map[string]any{"error": "invalid_path"})
		return true
	}
	data, err := os.ReadFile(full)
	if err != nil && rel == "app.html" {
		full = filepath.Join(absBase, "index.html")
		data, err = os.ReadFile(full)
	}
	if err != nil {
		writeJSONResp(client, 404, "Not Found", map[string]any{"error": "ui_asset_not_found"})
		return true
	}
	if rel == "app.html" && b.token != "" {
		data = injectBridgeToken(data, b.token)
		cacheControl = "no-store"
	}
	writeStaticResp(client, 200, "OK", contentTypeForExt(filepath.Ext(full)), cacheControl, data, method == "HEAD")
	return true
}

// injectBridgeToken embeds the loopback bridge token into app.html so the
// same-origin dashboard can authenticate (loopback-only, no-store response).
func injectBridgeToken(html []byte, token string) []byte {
	tokJSON, err := json.Marshal(token)
	if err != nil {
		return html
	}
	snippet := "<script>window.__TI_BRIDGE_TOKEN__=" + string(tokJSON) + ";</script>"
	s := string(html)
	if i := strings.Index(s, "</head>"); i >= 0 {
		return []byte(s[:i] + snippet + s[i:])
	}
	if i := strings.Index(s, "</HEAD>"); i >= 0 {
		return []byte(s[:i] + snippet + s[i:])
	}
	return []byte(snippet + s)
}

func (b *bridge) upstreamAlive() bool {
	conn, err := net.DialTimeout("tcp", b.upstreamHost, 120*time.Millisecond)
	if err != nil {
		return false
	}
	_ = conn.Close()
	return true
}

func (b *bridge) ensureUpstreamReady() (woke bool, wakeMS int64, err error) {
	if b.wakeFn != nil {
		return b.wakeFn()
	}
	if b.upstreamAlive() {
		return false, 0, nil
	}
	if !b.autoWake {
		return false, 0, fmt.Errorf("upstream %s unreachable", b.upstreamHost)
	}
	b.wakeMu.Lock()
	defer b.wakeMu.Unlock()
	if b.upstreamAlive() {
		return false, 0, nil
	}
	t0 := time.Now()
	// Wave 96: if we just spawned ti-core.exe recently and it is still booting under
	// CPU load, wait for it instead of spawning a duplicate ti-core.exe process.
	// Wave 104: bound total wake wait to a single wakeTimeout budget (never stack 120s).
	totalDeadline := t0.Add(wakeTimeout)
	if !b.lastSpawn.IsZero() && time.Since(b.lastSpawn) < wakeTimeout {
		remaining := wakeTimeout - time.Since(b.lastSpawn)
		waitDeadline := time.Now().Add(remaining)
		if waitDeadline.After(totalDeadline) {
			waitDeadline = totalDeadline
		}
		for time.Now().Before(waitDeadline) {
			if ok, _ := b.probeHealth(); ok {
				return false, time.Since(t0).Milliseconds(), nil
			}
			if b.lastSpawnDone != nil {
				select {
				case <-b.lastSpawnDone:
					goto respawn
				default:
				}
			}
			time.Sleep(200 * time.Millisecond)
		}
	}
respawn:
	args := []string{"serve", "--host", "127.0.0.1", "--port", b.upstreamPort, "--idle-timeout", b.coreIdleTimeout.String()}
	if b.dataDir != "" {
		args = append(args, "--data-dir", b.dataDir)
	}
	// Mega-Wave 115: retry when the spawned core exits before /health answers
	// (stale/held serve lock, failed bind, crash) instead of burning the whole
	// wake budget polling a dead process. At most 2 spawn attempts per wake.
	var lastErr error
attempts:
	for attempt := 1; attempt <= 2; attempt++ {
		if !time.Now().Before(totalDeadline) {
			break
		}
		cmd, done, startErr := b.startCoreProcess(args)
		if startErr != nil {
			return false, time.Since(t0).Milliseconds(), fmt.Errorf("failed to start %s: %w", b.coreExe, startErr)
		}
		spawnedAt := time.Now()
		deadline := totalDeadline
		for time.Now().Before(deadline) {
			if ok, _ := b.probeHealth(); ok {
				return true, time.Since(t0).Milliseconds(), nil
			}
			select {
			case <-done:
				exit := "unknown"
				if cmd != nil && cmd.ProcessState != nil {
					exit = cmd.ProcessState.String()
				}
				lastErr = fmt.Errorf("upstream exited before becoming healthy after %dms (%s)", time.Since(spawnedAt).Milliseconds(), exit)
				time.Sleep(150 * time.Millisecond)
				continue attempts
			default:
			}
			time.Sleep(200 * time.Millisecond)
		}
		if cmd != nil && cmd.Process != nil {
			_ = cmd.Process.Kill()
		}
		return true, time.Since(t0).Milliseconds(), fmt.Errorf("upstream failed to wake within %s", wakeTimeout)
	}
	if lastErr == nil {
		lastErr = fmt.Errorf("upstream failed to wake within %s", wakeTimeout)
	}
	return true, time.Since(t0).Milliseconds(), lastErr
}

// startCoreProcess spawns ti-core serve detached and returns a channel closed
// when the child exits. spawnCoreFn is a test seam.
func (b *bridge) startCoreProcess(args []string) (*exec.Cmd, chan struct{}, error) {
	if b.spawnCoreFn != nil {
		return b.spawnCoreFn(args)
	}
	cmd := exec.Command(b.coreExe, args...)
	cmd.SysProcAttr = &syscall.SysProcAttr{
		CreationFlags: 0x08000000 | 0x00000008, // CREATE_NO_WINDOW | DETACHED_PROCESS
		HideWindow:    true,
	}
	if err := cmd.Start(); err != nil {
		return nil, nil, err
	}
	b.lastSpawn = time.Now()
	done := make(chan struct{})
	b.lastSpawnDone = done
	go func(c *exec.Cmd, ch chan struct{}) {
		_ = c.Wait()
		close(ch)
	}(cmd, done)
	return cmd, done, nil
}

func writeJSONResp(w io.Writer, status int, reason string, obj any) {
	body, _ := json.Marshal(obj)
	_, _ = fmt.Fprintf(w, "HTTP/1.1 %d %s\r\nContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n",
		status, reason, len(body))
	_, _ = w.Write(body)
}

func (b *bridge) probeHealth() (ok bool, detail string) {
	conn, err := net.DialTimeout("tcp", b.upstreamHost, probeHealthTimeout)
	if err != nil {
		return false, err.Error()
	}
	defer conn.Close()
	_ = conn.SetDeadline(time.Now().Add(probeReadTimeout))
	_, _ = fmt.Fprintf(conn, "GET /health HTTP/1.1\r\nHost: %s\r\nOrigin: %s\r\nConnection: close\r\n\r\n",
		b.upstreamHost, b.upstreamBase)
	rd := bufio.NewReader(conn)
	statusLine, err := rd.ReadString('\n')
	if err != nil {
		return false, "core_busy_timeout: " + err.Error()
	}
	parts := strings.Fields(statusLine)
	if len(parts) >= 2 {
		code, _ := strconv.Atoi(parts[1])
		return code >= 200 && code < 300, fmt.Sprintf("HTTP %d", code)
	}
	return false, strings.TrimSpace(statusLine)
}

func (b *bridge) handleConn(client net.Conn) {
	defer client.Close()
	_ = client.SetReadDeadline(time.Now().Add(30 * time.Second))
	rd := bufio.NewReaderSize(client, 8192)

	reqLine, err := rd.ReadString('\n')
	if err != nil {
		return
	}
	reqLineTrim := strings.TrimRight(reqLine, "\r\n")
	parts := strings.SplitN(reqLineTrim, " ", 3)
	if len(parts) < 3 {
		writeJSONResp(client, 400, "Bad Request", map[string]any{"error": "Malformed HTTP request"})
		return
	}
	method, target, proto := parts[0], parts[1], parts[2]
	pathOnly := strings.SplitN(target, "?", 2)[0]

	type kv struct{ k, v string }
	var headers []kv
	var authHeader string
	hasProxyHeader := false
	contentLen := -1
	chunkedReq := false
	isSSE := strings.TrimSuffix(pathOnly, "/") == "/sse"

	for {
		line, err := rd.ReadString('\n')
		if err != nil {
			return
		}
		trimmed := strings.TrimRight(line, "\r\n")
		if trimmed == "" {
			break
		}
		colon := strings.IndexByte(trimmed, ':')
		if colon <= 0 {
			continue
		}
		hk := strings.TrimSpace(trimmed[:colon])
		hv := strings.TrimSpace(trimmed[colon+1:])
		low := strings.ToLower(hk)
		switch low {
		case "authorization":
			authHeader = hv
		case "cf-connecting-ip", "x-forwarded-for", "x-real-ip", "forwarded":
			if hv != "" {
				hasProxyHeader = true
			}
			if !hopHeaders[low] {
				headers = append(headers, kv{hk, hv})
			}
		case "content-length":
			if v, cerr := strconv.Atoi(hv); cerr == nil && v >= 0 {
				contentLen = v
			}
			headers = append(headers, kv{hk, hv})
		case "transfer-encoding":
			if strings.Contains(strings.ToLower(hv), "chunked") {
				chunkedReq = true
			}
			headers = append(headers, kv{hk, hv})
		case "accept":
			// Wave 104: Streamable HTTP POST /mcp sends "Accept: application/json, text/event-stream";
			// only treat GET SSE stream subscriptions as unbounded SSE so POST /mcp retains 120s/30s deadlines.
			if strings.EqualFold(method, "GET") && strings.Contains(strings.ToLower(hv), "text/event-stream") {
				isSSE = true
			}
			headers = append(headers, kv{hk, hv})
		default:
			if !hopHeaders[low] {
				headers = append(headers, kv{hk, hv})
			}
		}
	}
	// Clear read deadline for long-lived / streaming calls
	_ = client.SetReadDeadline(time.Time{})

	// Wave 98A: proxy-forwarded requests are never legitimate on loopback.
	// Reject before OPTIONS /mcp, /v1/wake, static UI and Bearer auth, matching :3010.
	if hasProxyHeader {
		writeJSONResp(client, 403, "Forbidden", map[string]any{"ok": false, "error": "FORBIDDEN_PROXY_HEADER"})
		return
	}

	// Wave 73 (Area A P1-1): Loopback-only POST /v1/wake before Bearer auth.
	// Rejects non-loopback or proxy-forwarded (e.g. Cloudflare Tunnel) callers;
	// wakes ti-core via ensureUpstreamReady() without exposing data or secrets.
	reqOrigin := ""
	for _, h := range headers {
		if strings.EqualFold(h.k, "origin") {
			reqOrigin = strings.TrimSpace(h.v)
			break
		}
	}

	// Wave 97/98A (Area C/E/I P2): OPTIONS /mcp mirrors :3010/mcp headers exactly.
	if pathOnly == "/mcp" && method == "OPTIONS" {
		if reqOrigin != "" && !isAllowedCORSOrigin(reqOrigin) {
			writeJSONResp(client, 403, "Forbidden", map[string]any{"ok": false, "error": "forbidden_origin"})
			return
		}
		cors := "MCP-Protocol-Version: 2025-03-26\r\nAccess-Control-Expose-Headers: Mcp-Session-Id, MCP-Protocol-Version\r\nAllow: POST, DELETE, OPTIONS\r\nAccess-Control-Allow-Methods: POST, DELETE, OPTIONS\r\nAccess-Control-Allow-Headers: Authorization, Content-Type, Mcp-Session-Id, MCP-Protocol-Version\r\nVary: Origin\r\n"
		if isAllowedCORSOrigin(reqOrigin) {
			cors += "Access-Control-Allow-Origin: " + reqOrigin + "\r\n"
		}
		_, _ = fmt.Fprintf(client, "HTTP/1.1 204 No Content\r\n%sConnection: close\r\n\r\n", cors)
		return
	}

	if pathOnly == "/v1/wake" && (method == "POST" || method == "OPTIONS") {
		if !isLoopbackAddr(client.RemoteAddr()) || hasProxyHeader {
			writeJSONResp(client, 403, "Forbidden", map[string]any{"ok": false, "error": "loopback_only"})
			return
		}
		if reqOrigin != "" && !isAllowedCORSOrigin(reqOrigin) {
			writeJSONResp(client, 403, "Forbidden", map[string]any{"ok": false, "error": "forbidden_origin"})
			return
		}
		if method == "OPTIONS" {
			cors := "Vary: Origin\r\nAccess-Control-Allow-Methods: POST, OPTIONS\r\nAccess-Control-Allow-Headers: Authorization, Content-Type\r\n"
			if isAllowedCORSOrigin(reqOrigin) {
				cors += "Access-Control-Allow-Origin: " + reqOrigin + "\r\n"
			}
			_, _ = fmt.Fprintf(client, "HTTP/1.1 204 No Content\r\n%sConnection: close\r\n\r\n", cors)
			return
		}
		corsHdr := "Vary: Origin\r\n"
		if reqOrigin != "" {
			corsHdr += "Access-Control-Allow-Origin: " + reqOrigin + "\r\n"
		}
		woke, wakeMS, werr := b.ensureUpstreamReady()
		if werr != nil {
			body, _ := json.Marshal(map[string]any{"ok": false, "core": "unavailable", "error": "wake_failed"})
			_, _ = fmt.Fprintf(client, "HTTP/1.1 503 Service Unavailable\r\nContent-Type: application/json\r\n%sContent-Length: %d\r\nConnection: close\r\n\r\n", corsHdr, len(body))
			_, _ = client.Write(body)
			return
		}
		body, _ := json.Marshal(map[string]any{"ok": true, "core": "ready", "woke": woke, "wake_ms": wakeMS})
		_, _ = fmt.Fprintf(client, "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n%sContent-Length: %d\r\nConnection: close\r\n\r\n", corsHdr, len(body))
		_, _ = client.Write(body)
		return
	}

	// D-130: Serve standalone localhost Dashboard UI on loopback only (zero proxy headers).
	// Remote/Cloudflare Tunnel callers still hit Bearer auth below and receive 401.
	if (method == "GET" || method == "HEAD") && isLoopbackAddr(client.RemoteAddr()) && !hasProxyHeader {
		if b.tryServeStaticUI(client, method, pathOnly) {
			return
		}
	}

	provided := ""
	if strings.HasPrefix(authHeader, "Bearer ") {
		provided = strings.TrimSpace(authHeader[7:])
	}
	if !constantTimeEq(provided, b.token) {
		writeJSONResp(client, 401, "Unauthorized", map[string]any{"error": "Unauthorized"})
		return
	}

	if pathOnly == "/health" && method == "GET" {
		// Wave 72 Area F: Passive non-waking GET /health so Watchdog / Tunnel health checks
		// never wake a sleeping ti-core.exe. Actual API/MCP requests still call ensureUpstreamReady().
		upOK, detail := b.probeHealth()
		coreState := "sleeping"
		if upOK {
			coreState = "awake"
		} else if strings.HasPrefix(detail, "core_busy_timeout") {
			coreState = "busy"
		} else if strings.HasPrefix(detail, "HTTP 5") {
			coreState = "unhealthy"
		}
		writeJSONResp(client, 200, "OK", map[string]any{
			"ok":                 true,
			"status":             "ok",
			"bridge":             "ready",
			"core":               coreState,
			"engine":             "ti-bridge-go",
			"upstream":           b.upstreamBase,
			"upstream_reachable": upOK,
			"upstream_detail":    detail,
			"auto_woke":          false,
			"wake_ms":            int64(0),
		})
		return
	}

	if _, _, err := b.ensureUpstreamReady(); err != nil {
		writeJSONResp(client, 502, "Bad Gateway", map[string]any{"error": "Upstream wake failed", "detail": err.Error()})
		return
	}

	up, err := net.DialTimeout("tcp", b.upstreamHost, 3*time.Second)
	if err != nil {
		writeJSONResp(client, 502, "Bad Gateway", map[string]any{"error": "Upstream dial failed", "detail": err.Error()})
		return
	}
	defer up.Close()

	var hdrBuf bytes.Buffer
	fmt.Fprintf(&hdrBuf, "%s %s %s\r\n", method, target, proto)
	fmt.Fprintf(&hdrBuf, "Host: %s\r\n", b.upstreamHost)

	if !chunkedReq {
		fmt.Fprintf(&hdrBuf, "Connection: close\r\n")
	}
	for _, h := range headers {
		if strings.EqualFold(h.k, "cf-connecting-ip") || strings.EqualFold(h.k, "x-forwarded-for") {
			continue
		}
		fmt.Fprintf(&hdrBuf, "%s: %s\r\n", h.k, h.v)
	}
	hdrBuf.WriteString("\r\n")
	if _, err := up.Write(hdrBuf.Bytes()); err != nil {
		writeJSONResp(client, 502, "Bad Gateway", map[string]any{"error": "Upstream write failed", "detail": err.Error()})
		return
	}

	if contentLen > 0 {
		_ = client.SetReadDeadline(time.Now().Add(proxyWriteTimeout))
		_ = up.SetWriteDeadline(time.Now().Add(proxyWriteTimeout))
		if _, err := io.CopyN(up, rd, int64(contentLen)); err != nil {
			_ = up.Close()
			if ne, ok := err.(net.Error); ok && ne.Timeout() {
				writeJSONResp(client, 408, "Request Timeout", map[string]any{"error": "Request body read timed out"})
			} else {
				writeJSONResp(client, 400, "Bad Request", map[string]any{"error": "Incomplete request body"})
			}
			return
		}
		_ = client.SetReadDeadline(time.Time{})
		_ = up.SetWriteDeadline(time.Time{})
	} else if chunkedReq {
		copyDone := make(chan struct{})
		go func() {
			defer close(copyDone)
			_ = client.SetReadDeadline(time.Now().Add(proxyWriteTimeout))
			_ = up.SetWriteDeadline(time.Now().Add(proxyWriteTimeout))
			_, _ = io.Copy(up, rd)
			if tc, ok := up.(*net.TCPConn); ok {
				_ = tc.CloseWrite()
			}
		}()
		defer func() {
			_ = client.SetReadDeadline(time.Now())
			_ = up.SetWriteDeadline(time.Now())
			<-copyDone
		}()
	}

	// Stream upstream response directly back (zero buffering for /sse or HTTP/1.1 Connection: close).
	// Wave 103: bound non-SSE upstream reads/writes so a stalled Core never hangs bridge goroutines.
	if !isSSE {
		_ = up.SetDeadline(time.Now().Add(proxyReadTimeout))
	}
	var buf [4096]byte
	for {
		n, rerr := up.Read(buf[:])
		if n > 0 {
			if !isSSE {
				_ = client.SetWriteDeadline(time.Now().Add(30 * time.Second))
			}
			if _, werr := client.Write(buf[:n]); werr != nil {
				return
			}
		}
		if rerr != nil {
			return
		}
	}
}

func hasExecHiddenFlag(args []string) bool {
	for _, a := range args {
		if a == "--" {
			return false
		}
		if a == "--exec-hidden" || a == "-exec-hidden" || a == "--exec-hidden=true" || a == "-exec-hidden=true" {
			return true
		}
	}
	return false
}

// runExecHidden implements D-123 native -H=windowsgui zero-window task execution:
//
//	ti-bridge.exe --exec-hidden [--timeout 20m] [--log path] [--workdir dir] -- <exe> [args...] [--then <exe2> [args2...]]
func runExecHidden(rawArgs []string) int {
	fs := flag.NewFlagSet("exec-hidden", flag.ContinueOnError)
	_ = fs.Bool("exec-hidden", false, "Run child command(s) hidden inside a Win32 Job Object")
	timeoutFlag := fs.Duration("timeout", 20*time.Minute, "Overall wall-clock timeout across all chained commands")
	logPath := fs.String("log", "", "Optional log file path (stdout/stderr appended; parent dirs created)")
	workDir := fs.String("workdir", "", "Optional working directory for child commands")
	if err := fs.Parse(rawArgs); err != nil {
		fmt.Fprintf(os.Stderr, "ti-bridge --exec-hidden flag error: %v\n", err)
		return 2
	}

	rest := fs.Args()
	var steps [][]string
	var cur []string
	for _, tok := range rest {
		if tok == "--then" {
			if len(cur) > 0 {
				steps = append(steps, cur)
				cur = nil
			}
			continue
		}
		cur = append(cur, tok)
	}
	if len(cur) > 0 {
		steps = append(steps, cur)
	}
	if len(steps) == 0 {
		fmt.Fprintf(os.Stderr, "ti-bridge --exec-hidden: missing command after --\n")
		return 2
	}

	var out io.Writer = io.Discard
	var logFile *os.File
	if lp := strings.TrimSpace(*logPath); lp != "" {
		if dir := filepath.Dir(lp); dir != "" && dir != "." {
			_ = os.MkdirAll(dir, 0o755)
		}
		if st, serr := os.Stat(lp); serr == nil && st.Size() > 2*1024*1024 {
			_ = os.Truncate(lp, 0)
		}
		f, err := os.OpenFile(lp, os.O_CREATE|os.O_WRONLY|os.O_APPEND, 0o644)
		if err != nil {
			fmt.Fprintf(os.Stderr, "ti-bridge --exec-hidden: open log %s: %v\n", lp, err)
			return 1
		}
		logFile = f
		defer logFile.Close()
		out = logFile
	}

	totalTimeout := *timeoutFlag
	if totalTimeout <= 0 {
		totalTimeout = 20 * time.Minute
	}
	deadline := time.Now().Add(totalTimeout)

	for idx, step := range steps {
		rem := time.Until(deadline)
		if rem <= 0 {
			if logFile != nil {
				_, _ = fmt.Fprintf(logFile, "[%s] exec-hidden: overall timeout (%s) reached before step %d\n",
					time.Now().UTC().Format(time.RFC3339), totalTimeout, idx+1)
			}
			return 124
		}
		exe := step[0]
		stepArgs := step[1:]
		code, err := runHiddenCommand(exe, stepArgs, strings.TrimSpace(*workDir), out, rem)
		if err != nil || code != 0 {
			if logFile != nil {
				_, _ = fmt.Fprintf(logFile, "[%s] exec-hidden: step %d (%s) exited %d: %v\n",
					time.Now().UTC().Format(time.RFC3339), idx+1, exe, code, err)
			}
			if code == 0 {
				code = 1
			}
			return code
		}
	}
	return 0
}

func main() {
	if hasExecHiddenFlag(os.Args[1:]) {
		os.Exit(runExecHidden(os.Args[1:]))
	}
	debug.SetMemoryLimit(6 << 20)
	debug.SetGCPercent(20)

	listenFlag := flag.String("listen", "", "Listen address (default 127.0.0.1:3011 or MCP_BRIDGE_PORT)")
	upstreamFlag := flag.String("upstream", "", "Upstream Core host:port (default 127.0.0.1:3010 or MCP_UPSTREAM_HOST)")
	tokenFile := flag.String("token-file", "", "Path to .bridge_token")
	coreExe := flag.String("core-exe", "", "Path to ti-core.exe")
	dataDir := flag.String("data-dir", "", "Optional data dir passed to ti-core")
	idleTimeout := flag.Duration("core-idle-timeout", 60*time.Second, "Idle timeout passed when auto-waking ti-core")
	autoWake := flag.Bool("auto-wake", true, "Auto-start ti-core serve when upstream port is sleeping")
	uiDirFlag := flag.String("ui-dir", "", "Optional directory containing built Dashboard UI (dist/)")
	flag.Parse()

	listenAddr := *listenFlag
	if listenAddr == "" {
		port := strings.TrimSpace(os.Getenv("MCP_BRIDGE_PORT"))
		if port == "" {
			port = "3011"
		}
		listenAddr = "127.0.0.1:" + port
	}
	upstreamHost := *upstreamFlag
	if upstreamHost == "" {
		upstreamHost = strings.TrimSpace(os.Getenv("MCP_UPSTREAM_HOST"))
		if upstreamHost == "" {
			upstreamHost = "127.0.0.1:3010"
		}
	}
	_, uPort, err := net.SplitHostPort(upstreamHost)
	if err != nil {
		uPort = "3010"
	}
	tok, err := resolveToken(*tokenFile)
	if err != nil {
		fmt.Fprintf(os.Stderr, "ti-bridge error: %v\n", err)
		os.Exit(1)
	}

	b := &bridge{
		token:           tok,
		upstreamHost:    upstreamHost,
		upstreamBase:    "http://" + upstreamHost,
		upstreamPort:    uPort,
		coreExe:         resolveCoreExe(*coreExe),
		dataDir:         *dataDir,
		uiDir:           resolveUIDir(*uiDirFlag),
		coreIdleTimeout: *idleTimeout,
		autoWake:        *autoWake,
	}

	ln, err := net.Listen("tcp", listenAddr)
	if err != nil {
		fmt.Fprintf(os.Stderr, "ti-bridge listen error: %v\n", err)
		os.Exit(1)
	}
	runtime.GC()
	debug.FreeOSMemory()
	fmt.Fprintf(os.Stderr, "ti-bridge listening on http://%s -> http://%s (auto-wake=%v)\n",
		listenAddr, upstreamHost, *autoWake)

	connSem := make(chan struct{}, 64)
	for {
		conn, err := ln.Accept()
		if err != nil {
			continue
		}
		connSem <- struct{}{}
		go func(c net.Conn) {
			defer func() { <-connSem }()
			b.handleConn(c)
		}(conn)
	}
}
