package search

import (
	"encoding/base64"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"

	"tweet-intelligence/internal/sqlite"
)

// TweetMedia represents one image/media attachment linked to a tweet in SQLite.
type TweetMedia struct {
	TweetID       string `json:"tweet_id"`
	MediaIndex    int    `json:"media_index"`
	MediaType     string `json:"media_type"`
	RemoteURL     string `json:"remote_url"`
	LocalPath     string `json:"local_path,omitempty"`
	ServeURL      string `json:"serve_url,omitempty"`
	MimeType      string `json:"mime_type,omitempty"`
	Bytes         int64  `json:"bytes,omitempty"`
	Width         int64  `json:"width,omitempty"`
	Height        int64  `json:"height,omitempty"`
	AltText       string `json:"alt_text,omitempty"`
	OCRText       string `json:"ocr_text,omitempty"`
	VisionSummary string `json:"vision_summary,omitempty"`
	DownloadedAt  string `json:"downloaded_at,omitempty"`
	ProcessedAt   string `json:"processed_at,omitempty"`
	Error         string `json:"error,omitempty"`
}

// MCPImageBlock is a native MCP image content block ready for JSON-RPC serialization.
type MCPImageBlock struct {
	TweetID    string
	MediaIndex int
	LocalPath  string
	MimeType   string
	Base64Data string
}

// EnsureMediaSchema creates the tweet_media table and lookup indexes idempotently.
func EnsureMediaSchema(db *sqlite.DB) {
	if db == nil {
		return
	}
	_, _ = db.ExecArgs(`CREATE TABLE IF NOT EXISTS tweet_media (
		tweet_id TEXT NOT NULL,
		media_index INTEGER NOT NULL,
		media_type TEXT NOT NULL DEFAULT 'photo',
		remote_url TEXT NOT NULL,
		local_path TEXT,
		mime_type TEXT,
		bytes INTEGER DEFAULT 0,
		width INTEGER DEFAULT 0,
		height INTEGER DEFAULT 0,
		alt_text TEXT,
		ocr_text TEXT,
		vision_summary TEXT,
		downloaded_at TEXT,
		processed_at TEXT,
		error TEXT,
		PRIMARY KEY (tweet_id, media_index)
	)`)
	_, _ = db.ExecArgs(`CREATE INDEX IF NOT EXISTS idx_tweet_media_dl ON tweet_media(downloaded_at, error)`)
	_, _ = db.ExecArgs(`CREATE INDEX IF NOT EXISTS idx_tweet_media_proc ON tweet_media(processed_at, downloaded_at)`)
	_, _ = db.ExecArgs(`CREATE VIRTUAL TABLE IF NOT EXISTS tweet_media_fts USING fts5(tweet_id UNINDEXED, media_index UNINDEXED, vision_summary, ocr_text, alt_text)`)
}

// SyncTweetMediaFTS upserts one tweet_media row's Vision LLM text into tweet_media_fts.
func SyncTweetMediaFTS(db *sqlite.DB, tweetID string, mediaIndex int, vis, text, alt string) {
	if db == nil || strings.TrimSpace(tweetID) == "" {
		return
	}
	_, _ = db.ExecArgs("DELETE FROM tweet_media_fts WHERE tweet_id=? AND media_index=?", tweetID, mediaIndex)
	if strings.TrimSpace(vis) == "" && strings.TrimSpace(text) == "" && strings.TrimSpace(alt) == "" {
		return
	}
	_, _ = db.ExecArgs("INSERT INTO tweet_media_fts(tweet_id, media_index, vision_summary, ocr_text, alt_text) VALUES (?,?,?,?,?)",
		tweetID, mediaIndex, vis, text, alt)
}

// ReconcileMediaFTS backfills any tweet_media rows with Vision LLM summaries or
// extracted text that are missing from tweet_media_fts (healing FTS drift).
func ReconcileMediaFTS(db *sqlite.DB) int {
	if db == nil {
		return 0
	}
	EnsureMediaSchema(db)
	type missingRow struct {
		tweetID    string
		mediaIndex int
		vis        string
		text       string
		alt        string
	}
	var missing []missingRow
	_ = db.Query(`SELECT m.tweet_id, m.media_index, COALESCE(m.vision_summary,''), COALESCE(m.ocr_text,''), COALESCE(m.alt_text,'')
		FROM tweet_media m
		WHERE (COALESCE(m.vision_summary,'')!='' OR COALESCE(m.ocr_text,'')!='' OR COALESCE(m.alt_text,'')!='')
		  AND NOT EXISTS (
		    SELECT 1 FROM tweet_media_fts f WHERE f.tweet_id = m.tweet_id AND CAST(f.media_index AS INTEGER) = m.media_index
		  )`, func(st *sqlite.Stmt) error {
		missing = append(missing, missingRow{
			tweetID:    st.ColumnText(0),
			mediaIndex: int(st.ColumnInt64(1)),
			vis:        st.ColumnText(2),
			text:       st.ColumnText(3),
			alt:        st.ColumnText(4),
		})
		return nil
	})
	for _, r := range missing {
		SyncTweetMediaFTS(db, r.tweetID, r.mediaIndex, r.vis, r.text, r.alt)
	}
	return len(missing)
}

