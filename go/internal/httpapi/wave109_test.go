package httpapi

import (
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func TestWave109SyncCloudErrorAndSettingsConsistency(t *testing.T) {
	db, dir := newTestDB(t)
	defer db.Close()
	settingsPath := filepath.Join(dir, "settings.json")
	_ = os.WriteFile(settingsPath, []byte(`{"sync_interval_minutes":60}`), 0o644)
	eng := &search.Engine{DB: db, DataDir: dir, SettingsPath: settingsPath}
	s := New(eng, 0)

	// 1. handleSyncCloud returns 500 CLOUD_SYNC_FAILED when SyncCloud fails on missing local feed_path
	w := &Response{Header: map[string]string{}}
	s.ServeRequest(w, &Request{
		Method: "POST",
		Path:   "/v1/x/sync-cloud",
		Header: map[string]string{"host": "127.0.0.1:3010"},
		Body:   []byte(`{"feed_path":"/nonexistent/wave109/missing_feed.json"}`),
	})
	if w.Status != 500 || !strings.Contains(w.Body.String(), "CLOUD_SYNC_FAILED") {
		t.Fatalf("expected 500 CLOUD_SYNC_FAILED, got %d %s", w.Status, w.Body.String())
	}

	// 2. handleSettings persists atomically to both settings.json and SQLite
	w2 := &Response{Header: map[string]string{}}
	s.ServeRequest(w2, &Request{
		Method: "PUT",
		Path:   "/v1/settings",
		Header: map[string]string{"host": "127.0.0.1:3010"},
		Body:   []byte(`{"sync_interval_minutes":45}`),
	})
	if w2.Status != 200 {
		t.Fatalf("expected 200 from PUT /v1/settings, got %d %s", w2.Status, w2.Body.String())
	}
	rawJSON, err := os.ReadFile(settingsPath)
	if err != nil {
		t.Fatalf("read settings.json: %v", err)
	}
	var disk map[string]any
	_ = json.Unmarshal(rawJSON, &disk)
	if disk["sync_interval_minutes"] != float64(45) {
		t.Fatalf("expected disk sync_interval_minutes=45, got %v", disk["sync_interval_minutes"])
	}
	var dbVal string
	_ = db.Query(`SELECT value_json FROM settings WHERE key='sync_interval_minutes'`, func(st *sqlite.Stmt) error {
		dbVal = st.ColumnText(0)
		return nil
	})
	if dbVal != "45" {
		t.Fatalf("expected SQLite mirror sync_interval_minutes=45, got %q", dbVal)
	}
}

func TestWave109ScopedYouTubeErrorResolutionWhenItemVIDEmpty(t *testing.T) {
	db, _ := newTestDB(t)
	defer db.Close()
	now := time.Now().UTC().Format(time.RFC3339)
	_, _ = db.ExecArgs(`INSERT INTO errors(source,code,message,item_url,item_id,resolved,stale,first_seen_at) VALUES ('youtube','RSS_SYNC_FAILED','err1','https://youtube.com/@chan1','',0,0,?)`, now)
	_, _ = db.ExecArgs(`INSERT INTO errors(source,code,message,item_url,item_id,resolved,stale,first_seen_at) VALUES ('youtube','RSS_SYNC_FAILED','err2','https://youtube.com/@chan2','',0,0,?)`, now)

	// 1. Scalar stats["error"] blocks error resolution even when itemURL matches.
	resolveYouTubeRetryErrors(db, map[string]any{"error": "rss timeout"}, "https://youtube.com/@chan1", "")
	var openCnt int64
	_ = db.Query(`SELECT COUNT(*) FROM errors WHERE source='youtube' AND resolved=0`, func(st *sqlite.Stmt) error {
		openCnt = st.ColumnInt64(0)
		return nil
	})
	if openCnt != 2 {
		t.Fatalf("expected scalar stats[error] to block resolution (2 open), got %d", openCnt)
	}

	// 2. Empty itemURL & itemVID with no-op stats (0 synced) must NOT resolve errors.
	resolveYouTubeRetryErrors(db, map[string]any{"channels_synced": 0}, "", "")
	_ = db.Query(`SELECT COUNT(*) FROM errors WHERE source='youtube' AND resolved=0`, func(st *sqlite.Stmt) error {
		openCnt = st.ColumnInt64(0)
		return nil
	})
	if openCnt != 2 {
		t.Fatalf("expected no-op broad retry to leave 2 open errors, got %d", openCnt)
	}

	// 2b. transcripts_failed > 0 blocks error resolution even when channels_synced > 0.
	resolveYouTubeRetryErrors(db, map[string]any{"channels_synced": 1, "transcripts_failed": 1}, "https://youtube.com/@chan1", "")
	_ = db.Query(`SELECT COUNT(*) FROM errors WHERE source='youtube' AND resolved=0`, func(st *sqlite.Stmt) error {
		openCnt = st.ColumnInt64(0)
		return nil
	})
	if openCnt != 2 {
		t.Fatalf("expected transcripts_failed > 0 to block resolution (2 open), got %d", openCnt)
	}

	// 2c. Scoped itemURL with no-op sync (0 synced/completed) must NOT resolve errors.
	resolveYouTubeRetryErrors(db, map[string]any{"channels_synced": 0, "transcripts_completed": 0}, "https://youtube.com/@chan1", "")
	_ = db.Query(`SELECT COUNT(*) FROM errors WHERE source='youtube' AND resolved=0`, func(st *sqlite.Stmt) error {
		openCnt = st.ColumnInt64(0)
		return nil
	})
	if openCnt != 2 {
		t.Fatalf("expected scoped no-op sync to leave 2 open errors, got %d", openCnt)
	}

	// 3. Scoped itemURL with empty itemVID and transcripts_completed > 0 resolves ONLY matching item_url.
	resolveYouTubeRetryErrors(db, map[string]any{"transcripts_completed": 1}, "https://youtube.com/@chan1", "")
	_ = db.Query(`SELECT COUNT(*) FROM errors WHERE source='youtube' AND resolved=0`, func(st *sqlite.Stmt) error {
		openCnt = st.ColumnInt64(0)
		return nil
	})
	if openCnt != 1 {
		t.Fatalf("expected 1 remaining open YouTube error (chan2 untouched), got %d", openCnt)
	}
}

func TestWave110SettingsRenameFailureRollsBackSQLite(t *testing.T) {
	db, dir := newTestDB(t)
	defer db.Close()
	// Make settings.json read-only: the initial read succeeds, but the atomic
	// os.Rename(tmp, SettingsPath) fails on Windows, forcing the SQLite rollback path.
	settingsPath := filepath.Join(dir, "settings.json")
	_ = os.WriteFile(settingsPath, []byte(`{}`), 0o644)
	_ = os.Chmod(settingsPath, 0o444)
	defer os.Chmod(settingsPath, 0o644)
	_, _ = db.ExecArgs(`INSERT OR REPLACE INTO settings VALUES ('sync_interval_minutes', '60')`)
	eng := &search.Engine{DB: db, DataDir: dir, SettingsPath: settingsPath}
	s := New(eng, 0)

	w := &Response{Header: map[string]string{}}
	s.ServeRequest(w, &Request{
		Method: "PUT",
		Path:   "/v1/settings",
		Header: map[string]string{"host": "127.0.0.1:3010"},
		Body:   []byte(`{"sync_interval_minutes":15}`),
	})
	if w.Status != 500 || !strings.Contains(w.Body.String(), "SETTINGS_WRITE_FAILED") {
		t.Fatalf("expected 500 SETTINGS_WRITE_FAILED on rename error, got %d %s", w.Status, w.Body.String())
	}
	var dbVal string
	_ = db.Query(`SELECT value_json FROM settings WHERE key='sync_interval_minutes'`, func(st *sqlite.Stmt) error {
		dbVal = st.ColumnText(0)
		return nil
	})
	if dbVal != "60" {
		t.Fatalf("expected SQLite transaction rollback to keep sync_interval_minutes=60, got %q", dbVal)
	}
}
