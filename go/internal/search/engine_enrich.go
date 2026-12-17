//go:build !ti_mcp

package search

import (
	"bytes"
	"encoding/json"
	"fmt"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// Wave 23: bounded FxEmbed enrichment for truncated tweets and dangling quote
// parents. Deliberately opens SQLite DIRECTLY (no Engine/IVF load, no MiniLM
// weights) and fetches via curl.exe, so Peak WS/Private stays < 25 MiB and the
// binary keeps 0 net/http + 0 crypto/* deps. Embeddings for rows written here
// are produced by the next sync-cloud pass; text/article/quote completeness
// (the truncation/dangling defect class) is fixed immediately.

const enrichUA = "tweet-intelligence-enrich/1.0 (+https://github.com/BharatOk/tweet-intelligence)"

type flexID string

func (f *flexID) UnmarshalJSON(b []byte) error {
	s := strings.TrimSpace(string(b))
	if s == "" || s == "null" {
		*f = ""
		return nil
	}
	s = strings.Trim(s, "\"")
	if strings.EqualFold(strings.TrimSpace(s), "null") {
		*f = ""
		return nil
	}
	*f = flexID(s)
	return nil
}

type flexText struct{ Text string }

func (t *flexText) UnmarshalJSON(b []byte) error {
	b = bytes.TrimSpace(b)
	if len(b) == 0 || string(b) == "null" {
		return nil
	}
	if b[0] == '"' {
		var s string
		if err := json.Unmarshal(b, &s); err == nil {
			t.Text = s
		}
		return nil
	}
	var obj struct {
		Text string `json:"text"`
	}
	_ = json.Unmarshal(b, &obj)
	t.Text = obj.Text
	return nil
}

type fxAuthor struct {
	ID         flexID `json:"id"`
	ScreenName string `json:"screen_name"`
	Name       string `json:"name"`
}

type fxArticle struct {
	ID         flexID          `json:"id"`
	Title      string          `json:"title"`
	Content    json.RawMessage `json:"content"`
	CoverMedia json.RawMessage `json:"cover_media"`
}

type fxTweet struct {
	ID                flexID          `json:"id"`
	Text              string          `json:"text"`
	NoteTweet         *flexText       `json:"note_tweet"`
	RawText           *flexText       `json:"raw_text"`
	URL               string          `json:"url"`
	Likes             int64           `json:"likes"`
	Replies           int64           `json:"replies"`
	Retweets          int64           `json:"retweets"`
	CreatedTimestamp  int64           `json:"created_timestamp"`
	Author            fxAuthor        `json:"author"`
	Quote             *fxTweet        `json:"quote"`
	QuotedStatusIDStr string          `json:"quoted_status_id_str"`
	Article           *fxArticle      `json:"article"`
	Media             json.RawMessage `json:"media"`
	ReplyingTo        string          `json:"replying_to"`
	ReplyingToStatus  flexID          `json:"replying_to_status"`
}

func fxTweetText(t *fxTweet) string {
	if t == nil {
		return ""
	}
	if t.NoteTweet != nil && t.NoteTweet.Text != "" {
		return t.NoteTweet.Text
	}
	if t.Text != "" {
		return t.Text
	}
	if t.RawText != nil {
		return t.RawText.Text
	}
	return ""
}

func fxMediaCount(raw json.RawMessage) int64 {
	if len(raw) == 0 {
		return 0
	}
	var arr []any
	if json.Unmarshal(raw, &arr) == nil {
		return int64(len(arr))
	}
	var m map[string]any
	if json.Unmarshal(raw, &m) == nil {
		var n int64
		for _, v := range m {
			if a, ok := v.([]any); ok {
				n += int64(len(a))
			}
		}
		return n
	}
	return 0
}

func fxCoverURL(raw json.RawMessage) string {
	if len(raw) == 0 {
		return ""
	}
	var v any
	if json.Unmarshal(raw, &v) != nil {
		return ""
	}
	return findCoverAny(v, 0)
}

func findCoverAny(obj any, depth int) string {
	if depth > 6 {
		return ""
	}
	switch o := obj.(type) {
	case map[string]any:
		for _, k := range []string{"original_img_url", "url", "media_url_https"} {
			if s, ok := o[k].(string); ok && strings.HasPrefix(s, "http") {
				return s
			}
		}
		for _, v := range o {
			if r := findCoverAny(v, depth+1); r != "" {
				return r
			}
		}
	case []any:
		for _, v := range o {
			if r := findCoverAny(v, depth+1); r != "" {
				return r
			}
		}
	}
	return ""
}

func fxArticleBody(a *fxArticle) (string, json.RawMessage) {
	if a == nil || len(a.Content) == 0 {
		return "", nil
	}
	var content struct {
		Blocks []struct {
			Text string `json:"text"`
		} `json:"blocks"`
	}
	if json.Unmarshal(a.Content, &content) != nil {
		return "", nil
	}
	var parts []string
	for _, b := range content.Blocks {
		if strings.TrimSpace(b.Text) != "" {
			parts = append(parts, b.Text)
		}
	}
	return strings.Join(parts, "\n"), a.Content
}

var fetchFxTweetFn = fetchFxTweet

func fetchFxTweet(tweetID string) (*fxTweet, int) {
	// Returns (tweet, httpStatusClass): 200 ok, 404 deleted, 0 other failure.
	cmd := exec.Command("curl.exe", "-fsSL", "--max-time", "20", "-A", enrichUA,
		"https://api.fxtwitter.com/status/"+tweetID)
	cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: 0x08000000, HideWindow: true}
	var stderrBuf bytes.Buffer
	cmd.Stderr = &stderrBuf
	out, err := cmd.Output()
	if err != nil {
		if strings.Contains(stderrBuf.String(), "404") {
			return nil, 404
		}
		return nil, 0
	}
	var payload struct {
		Tweet fxTweet `json:"tweet"`
	}
	if json.Unmarshal(out, &payload) != nil || string(payload.Tweet.ID) == "" {
		return nil, 0
	}
	return &payload.Tweet, 200
}

