package search

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"

	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/sqlite"
)

// LinkedInExpert represents one tracked LinkedIn creator in linkedin_experts.
type LinkedInExpert struct {
	Handle       string `json:"handle"`
	ProfileURL   string `json:"profile_url"`
	DisplayName  string `json:"display_name"`
	Enabled      bool   `json:"enabled"`
	LastSyncedAt string `json:"last_synced_at,omitempty"`
	LastError    string `json:"last_error,omitempty"`
	AddedAt      string `json:"added_at"`
	PostCount    int64  `json:"post_count"`
	MediaCount   int64  `json:"media_count"`
}

// LinkedInMedia represents one image/media item linked to a LinkedIn post.
type LinkedInMedia struct {
	ID            int64  `json:"id"`
	PostID        string `json:"post_id"`
	MediaIndex    int    `json:"media_index"`
	MediaType     string `json:"media_type"`
	URL           string `json:"url"`
	LocalPath     string `json:"local_path,omitempty"`
	VisionSummary string `json:"vision_summary,omitempty"`
	DownloadedAt  string `json:"downloaded_at,omitempty"`
	ProcessedAt   string `json:"processed_at,omitempty"`
	Error         string `json:"error,omitempty"`
}

// LinkedInPost represents one full untruncated LinkedIn post with nested media.
type LinkedInPost struct {
	PostID       string          `json:"post_id"`
	AuthorHandle string          `json:"author_handle"`
	AuthorName   string          `json:"author_name"`
	PostURL      string          `json:"post_url"`
	Text         string          `json:"text"`
	PostedAt     string          `json:"posted_at,omitempty"`
	Likes        int64           `json:"likes"`
	Comments     int64           `json:"comments"`
	Reposts      int64           `json:"reposts"`
	MediaCount   int64           `json:"media_count"`
	ContentState string          `json:"content_state,omitempty"`
	FetchedAt    string          `json:"fetched_at"`
	Media        []LinkedInMedia `json:"media"`
}

// EnsureWave72Schema applies idempotent D-128 (X Bookmarks) and D-129 (LinkedIn)
// SQLite schema migrations and seeds default LinkedIn experts when the table is empty.
func EnsureWave72Schema(db *sqlite.DB) {
	if db == nil {
		return
	}
	// D-128: X Bookmarks columns on tweets (ignore duplicate column error if already present).
	var hasTweetsTable int64
	_ = db.Query(`SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='tweets'`, func(st *sqlite.Stmt) error {
		hasTweetsTable = st.ColumnInt64(0)
		return nil
	})
	if hasTweetsTable > 0 {
		_, _ = db.ExecArgs(`ALTER TABLE tweets ADD COLUMN is_bookmarked INTEGER NOT NULL DEFAULT 0`)
		_, _ = db.ExecArgs(`ALTER TABLE tweets ADD COLUMN bookmarked_at TEXT`)
	}

	// D-129: LinkedIn Cloud Experts tables + FTS5 index.
	_, _ = db.ExecArgs(`CREATE TABLE IF NOT EXISTS linkedin_experts (
		handle TEXT PRIMARY KEY,
		profile_url TEXT NOT NULL,
		display_name TEXT DEFAULT '',
		enabled INTEGER NOT NULL DEFAULT 1,
		last_synced_at TEXT,
		last_error TEXT,
		added_at TEXT NOT NULL
	)`)
	_, _ = db.ExecArgs(`CREATE TABLE IF NOT EXISTS linkedin_posts (
		post_id TEXT PRIMARY KEY,
		author_handle TEXT NOT NULL,
		author_name TEXT DEFAULT '',
		post_url TEXT DEFAULT '',
		text TEXT NOT NULL,
		posted_at TEXT,
		likes INTEGER DEFAULT 0,
		comments INTEGER DEFAULT 0,
		reposts INTEGER DEFAULT 0,
		media_count INTEGER DEFAULT 0,
		content_state TEXT DEFAULT 'complete',
		fetched_at TEXT NOT NULL
	)`)
	_, _ = db.ExecArgs(`ALTER TABLE linkedin_posts ADD COLUMN content_state TEXT DEFAULT 'complete'`)
	_, _ = db.ExecArgs(`CREATE INDEX IF NOT EXISTS idx_linkedin_posts_author ON linkedin_posts(author_handle, posted_at DESC)`)
	_, _ = db.ExecArgs(`CREATE TABLE IF NOT EXISTS linkedin_media (
		id INTEGER PRIMARY KEY AUTOINCREMENT,
		post_id TEXT NOT NULL,
		media_index INTEGER NOT NULL,
		media_type TEXT DEFAULT 'image',
		url TEXT NOT NULL,
		local_path TEXT DEFAULT '',
		vision_summary TEXT DEFAULT '',
		downloaded_at TEXT,
		processed_at TEXT,
		UNIQUE(post_id, media_index)
	)`)
	// Idempotent migrations for pre-existing linkedin_media tables (errors are expected on re-run).
	_, _ = db.ExecArgs(`ALTER TABLE linkedin_media ADD COLUMN error TEXT DEFAULT ''`)
	_, _ = db.ExecArgs(`CREATE VIRTUAL TABLE IF NOT EXISTS linkedin_media_fts USING fts5(post_id UNINDEXED, media_index UNINDEXED, vision_summary)`)
	// Wave 105: incrementally backfill any missing linkedin_media_fts rows even when non-empty.
	_, _ = db.ExecArgs(`INSERT INTO linkedin_media_fts(post_id, media_index, vision_summary)
		SELECT m.post_id, m.media_index, m.vision_summary FROM linkedin_media m
		WHERE TRIM(COALESCE(m.vision_summary,'')) != ''
		  AND NOT EXISTS (
			SELECT 1 FROM linkedin_media_fts f
			WHERE f.post_id = m.post_id AND f.media_index = m.media_index
		  )`)
	_, _ = db.ExecArgs(`CREATE VIRTUAL TABLE IF NOT EXISTS linkedin_posts_fts USING fts5(
		post_id UNINDEXED,
		author_handle,
		author_name,
		text
	)`)

	// Seed initial LinkedIn experts idempotently if linkedin_experts is empty.
	var liCount int64
	_ = db.Query(`SELECT COUNT(*) FROM linkedin_experts`, func(st *sqlite.Stmt) error {
		liCount = st.ColumnInt64(0)
		return nil
	})
	if liCount == 0 {
		nowISO := time.Now().UTC().Format(time.RFC3339)
		_, _ = db.ExecArgs(
			`INSERT OR IGNORE INTO linkedin_experts(handle, profile_url, display_name, enabled, added_at) VALUES (?, ?, ?, 1, ?)`,
			"nick-abraham", "https://www.linkedin.com/in/nick-abraham/", "Nick Abraham", nowISO,
		)
		_, _ = db.ExecArgs(
			`INSERT OR IGNORE INTO linkedin_experts(handle, profile_url, display_name, enabled, added_at) VALUES (?, ?, ?, 1, ?)`,
			"outboundphd", "https://www.linkedin.com/in/outboundphd/", "Outbound PhD", nowISO,
		)
	}
}

