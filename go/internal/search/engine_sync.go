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
// Existing tweets are refreshed when the feed text is strictly longer, when thread/reply
// linkage arrives, or when engagement/media metrics changed (Wave 20 P1-4/P1-5).
// Article records (kind="article") upsert into articles + FTS + embeddings (P1-3).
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
			Kind             string          `json:"kind"`
			TweetID          string          `json:"tweet_id"`
			ID               string          `json:"id"`
			ArticleID        string          `json:"article_id"`
			Title            string          `json:"title"`
			Blocks           json.RawMessage `json:"blocks"`
			CoverURL         string          `json:"cover_url"`
			URL              string          `json:"url"`
			AuthorID         string          `json:"author_id"`
			AuthorHandle     string          `json:"author_handle"`
			AuthorName       string          `json:"author_name"`
			Text             string          `json:"text"`
			CleanText        string          `json:"clean_text"`
			RawText          string          `json:"raw_text"`
			PostedAt         string          `json:"posted_at"`
			PublishedAt      string          `json:"published_at"`
			Likes            int64           `json:"likes"`
			Replies          int64           `json:"replies"`
			Reposts          int64           `json:"reposts"`
			ThreadID         string          `json:"thread_id"`
			IsThreadRoot     bool            `json:"is_thread_root"`
			ReplyToTweetID   string          `json:"reply_to_tweet_id"`
			ReplyingToStatus string          `json:"replying_to_status"`
			QuoteTweetID     string          `json:"quote_tweet_id"`
			Media            json.RawMessage `json:"media"`
			MediaCount       int64           `json:"media_count"`
			ContentState     string          `json:"content_state"`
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

	type existingTweet struct {
		cleanLen int
		threadID string
		replyTo  string
		likes    int64
		replies  int64
		reposts  int64
		unread   int64
		authorID string
	}
	existing := make(map[string]existingTweet)
	_ = e.DB.Query("SELECT tweet_id, length(coalesce(clean_text,'')), coalesce(thread_id,''), coalesce(reply_to_tweet_id,''), coalesce(likes,0), coalesce(replies,0), coalesce(reposts,0), coalesce(unread_media,0), coalesce(author_id,'') FROM tweets", func(st *sqlite.Stmt) error {
		existing[st.ColumnText(0)] = existingTweet{
			cleanLen: int(st.ColumnInt64(1)), threadID: st.ColumnText(2), replyTo: st.ColumnText(3),
			likes: st.ColumnInt64(4), replies: st.ColumnInt64(5), reposts: st.ColumnInt64(6), unread: st.ColumnInt64(7), authorID: st.ColumnText(8),
		}
		return nil
	})
	existingArticles := make(map[string]int)
	existingByTweet := make(map[string]string)
	_ = e.DB.Query("SELECT article_id, length(coalesce(text,'')) FROM articles", func(st *sqlite.Stmt) error {
		existingArticles[st.ColumnText(0)] = int(st.ColumnInt64(1))
		return nil
	})
	_ = e.DB.Query("SELECT article_id, linked_tweet_id FROM articles WHERE linked_tweet_id IS NOT NULL AND linked_tweet_id!=''", func(st *sqlite.Stmt) error {
		existingByTweet[st.ColumnText(1)] = st.ColumnText(0)
		return nil
	})
	cloudMediaCount := func(raw json.RawMessage, declared int64) int64 {
		if len(raw) > 0 {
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
				if n > 0 {
					return n
				}
			}
		}
		if declared > 0 {
			return declared
		}
		return 0
	}

	saved, skipped, updated := 0, 0, 0
	articlesSaved, articlesUpdated, articlesSkipped := 0, 0, 0
	nowISO := time.Now().UTC().Format(time.RFC3339)
	for _, rec := range doc.Records {
		if rec.Kind == "article" {
			artID := strings.TrimSpace(rec.ArticleID)
			if artID == "" {
				articlesSkipped++
				continue
			}
			body := rec.Text
			if body == "" {
				body = rec.CleanText
			}
			if body == "" {
				body = rec.RawText
			}
			if body == "" && len(rec.Blocks) > 0 {
				var blocks []struct {
					Text string `json:"text"`
				}
				if json.Unmarshal(rec.Blocks, &blocks) == nil {
					var parts []string
					for _, b := range blocks {
						if strings.TrimSpace(b.Text) != "" {
							parts = append(parts, b.Text)
						}
					}
					body = strings.Join(parts, "\n")
				}
			}
			canonH := CanonicalHandle(rec.AuthorHandle)
			aid := rec.AuthorID
			if aid == "" && canonH != "" {
				aid = "author_" + strings.ToLower(strings.TrimPrefix(canonH, "@"))
			}
			pub := rec.PublishedAt
			if pub == "" {
				pub = rec.PostedAt
			}
			if pub == "" {
				pub = nowISO
			}
			var pts any
			if tm, perr := time.Parse(time.RFC3339, pub); perr == nil {
				pts = tm.Unix()
			}
			cstate := rec.ContentState
			if cstate == "" {
				cstate = "complete"
			}
			// Dedup by tweet_id: a Tier-2 row may already hold this article
			// under its tweet_id-keyed article_id; update it in place instead
			// of inserting a second row under the Fx article id.
			targetArtID := artID
			tweetKey := strings.TrimSpace(rec.TweetID)
			if tweetKey != "" {
				if byTweetID, ok := existingByTweet[tweetKey]; ok {
					targetArtID = byTweetID
				}
			}
			if exLen, existsArt := existingArticles[targetArtID]; existsArt && len(body) <= exLen {
				articlesSkipped++
				continue
			}
			// Resolve the canonical author_id BEFORE writing extra_vecs so the
			// vector row always carries the same author_id as articles/authors
			// (Wave 23: previously the vec was written with the unresolved,
			// possibly synthetic aid and only then re-pointed at the authors row).
			if canonH != "" {
				aid = e.upsertCloudAuthor(aid, canonH, rec.AuthorName, nowISO)
			}
			var modelName any
			if vec, ok := e.EmbedText(body); ok && strings.TrimSpace(body) != "" {
				_, _ = e.DB.ExecArgs("INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
					"article:"+targetArtID, "article", aid, pts, embed.EncodeVec(vec))
				modelName = "all-MiniLM-L6-v2"
			}
			rawArt := rec.RawText
			if rawArt == "" {
				rawArt = body
			}
			_, _ = e.DB.ExecArgs(
				"INSERT OR REPLACE INTO articles(article_id,url,linked_tweet_id,author_id,title,author_handle,author_name,raw_text,text,published_at,published_ts,collected_at,content_state,model_name) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
				targetArtID, rec.URL, nullableStr(tweetKey), aid, rec.Title, canonH, rec.AuthorName, rawArt, body, pub, pts, nowISO, cstate, modelName,
			)
			if body != "" {
				if _, existsArt := existingArticles[targetArtID]; existsArt {
					_, _ = e.DB.ExecArgs("DELETE FROM fts WHERE kind='article' AND ext_id=?", targetArtID)
				}
				_, _ = e.DB.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('article', ?, ?, ?, ?)", targetArtID, rec.Title, canonH, rec.Title+"\n"+body)
			}
			if _, existsArt := existingArticles[targetArtID]; existsArt {
				articlesUpdated++
			} else {
				articlesSaved++
			}
			existingArticles[targetArtID] = len(body)
			if tweetKey != "" {
				existingByTweet[tweetKey] = targetArtID
			}
			continue
		}
		tid := strings.TrimSpace(rec.TweetID)
		if tid == "" {
			tid = strings.TrimSpace(rec.ID)
		}
		if tid == "" {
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
		canonH := CanonicalHandle(rec.AuthorHandle)
		authorHandle := canonH
		if authorHandle == "" {
			authorHandle = rec.AuthorHandle
		}
		aid := rec.AuthorID
		if aid == "" && authorHandle != "" {
			aid = "x:" + strings.ToLower(strings.TrimPrefix(authorHandle, "@"))
		}
		replyTo := rec.ReplyToTweetID
		if replyTo == "" {
			replyTo = rec.ReplyingToStatus
		}
		mediaCount := cloudMediaCount(rec.Media, rec.MediaCount)
		spansJSON, _ := json.Marshal([]map[string]any{{"text": txt}})
		if ex, exists := existing[tid]; exists {
			longer := len(txt) > ex.cleanLen
			needsThread := (ex.threadID == "" && rec.ThreadID != "") || (ex.replyTo == "" && replyTo != "")
			metricsChanged := ex.likes != rec.Likes || ex.replies != rec.Replies || ex.reposts != rec.Reposts || ex.unread != mediaCount
			if !longer && !needsThread && !metricsChanged {
				skipped++
				continue
			}
			// Resolve canonical author_id BEFORE any extra_vecs write (Wave 23):
			// the vec row must carry the same author_id the tweet row ends up
			// with, i.e. the authors-table id for this normalized handle.
			if authorHandle != "" {
				aid = e.upsertCloudAuthor(aid, authorHandle, rec.AuthorName, nowISO)
			}
			if aid == "" {
				aid = ex.authorID
			}
			_, _ = e.DB.ExecArgs(
				"UPDATE tweets SET url=CASE WHEN COALESCE(url,'')='' THEN ? ELSE url END, author_id=?, author_handle=?, raw_text=CASE WHEN length(?)>length(coalesce(clean_text,'')) THEN ? ELSE raw_text END, clean_text=CASE WHEN length(?)>length(coalesce(clean_text,'')) THEN ? ELSE clean_text END, likes=?, replies=?, reposts=?, thread_id=COALESCE(NULLIF(?,'') ,thread_id), reply_to_tweet_id=COALESCE(NULLIF(?,'') ,reply_to_tweet_id), quote_tweet_id=COALESCE(NULLIF(?,'') ,quote_tweet_id), unread_media=? WHERE tweet_id=?",
				rec.URL, aid, authorHandle, txt, rawTxt, txt, txt, rec.Likes, rec.Replies, rec.Reposts, rec.ThreadID, replyTo, rec.QuoteTweetID, mediaCount, tid,
			)
			// Substantially longer text invalidates the old classification:
			// drain-llm selects ai_class IS NULL, so reset it (and ai_done_at)
			// to force reclassification on the full untruncated text.
			if longer && len(txt) > ex.cleanLen+40 {
				_, _ = e.DB.ExecArgs("UPDATE tweets SET ai_class=NULL, ai_done_at=NULL WHERE tweet_id=?", tid)
			}
			if longer {
				_, _ = e.DB.ExecArgs("UPDATE tweets SET chunk_spans=? WHERE tweet_id=?", string(spansJSON), tid)
				_, _ = e.DB.ExecArgs("DELETE FROM fts WHERE kind='tweet' AND ext_id=?", tid)
				if txt != "" {
					_, _ = e.DB.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)", tid, authorHandle, txt)
					if vec, ok := e.EmbedText(txt); ok {
						_, _ = e.DB.ExecArgs("INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
							"tweet:"+tid, "tweet", aid, pts, embed.EncodeVec(vec))
					}
				}
			}
			newEntry := ex
			newEntry.authorID = aid
			if longer {
				newEntry.cleanLen = len(txt)
			}
			if rec.ThreadID != "" {
				newEntry.threadID = rec.ThreadID
			}
			if replyTo != "" {
				newEntry.replyTo = replyTo
			}
			newEntry.likes, newEntry.replies, newEntry.reposts, newEntry.unread = rec.Likes, rec.Replies, rec.Reposts, mediaCount
			existing[tid] = newEntry
			updated++
			continue
		}
		if authorHandle != "" {
			aid = e.upsertCloudAuthor(aid, authorHandle, rec.AuthorName, nowISO)
		}
		_, err := e.DB.ExecArgs(
			"INSERT OR IGNORE INTO tweets(tweet_id,url,author_id,author_handle,author_name,raw_text,clean_text,posted_at,posted_ts,collected_at,likes,replies,reposts,thread_id,is_thread_root,reply_to_tweet_id,quote_tweet_id,content_state,chunk_spans,unread_media) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
			tid, rec.URL, aid, authorHandle, rec.AuthorName, rawTxt, txt, rec.PostedAt, pts, nowISO,
			rec.Likes, rec.Replies, rec.Reposts, nullableStr(rec.ThreadID), rec.IsThreadRoot, nullableStr(replyTo), nullableStr(rec.QuoteTweetID), cstate, string(spansJSON), mediaCount,
		)
		if err != nil {
			continue
		}
		if txt != "" {
			_, _ = e.DB.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)", tid, authorHandle, txt)
			if vec, ok := e.EmbedText(txt); ok {
				_, _ = e.DB.ExecArgs(
					"INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
					"tweet:"+tid, "tweet", aid, pts, embed.EncodeVec(vec),
				)
			}
		}
		existing[tid] = existingTweet{cleanLen: len(txt), threadID: rec.ThreadID, replyTo: replyTo, likes: rec.Likes, replies: rec.Replies, reposts: rec.Reposts, unread: mediaCount, authorID: aid}
		saved++
	}
	return map[string]any{
		"fetched":          len(doc.Records),
		"skipped_existing": skipped,
		"saved":            saved,
		"updated":          updated,
		"articles_saved":   articlesSaved,
		"articles_updated": articlesUpdated,
		"articles_skipped": articlesSkipped,
		"elapsed_ms":       float64(time.Since(started).Milliseconds()),
		"source_url":       srcLabel,
	}, nil
}

