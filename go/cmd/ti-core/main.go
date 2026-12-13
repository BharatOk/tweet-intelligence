//go:build !ti_mcp

package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"os/signal"
	"path/filepath"
	"runtime/debug"
	"syscall"
	"time"

	"tweet-intelligence/internal/httpapi"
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
	if st, err := os.Stat(filepath.Join("data", "ti.sqlite")); err == nil && !st.IsDir() {
		abs, _ := filepath.Abs("data")
		return abs
	}
	if exe, err := os.Executable(); err == nil {
		cand := filepath.Join(filepath.Dir(exe), "..", "data")
		if st, err := os.Stat(filepath.Join(cand, "ti.sqlite")); err == nil && !st.IsDir() {
			abs, _ := filepath.Abs(cand)
			return abs
		}
	}
	abs, _ := filepath.Abs("data")
	return abs
}

func usage() {
	fmt.Fprintln(os.Stderr, `Usage: ti-core <command> [flags]
Commands:
  mcp         Run stdio MCP JSON-RPC server (on-demand, zero idle)
  serve       Run HTTP API + MCP SSE/HTTP server with idle auto-exit
  sync-cloud  One-shot cloud X feed sync + local INT8 MiniLM embed`)
}

func main() {
	// Strict memory budget discipline: < 50 MiB peak RSS on 94k-chunk archive.
	debug.SetMemoryLimit(24 << 20)
	debug.SetGCPercent(15)

	if len(os.Args) < 2 {
		usage()
		os.Exit(2)
	}
	cmd := os.Args[1]
	args := os.Args[2:]

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	switch cmd {
	case "mcp":
		fs := flag.NewFlagSet("mcp", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		_ = fs.Parse(args)
		eng, err := search.OpenEngine(resolveDataDir(*dataDir))
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			os.Exit(1)
		}
		defer eng.Close()
		srv := mcp.NewServer(eng, nil)
		if err := srv.ServeStdio(ctx); err != nil {
			fmt.Fprintf(os.Stderr, "mcp stdio error: %v\n", err)
			os.Exit(1)
		}

	case "serve":
		fs := flag.NewFlagSet("serve", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		host := fs.String("host", "127.0.0.1", "Bind host")
		port := fs.Int("port", 3010, "Bind port")
		idleTimeout := fs.Duration("idle-timeout", 60*time.Second, "Exit automatically after idle duration (0 = never)")
		_ = fs.Parse(args)

		eng, err := search.OpenEngine(resolveDataDir(*dataDir))
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			os.Exit(1)
		}
		defer eng.Close()

		srv := httpapi.New(eng, *idleTimeout)
		addr := fmt.Sprintf("%s:%d", *host, *port)
		fmt.Fprintf(os.Stderr, "ti-core listening on http://%s (idle-timeout=%s, chunks=%d)\n", addr, *idleTimeout, eng.IVF.NVec)
		if err := srv.ListenAndServe(ctx, addr); err != nil {
			fmt.Fprintf(os.Stderr, "serve error: %v\n", err)
			os.Exit(1)
		}

	case "sync-cloud":
		fs := flag.NewFlagSet("sync-cloud", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		feedURL := fs.String("feed-url", "", "Override cloud feed URL")
		feedPath := fs.String("feed-path", "", "Read local feed.json path")
		_ = fs.Parse(args)

		eng, err := search.OpenEngine(resolveDataDir(*dataDir))
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			os.Exit(1)
		}
		defer eng.Close()

		stats, err := eng.SyncCloud(*feedURL, *feedPath)
		if err != nil {
			fmt.Fprintf(os.Stderr, "sync-cloud error: %v\n", err)
			os.Exit(1)
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))

	default:
		usage()
		os.Exit(2)
	}
}