// NormalizeLinkedInHandle normalizes a LinkedIn profile URL or handle into (slug, canonicalProfileURL, ok).
// Accepts forms like "https://www.linkedin.com/in/nick-abraham/?trk=...", "linkedin.com/in/nick-abraham",
// "@nick-abraham", or "nick-abraham".
func NormalizeLinkedInHandle(raw string) (string, string, bool) {
	s := strings.TrimSpace(raw)
	if s == "" {
		return "", "", false
	}
	// Strip query string and fragment
	if idx := strings.IndexAny(s, "?#"); idx >= 0 {
		s = s[:idx]
	}
	s = strings.TrimSpace(strings.TrimRight(s, "/"))
	low := strings.ToLower(s)
	if pos := strings.Index(low, "linkedin.com/in/"); pos >= 0 {
		s = s[pos+len("linkedin.com/in/"):]
	} else if strings.HasPrefix(low, "/in/") {
		s = s[4:]
	} else if strings.HasPrefix(low, "in/") {
		s = s[3:]
	}
	if slash := strings.IndexByte(s, '/'); slash >= 0 {
		s = s[:slash]
	}
	s = strings.ToLower(strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(s), "@")))
	if s == "" || len(s) > 120 {
		return "", "", false
	}
	for _, r := range s {
		if !((r >= 'a' && r <= 'z') || (r >= '0' && r <= '9') || r == '-' || r == '_' || r == '.') {
			return "", "", false
		}
	}
	return s, fmt.Sprintf("https://www.linkedin.com/in/%s/", s), true
}

func linkedInTableExists(db *sqlite.DB, table string) bool {
	if db == nil {
		return false
	}
	var cnt int64
	_ = db.Query(`SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name=?`, func(st *sqlite.Stmt) error {
		cnt = st.ColumnInt64(0)
		return nil
	}, table)
	return cnt > 0
}

// ListLinkedInExperts returns all configured LinkedIn experts with live SQL post_count & media_count.
func (e *Engine) ListLinkedInExperts() []LinkedInExpert {
	if e == nil || e.DB == nil {
		return []LinkedInExpert{}
	}
	EnsureWave72Schema(e.DB)
	out := []LinkedInExpert{}
	_ = e.DB.Query(`SELECT le.handle, le.profile_url, COALESCE(le.display_name,''), le.enabled,
		COALESCE(le.last_synced_at,''), COALESCE(le.last_error,''), COALESCE(le.added_at,''),
		COUNT(DISTINCT p.post_id), COUNT(DISTINCT m.id)
		FROM linkedin_experts le
		LEFT JOIN linkedin_posts p ON LOWER(p.author_handle) = LOWER(le.handle)
		LEFT JOIN linkedin_media m ON m.post_id = p.post_id
		GROUP BY le.handle, le.profile_url, le.display_name, le.enabled, le.last_synced_at, le.last_error, le.added_at
		ORDER BY le.added_at DESC, le.handle ASC`, func(st *sqlite.Stmt) error {
		out = append(out, LinkedInExpert{
			Handle:       st.ColumnText(0),
			ProfileURL:   st.ColumnText(1),
			DisplayName:  st.ColumnText(2),
			Enabled:      st.ColumnInt64(3) != 0,
			LastSyncedAt: st.ColumnText(4),
			LastError:    st.ColumnText(5),
			AddedAt:      st.ColumnText(6),
			PostCount:    st.ColumnInt64(7),
			MediaCount:   st.ColumnInt64(8),
		})
		return nil
	})
	return out
}

