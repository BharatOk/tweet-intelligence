package llm

import (
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"sync"
	"testing"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func TestLoadConfigLayersTolerateNumericFields(t *testing.T) {
	doc := `{"llm":{"provider":"http","model":"m1","box_min_minutes":12,"layers":{"short_tweet":{"endpoint":"https://example.com/short","prompt":"p"},"topic_boxes":{"endpoint":"https://example.com/boxes","timeout":600,"box_chunk_window":30}}}}`
	dir := t.TempDir()
	if err := os.WriteFile(filepath.Join(dir, "settings.json"), []byte(doc), 0o644); err != nil {
		t.Fatal(err)
	}
	cfg, err := LoadConfig(dir)
	if err != nil {
		t.Fatal(err)
	}
	if got := cfg.Layers["short_tweet"]["endpoint"]; got != "https://example.com/short" {
		t.Fatalf("short_tweet endpoint=%q", got)
	}
	if got := cfg.Layers["topic_boxes"]["endpoint"]; got != "https://example.com/boxes" {
		t.Fatalf("topic_boxes endpoint=%q", got)
	}
	if cfg.BoxMinMinutes != 12 {
		t.Fatalf("box_min_minutes=%v want 12", cfg.BoxMinMinutes)
	}
}

func TestParseShortBatch(t *testing.T) {
	text := `{"results":[{"id":"1","verdict":"keep","description":"specific tactic desc","topics":["gtm"]},{"id":"2","verdict":"ad","description":"pure promo"},{"id":"999","verdict":"keep","description":"not requested"}]}`
	got, err := parseShortBatch(text, []string{"1", "2", "3"})
	if err != nil {
		t.Fatal(err)
	}
	if got["1"].Verdict != "keep" || got["1"].Description != "specific tactic desc" {
		t.Fatalf("1=%+v", got["1"])
	}
	if got["2"].Verdict != "ad" {
		t.Fatalf("2=%+v", got["2"])
	}
	if _, ok := got["999"]; ok {
		t.Fatal("unrequested id accepted")
	}
	if len(got) != 2 {
		t.Fatalf("len=%d", len(got))
	}
}

func TestParseDetailedBatchRejectsInputEcho(t *testing.T) {
	echo := `{"results":[{"id":"tweet:1","kind":"X post","title":"","content":"raw echo"}]}`
	if _, err := parseDetailedBatch(echo, []string{"tweet:1"}); err == nil {
		t.Fatal("input echo must be rejected")
	}
	good := `{"results":[{"id":"tweet:1","description":"a real description","topics":["gtm"]}]}`
	got, err := parseDetailedBatch(good, []string{"tweet:1"})
	if err != nil {
		t.Fatal(err)
	}
	if got["tweet:1"] != "a real description" {
		t.Fatalf("got=%q", got["tweet:1"])
	}
}

func TestParseTopicsCoverage(t *testing.T) {
	text := `{"topics":[{"description":"First topic here.","chunk_ids":[0,1]},{"description":"Second topic here.","chunk_ids":[3]}]}`
	boxes, err := parseTopics(text, 5)
	if err != nil {
		t.Fatal(err)
	}
	covered := map[int]bool{}
	for _, b := range boxes {
		for _, c := range b.Chunks {
			covered[c] = true
		}
	}
	for i := 0; i < 5; i++ {
		if !covered[i] {
			t.Fatalf("chunk %d uncovered in %+v", i, boxes)
		}
	}
	if boxes[0].ID != "b1" {
		t.Fatalf("ids not renumbered: %+v", boxes[0])
	}
}

func TestTopicBoxWindows(t *testing.T) {
	// Python semantics: a trailing remainder < max(20, window/4) merges into
	// the previous window, so 250 chunks at window 120 collapse to one window.
	ws := topicBoxWindows(250, 120)
	if len(ws) != 1 || ws[0] != [2]int{0, 250} {
		t.Fatalf("windows=%v", ws)
	}
	ws = topicBoxWindows(300, 120)
	if len(ws) != 3 || ws[0] != [2]int{0, 120} || ws[2] != [2]int{240, 300} {
		t.Fatalf("windows300=%v", ws)
	}
	ws = topicBoxWindows(130, 120)
	// No previous window exists on the first pass, so no merge: Python parity.
	if len(ws) != 2 || ws[0] != [2]int{0, 120} || ws[1] != [2]int{120, 130} {
		t.Fatalf("merge windows=%v", ws)
	}
}

func TestStripJSONTruncated(t *testing.T) {
	v, err := stripJSON("{\"results\":[{\"id\":\"1\",\"verdict\":\"keep\",\"description\":\"ok\"}")
	if err != nil {
		t.Fatal(err)
	}
	m, ok := v.(map[string]any)
	if !ok {
		t.Fatalf("type %T", v)
	}
	if _, ok := m["results"]; !ok {
		t.Fatalf("results missing in %v", m)
	}
}

// Wave 29: drain-llm must never spend LLM credits on non-watchlist authors
// (incl. quote-parent strangers); an empty watchlist disables the filter.
func drainWatchlistTestDB(t *testing.T, dir string, watchlist []string, tweets [][4]string) *sqlite.DB {
	t.Helper()
	db, err := sqlite.Open(filepath.Join(dir, "test.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, collected_at TEXT, likes INTEGER DEFAULT 0, replies INTEGER DEFAULT 0, reposts INTEGER DEFAULT 0, thread_id TEXT, is_thread_root INTEGER DEFAULT 0, reply_to_tweet_id TEXT, quote_tweet_id TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_class TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE threads (thread_id TEXT PRIMARY KEY, root_tweet_id TEXT, tweet_ids TEXT, members TEXT, coverage_state TEXT, updated_at TEXT, updated_ts INTEGER, ai_summary TEXT, ai_done_at TEXT)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, url TEXT, linked_tweet_id TEXT, author_id TEXT, title TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, text TEXT, published_at TEXT, published_ts INTEGER, collected_at TEXT, content_state TEXT, ai_summary TEXT, ai_done_at TEXT)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY, last_seen_at TEXT)`,
		`CREATE TABLE tweet_media (tweet_id TEXT NOT NULL, media_index INTEGER NOT NULL, media_type TEXT, remote_url TEXT, local_path TEXT, vision_summary TEXT, ocr_text TEXT, PRIMARY KEY (tweet_id, media_index))`,
		`CREATE TABLE transcripts (video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL, text TEXT, chunk_spans TEXT, topic_boxes TEXT, box_sig TEXT, box_valid INTEGER DEFAULT 0, content_state TEXT, fetched_at TEXT, PRIMARY KEY (video_id, language, is_generated))`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, url TEXT, title TEXT, transcript_status TEXT)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, name TEXT)`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	for _, h := range watchlist {
		_, _ = db.ExecArgs("INSERT INTO watchlist(handle,last_seen_at) VALUES (?,?)", h, "2026-12-15T00:00:00Z")
	}
	for _, tw := range tweets {
		// [tweet_id, author_handle, clean_text, posted_at]
		_, _ = db.ExecArgs("INSERT INTO tweets(tweet_id,author_handle,clean_text,raw_text,posted_at,posted_ts,content_state) VALUES (?,?,?,?,?,0,'complete')",
			tw[0], tw[1], tw[2], tw[2], tw[3])
	}
	return db
}

var drainIDRe = regexp.MustCompile(`"id"\s*:\s*"([^"]+)"`)