// TweetMediaFTSText returns the combined "[Image Content]" appendix for a tweet
// from its Vision-analyzed tweet_media rows so SyncCloud never wipes visual FTS text.
func TweetMediaFTSText(db *sqlite.DB, tweetID string) string {
	if db == nil || strings.TrimSpace(tweetID) == "" {
		return ""
	}
	var parts []string
	_ = db.Query(`SELECT COALESCE(vision_summary,''), COALESCE(ocr_text,''), COALESCE(alt_text,'')
		FROM tweet_media WHERE tweet_id=? ORDER BY media_index ASC`, func(st *sqlite.Stmt) error {
		for i := 0; i < 3; i++ {
			if s := strings.TrimSpace(st.ColumnText(i)); s != "" {
				parts = append(parts, s)
			}
		}
		return nil
	}, tweetID)
	if len(parts) == 0 {
		return ""
	}
	return "\n[Image Content] " + strings.Join(parts, " | ")
}

// ReindexTweetFTSWithMedia re-syncs a tweet's main fts row with its current
// clean_text/raw_text, author_handle, and appended "[Image Content]" media text.
// Returns true if the tweet exists and had non-empty media text to index.
func ReindexTweetFTSWithMedia(db *sqlite.DB, tweetID string) bool {
	if db == nil || strings.TrimSpace(tweetID) == "" {
		return false
	}
	mediaText := TweetMediaFTSText(db, tweetID)
	if mediaText == "" {
		return false
	}
	var found bool
	var cleanText, authorHandle string
	_ = db.Query(`SELECT COALESCE(NULLIF(clean_text,''), raw_text, ''), COALESCE(author_handle,'')
		FROM tweets WHERE tweet_id=? LIMIT 1`, func(st *sqlite.Stmt) error {
		found = true
		cleanText = st.ColumnText(0)
		authorHandle = st.ColumnText(1)
		return nil
	}, tweetID)
	if !found {
		return false
	}
	var rids []int64
	_ = db.Query(`SELECT rowid FROM fts WHERE kind='tweet' AND ext_id=?`, func(st *sqlite.Stmt) error {
		rids = append(rids, st.ColumnInt64(0))
		return nil
	}, tweetID)
	for _, rid := range rids {
		_, _ = db.ExecArgs(`DELETE FROM fts WHERE rowid=?`, rid)
	}
	ftsBody := strings.TrimSpace(cleanText + mediaText)
	_, err := db.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)`,
		tweetID, authorHandle, ftsBody)
	return err == nil
}

// ExtractMediaFromJSON parses FxEmbed or X GraphQL media JSON payloads into normalized TweetMedia items.
// It extracts photos and video poster thumbnails (skipping raw .mp4 video streams).
func ExtractMediaFromJSON(raw json.RawMessage) []TweetMedia {
	if len(raw) == 0 {
		return nil
	}
	trimmed := strings.TrimSpace(string(raw))
	if trimmed == "" || trimmed == "null" || trimmed == "[]" || trimmed == "{}" {
		return nil
	}
	var entries []map[string]any
	if strings.HasPrefix(trimmed, "[") {
		if err := json.Unmarshal(raw, &entries); err != nil || len(entries) == 0 {
			// Support Tier-2 xApiCollector string[] URL lists.
			var urls []string
			if json.Unmarshal(raw, &urls) == nil && len(urls) > 0 {
				for _, u := range urls {
					u = strings.TrimSpace(u)
					if strings.HasPrefix(u, "http://") || strings.HasPrefix(u, "https://") {
						entries = append(entries, map[string]any{"type": "photo", "url": u})
					}
				}
			}
		}
	} else if strings.HasPrefix(trimmed, "{") {
		var obj map[string]any
		if json.Unmarshal(raw, &obj) == nil {
			for _, key := range []string{"all", "photos", "videos"} {
				if arr, ok := obj[key].([]any); ok && len(arr) > 0 {
					for _, el := range arr {
						if m, ok := el.(map[string]any); ok {
							entries = append(entries, m)
						}
					}
					if key == "all" {
						break
					}
				}
			}
		}
	}
	if len(entries) == 0 {
		return nil
	}
	seen := make(map[string]bool)
	var out []TweetMedia
	for _, m := range entries {
		mType := strings.ToLower(strings.TrimSpace(strVal(m["type"])))
		if mType == "" {
			mType = "photo"
		}
		var urlStr string
		if mType == "video" || mType == "gif" || mType == "animated_gif" {
			// For videos/GIFs, capture the still poster thumbnail image (never .mp4 streams).
			urlStr = firstMediaURL(m, "thumbnail_url", "poster_url", "preview_image_url", "media_url_https")
			if urlStr == "" {
				continue
			}
			mType = "video_thumb"
		} else {
			urlStr = firstMediaURL(m, "url", "original_img_url", "media_url_https", "media_url", "src", "thumbnail_url")
			if urlStr == "" {
				continue
			}
			// Skip direct video streams accidentally tagged without type
			low := strings.ToLower(urlStr)
			if strings.Contains(low, ".mp4") || strings.Contains(low, ".m3u8") || strings.Contains(low, "video.twimg.com") {
				continue
			}
			mType = "photo"
		}
		if seen[urlStr] {
			continue
		}
		seen[urlStr] = true
		alt := strings.TrimSpace(firstNonEmptyStr(strVal(m["altText"]), strVal(m["alt_text"]), strVal(m["ext_alt_text"]), strVal(m["alt"])))
		out = append(out, TweetMedia{
			MediaIndex: len(out),
			MediaType:  mType,
			RemoteURL:  urlStr,
			Width:      int64Val(m["width"]),
			Height:     int64Val(m["height"]),
			AltText:    alt,
		})
	}
	return out
}

func firstMediaURL(m map[string]any, keys ...string) string {
	for _, k := range keys {
		if s := strings.TrimSpace(strVal(m[k])); strings.HasPrefix(s, "http://") || strings.HasPrefix(s, "https://") {
			return s
		}
	}
	return ""
}

func strVal(v any) string {
	if s, ok := v.(string); ok {
		return s
	}
	return ""
}

func int64Val(v any) int64 {
	switch n := v.(type) {
	case float64:
		return int64(n)
	case int64:
		return n
	case int:
		return int64(n)
	}
	return 0
}

func firstNonEmptyStr(vals ...string) string {
	for _, v := range vals {
		if strings.TrimSpace(v) != "" {
			return v
		}
	}
	return ""
}

// UpsertTweetMedia inserts or updates media metadata for a tweet without clobbering
// already-downloaded local_path, ocr_text, or vision_summary values.
func UpsertTweetMedia(db *sqlite.DB, tweetID string, items []TweetMedia) int {
	if db == nil || strings.TrimSpace(tweetID) == "" || len(items) == 0 {
		return 0
	}
	// Wave 62: verify parent tweet exists so orphan tweet_media rows can never be created.
	var tweetExists int64
	if err := db.Query("SELECT 1 FROM tweets WHERE tweet_id=? LIMIT 1", func(st *sqlite.Stmt) error {
		tweetExists = 1
		return nil
	}, tweetID); err != nil || tweetExists == 0 {
		return 0
	}
	n := 0
	for i, it := range items {
		if strings.TrimSpace(it.RemoteURL) == "" {
			continue
		}
		idx := it.MediaIndex
		if idx < 0 {
			idx = i
		}
		mType := it.MediaType
		if mType == "" {
			mType = "photo"
		}
		_, err := db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, width, height, alt_text)
			VALUES (?,?,?,?,?,?,?)
			ON CONFLICT(tweet_id, media_index) DO UPDATE SET
				media_type=CASE WHEN excluded.media_type!='' THEN excluded.media_type ELSE tweet_media.media_type END,
				remote_url=CASE WHEN excluded.remote_url!='' THEN excluded.remote_url ELSE tweet_media.remote_url END,
				width=CASE WHEN excluded.width>0 THEN excluded.width ELSE tweet_media.width END,
				height=CASE WHEN excluded.height>0 THEN excluded.height ELSE tweet_media.height END,
				alt_text=CASE WHEN COALESCE(tweet_media.alt_text,'')='' AND COALESCE(excluded.alt_text,'')!='' THEN excluded.alt_text ELSE tweet_media.alt_text END`,
			tweetID, idx, mType, it.RemoteURL, it.Width, it.Height, nullableStr(it.AltText))
		if err == nil {
			n++
		}
	}
	return n
}