// reconcileExtraVecs rewrites extra_vecs.author_id from the owning
// tweets/articles row wherever they disagree. Returns (mismatchesBefore,
// rowsFixed). Orphan vec rows (no owning row) are left untouched and counted
// separately by callers.
func reconcileExtraVecs(db *sqlite.DB) (int64, int64) {
	count := func(sql string) int64 {
		var n int64
		_ = db.Query(sql, func(st *sqlite.Stmt) error {
			n = st.ColumnInt64(0)
			return nil
		})
		return n
	}
	before := count(`SELECT
		(SELECT COUNT(*) FROM extra_vecs v JOIN tweets t ON v.source='tweet:'||t.tweet_id WHERE v.author_id IS NOT t.author_id)
		+ (SELECT COUNT(*) FROM extra_vecs v JOIN articles a ON v.source='article:'||a.article_id WHERE v.author_id IS NOT a.author_id)`)
	n1, _ := db.ExecArgs(`UPDATE extra_vecs SET author_id=(SELECT t.author_id FROM tweets t WHERE extra_vecs.source='tweet:'||t.tweet_id)
		WHERE kind='tweet' AND EXISTS (SELECT 1 FROM tweets t WHERE extra_vecs.source='tweet:'||t.tweet_id)
		AND author_id IS NOT (SELECT t.author_id FROM tweets t WHERE extra_vecs.source='tweet:'||t.tweet_id)`)
	n2, _ := db.ExecArgs(`UPDATE extra_vecs SET author_id=(SELECT a.author_id FROM articles a WHERE extra_vecs.source='article:'||a.article_id)
		WHERE kind='article' AND EXISTS (SELECT 1 FROM articles a WHERE extra_vecs.source='article:'||a.article_id)
		AND author_id IS NOT (SELECT a.author_id FROM articles a WHERE extra_vecs.source='article:'||a.article_id)`)
	return before, n1 + n2
}