type drainFakeLLM struct {
	mu     sync.Mutex
	seenID []string
}

func (f *drainFakeLLM) handler(w http.ResponseWriter, r *http.Request) {
	body, _ := io.ReadAll(r.Body)
	// Unescape the Gemini request body first (ids are quote-escaped in JSON).
	var reqDoc struct {
		Contents []struct {
			Parts []struct {
				Text string `json:"text"`
			} `json:"parts"`
		} `json:"contents"`
	}
	promptText := string(body)
	if json.Unmarshal(body, &reqDoc) == nil {
		for _, c := range reqDoc.Contents {
			for _, p := range c.Parts {
				promptText += "\n" + p.Text
			}
		}
	}
	ids := drainIDRe.FindAllStringSubmatch(promptText, -1)
	results := make([]map[string]any, 0, len(ids))
	f.mu.Lock()
	for _, m := range ids {
		f.seenID = append(f.seenID, m[1])
		results = append(results, map[string]any{"id": m[1], "verdict": "keep", "description": "specific tactic description"})
	}
	f.mu.Unlock()
	inner, _ := json.Marshal(map[string]any{"results": results})
	outer, _ := json.Marshal(map[string]any{
		"candidates": []any{map[string]any{
			"content": map[string]any{"parts": []any{map[string]any{"text": string(inner)}}},
		}},
	})
	w.Header().Set("Content-Type", "application/json")
	_, _ = w.Write(outer)
}