// GetTweetMedia returns all saved media attachments for a tweet_id.
func (e *Engine) GetTweetMedia(tweetID string) []TweetMedia {
	if e == nil || e.DB == nil || strings.TrimSpace(tweetID) == "" {
		return nil
	}
	var out []TweetMedia
	_ = e.DB.Query(`SELECT tweet_id, media_index, COALESCE(media_type,'photo'), COALESCE(remote_url,''),
		COALESCE(local_path,''), COALESCE(mime_type,''), COALESCE(bytes,0), COALESCE(width,0), COALESCE(height,0),
		COALESCE(alt_text,''), COALESCE(ocr_text,''), COALESCE(vision_summary,''), COALESCE(downloaded_at,''), COALESCE(processed_at,''), COALESCE(error,'')
		FROM tweet_media WHERE tweet_id=? ORDER BY media_index ASC`,
		func(st *sqlite.Stmt) error {
			lp := st.ColumnText(4)
			serveURL := ""
			if lp != "" {
				serveURL = "/v1/media/x/" + filepath.Base(lp)
			}
			out = append(out, TweetMedia{
				TweetID:       st.ColumnText(0),
				MediaIndex:    int(st.ColumnInt64(1)),
				MediaType:     st.ColumnText(2),
				RemoteURL:     st.ColumnText(3),
				LocalPath:     lp,
				ServeURL:      serveURL,
				MimeType:      st.ColumnText(5),
				Bytes:         st.ColumnInt64(6),
				Width:         st.ColumnInt64(7),
				Height:        st.ColumnInt64(8),
				AltText:       st.ColumnText(9),
				OCRText:       st.ColumnText(10),
				VisionSummary: st.ColumnText(11),
				DownloadedAt:  st.ColumnText(12),
				ProcessedAt:   st.ColumnText(13),
				Error:         st.ColumnText(14),
			})
			return nil
		}, tweetID)
	return out
}

