//go:build !ti_mcp

package llm

import (
	"image"
	"image/color"
	"image/jpeg"
	"image/png"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func writeTestPNG(t *testing.T, path string, img image.Image) {
	t.Helper()
	f, err := os.Create(path)
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	if err := png.Encode(f, img); err != nil {
		t.Fatal(err)
	}
}

func writeTestJPEG(t *testing.T, path string, img image.Image) {
	t.Helper()
	f, err := os.Create(path)
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	if err := jpeg.Encode(f, img, &jpeg.Options{Quality: 90}); err != nil {
		t.Fatal(err)
	}
}

func TestIsBlankVideoThumb(t *testing.T) {
	dir := t.TempDir()

	// 1. Solid white PNG -> blank (stddev == 0)
	whiteImg := image.NewRGBA(image.Rect(0, 0, 128, 128))
	for y := 0; y < 128; y++ {
		for x := 0; x < 128; x++ {
			whiteImg.Set(x, y, color.RGBA{255, 255, 255, 255})
		}
	}
	whitePath := filepath.Join(dir, "white.png")
	writeTestPNG(t, whitePath, whiteImg)
	if !isBlankVideoThumb(whitePath) {
		t.Fatal("solid white PNG should be detected as blank")
	}

	// 2. Solid dark-grey JPEG -> blank
	greyImg := image.NewRGBA(image.Rect(0, 0, 160, 90))
	for y := 0; y < 90; y++ {
		for x := 0; x < 160; x++ {
			greyImg.Set(x, y, color.RGBA{24, 24, 24, 255})
		}
	}
	greyPath := filepath.Join(dir, "grey.jpg")
	writeTestJPEG(t, greyPath, greyImg)
	if !isBlankVideoThumb(greyPath) {
		t.Fatal("solid grey JPEG should be detected as blank")
	}

	// 3. Subtle dot-grid PNG (background 245, faint dots 238 -> stddev < 6.0) -> blank
	dotImg := image.NewRGBA(image.Rect(0, 0, 128, 128))
	for y := 0; y < 128; y++ {
		for x := 0; x < 128; x++ {
			v := uint8(245)
			if x%8 == 0 && y%8 == 0 {
				v = 238
			}
			dotImg.Set(x, y, color.RGBA{v, v, v, 255})
		}
	}
	dotPath := filepath.Join(dir, "dotgrid.png")
	writeTestPNG(t, dotPath, dotImg)
	if !isBlankVideoThumb(dotPath) {
		t.Fatal("subtle dot-grid PNG should be detected as blank")
	}

	// 4. High-contrast chart/checkerboard PNG & JPEG -> NOT blank
	richImg := image.NewRGBA(image.Rect(0, 0, 128, 128))
	for y := 0; y < 128; y++ {
		for x := 0; x < 128; x++ {
			if (x/16+y/16)%2 == 0 {
				richImg.Set(x, y, color.RGBA{15, 25, 40, 255})
			} else {
				richImg.Set(x, y, color.RGBA{240, 240, 240, 255})
			}
		}
	}
	richPNG := filepath.Join(dir, "rich.png")
	richJPG := filepath.Join(dir, "rich.jpg")
	writeTestPNG(t, richPNG, richImg)
	writeTestJPEG(t, richJPG, richImg)
	if isBlankVideoThumb(richPNG) {
		t.Fatal("high-contrast PNG must not be detected as blank")
	}
	if isBlankVideoThumb(richJPG) {
		t.Fatal("high-contrast JPEG must not be detected as blank")
	}

	// 5. Corrupt & missing files -> fail-open (false)
	corruptPath := filepath.Join(dir, "corrupt.jpg")
	_ = os.WriteFile(corruptPath, []byte("not an image"), 0o644)
	if isBlankVideoThumb(corruptPath) {
		t.Fatal("corrupt image must fail-open (return false)")
	}
	if isBlankVideoThumb(filepath.Join(dir, "does_not_exist.png")) {
		t.Fatal("missing image must fail-open (return false)")
	}
}

func TestDrainMediaSkipsBlankVideoThumbZeroCost(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Fatal(err)
	}
	defer db.Close()

	stmts := []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_handle TEXT, author_id TEXT, clean_text TEXT, posted_ts INTEGER, likes INTEGER DEFAULT 0, reposts INTEGER DEFAULT 0, ai_class TEXT)`,
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61')`,
	}
	for _, s := range stmts {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema failed: %v", err)
		}
	}
	search.EnsureMediaSchema(db)

	mediaDir := filepath.Join(dir, "media", "x")
	if err := os.MkdirAll(mediaDir, 0o755); err != nil {
		t.Fatal(err)
	}
	blankImg := image.NewRGBA(image.Rect(0, 0, 64, 64))
	for y := 0; y < 64; y++ {
		for x := 0; x < 64; x++ {
			blankImg.Set(x, y, color.RGBA{250, 250, 250, 255})
		}
	}
	vtPath := filepath.Join("media", "x", "vt_blank.png")
	photoPath := filepath.Join("media", "x", "photo_blank.png")
	writeTestPNG(t, filepath.Join(dir, vtPath), blankImg)
	writeTestPNG(t, filepath.Join(dir, photoPath), blankImg)

	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('deanfiacco')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, author_id, clean_text, posted_ts, ai_class) VALUES
		('1001', '@DeanFiacco', 'u1', 'Video tweet', 1765800000, 'keep'),
		('1002', '@DeanFiacco', 'u1', 'Photo tweet', 1765800001, 'keep')`)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, local_path, mime_type) VALUES
		('1001', 0, 'video_thumb', 'https://pbs.twimg.com/ext_tw_video_thumb/1.png', ?, 'image/png'),
		('1002', 0, 'photo', 'https://pbs.twimg.com/media/2.png', ?, 'image/png')`, vtPath, photoPath)

	eng := &search.Engine{DB: db, DataDir: dir}
	stats, err := DrainMedia(eng, nil, 10)
	if err != nil {
		t.Fatalf("DrainMedia failed: %v", err)
	}
	if got := stats["skipped_blank_frames"]; got != 1 {
		t.Fatalf("skipped_blank_frames=%v want 1 (stats=%+v)", got, stats)
	}
	if got := stats["vision_llm"]; got != 0 {
		t.Fatalf("vision_llm=%v want 0", got)
	}

	// Verify video_thumb row marked processed_at != '', vision_summary == '', error == 'skipped_blank_frame'.
	var procAt, visSum, errCol string
	_ = db.Query("SELECT COALESCE(processed_at,''), COALESCE(vision_summary,''), COALESCE(error,'') FROM tweet_media WHERE tweet_id='1001' AND media_index=0", func(st *sqlite.Stmt) error {
		procAt, visSum, errCol = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2)
		return nil
	})
	if procAt == "" || visSum != "" || errCol != "skipped_blank_frame" {
		t.Fatalf("video_thumb row got processed_at=%q vision_summary=%q error=%q", procAt, visSum, errCol)
	}

	// Verify photo row was NOT skipped by video_thumb blank-frame gate.
	var pProc, pErr string
	_ = db.Query("SELECT COALESCE(processed_at,''), COALESCE(error,'') FROM tweet_media WHERE tweet_id='1002' AND media_index=0", func(st *sqlite.Stmt) error {
		pProc, pErr = st.ColumnText(0), st.ColumnText(1)
		return nil
	})
	if pProc != "" || pErr == "skipped_blank_frame" {
		t.Fatalf("photo row should not be gated as blank video_thumb: processed_at=%q error=%q", pProc, pErr)
	}
}

