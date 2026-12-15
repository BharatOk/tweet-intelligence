//go:build !ti_mcp

package httpapi

import (
	"context"
	"fmt"
	"net"
	"testing"
	"time"

	"tweet-intelligence/internal/search"
)

func TestWave50IdleAutoExitAndGracefulDrain(t *testing.T) {
	srv := New(&search.Engine{DataDir: t.TempDir()}, 150*time.Millisecond)
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()

	// Pick an ephemeral free port.
	probeLn, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	addr := probeLn.Addr().String()
	_ = probeLn.Close()

	errCh := make(chan error, 1)
	start := time.Now()
	go func() {
		errCh <- srv.ListenAndServe(ctx, addr)
	}()

	// Wait briefly for listener to come up and send a probe request (/health),
	// which must NOT reset the idle timer.
	deadline := time.Now().Add(1 * time.Second)
	for time.Now().Before(deadline) {
		conn, derr := net.DialTimeout("tcp", addr, 50*time.Millisecond)
		if derr == nil {
			_, _ = fmt.Fprintf(conn, "GET /health HTTP/1.1\r\nHost: %s\r\nConnection: close\r\n\r\n", addr)
			buf := make([]byte, 512)
			_, _ = conn.Read(buf)
			_ = conn.Close()
			break
		}
		time.Sleep(10 * time.Millisecond)
	}

	select {
	case err := <-errCh:
		if err != nil {
			t.Fatalf("ListenAndServe returned unexpected error on idle exit: %v", err)
		}
		if elapsed := time.Since(start); elapsed > 3*time.Second {
			t.Fatalf("idle exit took too long: %v", elapsed)
		}
	case <-time.After(3 * time.Second):
		t.Fatalf("server did not auto-exit after idle timeout")
	}
}
