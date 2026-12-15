//go:build !ti_mcp

package search

import (
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// SyncMedia downloads pending X images into <dataDir>/media/x/<tweet_id>_<idx>.<ext>
// using curl.exe (zero net/http, zero crypto/*, < 20 MiB Peak WS).
// Before downloading, it also backfills any unrecorded media URLs from threads.members
// and probes up to a bounded slice of unread_media>0 tweets via FxEmbed.
func SyncMedia(dataDir string, limit int) (map[string]any, error) {
	started := time.Now()
	if limit <= 0 {
		limit = 40
	}
	db, err := sqlite.Open(filepath.Join(dataDir, "ti.sqlite"), false)
	if err != nil {
		return nil, fmt.Errorf("sync-media open db: %w", err)
	}
	defer db.Close()

	EnsureMediaSchema(db)

	mediaDir := filepath.Join(dataDir, "media", "x")
	if err := os.MkdirAll(mediaDir, 0o755); err != nil {
		return nil, fmt.Errorf("sync-media mkdir: %w", err)
	}

	// Pass 1: Backfill any pbs.twimg.com / media arrays already stored in threads.members JSON.
	backfilledThreads := 0
	{
		type thRow struct {
			members string
		}
		var rows []thRow
		_ = db.Query("SELECT COALESCE(members,'[]') FROM threads WHERE members LIKE '%pbs.twimg.com%'", func(st *sqlite.Stmt) error {
			rows = append(rows, thRow{members: st.ColumnText(0)})
			return nil
		})
		if len(rows) > 0 {
			_, _ = db.ExecArgs("BEGIN IMMEDIATE")
			for _, r := range rows {
				var mems []struct {
					TweetID string          `json:"tweet_id"`
					ID      string          `json:"id"`
					Media   json.RawMessage `json:"media"`
				}
				if json.Unmarshal([]byte(r.members), &mems) != nil {
					continue
				}
				for _, m := range mems {
					tid := strings.TrimSpace(m.TweetID)
					if tid == "" {
						tid = strings.TrimSpace(m.ID)
					}
					if tid == "" || len(m.Media) == 0 {
						continue
					}
					items := ExtractMediaFromJSON(m.Media)
					if len(items) > 0 {
						backfilledThreads += UpsertTweetMedia(db, tid, items)
					}
				}
			}
			_, _ = db.ExecArgs("COMMIT")
		}
	}

	// Pass 2: If fewer pending downloads than limit, discover media URLs for recent
	// tweets with unread_media > 0 that have no tweet_media row yet (bounded FxEmbed probe).
	var pendingBefore int64
	_ = db.Query("SELECT COUNT(*) FROM tweet_media WHERE COALESCE(local_path,'')='' AND COALESCE(error,'')=''", func(st *sqlite.Stmt) error {
		pendingBefore = st.ColumnInt64(0)
		return nil
	})
	discoveredFx := 0
	probedFx := 0
	if int(pendingBefore) < limit {
		probeBudget := min(limit-int(pendingBefore), 60)
		var wlCount int64
		_ = db.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
		wlCond := ""
		if wlCount > 0 {
			wlCond = " AND lower(ltrim(COALESCE(t.author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
		}
		var probeIDs []string
		_ = db.Query(`SELECT t.tweet_id FROM tweets t
			LEFT JOIN tweet_media tm ON tm.tweet_id = t.tweet_id
			WHERE COALESCE(t.unread_media,0) > 0 AND tm.tweet_id IS NULL`+wlCond+`
			ORDER BY COALESCE(t.posted_ts,0) DESC, t.tweet_id DESC LIMIT ?`, func(st *sqlite.Stmt) error {
			probeIDs = append(probeIDs, st.ColumnText(0))
			return nil
		}, probeBudget)
		for _, tid := range probeIDs {
			probedFx++
			items, ferr := fetchFxMedia(tid)
			if ferr != nil {
				continue
			}
			if len(items) == 0 {
				// Valid FxEmbed response confirmed no downloadable photo/poster media.
				_, _ = db.ExecArgs("UPDATE tweets SET unread_media=0 WHERE tweet_id=?", tid)
				continue
			}
			discoveredFx += UpsertTweetMedia(db, tid, items)
		}
	}

	// Pass 3: Download up to `limit` pending images via curl.exe.
	type dlTask struct {
		tweetID    string
		mediaIndex int
		remoteURL  string
	}
	var tasks []dlTask
	_ = db.Query(`SELECT tweet_id, media_index, remote_url FROM tweet_media
		WHERE COALESCE(local_path,'')='' AND COALESCE(remote_url,'')!='' AND COALESCE(error,'')=''
		ORDER BY tweet_id DESC, media_index ASC LIMIT ?`, func(st *sqlite.Stmt) error {
		tasks = append(tasks, dlTask{
			tweetID:    st.ColumnText(0),
			mediaIndex: int(st.ColumnInt64(1)),
			remoteURL:  st.ColumnText(2),
		})
		return nil
	}, limit)

	downloaded, failed := 0, 0
	var bytesTotal int64
	nowISO := time.Now().UTC().Format(time.RFC3339)

	for _, t := range tasks {
		ext := guessExtFromURL(t.remoteURL)
		baseName := fmt.Sprintf("%s_%d%s", t.tweetID, t.mediaIndex, ext)
		finalPath := filepath.Join(mediaDir, baseName)
		tmpPath := finalPath + ".tmp"

		cmd := exec.Command("curl.exe", "-fsSL", "--max-time", "20", "--max-filesize", "10485760",
			"-A", "tweet-intelligence-core/2.0-go", "-o", tmpPath, t.remoteURL)
		cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: 0x08000000, HideWindow: true}
		out, cerr := cmd.CombinedOutput()
		if cerr != nil {
			_ = os.Remove(tmpPath)
			msg := strings.TrimSpace(string(out))
			if msg == "" {
				msg = cerr.Error()
			}
			if len(msg) > 200 {
				msg = msg[:200]
			}
			_, _ = db.ExecArgs("UPDATE tweet_media SET error=? WHERE tweet_id=? AND media_index=?", msg, t.tweetID, t.mediaIndex)
			failed++
			continue
		}
		info, serr := os.Stat(tmpPath)
		if serr != nil || info.Size() == 0 {
			_ = os.Remove(tmpPath)
			_, _ = db.ExecArgs("UPDATE tweet_media SET error=? WHERE tweet_id=? AND media_index=?", "empty download", t.tweetID, t.mediaIndex)
			failed++
			continue
		}
		// Sniff first 16 bytes for accurate MIME + extension.
		hdr := make([]byte, 16)
		if f, ferr := os.Open(tmpPath); ferr == nil {
			n, _ := f.Read(hdr)
			hdr = hdr[:n]
			_ = f.Close()
		}
		mime := detectImageMime(finalPath, hdr)
		wantExt := extForMime(mime)
		if wantExt != ext {
			baseName = fmt.Sprintf("%s_%d%s", t.tweetID, t.mediaIndex, wantExt)
			finalPath = filepath.Join(mediaDir, baseName)
		}
		_ = os.Remove(finalPath)
		if rerr := os.Rename(tmpPath, finalPath); rerr != nil {
			_ = os.Remove(tmpPath)
			_, _ = db.ExecArgs("UPDATE tweet_media SET error=? WHERE tweet_id=? AND media_index=?", rerr.Error(), t.tweetID, t.mediaIndex)
			failed++
			continue
		}
		relPath := filepath.ToSlash(filepath.Join("media", "x", baseName))
		_, _ = db.ExecArgs("UPDATE tweet_media SET local_path=?, mime_type=?, bytes=?, downloaded_at=?, error=NULL WHERE tweet_id=? AND media_index=?",
			relPath, mime, info.Size(), nowISO, t.tweetID, t.mediaIndex)
		downloaded++
		bytesTotal += info.Size()
	}

	var remainingDL int64
	_ = db.Query("SELECT COUNT(*) FROM tweet_media WHERE COALESCE(local_path,'')='' AND COALESCE(error,'')=''", func(st *sqlite.Stmt) error {
		remainingDL = st.ColumnInt64(0)
		return nil
	})
	return map[string]any{
		"backfilled_from_threads": backfilledThreads,
		"probed_fxembed":          probedFx,
		"discovered_fxembed":      discoveredFx,
		"attempted":               len(tasks),
		"downloaded":              downloaded,
		"failed":                  failed,
		"bytes_downloaded":        bytesTotal,
		"remaining_pending":       remainingDL,
		"elapsed_ms":              float64(time.Since(started).Milliseconds()),
	}, nil
}

func fetchFxMedia(tweetID string) ([]TweetMedia, error) {
	url := fmt.Sprintf("https://api.fxtwitter.com/i/status/%s", tweetID)
	cmd := exec.Command("curl.exe", "-fsSL", "--max-time", "12", "-A", "tweet-intelligence-core/2.0-go", url)
	cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: 0x08000000, HideWindow: true}
	raw, err := cmd.Output()
	if err != nil {
		return nil, err
	}
	var doc struct {
		Tweet struct {
			Media json.RawMessage `json:"media"`
		} `json:"tweet"`
	}
	if err := json.Unmarshal(raw, &doc); err != nil {
		return nil, err
	}
	return ExtractMediaFromJSON(doc.Tweet.Media), nil
}

func guessExtFromURL(u string) string {
	low := strings.ToLower(u)
	if strings.Contains(low, "format=png") || strings.Contains(low, ".png") {
		return ".png"
	}
	if strings.Contains(low, "format=webp") || strings.Contains(low, ".webp") {
		return ".webp"
	}
	if strings.Contains(low, "format=gif") || strings.Contains(low, ".gif") {
		return ".gif"
	}
	return ".jpg"
}

func extForMime(mime string) string {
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
