//go:build !ti_mcp

package search

import (
	"encoding/json"
	"path/filepath"
	"testing"

	"tweet-intelligence/internal/sqlite"
)

// Wave 23: extra_vecs.author_id must always match the owning
// tweets/articles author_id; reconcileExtraVecs repairs drifted rows.
func TestReconcileExtraVecsAuthorMismatch(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "test.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	defer db.Close()
	for _, stmt := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_id TEXT)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, author_id TEXT)`,
		`CREATE TABLE extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB NOT NULL)`,
		`INSERT INTO tweets VALUES ('111', 'author_alice')`,
		`INSERT INTO tweets VALUES ('222', '999')`,
		`INSERT INTO articles VALUES ('art1', 'author_bob')`,
		// 111 mismatched (numeric X id vs canonical author row id),
		// 222 consistent, art1 mismatched.
		`INSERT INTO extra_vecs VALUES ('tweet:111', 'tweet', '424242', NULL, X'00')`,
		`INSERT INTO extra_vecs VALUES ('tweet:222', 'tweet', '999', NULL, X'00')`,
		`INSERT INTO extra_vecs VALUES ('article:art1', 'article', '777', NULL, X'00')`,
	} {
		if _, err := db.ExecArgs(stmt); err != nil {
			t.Fatalf("setup %q: %v", stmt, err)
		}
	}

	before, fixed := reconcileExtraVecs(db)
	if before != 2 || fixed != 2 {
		t.Fatalf("reconcile before=%d fixed=%d, want 2/2", before, fixed)
	}
	after, fixed2 := reconcileExtraVecs(db)
	if after != 0 || fixed2 != 0 {
		t.Fatalf("second reconcile after=%d fixed=%d, want 0/0", after, fixed2)
	}
	got := map[string]string{}
	_ = db.Query("SELECT source, coalesce(author_id,'') FROM extra_vecs", func(st *sqlite.Stmt) error {
		got[st.ColumnText(0)] = st.ColumnText(1)
		return nil
	})
	want := map[string]string{"tweet:111": "author_alice", "tweet:222": "999", "article:art1": "author_bob"}
	for k, v := range want {
		if got[k] != v {
			t.Fatalf("vec %s author_id=%q want %q (all=%v)", k, got[k], v, got)
		}
	}
}

func TestFlexIDUnmarshal(t *testing.T) {
	var p struct {
		Tweet struct {
			ID     flexID `json:"id"`
			Author struct {
				ID flexID `json:"id"`
			} `json:"author"`
		} `json:"tweet"`
	}
	if err := json.Unmarshal([]byte(`{"tweet":{"id":2128201775220228252,"author":{"id":"1453116713759772676"}}}`), &p); err != nil {
		t.Fatal(err)
	}
	if string(p.Tweet.ID) != "2128201775220228252" {
		t.Fatalf("numeric id = %q", p.Tweet.ID)
	}
	if string(p.Tweet.Author.ID) != "1453116713759772676" {
		t.Fatalf("string id = %q", p.Tweet.Author.ID)
	}
}

func TestFlexIDUnmarshalNull(t *testing.T) {
	var p struct {
		A flexID `json:"a"`
		B flexID `json:"b"`
	}
	if err := json.Unmarshal([]byte(`{"a":null,"b":"null"}`), &p); err != nil {
		t.Fatal(err)
	}
	if string(p.A) != "" || string(p.B) != "" {
		t.Fatalf("expected empty strings for null flexID, got a=%q b=%q", p.A, p.B)
	}
}