// FormatTweetMediaSection formats attached image details (local path, alt text, vision summary, extracted text)
// for inclusion in ReadSource / Pull / GetTweet outputs.
func (e *Engine) FormatTweetMediaSection(tweetID string) string {
	return e.formatTweetMediaSectionLabeled(tweetID, "### Attached Images")
}

// FormatQuotedMediaSection uses a distinct sub-heading so quote-tweets with
// images never emit duplicate "### Attached Images" headers.
func (e *Engine) FormatQuotedMediaSection(tweetID string) string {
	return e.formatTweetMediaSectionLabeled(tweetID, "#### Quoted Tweet Images")
}

func (e *Engine) formatTweetMediaSectionLabeled(tweetID, heading string) string {
	items := e.GetTweetMedia(tweetID)
	if len(items) == 0 {
		return ""
	}
	var sb strings.Builder
	sb.WriteString(fmt.Sprintf("\n\n%s (%d)", heading, len(items)))
	for _, it := range items {
		sb.WriteString(fmt.Sprintf("\n- Image %d (%s):", it.MediaIndex+1, it.MediaType))
		if it.LocalPath != "" {
			sb.WriteString(" downloaded=true")
		} else if it.RemoteURL != "" {
			sb.WriteString(" url=" + it.RemoteURL)
		}
		if it.AltText != "" {
			sb.WriteString("\n  alt: " + it.AltText)
		}
		if it.VisionSummary != "" {
			sb.WriteString("\n  vision: " + it.VisionSummary)
		} else if it.OCRText != "" {
			sb.WriteString("\n  legacy_ocr_text: " + it.OCRText)
		}
	}
	return sb.String()
}

// resolveTweetIDsFromRefs expands tweet:, thread:, and article: refs into candidate tweet IDs.
func (e *Engine) resolveTweetIDsFromRefs(refs []string) []string {
	seen := make(map[string]bool)
	var tids []string
	add := func(id string) {
		id = strings.TrimSpace(id)
		if id != "" && !seen[id] {
			seen[id] = true
			tids = append(tids, id)
		}
	}
	for _, ref := range refs {
		r := strings.TrimSpace(ref)
		if r == "" {
			continue
		}
		r = strings.SplitN(strings.SplitN(r, "#", 2)[0], "@", 2)[0]
		switch {
		case strings.HasPrefix(r, "tweet:"):
			add(strings.TrimPrefix(r, "tweet:"))
		case strings.HasPrefix(r, "thread:"):
			thID := strings.TrimPrefix(r, "thread:")
			add(thID)
			_ = e.DB.Query("SELECT tweet_id FROM tweets WHERE thread_id=? ORDER BY posted_ts ASC LIMIT 12", func(st *sqlite.Stmt) error {
				add(st.ColumnText(0))
				return nil
			}, thID)
		case strings.HasPrefix(r, "article:"):
			artID := strings.TrimPrefix(r, "article:")
			_ = e.DB.Query("SELECT COALESCE(linked_tweet_id,'') FROM articles WHERE article_id=? LIMIT 1", func(st *sqlite.Stmt) error {
				add(st.ColumnText(0))
				return nil
			}, artID)
		default:
			// Bare numeric tweet_id
			allDigits := len(r) >= 10
			for _, c := range r {
				if c < '0' || c > '9' {
					allDigits = false
					break
				}
			}
			if allDigits {
				add(r)
			}
		}
	}
	return tids
}

