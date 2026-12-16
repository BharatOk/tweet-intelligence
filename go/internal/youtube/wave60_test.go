package youtube

import (
	"os"
	"path/filepath"
	"testing"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func openWave60YTTestDB(t *testing.T) (*sqlite.DB, string) {
	t.Helper()
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	stmts := []string{
		`CREATE TABLE youtube_channels (
			channel_id TEXT PRIMARY KEY,
			author_id TEXT,
			handle TEXT,
			name TEXT,
			rss_url TEXT,
			enabled INTEGER DEFAULT 1,
			preferred_languages TEXT,
			include_shorts INTEGER DEFAULT 1,
			include_live INTEGER DEFAULT 1,
			include_archived_live INTEGER DEFAULT 1,
			status TEXT,
			last_attempt_at TEXT,
			last_full_success_at TEXT,
			last_checked_at TEXT,
			last_error TEXT,
			retry_attempts INTEGER DEFAULT 0,
			retry_after TEXT
		)`,
		`CREATE TABLE videos (
			video_id TEXT PRIMARY KEY,
			channel_id TEXT,
			url TEXT,
			title TEXT,
			description TEXT,
			published_at TEXT,
			published_ts INTEGER,
			discovered_at TEXT,
			duration_ms INTEGER,
			content_kind TEXT,
			transcript_status TEXT,
			transcript_error TEXT,
			last_attempt_at TEXT,
			last_complete_at TEXT,
			retry_attempts INTEGER DEFAULT 0
		)`,
	}
	for _, s := range stmts {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema failed: %v", err)
		}
	}
	return db, dir
}

func TestMarkChannelSyncSuccessResetsTelemetry(t *testing.T) {
	db, _ := openWave60YTTestDB(t)
	_, err := db.ExecArgs(`INSERT INTO youtube_channels
		(channel_id, name, enabled, status, last_attempt_at, last_full_success_at, last_checked_at, last_error, retry_attempts)
		VALUES ('UC_test', 'Test Channel', 1, 'partial', '2026-12-13T00:00:00Z', '2026-12-13T00:00:00Z', '2026-12-13T00:00:00Z', 'RSS timeout', 3)`)
	if err != nil {
		t.Fatal(err)
	}

	now := "2026-12-16T07:35:00Z"
	markChannelSyncSuccess(db, "UC_test", now)

	var retryAttempts int64
	var lastErr, lastAttempt, lastSuccess, lastChecked, status string
	err = db.Query(`SELECT retry_attempts, COALESCE(last_error,''), COALESCE(last_attempt_at,''), COALESCE(last_full_success_at,''), COALESCE(last_checked_at,''), COALESCE(status,'')
		FROM youtube_channels WHERE channel_id='UC_test'`, func(st *sqlite.Stmt) error {
		retryAttempts = st.ColumnInt64(0)
		lastErr = st.ColumnText(1)
		lastAttempt = st.ColumnText(2)
		lastSuccess = st.ColumnText(3)
		lastChecked = st.ColumnText(4)
		status = st.ColumnText(5)
		return nil
	})
	if err != nil {
		t.Fatal(err)
	}
	if retryAttempts != 0 {
		t.Fatalf("retry_attempts=%d want 0", retryAttempts)
	}
	if lastErr != "" {
		t.Fatalf("last_error=%q want empty", lastErr)
	}
	if lastAttempt != now || lastSuccess != now || lastChecked != now {
		t.Fatalf("timestamps attempt=%q success=%q checked=%q want all %q", lastAttempt, lastSuccess, lastChecked, now)
	}
	if status != "idle" {
		t.Fatalf("status=%q want idle", status)
	}
}

