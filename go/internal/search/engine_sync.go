//go:build !ti_mcp

package search

import (
	"encoding/json"
	"fmt"
	"html"
	"os"
	"os/exec"
	"path/filepath"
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
var syncProgress = os.Getenv("TI_SYNC_PROGRESS") == "1"

func syncLogf(started time.Time, format string, args ...any) {
	if syncProgress {
		fmt.Fprintf(os.Stderr, "[sync-cloud +%5.1fs] "+format+"\n", append([]any{time.Since(started).Seconds()}, args...)...)
	}
}

type cachedAuthor struct {
	id   string
	name string
}

// loadAuthorCache preloads canonical handle -> author rows for resolveAuthor.
// Wave 92A: YouTube author rows are excluded so a handle shared with a channel
// never attributes synced tweets to a youtube:* id.
func (e *Engine) loadAuthorCache() map[string]cachedAuthor {
	authorCache := make(map[string]cachedAuthor, 1024)
	_ = e.DB.Query("SELECT author_id, COALESCE(handle,''), COALESCE(name,'') FROM authors WHERE COALESCE(platform,'') != 'youtube' AND COALESCE(author_id,'') NOT LIKE 'youtube:%' ORDER BY CASE WHEN author_id LIKE 'x:%' OR author_id LIKE 'cloud_%' THEN 1 ELSE 0 END, first_seen_at ASC",
		func(st *sqlite.Stmt) error {
			norm := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(st.ColumnText(1)), "@"))
			if norm != "" {
				if _, exists := authorCache[norm]; !exists {
					authorCache[norm] = cachedAuthor{id: st.ColumnText(0), name: st.ColumnText(2)}
				}
			}
			return nil
		})
	return authorCache
}