// CollectMediaBlocks loads up to maxImages downloaded local images (capped at maxTotalBytes)
// for the given MCP refs and returns base64-encoded MCP image blocks.
func (e *Engine) CollectMediaBlocks(refs []string, maxImages int, maxTotalBytes int) []MCPImageBlock {
	if e == nil || e.DB == nil || len(refs) == 0 {
		return nil
	}
	if maxImages <= 0 {
		maxImages = 4
	}
	if maxTotalBytes <= 0 {
		maxTotalBytes = 3500000
	}
	tids := e.resolveTweetIDsFromRefs(refs)
	var liPostIDs []string
	seenLI := map[string]bool{}
	for _, r := range refs {
		r = strings.TrimSpace(r)
		if strings.HasPrefix(strings.ToLower(r), "linkedin:") {
			pid := strings.TrimSpace(r[len("linkedin:"):])
			if pid != "" && !seenLI[pid] {
				seenLI[pid] = true
				liPostIDs = append(liPostIDs, pid)
			}
		}
	}
	if len(tids) == 0 && len(liPostIDs) == 0 {
		return nil
	}
	var blocks []MCPImageBlock
	usedBytes := 0
	for _, tid := range tids {
		if len(blocks) >= maxImages {
			break
		}
		for _, m := range e.GetTweetMedia(tid) {
			if len(blocks) >= maxImages {
				break
			}
			if m.LocalPath == "" {
				continue
			}
			fullPath := m.LocalPath
			if !filepath.IsAbs(fullPath) {
				fullPath = filepath.Join(e.DataDir, fullPath)
			}
			info, err := os.Stat(fullPath)
			if err != nil || info.IsDir() || info.Size() == 0 || info.Size() > int64(maxTotalBytes) {
				continue
			}
			b64Est := ((int(info.Size()) + 2) / 3) * 4
			if usedBytes+b64Est > maxTotalBytes && len(blocks) > 0 {
				continue
			}
			raw, err := os.ReadFile(fullPath)
			if err != nil || len(raw) == 0 {
				continue
			}
			mime := m.MimeType
			if mime == "" {
				mime = detectImageMime(fullPath, raw)
			}
			b64 := base64.StdEncoding.EncodeToString(raw)
			blocks = append(blocks, MCPImageBlock{
				TweetID:    m.TweetID,
				MediaIndex: m.MediaIndex,
				LocalPath:  m.LocalPath,
				MimeType:   mime,
				Base64Data: b64,
			})
			usedBytes += len(b64)
		}
	}
	// Wave 96 (Area E P2-1): also collect native MCP image blocks for linkedin:<post_id> refs.
	if len(liPostIDs) > 0 && len(blocks) < maxImages && linkedInTableExists(e.DB, "linkedin_media") {
		for _, pid := range liPostIDs {
			if len(blocks) >= maxImages {
				break
			}
			_ = e.DB.Query(`SELECT media_index, COALESCE(local_path,'') FROM linkedin_media WHERE post_id=? ORDER BY media_index ASC`,
				func(st *sqlite.Stmt) error {
					if len(blocks) >= maxImages {
						return nil
					}
					idx := int(st.ColumnInt64(0))
					lp := strings.TrimSpace(st.ColumnText(1))
					mime := "" 
					if lp == "" {
						return nil
					}
					fullPath := lp
					if !filepath.IsAbs(fullPath) {
						fullPath = filepath.Join(e.DataDir, fullPath)
					}
					info, err := os.Stat(fullPath)
					if err != nil || info.IsDir() || info.Size() == 0 || info.Size() > int64(maxTotalBytes) {
						return nil
					}
					b64Est := ((int(info.Size()) + 2) / 3) * 4
					if usedBytes+b64Est > maxTotalBytes && len(blocks) > 0 {
						return nil
					}
					raw, err := os.ReadFile(fullPath)
					if err != nil || len(raw) == 0 {
						return nil
					}
					if mime == "" {
						mime = detectImageMime(fullPath, raw)
					}
					b64 := base64.StdEncoding.EncodeToString(raw)
					blocks = append(blocks, MCPImageBlock{
						TweetID:    "linkedin:" + pid,
						MediaIndex: idx,
						LocalPath:  lp,
						MimeType:   mime,
						Base64Data: b64,
					})
					usedBytes += len(b64)
					return nil
				}, pid)
		}
	}
	return blocks
}

