package main

import (
	"bufio"
	"io"
	"net"
	"os/exec"
	"strings"
	"testing"
	"time"
)

// serveFakeHealth answers every /health request with HTTP 200.
func serveFakeHealth(ln net.Listener) {
	for {
		c, err := ln.Accept()
		if err != nil {
			return
		}
		go func(c net.Conn) {
			defer c.Close()
			_ = c.SetDeadline(time.Now().Add(2 * time.Second))
			rd := bufio.NewReader(c)
			for {
				line, err := rd.ReadString('\n')
				if err != nil || line == "\r\n" {
					break
				}
			}
			_, _ = io.WriteString(c, "HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK")
		}(c)
	}
}

// Mega-Wave 115: when the spawned core exits before /health answers, the wake
// loop must detect the exit immediately and retry instead of polling for 60s.
func TestWave115RetriesWhenSpawnedCoreExitsEarly(t *testing.T) {
	b := &bridge{upstreamHost: "127.0.0.1:9", autoWake: true}
	calls := 0
	b.spawnCoreFn = func(args []string) (*exec.Cmd, chan struct{}, error) {
		calls++
		cmd := exec.Command("cmd.exe", "/c", "exit 3")
		if err := cmd.Start(); err != nil {
			t.Fatal(err)
		}
		done := make(chan struct{})
		go func() { _ = cmd.Wait(); close(done) }()
		return cmd, done, nil
	}
	start := time.Now()
	_, _, err := b.ensureUpstreamReady()
	if calls != 2 {
		t.Fatalf("expected 2 spawn attempts, got %d", calls)
	}
	if err == nil || !strings.Contains(err.Error(), "exited before becoming healthy") {
		t.Fatalf("expected premature-exit error, got %v", err)
	}
	if elapsed := time.Since(start); elapsed > 10*time.Second {
		t.Fatalf("retry took too long: %v", elapsed)
	}
}

// Mega-Wave 115: the second spawn attempt can succeed after a premature exit.
func TestWave115WakeSucceedsOnRetry(t *testing.T) {
	b := &bridge{upstreamHost: "127.0.0.1:9", autoWake: true}
	var ln net.Listener
	defer func() {
		if ln != nil {
			_ = ln.Close()
		}
	}()
	calls := 0
	b.spawnCoreFn = func(args []string) (*exec.Cmd, chan struct{}, error) {
		calls++
		if calls == 1 {
			cmd := exec.Command("cmd.exe", "/c", "exit 1")
			if err := cmd.Start(); err != nil {
				t.Fatal(err)
			}
			done := make(chan struct{})
			go func() { _ = cmd.Wait(); close(done) }()
			return cmd, done, nil
		}
		var err error
		ln, err = net.Listen("tcp", "127.0.0.1:0")
		if err != nil {
			t.Fatal(err)
		}
		b.upstreamHost = ln.Addr().String()
		go serveFakeHealth(ln)
		return nil, make(chan struct{}), nil
	}
	woke, ms, err := b.ensureUpstreamReady()
	if err != nil || !woke || calls != 2 {
		t.Fatalf("woke=%v ms=%d calls=%d err=%v", woke, ms, calls, err)
	}
}
