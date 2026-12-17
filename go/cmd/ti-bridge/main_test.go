package main

import (
	"bufio"
	"encoding/json"
	"io"
	"net"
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