func formatParentTweetMediaHeader(handle, postedAt, cleanText string) string {
	h := strings.TrimSpace(handle)
	if h != "" {
		h = CanonicalHandle(h)
	}
	datePart := ""
	if len(postedAt) >= 10 {
		datePart = postedAt[:10]
	}
	snip := strings.Join(strings.Fields(cleanText), " ")
	if r := []rune(snip); len(r) > 160 {
		snip = string(r[:159]) + "…"
	}
	if h == "" && datePart == "" && snip == "" {
		return ""
	}
	if h == "" {
		h = "@unknown"
	}
	prefix := h
	if datePart != "" {
		prefix = h + " · " + datePart
	}
	if snip != "" {
		return prefix + " — " + snip
	}
	return prefix
}

// ReadMedia returns formatted media metadata + OCR/vision text AND native MCP image blocks for a ref.
func (e *Engine) ReadMedia(ref string, includeImages bool) (string, []MCPImageBlock, error) {
	if strings.HasPrefix(strings.ToLower(strings.TrimSpace(ref)), "linkedin:") {
		return e.readLinkedInMedia(ref, includeImages)
	}
	tids := e.resolveTweetIDsFromRefs([]string{ref})
	if len(tids) == 0 {
		return fmt.Sprintf("No media reference resolved from '%s'. Pass tweet:<id>, thread:<id>, article:<id>, or linkedin:<id>.", ref), nil, nil
	}
	var sb strings.Builder
	var blockRefs []string
	total := 0
	for _, tid := range tids {
		var handle, postedAt, cleanText, quoteID string
		_ = e.DB.Query(`SELECT COALESCE(author_handle,''), COALESCE(posted_at,''), COALESCE(clean_text,''), COALESCE(quote_tweet_id,'')
			FROM tweets WHERE tweet_id=? LIMIT 1`, func(st *sqlite.Stmt) error {
			handle = st.ColumnText(0)
			postedAt = st.ColumnText(1)
			cleanText = st.ColumnText(2)
			quoteID = strings.TrimSpace(st.ColumnText(3))
			return nil
		}, tid)

		items := e.GetTweetMedia(tid)
		mediaTweetID := tid
		quotedFallback := false
		if len(items) == 0 && quoteID != "" {
			if qItems := e.GetTweetMedia(quoteID); len(qItems) > 0 {
				items = qItems
				mediaTweetID = quoteID
				quotedFallback = true
			}
		}
		if len(items) == 0 {
			continue
		}
		blockRefs = append(blockRefs, "tweet:"+mediaTweetID)
		if hdr := formatParentTweetMediaHeader(handle, postedAt, cleanText); hdr != "" {
			sb.WriteString(hdr + "\n")
		}
		if quotedFallback {
			sb.WriteString(fmt.Sprintf("[Media from quoted tweet:%s] (%d item(s))", mediaTweetID, len(items)))
		} else {
			sb.WriteString(fmt.Sprintf("[Media for tweet:%s] (%d item(s))", tid, len(items)))
		}
		for _, it := range items {
			total++
			sb.WriteString(fmt.Sprintf("\n- #%d [%s] %dx%d", it.MediaIndex+1, it.MediaType, it.Width, it.Height))
			if it.LocalPath != "" {
				sb.WriteString(fmt.Sprintf(" | downloaded=true (%d bytes, %s)", it.Bytes, it.MimeType))
			} else {
				sb.WriteString(" | downloaded=false | remote: " + it.RemoteURL)
			}
			if it.AltText != "" {
				sb.WriteString("\n  alt_text: " + it.AltText)
			}
			if it.VisionSummary != "" {
				sb.WriteString("\n  vision_summary: " + it.VisionSummary)
			} else if it.OCRText != "" {
				sb.WriteString("\n  legacy_ocr_text: " + it.OCRText)
			}
			if it.Error != "" {
				sb.WriteString("\n  error: " + it.Error)
			}
		}
		sb.WriteString("\n")
	}
	if total == 0 {
		return fmt.Sprintf("No media attachments recorded for '%s'.", ref), nil, nil
	}
	var blocks []MCPImageBlock
	if includeImages {
		blocks = e.CollectMediaBlocks(blockRefs, 6, 4500000)
	}
	return strings.TrimSpace(sb.String()), blocks, nil
}

