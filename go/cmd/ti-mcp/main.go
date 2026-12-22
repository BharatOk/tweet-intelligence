// ti-mcp: zero-idle stdio MCP server (Wave 9B).
//
// Deliberately imports ONLY internal/search + internal/mcp (stdio path) and is
// built with -tags ti_mcp, which excludes every net/http / crypto/tls file
// (engine_sync.go, server_http.go). That keeps the 32 MiB crypto BSS block out
// of this binary so Peak Private stays well under ti-core.exe serve.
package main

import (
	"context"
	"flag"
	"fmt"
	"os"
	"os/signal"
	"path/filepath"
	"runtime"
	"runtime/debug"
	"syscall"
	"time"

	"tweet-intelligence/internal/mcp"
	"tweet-intelligence/internal/search"
)

func resolveDataDir(explicit string) string {
	if explicit != "" {
		return explicit
	}
	if env := os.Getenv("TI_DATA_DIR"); env != "" {
		return env
	}
	if exe, err := os.Executable(); err == nil {
		dir := filepath.Dir(exe)
		for _, cand := range []string{
			filepath.Join(dir, "data"),
			filepath.Join(dir, "..", "data"),
		} {
			if st, err := os.Stat(filepath.Join(cand, "ti.sqlite")); err == nil && !st.IsDir() {
				return cand
			}
		}
	}
	return "data"
}

func main() {
	// Wave 76/103 Area E: Strict 5 MiB soft memory limit + aggressive GC (3%) + 256 KiB SQLite cache
	// so 36-call back-to-back stdio sessions and single campaign_diagnose stay strictly < 24 MiB Peak Private.
	debug.SetMemoryLimit(5 << 20)
	debug.SetGCPercent(3)
	if os.Getenv("TI_SQLITE_CACHE_KB") == "" {
		_ = os.Setenv("TI_SQLITE_CACHE_KB", "-256")
	}

	defaultIdle := 30 * time.Minute
	if envIdle := os.Getenv("TI_MCP_IDLE_TIMEOUT"); envIdle != "" {
		if d, err := time.ParseDuration(envIdle); err == nil && d >= 0 {
			defaultIdle = d
		}
	}

	fs := flag.NewFlagSet("ti-mcp", flag.ExitOnError)
	dataDir := fs.String("data-dir", "", "Path to data directory")
	idleTimeout := fs.Duration("idle-timeout", defaultIdle, "Self-exit after this idle duration (0 disables)")
	_ = fs.Parse(os.Args[1:])

	sigCtx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithCancel(sigCtx)
	defer cancel()

	ddir := resolveDataDir(*dataDir)
	eng, err := search.OpenEngine(ddir)
	if err != nil {
		fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
		os.Exit(1)
	}
	defer eng.Close()

	srv := mcp.NewServer(eng, nil)
	srv.SetTightMemory(true)
	telPath := filepath.Join(ddir, "mcp_telemetry_stdio.json")
	srv.LoadTelemetry(telPath)
	defer func() { _ = srv.FlushTelemetry(telPath) }()
	parentPID := os.Getppid()

	// Idle trimmer (Wave 11 P1-3 / Wave 61) + orphan/idle process hygiene (Wave 49):
	// - After 5s idle, release INT8 embedder weights and return heap pages to OS.
	// - Every 5s, exit cleanly if parent process died (prevents orphan ti-mcp.exe pileup on Windows).
	// - If idleTimeout > 0 and no RPC arrives for idleTimeout, self-exit cleanly.
	go func() {
		tick := time.NewTicker(5 * time.Second)
		defer tick.Stop()
		for {
			select {
			case <-ctx.Done():
				return
			case <-tick.C:
				if !parentAlive(parentPID) {
					cancel()
					return
				}
				if *idleTimeout > 0 && srv.IdleFor() >= *idleTimeout {
					cancel()
					return
				}
				if srv.IdleFor() >= 5*time.Second && eng.EmbedderLoaded() {
					eng.ReleaseEmbedder()
					runtime.GC()
					debug.FreeOSMemory()
				}
			}
		}
	}()

	if err := srv.ServeStdio(ctx); err != nil {
		fmt.Fprintf(os.Stderr, "mcp stdio error: %v\n", err)
		os.Exit(1)
	}
}