func TestLoadIncludeShorts(t *testing.T) {
	dir := t.TempDir()
	settingsPath := filepath.Join(dir, "settings.json")
	eng := &search.Engine{DataDir: dir, SettingsPath: settingsPath}

	// Missing settings.json defaults to false.
	if loadIncludeShorts(eng) {
		t.Fatal("expected false when settings.json missing")
	}

	// channels.include_shorts = false
	_ = os.WriteFile(settingsPath, []byte(`{"channels":{"include_shorts":false},"youtube":{"include_shorts":true}}`), 0o644)
	if loadIncludeShorts(eng) {
		t.Fatal("expected channels.include_shorts=false to take precedence")
	}

	// channels.include_shorts = true
	_ = os.WriteFile(settingsPath, []byte(`{"channels":{"include_shorts":true}}`), 0o644)
	if !loadIncludeShorts(eng) {
		t.Fatal("expected true when channels.include_shorts=true")
	}

	// youtube.include_shorts = true fallback
	_ = os.WriteFile(settingsPath, []byte(`{"youtube":{"include_shorts":true}}`), 0o644)
	if !loadIncludeShorts(eng) {
		t.Fatal("expected true when youtube.include_shorts=true")
	}

	// Unset key defaults to false
	_ = os.WriteFile(settingsPath, []byte(`{"youtube":{"include_live":true}}`), 0o644)
	if loadIncludeShorts(eng) {
		t.Fatal("expected false when include_shorts key is absent")
	}
}

func TestShortsDetectionAndExclusion(t *testing.T) {
	if !isShortVideo("short", "https://www.youtube.com/watch?v=abc", 0) {
		t.Fatal("content_kind=short should be detected")
	}
	if !isShortVideo("", "https://www.youtube.com/shorts/abc123", 0) {
		t.Fatal("/shorts/ URL should be detected")
	}
	if !isShortVideo("", "https://www.youtube.com/watch?v=abc", 45000) {
		t.Fatal("duration <= 60s should be detected")
	}
	if isShortVideo("regular", "https://www.youtube.com/watch?v=abc", 180000) {
		t.Fatal("regular 3m video must not be classified as short")
	}

	// Verify RSS <link href=".../shorts/..."/> is parsed.
	rss := `<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
 <entry>
  <id>yt:video:shortVid1</id>
  <title>Quick Short</title>
  <link rel="alternate" href="https://www.youtube.com/shorts/shortVid1"/>
  <published>2026-12-16T01:00:00Z</published>
 </entry>
</feed>`
	entries, err := ParseRSSEntries([]byte(rss))
	if err != nil || len(entries) != 1 {
		t.Fatalf("ParseRSSEntries err=%v len=%d", err, len(entries))
	}
	if !isShortVideo("", entries[0].Link.Href, 0) {
		t.Fatalf("expected short link detected, got href=%q", entries[0].Link.Href)
	}

	// Verify excludeChannelShorts marks pending/failed shorts and leaves regular videos pending.
	db, _ := openWave60YTTestDB(t)
	_, _ = db.ExecArgs(`INSERT INTO videos(video_id, channel_id, url, content_kind, duration_ms, transcript_status) VALUES
		('v_short_url', 'UC1', 'https://www.youtube.com/shorts/v_short_url', NULL, NULL, 'pending'),
		('v_short_dur', 'UC1', 'https://www.youtube.com/watch?v=v_short_dur', NULL, 55000, 'pending'),
		('v_short_kind', 'UC1', 'https://www.youtube.com/watch?v=v_short_kind', 'short', NULL, 'failed'),
		('v_regular', 'UC1', 'https://www.youtube.com/watch?v=v_regular', 'regular', 900000, 'pending')`)

	skipped := excludeChannelShorts(db, "UC1")
	if skipped != 3 {
		t.Fatalf("skipped=%d want 3", skipped)
	}
	for _, vid := range []string{"v_short_url", "v_short_dur", "v_short_kind"} {
		var kind, st, terr string
		_ = db.Query("SELECT COALESCE(content_kind,''), COALESCE(transcript_status,''), COALESCE(transcript_error,'') FROM videos WHERE video_id=?", func(s *sqlite.Stmt) error {
			kind, st, terr = s.ColumnText(0), s.ColumnText(1), s.ColumnText(2)
			return nil
		}, vid)
		if kind != "short" || st != "unavailable" || terr != shortsDisabledErr {
			t.Fatalf("%s got kind=%q status=%q err=%q", vid, kind, st, terr)
		}
	}
	var regStatus string
	_ = db.Query("SELECT transcript_status FROM videos WHERE video_id='v_regular'", func(s *sqlite.Stmt) error {
		regStatus = s.ColumnText(0)
		return nil
	})
	if regStatus != "pending" {
		t.Fatalf("regular video status=%q want pending", regStatus)
	}
}