func (e *Engine) readLinkedInMedia(ref string, includeImages bool) (string, []MCPImageBlock, error) {
	if e == nil || e.DB == nil {
		return fmt.Sprintf("No media attachments recorded for '%s'.", ref), nil, nil
	}
	r := strings.TrimSpace(ref)
	postID := strings.TrimSpace(r[len("linkedin:"):])
	postID = strings.SplitN(strings.SplitN(postID, "#", 2)[0], "@", 2)[0]
	if postID == "" || !linkedInTableExists(e.DB, "linkedin_media") {
		return fmt.Sprintf("No LinkedIn media attachments recorded for '%s'.", ref), nil, nil
	}
	var handle, authorName, postedAt, text string
	foundPost := false
	if linkedInTableExists(e.DB, "linkedin_posts") && linkedInTableExists(e.DB, "linkedin_experts") {
		_ = e.DB.Query(`SELECT COALESCE(lp.author_handle,''), COALESCE(lp.author_name,''), COALESCE(NULLIF(lp.posted_at,''), lp.fetched_at, ''), COALESCE(lp.text,'')
			FROM linkedin_posts lp
			JOIN linkedin_experts le ON lower(le.handle) = lower(lp.author_handle) AND le.enabled = 1
			WHERE lp.post_id=? LIMIT 1`, func(st *sqlite.Stmt) error {
			foundPost = true
			handle = st.ColumnText(0)
			authorName = st.ColumnText(1)
			postedAt = st.ColumnText(2)
			text = st.ColumnText(3)
			return nil
		}, postID)
	}
	if !foundPost {
		return fmt.Sprintf("No media attachments recorded for '%s'.", ref), nil, nil
	}
	var items []LinkedInMedia
	_ = e.DB.Query(`SELECT id, post_id, media_index, COALESCE(media_type,'image'), COALESCE(url,''),
		COALESCE(local_path,''), COALESCE(vision_summary,''), COALESCE(downloaded_at,''), COALESCE(processed_at,'')
		FROM linkedin_media WHERE post_id=? ORDER BY media_index ASC`, func(st *sqlite.Stmt) error {
		items = append(items, LinkedInMedia{
			ID:            st.ColumnInt64(0),
			PostID:        st.ColumnText(1),
			MediaIndex:    int(st.ColumnInt64(2)),
			MediaType:     st.ColumnText(3),
			URL:           st.ColumnText(4),
			LocalPath:     st.ColumnText(5),
			VisionSummary: st.ColumnText(6),
			DownloadedAt:  st.ColumnText(7),
			ProcessedAt:   st.ColumnText(8),
		})
		return nil
	}, postID)
	if len(items) == 0 {
		return fmt.Sprintf("No media attachments recorded for '%s'.", ref), nil, nil
	}
	var sb strings.Builder
	who := handle
	if strings.TrimSpace(authorName) != "" {
		who = strings.TrimSpace(authorName)
	}
	if hdr := formatParentTweetMediaHeader(who, postedAt, text); hdr != "" {
		sb.WriteString(hdr + "\n")
	}
	sb.WriteString(fmt.Sprintf("[Media for linkedin:%s] (%d item(s))", postID, len(items)))
	var blocks []MCPImageBlock
	usedBytes := 0
	for _, it := range items {
		sb.WriteString(fmt.Sprintf("\n- #%d [%s]", it.MediaIndex+1, it.MediaType))
		if it.LocalPath != "" {
			sb.WriteString(" | downloaded=true")
		} else if it.URL != "" {
			sb.WriteString(" | downloaded=false | remote: " + it.URL)
		}
		if strings.TrimSpace(it.VisionSummary) != "" {
			sb.WriteString("\n  vision_summary: " + strings.TrimSpace(it.VisionSummary))
		}
		if includeImages && it.LocalPath != "" && len(blocks) < 6 {
			fullPath := it.LocalPath
			if !filepath.IsAbs(fullPath) {
				fullPath = filepath.Join(e.DataDir, fullPath)
			}
			if info, serr := os.Stat(fullPath); serr == nil && !info.IsDir() && info.Size() > 0 && info.Size() <= 4500000 {
				b64Est := ((int(info.Size()) + 2) / 3) * 4
				if usedBytes+b64Est <= 4500000 || len(blocks) == 0 {
					if raw, rerr := os.ReadFile(fullPath); rerr == nil && len(raw) > 0 {
						b64 := base64.StdEncoding.EncodeToString(raw)
						blocks = append(blocks, MCPImageBlock{
							TweetID:    "linkedin:" + postID,
							MediaIndex: it.MediaIndex,
							LocalPath:  it.LocalPath,
							MimeType:   detectImageMime(fullPath, raw),
							Base64Data: b64,
						})
						usedBytes += len(b64)
					}
				}
			}
		}
	}
	return strings.TrimSpace(sb.String()), blocks, nil
}

