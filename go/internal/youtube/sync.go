// Package youtube implements native Go YouTube RSS discovery + transcript
// sync into ti.sqlite (Wave 11 P0-1). Outbound HTTPS goes through curl.exe
// (internal/curlx) so the binary stays free of net/http and crypto/*.
//
// Caption semantics mirror backend/tweet_intelligence/youtube_worker.py:
// preferred-language tracks only (manual preferred over auto-generated within
// a language), no translation fallback (D-029/D-086): tracks exist but none
// match -> no_matching_language; no captionTracks at all -> captions_disabled.
package youtube

import (
	"bytes"
	"compress/zlib"
	"encoding/json"
	"encoding/xml"
	"fmt"
	"html"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"sync"
	"time"

	"tweet-intelligence/internal/curlx"
	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

const (
	rssURL                      = "https://www.youtube.com/feeds/videos.xml?channel_id=%s"
	maxTranscriptFetchesDefault = 25
	transcriptFetchWorkers      = 3
)

type rssLink struct {
	Href string `xml:"href,attr"`
}

type rssEntry struct {
	XMLName     xml.Name `xml:"entry"`
	ID          string   `xml:"id"`
	Title       string   `xml:"title"`
	Published   string   `xml:"published"`
	Link        rssLink  `xml:"link"`
	Description string   `xml:"group>description"`
}

type rssFeed struct {
	Entries []rssEntry `xml:"entry"`
}

type captionTrack struct {
	BaseURL        string `json:"baseUrl"`
	Language       string `json:"languageCode"`
	Kind           string `json:"kind"`
	IsTranslatable bool   `json:"isTranslatable"`
}

type cue struct {
	Text       string `json:"text"`
	StartMs    int64  `json:"start_ms"`
	DurationMs int64  `json:"duration_ms"`
	EndMs      int64  `json:"end_ms"`
}

type span struct {
	ChunkIndex int    `json:"chunk_index"`
	StartToken int    `json:"start_token"`
	EndToken   int    `json:"end_token"`
	StartChar  int    `json:"start_char"`
	EndChar    int    `json:"end_char"`
	Text       string `json:"text"`
	StartMs    int64  `json:"start_ms"`
	EndMs      int64  `json:"end_ms"`
	Method     string `json:"method"`
}

func videoIDFromRSS(id string) string {
	id = strings.TrimSpace(id)
	if i := strings.LastIndex(id, ":video:"); i >= 0 {
		return id[i+len(":video:"):]
	}
	return id
}

// parsePublished normalizes an RSS <published> value for storage.
// Returns (stored string, unix ts or nil). RFC3339 (YouTube's format) is kept
// verbatim; RFC822-style dates are converted to RFC3339.
func parsePublished(s string) (string, any) {
	s = strings.TrimSpace(s)
	if s == "" {
		return "", nil
	}
	if tm, err := time.Parse(time.RFC3339, s); err == nil {
		return s, tm.Unix()
	}
	for _, layout := range []string{time.RFC1123Z, time.RFC822Z, "2006-01-02T15:04:05Z07:00"} {
		if tm, err := time.Parse(layout, s); err == nil {
			return tm.Format(time.RFC3339), tm.Unix()
		}
	}
	return s, nil
}

// maxFailedAttempts bounds transcript retries for transient failures.
// Terminal honest statuses (no_captions, captions_disabled,
// no_matching_language, unavailable, blocked) are never retried (D-086).
const maxFailedAttempts = 3

// retryEligible reports whether a failed video may be retried this run.
func retryEligible(status string, attempts int64) bool {
	return status == "failed" && attempts < maxFailedAttempts
}

// ParseRSSEntries parses a YouTube channel RSS feed body.
func ParseRSSEntries(body []byte) ([]rssEntry, error) {
	var feed rssFeed
	if err := xml.Unmarshal(body, &feed); err != nil {
		return nil, err
	}
	return feed.Entries, nil
}

// ExtractCaptionTracks finds and parses the captionTracks array in watch-page HTML.
func ExtractCaptionTracks(html string) ([]captionTrack, bool) {
	key := `"captionTracks":`
	i := strings.Index(html, key)
	if i < 0 {
		return nil, false
	}
	start := strings.Index(html[i:], "[")
	if start < 0 {
		return nil, true
	}
	start += i
	depth := 0
	inStr := false
	esc := false
	for j := start; j < len(html); j++ {
		c := html[j]
		if inStr {
			if esc {
				esc = false
			} else if c == '\\' {
				esc = true
			} else if c == '"' {
				inStr = false
			}
			continue
		}
		switch c {
		case '"':
			inStr = true
		case '[':
			depth++
		case ']':
			depth--
			if depth == 0 {
				var tracks []captionTrack
				if err := json.Unmarshal([]byte(html[start:j+1]), &tracks); err != nil {
					return nil, true
				}
				return tracks, true
			}
		}
	}
	return nil, true
}

// SelectTrack picks the caption track for preferred languages (manual before
// auto within a language). Returns ("ok"|"no_matching_language"|"captions_disabled").
func SelectTrack(tracks []captionTrack, present bool, preferred []string) (*captionTrack, string) {
	if !present {
		return nil, "captions_disabled"
	}
	if len(tracks) == 0 {
		return nil, "captions_disabled"
	}
	for _, lang := range preferred {
		var auto *captionTrack
		for i := range tracks {
			if !strings.EqualFold(tracks[i].Language, lang) {
				continue
			}
			if !strings.EqualFold(tracks[i].Kind, "asr") {
				return &tracks[i], ""
			}
			if auto == nil {
				auto = &tracks[i]
			}
		}
		if auto != nil {
			return auto, ""
		}
	}
	return nil, "no_matching_language"
}

type timedtextEvent struct {
	TStartMs    int64 `json:"tStartMs"`
	DDurationMs int64 `json:"dDurationMs"`
	Segs        []struct {
		Utf8 string `json:"utf8"`
	} `json:"segs"`
}

var wsRun = regexp.MustCompile(`[ \t]+`)

// ParseTimedtextJSON3 converts a json3 timedtext body into normalized cues.
func ParseTimedtextJSON3(body []byte) []cue {
	var doc struct {
		Events []timedtextEvent `json:"events"`
	}
	if err := json.Unmarshal(body, &doc); err != nil {
		return nil
	}
	var cues []cue
	for _, ev := range doc.Events {
		var parts []string
		for _, s := range ev.Segs {
			parts = append(parts, s.Utf8)
		}
		text := strings.TrimSpace(unescapeTranscriptText(strings.ReplaceAll(strings.Join(parts, ""), "\n", " ")))
		if text == "" {
			continue
		}
		cues = append(cues, cue{
			Text:       text,
			StartMs:    ev.TStartMs,
			DurationMs: ev.DDurationMs,
			EndMs:      ev.TStartMs + ev.DDurationMs,
		})
	}
	return cues
}

// unescapeTranscriptText unescapes HTML entities (including double-encoded
// entities like &amp;#39;) so raw HTML entities never enter transcripts or FTS.
func unescapeTranscriptText(s string) string {
	cur := s
	for i := 0; i < 3; i++ {
		next := html.UnescapeString(cur)
		if next == cur {
			break
		}
		cur = next
	}
	return cur
}

// ReconstructText joins cue texts like Python's reconstruct_text.
func ReconstructText(cues []cue) string {
	var texts []string
	for _, c := range cues {
		if c.Text != "" {
			texts = append(texts, c.Text)
		}
	}
	joined := wsRun.ReplaceAllString(strings.Join(texts, " "), " ")
	return strings.TrimSpace(unescapeTranscriptText(joined))
}

// GroupSpans groups cues into semantic-ish spans (~30-45s / ~450 chars),
// mirroring the exported DuckDB span shape (avg 30.9s / 471 chars measured).
func GroupSpans(cues []cue) []span {
	var spans []span
	var texts []string
	var startMs, endMs int64
	startChar := 0
	charPos := 0
	tokPos := 0
	spanStartTok := 0
	flush := func() {
		if len(texts) == 0 {
			return
		}
		text := strings.Join(texts, " ")
		spans = append(spans, span{
			ChunkIndex: len(spans),
			StartToken: spanStartTok,
			EndToken:   tokPos,
			StartChar:  startChar,
			EndChar:    charPos,
			Text:       text,
			StartMs:    startMs,
			EndMs:      endMs,
			Method:     "semantic",
		})
		texts = nil
	}
	for _, c := range cues {
		if strings.TrimSpace(c.Text) == "" {
			continue
		}
		if len(texts) == 0 {
			startMs = c.StartMs
			startChar = charPos
			spanStartTok = tokPos
		}
		texts = append(texts, c.Text)
		endMs = c.EndMs
		charPos += len(c.Text) + 1
		tokPos += len(strings.Fields(c.Text))
		chars := charPos - startChar
		if (endMs-startMs >= 30000 && chars >= 200) || chars >= 600 || endMs-startMs >= 60000 {
			flush()
		}
	}
	flush()
	return spans
}

func zlibJSON(v any) []byte {
	var buf bytes.Buffer
	w := zlib.NewWriter(&buf)
	raw, _ := json.Marshal(v)
	_, _ = w.Write(raw)
	_ = w.Close()
	return buf.Bytes()
}

func nowISO() string { return time.Now().UTC().Format(time.RFC3339) }

func runID() string {
	return fmt.Sprintf("run_%s_%06x", time.Now().UTC().Format("20060102_150405"), time.Now().UnixNano()%0xffffff)
}

func truncate(s string, n int) string {
	if len(s) > n {
		return s[:n]
	}
	return s
}

const shortsDisabledErr = "EXCLUDED_BY_POLICY: shorts disabled."

// loadIncludeShorts reads the global include_shorts setting from settings.json.
// Checks channels.include_shorts, youtube.include_shorts, then top-level
// include_shorts. Defaults to false when unset or unreadable.
func loadIncludeShorts(eng *search.Engine) bool {
	if eng == nil {
		return false
	}
	path := strings.TrimSpace(eng.SettingsPath)
	if path == "" && strings.TrimSpace(eng.DataDir) != "" {
		path = filepath.Join(eng.DataDir, "settings.json")
	}
	if path == "" {
		return false
	}
	raw, err := os.ReadFile(path)
	if err != nil || len(bytes.TrimSpace(raw)) == 0 {
		return false
	}
	var doc map[string]any
	if err := json.Unmarshal(raw, &doc); err != nil {
		return false
	}
	for _, sec := range []string{"channels", "youtube"} {
		if sub, ok := doc[sec].(map[string]any); ok {
			if v, ok := sub["include_shorts"].(bool); ok {
				return v
			}
		}
	}
	if v, ok := doc["include_shorts"].(bool); ok {
		return v
	}
	return false
}

// isShortVideo reports whether a video is a YouTube Short based on content_kind,
// URL (/shorts/), or known duration <= 60s.
func isShortVideo(contentKind, rawURL string, durationMs int64) bool {
	if strings.EqualFold(strings.TrimSpace(contentKind), "short") {
		return true
	}
	if strings.Contains(strings.ToLower(rawURL), "/shorts/") {
		return true
	}
	if durationMs > 0 && durationMs <= 60000 {
		return true
	}
	return false
}

// markChannelSyncSuccess resets retry_attempts and error state and stamps fresh
// attempt/success/checked timestamps after a healthy channel RSS check/sync.
func markChannelSyncSuccess(db *sqlite.DB, channelID, now string) {
	if db == nil || channelID == "" {
		return
	}
	_, _ = db.ExecArgs(
		"UPDATE youtube_channels SET retry_attempts=0, last_error='', last_attempt_at=?, last_full_success_at=?, last_checked_at=?, status='idle' WHERE channel_id=?",
		now, now, now, channelID,
	)
}

// excludeChannelShorts stamps content_kind='short' and skips pending/failed
// Shorts on a channel when include_shorts=false.
func excludeChannelShorts(db *sqlite.DB, channelID string) int {
	if db == nil || channelID == "" {
		return 0
	}
	var cnt int
	_ = db.Query(`SELECT COUNT(*) FROM videos
		WHERE channel_id=?
		  AND transcript_status IN ('pending','failed')
		  AND (LOWER(COALESCE(content_kind,''))='short'
		       OR LOWER(COALESCE(url,'')) LIKE '%/shorts/%'
		       OR (COALESCE(duration_ms,0) BETWEEN 1 AND 60000))`,
		func(st *sqlite.Stmt) error { cnt = int(st.ColumnInt64(0)); return nil }, channelID)
	if cnt > 0 {
		_, _ = db.ExecArgs(`UPDATE videos
			SET content_kind='short', transcript_status='unavailable', transcript_error=?
			WHERE channel_id=?
			  AND transcript_status IN ('pending','failed')
			  AND (LOWER(COALESCE(content_kind,''))='short'
			       OR LOWER(COALESCE(url,'')) LIKE '%/shorts/%'
			       OR (COALESCE(duration_ms,0) BETWEEN 1 AND 60000))`,
			shortsDisabledErr, channelID)
	}
	return cnt
}

// SyncYouTube discovers new videos via RSS for enabled channels and fetches
// transcripts for pending videos. channelIDs empty = all enabled channels.
func upsertYouTubeError(db *sqlite.DB, rid, code, msg, itemID, now string) {
	var existingID int64
	_ = db.Query("SELECT id FROM errors WHERE source='youtube' AND code=? AND item_id=? AND resolved=0 ORDER BY id DESC LIMIT 1",
		func(st *sqlite.Stmt) error { existingID = st.ColumnInt64(0); return nil }, code, itemID)
	if existingID > 0 {
		_, _ = db.ExecArgs("UPDATE errors SET run_id=?, message=?, last_seen_at=?, occurrences=COALESCE(occurrences,1)+1, stale=0 WHERE id=?",
			rid, truncate(msg, 1000), now, existingID)
		return
	}
	_, _ = db.ExecArgs("INSERT INTO errors(run_id, source, facet, code, message, item_id, resolved, first_seen_at, last_seen_at, occurrences, stale) VALUES (?,?,'youtube',?,?,?,0,?,?,1,0)",
		rid, "youtube", code, truncate(msg, 1000), itemID, now, now)
}

func SyncYouTube(eng *search.Engine, channelIDs []string, maxTranscripts int) (map[string]any, error) {
	return SyncYouTubeWithTrigger(eng, channelIDs, maxTranscripts, "manual")
}

func SyncYouTubeWithTrigger(eng *search.Engine, channelIDs []string, maxTranscripts int, trigger string) (map[string]any, error) {
	if strings.TrimSpace(trigger) == "" {
		trigger = "manual"
	}
	if maxTranscripts <= 0 {
		maxTranscripts = maxTranscriptFetchesDefault
	}
	started := time.Now()
	// Backfill NULL content_kind for already-stored videos so Area D metadata stays clean.
	_, _ = eng.DB.ExecArgs("UPDATE videos SET content_kind = CASE WHEN url LIKE '%/shorts/%' OR (COALESCE(duration_ms,0) BETWEEN 1 AND 61000) THEN 'short' ELSE 'regular' END WHERE (content_kind IS NULL OR content_kind='') AND (url LIKE '%/shorts/%' OR COALESCE(duration_ms,0) > 0)")
	_, _ = eng.DB.ExecArgs("ALTER TABLE videos ADD COLUMN retry_after TEXT")
	globalIncludeShorts := loadIncludeShorts(eng)
	if !globalIncludeShorts {
		_, _ = eng.DB.ExecArgs("UPDATE youtube_channels SET include_shorts = 0 WHERE COALESCE(include_shorts, 1) != 0")
	}
	stats := map[string]any{
		"channels_synced":       0,
		"new_videos":            0,
		"transcripts_completed": 0,
		"transcripts_failed":    0,
		"shorts_skipped":        0,
		"errors":                []any{},
	}
	var errs []any
	addErr := func(e map[string]any) { errs = append(errs, e) }

	type channelRow struct {
		id, handle, name, langs string
		includeShorts           bool
	}
	var channels []channelRow
	{
		var q string
		var args []any
		if len(channelIDs) > 0 {
			ph := make([]string, len(channelIDs))
			for i := range channelIDs {
				ph[i] = "?"
				args = append(args, channelIDs[i])
			}
			q = fmt.Sprintf("SELECT channel_id, COALESCE(handle,''), COALESCE(name,''), COALESCE(preferred_languages,'[\"en\"]'), COALESCE(include_shorts,1) FROM youtube_channels WHERE channel_id IN (%s)", strings.Join(ph, ","))
		} else {
			q = "SELECT channel_id, COALESCE(handle,''), COALESCE(name,''), COALESCE(preferred_languages,'[\"en\"]'), COALESCE(include_shorts,1) FROM youtube_channels WHERE enabled=1 ORDER BY name"
		}
		_ = eng.DB.Query(q, func(st *sqlite.Stmt) error {
			channels = append(channels, channelRow{st.ColumnText(0), st.ColumnText(1), st.ColumnText(2), st.ColumnText(3), st.ColumnInt64(4) != 0})
			return nil
		}, args...)
	}

	_, _ = eng.DB.ExecArgs(`CREATE TABLE IF NOT EXISTS extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB NOT NULL)`)

	rid := runID()
	startedISO := started.UTC().Format(time.RFC3339)
	_, _ = eng.DB.ExecArgs(
		"INSERT OR IGNORE INTO runs(run_id, source, trigger, relevant_date, status, started_at) VALUES (?,?,?,?,?,?)",
		rid, "youtube", trigger, started.Format("2006-01-02"), "running", startedISO)
	runFinalized := false
	defer func() {
		if runFinalized {
			return
		}
		finalizeInterruptedSyncRun(eng, rid, stats, errs)
	}()
	type rssFetchRes struct {
		status int
		body   []byte
		err    error
	}
	proxyURL := ResolveYouTubeProxy(eng.DataDir)
	rssResults := make([]rssFetchRes, len(channels))
	if len(channels) > 0 {
		sem := make(chan struct{}, 4)
		var wg sync.WaitGroup
		for idx, ch := range channels {
			wg.Add(1)
			go func(i int, chID string) {
				defer wg.Done()
				sem <- struct{}{}
				defer func() { <-sem }()
				st, bd, fe := fetchRSSWithBackoff(func() (int, []byte, error) {
					return curlx.GetWithProxy(fmt.Sprintf(rssURL, chID), 20, proxyURL)
				}, time.Sleep)
				rssResults[i] = rssFetchRes{status: st, body: bd, err: fe}
			}(idx, ch.id)
		}
		wg.Wait()
	}
	type transcriptJob struct {
		channelID   string
		handle      string
		videoID     string
		langs       []string
		allowShorts bool
	}
	var jobs []transcriptJob
	queuedVideos := map[string]bool{}
	for ci, ch := range channels {
		langs := []string{"en"}
		var parsed []string
		if json.Unmarshal([]byte(ch.langs), &parsed) == nil && len(parsed) > 0 {
			langs = parsed
		}
		status, body, ferr := rssResults[ci].status, rssResults[ci].body, rssResults[ci].err
		now := nowISO()
		if ferr != nil || status >= 400 {
			msg, retryable, action := classifyRSSError(ch.id, status, ferr)
			_, _ = eng.DB.ExecArgs("UPDATE youtube_channels SET last_checked_at=?, last_error=?, status='partial' WHERE channel_id=?", now, truncate(msg, 500), ch.id)
			upsertYouTubeErrorWithMeta(eng.DB, rid, "RSS_SYNC_FAILED", msg, ch.id, now, retryable, action)
			addErr(map[string]any{"source": "youtube", "code": "RSS_SYNC_FAILED", "message": truncate(msg, 300), "item_id": ch.id, "retryable": retryable == 1, "action": action})
			continue
		}
		entries, perr := ParseRSSEntries(body)
		if perr != nil {
			pmsg := fmt.Sprintf("Channel %s feed parse failed: %v", ch.id, perr)
			paction := "Auto-retries on next YouTube sync; inspect feed XML if persistent"
			_, _ = eng.DB.ExecArgs("UPDATE youtube_channels SET last_checked_at=?, last_error=?, status='partial' WHERE channel_id=?", now, truncate(pmsg, 500), ch.id)
			upsertYouTubeErrorWithMeta(eng.DB, rid, "RSS_SYNC_FAILED", pmsg, ch.id, now, 1, paction)
			addErr(map[string]any{"source": "youtube", "code": "RSS_SYNC_FAILED", "message": truncate(pmsg, 300), "item_id": ch.id, "retryable": true, "action": paction})
			continue
		}
		allowShorts := globalIncludeShorts && ch.includeShorts
		newVideos := 0
		for _, e := range entries {
			vid := videoIDFromRSS(e.ID)
			if vid == "" {
				continue
			}
			var exists int64
			_ = eng.DB.Query("SELECT 1 FROM videos WHERE video_id=?", func(st *sqlite.Stmt) error { exists = 1; return nil }, vid)
			pubStored, pts := parsePublished(e.Published)
			entryURL := strings.TrimSpace(e.Link.Href)
			if entryURL == "" {
				entryURL = "https://www.youtube.com/watch?v=" + vid
			}
			shortDetected := isShortVideo("", entryURL, 0)
			var contentKind any
			initStatus := "pending"
			var initErr any
			if shortDetected {
				contentKind = "short"
				if !allowShorts {
					initStatus = "unavailable"
					initErr = shortsDisabledErr
					stats["shorts_skipped"] = stats["shorts_skipped"].(int) + 1
				}
			}
			_, _ = eng.DB.ExecArgs(
				`INSERT INTO videos(video_id,channel_id,url,title,description,published_at,published_ts,discovered_at,content_kind,transcript_status,transcript_error)
				 VALUES (?,?,?,?,?,?,?,?,?,?,?)
				 ON CONFLICT(video_id) DO UPDATE SET
				   channel_id=EXCLUDED.channel_id,
				   url=EXCLUDED.url,
				   title=COALESCE(NULLIF(EXCLUDED.title,''), videos.title),
				   description=COALESCE(NULLIF(EXCLUDED.description,''), videos.description),
				   published_at=COALESCE(NULLIF(EXCLUDED.published_at,''), videos.published_at),
				   published_ts=COALESCE(EXCLUDED.published_ts, videos.published_ts),
				   content_kind=COALESCE(NULLIF(EXCLUDED.content_kind,''), videos.content_kind),
				   transcript_status=CASE WHEN videos.transcript_status IN ('complete','no_matching_language','unavailable','captions_disabled') AND EXCLUDED.transcript_status != 'complete' THEN videos.transcript_status ELSE EXCLUDED.transcript_status END,
				   transcript_error=CASE WHEN videos.transcript_status IN ('complete','no_matching_language','unavailable','captions_disabled') THEN videos.transcript_error ELSE COALESCE(EXCLUDED.transcript_error, videos.transcript_error) END`,
				vid, ch.id, entryURL, strings.TrimSpace(e.Title), strings.TrimSpace(e.Description), pubStored, pts, now, contentKind, initStatus, initErr)
			if exists == 0 {
				newVideos++
			}
		}
		stats["new_videos"] = stats["new_videos"].(int) + newVideos
		stats["channels_synced"] = stats["channels_synced"].(int) + 1
		markChannelSyncSuccess(eng.DB, ch.id, now)
		// Subsequent success supersedes prior stale RSS failures for this channel.
		_, _ = eng.DB.ExecArgs("UPDATE errors SET resolved=1 WHERE code='RSS_SYNC_FAILED' AND item_id=? AND resolved=0", ch.id)

		shortFilterSQL := ""
		if !allowShorts {
			if skipped := excludeChannelShorts(eng.DB, ch.id); skipped > 0 {
				stats["shorts_skipped"] = stats["shorts_skipped"].(int) + skipped
			}
			shortFilterSQL = " AND LOWER(COALESCE(content_kind,''))!='short' AND LOWER(COALESCE(url,'')) NOT LIKE '%/shorts/%' AND NOT (COALESCE(duration_ms,0) BETWEEN 1 AND 60000)"
		}

		// Transcripts for this channel's pending videos first (bounded per
		// run), then bounded retries of transient 'failed' videos. Terminal
		// statuses (no_captions etc.) are never re-fetched (D-086).
		rem := maxTranscripts - len(jobs)
		if rem > 0 {
			var pending []string
			_ = eng.DB.Query("SELECT video_id FROM videos WHERE channel_id=? AND transcript_status='pending'"+shortFilterSQL+" ORDER BY published_ts DESC LIMIT ?", func(st *sqlite.Stmt) error {
				vid := st.ColumnText(0)
				if !queuedVideos[vid] {
					pending = append(pending, vid)
					queuedVideos[vid] = true
				}
				return nil
			}, ch.id, rem)
			if len(pending) < rem {
				recentPremiereCutoff := time.Now().Unix() - 14*86400
				_ = eng.DB.Query(`SELECT video_id, transcript_status, COALESCE(retry_attempts,0), COALESCE(transcript_error,'') FROM videos
					WHERE channel_id=?`+shortFilterSQL+`
					  AND (COALESCE(retry_after,'') = '' OR retry_after <= ?)
					  AND (transcript_status='failed'
					       OR (transcript_status='unavailable' AND COALESCE(transcript_error,'')!=?
					           AND (lower(COALESCE(transcript_error,'')) LIKE '%live_stream_offline%'
					             OR lower(COALESCE(transcript_error,'')) LIKE '%will begin in%'
					             OR lower(COALESCE(transcript_error,'')) LIKE '%premieres in%'
					             OR COALESCE(published_ts,0) >= ?)
					           AND COALESCE(retry_attempts,0) < 15))
					ORDER BY last_attempt_at ASC LIMIT ?`, func(st *sqlite.Stmt) error {
					vid2, stName, att, terr := st.ColumnText(0), st.ColumnText(1), st.ColumnInt64(2), st.ColumnText(3)
					eligible := (stName == "unavailable" && (att < 5 || (isUpcomingLiveOrPremiereErr(terr) && att < 15))) || retryEligible(stName, att)
					if !queuedVideos[vid2] && eligible && len(pending) < rem {
						pending = append(pending, vid2)
						queuedVideos[vid2] = true
					}
					return nil
				}, ch.id, now, shortsDisabledErr, recentPremiereCutoff, rem)
			}
			langsCopy := append([]string(nil), langs...)
			for _, vid := range pending {
				if len(jobs) >= maxTranscripts {
					break
				}
				jobs = append(jobs, transcriptJob{channelID: ch.id, handle: ch.handle, videoID: vid, langs: langsCopy, allowShorts: allowShorts})
			}
		}
	}

	// Fetch transcripts concurrently (bounded 3-worker semaphore; pure curlx + CPU)
	// and commit SQLite writes strictly serialized on the main goroutine so Peak WS
	// stays < 30 MiB with zero DB lock contention.
	if len(jobs) > 0 {
		workers := transcriptFetchWorkers
		if len(jobs) < workers {
			workers = len(jobs)
		}
		resCh := make(chan transcriptFetchResult, workers)
		go func() {
			sem := make(chan struct{}, workers)
			var wg sync.WaitGroup
			for _, job := range jobs {
				wg.Add(1)
				sem <- struct{}{}
				go func(j transcriptJob) {
					defer wg.Done()
					defer func() { <-sem }()
					resCh <- fetchOneTranscriptWithProxy(j.channelID, j.handle, j.videoID, j.langs, j.allowShorts, proxyURL)
				}(job)
			}
			wg.Wait()
			close(resCh)
		}()
		for res := range resCh {
			commitOneTranscript(eng, res, stats)
		}
		if eng.EmbedderLoaded() {
			eng.ReleaseEmbedder()
		}
	}

	trFailed, _ := stats["transcripts_failed"].(int)
	errs = appendTranscriptFailureError(errs, trFailed)
	stats["errors"] = errs
	chSynced, _ := stats["channels_synced"].(int)
	newVids, _ := stats["new_videos"].(int)
	trCompleted, _ := stats["transcripts_completed"].(int)
	status := "success"
	if len(errs) > 0 || trFailed > 0 {
		if chSynced == 0 && newVids == 0 && trCompleted == 0 {
			status = "failed"
		} else {
			status = "partial"
		}
	}
	countsJSON, _ := json.Marshal(map[string]any{
		"channels_synced":       stats["channels_synced"],
		"new_videos":            stats["new_videos"],
		"transcripts_completed": stats["transcripts_completed"],
		"transcripts_failed":    stats["transcripts_failed"],
		"shorts_skipped":        stats["shorts_skipped"],
	})
	var errsVal any
	if len(errs) > 0 {
		if eb, merr := json.Marshal(errs); merr == nil {
			errsVal = string(eb)
		}
	}
	_, _ = eng.DB.ExecArgs(
		`INSERT INTO runs(run_id, source, trigger, relevant_date, status, started_at, finished_at, counts, errors)
		 VALUES (?,?,?,?,?,?,?,?,?)
		 ON CONFLICT(run_id) DO UPDATE SET status=EXCLUDED.status, finished_at=EXCLUDED.finished_at, counts=EXCLUDED.counts, errors=EXCLUDED.errors`,
		rid, "youtube", trigger, started.Format("2006-01-02"), status,
		startedISO, nowISO(), string(countsJSON), errsVal)
	runFinalized = true
	stats["run_id"] = rid
	stats["elapsed_ms"] = float64(time.Since(started).Milliseconds())
	return stats, nil
}

// finalizeInterruptedSyncRun marks a still-running YouTube sync run as partial
// with SYNC_INTERRUPTED if SyncYouTubeWithTrigger exits before finalization.
func finalizeInterruptedSyncRun(eng *search.Engine, rid string, stats map[string]any, errs []any) {
	if eng == nil || eng.DB == nil {
		return
	}
	countsJSON, _ := json.Marshal(map[string]any{
		"channels_synced":       stats["channels_synced"],
		"new_videos":            stats["new_videos"],
		"transcripts_completed": stats["transcripts_completed"],
		"transcripts_failed":    stats["transcripts_failed"],
		"shorts_skipped":        stats["shorts_skipped"],
	})
	var errsVal any
	if len(errs) > 0 {
		if eb, merr := json.Marshal(errs); merr == nil {
			errsVal = string(eb)
		}
	} else {
		errsVal = `[{"source":"youtube","code":"SYNC_INTERRUPTED","message":"youtube sync exited before finalization"}]`
	}
	_, _ = eng.DB.ExecArgs(
		"UPDATE runs SET status='partial', finished_at=?, counts=?, errors=? WHERE run_id=? AND status='running'",
		nowISO(), string(countsJSON), errsVal, rid)
}

// appendTranscriptFailureError records a structured TRANSCRIPT_FETCH_FAILED entry
// when one or more transcripts failed and no higher-level sync error was recorded.
func appendTranscriptFailureError(errs []any, trFailed int) []any {
	if trFailed > 0 && len(errs) == 0 {
		errs = append(errs, map[string]any{
			"source":  "youtube",
			"code":    "TRANSCRIPT_FETCH_FAILED",
			"message": fmt.Sprintf("%d transcript(s) failed during youtube sync", trFailed),
		})
	}
	return errs
}

var innertubeKeyRe = regexp.MustCompile(`"INNERTUBE_API_KEY":\s*"([A-Za-z0-9_-]+)"`)
var consentValRe = regexp.MustCompile(`name="v" value="(.*?)"`)

// ExtractInnertubeKey pulls the InnerTube API key from watch-page HTML
// (mirrors youtube_transcript_api _extract_innertube_api_key).
func ExtractInnertubeKey(page string) string {
	m := innertubeKeyRe.FindStringSubmatch(html.UnescapeString(page))
	if m == nil {
		return ""
	}
	return m[1]
}

type srvText struct {
	Start string `xml:"start,attr"`
	Dur   string `xml:"dur,attr"`
	Text  string `xml:",chardata"`
}

type srvDoc struct {
	Texts []srvText `xml:"text"`
}

// ParseSrvTranscript parses the default timedtext srv XML
// (<transcript><text start="sec" dur="sec">..</text></transcript>) into cues.
func ParseSrvTranscript(body []byte) []cue {
	var doc srvDoc
	if err := xml.Unmarshal(body, &doc); err != nil {
		return nil
	}
	var cues []cue
	for _, t := range doc.Texts {
		text := strings.TrimSpace(unescapeTranscriptText(t.Text))
		if text == "" {
			continue
		}
		sf, _ := strconv.ParseFloat(t.Start, 64)
		df, _ := strconv.ParseFloat(t.Dur, 64)
		startMs := int64(sf*1000 + 0.5)
		durMs := int64(df*1000 + 0.5)
		cues = append(cues, cue{Text: text, StartMs: startMs, DurationMs: durMs, EndMs: startMs + durMs})
	}
	return cues
}

const browserUA = "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

// fetchCaptionTracks mirrors youtube_transcript_api: watch HTML -> InnerTube
// key -> POST youtubei/v1/player (ANDROID client) -> captionTracks.
// Returns (tracks, present, terminalStatus, detail, publishDate, lengthSeconds).
// terminalStatus != "" means stop with that video status.
func fetchCaptionTracks(vid string) ([]captionTrack, bool, string, string, string, int64) {
	return fetchCaptionTracksWithProxy(vid, "")
}

func fetchCaptionTracksWithProxy(vid, proxyURL string) ([]captionTrack, bool, string, string, string, int64) {
	watchURL := "https://www.youtube.com/watch?v=" + vid
	_, pageBody, err := curlx.DoWithProxy("GET", watchURL, []string{browserUA, "Accept-Language: en-US"}, nil, 60, proxyURL)
	if err != nil {
		return nil, false, "failed", err.Error(), "", 0
	}
	page := string(pageBody)
	key := ExtractInnertubeKey(page)
	if key == "" && strings.Contains(page, "consent.youtube.com") {
		if m := consentValRe.FindStringSubmatch(page); m != nil {
			_, b2, e2 := curlx.DoWithProxy("GET", watchURL, []string{browserUA, "Accept-Language: en-US", "Cookie: CONSENT=YES+" + m[1]}, nil, 60, proxyURL)
			if e2 == nil {
				page = string(b2)
				key = ExtractInnertubeKey(page)
			}
		}
	}
	if key == "" {
		return nil, false, "failed", "no INNERTUBE_API_KEY in watch page", "", 0
	}
	payload, _ := json.Marshal(map[string]any{
		"context": map[string]any{"client": map[string]any{"clientName": "ANDROID", "clientVersion": "20.10.38"}},
		"videoId": vid,
	})
	code, resp, err := curlx.DoWithProxy("POST", "https://www.youtube.com/youtubei/v1/player?key="+key,
		[]string{browserUA, "Content-Type: application/json"}, payload, 60, proxyURL)
	if err != nil {
		return nil, false, "failed", err.Error(), "", 0
	}
	if code >= 400 {
		return nil, false, "failed", fmt.Sprintf("innertube HTTP %d", code), "", 0
	}
	var data struct {
		PlayabilityStatus struct {
			Status string `json:"status"`
			Reason string `json:"reason"`
		} `json:"playabilityStatus"`
		VideoDetails struct {
			LengthSeconds string `json:"lengthSeconds"`
		} `json:"videoDetails"`
		Captions struct {
			Renderer struct {
				CaptionTracks []captionTrack `json:"captionTracks"`
			} `json:"playerCaptionsTracklistRenderer"`
		} `json:"captions"`
		Microformat struct {
			Renderer struct {
				PublishDate string `json:"publishDate"`
				UploadDate  string `json:"uploadDate"`
			} `json:"playerMicroformatRenderer"`
		} `json:"microformat"`
	}
	if err := json.Unmarshal(resp, &data); err != nil {
		return nil, false, "failed", "innertube response not JSON: " + err.Error(), "", 0
	}
	lengthSec, _ := strconv.ParseInt(strings.TrimSpace(data.VideoDetails.LengthSeconds), 10, 64)
	if st := data.PlayabilityStatus.Status; st != "" && st != "OK" {
		reason := data.PlayabilityStatus.Reason
		lr := strings.ToLower(reason)
		switch {
		case strings.Contains(lr, "bot"):
			return nil, false, "blocked", "playability " + st + ": " + reason, "", lengthSec
		case strings.Contains(lr, "age"):
			return nil, false, "unavailable", "playability " + st + ": " + reason, "", lengthSec
		default:
			return nil, false, "unavailable", "playability " + st + ": " + reason, "", lengthSec
		}
	}
	tracks := data.Captions.Renderer.CaptionTracks
	if tracks == nil {
		return nil, false, "captions_disabled", "no captionTracks in innertube response", "", lengthSec
	}
	pub := data.Microformat.Renderer.PublishDate
	if pub == "" {
		pub = data.Microformat.Renderer.UploadDate
	}
	return tracks, true, "", "", pub, lengthSec
}

type transcriptFetchResult struct {
	channelID    string
	handle       string
	videoID      string
	publishDate  string
	failStatus   string
	failMsg      string
	language     string
	isGen        bool
	text         string
	spans        []span
	spansJSON    string
	cuesZ        []byte
	sha          string
	maxEndMs     int64
	skippedShort bool
}

// fetchOneTranscript performs pure network (curlx) + CPU parsing/compression
// with zero DB or shared-state access so it can run safely in parallel workers.
func fetchOneTranscript(channelID, handle, vid string, langs []string, allowShorts bool) transcriptFetchResult {
	return fetchOneTranscriptWithProxy(channelID, handle, vid, langs, allowShorts, "")
}

// fetchOneTranscriptWithProxy runs direct InnerTube/timedtext fetch with an
// optional proxyURL, falling back to yt-dlp when IP-blocked or rate-limited.
func fetchOneTranscriptWithProxy(channelID, handle, vid string, langs []string, allowShorts bool, proxyURL string) transcriptFetchResult {
	res := fetchOneTranscriptDirect(channelID, handle, vid, langs, allowShorts, proxyURL)
	if res.failStatus != "" && !res.skippedShort && shouldFallbackToYtDlp(res.failStatus, res.failMsg) {
		cues, lang, isGen, err := fetchTranscriptViaYtDlp(vid, langs, proxyURL)
		if err == nil && len(cues) > 0 {
			text := ReconstructText(cues)
			if strings.TrimSpace(text) != "" {
				spans := GroupSpans(cues)
				spansJSON, _ := json.Marshal(spans)
				maxEndMs := int64(0)
				for _, sp := range spans {
					if sp.EndMs > maxEndMs {
						maxEndMs = sp.EndMs
					}
				}
				res.failStatus = ""
				res.failMsg = ""
				res.language = lang
				res.isGen = isGen
				res.text = text
				res.spans = spans
				res.spansJSON = string(spansJSON)
				res.cuesZ = zlibJSON(cues)
				res.sha = embed.SHA256Hex([]byte(text))
				if maxEndMs > 0 {
					res.maxEndMs = maxEndMs
				}
				return res
			}
			err = fmt.Errorf("yt-dlp transcript text empty")
		}
		if err != nil {
			res.failMsg = truncate(res.failMsg+"; yt-dlp fallback: "+truncate(err.Error(), 200), 500)
		}
	}
	return res
}

func fetchOneTranscriptDirect(channelID, handle, vid string, langs []string, allowShorts bool, proxyURL string) transcriptFetchResult {
	res := transcriptFetchResult{channelID: channelID, handle: handle, videoID: vid}
	// InnerTube flow (watch-scraped timedtext URLs carry exp=xpe and return
	// empty bodies; innertube-issued URLs work and mirror the Python library).
	tracks, present, termStatus, termDetail, publishDate, lengthSec := fetchCaptionTracksWithProxy(vid, proxyURL)
	res.publishDate = publishDate
	if lengthSec > 0 {
		res.maxEndMs = lengthSec * 1000
	}
	if !allowShorts && isShortVideo("", "", lengthSec*1000) {
		res.skippedShort = true
		res.failStatus = "unavailable"
		res.failMsg = shortsDisabledErr
		return res
	}
	if termStatus != "" {
		res.failStatus = termStatus
		res.failMsg = truncate(termDetail, 500)
		return res
	}
	track, code := SelectTrack(tracks, present, langs)
	if code != "" {
		msg := "no matching caption track for preferred languages " + strings.Join(langs, ",")
		if code == "captions_disabled" {
			msg = "captions disabled for this video"
		}
		res.failStatus = code
		res.failMsg = msg
		return res
	}
	trackURL := strings.ReplaceAll(track.BaseURL, "&fmt=srv3", "")
	if strings.Contains(trackURL, "exp=xpe") {
		res.failStatus = "blocked"
		res.failMsg = "caption URL requires PO token (exp=xpe)"
		return res
	}
	_, ttBody, err := curlx.GetWithProxy(trackURL, 60, proxyURL)
	if err != nil {
		res.failStatus = "failed"
		res.failMsg = truncate(err.Error(), 500)
		return res
	}
	cues := ParseSrvTranscript(ttBody)
	if len(cues) == 0 {
		cues = ParseTimedtextJSON3(ttBody)
	}
	text := ReconstructText(cues)
	if len(cues) == 0 || strings.TrimSpace(text) == "" {
		res.failStatus = "no_captions"
		res.failMsg = "caption track returned no cues"
		return res
	}
	spans := GroupSpans(cues)
	spansJSON, _ := json.Marshal(spans)
	maxEndMs := int64(0)
	for _, sp := range spans {
		if sp.EndMs > maxEndMs {
			maxEndMs = sp.EndMs
		}
	}
	res.language = track.Language
	res.isGen = strings.EqualFold(track.Kind, "asr")
	res.text = text
	res.spans = spans
	res.spansJSON = string(spansJSON)
	res.cuesZ = zlibJSON(cues)
	res.sha = embed.SHA256Hex([]byte(text))
	res.maxEndMs = maxEndMs
	return res
}

// commitOneTranscript persists a fetched transcript into SQLite, FTS, and
// extra_vecs on the main goroutine (serialized DB + stats access).
func commitOneTranscript(eng *search.Engine, res transcriptFetchResult, stats map[string]any) {
	now := nowISO()
	if res.publishDate != "" {
		pubStored, pts := parsePublished(res.publishDate)
		if ts, ok := pts.(int64); ok {
			_, _ = eng.DB.ExecArgs("UPDATE videos SET published_at=COALESCE(published_at, ?), published_ts=COALESCE(published_ts, ?) WHERE video_id=?", pubStored, ts, res.videoID)
		}
	}
	if res.skippedShort {
		_, _ = eng.DB.ExecArgs("UPDATE videos SET content_kind='short', duration_ms=COALESCE(NULLIF(?,0), duration_ms), transcript_status='unavailable', transcript_error=?, last_attempt_at=? WHERE video_id=?",
			res.maxEndMs, shortsDisabledErr, now, res.videoID)
		stats["shorts_skipped"] = stats["shorts_skipped"].(int) + 1
		return
	}
	if res.failStatus != "" {
		if isUpcomingLiveOrPremiereErr(res.failMsg) {
			retryAfter := time.Now().UTC().Add(6 * time.Hour).Format(time.RFC3339)
			_, _ = eng.DB.ExecArgs("UPDATE videos SET transcript_status=?, transcript_error=?, last_attempt_at=?, retry_attempts=COALESCE(retry_attempts,0)+1, retry_after=? WHERE video_id=?",
				res.failStatus, res.failMsg, now, retryAfter, res.videoID)
		} else {
			_, _ = eng.DB.ExecArgs("UPDATE videos SET transcript_status=?, transcript_error=?, last_attempt_at=?, retry_attempts=COALESCE(retry_attempts,0)+1, retry_after=NULL WHERE video_id=?",
				res.failStatus, res.failMsg, now, res.videoID)
		}
		stats["transcripts_failed"] = stats["transcripts_failed"].(int) + 1
		return
	}
	fetchedTs := time.Now().Unix()
	// Embed spans BEFORE opening the SQLite write transaction (bounded to 8s /
	// 40 spans per video so long podcasts never hold DB locks or stall sync).
	type spanVec struct {
		source  string
		startS  int64
		encoded []byte
	}
	var embeddedSpans []spanVec
	if vecsOK(eng) {
		const maxInlineSpans = 40
		embedDeadline := time.Now().Add(8 * time.Second)
		for _, sp := range res.spans {
			if len(embeddedSpans) >= maxInlineSpans || time.Now().After(embedDeadline) {
				break
			}
			if vec, ok := eng.EmbedText(sp.Text); ok {
				embeddedSpans = append(embeddedSpans, spanVec{
					source:  fmt.Sprintf("youtube:%s:%s:%v#%d", res.videoID, res.language, res.isGen, sp.ChunkIndex),
					startS:  int64(sp.StartMs / 1000),
					encoded: embed.EncodeVec(vec),
				})
			}
		}
	}
	// Area D P0: only stamp model_name when ALL spans were embedded; if a long
	// podcast hit the inline 40-span / 8s cap, leave model_name=NULL so
	// backfill-embeddings finishes indexing the remaining spans.
	var modelName any
	if len(res.spans) > 0 && len(embeddedSpans) >= len(res.spans) {
		modelName = "all-MiniLM-L6-v2"
	}
	inTx := false
	if _, berr := eng.DB.ExecArgs("BEGIN IMMEDIATE"); berr == nil {
		inTx = true
	}
	cleanText := unescapeTranscriptText(res.text)
	_, _ = eng.DB.ExecArgs(
		`INSERT OR REPLACE INTO transcripts(video_id, language, is_generated, content_sha256, title, text, cues_z, chunk_spans, fetched_at, fetched_ts, content_state, model_name)
		 VALUES (?,?,?,?,?,?,?,?,?,?, 'complete', ?)`,
		res.videoID, res.language, boolInt(res.isGen), res.sha, "", cleanText, res.cuesZ, res.spansJSON, now, fetchedTs, modelName)
	kind := "regular"
	if res.maxEndMs > 0 && res.maxEndMs <= 61000 {
		kind = "short"
	}
	_, _ = eng.DB.ExecArgs("UPDATE videos SET transcript_status='complete', duration_ms=?, content_kind=COALESCE(NULLIF(content_kind,''), ?), transcript_error='', retry_after=NULL, last_attempt_at=?, last_complete_at=? WHERE video_id=?", res.maxEndMs, kind, now, now, res.videoID)
	// FTS (one row per transcript using canonical youtube:<video_id>:<lang>:<True|False> key)
	isGenStr := "False"
	if res.isGen {
		isGenStr = "True"
	}
	ftsExtID := fmt.Sprintf("youtube:%s:%s:%s", res.videoID, res.language, isGenStr)
	var oldRids []int64
	_ = eng.DB.Query("SELECT rowid FROM fts WHERE kind='youtube' AND (ext_id=? OR ext_id=?)", func(st *sqlite.Stmt) error {
		oldRids = append(oldRids, st.ColumnInt64(0))
		return nil
	}, ftsExtID, res.videoID)
	for _, oldRid := range oldRids {
		_, _ = eng.DB.ExecArgs("DELETE FROM fts WHERE rowid=?", oldRid)
	}
	var title string
	var pubTS int64
	_ = eng.DB.Query("SELECT COALESCE(title,''), COALESCE(published_ts,0) FROM videos WHERE video_id=?", func(st *sqlite.Stmt) error {
		title = st.ColumnText(0)
		pubTS = st.ColumnInt64(1)
		return nil
	}, res.videoID)
	if pubTS <= 0 {
		pubTS = fetchedTs
	}
	canonAuthorID := ""
	_ = eng.DB.Query("SELECT COALESCE(author_id,'') FROM youtube_channels WHERE channel_id=? LIMIT 1", func(st *sqlite.Stmt) error {
		canonAuthorID = strings.TrimSpace(st.ColumnText(0))
		return nil
	}, res.channelID)
	if canonAuthorID == "" {
		if res.channelID != "" && !strings.HasPrefix(res.channelID, "youtube:") {
			canonAuthorID = "youtube:" + res.channelID
		} else {
			canonAuthorID = res.channelID
		}
	}
	_, _ = eng.DB.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('youtube', ?, ?, ?, ?)", ftsExtID, title, res.handle, cleanText)
	for _, sv := range embeddedSpans {
		_, _ = eng.DB.ExecArgs("INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
			sv.source, "youtube", canonAuthorID, pubTS, sv.encoded)
	}
	if inTx {
		if _, cerr := eng.DB.ExecArgs("COMMIT"); cerr != nil {
			_, _ = eng.DB.ExecArgs("ROLLBACK")
		}
	}
	stats["transcripts_completed"] = stats["transcripts_completed"].(int) + 1
}

func isUpcomingLiveOrPremiereErr(msg string) bool {
	low := strings.ToLower(msg)
	return strings.Contains(low, "live_stream_offline") ||
		strings.Contains(low, "will begin in") ||
		strings.Contains(low, "premieres in")
}

func completeOne(eng *search.Engine, channelID, handle, vid string, langs []string, stats map[string]any) {
	dataDir := ""
	if eng != nil {
		dataDir = eng.DataDir
	}
	commitOneTranscript(eng, fetchOneTranscriptWithProxy(channelID, handle, vid, langs, loadIncludeShorts(eng), ResolveYouTubeProxy(dataDir)), stats)
}

func boolInt(b bool) int {
	if b {
		return 1
	}
	return 0
}

func vecsOK(eng *search.Engine) bool { return eng.EmbedderReady() }

// parsePublishDateJSON extracts microformat publishDate/uploadDate from an
// Innertube player response (WEB client carries microformat; ANDROID does not).
func parsePublishDateJSON(body []byte) string {
	var data struct {
		Microformat struct {
			Renderer struct {
				PublishDate string `json:"publishDate"`
				UploadDate  string `json:"uploadDate"`
			} `json:"playerMicroformatRenderer"`
		} `json:"microformat"`
	}
	if err := json.Unmarshal(body, &data); err != nil {
		return ""
	}
	if data.Microformat.Renderer.PublishDate != "" {
		return data.Microformat.Renderer.PublishDate
	}
	return data.Microformat.Renderer.UploadDate
}

// innertubeKeyFor scrapes a fresh Innertube API key from a watch page.
func innertubeKeyFor(vid string, proxyURL ...string) string {
	pURL := ""
	if len(proxyURL) > 0 {
		pURL = proxyURL[0]
	}
	watchURL := "https://www.youtube.com/watch?v=" + vid
	_, pageBody, err := curlx.DoWithProxy("GET", watchURL, []string{browserUA, "Accept-Language: en-US"}, nil, 60, pURL)
	if err != nil {
		return ""
	}
	page := string(pageBody)
	key := ExtractInnertubeKey(page)
	if key == "" && strings.Contains(page, "consent.youtube.com") {
		if m := consentValRe.FindStringSubmatch(page); m != nil {
			_, b2, e2 := curlx.DoWithProxy("GET", watchURL, []string{browserUA, "Accept-Language: en-US", "Cookie: CONSENT=YES+" + m[1]}, nil, 60, pURL)
			if e2 == nil {
				key = ExtractInnertubeKey(string(b2))
			}
		}
	}
	return key
}

// fetchPublishDateWEB POSTs Innertube player (WEB client) and returns the
// microformat publish date. WEB returns microformat even when playability is
// UNPLAYABLE, which is sufficient for date backfill.
func fetchPublishDateWEB(vid, key string, proxyURL ...string) (string, error) {
	pURL := ""
	if len(proxyURL) > 0 {
		pURL = proxyURL[0]
	}
	payload, _ := json.Marshal(map[string]any{
		"context": map[string]any{"client": map[string]any{"clientName": "WEB", "clientVersion": "2.20261221.00.00", "hl": "en"}},
		"videoId": vid,
	})
	code, resp, err := curlx.DoWithProxy("POST", "https://www.youtube.com/youtubei/v1/player?key="+key,
		[]string{browserUA, "Content-Type: application/json"}, payload, 30, pURL)
	if err != nil {
		return "", err
	}
	if code >= 400 {
		return "", fmt.Errorf("innertube HTTP %d", code)
	}
	return parsePublishDateJSON(resp), nil
}

// BackfillPublished fills NULL published_at/published_ts for legacy videos by
// probing Innertube (WEB) microformat dates: one small POST per video after a
// single watch-page key scrape. Only NULL columns are written (COALESCE
// guard), so re-runs are idempotent. limit <= 0 means all dateless rows.
func BackfillPublished(eng *search.Engine, limit int) (map[string]any, error) {
	started := time.Now()
	stats := map[string]any{
		"checked": 0, "updated": 0, "no_date": 0, "errors": 0,
		"error_samples": []any{},
	}
	var ids []string
	q := "SELECT video_id FROM videos WHERE published_at IS NULL ORDER BY discovered_at ASC, video_id ASC"
	args := []any{}
	if limit > 0 {
		q += " LIMIT ?"
		args = append(args, limit)
	}
	_ = eng.DB.Query(q, func(st *sqlite.Stmt) error {
		ids = append(ids, st.ColumnText(0))
		return nil
	}, args...)
	var errSamples []any
	proxyURL := ResolveYouTubeProxy(eng.DataDir)
	key := ""
	for _, vid := range ids {
		stats["checked"] = stats["checked"].(int) + 1
		if key == "" {
			key = innertubeKeyFor(vid, proxyURL)
		}
		if key == "" {
			stats["errors"] = stats["errors"].(int) + 1
			if len(errSamples) < 20 {
				errSamples = append(errSamples, map[string]any{"video_id": vid, "error": "no INNERTUBE_API_KEY in watch page"})
			}
			continue
		}
		date, err := fetchPublishDateWEB(vid, key, proxyURL)
		if err != nil {
			key = innertubeKeyFor(vid, proxyURL)
			if key != "" {
				date, err = fetchPublishDateWEB(vid, key, proxyURL)
			}
		}
		if err != nil {
			stats["errors"] = stats["errors"].(int) + 1
			if len(errSamples) < 20 {
				errSamples = append(errSamples, map[string]any{"video_id": vid, "error": truncate(err.Error(), 200)})
			}
			continue
		}
		if date == "" {
			stats["no_date"] = stats["no_date"].(int) + 1
			continue
		}
		pubStored, pts := parsePublished(date)
		ts, ok := pts.(int64)
		if !ok {
			stats["no_date"] = stats["no_date"].(int) + 1
			continue
		}
		_, _ = eng.DB.ExecArgs("UPDATE videos SET published_at=COALESCE(published_at, ?), published_ts=COALESCE(published_ts, ?) WHERE video_id=?", pubStored, ts, vid)
		stats["updated"] = stats["updated"].(int) + 1
	}
	stats["error_samples"] = errSamples
	stats["elapsed_ms"] = float64(time.Since(started).Milliseconds())
	return stats, nil
}

// parseDescriptionJSON extracts the video description from an Innertube player
// response (videoDetails.shortDescription, falling back to microformat).
func parseDescriptionJSON(body []byte) string {
	// Parse each source independently: microformat.renderer.description can be an
	// object, and a shared struct would fail the whole unmarshal (Wave 95 fix).
	var data struct {
		VideoDetails struct {
			ShortDescription string `json:"shortDescription"`
		} `json:"videoDetails"`
	}
	if err := json.Unmarshal(body, &data); err == nil {
		if s := strings.TrimSpace(data.VideoDetails.ShortDescription); s != "" {
			return s
		}
	}
	var mf struct {
		Microformat struct {
			Renderer struct {
				Description any `json:"description"`
			} `json:"playerMicroformatRenderer"`
		} `json:"microformat"`
	}
	if err := json.Unmarshal(body, &mf); err == nil {
		if s, ok := mf.Microformat.Renderer.Description.(string); ok {
			return strings.TrimSpace(s)
		}
		if obj, ok := mf.Microformat.Renderer.Description.(map[string]any); ok {
			if st, ok := obj["simpleText"].(string); ok {
				return strings.TrimSpace(st)
			}
		}
	}
	return ""
}

// fetchDescriptionWEB POSTs the Innertube player (WEB client) once for the
// video description.
func fetchDescriptionWEB(vid, key string, proxyURL ...string) (string, error) {
	pURL := ""
	if len(proxyURL) > 0 {
		pURL = proxyURL[0]
	}
	payload, _ := json.Marshal(map[string]any{
		"context": map[string]any{"client": map[string]any{"clientName": "WEB", "clientVersion": "2.20261221.00.00", "hl": "en"}},
		"videoId": vid,
	})
	code, resp, err := curlx.DoWithProxy("POST", "https://www.youtube.com/youtubei/v1/player?key="+key,
		[]string{browserUA, "Content-Type: application/json"}, payload, 30, pURL)
	if err != nil {
		return "", err
	}
	if code >= 400 {
		return "", fmt.Errorf("innertube HTTP %d", code)
	}
	return parseDescriptionJSON(resp), nil
}

// BackfillDescriptions fills blank videos.description for complete videos via
// Innertube (WEB), bounded by limit, paced to avoid bursts, writing only blank
// columns (idempotent). Zero visible windows (curlx hidden).
func BackfillDescriptions(eng *search.Engine, limit int) (map[string]any, error) {
	started := time.Now()
	stats := map[string]any{
		"checked": 0, "updated": 0, "no_description": 0, "errors": 0,
		"error_samples": []any{},
	}
	var ids []string
	q := "SELECT video_id FROM videos WHERE TRIM(COALESCE(description,''))='' AND COALESCE(transcript_status,'')='complete' ORDER BY published_ts ASC, video_id ASC"
	args := []any{}
	if limit > 0 {
		q += " LIMIT ?"
		args = append(args, limit)
	}
	_ = eng.DB.Query(q, func(st *sqlite.Stmt) error {
		ids = append(ids, st.ColumnText(0))
		return nil
	}, args...)
	proxyURL := ResolveYouTubeProxy(eng.DataDir)
	var errSamples []any
	key := ""
	for _, vid := range ids {
		stats["checked"] = stats["checked"].(int) + 1
		if key == "" {
			key = innertubeKeyFor(vid, proxyURL)
		}
		if key == "" {
			stats["errors"] = stats["errors"].(int) + 1
			if len(errSamples) < 20 {
				errSamples = append(errSamples, map[string]any{"video_id": vid, "error": "no INNERTUBE_API_KEY in watch page"})
			}
			continue
		}
		desc, err := fetchDescriptionWEB(vid, key, proxyURL)
		if err != nil {
			key = innertubeKeyFor(vid, proxyURL)
			if key != "" {
				desc, err = fetchDescriptionWEB(vid, key, proxyURL)
			}
		}
		if err != nil {
			stats["errors"] = stats["errors"].(int) + 1
			if len(errSamples) < 20 {
				errSamples = append(errSamples, map[string]any{"video_id": vid, "error": truncate(err.Error(), 200)})
			}
			continue
		}
		if desc == "" {
			stats["no_description"] = stats["no_description"].(int) + 1
			continue
		}
		_, _ = eng.DB.ExecArgs("UPDATE videos SET description=? WHERE video_id=? AND TRIM(COALESCE(description,''))=''", desc, vid)
		stats["updated"] = stats["updated"].(int) + 1
		time.Sleep(250 * time.Millisecond)
	}
	stats["error_samples"] = errSamples
	stats["elapsed_ms"] = float64(time.Since(started).Milliseconds())
	return stats, nil
}
