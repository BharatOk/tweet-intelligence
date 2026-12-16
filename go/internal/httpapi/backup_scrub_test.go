//go:build !ti_mcp

package httpapi

import (
	"bytes"
	"os"
	"path/filepath"
	"testing"

	"tweet-intelligence/internal/sqlite"
)

func TestRunVerifiedBackupScrubsSecrets(t *testing.T) {
	dir := t.TempDir()
	dbPath := filepath.Join(dir, "ti.sqlite")
	db, err := sqlite.Open(dbPath, false)
	if err != nil {
		t.Fatalf("open sqlite: %v", err)
	}
	defer db.Close()

	for _, ddl := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY)`,
		`CREATE TABLE threads (thread_id TEXT PRIMARY KEY)`,
		`CREATE TABLE transcripts (video_id TEXT PRIMARY KEY)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY)`,
		`CREATE TABLE runs (run_id TEXT PRIMARY KEY)`,
		`CREATE TABLE authors (author_id TEXT PRIMARY KEY)`,
		`CREATE TABLE errors (id INTEGER PRIMARY KEY)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweet_media (id INTEGER PRIMARY KEY)`,
		`CREATE TABLE pins (pin_id TEXT PRIMARY KEY)`,
		`CREATE TABLE settings (key TEXT PRIMARY KEY, value_json TEXT)`,
	} {
		if err := db.Exec(ddl); err != nil {
			t.Fatalf("ddl %s: %v", ddl, err)
		}
	}

	const directSecret = "sk-test-direct-9988776655"
	const nestedSecret = "sk-test-nested-1122334455"
	if _, err := db.ExecArgs("INSERT INTO settings(key, value_json) VALUES ('llm.api_key', ?)", directSecret); err != nil {
		t.Fatal(err)
	}
	if _, err := db.ExecArgs("INSERT INTO settings(key, value_json) VALUES ('llm.config', ?)", `{"provider":"openrouter","api_key":"`+nestedSecret+`","model":"glm"}`); err != nil {
		t.Fatal(err)
	}
	if _, err := db.ExecArgs("INSERT INTO settings(key, value_json) VALUES ('youtube.include_shorts', 'false')"); err != nil {
		t.Fatal(err)
	}

	rec, err := RunVerifiedBackup(db, dir)
	if err != nil {
		t.Fatalf("RunVerifiedBackup: %v", err)
	}
	if got, _ := rec["secrets_scrubbed"].(int64); got != 2 {
		t.Fatalf("secrets_scrubbed = %v, want 2", rec["secrets_scrubbed"])
	}
	backupFile, _ := rec["backup_file"].(string)
	if backupFile == "" {
		t.Fatalf("missing backup_file in record")
	}

	// Verify raw backup file contains zero residual secret bytes.
	raw, err := os.ReadFile(backupFile)
	if err != nil {
		t.Fatalf("read backup file: %v", err)
	}
	if bytes.Contains(raw, []byte(directSecret)) {
		t.Fatalf("direct secret leaked into raw backup bytes")
	}
	if bytes.Contains(raw, []byte(nestedSecret)) {
		t.Fatalf("nested secret leaked into raw backup bytes")
	}

	// Verify non-secret setting was preserved and live DB still holds original secrets.
	bdb, err := sqlite.Open(backupFile, true)
	if err != nil {
		t.Fatalf("open backup: %v", err)
	}
	defer bdb.Close()
	var ytVal string
	_ = bdb.Query("SELECT value_json FROM settings WHERE key='youtube.include_shorts'", func(st *sqlite.Stmt) error {
		ytVal = st.ColumnText(0)
		return nil
	})
	if ytVal != "false" {
		t.Fatalf("non-secret setting lost: got %q", ytVal)
	}

	var liveVal string
	_ = db.Query("SELECT value_json FROM settings WHERE key='llm.api_key'", func(st *sqlite.Stmt) error {
		liveVal = st.ColumnText(0)
		return nil
	})
	if liveVal != directSecret {
		t.Fatalf("live DB secret was mutated: got %q", liveVal)
	}
}