// EnrichIncomplete is the engine behind `ti-core.exe enrich-incomplete`.
func EnrichIncomplete(dataDir string, limit int) (map[string]any, error) {
	started := time.Now()
	if limit <= 0 {
		limit = 20
	}
	dbPath := filepath.Join(dataDir, "ti.sqlite")
	var db *sqlite.DB
	var err error
	backoffs := []time.Duration{500 * time.Millisecond, 1 * time.Second, 2 * time.Second, 3 * time.Second, 4 * time.Second}
	for attempt := 0; attempt <= len(backoffs); attempt++ {
		db, err = sqlite.Open(dbPath, false)
		if err == nil {
			break
		}
		low := strings.ToLower(err.Error())
		if attempt == len(backoffs) || (!strings.Contains(low, "busy") && !strings.Contains(low, "locked")) {
			return nil, err
		}
		time.Sleep(backoffs[attempt])
	}
	defer db.Close()
	_ = db.Exec("PRAGMA busy_timeout=15000")
	eng := &Engine{DB: db}
	nowISO := time.Now().UTC().Format(time.RFC3339)

	_, _ = db.ExecArgs(`CREATE TABLE IF NOT EXISTS enrich_deleted_404 (tweet_id TEXT PRIMARY KEY, marked_at TEXT)`)
	mismatchBefore, vecFixed := reconcileExtraVecs(db)

	type candidate struct {
		id   string
		kind string // "quote" (missing parent id) | "tweet" (existing row to enrich)
	}
	var cands []candidate
	seenCand := map[string]bool{}
	addCand := func(id, kind string) {
		if id == "" || seenCand[kind+":"+id] || len(cands) >= limit {
			return
		}
		seenCand[kind+":"+id] = true
		cands = append(cands, candidate{id, kind})
	}
	var wlCount int64
	_ = db.Query(`SELECT COUNT(*) FROM watchlist`, func(st *sqlite.Stmt) error {
		wlCount = st.ColumnInt64(0)
		return nil
	})
	wlGate := ""
	if wlCount > 0 {
		wlGate = " AND lower(ltrim(COALESCE(author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
	}
	// 1) Dangling quote parents first (strictly gated to watchlist tweets so non-WL chains never pull strays).
	_ = db.Query(`SELECT DISTINCT quote_tweet_id FROM tweets
		WHERE quote_tweet_id IS NOT NULL AND trim(quote_tweet_id) != '' AND lower(trim(quote_tweet_id)) != 'null'
		AND quote_tweet_id NOT IN (SELECT tweet_id FROM tweets)
		AND quote_tweet_id NOT IN (SELECT tweet_id FROM enrich_deleted_404)`+wlGate+`
		ORDER BY quote_tweet_id DESC`, func(st *sqlite.Stmt) error {
		addCand(st.ColumnText(0), "quote")
		return nil
	})
	// 2) Truncated / partial watchlist tweets (content_state='partial', or ellipsis + trailing t.co near-280 compat text).
	_ = db.Query(`SELECT tweet_id FROM tweets
		WHERE COALESCE(content_state,'') != 'deleted_404'
		AND tweet_id NOT IN (SELECT tweet_id FROM enrich_deleted_404)
		AND (content_state = 'partial'
		   OR (clean_text LIKE '%…%' AND clean_text LIKE '%https://t.co/%' AND length(clean_text) >= 250))`+wlGate+`
		ORDER BY posted_ts DESC`, func(st *sqlite.Stmt) error {
		addCand(st.ColumnText(0), "tweet")
		return nil
	})
	// 3) Article-link-only watchlist tweets with no article row yet.
	_ = db.Query(`SELECT tweet_id FROM tweets
		WHERE COALESCE(content_state,'') != 'deleted_404'
		AND tweet_id NOT IN (SELECT tweet_id FROM enrich_deleted_404)
		AND clean_text LIKE 'https://x.com/i/article/%'
		AND NOT EXISTS (SELECT 1 FROM articles WHERE linked_tweet_id=tweets.tweet_id)`+wlGate+`
		ORDER BY posted_ts DESC`, func(st *sqlite.Stmt) error {
		addCand(st.ColumnText(0), "tweet")
		return nil
	})

	stats := map[string]any{
		"candidates":             len(cands),
		"fetched_ok":             0,
		"deleted_404":            0,
		"fetch_failed":           0,
		"tweets_inserted":        0,
		"tweets_updated":         0,
		"articles_inserted":      0,
		"quote_parents_inserted": 0,
		"vec_mismatches_before":  mismatchBefore,
		"vec_rows_fixed":         vecFixed,
	}

	insertArticle := func(t *fxTweet, aid, canonH string) {
		if t == nil || t.Article == nil || string(t.Article.ID) == "" {
			return
		}
		body, blocks := fxArticleBody(t.Article)
		if body == "" {
			return
		}
		var exists int64
		_ = db.Query("SELECT 1 FROM articles WHERE article_id=? LIMIT 1", func(st *sqlite.Stmt) error {
			exists = 1
			return nil
		}, string(t.Article.ID))
		pub := ""
		var pts any
		if t.CreatedTimestamp > 0 {
			tm := time.Unix(t.CreatedTimestamp, 0).UTC()
			pub = tm.Format(time.RFC3339)
			pts = t.CreatedTimestamp
		}
		if pub == "" {
			pub = nowISO
		}
		url := t.URL
		if url == "" {
			url = "https://x.com/" + canonH + "/status/" + string(t.ID)
		}
		_ = blocks
		_, _ = db.ExecArgs("INSERT OR REPLACE INTO articles(article_id,url,linked_tweet_id,author_id,title,author_handle,author_name,raw_text,text,published_at,published_ts,collected_at,content_state,model_name) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
			string(t.Article.ID), url, string(t.ID), aid, t.Article.Title, canonH, t.Author.Name, body, body, pub, pts, nowISO, "complete", nil)
		if exists == 0 {
			_, _ = db.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('article', ?, ?, ?, ?)",
				string(t.Article.ID), t.Article.Title, canonH, t.Article.Title+"\n"+body)
			stats["articles_inserted"] = stats["articles_inserted"].(int) + 1
		}
	}

	var insertTweet func(t *fxTweet) bool
	insertTweet = func(t *fxTweet) bool {
		if t == nil || string(t.ID) == "" {
			return false
		}
		text := fxTweetText(t)
		if text == "" {
			return false
		}
		canonH := CanonicalHandle(t.Author.ScreenName)
		aid := string(t.Author.ID)
		if aid == "" && canonH != "" {
			aid = "x:" + strings.ToLower(strings.TrimPrefix(canonH, "@"))
		}
		if canonH != "" {
			aid = eng.upsertCloudAuthor(aid, canonH, t.Author.Name, nowISO)
		}
		quoteID := t.QuotedStatusIDStr
		if quoteID == "" && t.Quote != nil {
			quoteID = string(t.Quote.ID)
		}
		replyTo := string(t.ReplyingToStatus)
		isSelf := replyTo != "" && strings.EqualFold(strings.TrimPrefix(t.ReplyingTo, "@"), strings.TrimPrefix(t.Author.ScreenName, "@"))
		var threadID any
		if isSelf {
			threadID = replyTo
		}
		url := t.URL
		if url == "" {
			url = "https://x.com/" + strings.TrimPrefix(canonH, "@") + "/status/" + string(t.ID)
		}
		postAt := ""
		var pts any
		if t.CreatedTimestamp > 0 {
			postAt = time.Unix(t.CreatedTimestamp, 0).UTC().Format(time.RFC3339)
			pts = t.CreatedTimestamp
		}
		spansJSON, _ := json.Marshal([]map[string]any{{"text": text}})
		_, _ = db.ExecArgs("INSERT OR IGNORE INTO tweets(tweet_id,url,author_id,author_handle,author_name,raw_text,clean_text,posted_at,posted_ts,collected_at,likes,replies,reposts,thread_id,is_thread_root,reply_to_tweet_id,quote_tweet_id,content_state,chunk_spans,unread_media) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
			string(t.ID), url, aid, canonH, t.Author.Name, text, text, postAt, pts, nowISO,
			t.Likes, t.Replies, t.Retweets, threadID, false, nullableStr(replyTo), nullableStr(quoteID), "complete", string(spansJSON), fxMediaCount(t.Media))
		_, _ = db.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) SELECT 'tweet', ?, '', ?, ? WHERE NOT EXISTS (SELECT 1 FROM fts WHERE kind='tweet' AND ext_id=?)",
			string(t.ID), canonH, text, string(t.ID))
		insertArticle(t, aid, canonH)
		// Embedded quoted tweet inside the payload is a free quote parent.
		if t.Quote != nil && string(t.Quote.ID) != "" {
			var qExists int64
			_ = db.Query("SELECT 1 FROM tweets WHERE tweet_id=? LIMIT 1", func(st *sqlite.Stmt) error {
				qExists = 1
				return nil
			}, string(t.Quote.ID))
			if qExists == 0 && insertTweet(t.Quote) {
				stats["quote_parents_inserted"] = stats["quote_parents_inserted"].(int) + 1
			}
		}
		return true
	}

	enrichExisting := func(tweetID string, t *fxTweet) {
		if t == nil {
			return
		}
		text := fxTweetText(t)
		var curLen int64
		var quoteID string
		_ = db.Query("SELECT length(coalesce(clean_text,'')), coalesce(quote_tweet_id,'') FROM tweets WHERE tweet_id=?", func(st *sqlite.Stmt) error {
			curLen = st.ColumnInt64(0)
			quoteID = st.ColumnText(1)
			return nil
		}, tweetID)
		if text != "" && int64(len(text)) > curLen {
			growth := int64(len(text)) - curLen
			spansJSON, _ := json.Marshal([]map[string]any{{"text": text}})
			newState := "complete"
			if isTruncatedTweetStub(text) {
				newState = "partial"
			}
			_, _ = db.ExecArgs("UPDATE tweets SET raw_text=?, clean_text=?, chunk_spans=?, content_state=?, model_name=NULL WHERE tweet_id=?", text, text, string(spansJSON), newState, tweetID)
			_, _ = db.ExecArgs("DELETE FROM extra_vecs WHERE kind='tweet' AND source=?", "tweet:"+tweetID)
			var ftsRids []int64
			_ = db.Query("SELECT rowid FROM fts WHERE ext_id=? AND kind='tweet'", func(st *sqlite.Stmt) error {
				ftsRids = append(ftsRids, st.ColumnInt64(0))
				return nil
			}, tweetID)
			for _, rid := range ftsRids {
				_, _ = db.ExecArgs("DELETE FROM fts WHERE rowid=?", rid)
			}
			var authorHandle string
			_ = db.Query("SELECT coalesce(author_handle,'') FROM tweets WHERE tweet_id=?", func(st *sqlite.Stmt) error {
				authorHandle = st.ColumnText(0)
				return nil
			}, tweetID)
			ftsBody := text + TweetMediaFTSText(db, tweetID)
			_, _ = db.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)", tweetID, authorHandle, ftsBody)
			if growth > 40 {
				_, _ = db.ExecArgs("UPDATE tweets SET ai_class=NULL, ai_done_at=NULL WHERE tweet_id=?", tweetID)
			}
			stats["tweets_updated"] = stats["tweets_updated"].(int) + 1
		}
		// Article body for article-link-only rows / article-bearing tweets.
		if t.Article != nil && string(t.Article.ID) != "" {
			canonH := CanonicalHandle(t.Author.ScreenName)
			var aid string
			_ = db.Query("SELECT coalesce(author_id,'') FROM tweets WHERE tweet_id=?", func(st *sqlite.Stmt) error {
				aid = st.ColumnText(0)
				return nil
			}, tweetID)
			insertArticle(t, aid, canonH)
		}
		// Missing quote parent of the enriched tweet itself.
		qid := quoteID
		if qid == "" && t.Quote != nil {
			qid = string(t.Quote.ID)
		}
		if qid != "" {
			var qExists int64
			_ = db.Query("SELECT 1 FROM tweets WHERE tweet_id=? LIMIT 1", func(st *sqlite.Stmt) error {
				qExists = 1
				return nil
			}, qid)
			if qExists == 0 {
				if qt, code := fetchFxTweetFn(qid); code == 200 {
					if insertTweet(qt) {
						stats["quote_parents_inserted"] = stats["quote_parents_inserted"].(int) + 1
					}
				} else if code == 404 {
					_, _ = db.ExecArgs(`INSERT OR REPLACE INTO enrich_deleted_404(tweet_id, marked_at) VALUES (?, ?)`, qid, nowISO)
					stats["deleted_404"] = stats["deleted_404"].(int) + 1
				}
			}
		}
	}

	for _, c := range cands {
		t, code := fetchFxTweetFn(c.id)
		if code == 404 {
			_, _ = db.ExecArgs(`INSERT OR REPLACE INTO enrich_deleted_404(tweet_id, marked_at) VALUES (?, ?)`, c.id, nowISO)
			if c.kind == "tweet" {
				_, _ = db.ExecArgs(`UPDATE tweets SET content_state='deleted_404' WHERE tweet_id=?`, c.id)
			}
			stats["deleted_404"] = stats["deleted_404"].(int) + 1
			continue
		}
		if code != 200 || t == nil {
			stats["fetch_failed"] = stats["fetch_failed"].(int) + 1
			continue
		}
		stats["fetched_ok"] = stats["fetched_ok"].(int) + 1
		if c.kind == "quote" {
			if insertTweet(t) {
				stats["tweets_inserted"] = stats["tweets_inserted"].(int) + 1
			}
		} else {
			enrichExisting(c.id, t)
		}
	}

	mismatchAfter, _ := reconcileExtraVecs(db)
	stats["vec_mismatches_after"] = mismatchAfter
	stats["elapsed_ms"] = float64(time.Since(started).Milliseconds())
	stats["source"] = "fxtwitter"

	// Record runs row for enrich_incomplete observability (Wave 69 P1-2).
	finNow := time.Now().UTC()
	rid := fmt.Sprintf("run_%s_%03d_enrich", finNow.Format("20060102_150405"), finNow.Nanosecond()/1e6)
	fetchedOK, _ := stats["fetched_ok"].(int)
	fetchFailed, _ := stats["fetch_failed"].(int)
	runStatus := "success"
	var errsVal any
	if fetchFailed > 0 {
		if fetchedOK == 0 {
			runStatus = "failed"
		} else {
			runStatus = "partial"
		}
		if eb, merr := json.Marshal([]map[string]any{{"source": "enrich_incomplete", "code": "ENRICH_FETCH_FAILED", "failed": fetchFailed}}); merr == nil {
			errsVal = string(eb)
		}
	}
	cntJSON, _ := json.Marshal(stats)
	_, _ = db.ExecArgs(
		`INSERT OR IGNORE INTO runs(run_id, source, trigger, relevant_date, status, started_at, finished_at, counts, errors) VALUES (?,?,?,?,?,?,?,?,?)`,
		rid, "x", "enrich_incomplete", started.UTC().Format("2006-01-02"), runStatus,
		started.UTC().Format(time.RFC3339), finNow.Format(time.RFC3339), string(cntJSON), errsVal)
	stats["run_id"] = rid
	return stats, nil
}