// upsertCloudAuthor resolves the authors-table row for a cloud-ingested
// handle (Wave 20E): if a row already exists for the normalized handle, its
// author_id is reused (and a missing display name filled) instead of
// inserting a second synthetic cloud row, which previously caused spurious
// AMBIGUOUS_AUTHOR results (Tier-2 numeric id + cloud x: id for one person).
// Preference among any pre-existing duplicates: non-cloud-scheme ids first
// (not "x:"/"cloud_"), then earliest first_seen_at.
func (e *Engine) upsertCloudAuthor(aid, canonH, authorName, nowISO string) string {
	norm := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(canonH), "@"))
	if norm == "" {
		return aid
	}
	var existingID, existingName string
	_ = e.DB.Query("SELECT author_id, COALESCE(name,'') FROM authors WHERE LOWER(LTRIM(handle,'@'))=? ORDER BY CASE WHEN author_id LIKE 'x:%' OR author_id LIKE 'cloud_%' THEN 1 ELSE 0 END, first_seen_at ASC LIMIT 1",
		func(st *sqlite.Stmt) error {
			existingID = st.ColumnText(0)
			existingName = st.ColumnText(1)
			return nil
		}, norm)
	if existingID != "" {
		if strings.TrimSpace(existingName) == "" && strings.TrimSpace(authorName) != "" {
			_, _ = e.DB.ExecArgs("UPDATE authors SET name=? WHERE author_id=?", authorName, existingID)
		}
		_, _ = e.DB.ExecArgs("UPDATE authors SET last_seen_at=? WHERE author_id=?", nowISO, existingID)
		return existingID
	}
	if aid == "" {
		aid = "x:" + norm
	}
	_, _ = e.DB.ExecArgs("INSERT OR REPLACE INTO authors(author_id,platform,handle,name,aliases,first_seen_at,last_seen_at) VALUES (?,'x',?,?,'[]',?,?)",
		aid, canonH, authorName, nowISO, nowISO)
	return aid
}
