//go:build !ti_mcp

package search

import (
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"syscall"
	"time"

	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/sqlite"
)

// SyncCloud fetches cloud-x-feed JSON (or local feedPath), inserts missing tweets into SQLite,
// updates FTS5, and stores MiniLM embeddings into extra_vecs so newly synced tweets are immediately searchable.
func (e *Engine) SyncCloud(feedURL, feedPath string) (map[string]any, error) {
	started := time.Now()
	if feedURL == "" {
		feedURL = DefaultFeed
	}
	var raw []byte
	var srcLabel string
	var err error
	if feedPath != "" {
		srcLabel = feedPath
		raw, err = os.ReadFile(feedPath)
	} else {
		srcLabel = feedURL
		cmd := exec.Command("curl.exe", "-fsSL", "--max-time", "20", "-A", "tweet-intelligence-core/2.0-go", feedURL)
		cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: 0x08000000, HideWindow: true}
		raw, err = cmd.Output()
		if err != nil {
			err = fmt.Errorf("curl fetch %s: %w", feedURL, err)
		}
	}
	if err != nil {
		msg := err.Error()
		if len(msg) > 300 {
			msg = msg[:300]
		}
		return map[string]any{
			"fetched": 0, "skipped_existing": 0, "saved": 0, "updated": 0,
			"elapsed_ms": float64(time.Since(started).Milliseconds()),
			"source_url": srcLabel, "error": msg,
		}, nil
	}

	var doc struct {
		Records []struct {
			TweetID      string `json:"tweet_id"`
			ID           string `json:"id"`
			URL          string `json:"url"`
			AuthorID     string `json:"author_id"`
			AuthorHandle string `json:"author_handle"`
			AuthorName   string `json:"author_name"`
			Text         string `json:"text"`
			CleanText    string `json:"clean_text"`
			RawText      string `json:"raw_text"`
			PostedAt     string `json:"posted_at"`
			Likes        int64  `json:"likes"`
			Replies      int64  `json:"replies"`
			Reposts      int64  `json:"reposts"`
			ThreadID     string `json:"thread_id"`
			ContentState string `json:"content_state"`
		} `json:"records"`
	}
	if err := json.Unmarshal(raw, &doc); err != nil {
		return map[string]any{
			"fetched": 0, "skipped_existing": 0, "saved": 0, "updated": 0,
			"elapsed_ms": float64(time.Since(started).Milliseconds()),
			"source_url": srcLabel, "error": err.Error(),
		}, nil
	}

	_, _ = e.DB.ExecArgs(`CREATE TABLE IF NOT EXISTS extra_vecs (
		source TEXT PRIMARY KEY,
		kind TEXT NOT NULL,
		author_id TEXT,
		date_ts INTEGER,
		vec BLOB NOT NULL
	)`)

	existing := make(map[string]bool)
	_ = e.DB.Query("SELECT tweet_id FROM tweets", func(st *sqlite.Stmt) error {
		existing[st.ColumnText(0)] = true
		return nil
	})

	saved, skipped := 0, 0
	for _, rec := range doc.Records {
		tid := strings.TrimSpace(rec.TweetID)
		if tid == "" {
			tid = strings.TrimSpace(rec.ID)
		}
		if tid == "" {
			continue
		}
		if existing[tid] {
			skipped++
			continue
		}
		txt := rec.CleanText
		if txt == "" {
			txt = rec.Text
		}
		if txt == "" {
			txt = rec.RawText
		}
		rawTxt := rec.RawText
		if rawTxt == "" {
			rawTxt = txt
		}
		cstate := rec.ContentState
		if cstate == "" {
			cstate = "complete"
		}
		var pts any
		if rec.PostedAt != "" {
			if tm, perr := time.Parse(time.RFC3339, rec.PostedAt); perr == nil {
				pts = tm.Unix()
			}
		}
		aid := rec.AuthorID
		if aid == "" && rec.AuthorHandle != "" {
			aid = "x:" + strings.ToLower(strings.TrimPrefix(rec.AuthorHandle, "@"))
		}
		spansJSON, _ := json.Marshal([]map[string]any{{"text": txt}})
		_, err := e.DB.ExecArgs(
			"INSERT OR IGNORE INTO tweets(tweet_id,url,author_id,author_handle,author_name,raw_text,clean_text,posted_at,posted_ts,collected_at,likes,replies,reposts,thread_id,content_state,chunk_spans) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
			tid, rec.URL, aid, rec.AuthorHandle, rec.AuthorName, rawTxt, txt, rec.PostedAt, pts, time.Now().UTC().Format(time.RFC3339),
			rec.Likes, rec.Replies, rec.Reposts, nullableStr(rec.ThreadID), cstate, string(spansJSON),
		)
		if err != nil {
			continue
		}
		if txt != "" {
			_, _ = e.DB.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)", tid, rec.AuthorHandle, txt)
			if e.MLM != nil {
				vec := e.MLM.Embed(txt)
				_, _ = e.DB.ExecArgs(
					"INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
					"tweet:"+tid, "tweet", aid, pts, embed.EncodeVec(vec),
				)
			}
		}
		existing[tid] = true
		saved++
	}
	return map[string]any{
		"fetched":          len(doc.Records),
		"skipped_existing": skipped,
		"saved":            saved,
		"updated":          0,
		"elapsed_ms":       float64(time.Since(started).Milliseconds()),
		"source_url":       srcLabel,
	}, nil
}