// SetLinkedInExpertEnabled toggles an existing LinkedIn expert's enabled flag.
func (e *Engine) SetLinkedInExpertEnabled(rawHandle string, enabled bool) (*LinkedInExpert, bool, error) {
	if e == nil || e.DB == nil {
		return nil, false, fmt.Errorf("database unavailable")
	}
	EnsureWave72Schema(e.DB)
	slug, _, ok := NormalizeLinkedInHandle(rawHandle)
	if !ok {
		return nil, false, fmt.Errorf("invalid LinkedIn handle: %q", rawHandle)
	}
	enInt := 0
	if enabled {
		enInt = 1
	}
	n, err := e.DB.ExecArgs(`UPDATE linkedin_experts SET enabled = ? WHERE handle = ?`, enInt, slug)
	if err != nil {
		return nil, false, err
	}
	if n == 0 {
		return nil, false, nil
	}
	var rec LinkedInExpert
	found := false
	_ = e.DB.Query(`SELECT le.handle, le.profile_url, COALESCE(le.display_name,''), le.enabled,
		COALESCE(le.last_synced_at,''), COALESCE(le.last_error,''), COALESCE(le.added_at,''),
		COUNT(DISTINCT p.post_id), COUNT(DISTINCT m.id)
		FROM linkedin_experts le
		LEFT JOIN linkedin_posts p ON LOWER(p.author_handle) = LOWER(le.handle)
		LEFT JOIN linkedin_media m ON m.post_id = p.post_id
		WHERE le.handle = ?
		GROUP BY le.handle, le.profile_url, le.display_name, le.enabled, le.last_synced_at, le.last_error, le.added_at
		LIMIT 1`, func(st *sqlite.Stmt) error {
		found = true
		rec = LinkedInExpert{
			Handle:       st.ColumnText(0),
			ProfileURL:   st.ColumnText(1),
			DisplayName:  st.ColumnText(2),
			Enabled:      st.ColumnInt64(3) != 0,
			LastSyncedAt: st.ColumnText(4),
			LastError:    st.ColumnText(5),
			AddedAt:      st.ColumnText(6),
			PostCount:    st.ColumnInt64(7),
			MediaCount:   st.ColumnInt64(8),
		}
		return nil
	}, slug)
	return &rec, found, nil
}

// LinkedInStatus returns live aggregate counts for GET /v1/linkedin/status
// matching both legacy 6-key consumers and extension/src/api.ts LinkedInStatusData.
func (e *Engine) LinkedInStatus() map[string]any {
	if e == nil || e.DB == nil {
		return map[string]any{
			"expert_count":          int64(0),
			"enabled_experts":       int64(0),
			"post_count":            int64(0),
			"media_count":           int64(0),
			"pending_media":         int64(0),
			"pending_vision":        int64(0),
			"experts_total":         int64(0),
			"experts_enabled":       int64(0),
			"posts_total":           int64(0),
			"media_total":           int64(0),
			"last_synced_at":        nil,
			"last_error":            (*string)(nil),
			"missing_optional":      true,
			"linkedin_feed_missing": true,
		}
	}
	EnsureWave72Schema(e.DB)
	var expertCount, enabledExperts, postCount, mediaCount, pendingMedia, pendingVision int64
	var lastSyncedAt string
	_ = e.DB.Query(`SELECT COUNT(*), COALESCE(SUM(CASE WHEN enabled = 1 THEN 1 ELSE 0 END),0), COALESCE(MAX(NULLIF(last_synced_at,'')),'') FROM linkedin_experts`, func(st *sqlite.Stmt) error {
		expertCount = st.ColumnInt64(0)
		enabledExperts = st.ColumnInt64(1)
		lastSyncedAt = strings.TrimSpace(st.ColumnText(2))
		return nil
	})
	var lastFetchedAt string
	_ = e.DB.Query(`SELECT COUNT(*), COALESCE(MAX(NULLIF(p.fetched_at,'')),'') FROM linkedin_posts p JOIN linkedin_experts le ON LOWER(le.handle)=LOWER(p.author_handle) WHERE le.enabled=1`, func(st *sqlite.Stmt) error {
		postCount = st.ColumnInt64(0)
		lastFetchedAt = strings.TrimSpace(st.ColumnText(1))
		return nil
	})
	if lastSyncedAt == "" {
		lastSyncedAt = lastFetchedAt
	}
	var failedMedia int64
	_ = e.DB.Query(`SELECT COUNT(*),
		COALESCE(SUM(CASE WHEN COALESCE(local_path,'')='' AND COALESCE(url,'')!='' AND COALESCE(error,'')='' THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN COALESCE(local_path,'')!='' AND COALESCE(processed_at,'')='' AND COALESCE(vision_summary,'')='' AND COALESCE(error,'')='' THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN COALESCE(error,'')!='' THEN 1 ELSE 0 END),0)
		FROM linkedin_media`, func(st *sqlite.Stmt) error {
		mediaCount = st.ColumnInt64(0)
		pendingMedia = st.ColumnInt64(1)
		pendingVision = st.ColumnInt64(2)
		failedMedia = st.ColumnInt64(3)
		return nil
	})
	var latestErr string
	_ = e.DB.Query(`SELECT COALESCE(last_error,'') FROM linkedin_experts
		WHERE trim(COALESCE(last_error,'')) != ''
		ORDER BY COALESCE(NULLIF(last_synced_at,''), added_at, '') DESC, handle ASC LIMIT 1`,
		func(st *sqlite.Stmt) error {
			latestErr = strings.TrimSpace(st.ColumnText(0))
			return nil
		})
	var lastError *string
	if latestErr != "" {
		eCopy := latestErr
		lastError = &eCopy
	}
	var lastSyncedVal any
	if lastSyncedAt != "" {
		lastSyncedVal = lastSyncedAt
	}
	feedMissing := postCount == 0
	return map[string]any{
		"expert_count":          expertCount,
		"enabled_experts":       enabledExperts,
		"post_count":            postCount,
		"media_count":           mediaCount,
		"pending_media":         pendingMedia,
		"pending_vision":        pendingVision,
		"failed_media":          failedMedia,
		"experts_total":         expertCount,
		"experts_enabled":       enabledExperts,
		"posts_total":           postCount,
		"media_total":           mediaCount,
		"last_synced_at":        lastSyncedVal,
		"last_error":            lastError,
		"missing_optional":      feedMissing,
		"linkedin_feed_missing": feedMissing,
	}
}

