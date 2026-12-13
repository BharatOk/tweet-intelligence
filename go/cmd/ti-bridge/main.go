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
	"origin":              true,
	"authorization":       true,
}

type bridge struct {
	token           string
	upstreamHost    string
	upstreamBase    string
	upstreamPort    string
	coreExe         string
	dataDir         string
	coreIdleTimeout time.Duration
	autoWake        bool
	wakeMu          sync.Mutex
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

func (b *bridge) upstreamAlive() bool {
	conn, err := net.DialTimeout("tcp", b.upstreamHost, 120*time.Millisecond)
	if err != nil {
		return false
	}
	_ = conn.Close()
	return true
}

func (b *bridge) ensureUpstreamReady() (woke bool, wakeMS int64, err error) {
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
	args := []string{"serve", "--host", "127.0.0.1", "--port", b.upstreamPort, "--idle-timeout", b.coreIdleTimeout.String()}
	if b.dataDir != "" {
		args = append(args, "--data-dir", b.dataDir)
	}
	cmd := exec.Command(b.coreExe, args...)
	cmd.SysProcAttr = &syscall.SysProcAttr{
		CreationFlags: 0x08000000 | 0x00000008, // CREATE_NO_WINDOW | DETACHED_PROCESS
		HideWindow:    true,
	}
	if startErr := cmd.Start(); startErr != nil {
		return false, 0, fmt.Errorf("failed to start %s: %w", b.coreExe, startErr)
	}
	_ = cmd.Process.Release()

	deadline := time.Now().Add(4 * time.Second)
	for time.Now().Before(deadline) {
		if b.upstreamAlive() {
			return true, time.Since(t0).Milliseconds(), nil
		}
		time.Sleep(5 * time.Millisecond)
	}
	return true, time.Since(t0).Milliseconds(), fmt.Errorf("upstream failed to wake within 4s")
}

func writeJSONResp(w io.Writer, status int, reason string, obj any) {
	body, _ := json.Marshal(obj)
	_, _ = fmt.Fprintf(w, "HTTP/1.1 %d %s\r\nContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n",
		status, reason, len(body))
	_, _ = w.Write(body)
}

func (b *bridge) probeHealth() (ok bool, detail string) {
	conn, err := net.DialTimeout("tcp", b.upstreamHost, 2*time.Second)
	if err != nil {
		return false, err.Error()
	}
	defer conn.Close()
	_ = conn.SetDeadline(time.Now().Add(3 * time.Second))
	_, _ = fmt.Fprintf(conn, "GET /health HTTP/1.1\r\nHost: %s\r\nOrigin: %s\r\nConnection: close\r\n\r\n",
		b.upstreamHost, b.upstreamBase)
	rd := bufio.NewReader(conn)
	statusLine, err := rd.ReadString('\n')
	if err != nil {
		return false, err.Error()
	}
	parts := strings.Fields(statusLine)
	if len(parts) >= 2 {
		code, _ := strconv.Atoi(parts[1])
		return code > 0 && code < 500, fmt.Sprintf("HTTP %d", code)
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
			if strings.Contains(strings.ToLower(hv), "text/event-stream") {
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

	provided := ""
	if strings.HasPrefix(authHeader, "Bearer ") {
		provided = strings.TrimSpace(authHeader[7:])
	}
	if !constantTimeEq(provided, b.token) {
		writeJSONResp(client, 401, "Unauthorized", map[string]any{"error": "Unauthorized"})
		return
	}

	if pathOnly == "/health" && method == "GET" {
		woke, wakeMS, wakeErr := b.ensureUpstreamReady()
		upOK := false
		detail := ""
		if wakeErr != nil {
			detail = wakeErr.Error()
		} else {
			upOK, detail = b.probeHealth()
		}
		code, reason := 200, "OK"
		if !upOK {
			code, reason = 502, "Bad Gateway"
		}
		writeJSONResp(client, code, reason, map[string]any{
			"bridge":             "ok",
			"engine":             "ti-bridge-go",
			"upstream":           b.upstreamBase,
			"upstream_reachable": upOK,
			"upstream_detail":    detail,
			"auto_woke":          woke,
			"wake_ms":            wakeMS,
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
	fmt.Fprintf(&hdrBuf, "Origin: %s\r\n", b.upstreamBase)
	if !chunkedReq {
		fmt.Fprintf(&hdrBuf, "Connection: close\r\n")
	}
	for _, h := range headers {
		fmt.Fprintf(&hdrBuf, "%s: %s\r\n", h.k, h.v)
	}
	hdrBuf.WriteString("\r\n")
	if _, err := up.Write(hdrBuf.Bytes()); err != nil {
		writeJSONResp(client, 502, "Bad Gateway", map[string]any{"error": "Upstream write failed", "detail": err.Error()})
		return
	}

	if contentLen > 0 {
		if _, err := io.CopyN(up, rd, int64(contentLen)); err != nil {
			return
		}
	} else if chunkedReq {
		go func() {
			_, _ = io.Copy(up, rd)
		}()
	}

	// Stream upstream response directly back (zero buffering for /sse or HTTP/1.1 Connection: close).
	_ = isSSE
	var buf [4096]byte
	for {
		n, rerr := up.Read(buf[:])
		if n > 0 {
			if _, werr := client.Write(buf[:n]); werr != nil {
				return
			}
		}
		if rerr != nil {
			return
		}
	}
}

func main() {
	debug.SetMemoryLimit(6 << 20)
	debug.SetGCPercent(20)

	listenFlag := flag.String("listen", "", "Listen address (default 127.0.0.1:3011 or MCP_BRIDGE_PORT)")
	upstreamFlag := flag.String("upstream", "", "Upstream Core host:port (default 127.0.0.1:3010 or MCP_UPSTREAM_HOST)")
	tokenFile := flag.String("token-file", "", "Path to .bridge_token")
	coreExe := flag.String("core-exe", "", "Path to ti-core.exe")
	dataDir := flag.String("data-dir", "", "Optional data dir passed to ti-core")
	idleTimeout := flag.Duration("core-idle-timeout", 60*time.Second, "Idle timeout passed when auto-waking ti-core")
	autoWake := flag.Bool("auto-wake", true, "Auto-start ti-core serve when upstream port is sleeping")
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

	for {
		conn, err := ln.Accept()
		if err != nil {
			continue
		}
		go b.handleConn(conn)
	}
}