// MediaStats returns aggregate counts for tweet_media (used by /v1/status).
func (e *Engine) MediaStats() map[string]any {
	var total, downloaded, processed, pendingDL, pendingVis, failed int64
	// Wave 93E: bookmark-aware guard for minimal schemas without is_bookmarked.
	bmOr := ""
	if e.hasTableColumn("tweets", "is_bookmarked") {
		bmOr = " OR COALESCE(t.is_bookmarked,0)=1"
	}
	// Wave 72 Area B/I P2-7: Exclude ad/story rows (and already vision-processed rows) from failed count.
	_ = e.DB.Query(`SELECT
		COUNT(*),
		COALESCE(SUM(CASE WHEN COALESCE(m.local_path,'')!='' THEN 1 ELSE 0 END), 0),
		COALESCE(SUM(CASE WHEN COALESCE(m.processed_at,'')!='' THEN 1 ELSE 0 END), 0),
		COALESCE(SUM(CASE WHEN COALESCE(m.error,'') NOT IN ('', 'skipped_blank_frame', 'skipped_policy_class')
			AND (COALESCE(t.ai_class,'') NOT IN ('ad','story')`+bmOr+`)
			AND NOT (COALESCE(m.processed_at,'')!='' AND TRIM(COALESCE(m.vision_summary,''))!='')
			THEN 1 ELSE 0 END), 0)
		FROM tweet_media m
		LEFT JOIN tweets t ON t.tweet_id = m.tweet_id`, func(st *sqlite.Stmt) error {
		total, downloaded, processed, failed = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2), st.ColumnInt64(3)
		return nil
	})
	var wlCount int64
	_ = e.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlCond := ""
	if wlCount > 0 {
		if e.hasTableColumn("tweets", "is_bookmarked") {
			wlCond = " AND (lower(ltrim(COALESCE(t.author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist) OR COALESCE(t.is_bookmarked, 0) = 1)"
		} else {
			wlCond = " AND lower(ltrim(COALESCE(t.author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
		}
	}
	// Align pending_download and pending_vision 1:1 with SyncMedia and DrainMedia filters.
	_ = e.DB.Query(`SELECT
		COALESCE(SUM(CASE WHEN COALESCE(m.local_path,'')='' AND COALESCE(m.remote_url,'')!='' AND COALESCE(m.error,'')='' THEN 1 ELSE 0 END), 0),
		COALESCE(SUM(CASE WHEN COALESCE(m.local_path,'')!='' AND COALESCE(m.processed_at,'')='' AND COALESCE(m.error,'')!='missing local file' THEN 1 ELSE 0 END), 0)
		FROM tweet_media m
		JOIN tweets t ON t.tweet_id = m.tweet_id
		WHERE (COALESCE(t.ai_class,'') NOT IN ('ad','story')`+bmOr+`)`+wlCond, func(st *sqlite.Stmt) error {
		pendingDL, pendingVis = st.ColumnInt64(0), st.ColumnInt64(1)
		return nil
	})
	var unregistered int64
	_ = e.DB.Query(`SELECT COUNT(*) FROM tweets t
		LEFT JOIN tweet_media tm ON tm.tweet_id = t.tweet_id
		WHERE COALESCE(t.unread_media,0) > 0 AND tm.tweet_id IS NULL AND (COALESCE(t.ai_class,'') NOT IN ('ad','story')`+bmOr+`)`+wlCond, func(st *sqlite.Stmt) error {
		unregistered = st.ColumnInt64(0)
		return nil
	})
	return map[string]any{
		"total":                     total,
		"downloaded":                downloaded,
		"processed":                 processed,
		"pending_download":          pendingDL,
		"pending_vision":            pendingVis,
		"failed":                    failed,
		"unregistered_media_tweets": unregistered,
	}
}

func detectImageMime(path string, data []byte) string {
	if len(data) >= 12 {
		if data[0] == 0xFF && data[1] == 0xD8 && data[2] == 0xFF {
			return "image/jpeg"
		}
		if data[0] == 0x89 && data[1] == 'P' && data[2] == 'N' && data[3] == 'G' {
			return "image/png"
		}
		if string(data[0:4]) == "GIF8" {
			return "image/gif"
		}
		if string(data[0:4]) == "RIFF" && string(data[8:12]) == "WEBP" {
			return "image/webp"
		}
	}
	switch strings.ToLower(filepath.Ext(path)) {
	case ".png":
		return "image/png"
	case ".webp":
		return "image/webp"
	case ".gif":
		return "image/gif"
	default:
		return "image/jpeg"
	}
}
