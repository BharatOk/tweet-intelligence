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
	"strconv"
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
  enrich-incomplete  Bounded FxEmbed enrichment of truncated tweets + dangling quotes (curl.exe, < 25 MiB)
  sync-youtube One-shot YouTube RSS discovery + transcript sync (curl.exe)
  backfill-published  Fill NULL published_at from Innertube microformat (curl.exe)
  drain-llm   One-shot bounded LLM classify/describe/topic-box drain (curl.exe)
  sync-media  Download attached X images locally to data/media/x/ (curl.exe, < 20 MiB)
  drain-media Run Vision LLM analysis from downloaded X images into SQLite + FTS5
  backfill-dates Fill NULL tweet posted_at/posted_ts from 64-bit Snowflake IDs (zero API)
  backup      Verified SQLite backup (VACUUM INTO + integrity check, keep newest 7)`)
}

func main() {
	// Strict memory budget discipline: < 50 MiB peak RSS on 94k-chunk archive.
	debug.SetMemoryLimit(24 << 20)
	debug.SetGCPercent(15)
	if v := os.Getenv("TI_MEM_LIMIT_MB"); v != "" {
		if n, err := strconv.Atoi(v); err == nil && n > 0 {
			debug.SetMemoryLimit(int64(n) << 20)
		}
	}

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

	case "enrich-incomplete":
		fs := flag.NewFlagSet("enrich-incomplete", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 20, "Max candidates to enrich this run")
		_ = fs.Parse(args)

		// Direct-SQLite path (no Engine/IVF/embedder load) keeps Peak WS < 25 MiB.
		stats, err := search.EnrichIncomplete(resolveDataDir(*dataDir), *limit)
		if err != nil {
			fmt.Fprintf(os.Stderr, "enrich-incomplete error: %v\n", err)
			os.Exit(1)
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))

	case "sync-youtube":
		fs := flag.NewFlagSet("sync-youtube", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 25, "Max transcript fetches this run")
		_ = fs.Parse(args)

		eng, err := search.OpenEngine(resolveDataDir(*dataDir))
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			os.Exit(1)
		}
		defer eng.Close()

		stats, err := youtube.SyncYouTube(eng, nil, *limit)
		if err != nil {
			fmt.Fprintf(os.Stderr, "sync-youtube error: %v\n", err)
			os.Exit(1)
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))

	case "backfill-published":
		fs := flag.NewFlagSet("backfill-published", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 0, "Max dateless videos to probe (0 = all)")
		_ = fs.Parse(args)

		eng, err := search.OpenEngine(resolveDataDir(*dataDir))
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			os.Exit(1)
		}
		defer eng.Close()

		stats, err := youtube.BackfillPublished(eng, *limit)
		if err != nil {
			fmt.Fprintf(os.Stderr, "backfill-published error: %v\n", err)
			os.Exit(1)
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))

	case "drain-llm":
		fs := flag.NewFlagSet("drain-llm", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 120, "Max items to classify/describe this run")
		_ = fs.Parse(args)

		ddir := resolveDataDir(*dataDir)
		eng, err := search.OpenEngine(ddir)
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			os.Exit(1)
		}
		defer eng.Close()

		cfg, err := llmpkg.LoadConfig(ddir)
		if err != nil {
			fmt.Fprintf(os.Stderr, "load llm config failed: %v\n", err)
			os.Exit(1)
		}
		stats, err := llmpkg.Drain(eng, cfg, *limit)
		if err != nil {
			fmt.Fprintf(os.Stderr, "drain-llm error: %v\n", err)
			os.Exit(1)
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))

	case "sync-media":
		fs := flag.NewFlagSet("sync-media", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 40, "Max images to download this run")
		_ = fs.Parse(args)

		stats, err := search.SyncMedia(resolveDataDir(*dataDir), *limit)
		if err != nil {
			fmt.Fprintf(os.Stderr, "sync-media error: %v\n", err)
			os.Exit(1)
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))

	case "drain-media":
		fs := flag.NewFlagSet("drain-media", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		limit := fs.Int("limit", 20, "Max images to analyze with Vision LLM this run")
		_ = fs.Parse(args)

		ddir := resolveDataDir(*dataDir)
		eng, err := search.OpenEngine(ddir)
		if err != nil {
			fmt.Fprintf(os.Stderr, "open engine failed: %v\n", err)
			os.Exit(1)
		}
		defer eng.Close()

		cfg, err := llmpkg.LoadConfig(ddir)
		if err != nil {
			fmt.Fprintf(os.Stderr, "load llm config failed: %v\n", err)
			os.Exit(1)
		}
		stats, err := llmpkg.DrainMedia(eng, cfg, *limit)
		if err != nil {
			fmt.Fprintf(os.Stderr, "drain-media error: %v\n", err)
			os.Exit(1)
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))

	case "backfill-dates":
		fs := flag.NewFlagSet("backfill-dates", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		_ = fs.Parse(args)

		stats, err := search.BackfillPostedDates(resolveDataDir(*dataDir))
		if err != nil {
			fmt.Fprintf(os.Stderr, "backfill-dates error: %v\n", err)
			os.Exit(1)
		}
		b, _ := json.MarshalIndent(stats, "", "  ")
		fmt.Println(string(b))

	case "backup":
		fs := flag.NewFlagSet("backup", flag.ExitOnError)
		dataDir := fs.String("data-dir", "", "Path to data directory")
		noTask := fs.Bool("no-register-task", false, "Skip daily scheduled-task registration")
		_ = fs.Parse(args)

		ddir := resolveDataDir(*dataDir)
		// Direct-SQLite path (no Engine/IVF load) keeps the backup's memory low.
		db, err := sqlite.Open(filepath.Join(ddir, "ti.sqlite"), false)
		if err != nil {
			fmt.Fprintf(os.Stderr, "backup open db failed: %v\n", err)
			os.Exit(1)
		}
		res, err := httpapi.RunVerifiedBackup(db, ddir)
		db.Close()
		if err != nil {
			fmt.Fprintf(os.Stderr, "backup failed: %v\n", err)
			os.Exit(1)
		}
		if !*noTask {
			if terr := httpapi.EnsureDailyBackupTask("", ddir); terr != nil {
				fmt.Fprintf(os.Stderr, "warning: scheduled task registration failed: %v\n", terr)
			}
		}
		b, _ := json.MarshalIndent(res, "", "  ")
		fmt.Println(string(b))

	default:
		usage()
		os.Exit(2)
	}
}