func (e *Engine) SyncCloud(feedURL, feedPath string) (map[string]any, error) {
	started := time.Now()
	syncLogf(started, "start feedURL=%q feedPath=%q", feedURL, feedPath)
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
		CollectorStatus      string   `json:"collector_status"`
		ZeroDiscoveryHandles []string `json:"zero_discovery_handles"`
		Errors               []any    `json:"errors"`
		Records              []struct {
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
	syncLogf(started, "fetched %d bytes from %s", len(raw), srcLabel)
	if err := json.Unmarshal(raw, &doc); err != nil {
		return map[string]any{
			"fetched": 0, "skipped_existing": 0, "saved": 0, "updated": 0,
			"elapsed_ms": float64(time.Since(started).Milliseconds()),
			"source_url": srcLabel, "error": err.Error(),
		}, nil
	}
	fetchedCount := len(doc.Records)

	// Wave 30 watchlist gate: a stale/polluted cloud feed must never
	// re-ingest stranger rows. When the watchlist table is non-empty, keep
	// only (a) records authored by watched handles and (b) records whose
	// tweet_id is quoted by a kept record (quote-parent context). An empty
	// watchlist disables the gate.
	skippedNonWatchlist := 0
	{
		watched := make(map[string]bool)
		_, _ = e.DB.ExecArgs(`CREATE TABLE IF NOT EXISTS watchlist (handle TEXT PRIMARY KEY, last_seen_at TEXT)`)
		_ = e.DB.Query("SELECT handle FROM watchlist", func(st *sqlite.Stmt) error {
			h := strings.ToLower(strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(st.ColumnText(0)), "@")))
			if h != "" {
				watched[h] = true
			}
			return nil
		})
		if len(watched) > 0 {
			isWatched := func(author string) bool {
				h := strings.ToLower(strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(author), "@")))
				return h != "" && watched[h]
			}
			referencedQuotes := make(map[string]bool)
			for _, rec := range doc.Records {
				if isWatched(rec.AuthorHandle) {
					if q := strings.TrimSpace(rec.QuoteTweetID); q != "" {
						referencedQuotes[q] = true
					}
				}
			}
			kept := doc.Records[:0]
			for _, rec := range doc.Records {
				tid := strings.TrimSpace(rec.TweetID)
				if tid == "" {
					tid = strings.TrimSpace(rec.ID)
				}
				if isWatched(rec.AuthorHandle) || (tid != "" && referencedQuotes[tid]) {
					kept = append(kept, rec)
				} else {
					skippedNonWatchlist++
				}
			}
			syncLogf(started, "watchlist gate: kept %d/%d records (skipped_non_watchlist=%d, referenced_quotes=%d)", len(kept), len(doc.Records), skippedNonWatchlist, len(referencedQuotes))
			doc.Records = kept
		}
	}

	_, _ = e.DB.ExecArgs(`CREATE TABLE IF NOT EXISTS extra_vecs (
		source TEXT PRIMARY KEY,
		kind TEXT NOT NULL,
		author_id TEXT,
		date_ts INTEGER,
		vec BLOB NOT NULL
	)`)
	EnsureMediaSchema(e.DB)
	EnsureWave72Schema(e.DB)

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
	// Byte lengths (CAST AS BLOB): Go len() counts bytes, SQLite length() on
	// TEXT counts characters — mixing them made every multibyte tweet look
	// perpetually "longer" and re-trigger the FTS/embed update path each sync.
	_ = e.DB.Query("SELECT tweet_id, length(CAST(coalesce(clean_text,'') AS BLOB)), coalesce(thread_id,''), coalesce(reply_to_tweet_id,''), coalesce(likes,0), coalesce(replies,0), coalesce(reposts,0), coalesce(unread_media,0), coalesce(author_id,'') FROM tweets", func(st *sqlite.Stmt) error {
		existing[st.ColumnText(0)] = existingTweet{
			cleanLen: int(st.ColumnInt64(1)), threadID: st.ColumnText(2), replyTo: st.ColumnText(3),
			likes: st.ColumnInt64(4), replies: st.ColumnInt64(5), reposts: st.ColumnInt64(6), unread: st.ColumnInt64(7), authorID: st.ColumnText(8),
		}
		return nil
	})
	existingArticles := make(map[string]int)
	existingByTweet := make(map[string]string)
	_ = e.DB.Query("SELECT article_id, length(CAST(coalesce(text,'') AS BLOB)) FROM articles", func(st *sqlite.Stmt) error {
		existingArticles[st.ColumnText(0)] = int(st.ColumnInt64(1))
		return nil
	})
	_ = e.DB.Query("SELECT article_id, linked_tweet_id FROM articles WHERE linked_tweet_id IS NOT NULL AND linked_tweet_id!=''", func(st *sqlite.Stmt) error {
		existingByTweet[st.ColumnText(1)] = st.ColumnText(0)
		return nil
	})
	// FTS rowid map: DELETE ... WHERE ext_id=? full-scans the FTS shadow
	// tables (~40ms/row measured at 6.9k rows); DELETE by rowid is ~2.5ms.
	// Preload (kind, ext_id) -> rowid once; rows inserted during this sync
	// aren't in the map, so a same-run re-delete falls back to the ext_id scan.
	ftsRowid := make(map[string]int64, 8192)
	_ = e.DB.Query("SELECT rowid, kind, ext_id FROM fts", func(st *sqlite.Stmt) error {
		ftsRowid[st.ColumnText(1)+"\x00"+st.ColumnText(2)] = st.ColumnInt64(0)
		return nil
	})
	deleteFTS := func(kind, extID string) {
		key := kind + "\x00" + extID
		if rid, ok := ftsRowid[key]; ok {
			_, _ = e.DB.ExecArgs("DELETE FROM fts WHERE rowid=?", rid)
			delete(ftsRowid, key)
			return
		}
		_, _ = e.DB.ExecArgs("DELETE FROM fts WHERE kind=? AND ext_id=?", kind, extID)
	}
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

	// Preload canonical author map once in memory (Wave 27 P1-1: eliminates
	// hundreds of per-row SELECT/UPDATE authors autocommits during sync-cloud).
	authorCache := e.loadAuthorCache()
	syncLogf(started, "preloads done: tweets=%d articles=%d authors_cached=%d", len(existing), len(existingArticles), len(authorCache))
	touchedAuthors := make(map[string]bool)
	resolveAuthor := func(aid, canonH, authorName, ts string) string {
		norm := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(canonH), "@"))
		if norm == "" {
			return aid
		}
		if ca, ok := authorCache[norm]; ok {
			if strings.TrimSpace(ca.name) == "" && strings.TrimSpace(authorName) != "" {
				_, _ = e.DB.ExecArgs("UPDATE authors SET name=? WHERE author_id=?", authorName, ca.id)
				ca.name = authorName
				authorCache[norm] = ca
			}
			touchedAuthors[ca.id] = true
			return ca.id
		}
		if aid == "" {
			aid = "x:" + norm
		}
		_, _ = e.DB.ExecArgs("INSERT OR REPLACE INTO authors(author_id,platform,handle,name,aliases,first_seen_at,last_seen_at) VALUES (?,'x',?,?,'[]',?,?)",
			aid, canonH, authorName, ts, ts)
		authorCache[norm] = cachedAuthor{id: aid, name: authorName}
		return aid
	}

	saved, skipped, updated := 0, 0, 0
	articlesSaved, articlesUpdated, articlesSkipped := 0, 0, 0
	mediaUpserted := 0
	nowISO := time.Now().UTC().Format(time.RFC3339)

	// Single write transaction cuts sync-cloud from ~12.5 min (autocommit fsyncs) to < 5s.
	if _, berr := e.DB.ExecArgs("BEGIN IMMEDIATE"); berr != nil {
		syncLogf(started, "BEGIN IMMEDIATE failed (continuing autocommit): %v", berr)
	} else {
		syncLogf(started, "BEGIN IMMEDIATE ok")
	}
	committed := false
	defer func() {
		if !committed {
			_, _ = e.DB.ExecArgs("ROLLBACK")
		}
	}()
	syncLogf(started, "loop start records=%d", len(doc.Records))
	recIdx := 0
	embedCalls := 0
	embedsDeferred := 0
	var embedSecs float64
	// Embed budget: MiniLM embeds of long-form texts cost ~2s each in-process,
	// so embedding every new/longer record inline made sync-cloud take
	// minutes (measured 19 embeds = 41s). Embed inline only inside a small
	// budget; the rest stay model_name=NULL and are filled by the bounded
	// /v1/maintenance/backfill-embeddings batches. Keeps sync-cloud bounded
	// (~seconds) regardless of feed size while preserving eventual embeddings.
	const syncEmbedBudgetSecs = 4.0
	embedTimed := func(text string) ([]float32, bool) {
		if embedSecs >= syncEmbedBudgetSecs {
			embedsDeferred++
			return nil, false
		}
		t0 := time.Now()
		v, ok := e.EmbedText(text)
		embedSecs += time.Since(t0).Seconds()
		embedCalls++
		return v, ok
	}
	for _, rec := range doc.Records {
		recIdx++
		if syncProgress && recIdx%25 == 0 {
			syncLogf(started, "rec %d/%d saved=%d updated=%d skipped=%d media=%d embeds=%d embed_secs=%.1f", recIdx, len(doc.Records), saved, updated, skipped, mediaUpserted, embedCalls, embedSecs)
		}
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
				aid = resolveAuthor(aid, canonH, rec.AuthorName, nowISO)
			}
			var modelName any
			if vec, ok := embedTimed(body); ok && strings.TrimSpace(body) != "" {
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
					deleteFTS("article", targetArtID)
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
				if strings.HasPrefix(strings.TrimSpace(rec.CoverURL), "http") {
					mediaUpserted += UpsertTweetMedia(e.DB, tweetKey, []TweetMedia{{MediaIndex: 0, MediaType: "photo", RemoteURL: strings.TrimSpace(rec.CoverURL)}})
				}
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
		txt := html.UnescapeString(rec.CleanText)
		if txt == "" {
			txt = html.UnescapeString(rec.Text)
		}
		if txt == "" {
			txt = html.UnescapeString(rec.RawText)
		}
		rawTxt := html.UnescapeString(rec.RawText)
		if rawTxt == "" {
			rawTxt = txt
		}
		cstate := rec.ContentState
		if cstate == "" {
			cstate = "complete"
		}
		// Area A P0: never mark truncated 140-char RT stubs or cut-off NoteTweets
		// ending in ellipsis as 'complete'.
		if cstate == "complete" && isTruncatedTweetStub(txt) {
			cstate = "partial"
		}
		var pts any
		postedAt := rec.PostedAt
		if postedAt != "" {
			if tm, perr := time.Parse(time.RFC3339, postedAt); perr == nil {
				pts = tm.Unix()
			}
		}
		if pts == nil {
			if tm, ok := SnowflakeTime(tid); ok {
				postedAt = tm.Format(time.RFC3339)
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
		mediaItems := ExtractMediaFromJSON(rec.Media)
		spansJSON, _ := json.Marshal([]map[string]any{{"text": txt}})
		if ex, exists := existing[tid]; exists {
			if len(mediaItems) > 0 {
				mediaUpserted += UpsertTweetMedia(e.DB, tid, mediaItems)
			}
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
				aid = resolveAuthor(aid, authorHandle, rec.AuthorName, nowISO)
			}
			if aid == "" {
				aid = ex.authorID
			}
			_, _ = e.DB.ExecArgs(
				"UPDATE tweets SET url=CASE WHEN COALESCE(url,'')='' THEN ? ELSE url END, author_id=?, author_handle=?, raw_text=CASE WHEN length(CAST(? AS BLOB))>length(CAST(coalesce(clean_text,'') AS BLOB)) THEN ? ELSE raw_text END, clean_text=CASE WHEN length(CAST(? AS BLOB))>length(CAST(coalesce(clean_text,'') AS BLOB)) THEN ? ELSE clean_text END, likes=?, replies=?, reposts=?, thread_id=COALESCE(NULLIF(?,'') ,thread_id), reply_to_tweet_id=COALESCE(NULLIF(?,'') ,reply_to_tweet_id), quote_tweet_id=COALESCE(NULLIF(?,'') ,quote_tweet_id), unread_media=? WHERE tweet_id=?",
				rec.URL, aid, authorHandle, txt, rawTxt, txt, txt, rec.Likes, rec.Replies, rec.Reposts, rec.ThreadID, replyTo, rec.QuoteTweetID, mediaCount, tid,
			)
			// Substantially longer text invalidates the old classification:
			// drain-llm selects ai_class IS NULL, so reset it (and ai_done_at)
			// to force reclassification on the full untruncated text.
			if longer && len(txt) > ex.cleanLen+40 {
				_, _ = e.DB.ExecArgs("UPDATE tweets SET ai_class=NULL, ai_summary=NULL, ai_done_at=NULL WHERE tweet_id=?", tid)
			} else if txt != "" {
				_, _ = e.DB.ExecArgs("UPDATE tweets SET ai_class=NULL, ai_summary=NULL, ai_done_at=NULL WHERE tweet_id=? AND COALESCE(ai_summary,'') LIKE 'No text content%'", tid)
			}
			if longer {
				_, _ = e.DB.ExecArgs("UPDATE tweets SET chunk_spans=?, content_state=? WHERE tweet_id=?", string(spansJSON), cstate, tid)
				deleteFTS("tweet", tid)
				if txt != "" {
					ftsBody := txt + TweetMediaFTSText(e.DB, tid)
					_, _ = e.DB.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)", tid, authorHandle, ftsBody)
					if vec, ok := embedTimed(txt); ok {
						_, _ = e.DB.ExecArgs("INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
							"tweet:"+tid, "tweet", aid, pts, embed.EncodeVec(vec))
						_, _ = e.DB.ExecArgs("UPDATE tweets SET model_name='all-MiniLM-L6-v2' WHERE tweet_id=?", tid)
					} else {
						// Deferred (embed budget spent or embedder unavailable):
						// model_name=NULL so backfill-embeddings picks this up.
						_, _ = e.DB.ExecArgs("UPDATE tweets SET model_name=NULL WHERE tweet_id=?", tid)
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
			aid = resolveAuthor(aid, authorHandle, rec.AuthorName, nowISO)
		}
		_, err := e.DB.ExecArgs(
			"INSERT OR IGNORE INTO tweets(tweet_id,url,author_id,author_handle,author_name,raw_text,clean_text,posted_at,posted_ts,collected_at,likes,replies,reposts,thread_id,is_thread_root,reply_to_tweet_id,quote_tweet_id,content_state,chunk_spans,unread_media) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
			tid, rec.URL, aid, authorHandle, rec.AuthorName, rawTxt, txt, postedAt, pts, nowISO,
			rec.Likes, rec.Replies, rec.Reposts, nullableStr(rec.ThreadID), rec.IsThreadRoot, nullableStr(replyTo), nullableStr(rec.QuoteTweetID), cstate, string(spansJSON), mediaCount,
		)
		if err != nil {
			continue
		}
		if len(mediaItems) > 0 {
			mediaUpserted += UpsertTweetMedia(e.DB, tid, mediaItems)
		}
		if txt != "" {
			_, _ = e.DB.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)", tid, authorHandle, txt)
			if vec, ok := embedTimed(txt); ok {
				_, _ = e.DB.ExecArgs(
					"INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
					"tweet:"+tid, "tweet", aid, pts, embed.EncodeVec(vec),
				)
				_, _ = e.DB.ExecArgs("UPDATE tweets SET model_name='all-MiniLM-L6-v2' WHERE tweet_id=?", tid)
			}
			// Embed deferred: model_name stays NULL (insert default) so the
			// bounded backfill-embeddings maintenance fills it later.
		}
		existing[tid] = existingTweet{cleanLen: len(txt), threadID: rec.ThreadID, replyTo: replyTo, likes: rec.Likes, replies: rec.Replies, reposts: rec.Reposts, unread: mediaCount, authorID: aid}
		saved++
	}
	for aid := range touchedAuthors {
		_, _ = e.DB.ExecArgs("UPDATE authors SET last_seen_at=? WHERE author_id=?", nowISO, aid)
	}
	if _, cerr := e.DB.ExecArgs("COMMIT"); cerr != nil {
		syncLogf(started, "COMMIT failed: %v", cerr)
		return nil, fmt.Errorf("sync-cloud commit failed: %w", cerr)
	}
	committed = true
	collectorStatus := strings.TrimSpace(doc.CollectorStatus)
	if collectorStatus == "" {
		collectorStatus = "ok"
	}
	zeroDiscovery := doc.ZeroDiscoveryHandles
	if zeroDiscovery == nil {
		zeroDiscovery = []string{}
	}
	collectorErrors := doc.Errors
	if collectorErrors == nil {
		collectorErrors = []any{}
	}
	// Always record a cloud_sync run row (including zero-change syncs) with ms-precision run_id (Wave 65/68 P1-3).
	{
		finNow := time.Now().UTC()
		runID := fmt.Sprintf("run_%s_%03d_cloud", finNow.Format("20060102_150405"), finNow.Nanosecond()/1e6)
		finISO := finNow.Format(time.RFC3339)
		runStatus := "success"
		if !strings.EqualFold(collectorStatus, "ok") {
			runStatus = "partial"
		}
		countsJSON, _ := json.Marshal(map[string]any{
			"saved":                  saved,
			"updated":                updated,
			"articles_saved":         articlesSaved,
			"articles_updated":       articlesUpdated,
			"skipped":                skipped,
			"collector_status":       collectorStatus,
			"zero_discovery_handles": zeroDiscovery,
		})
		var errsVal any
		if len(collectorErrors) > 0 || runStatus == "partial" {
			runErrs := collectorErrors
			if len(runErrs) == 0 {
				runErrs = []any{map[string]any{
					"source":                 "cloud_collector",
					"code":                   "COLLECTOR_DEGRADED",
					"collector_status":       collectorStatus,
					"zero_discovery_handles": zeroDiscovery,
				}}
			}
			if eb, merr := json.Marshal(runErrs); merr == nil {
				errsVal = string(eb)
			}
		}
		if _, rerr := e.DB.ExecArgs(
			`INSERT OR IGNORE INTO runs(run_id, source, trigger, status, started_at, finished_at, counts, errors) VALUES (?, 'x', 'cloud_sync', ?, ?, ?, ?, ?)`,
			runID, runStatus, nowISO, finISO, string(countsJSON), errsVal,
		); rerr != nil {
			syncLogf(started, "runs insert warning: %v", rerr)
		}
	}
	if embedCalls > 0 {
		e.ReleaseEmbedder()
	}
	// Wave 72 D-128 & D-129: Optional sibling bookmarks_feed.json and linkedin_feed.json sync
	// (gracefully ignored when either file does not yet exist on cloud-x-feed).
	bmURL, bmPath := deriveSiblingFeed(feedURL, feedPath, "bookmarks_feed.json", DefaultBookmarksFeed)
	bmStats := e.SyncBookmarksFeed(bmURL, bmPath)
	liURL, liPath := deriveSiblingFeed(feedURL, feedPath, "linkedin_feed.json", DefaultLinkedInFeed)
	liStats := e.SyncLinkedInFeed(liURL, liPath)

	syncLogf(started, "committed saved=%d updated=%d skipped=%d articlesSaved=%d mediaUpserted=%d", saved, updated, skipped, articlesSaved, mediaUpserted)
	return map[string]any{
		"fetched":                 fetchedCount,
		"skipped_existing":        skipped,
		"skipped_non_watchlist":   skippedNonWatchlist,
		"saved":                   saved,
		"updated":                 updated,
		"articles_saved":          articlesSaved,
		"articles_updated":        articlesUpdated,
		"articles_skipped":        articlesSkipped,
		"media_upserted":          mediaUpserted,
		"bookmarks_saved":         bmStats["saved"],
		"bookmarks_updated":       bmStats["updated"],
		"linkedin_posts_saved":    liStats["saved"],
		"linkedin_media_upserted": liStats["media_upserted"],
		"embeds_done":             embedCalls,
		"embeds_deferred":         embedsDeferred,
		"collector_status":        collectorStatus,
		"zero_discovery_handles":  zeroDiscovery,
		"collector_errors":        collectorErrors,
		"elapsed_ms":              float64(time.Since(started).Milliseconds()),
		"source_url":              srcLabel,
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
	_ = e.DB.Query("SELECT author_id, COALESCE(name,'') FROM authors WHERE LOWER(LTRIM(handle,'@'))=? AND COALESCE(platform,'') != 'youtube' AND COALESCE(author_id,'') NOT LIKE 'youtube:%' ORDER BY CASE WHEN author_id LIKE 'x:%' OR author_id LIKE 'cloud_%' THEN 1 ELSE 0 END, first_seen_at ASC LIMIT 1",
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

// isTruncatedTweetStub detects X/Twitter 140-char RT truncation stubs and
// cut-off NoteTweet previews ending in ellipsis so they are recorded as
// content_state='partial' rather than falsely 'complete'.
func isTruncatedTweetStub(txt string) bool {
	s := strings.TrimSpace(txt)
	if s == "" {
		return false
	}
	endsEllipsis := strings.HasSuffix(s, "…") || strings.HasSuffix(s, "...")
	if !endsEllipsis {
		return false
	}
	if strings.HasPrefix(s, "RT @") && len(s) <= 150 {
		return true
	}
	// Classic 280-char NoteTweet cut-off (typically 255-290 chars ending in …)
	if len([]rune(s)) >= 255 && len([]rune(s)) <= 295 {
		return true
	}
	return false
}

func deriveSiblingFeed(feedURL, feedPath, filename, defaultURL string) (string, string) {
	if feedPath != "" {
		cand := filepath.Join(filepath.Dir(feedPath), filename)
		return "", cand
	}
	if feedURL != "" {
		if idx := strings.LastIndex(feedURL, "/"); idx > 0 {
			return feedURL[:idx+1] + filename, ""
		}
	}
	return defaultURL, ""
}

func fetchOptionalFeedJSON(feedURL, feedPath string) ([]byte, string, bool) {
	if feedPath != "" {
		raw, err := os.ReadFile(feedPath)
		if err != nil {
			return nil, feedPath, false
		}
		return raw, feedPath, true
	}
	if feedURL == "" {
		return nil, "", false
	}
	cmd := exec.Command("curl.exe", "-fsSL", "--max-time", "20", "-A", "tweet-intelligence-core/2.0-go", feedURL)
	cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: 0x08000000, HideWindow: true}
	raw, err := cmd.Output()
	if err != nil || len(raw) == 0 {
		return nil, feedURL, false
	}
	return raw, feedURL, true
}

// SyncBookmarksFeed ingests optional cloud-x-feed bookmarks_feed.json into tweets
// with is_bookmarked=1 + bookmarked_at (bypassing watchlist pruning) and upserts media.
func (e *Engine) SyncBookmarksFeed(feedURL, feedPath string) map[string]any {
	started := time.Now()
	if e == nil || e.DB == nil {
		return map[string]any{"fetched": 0, "saved": 0, "updated": 0, "media_upserted": 0}
	}
	EnsureMediaSchema(e.DB)
	EnsureWave72Schema(e.DB)
	if feedURL == "" && feedPath == "" {
		feedURL = DefaultBookmarksFeed
	}
	raw, srcLabel, ok := fetchOptionalFeedJSON(feedURL, feedPath)
	if !ok {
		return map[string]any{"fetched": 0, "saved": 0, "updated": 0, "media_upserted": 0, "missing_optional": true, "source_url": srcLabel}
	}
	type bmRec struct {
		TweetID      string          `json:"tweet_id"`
		ID           string          `json:"id"`
		URL          string          `json:"url"`
		AuthorID     string          `json:"author_id"`
		AuthorHandle string          `json:"author_handle"`
		AuthorName   string          `json:"author_name"`
		Text         string          `json:"text"`
		CleanText    string          `json:"clean_text"`
		RawText      string          `json:"raw_text"`
		PostedAt     string          `json:"posted_at"`
		BookmarkedAt string          `json:"bookmarked_at"`
		Likes        int64           `json:"likes"`
		Replies      int64           `json:"replies"`
		Reposts      int64           `json:"reposts"`
		Media        json.RawMessage `json:"media"`
		MediaCount   int64           `json:"media_count"`
		QuoteTweetID string          `json:"quote_tweet_id"`
		ReplyToTweetID string        `json:"reply_to_tweet_id"`
	}
	var records []bmRec
	var wrapper struct {
		Records   []bmRec `json:"records"`
		Bookmarks []bmRec `json:"bookmarks"`
	}
	if json.Unmarshal(raw, &wrapper) == nil && (len(wrapper.Records) > 0 || len(wrapper.Bookmarks) > 0) {
		records = append(wrapper.Records, wrapper.Bookmarks...)
	} else {
		_ = json.Unmarshal(raw, &records)
	}
	nowISO := time.Now().UTC().Format(time.RFC3339)
	saved, updated, mediaUpserted := 0, 0, 0
	for _, rec := range records {
		tid := strings.TrimSpace(rec.TweetID)
		if tid == "" {
			tid = strings.TrimSpace(rec.ID)
		}
		if tid == "" {
			continue
		}
		bmAt := strings.TrimSpace(rec.BookmarkedAt)
		if bmAt == "" {
			bmAt = nowISO
		}
		mediaItems := ExtractMediaFromJSON(rec.Media)
		txt := strings.TrimSpace(rec.CleanText)
		if txt == "" {
			txt = strings.TrimSpace(rec.Text)
		}
		if txt == "" {
			txt = strings.TrimSpace(rec.RawText)
		}
		txt = html.UnescapeString(txt)
		rawTxt := strings.TrimSpace(rec.RawText)
		if rawTxt == "" {
			rawTxt = txt
		}
		authorHandle := CanonicalHandle(rec.AuthorHandle)
		var pts any
		postedAt := strings.TrimSpace(rec.PostedAt)
		if postedAt != "" {
			if tm, perr := time.Parse(time.RFC3339, postedAt); perr == nil {
				pts = tm.Unix()
			}
		}
		if pts == nil {
			if tm, ok := SnowflakeTime(tid); ok {
				pts = tm.Unix()
				if postedAt == "" {
					postedAt = tm.UTC().Format(time.RFC3339)
				}
			}
		}
		mCnt := rec.MediaCount
		if int64(len(mediaItems)) > mCnt {
			mCnt = int64(len(mediaItems))
		}
		qID := strings.TrimSpace(rec.QuoteTweetID)
		rID := strings.TrimSpace(rec.ReplyToTweetID)
		var exists int64
		_ = e.DB.Query(`SELECT COUNT(*) FROM tweets WHERE tweet_id = ?`, func(st *sqlite.Stmt) error {
			exists = st.ColumnInt64(0)
			return nil
		}, tid)
		if exists > 0 {
			var prevClean string
			_ = e.DB.Query(`SELECT COALESCE(clean_text,'') FROM tweets WHERE tweet_id = ?`, func(st *sqlite.Stmt) error {
				prevClean = st.ColumnText(0)
				return nil
			}, tid)
			_, _ = e.DB.ExecArgs(`UPDATE tweets SET
				is_bookmarked = 1,
				bookmarked_at = COALESCE(NULLIF(bookmarked_at,''), ?),
				clean_text = CASE WHEN TRIM(COALESCE(clean_text,''))='' AND ? != '' THEN ? ELSE clean_text END,
				raw_text = CASE WHEN TRIM(COALESCE(raw_text,''))='' AND ? != '' THEN ? ELSE raw_text END,
				posted_at = COALESCE(NULLIF(posted_at,''), NULLIF(?, '')),
				posted_ts = COALESCE(posted_ts, ?),
				likes = MAX(COALESCE(likes,0), ?),
				replies = MAX(COALESCE(replies,0), ?),
				reposts = MAX(COALESCE(reposts,0), ?),
				unread_media = MAX(COALESCE(unread_media,0), ?),
				quote_tweet_id = COALESCE(NULLIF(quote_tweet_id,''), NULLIF(?, '')),
				reply_to_tweet_id = COALESCE(NULLIF(reply_to_tweet_id,''), NULLIF(?, ''))
			WHERE tweet_id = ?`,
				bmAt, txt, txt, rawTxt, rawTxt, postedAt, pts, rec.Likes, rec.Replies, rec.Reposts, mCnt, qID, rID, tid)
			if strings.TrimSpace(prevClean) == "" && txt != "" {
				_, _ = e.DB.ExecArgs(`DELETE FROM fts WHERE kind='tweet' AND ext_id=?`, tid)
				_, _ = e.DB.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)`, tid, authorHandle, txt)
			}
			if txt != "" {
				_, _ = e.DB.ExecArgs(`UPDATE tweets SET ai_class=NULL, ai_summary=NULL, ai_done_at=NULL WHERE tweet_id=? AND COALESCE(ai_summary,'') LIKE 'No text content%'`, tid)
			}
			if len(mediaItems) > 0 {
				mediaUpserted += UpsertTweetMedia(e.DB, tid, mediaItems)
			}
			updated++
			continue
		}
		aid := e.upsertCloudAuthor(rec.AuthorID, authorHandle, rec.AuthorName, nowISO)
		bmState := "complete"
		if isTruncatedTweetStub(txt) || strings.TrimSpace(txt) == "" {
			bmState = "partial"
		}
		_, err := e.DB.ExecArgs(
			`INSERT OR IGNORE INTO tweets(tweet_id,url,author_id,author_handle,author_name,raw_text,clean_text,posted_at,posted_ts,collected_at,likes,replies,reposts,content_state,unread_media,is_bookmarked,bookmarked_at,quote_tweet_id,reply_to_tweet_id)
			 VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?,NULLIF(?,''),NULLIF(?,''))`,
			tid, rec.URL, aid, authorHandle, rec.AuthorName, rawTxt, txt, postedAt, pts, nowISO,
			rec.Likes, rec.Replies, rec.Reposts, bmState, mCnt, bmAt, qID, rID,
		)
		if err == nil {
			if txt != "" {
				_, _ = e.DB.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)`, tid, authorHandle, txt)
			}
			if len(mediaItems) > 0 {
				mediaUpserted += UpsertTweetMedia(e.DB, tid, mediaItems)
			}
			saved++
		}
	}
	bmRunID := fmt.Sprintf("bm_%d", time.Now().UTC().UnixNano())
	bmCounts, _ := json.Marshal(map[string]any{"fetched": len(records), "saved": saved, "updated": updated, "media_upserted": mediaUpserted})
	_, _ = e.DB.ExecArgs(`INSERT OR IGNORE INTO runs(run_id,source,trigger,status,started_at,finished_at,counts,errors) VALUES (?,'x','cloud_bookmarks','success',?,?,?,'[]')`,
		bmRunID, nowISO, time.Now().UTC().Format(time.RFC3339), string(bmCounts))
	return map[string]any{
		"fetched":        len(records),
		"saved":          saved,
		"updated":        updated,
		"media_upserted": mediaUpserted,
		"elapsed_ms":     float64(time.Since(started).Milliseconds()),
		"source_url":     srcLabel,
	}
}