func TestWave54_IsTransientVisionErr(t *testing.T) {
	cases := []struct {
		msg  string
		want bool
	}{
		{"gemini vision HTTP 503: This model is currently experiencing high demand", true},
		{"HTTP 502 Bad Gateway", true},
		{"Service Unavailable", true},
		{"model overloaded, retry later", true},
		{"gemini vision HTTP 400: invalid image", false},
		{"missing local file", false},
	}
	for _, tc := range cases {
		if got := isTransientVisionErr(tc.msg); got != tc.want {
			t.Errorf("isTransientVisionErr(%q) = %v, want %v", tc.msg, got, tc.want)
		}
	}
}

func TestWave71VisionItemFailedAndSingleWorkerForAgy(t *testing.T) {
	// 1. Verify CLI subprocess providers (agy/opencode/nil/empty) cap concurrency to 1,
	//    while pure HTTP providers keep 3 workers.
	if got := visionMaxWorkers(nil); got != 1 {
		t.Fatalf("visionMaxWorkers(nil)=%d want 1", got)
	}
	for _, prov := range []string{"", "agy", "AGY", "opencode", " OpenCode "} {
		if got := visionMaxWorkers(&Config{Provider: prov}); got != 1 {
			t.Fatalf("visionMaxWorkers(%q)=%d want 1", prov, got)
		}
	}
	for _, prov := range []string{"http", "gemini", "openai"} {
		if got := visionMaxWorkers(&Config{Provider: prov}); got != 3 {
			t.Fatalf("visionMaxWorkers(%q)=%d want 3", prov, got)
		}
	}
	for _, prov := range []string{"agy", "AGY", "opencode"} {
		if got := drainShortConcurrency(&Config{Provider: prov}); got != 1 {
			t.Fatalf("drainShortConcurrency(%q)=%d want 1", prov, got)
		}
	}
	if got := drainShortConcurrency(&Config{Provider: "http"}); got != 3 {
		t.Fatalf("drainShortConcurrency(http)=%d want 3", got)
	}

	// 2. Verify DrainMedia records VISION_ITEM_FAILED in the runs ledger when an item fails.
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w71_vis.sqlite"), false)
	if err != nil {
		t.Fatal(err)
	}
	defer db.Close()

	stmts := []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_handle TEXT, author_id TEXT, clean_text TEXT, posted_ts INTEGER, likes INTEGER DEFAULT 0, reposts INTEGER DEFAULT 0, ai_class TEXT)`,
		`CREATE TABLE runs (run_id TEXT PRIMARY KEY, source TEXT, trigger TEXT, relevant_date TEXT, status TEXT, started_at TEXT, finished_at TEXT, counts TEXT, stop_reason TEXT, retry_after TEXT, errors TEXT)`,
		`CREATE TABLE errors (id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, source TEXT, facet TEXT, code TEXT, message TEXT, item_id TEXT, resolved INTEGER DEFAULT 0, retryable INTEGER DEFAULT 1, first_seen_at TEXT, last_seen_at TEXT, occurrences INTEGER DEFAULT 1, stale INTEGER DEFAULT 0)`,
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61')`,
	}
	for _, s := range stmts {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema failed: %v", err)
		}
	}
	search.EnsureMediaSchema(db)

	mediaDir := filepath.Join(dir, "media", "x")
	if err := os.MkdirAll(mediaDir, 0o755); err != nil {
		t.Fatal(err)
	}
	img := image.NewRGBA(image.Rect(0, 0, 64, 64))
	for y := 0; y < 64; y++ {
		for x := 0; x < 64; x++ {
			if (x/8+y/8)%2 == 0 {
				img.Set(x, y, color.RGBA{20, 30, 40, 255})
			} else {
				img.Set(x, y, color.RGBA{235, 235, 235, 255})
			}
		}
	}
	relPath := filepath.Join("media", "x", "chart_fail.png")
	writeTestPNG(t, filepath.Join(dir, relPath), img)

	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('deanfiacco')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, author_id, clean_text, posted_ts, ai_class) VALUES ('2001', '@DeanFiacco', 'u1', 'Chart tweet', 1765800000, 'keep')`)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, local_path, mime_type) VALUES ('2001', 0, 'photo', 'https://pbs.twimg.com/media/2001.png', ?, 'image/png')`, relPath)

	eng := &search.Engine{DB: db, DataDir: dir}
	// Passing cfg=nil forces "no vision provider configured" -> failed=1, processed=0 -> VISION_ITEM_FAILED.
	stats, err := DrainMedia(eng, nil, 10)
	if err != nil {
		t.Fatalf("DrainMedia failed: %v", err)
	}
	if got := stats["failed"]; got != 1 {
		t.Fatalf("stats[failed]=%v want 1 (stats=%+v)", got, stats)
	}

	var runStatus, runErrors string
	err = db.Query(`SELECT COALESCE(status,''), COALESCE(errors,'') FROM runs WHERE source='media_vision' ORDER BY started_at DESC LIMIT 1`, func(st *sqlite.Stmt) error {
		runStatus = st.ColumnText(0)
		runErrors = st.ColumnText(1)
		return nil
	})
	if err != nil {
		t.Fatalf("query runs: %v", err)
	}
	if runStatus != "failed" {
		t.Fatalf("runs.status=%q want failed", runStatus)
	}
	if !strings.Contains(runErrors, "VISION_ITEM_FAILED") {
		t.Fatalf("runs.errors=%q missing VISION_ITEM_FAILED", runErrors)
	}
}