// LinkedInVisionFunc is an optional callback invoked sequentially (D-125 1-worker CLI cap)
// by SyncLinkedInMedia to run Vision LLM on downloaded LinkedIn images.
var LinkedInVisionFunc func(eng *Engine, mediaID int64, absPath string) (string, error)

func linkedInGuessExt(u string) string {
	low := strings.ToLower(u)
	switch {
	case strings.Contains(low, ".png") || strings.Contains(low, "format=png"):
		return ".png"
	case strings.Contains(low, ".webp") || strings.Contains(low, "format=webp"):
		return ".webp"
	case strings.Contains(low, ".gif") || strings.Contains(low, "format=gif"):
		return ".gif"
	default:
		return ".jpg"
	}
}

func linkedInExtForMime(mime string) string {
	switch mime {
	case "image/png":
		return ".png"
	case "image/webp":
		return ".webp"
	case "image/gif":
		return ".gif"
	default:
		return ".jpg"
	}
}

func safeLinkedInMediaStem(postID string) string {
	var b strings.Builder
	for _, r := range postID {
		if (r >= 'a' && r <= 'z') || (r >= 'A' && r <= 'Z') || (r >= '0' && r <= '9') || r == '-' || r == '_' {
			b.WriteRune(r)
		} else {
			b.WriteByte('_')
		}
	}
	s := strings.Trim(b.String(), "_")
	if s == "" {
		s = "post"
	}
	if len(s) > 80 {
		s = s[len(s)-80:]
	}
	return s
}

