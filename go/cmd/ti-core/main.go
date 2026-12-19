//go:build !ti_mcp

package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"net"
	"os"
	"os/signal"
	"path/filepath"
	"runtime/debug"
	"strconv"
	"strings"
	"syscall"
	"time"

	"tweet-intelligence/internal/httpapi"
	llmpkg "tweet-intelligence/internal/llm"
	"tweet-intelligence/internal/mcp"
	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
	"tweet-intelligence/internal/youtube"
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
  sync-cloud  One-shot cloud X feed sync + local INT8 MiniLM embed
  sync-linkedin One-shot LinkedIn experts feed + media sync (curl.exe)
  enrich-incomplete  Bounded FxEmbed enrichment of truncated tweets + dangling quotes (curl.exe, < 25 MiB)
  sync-youtube One-shot YouTube RSS discovery + transcript sync (curl.exe)
  backfill-published  Fill NULL published_at from Innertube microformat (curl.exe)
  drain-llm   One-shot bounded LLM classify/describe/topic-box drain (curl.exe)
  sync-media  Download attached X images locally to data/media/x/ (curl.exe, < 20 MiB)
  drain-media Run Vision LLM analysis from downloaded X images into SQLite + FTS5
  backfill-dates Fill NULL tweet posted_at/posted_ts from 64-bit Snowflake IDs (zero API)
  backfill-vectors Bounded MiniLM embedding backfill into extra_vecs for missing tweets & YouTube spans
  reconcile-db Self-healing SQLite reconciliation (truncated stubs, HTML entities, handles, orphan media)
  backup      Verified SQLite backup (VACUUM INTO + integrity check, keep newest 7)`)
}

func main() {
	os.Exit(run(os.Args[1:]))
}

func portReachable(addr string) bool {
	c, err := net.DialTimeout("tcp", addr, 150*time.Millisecond)
	if err != nil {
		return false
	}
	_ = c.Close()
	return true
}

func run(argv []string) int {
	// Strict memory budget discipline: < 50 MiB peak RSS on 94k-chunk archive.
	debug.SetMemoryLimit(24 << 20)
	debug.SetGCPercent(15)
	if v := os.Getenv("TI_MEM_LIMIT_MB"); v != "" {
		if n, err := strconv.Atoi(v); err == nil && n > 0 {
			debug.SetMemoryLimit(int64(n) << 20)
		}
	}

	// Wave 74 Area J P1-1: Wire real Vision LLM pipeline for LinkedIn media
	// (invoked sequentially by SyncLinkedInMedia respecting D-125 1-worker CLI cap).
	search.LinkedInVisionFunc = func(eng *search.Engine, _ int64, absPath string) (string, error) {
		if eng == nil {
			return "", fmt.Errorf("engine unavailable")
		}
		cfg, err := llmpkg.LoadConfig(eng.DataDir)
		if err != nil {
			return "", err
		}
		vis, ocr, err := llmpkg.AnalyzeImageFile(cfg, absPath)
		if err != nil {
			return "", err
		}
		summary := strings.TrimSpace(vis)
		if summary == "" {
			summary = strings.TrimSpace(ocr)
		}
		return summary, nil
	}

	if len(argv) < 1 {
		usage()
		return 2
	}
	cmd := argv[0]
	args := argv[1:]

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
			return 1
		}
		defer eng.Close()
		srv := mcp.NewServer(eng, nil)
		if err := srv.ServeStdio(ctx); err != nil {
			fmt.Fprintf(os.Stderr, "mcp stdio error: %v\n", err)
			return 1
		}
		return 0

	case "serve":
		fs := flag.NewFlagSet("serve", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		host := fs.String("host", "127.0.0.1", "Bind host")
		port := fs.Int("port", 3010, "Bind port")
		idleTimeout := fs.Duration("idle-timeout", 60*time.Second, "Exit automatically after idle duration (0 = never)")
		_ = fs.Parse(args)

		ddir := resolveDataDir(*dataDir)
		addr := fmt.Sprintf("%s:%d", *host, *port)
		// Acquire single-instance OS lock BEFORE OpenEngine so duplicate auto-wake
		// invocations exit immediately without loading SQLite/IVF into RAM.
		lock, acquired, lerr := acquireServeLock(ddir, *port)
		if lerr != nil {
			fmt.Fprintf(os.Stderr, "serve lock error: %v\n", lerr)
			return 1
		}
		if !acquired {
			// Mega-Wave 115: a successor can race a dying or still-binding holder.
			// With bind-first a healthy holder listens within milliseconds, so wait
			// briefly for either the port to answer (real instance) or the OS lock to
			// free (dead holder), instead of exiting immediately on a stale lock.
			waitUntil := time.Now().Add(45 * time.Second)
			for !acquired && time.Now().Before(waitUntil) {
				if portReachable(addr) {
					break
				}
				time.Sleep(200 * time.Millisecond)
				lock, acquired, lerr = acquireServeLock(ddir, *port)
				if lerr != nil {
					break
				}
			}
			if lerr != nil {
				fmt.Fprintf(os.Stderr, "serve lock error: %v\n", lerr)
				return 1
			}
		}
		if !acquired {
			fmt.Fprintf(os.Stderr, "ti-core serve already active for %s (port %d); exiting duplicate\n", ddir, *port)
			return 0
		}
		defer lock.Release()

		// Mega-Wave 114: bind and serve /health immediately; open the engine in
		// the background so a cold start (SQLite/IVF/model reads) never delays
		// the TCP bind. Engine-backed paths wait on the readiness gate.
		srv := httpapi.NewWaking(*idleTimeout)
		go func() {
			eng, err := search.OpenEngine(ddir)
			if err != nil {
				fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
				os.Exit(1)
			}
			srv.SetEngine(eng)
			fmt.Fprintf(os.Stderr, "ti-core engine ready (chunks=%d)\n", eng.IVF.NVec)
		}()
		fmt.Fprintf(os.Stderr, "ti-core listening on http://%s (idle-timeout=%s)\n", addr, *idleTimeout)
		if err := srv.ListenAndServe(ctx, addr); err != nil {
			if portReachable(addr) {
				fmt.Fprintf(os.Stderr, "ti-core serve port %s already in use; exiting\n", addr)
				return 0
			}
			fmt.Fprintf(os.Stderr, "serve error: %v\n", err)
			return 1
		}
		return 0

	case "sync-cloud":
		lowerProcessPriority()
		fs := flag.NewFlagSet("sync-cloud", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		feedURL := fs.String("feed-url", "", "Override cloud feed URL")
		feedPath := fs.String("feed-path", "", "Read local feed.json path")
		_ = fs.Parse(args)

		eng, err := search.OpenEngine(resolveDataDir(*dataDir))
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			return 1
		}
		defer eng.Close()

		stats, err := eng.SyncCloud(*feedURL, *feedPath)
		if err != nil {
			fmt.Fprintf(os.Stderr, "sync-cloud error: %v\n", err)
			return 1
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))
		return 0

	case "sync-linkedin":
		lowerProcessPriority()
		fs := flag.NewFlagSet("sync-linkedin", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		feedURL := fs.String("feed-url", "", "Override LinkedIn feed URL")
		feedPath := fs.String("feed-path", "", "Read local linkedin_feed.json path")
		_ = fs.Parse(args)

		eng, err := search.OpenEngine(resolveDataDir(*dataDir))
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			return 1
		}
		defer eng.Close()

		stats := eng.SyncLinkedInFeed(*feedURL, *feedPath)
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))
		return 0

	case "enrich-incomplete":
		lowerProcessPriority()
		fs := flag.NewFlagSet("enrich-incomplete", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 20, "Max candidates to enrich this run")
		_ = fs.Parse(args)

		// Direct-SQLite path (no Engine/IVF/embedder load) keeps Peak WS < 25 MiB.
		stats, err := search.EnrichIncomplete(resolveDataDir(*dataDir), *limit)
		if err != nil {
			fmt.Fprintf(os.Stderr, "enrich-incomplete error: %v\n", err)
			return 1
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))
		return 0

	case "sync-youtube":
		lowerProcessPriority()
		fs := flag.NewFlagSet("sync-youtube", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 25, "Max transcript fetches this run")
		_ = fs.Parse(args)

		eng, err := search.OpenEngine(resolveDataDir(*dataDir))
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			return 1
		}
		defer eng.Close()

		stats, err := youtube.SyncYouTubeWithTrigger(eng, nil, *limit, "scheduled")
		if err != nil {
			fmt.Fprintf(os.Stderr, "sync-youtube error: %v\n", err)
			return 1
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))
		return 0

	case "backfill-published":
		lowerProcessPriority()
		fs := flag.NewFlagSet("backfill-published", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 0, "Max dateless videos to probe (0 = all)")
		_ = fs.Parse(args)

		eng, err := search.OpenEngine(resolveDataDir(*dataDir))
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			return 1
		}
		defer eng.Close()

		stats, err := youtube.BackfillPublished(eng, *limit)
		if err != nil {
			fmt.Fprintf(os.Stderr, "backfill-published error: %v\n", err)
			return 1
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))
		return 0

	case "drain-llm":
		// Wave 97 (Area F P1): Keep drain-llm strictly under 50 MiB WS (D-110).
		debug.SetMemoryLimit(14 << 20)
		debug.SetGCPercent(8)
		// Mega-Wave 102 (P2-1): batch work runs BELOW_NORMAL so HTTP/MCP stays responsive.
		lowerProcessPriority()
		if os.Getenv("TI_SQLITE_CACHE_KB") == "" {
			_ = os.Setenv("TI_SQLITE_CACHE_KB", "-512")
		}
		fs := flag.NewFlagSet("drain-llm", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 120, "Max items to classify/describe this run")
		_ = fs.Parse(args)

		ddir := resolveDataDir(*dataDir)
		eng, err := search.OpenEngine(ddir)
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			return 1
		}
		defer eng.Close()

		cfg, err := llmpkg.LoadConfig(ddir)
		if err != nil {
			fmt.Fprintf(os.Stderr, "load llm config failed: %v\n", err)
			return 1
		}
		stats, err := llmpkg.Drain(eng, cfg, *limit)
		if err != nil {
			fmt.Fprintf(os.Stderr, "drain-llm error: %v\n", err)
			return 1
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))
		return 0

	case "sync-media":
		lowerProcessPriority()
		fs := flag.NewFlagSet("sync-media", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 40, "Max images to download this run")
		_ = fs.Parse(args)

		stats, err := search.SyncMedia(resolveDataDir(*dataDir), *limit)
		if err != nil {
			fmt.Fprintf(os.Stderr, "sync-media error: %v\n", err)
			return 1
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))
		return 0

	case "drain-media":
		lowerProcessPriority()
		fs := flag.NewFlagSet("drain-media", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 20, "Max images to analyze with Vision LLM this run")
		_ = fs.Parse(args)

		ddir := resolveDataDir(*dataDir)
		eng, err := search.OpenEngine(ddir)
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			return 1
		}
		defer eng.Close()

		cfg, err := llmpkg.LoadConfig(ddir)
		if err != nil {
			fmt.Fprintf(os.Stderr, "load llm config failed: %v\n", err)
			return 1
		}
		stats, err := llmpkg.DrainMedia(eng, cfg, *limit)
		if err != nil {
			fmt.Fprintf(os.Stderr, "drain-media error: %v\n", err)
			return 1
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))
		return 0

	case "backfill-dates":
		lowerProcessPriority()
		fs := flag.NewFlagSet("backfill-dates", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		_ = fs.Parse(args)

		stats, err := search.BackfillPostedDates(resolveDataDir(*dataDir))
		if err != nil {
			fmt.Fprintf(os.Stderr, "backfill-dates error: %v\n", err)
			return 1
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))
		return 0

	case "backfill-vectors":
		// Mega-Wave 102 (P2-1): batch work runs BELOW_NORMAL so HTTP/MCP stays responsive.
		lowerProcessPriority()
		fs := flag.NewFlagSet("backfill-vectors", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 200, "Max items (tweets + YouTube spans) to embed this run")
		dryRun := fs.Bool("dry-run", false, "Report missing vector counts without loading MiniLM")
		_ = fs.Parse(args)

		stats, err := search.BackfillVectors(resolveDataDir(*dataDir), *limit, *dryRun)
		if err != nil {
			fmt.Fprintf(os.Stderr, "backfill-vectors error: %v\n", err)
			return 1
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))
		return 0

	case "reconcile-db":
		// Mega-Wave 102 (P2-1): batch work runs BELOW_NORMAL so HTTP/MCP stays responsive.
		lowerProcessPriority()
		fs := flag.NewFlagSet("reconcile-db", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		dryRun := fs.Bool("dry-run", false, "Preview reconcile changes without writing to SQLite")
		_ = fs.Parse(args)

		stats, err := search.ReconcileDB(resolveDataDir(*dataDir), *dryRun)
		if err != nil {
			fmt.Fprintf(os.Stderr, "reconcile-db error: %v\n", err)
			return 1
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))
		return 0

	case "backup":
		lowerProcessPriority()
		fs := flag.NewFlagSet("backup", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		noTask := fs.Bool("no-register-task", false, "Skip daily scheduled-task registration")
		_ = fs.Parse(args)

		ddir := resolveDataDir(*dataDir)
		// Direct-SQLite path (no Engine/IVF load) keeps the backup's memory low.
		db, err := sqlite.Open(filepath.Join(ddir, "ti.sqlite"), false)
		if err != nil {
			fmt.Fprintf(os.Stderr, "backup open db failed: %v\n", err)
			return 1
		}
		defer db.Close()
		res, err := httpapi.RunVerifiedBackup(db, ddir)
		if err != nil {
			fmt.Fprintf(os.Stderr, "backup failed: %v\n", err)
			return 1
		}
		var taskWarn string
		if !*noTask {
			if terr := httpapi.EnsureDailyBackupTask("", ddir); terr != nil {
				taskWarn = terr.Error()
				fmt.Fprintf(os.Stderr, "warning: scheduled task registration failed: %v\n", terr)
			}
		}
		if taskWarn != "" {
			raw, _ := json.Marshal(res)
			var m map[string]any
			if json.Unmarshal(raw, &m) == nil {
				m["task_registration_warning"] = taskWarn
				b, _ := json.MarshalIndent(m, "", "  ")
				fmt.Println(string(b))
				return 0
			}
		}
		b, _ := json.MarshalIndent(res, "", "  ")
		fmt.Println(string(b))
		return 0

	default:
		usage()
		return 2
	}
}
