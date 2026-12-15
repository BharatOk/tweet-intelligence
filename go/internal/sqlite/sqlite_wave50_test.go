package sqlite

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestWave50SQLitePragmasAndWALClose(t *testing.T) {
	dir := t.TempDir()
	dbPath := filepath.Join(dir, "hygiene.sqlite")
	db, err := Open(dbPath, false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable in test env: %v", err)
	}

	var journalMode string
	if err := db.Query("PRAGMA journal_mode", func(st *Stmt) error {
		journalMode = strings.ToLower(st.ColumnText(0))
		return nil
	}); err != nil {
		t.Fatalf("PRAGMA journal_mode failed: %v", err)
	}
	if journalMode != "wal" {
		t.Fatalf("journal_mode = %q, want wal", journalMode)
	}

	checkIntPragma := func(name string, want int64) {
		t.Helper()
		var got int64
		if err := db.Query("PRAGMA "+name, func(st *Stmt) error {
			got = st.ColumnInt64(0)
			return nil
		}); err != nil {
			t.Fatalf("PRAGMA %s failed: %v", name, err)
		}
		if got != want {
			t.Fatalf("PRAGMA %s = %d, want %d", name, got, want)
		}
	}

	checkIntPragma("busy_timeout", 15000)
	checkIntPragma("cache_size", -1500)
	checkIntPragma("mmap_size", 0)
	checkIntPragma("wal_autocheckpoint", 1000)
	checkIntPragma("journal_size_limit", 8388608)

	if err := db.Exec("CREATE TABLE t (id INTEGER PRIMARY KEY, body TEXT)"); err != nil {
		t.Fatalf("create table: %v", err)
	}
	if _, err := db.ExecArgs("INSERT INTO t(id, body) VALUES (?, ?)", 1, strings.Repeat("x", 4096)); err != nil {
		t.Fatalf("insert: %v", err)
	}

	// Verify Close() truncates the WAL cleanly and prevents subsequent misuse.
	db.Close()

	if st, err := os.Stat(dbPath + "-wal"); err == nil && st.Size() != 0 {
		t.Fatalf("expected WAL truncated to 0 bytes on clean Close(), got %d bytes", st.Size())
	}
	if err := db.Exec("SELECT 1"); err == nil {
		t.Fatalf("expected error on Exec after Close(), got nil")
	}
}