// SyncLinkedInMedia downloads pending linkedin_media images into <DataDir>/media/linkedin/
// using curl.exe (zero net/http) and queues/runs Vision LLM sequentially respecting the
// D-125 1-worker CLI concurrency cap.
func (e *Engine) SyncLinkedInMedia(limit int) map[string]any {
	started := time.Now()
	if e == nil || e.DB == nil {
		return map[string]any{"attempted": 0, "downloaded": 0, "failed": 0, "vision_workers": 1, "vision_queued": 0, "vision_processed": 0}
	}
	EnsureWave72Schema(e.DB)
	if limit <= 0 {
		limit = 20
	}
	if limit > 60 {
		limit = 60
	}
	baseDir := e.DataDir
	if baseDir == "" {
		baseDir = "."
	}
	mediaDir := filepath.Join(baseDir, "media", "linkedin")
	_ = os.MkdirAll(mediaDir, 0o755)

	type liMediaTask struct {
		id         int64
		postID     string
		mediaIndex int
		url        string
	}
	// Wave 105: clear transient download/vision errors so temporary 503/429/network blips retry cleanly.
	_, _ = e.DB.ExecArgs(`UPDATE linkedin_media SET error=NULL
		WHERE COALESCE(error,'') != ''
		  AND (LOWER(error) LIKE '%503%' OR LOWER(error) LIKE '%429%' OR LOWER(error) LIKE '%timeout%'
		    OR LOWER(error) LIKE '%timed out%' OR LOWER(error) LIKE '%high demand%'
		    OR LOWER(error) LIKE '%connection reset%' OR LOWER(error) LIKE '%temporarily unavailable%'
		    OR LOWER(error) LIKE '%could not resolve%')`)
	var tasks []liMediaTask
	_ = e.DB.Query(`SELECT m.id, m.post_id, m.media_index, m.url FROM linkedin_media m
		LEFT JOIN linkedin_posts p ON p.post_id = m.post_id
		LEFT JOIN linkedin_experts le ON LOWER(le.handle) = LOWER(p.author_handle)
		WHERE COALESCE(m.local_path,'')='' AND COALESCE(m.url,'')!='' AND COALESCE(m.error,'')=''
		  AND (le.handle IS NULL OR le.enabled = 1)
		ORDER BY m.id DESC LIMIT ?`, func(st *sqlite.Stmt) error {
		tasks = append(tasks, liMediaTask{
			id:         st.ColumnInt64(0),
			postID:     st.ColumnText(1),
			mediaIndex: int(st.ColumnInt64(2)),
			url:        strings.TrimSpace(st.ColumnText(3)),
		})
		return nil
	}, limit)

	nowISO := time.Now().UTC().Format(time.RFC3339)
	downloaded, failed := 0, 0
	for _, task := range tasks {
		ext := linkedInGuessExt(task.url)
		stem := safeLinkedInMediaStem(task.postID)
		baseName := fmt.Sprintf("%s_%d%s", stem, task.mediaIndex, ext)
		finalPath := filepath.Join(mediaDir, baseName)
		tmpPath := finalPath + ".tmp"

		cmd := exec.Command("curl.exe", "-fsSL", "--max-time", "20", "--max-filesize", "10485760",
			"-A", "tweet-intelligence-core/2.0-go", "-o", tmpPath, task.url)
		cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: 0x08000000, HideWindow: true}
		if out, cerr := cmd.CombinedOutput(); cerr != nil {
			_ = os.Remove(tmpPath)
			errMsg := strings.TrimSpace(string(out))
			if errMsg == "" {
				errMsg = cerr.Error()
			}
			if len(errMsg) > 240 {
				errMsg = errMsg[:240]
			}
			_, _ = e.DB.ExecArgs(`UPDATE linkedin_media SET error=? WHERE id=?`, "download: "+errMsg, task.id)
			failed++
			continue
		}
		info, serr := os.Stat(tmpPath)
		if serr != nil || info.Size() == 0 {
			_ = os.Remove(tmpPath)
			_, _ = e.DB.ExecArgs(`UPDATE linkedin_media SET error=? WHERE id=?`, "download: empty file", task.id)
			failed++
			continue
		}
		hdr := make([]byte, 16)
		if f, ferr := os.Open(tmpPath); ferr == nil {
			n, _ := f.Read(hdr)
			hdr = hdr[:n]
			_ = f.Close()
		}
		mime := detectImageMime(finalPath, hdr)
		wantExt := linkedInExtForMime(mime)
		if wantExt != ext {
			baseName = fmt.Sprintf("%s_%d%s", stem, task.mediaIndex, wantExt)
			finalPath = filepath.Join(mediaDir, baseName)
		}
		_ = os.Remove(finalPath)
		if rerr := os.Rename(tmpPath, finalPath); rerr != nil {
			_ = os.Remove(tmpPath)
			_, _ = e.DB.ExecArgs(`UPDATE linkedin_media SET error=? WHERE id=?`, "rename: "+rerr.Error(), task.id)
			failed++
			continue
		}
		relPath := filepath.ToSlash(filepath.Join("media", "linkedin", baseName))
		_, _ = e.DB.ExecArgs(`UPDATE linkedin_media SET local_path=?, downloaded_at=?, error=NULL WHERE id=?`, relPath, nowISO, task.id)
		downloaded++
	}

	// D-125: Strictly 1-worker sequential Vision LLM pass for downloaded pending LinkedIn media.
	const maxVisionWorkers = 1
	type visTask struct {
		id         int64
		postID     string
		mediaIndex int
		localPath  string
	}
	var visTasks []visTask
	_ = e.DB.Query(`SELECT m.id, m.post_id, m.media_index, m.local_path FROM linkedin_media m
		LEFT JOIN linkedin_posts p ON p.post_id = m.post_id
		LEFT JOIN linkedin_experts le ON LOWER(le.handle) = LOWER(p.author_handle)
		WHERE COALESCE(m.local_path,'')!='' AND COALESCE(m.processed_at,'')='' AND COALESCE(m.vision_summary,'')='' AND COALESCE(m.error,'')=''
		  AND (le.handle IS NULL OR le.enabled = 1)
		ORDER BY m.id DESC LIMIT ?`, func(st *sqlite.Stmt) error {
		visTasks = append(visTasks, visTask{id: st.ColumnInt64(0), postID: st.ColumnText(1), mediaIndex: int(st.ColumnInt64(2)), localPath: st.ColumnText(3)})
		return nil
	}, limit)

	visionProcessed := 0
	refreshedPosts := map[string]bool{}
	if LinkedInVisionFunc != nil {
		for _, vt := range visTasks {
			absPath := vt.localPath
			if !filepath.IsAbs(absPath) {
				absPath = filepath.Join(baseDir, absPath)
			}
			if summary, verr := LinkedInVisionFunc(e, vt.id, absPath); verr == nil && strings.TrimSpace(summary) != "" {
				clean := strings.TrimSpace(summary)
				_, _ = e.DB.ExecArgs(`UPDATE linkedin_media SET vision_summary=?, processed_at=?, error=NULL WHERE id=?`,
					clean, time.Now().UTC().Format(time.RFC3339), vt.id)
				_, _ = e.DB.ExecArgs(`DELETE FROM linkedin_media_fts WHERE post_id = ? AND media_index = ?`, vt.postID, vt.mediaIndex)
				_, _ = e.DB.ExecArgs(`INSERT INTO linkedin_media_fts(post_id, media_index, vision_summary) VALUES (?, ?, ?)`, vt.postID, vt.mediaIndex, clean)
				visionProcessed++
				if strings.TrimSpace(vt.postID) != "" {
					refreshedPosts[vt.postID] = true
				}
			} else if verr != nil {
				msg := strings.TrimSpace(verr.Error())
				if len(msg) > 240 {
					msg = msg[:240]
				}
				_, _ = e.DB.ExecArgs(`UPDATE linkedin_media SET error=? WHERE id=?`, "vision: "+msg, vt.id)
				failed++
			}
		}
	}
	for pid := range refreshedPosts {
		e.refreshLinkedInPostVisionIndex(pid)
	}

	var pendingVision int64
	_ = e.DB.Query(`SELECT COUNT(*) FROM linkedin_media m
		LEFT JOIN linkedin_posts p ON p.post_id = m.post_id
		LEFT JOIN linkedin_experts le ON LOWER(le.handle) = LOWER(p.author_handle)
		WHERE COALESCE(m.local_path,'')!='' AND COALESCE(m.processed_at,'')='' AND COALESCE(m.vision_summary,'')='' AND COALESCE(m.error,'')=''
		  AND (le.handle IS NULL OR le.enabled = 1)`,
		func(st *sqlite.Stmt) error { pendingVision = st.ColumnInt64(0); return nil })

	return map[string]any{
		"attempted":        len(tasks),
		"downloaded":       downloaded,
		"failed":           failed,
		"vision_workers":   maxVisionWorkers,
		"vision_queued":    int(pendingVision),
		"vision_processed": visionProcessed,
		"elapsed_ms":       float64(time.Since(started).Milliseconds()),
	}
}