func (f *drainFakeLLM) saw(id string) bool {
	f.mu.Lock()
	defer f.mu.Unlock()
	for _, s := range f.seenID {
		if s == id {
			return true
		}
	}
	return false
}

func tweetClass(t *testing.T, db *sqlite.DB, id string) *string {
	t.Helper()
	var out *string
	_ = db.Query("SELECT ai_class FROM tweets WHERE tweet_id=?", func(st *sqlite.Stmt) error {
		if !st.ColumnIsNull(0) {
			v := st.ColumnText(0)
			out = &v
		}
		return nil
	}, id)
	return out
}

var drainSeedTweets = [][4]string{
	{"tw_alice_short", "@alice", "cold email reply tactic with numbers", "2026-12-10T10:00:00Z"},
	{"tw_stranger_short", "@garyvee", "buy my hype course now please", "2026-12-10T11:00:00Z"},
	{"tw_quote_parent", "@someparentstranger", "parent post text quoted by alice", "2026-12-09T10:00:00Z"},
	{"tw_alice_empty", "@alice", "", "2026-12-10T12:00:00Z"},
	{"tw_stranger_empty", "@garyvee", "", "2026-12-10T13:00:00Z"},
}

func TestDrainSkipsNonWatchlistAuthors(t *testing.T) {
	dir := t.TempDir()
	db := drainWatchlistTestDB(t, dir, []string{"alice"}, drainSeedTweets)
	fake := &drainFakeLLM{}
	srv := httptest.NewServer(http.HandlerFunc(fake.handler))
	defer srv.Close()
	cfg := testCfg(srv.URL+"/{model}", "k1", "")
	eng := &search.Engine{DB: db, DataDir: dir}
	stats, err := Drain(eng, cfg, 5)
	if err != nil {
		t.Fatalf("Drain err=%v", err)
	}
	// Only alice rows may be classified: alice_empty (deterministic 'ad')
	// + alice_short (LLM 'keep'). Strangers/quote-parent stay NULL and are
	// never sent to the LLM.
	if got := tweetClass(t, db, "tw_alice_short"); got == nil || *got != "keep" {
		t.Fatalf("alice_short ai_class=%v want keep (stats=%v seen=%v)", got, stats, fake.seenID)
	}
	if got := tweetClass(t, db, "tw_alice_empty"); got == nil || *got != "ad" {
		t.Fatalf("alice_empty ai_class=%v want ad (deterministic)", got)
	}
	for _, id := range []string{"tw_stranger_short", "tw_quote_parent", "tw_stranger_empty"} {
		if got := tweetClass(t, db, id); got != nil {
			t.Fatalf("%s ai_class=%q want NULL (non-watchlist must be skipped)", id, *got)
		}
		if fake.saw(id) {
			t.Fatalf("%s was sent to the LLM (credit waste)", id)
		}
	}
	if !fake.saw("tw_alice_short") {
		t.Fatalf("alice_short was not sent to LLM; seen=%v", fake.seenID)
	}
	if stats["classified"] != 2 {
		t.Fatalf("classified=%v want 2 (stats=%v)", stats["classified"], stats)
	}
}