// SyncLinkedInFeed ingests optional cloud-x-feed linkedin_feed.json into
// linkedin_posts, linkedin_media, and linkedin_posts_fts.
func (e *Engine) SyncLinkedInFeed(feedURL, feedPath string) map[string]any {
	started := time.Now()
	if e == nil || e.DB == nil {
		return map[string]any{"fetched": 0, "saved": 0, "media_upserted": 0}
	}
	EnsureWave72Schema(e.DB)
	if feedURL == "" && feedPath == "" {
		feedURL = DefaultLinkedInFeed
	}
	raw, srcLabel, ok := fetchOptionalFeedJSON(feedURL, feedPath)
	if !ok {
		return map[string]any{"fetched": 0, "saved": 0, "media_upserted": 0, "missing_optional": true, "source_url": srcLabel}
	}
	type liFeedMedia struct {
		MediaIndex    int    `json:"media_index"`
		MediaType     string `json:"media_type"`
		Type          string `json:"type"`
		URL           string `json:"url"`
		LocalPath     string `json:"local_path"`
		VisionSummary string `json:"vision_summary"`
	}
	type liFeedPost struct {
		PostID       string        `json:"post_id"`
		ID           string        `json:"id"`
		AuthorHandle string        `json:"author_handle"`
		Handle       string        `json:"handle"`
		ExpertHandle string        `json:"expert_handle"`
		ExpertSlug   string        `json:"expert_slug"`
		AuthorName   string        `json:"author_name"`
		PostURL      string        `json:"post_url"`
		URL          string        `json:"url"`
		Text         string        `json:"text"`
		PostedAt     string        `json:"posted_at"`
		Likes        int64         `json:"likes"`
		Comments     int64         `json:"comments"`
		Reposts      int64         `json:"reposts"`
		MediaCount   int64         `json:"media_count"`
		Media        []liFeedMedia `json:"media"`
	}
	var records []liFeedPost
	var wrapper struct {
		Posts   []liFeedPost `json:"posts"`
		Records []liFeedPost `json:"records"`
	}
	if json.Unmarshal(raw, &wrapper) == nil && (len(wrapper.Posts) > 0 || len(wrapper.Records) > 0) {
		records = append(wrapper.Posts, wrapper.Records...)
	} else if uerr := json.Unmarshal(raw, &records); uerr != nil && len(strings.TrimSpace(string(raw))) > 0 {
		// Allow valid empty wrapper object {"posts":[]} without failing.
		var emptyObj map[string]any
		if json.Unmarshal(raw, &emptyObj) != nil {
			return map[string]any{"fetched": 0, "saved": 0, "media_upserted": 0, "error": "invalid_json: " + uerr.Error(), "source_url": srcLabel}
		}
	}
	nowISO := time.Now().UTC().Format(time.RFC3339)
	saved, mediaUpserted, embedded := 0, 0, 0
	syncedHandles := make(map[string]bool)
	for _, rec := range records {
		pid := strings.TrimSpace(rec.PostID)
		if pid == "" {
			pid = strings.TrimSpace(rec.ID)
		}
		handle := strings.TrimSpace(rec.AuthorHandle)
		if handle == "" {
			handle = strings.TrimSpace(rec.Handle)
		}
		if handle == "" {
			handle = strings.TrimSpace(rec.ExpertHandle)
		}
		if handle == "" {
			handle = strings.TrimSpace(rec.ExpertSlug)
		}
		postURL := strings.TrimSpace(rec.PostURL)
		if postURL == "" {
			postURL = strings.TrimSpace(rec.URL)
		}
		if pid == "" || strings.TrimSpace(rec.Text) == "" {
			continue
		}
		media := make([]LinkedInMedia, 0, len(rec.Media))
		for idx, m := range rec.Media {
			mType := strings.TrimSpace(m.MediaType)
			if mType == "" {
				mType = strings.TrimSpace(m.Type)
			}
			if mType == "" {
				mType = "image"
			}
			mIdx := m.MediaIndex
			if mIdx == 0 && idx > 0 {
				mIdx = idx
			}
			media = append(media, LinkedInMedia{
				PostID:        pid,
				MediaIndex:    mIdx,
				MediaType:     mType,
				URL:           m.URL,
				LocalPath:     m.LocalPath,
				VisionSummary: m.VisionSummary,
			})
		}
		liPost := LinkedInPost{
			PostID:       pid,
			AuthorHandle: handle,
			AuthorName:   rec.AuthorName,
			PostURL:      postURL,
			Text:         rec.Text,
			PostedAt:     rec.PostedAt,
			Likes:        rec.Likes,
			Comments:     rec.Comments,
			Reposts:      rec.Reposts,
			MediaCount:   rec.MediaCount,
			FetchedAt:    nowISO,
			Media:        media,
		}
		okUp, mCnt := UpsertLinkedInPost(e.DB, liPost)
		if okUp {
			saved++
			mediaUpserted += mCnt
			if e.EmbedLinkedInPost(liPost) {
				embedded++
			}
			if slug, _, okSlug := NormalizeLinkedInHandle(handle); okSlug {
				syncedHandles[slug] = true
			}
		}
	}
	for slug := range syncedHandles {
		_, _ = e.DB.ExecArgs(`UPDATE linkedin_experts SET last_synced_at = ?, last_error = NULL WHERE handle = ?`, nowISO, slug)
	}
	liRunID := fmt.Sprintf("li_%d", time.Now().UTC().UnixNano())
	liCounts, _ := json.Marshal(map[string]any{"fetched": len(records), "saved": saved, "media_upserted": mediaUpserted, "embedded": embedded})
	_, _ = e.DB.ExecArgs(`INSERT OR IGNORE INTO runs(run_id,source,trigger,status,started_at,finished_at,counts,errors) VALUES (?,'linkedin','cloud_linkedin','success',?,?,?,'[]')`,
		liRunID, nowISO, time.Now().UTC().Format(time.RFC3339), string(liCounts))
	var mediaSyncStats map[string]any
	// Wave 93E: always drain pending LinkedIn carousel images on sync, not only when new rows landed.
	if linkedInTableExists(e.DB, "linkedin_media") {
		mediaSyncStats = e.SyncLinkedInMedia(40)
	}
	out := map[string]any{
		"fetched":        len(records),
		"saved":          saved,
		"embedded":       embedded,
		"media_upserted": mediaUpserted,
		"elapsed_ms":     float64(time.Since(started).Milliseconds()),
		"source_url":     srcLabel,
	}
	if mediaSyncStats != nil {
		out["media_sync"] = mediaSyncStats
	}
	return out
}