// UpsertLinkedInExpert adds or re-enables a LinkedIn expert from a profile_url or handle.
func (e *Engine) UpsertLinkedInExpert(rawInput, displayName string) (*LinkedInExpert, error) {
	if e == nil || e.DB == nil {
		return nil, fmt.Errorf("database unavailable")
	}
	EnsureWave72Schema(e.DB)
	slug, profileURL, ok := NormalizeLinkedInHandle(rawInput)
	if !ok {
		return nil, fmt.Errorf("invalid LinkedIn handle or profile URL: %q", rawInput)
	}
	displayName = strings.TrimSpace(displayName)
	nowISO := time.Now().UTC().Format(time.RFC3339)
	_, err := e.DB.ExecArgs(`INSERT INTO linkedin_experts(handle, profile_url, display_name, enabled, added_at)
		VALUES (?, ?, ?, 1, ?)
		ON CONFLICT(handle) DO UPDATE SET
			enabled = 1,
			profile_url = excluded.profile_url,
			display_name = CASE WHEN excluded.display_name != '' THEN excluded.display_name ELSE linkedin_experts.display_name END`,
		slug, profileURL, displayName, nowISO)
	if err != nil {
		return nil, err
	}
	var rec LinkedInExpert
	_ = e.DB.Query(`SELECT handle, profile_url, COALESCE(display_name,''), enabled,
		COALESCE(last_synced_at,''), COALESCE(last_error,''), COALESCE(added_at,'')
		FROM linkedin_experts WHERE handle = ? LIMIT 1`, func(st *sqlite.Stmt) error {
		rec = LinkedInExpert{
			Handle:       st.ColumnText(0),
			ProfileURL:   st.ColumnText(1),
			DisplayName:  st.ColumnText(2),
			Enabled:      st.ColumnInt64(3) != 0,
			LastSyncedAt: st.ColumnText(4),
			LastError:    st.ColumnText(5),
			AddedAt:      st.ColumnText(6),
		}
		return nil
	}, slug)
	return &rec, nil
}

// DeleteLinkedInExpert removes a LinkedIn expert by handle or profile URL.
func (e *Engine) DeleteLinkedInExpert(rawHandle string) (string, bool, error) {
	if e == nil || e.DB == nil {
		return "", false, fmt.Errorf("database unavailable")
	}
	EnsureWave72Schema(e.DB)
	slug, _, ok := NormalizeLinkedInHandle(rawHandle)
	if !ok {
		return "", false, fmt.Errorf("invalid LinkedIn handle: %q", rawHandle)
	}
	n, err := e.DB.ExecArgs(`DELETE FROM linkedin_experts WHERE handle = ?`, slug)
	if err != nil {
		return slug, false, err
	}
	return slug, n > 0, nil
}

// UpsertLinkedInPost inserts or updates a LinkedIn post, its FTS5 row, and its media rows.
func UpsertLinkedInPost(db *sqlite.DB, post LinkedInPost) (bool, int) {
	if db == nil || strings.TrimSpace(post.PostID) == "" || strings.TrimSpace(post.Text) == "" {
		return false, 0
	}
	EnsureWave72Schema(db)
	handle, _, ok := NormalizeLinkedInHandle(post.AuthorHandle)
	if !ok {
		handle = strings.ToLower(strings.TrimSpace(strings.TrimPrefix(post.AuthorHandle, "@")))
	}
	fetchedAt := strings.TrimSpace(post.FetchedAt)
	if fetchedAt == "" {
		fetchedAt = time.Now().UTC().Format(time.RFC3339)
	}
	mediaCount := post.MediaCount
	if int64(len(post.Media)) > mediaCount {
		mediaCount = int64(len(post.Media))
	}
	contentState := strings.TrimSpace(post.ContentState)
	if contentState == "" {
		if strings.TrimSpace(post.Text) != "" || mediaCount > 0 {
			contentState = "complete"
		} else {
			contentState = "incomplete"
		}
	}
	_, err := db.ExecArgs(`INSERT INTO linkedin_posts(
		post_id, author_handle, author_name, post_url, text, posted_at, likes, comments, reposts, media_count, content_state, fetched_at
	) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
	ON CONFLICT(post_id) DO UPDATE SET
		author_handle = CASE WHEN excluded.author_handle != '' THEN excluded.author_handle ELSE linkedin_posts.author_handle END,
		author_name = CASE WHEN excluded.author_name != '' THEN excluded.author_name ELSE linkedin_posts.author_name END,
		post_url = CASE WHEN excluded.post_url != '' THEN excluded.post_url ELSE linkedin_posts.post_url END,
		text = CASE WHEN length(excluded.text) >= length(linkedin_posts.text) THEN excluded.text ELSE linkedin_posts.text END,
		posted_at = COALESCE(NULLIF(excluded.posted_at,''), linkedin_posts.posted_at),
		likes = MAX(linkedin_posts.likes, excluded.likes),
		comments = MAX(linkedin_posts.comments, excluded.comments),
		reposts = MAX(linkedin_posts.reposts, excluded.reposts),
		media_count = MAX(linkedin_posts.media_count, excluded.media_count),
		content_state = CASE WHEN length(trim(excluded.text)) >= length(trim(linkedin_posts.text)) THEN COALESCE(NULLIF(excluded.content_state,''), linkedin_posts.content_state) ELSE linkedin_posts.content_state END,
		fetched_at = excluded.fetched_at`,
		post.PostID, handle, post.AuthorName, post.PostURL, post.Text,
		nullableStr(post.PostedAt), post.Likes, post.Comments, post.Reposts, mediaCount, contentState, fetchedAt)
	if err != nil {
		return false, 0
	}
	_, _ = db.ExecArgs(`DELETE FROM linkedin_posts_fts WHERE post_id = ?`, post.PostID)
	_, _ = db.ExecArgs(`INSERT INTO linkedin_posts_fts(post_id, author_handle, author_name, text) VALUES (?, ?, ?, ?)`,
		post.PostID, handle, post.AuthorName, post.Text)
	mediaUpserted := 0
	for idx, m := range post.Media {
		u := strings.TrimSpace(m.URL)
		if u == "" {
			continue
		}
		mIdx := m.MediaIndex
		if mIdx == 0 && idx > 0 {
			mIdx = idx
		}
		mType := strings.TrimSpace(m.MediaType)
		if mType == "" {
			mType = "image"
		}
		n, merr := db.ExecArgs(`INSERT INTO linkedin_media(post_id, media_index, media_type, url, local_path, vision_summary)
			VALUES (?, ?, ?, ?, ?, ?)
			ON CONFLICT(post_id, media_index) DO UPDATE SET url=excluded.url WHERE COALESCE(linkedin_media.local_path,'')=''`,
			post.PostID, mIdx, mType, u, m.LocalPath, m.VisionSummary)
		if merr == nil && n > 0 {
			mediaUpserted++
		}
		if vs := strings.TrimSpace(m.VisionSummary); vs != "" {
			_, _ = db.ExecArgs(`DELETE FROM linkedin_media_fts WHERE post_id = ? AND media_index = ?`, post.PostID, mIdx)
			_, _ = db.ExecArgs(`INSERT INTO linkedin_media_fts(post_id, media_index, vision_summary) VALUES (?, ?, ?)`, post.PostID, mIdx, vs)
		}
	}
	return true, mediaUpserted
}

