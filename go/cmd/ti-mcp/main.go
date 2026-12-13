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
	// Same strict memory discipline as ti-core (24 MiB soft limit, GC 15):
	// without it the Go heap arena commits far more than the live data needs.
	debug.SetMemoryLimit(24 << 20)
	debug.SetGCPercent(15)

	fs := flag.NewFlagSet("ti-mcp", flag.ExitOnError)
	dataDir := fs.String("data-dir", "", "Path to data directory")
	_ = fs.Parse(os.Args[1:])

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	eng, err := search.OpenEngine(resolveDataDir(*dataDir))
	if err != nil {
		fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
		os.Exit(1)
	}
	defer eng.Close()

	srv := mcp.NewServer(eng, nil)

	// Idle trimmer (Wave 11 P1-3): after 30s without a tool call, release the
	// INT8 embedder weights and return heap pages to the OS. The next
	// embed/search call lazy-reloads transparently (~tens of ms).
	go func() {
		tick := time.NewTicker(5 * time.Second)
		defer tick.Stop()
		for {
			select {
			case <-ctx.Done():
				return
			case <-tick.C:
				if srv.IdleFor() > 30*time.Second && eng.EmbedderLoaded() {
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