func TestDrainEmptyWatchlistAllowsAll(t *testing.T) {
	dir := t.TempDir()
	db := drainWatchlistTestDB(t, dir, nil, drainSeedTweets)
	fake := &drainFakeLLM{}
	srv := httptest.NewServer(http.HandlerFunc(fake.handler))
	defer srv.Close()
	cfg := testCfg(srv.URL+"/{model}", "k1", "")
	eng := &search.Engine{DB: db, DataDir: dir}
	if _, err := Drain(eng, cfg, 40); err != nil {
		t.Fatalf("Drain err=%v", err)
	}
	// Empty watchlist disables the filter: everyone is a candidate.
	for _, id := range []string{"tw_alice_short", "tw_stranger_short", "tw_quote_parent"} {
		if got := tweetClass(t, db, id); got == nil || *got != "keep" {
			gv := "<nil>"
			if got != nil {
				gv = *got
			}
			t.Fatalf("%s ai_class=%s want keep with empty watchlist", id, gv)
		}
	}
}

// Wave 32: shorts must not starve long-form tweets — at least 20 classify
// slots are reserved for longs even when shorts could fill the whole budget.
func TestDrainReservesLongFormSlots(t *testing.T) {
	dir := t.TempDir()
	longText := strings.Repeat("longform cold email tactic ", 40) // >380 chars
	var seed [][4]string
	for i := 0; i < 30; i++ {
		seed = append(seed, [4]string{fmtID("s", i), "@alice", "short tactic", "2026-12-10T10:00:00Z"})
	}
	for i := 0; i < 25; i++ {
		seed = append(seed, [4]string{fmtID("l", i), "@alice", longText, "2026-12-10T10:00:00Z"})
	}
	db := drainWatchlistTestDB(t, dir, nil, seed) // empty watchlist: all candidates
	fake := &drainFakeLLM{}
	srv := httptest.NewServer(http.HandlerFunc(fake.handler))
	defer srv.Close()
	cfg := testCfg(srv.URL+"/{model}", "k1", "")
	eng := &search.Engine{DB: db, DataDir: dir}
	stats, err := Drain(eng, cfg, 40) // classifyLimit=38, shortsCap=18, reserve=20
	if err != nil {
		t.Fatalf("Drain err=%v", err)
	}
	countClassified := func(prefix string) int {
		var n int
		_ = db.Query("SELECT COUNT(*) FROM tweets WHERE tweet_id LIKE ? AND ai_class IS NOT NULL", func(st *sqlite.Stmt) error { n = int(st.ColumnInt64(0)); return nil }, prefix+"%")
		return n
	}
	shortsDone := countClassified("s")
	longsDone := countClassified("l")
	if shortsDone > 18 {
		t.Fatalf("shorts classified=%d want <=18 (reserve violated)", shortsDone)
	}
	if longsDone < 20 {
		t.Fatalf("longs classified=%d want >=20 reserved slots (stats=%v)", longsDone, stats)
	}
}

func fmtID(prefix string, i int) string {
	return prefix + string(rune('a'+i/10)) + string(rune('0'+i%10))
}

func TestBoxReserveFor(t *testing.T) {
	if got := boxReserveFor(25); got != 2 {
		t.Fatalf("reserve(25)=%d want 2", got)
	}
	if got := boxReserveFor(40); got != 2 {
		t.Fatalf("reserve(40)=%d want 2", got)
	}
	if got := boxReserveFor(9); got != 2 {
		t.Fatalf("reserve(9)=%d want 2", got)
	}
	if got := boxReserveFor(5); got != 2 {
		t.Fatalf("reserve(5)=%d want 2", got)
	}
	if got := boxReserveFor(4); got != 0 {
		t.Fatalf("reserve(4)=%d want 0", got)
	}
	if got := boxReserveFor(0); got != 0 {
		t.Fatalf("reserve(0)=%d want 0", got)
	}
}