// refreshLinkedInPostVisionIndex updates linkedin_posts_fts and extra_vecs with
// combined post text + aggregated LinkedIn vision summaries after Vision LLM runs.
func (e *Engine) refreshLinkedInPostVisionIndex(postID string) {
	if e == nil || e.DB == nil || strings.TrimSpace(postID) == "" {
		return
	}
	var post LinkedInPost
	found := false
	_ = e.DB.Query(`SELECT post_id, author_handle, COALESCE(author_name,''), COALESCE(post_url,''),
		COALESCE(text,''), COALESCE(posted_at,''), COALESCE(fetched_at,''), COALESCE(content_state,'')
		FROM linkedin_posts WHERE post_id = ? LIMIT 1`, func(st *sqlite.Stmt) error {
		found = true
		post = LinkedInPost{
			PostID:       st.ColumnText(0),
			AuthorHandle: st.ColumnText(1),
			AuthorName:   st.ColumnText(2),
			PostURL:      st.ColumnText(3),
			Text:         st.ColumnText(4),
			PostedAt:     st.ColumnText(5),
			FetchedAt:    st.ColumnText(6),
			ContentState: st.ColumnText(7),
		}
		return nil
	}, postID)
	if !found {
		return
	}
	var visParts []string
	_ = e.DB.Query(`SELECT COALESCE(vision_summary,'') FROM linkedin_media WHERE post_id = ? ORDER BY media_index ASC`,
		func(st *sqlite.Stmt) error {
			if vs := strings.TrimSpace(st.ColumnText(0)); vs != "" {
				visParts = append(visParts, vs)
			}
			return nil
		}, postID)
	combined := strings.TrimSpace(post.Text)
	if len(visParts) > 0 {
		combined = strings.TrimSpace(combined + "\n\n[LinkedIn Vision]\n" + strings.Join(visParts, "\n"))
	}
	_, _ = e.DB.ExecArgs(`DELETE FROM linkedin_posts_fts WHERE post_id = ?`, post.PostID)
	_, _ = e.DB.ExecArgs(`INSERT INTO linkedin_posts_fts(post_id, author_handle, author_name, text) VALUES (?, ?, ?, ?)`,
		post.PostID, post.AuthorHandle, post.AuthorName, combined)
	post.Text = combined
	_ = e.EmbedLinkedInPost(post)
}

// EmbedLinkedInPost writes a kind='linkedin' MiniLM embedding into extra_vecs
// when the local INT8 embedder is available.
func (e *Engine) EmbedLinkedInPost(post LinkedInPost) bool {
	if e == nil || e.DB == nil || strings.TrimSpace(post.PostID) == "" || strings.TrimSpace(post.Text) == "" {
		return false
	}
	if !e.EmbedderReady() {
		return false
	}
	vec, ok := e.EmbedText(post.Text)
	if !ok || len(vec) == 0 {
		return false
	}
	_, _ = e.DB.ExecArgs(`CREATE TABLE IF NOT EXISTS extra_vecs (
		source TEXT PRIMARY KEY,
		kind TEXT NOT NULL,
		author_id TEXT,
		date_ts INTEGER,
		vec BLOB NOT NULL
	)`)
	handle, _, okSlug := NormalizeLinkedInHandle(post.AuthorHandle)
	if !okSlug {
		handle = strings.ToLower(strings.TrimSpace(strings.TrimPrefix(post.AuthorHandle, "@")))
	}
	var dateTS int64
	for _, rawDt := range []string{strings.TrimSpace(post.PostedAt), strings.TrimSpace(post.FetchedAt)} {
		if rawDt == "" {
			continue
		}
		if tm, err := time.Parse(time.RFC3339, rawDt); err == nil {
			dateTS = tm.Unix()
			break
		}
		if len(rawDt) >= 10 {
			if tm, err := time.Parse("2006-01-02", rawDt[:10]); err == nil {
				dateTS = tm.Unix()
				break
			}
		}
	}
	if dateTS == 0 {
		dateTS = time.Now().Unix()
	}
	_, err := e.DB.ExecArgs(
		`INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?, 'linkedin', ?, ?, ?)`,
		"linkedin:"+strings.TrimSpace(post.PostID), "linkedin:"+handle, dateTS, embed.EncodeVec(vec),
	)
	return err == nil
}

// ListLinkedInPosts returns full untruncated LinkedIn posts with their nested media array.
func (e *Engine) ListLinkedInPosts(handleFilter, query string, limit, offset int) ([]LinkedInPost, int64) {
	if e == nil || e.DB == nil {
		return []LinkedInPost{}, 0
	}
	EnsureWave72Schema(e.DB)
	if limit <= 0 {
		limit = 50
	}
	if limit > 200 {
		limit = 200
	}
	if offset < 0 {
		offset = 0
	}

	var whereParts []string
	var args []any
	if hf := strings.TrimSpace(handleFilter); hf != "" {
		if slug, _, ok := NormalizeLinkedInHandle(hf); ok {
			hf = slug
		}
		whereParts = append(whereParts, "LOWER(p.author_handle) = LOWER(?)")
		args = append(args, hf)
	}
	fromClause := "FROM linkedin_posts p JOIN linkedin_experts le ON lower(le.handle) = lower(p.author_handle) AND le.enabled = 1"
	if q := strings.TrimSpace(query); q != "" {
		if ftsQ := FTS5Query(q, false); ftsQ != "" {
			fromClause = "FROM linkedin_posts p JOIN linkedin_experts le ON lower(le.handle) = lower(p.author_handle) AND le.enabled = 1 JOIN linkedin_posts_fts f ON f.post_id = p.post_id"
			whereParts = append(whereParts, "linkedin_posts_fts MATCH ?")
			args = append(args, ftsQ)
		}
	}
	whereSQL := ""
	if len(whereParts) > 0 {
		whereSQL = " WHERE " + strings.Join(whereParts, " AND ")
	}

	var total int64
	_ = e.DB.Query("SELECT COUNT(*) "+fromClause+whereSQL, func(st *sqlite.Stmt) error {
		total = st.ColumnInt64(0)
		return nil
	}, args...)

	qArgs := append(append([]any{}, args...), limit, offset)
	posts := []LinkedInPost{}
	postIDs := []string{}
	_ = e.DB.Query(`SELECT p.post_id, p.author_handle, COALESCE(p.author_name,''), COALESCE(p.post_url,''),
		p.text, COALESCE(p.posted_at,''), COALESCE(p.likes,0), COALESCE(p.comments,0),
		COALESCE(p.reposts,0), COALESCE(p.media_count,0), COALESCE(p.fetched_at,''), COALESCE(p.content_state,'') `+
		fromClause+whereSQL+` ORDER BY COALESCE(p.posted_at, p.fetched_at) DESC, p.post_id DESC LIMIT ? OFFSET ?`,
		func(st *sqlite.Stmt) error {
			pid := st.ColumnText(0)
			posts = append(posts, LinkedInPost{
				PostID:       pid,
				AuthorHandle: st.ColumnText(1),
				AuthorName:   st.ColumnText(2),
				PostURL:      st.ColumnText(3),
				Text:         st.ColumnText(4),
				PostedAt:     st.ColumnText(5),
				Likes:        st.ColumnInt64(6),
				Comments:     st.ColumnInt64(7),
				Reposts:      st.ColumnInt64(8),
				MediaCount:   st.ColumnInt64(9),
				FetchedAt:    st.ColumnText(10),
				ContentState: st.ColumnText(11),
				Media:        []LinkedInMedia{},
			})
			postIDs = append(postIDs, pid)
			return nil
		}, qArgs...)

	if len(postIDs) > 0 {
		phs := make([]string, len(postIDs))
		mArgs := make([]any, len(postIDs))
		for i, pid := range postIDs {
			phs[i] = "?"
			mArgs[i] = pid
		}
		mediaByPost := make(map[string][]LinkedInMedia, len(postIDs))
		_ = e.DB.Query(`SELECT id, post_id, media_index, COALESCE(media_type,'image'), url,
			COALESCE(local_path,''), COALESCE(vision_summary,''), COALESCE(downloaded_at,''), COALESCE(processed_at,''), COALESCE(error,'')
			FROM linkedin_media WHERE post_id IN (`+strings.Join(phs, ",")+`) ORDER BY post_id ASC, media_index ASC`,
			func(st *sqlite.Stmt) error {
				m := LinkedInMedia{
					ID:            st.ColumnInt64(0),
					PostID:        st.ColumnText(1),
					MediaIndex:    int(st.ColumnInt64(2)),
					MediaType:     st.ColumnText(3),
					URL:           st.ColumnText(4),
					LocalPath:     st.ColumnText(5),
					VisionSummary: st.ColumnText(6),
					DownloadedAt:  st.ColumnText(7),
					ProcessedAt:   st.ColumnText(8),
					Error:         st.ColumnText(9),
				}
				mediaByPost[m.PostID] = append(mediaByPost[m.PostID], m)
				return nil
			}, mArgs...)
		for i := range posts {
			if ms, ok := mediaByPost[posts[i].PostID]; ok {
				posts[i].Media = ms
			}
		}
	}
	return posts, total
}
