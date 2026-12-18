package search

import (
	"bytes"
	"encoding/json"
	"fmt"
	"html"
	"path/filepath"
	"regexp"
	"strings"
	"time"

	"tweet-intelligence/internal/sqlite"
)

var (
	trailingTcoRe = regexp.MustCompile(`\s+https://t\.co/[A-Za-z0-9]{6,15}$`)
	safeXHandleRe = regexp.MustCompile(`^[A-Za-z0-9_]{1,15}$`)

	sentinelXHandles = map[string]bool{
		"unknown":   true,
		"null":      true,
		"none":      true,
		"deleted":   true,
		"suspended": true,
		"anonymous": true,
	}
)

// normalizeSafeXHandle validates and normalizes an X handle to its canonical
// "@handle" form. Accepts only 1-15 char [A-Za-z0-9_] handles (with or without
// a single leading '@') and rejects placeholder sentinels (unknown, null, none,
// deleted, suspended, anonymous).
func normalizeSafeXHandle(raw string) (string, bool) {
	s := strings.TrimSpace(raw)
	if s == "" {
		return "", false
	}
	bare := strings.TrimPrefix(s, "@")
	if !safeXHandleRe.MatchString(bare) {
		return "", false
	}
	if sentinelXHandles[strings.ToLower(bare)] {
		return "", false
	}
	return "@" + bare, true
}

// isStrictlyTruncatedStub returns true only for tweets that are unambiguously
// truncated stubs (never complete tweets that happen to end in "..."):
//  1. Article-link-only stub ("https://x.com/i/article/...") with no matching row in articles.
//  2. Classic 140-char "RT @..." stub (<= 150 runes ending in "…" or "...").
//  3. 280-char compat stub (250..295 runes after stripping trailing t.co link):
//     ends in Unicode "…", OR (has trailing t.co link AND ends in "...").
func isStrictlyTruncatedStub(txt string, hasArticleRow bool) bool {
	s := strings.TrimSpace(txt)
	if s == "" {
		return false
	}
	// 1) Article-link-only stub with no corresponding articles row.
	if strings.HasPrefix(s, "https://x.com/i/article/") && !strings.ContainsAny(s, " \t\r\n") {
		return !hasArticleRow
	}
	// 2) Classic 140-char RT truncation stub.
	runes := []rune(s)
	if strings.HasPrefix(s, "RT @") && len(runes) <= 150 && (strings.HasSuffix(s, "…") || strings.HasSuffix(s, "...")) {
		return true
	}
	// 3) 280-char compat / NoteTweet preview stub.
	hasTrailingTco := trailingTcoRe.MatchString(s)
	base := s
	if hasTrailingTco {
		base = strings.TrimSpace(trailingTcoRe.ReplaceAllString(s, ""))
	}
	baseRunes := []rune(base)
	if len(baseRunes) >= 250 && len(baseRunes) <= 295 {
		if strings.HasSuffix(base, "…") || (hasTrailingTco && strings.HasSuffix(base, "...")) {
			return true
		}
	}
	return false
}

// IsStrictlyTruncatedStub reports whether text is unambiguously a truncated
// tweet stub, unescaping legacy HTML entities first to match ReconcileDB Pass A.
func IsStrictlyTruncatedStub(text string, hasLinkedArticle bool) bool {
	checkTxt := text
	if hasLegacyHTMLEntity(text) {
		checkTxt = unescapeHTMLEntitiesFully(text)
	}
	return isStrictlyTruncatedStub(checkTxt, hasLinkedArticle)
}

func hasLegacyHTMLEntity(s string) bool {
	return strings.Contains(s, "&amp;") ||
		strings.Contains(s, "&gt;") ||
		strings.Contains(s, "&lt;") ||
		strings.Contains(s, "&quot;") ||
		strings.Contains(s, "&#39;") ||
		strings.Contains(s, "&#x27;") ||
		strings.Contains(s, "&#X27;")
}

func unescapeHTMLEntitiesFully(s string) string {
	cur := s
	for i := 0; i < 3 && hasLegacyHTMLEntity(cur); i++ {
		next := html.UnescapeString(cur)
		if next == cur {
			break
		}
		cur = next
	}
	return cur
}

// extractYTVideoIDFromKey extracts the YouTube video ID from canonical chunk_meta,
// extra_vecs, or fts keys such as "youtube:<vid>:en:True", "ai|youtube:<vid>:en:True",
// "youtube:<vid>:en:true#0", or "yt:<vid>#0".
func extractYTVideoIDFromKey(key string) (string, bool) {
	k := strings.TrimSpace(key)
	if k == "" {
		return "", false
	}
	k = strings.TrimPrefix(k, "ai|")
	var rest string
	switch {
	case strings.HasPrefix(k, "youtube:"):
		rest = k[len("youtube:"):]
	case strings.HasPrefix(k, "yt:"):
		rest = k[len("yt:"):]
	default:
		return "", false
	}
	if idx := strings.IndexAny(rest, ":#@"); idx >= 0 {
		rest = rest[:idx]
	}
	rest = strings.TrimSpace(rest)
	if rest == "" {
		return "", false
	}
	return rest, true
}

// ReconcileDB performs idempotent self-healing passes directly against
// <dataDir>/ti.sqlite without loading IVF or MiniLM:
//   - Downgrades strictly truncated stubs from content_state='complete' to 'partial'.
//   - Unescapes legacy HTML entities in tweets.clean_text / raw_text and updates FTS5.
//   - Normalizes bare safe X handles to '@handle' across tweets, articles, authors,
//     chunk_meta, and re-syncs fts.author for modified rows.
//   - Removes orphaned tweet_media rows whose tweet_id no longer exists in tweets.
//   - Backfills missing main fts rows for complete tweets (fts_tweets_backfilled).
//   - Re-syncs fts rows for tweets with vision_summary missing '[Image Content]' (fts_vision_resynced).
//   - Normalizes bare YouTube fts ext_id keys to canonical youtube:<video_id>:<lang>:<True|False> (fts_youtube_keys_normalized).
//   - Unescapes legacy HTML entities in transcripts.text and matching YouTube fts rows (transcript_entities_fixed).
//   - Stamps pending ad/story tweet_media rows as skipped_policy_class (ad_story_media_skipped).
//
// When dryRun is true, no writes are performed and exact preview counts are returned.
func ReconcileDB(dataDir string, dryRun bool) (map[string]any, error) {
	started := time.Now()
	dbPath := filepath.Join(dataDir, "ti.sqlite")
	db, err := sqlite.Open(dbPath, dryRun)
	if err != nil {
		return nil, fmt.Errorf("open sqlite %s: %w", dbPath, err)
	}
	defer db.Close()
	if !dryRun {
		EnsureWave72Schema(db)
	}

	// --- Pass A: Truncated stubs (complete -> partial) ---
	var stubIDs []string
	stubSet := make(map[string]bool)
	if err := db.Query(`SELECT t.tweet_id, COALESCE(t.clean_text,''),
			EXISTS(SELECT 1 FROM articles a WHERE a.linked_tweet_id = t.tweet_id)
		FROM tweets t
		WHERE t.content_state = 'complete'
		  AND (t.clean_text LIKE '%…%' OR t.clean_text LIKE '%...' OR t.clean_text LIKE 'https://x.com/i/article/%')`,
		func(st *sqlite.Stmt) error {
			tid := st.ColumnText(0)
			txt := st.ColumnText(1)
			hasArt := st.ColumnInt64(2) != 0
			checkTxt := txt
			if hasLegacyHTMLEntity(txt) {
				checkTxt = unescapeHTMLEntitiesFully(txt)
			}
			if isStrictlyTruncatedStub(checkTxt, hasArt) {
				stubIDs = append(stubIDs, tid)
				stubSet[tid] = true
			}
			return nil
		},
	); err != nil {
		return nil, fmt.Errorf("reconcile-db scan stubs: %w", err)
	}

	// --- Pass B: Legacy HTML entities in tweets.clean_text / raw_text ---
	type entityUpdate struct {
		tweetID      string
		cleanText    string
		rawText      string
		authorHandle string
	}
	var entityUpdates []entityUpdate
	entityUpdateSet := make(map[string]bool)
	if err := db.Query(`SELECT tweet_id, COALESCE(clean_text,''), COALESCE(raw_text,''), COALESCE(author_handle,'')
		FROM tweets
		WHERE clean_text LIKE '%&amp;%' OR clean_text LIKE '%&gt;%' OR clean_text LIKE '%&lt;%' OR clean_text LIKE '%&quot;%' OR clean_text LIKE '%&#39;%' OR clean_text LIKE '%&#x27;%' OR clean_text LIKE '%&#X27;%'
		   OR raw_text LIKE '%&amp;%' OR raw_text LIKE '%&gt;%' OR raw_text LIKE '%&lt;%' OR raw_text LIKE '%&quot;%' OR raw_text LIKE '%&#39;%' OR raw_text LIKE '%&#x27;%' OR raw_text LIKE '%&#X27;%'`,
		func(st *sqlite.Stmt) error {
			tid := st.ColumnText(0)
			clean := st.ColumnText(1)
			raw := st.ColumnText(2)
			handle := st.ColumnText(3)
			newClean := clean
			if hasLegacyHTMLEntity(clean) {
				newClean = unescapeHTMLEntitiesFully(clean)
			}
			newRaw := raw
			if hasLegacyHTMLEntity(raw) {
				newRaw = unescapeHTMLEntitiesFully(raw)
			}
			if newClean != clean || newRaw != raw {
				entityUpdates = append(entityUpdates, entityUpdate{
					tweetID:      tid,
					cleanText:    newClean,
					rawText:      newRaw,
					authorHandle: handle,
				})
				entityUpdateSet[tid] = true
			}
			return nil
		},
	); err != nil {
		return nil, fmt.Errorf("reconcile-db scan html entities: %w", err)
	}

	// --- Pass C: Safe author_handle @-prefix normalization ---
	type idHandle struct {
		id     string
		handle string
	}
	type gidHandle struct {
		gid    int64
		handle string
	}
	type ftsAuthorKey struct {
		kind  string
		extID string
	}
	var tweetHandles []idHandle
	var articleHandles []idHandle
	var authorHandles []idHandle
	var chunkMetaHandles []gidHandle
	modifiedFTSAuthors := make(map[ftsAuthorKey]string)

	_ = db.Query(`SELECT tweet_id, COALESCE(author_handle,'') FROM tweets
		WHERE COALESCE(author_handle,'') != '' AND author_handle NOT LIKE '@%'`,
		func(st *sqlite.Stmt) error {
			tid := st.ColumnText(0)
			rawH := st.ColumnText(1)
			if norm, ok := normalizeSafeXHandle(rawH); ok && norm != rawH {
				tweetHandles = append(tweetHandles, idHandle{id: tid, handle: norm})
				modifiedFTSAuthors[ftsAuthorKey{kind: "tweet", extID: tid}] = norm
			}
			return nil
		},
	)
	_ = db.Query(`SELECT article_id, COALESCE(author_handle,'') FROM articles
		WHERE COALESCE(author_handle,'') != '' AND author_handle NOT LIKE '@%'`,
		func(st *sqlite.Stmt) error {
			aid := st.ColumnText(0)
			rawH := st.ColumnText(1)
			if norm, ok := normalizeSafeXHandle(rawH); ok && norm != rawH {
				articleHandles = append(articleHandles, idHandle{id: aid, handle: norm})
				modifiedFTSAuthors[ftsAuthorKey{kind: "article", extID: aid}] = norm
			}
			return nil
		},
	)
	_ = db.Query(`SELECT author_id, COALESCE(handle,'') FROM authors
		WHERE platform = 'x' AND COALESCE(handle,'') != '' AND handle NOT LIKE '@%'`,
		func(st *sqlite.Stmt) error {
			aid := st.ColumnText(0)
			rawH := st.ColumnText(1)
			if norm, ok := normalizeSafeXHandle(rawH); ok && norm != rawH {
				authorHandles = append(authorHandles, idHandle{id: aid, handle: norm})
			}
			return nil
		},
	)
	_ = db.Query(`SELECT gid, COALESCE(author,'') FROM chunk_meta
		WHERE kind IN ('tweet','article') AND COALESCE(author,'') != '' AND author NOT LIKE '@%'`,
		func(st *sqlite.Stmt) error {
			gid := st.ColumnInt64(0)
			rawH := st.ColumnText(1)
			if norm, ok := normalizeSafeXHandle(rawH); ok && norm != rawH {
				chunkMetaHandles = append(chunkMetaHandles, gidHandle{gid: gid, handle: norm})
			}
			return nil
		},
	)

	// --- Pass D: Orphaned tweet_media cleanup ---
	var orphanedMedia int64
	_ = db.Query(`SELECT COUNT(*) FROM tweet_media
		WHERE NOT EXISTS (SELECT 1 FROM tweets t WHERE t.tweet_id = tweet_media.tweet_id)`,
		func(st *sqlite.Stmt) error {
			orphanedMedia = st.ColumnInt64(0)
			return nil
		},
	)

	// Single linear scan of tweet FTS keys + [Image Content] presence (eliminates O(N*M) correlated FTS5 joins: 60s -> <0.5s).
	ftsTweetHasRow := make(map[string]bool, 4096)
	ftsTweetHasImg := make(map[string]bool, 512)
	_ = db.Query(`SELECT ext_id, INSTR(COALESCE(body, ''), '[Image Content]') > 0 FROM fts WHERE kind = 'tweet'`,
		func(st *sqlite.Stmt) error {
			id := st.ColumnText(0)
			ftsTweetHasRow[id] = true
			if st.ColumnInt64(1) != 0 {
				ftsTweetHasImg[id] = true
			}
			return nil
		},
	)

	// --- Pass E: Backfill missing main fts rows for complete tweets (including vision-only tweets) ---
	type missingFTSTweet struct {
		tweetID      string
		text         string
		authorHandle string
	}
	var missingFTSTweets []missingFTSTweet
	_ = db.Query(`SELECT t.tweet_id, COALESCE(NULLIF(t.clean_text,''), t.raw_text, ''), COALESCE(t.author_handle,'')
		FROM tweets t
		WHERE t.content_state = 'complete'
		  AND (TRIM(COALESCE(NULLIF(t.clean_text,''), t.raw_text, '')) != ''
		       OR EXISTS (SELECT 1 FROM tweet_media m WHERE m.tweet_id = t.tweet_id AND TRIM(COALESCE(m.vision_summary,'')) != ''))`,
		func(st *sqlite.Stmt) error {
			tid := st.ColumnText(0)
			if ftsTweetHasRow[tid] || stubSet[tid] || entityUpdateSet[tid] {
				return nil
			}
			missingFTSTweets = append(missingFTSTweets, missingFTSTweet{
				tweetID:      tid,
				text:         st.ColumnText(1),
				authorHandle: st.ColumnText(2),
			})
			return nil
		},
	)

	// --- Pass F: Re-sync fts rows for tweets with vision_summary missing '[Image Content]' ---
	var visionResyncIDs []string
	_ = db.Query(`SELECT DISTINCT m.tweet_id
		FROM tweet_media m
		JOIN tweets t ON t.tweet_id = m.tweet_id
		WHERE TRIM(COALESCE(m.vision_summary, '')) != ''`,
		func(st *sqlite.Stmt) error {
			tid := st.ColumnText(0)
			if entityUpdateSet[tid] || !ftsTweetHasRow[tid] || ftsTweetHasImg[tid] {
				return nil
			}
			visionResyncIDs = append(visionResyncIDs, tid)
			return nil
		},
	)

	// --- Pass G: Normalize bare YouTube fts ext_id keys to canonical youtube:<vid>:<lang>:<True|False> ---
	type bareYouTubeFTSRow struct {
		rowid    int64
		canonExt string
		title    string
		author   string
		body     string
	}
	var bareYouTubeFTS []bareYouTubeFTSRow
	seenBareYTRowID := make(map[int64]bool)
	_ = db.Query(`SELECT f.rowid, f.ext_id, COALESCE(f.title,''), COALESCE(f.author,''), COALESCE(f.body,''),
			tr.language, tr.is_generated
		FROM fts f
		JOIN transcripts tr ON tr.video_id = f.ext_id
		WHERE f.kind = 'youtube'
		  AND COALESCE(f.ext_id,'') != ''
		  AND f.ext_id NOT LIKE 'youtube:%'
		ORDER BY f.rowid ASC, tr.is_generated ASC, tr.language ASC`,
		func(st *sqlite.Stmt) error {
			rid := st.ColumnInt64(0)
			if seenBareYTRowID[rid] {
				return nil
			}
			seenBareYTRowID[rid] = true
			vid := st.ColumnText(1)
			lang := st.ColumnText(5)
			isGen := st.ColumnInt64(6) != 0
			bareYouTubeFTS = append(bareYouTubeFTS, bareYouTubeFTSRow{
				rowid:    rid,
				canonExt: fmt.Sprintf("youtube:%s:%s:%s", vid, lang, ensureBinary(isGen)),
				title:    st.ColumnText(2),
				author:   st.ColumnText(3),
				body:     st.ColumnText(4),
			})
			return nil
		},
	)

	// --- Pass H: Unescape HTML entities in transcripts.text AND transcripts.chunk_spans ---
	type transcriptEntityUpdate struct {
		videoID   string
		language  string
		isGen     int64
		newText   string
		newSpans  string
		textDirty bool
		spanDirty bool
	}
	var transcriptEntityUpdates []transcriptEntityUpdate
	_ = db.Query(`SELECT video_id, language, is_generated, COALESCE(text,''), COALESCE(chunk_spans,'')
		FROM transcripts
		WHERE text LIKE '%&amp;%' OR text LIKE '%&gt;%' OR text LIKE '%&lt;%'
		   OR text LIKE '%&quot;%' OR text LIKE '%&#39;%' OR text LIKE '%&#x27;%' OR text LIKE '%&#X27;%'
		   OR chunk_spans LIKE '%&amp;%' OR chunk_spans LIKE '%&gt;%' OR chunk_spans LIKE '%&lt;%'
		   OR chunk_spans LIKE '%&quot;%' OR chunk_spans LIKE '%&#39;%' OR chunk_spans LIKE '%&#x27;%' OR chunk_spans LIKE '%&#X27;%'
		   OR chunk_spans LIKE '%\u0026%'`,
		func(st *sqlite.Stmt) error {
			vid := st.ColumnText(0)
			lang := st.ColumnText(1)
			isGen := st.ColumnInt64(2)
			txt := st.ColumnText(3)
			spansRaw := st.ColumnText(4)
			newTxt := unescapeHTMLEntitiesFully(txt)
			textDirty := newTxt != txt
			newSpans := spansRaw
			spanDirty := false
			if spansRaw != "" && spansRaw != "[]" {
				var arr []map[string]any
				if json.Unmarshal([]byte(spansRaw), &arr) == nil {
					changed := false
					for i := range arr {
						if s, ok := arr[i]["text"].(string); ok {
							u := unescapeHTMLEntitiesFully(s)
							if u != s {
								arr[i]["text"] = u
								changed = true
							}
						}
					}
					if changed || strings.Contains(spansRaw, `&`) {
						var buf bytes.Buffer
						enc := json.NewEncoder(&buf)
						enc.SetEscapeHTML(false)
						if enc.Encode(arr) == nil {
							encoded := strings.TrimSpace(buf.String())
							if encoded != spansRaw {
								newSpans = encoded
								spanDirty = true
							}
						}
					}
				}
			}
			if textDirty || spanDirty {
				transcriptEntityUpdates = append(transcriptEntityUpdates, transcriptEntityUpdate{
					videoID:   vid,
					language:  lang,
					isGen:     isGen,
					newText:   newTxt,
					newSpans:  newSpans,
					textDirty: textDirty,
					spanDirty: spanDirty,
				})
			}
			return nil
		},
	)

	// Wave 93E: bookmark-aware guards (empty when a minimal test schema lacks the column).
	var hasTweetsBookmarked int64
	_ = db.Query(`SELECT COUNT(*) FROM pragma_table_info('tweets') WHERE name='is_bookmarked'`, func(st *sqlite.Stmt) error {
		hasTweetsBookmarked = st.ColumnInt64(0)
		return nil
	})
	bmExclude := ""
	bmExcludeNoAlias := ""
	bmOnlyNoAlias := "0"
	if hasTweetsBookmarked > 0 {
		bmExclude = " AND COALESCE(t.is_bookmarked,0)=0"
		bmExcludeNoAlias = " AND COALESCE(is_bookmarked,0)=0"
		bmOnlyNoAlias = "COALESCE(is_bookmarked,0)=1"
	}

	// --- Pass I: Mark excluded ad/story pending tweet_media rows cleanly ---
	var adStoryMediaSkipped int64
	_ = db.Query(`SELECT COUNT(*) FROM tweet_media m
		JOIN tweets t ON t.tweet_id = m.tweet_id
		WHERE COALESCE(t.ai_class,'') IN ('ad','story')`+bmExclude+`
		  AND COALESCE(m.processed_at,'') = ''
		  AND COALESCE(m.error,'') = ''`,
		func(st *sqlite.Stmt) error {
			adStoryMediaSkipped = st.ColumnInt64(0)
			return nil
		},
	)

	// --- Pass S (Wave 93E): Un-skip bookmarked media wrongly stamped skipped_policy_class ---
	var bookmarkedMediaUnskipped int64
	_ = db.Query(`SELECT COUNT(*) FROM tweet_media
		WHERE error = 'skipped_policy_class'
		  AND tweet_id IN (SELECT tweet_id FROM tweets WHERE `+bmOnlyNoAlias+`)`,
		func(st *sqlite.Stmt) error {
			bookmarkedMediaUnskipped = st.ColumnInt64(0)
			return nil
		})

	// --- Pass J: Detect orphaned tweet vectors in chunk_meta and extra_vecs ---
	var hasChunkMetaTbl, hasExtraVecsTbl int64
	_ = db.Query(`SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='chunk_meta'`, func(st *sqlite.Stmt) error {
		hasChunkMetaTbl = st.ColumnInt64(0)
		return nil
	})
	_ = db.Query(`SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='extra_vecs'`, func(st *sqlite.Stmt) error {
		hasExtraVecsTbl = st.ColumnInt64(0)
		return nil
	})
	var orphanedChunks, orphanedExtraVecs int64
	if hasChunkMetaTbl > 0 {
		_ = db.Query(`SELECT COUNT(*) FROM chunk_meta
			WHERE (kind = 'tweet' AND source LIKE 'tweet:%'
			       AND NOT EXISTS (SELECT 1 FROM tweets t WHERE t.tweet_id = substr(chunk_meta.source, 7)))
			   OR (source LIKE 'ai|tweet:%'
			       AND NOT EXISTS (SELECT 1 FROM tweets t WHERE t.tweet_id = (CASE WHEN instr(substr(chunk_meta.source, 10), ':') > 0 AND (instr(substr(chunk_meta.source, 10), '|') = 0 OR instr(substr(chunk_meta.source, 10), ':') < instr(substr(chunk_meta.source, 10), '|')) THEN substr(substr(chunk_meta.source, 10), 1, instr(substr(chunk_meta.source, 10), ':') - 1) WHEN instr(substr(chunk_meta.source, 10), '|') > 0 THEN substr(substr(chunk_meta.source, 10), 1, instr(substr(chunk_meta.source, 10), '|') - 1) ELSE substr(chunk_meta.source, 10) END)))
			   OR (kind = 'article' AND source LIKE 'article:%'
			       AND NOT EXISTS (SELECT 1 FROM articles a WHERE a.article_id = substr(chunk_meta.source, 9)))
			   OR (source LIKE 'ai|article:%'
			       AND NOT EXISTS (SELECT 1 FROM articles a WHERE a.article_id = substr(chunk_meta.source, 12)))`,
			func(st *sqlite.Stmt) error {
				orphanedChunks = st.ColumnInt64(0)
				return nil
			})
	}
	if hasExtraVecsTbl > 0 {
		_ = db.Query(`SELECT COUNT(*) FROM extra_vecs
			WHERE kind = 'tweet' AND source LIKE 'tweet:%'
			  AND NOT EXISTS (SELECT 1 FROM tweets t WHERE t.tweet_id = substr(extra_vecs.source, 7))`,
			func(st *sqlite.Stmt) error {
				orphanedExtraVecs = st.ColumnInt64(0)
				return nil
			})
	}

	handlesTotal := len(tweetHandles) + len(articleHandles) + len(authorHandles) + len(chunkMetaHandles)
	// --- Pass K: Sync videos.transcript_status='complete' where a complete transcript already exists,
	// and normalize literal string 'null' in tweets.reply_to_tweet_id to SQL NULL ---
	var pendingVideosWithTranscript, literalNullReplies int64
	_ = db.Query(`SELECT COUNT(*) FROM videos v
		WHERE COALESCE(v.transcript_status,'') = 'pending'
		  AND EXISTS (SELECT 1 FROM transcripts tr WHERE tr.video_id = v.video_id AND tr.content_state = 'complete')`,
		func(st *sqlite.Stmt) error {
			pendingVideosWithTranscript = st.ColumnInt64(0)
			return nil
		})
	_ = db.Query(`SELECT COUNT(*) FROM tweets WHERE lower(trim(COALESCE(reply_to_tweet_id,''))) = 'null' OR lower(trim(COALESCE(quote_tweet_id,''))) = 'null'`,
		func(st *sqlite.Stmt) error {
			literalNullReplies = st.ColumnInt64(0)
			return nil
		})

	// --- Pass L (Wave 66+67): Auto-age stale (>72h or NULL-timestamp) unresolved errors with stale=1, backfill NULL facet, clean literal 'null' runs.errors ---
	var staleErrorsAged, nullFacetsFixed, literalNullRunErrors int64
	staleCutoffISO := time.Now().UTC().Add(-72 * time.Hour).Format(time.RFC3339)
	_ = db.Query(`SELECT COUNT(*) FROM errors WHERE resolved=0 AND ((COALESCE(last_seen_at,'') = '' AND COALESCE(first_seen_at,'') = '') OR (COALESCE(last_seen_at,'') != '' AND last_seen_at < ?))`,
		func(st *sqlite.Stmt) error { staleErrorsAged = st.ColumnInt64(0); return nil }, staleCutoffISO)
	_ = db.Query(`SELECT COUNT(*) FROM errors WHERE facet IS NULL`,
		func(st *sqlite.Stmt) error { nullFacetsFixed = st.ColumnInt64(0); return nil })
	_ = db.Query(`SELECT COUNT(*) FROM runs WHERE lower(trim(COALESCE(errors,''))) = 'null'`,
		func(st *sqlite.Stmt) error { literalNullRunErrors = st.ColumnInt64(0); return nil })

	// --- Pass M (Wave 67): Heal legacy YouTube extra_vecs date_ts/author_id + missing youtube_channels.author_id & authors rows ---
	var legacyYTExtraVecs, ytMissingAuthorID, ytMissingAuthorRows int64
	if hasExtraVecsTbl > 0 {
		_ = db.Query(`SELECT COUNT(*) FROM extra_vecs WHERE kind='youtube' AND (COALESCE(date_ts,0) < 1000000000 OR COALESCE(author_id,'') NOT LIKE 'youtube:%')`,
			func(st *sqlite.Stmt) error { legacyYTExtraVecs = st.ColumnInt64(0); return nil })
	}
	_ = db.Query(`SELECT COUNT(*) FROM youtube_channels WHERE COALESCE(enabled,0)=1 AND COALESCE(author_id,'') = ''`,
		func(st *sqlite.Stmt) error { ytMissingAuthorID = st.ColumnInt64(0); return nil })
	_ = db.Query(`SELECT COUNT(*) FROM youtube_channels y WHERE COALESCE(y.enabled,0)=1 AND NOT EXISTS (SELECT 1 FROM authors a WHERE a.author_id = COALESCE(NULLIF(y.author_id,''), 'youtube:'||y.channel_id))`,
		func(st *sqlite.Stmt) error { ytMissingAuthorRows = st.ColumnInt64(0); return nil })
	var strayNonWLTweetIDs []string
	var orphanVideoIDs []string
	var orphanYTChunkGIDs []int64
	var orphanYTFTSRowIDs []int64
	var orphanYTExtraVecSources []string
	var staleChunkAuthorIDs int
	var ytChanCnt int
	_ = db.Query(`SELECT COUNT(*) FROM youtube_channels`, func(st *sqlite.Stmt) error { ytChanCnt = int(st.ColumnInt64(0)); return nil })
	enabledVideoIDs := make(map[string]bool)
	if ytChanCnt > 0 {
		_ = db.Query(`SELECT video_id FROM videos WHERE COALESCE(channel_id,'') != '' AND channel_id NOT IN (SELECT channel_id FROM youtube_channels)`,
			func(st *sqlite.Stmt) error {
				orphanVideoIDs = append(orphanVideoIDs, st.ColumnText(0))
				return nil
			})
		_ = db.Query(`SELECT v.video_id FROM videos v
			JOIN youtube_channels y ON y.channel_id = v.channel_id
			WHERE COALESCE(y.enabled,0) = 1`, func(st *sqlite.Stmt) error {
			if vid := strings.TrimSpace(st.ColumnText(0)); vid != "" {
				enabledVideoIDs[vid] = true
			}
			return nil
		})
		if hasChunkMetaTbl > 0 {
			_ = db.Query(`SELECT gid, COALESCE(source,'') FROM chunk_meta
				WHERE kind = 'youtube' OR source LIKE 'youtube:%' OR source LIKE 'ai|youtube:%' OR source LIKE 'yt:%' OR source LIKE 'ai|yt:%'`,
				func(st *sqlite.Stmt) error {
					if vid, ok := extractYTVideoIDFromKey(st.ColumnText(1)); ok && !enabledVideoIDs[vid] {
						orphanYTChunkGIDs = append(orphanYTChunkGIDs, st.ColumnInt64(0))
					}
					return nil
				})
		}
		_ = db.Query(`SELECT rowid, COALESCE(ext_id,'') FROM fts WHERE kind = 'youtube'`,
			func(st *sqlite.Stmt) error {
				extID := strings.TrimSpace(st.ColumnText(1))
				vid, ok := extractYTVideoIDFromKey(extID)
				if !ok && extID != "" {
					vid = strings.SplitN(extID, ":", 2)[0]
					ok = vid != ""
				}
				if ok && !enabledVideoIDs[vid] {
					orphanYTFTSRowIDs = append(orphanYTFTSRowIDs, st.ColumnInt64(0))
				}
				return nil
			})
		if hasExtraVecsTbl > 0 {
			_ = db.Query(`SELECT COALESCE(source,'') FROM extra_vecs WHERE kind = 'youtube'`,
				func(st *sqlite.Stmt) error {
					src := st.ColumnText(0)
					if vid, ok := extractYTVideoIDFromKey(src); ok && !enabledVideoIDs[vid] {
						orphanYTExtraVecSources = append(orphanYTExtraVecSources, src)
					}
					return nil
				})
		}
	}
	staleChunkDateTS := 0
	if hasChunkMetaTbl > 0 {
		_ = db.Query(`SELECT COUNT(*) FROM chunk_meta cm JOIN tweets t ON cm.source = 'tweet:'||t.tweet_id WHERE COALESCE(t.author_id,'') != '' AND COALESCE(cm.author_id,'') != t.author_id`,
			func(st *sqlite.Stmt) error { staleChunkAuthorIDs = int(st.ColumnInt64(0)); return nil })
		_ = db.Query(`SELECT COUNT(*) FROM chunk_meta cm JOIN tweets t ON ((cm.source LIKE 'tweet:%' AND cm.source = 'tweet:'||t.tweet_id) OR (cm.source LIKE 'ai|tweet:%' AND t.tweet_id = (CASE WHEN instr(substr(cm.source, 10), ':') > 0 AND (instr(substr(cm.source, 10), '|') = 0 OR instr(substr(cm.source, 10), ':') < instr(substr(cm.source, 10), '|')) THEN substr(substr(cm.source, 10), 1, instr(substr(cm.source, 10), ':') - 1) WHEN instr(substr(cm.source, 10), '|') > 0 THEN substr(substr(cm.source, 10), 1, instr(substr(cm.source, 10), '|') - 1) ELSE substr(cm.source, 10) END))) WHERE (cm.date_ts IS NULL OR cm.date_ts <= 0) AND COALESCE(t.posted_ts, 0) > 0`,
			func(st *sqlite.Stmt) error { staleChunkDateTS = int(st.ColumnInt64(0)); return nil })
	}
	var wlCount int64
	_ = db.Query(`SELECT COUNT(*) FROM watchlist`, func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	var hasIsBookmarkedCol bool
	_ = db.Query(`PRAGMA table_info(tweets)`, func(st *sqlite.Stmt) error {
		if st.ColumnText(1) == "is_bookmarked" {
			hasIsBookmarkedCol = true
		}
		return nil
	})
	if wlCount > 0 {
		// Wave 69 P0-1 + Wave 72 D-128: Transitive quote/reply preservation + historical expert & bookmark retention.
		// Never delete watchlist tweets, bookmarked tweets (is_bookmarked=1), already-classified historical
		// expert tweets (ai_class != ''), or any tweet transitively reachable via quote_tweet_id or reply_to_tweet_id.
		bookmarkClause := ""
		if hasIsBookmarkedCol {
			bookmarkClause = " OR COALESCE(is_bookmarked, 0) = 1"
		}
		_ = db.Query(`WITH RECURSIVE kept(tid) AS (
			SELECT tweet_id FROM tweets
			WHERE lower(ltrim(COALESCE(author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)
			   OR COALESCE(ai_class,'') != ''`+bookmarkClause+`
			UNION
			SELECT p.tweet_id
			FROM kept k
			JOIN tweets t ON t.tweet_id = k.tid
			JOIN tweets p ON (lower(trim(COALESCE(t.quote_tweet_id,''))) NOT IN ('', 'null') AND p.tweet_id = t.quote_tweet_id)
			              OR (lower(trim(COALESCE(t.reply_to_tweet_id,''))) NOT IN ('', 'null') AND p.tweet_id = t.reply_to_tweet_id)
		)
		SELECT t.tweet_id FROM tweets t
		WHERE t.tweet_id NOT IN (SELECT tid FROM kept)`, func(st *sqlite.Stmt) error {
			strayNonWLTweetIDs = append(strayNonWLTweetIDs, st.ColumnText(0))
			return nil
		})
	}

	// --- Pass N (Wave 69): Scrub mock fallback summaries, heal youtube:* tweet author_ids, reset stuck LIVE_STREAM_OFFLINE ---
	var mockTweetSummaries, mockMediaSummaries int64
	_ = db.Query(`SELECT COUNT(*) FROM tweets WHERE lower(trim(COALESCE(ai_summary,''))) LIKE 'mock fallback%'`,
		func(st *sqlite.Stmt) error { mockTweetSummaries = st.ColumnInt64(0); return nil })
	_ = db.Query(`SELECT COUNT(*) FROM tweet_media WHERE lower(trim(COALESCE(vision_summary,''))) LIKE 'mock fallback%'`,
		func(st *sqlite.Stmt) error { mockMediaSummaries = st.ColumnInt64(0); return nil })
	mockSummariesScrubbed := mockTweetSummaries + mockMediaSummaries

	type ytAuthorTweet struct {
		tweetID      string
		authorHandle string
		authorName   string
	}
	var ytAuthorTweets []ytAuthorTweet
	_ = db.Query(`SELECT tweet_id, COALESCE(author_handle,''), COALESCE(author_name,'') FROM tweets
		WHERE COALESCE(author_id,'') LIKE 'youtube:%' AND trim(COALESCE(author_handle,'')) != ''`,
		func(st *sqlite.Stmt) error {
			ytAuthorTweets = append(ytAuthorTweets, ytAuthorTweet{
				tweetID:      st.ColumnText(0),
				authorHandle: st.ColumnText(1),
				authorName:   st.ColumnText(2),
			})
			return nil
		})

	var hasVideosRetryAfter bool
	_ = db.Query(`PRAGMA table_info(videos)`, func(st *sqlite.Stmt) error {
		if st.ColumnText(1) == "retry_after" {
			hasVideosRetryAfter = true
		}
		return nil
	})
	var stuckLiveVideos int64
	if ytChanCnt > 0 && hasVideosRetryAfter {
		_ = db.Query(`SELECT COUNT(*) FROM videos v
			JOIN youtube_channels y ON y.channel_id = v.channel_id
			WHERE COALESCE(y.enabled,0) = 1
			  AND COALESCE(v.transcript_status,'') != 'complete'
			  AND (lower(COALESCE(v.transcript_error,'')) LIKE '%live_stream_offline%'
			    OR lower(COALESCE(v.transcript_error,'')) LIKE '%will begin in%'
			    OR lower(COALESCE(v.transcript_error,'')) LIKE '%premieres in%')
			  AND (COALESCE(v.retry_attempts,0) > 0 OR COALESCE(v.retry_after,'') = '')`,
			func(st *sqlite.Stmt) error { stuckLiveVideos = st.ColumnInt64(0); return nil })
	}

	// --- Pass O (Wave 70 + Wave 72 Area A P1-1): Reap stale zombie 'running' runs ---
	// Reaps general running runs > 20m AND x/scheduled running runs > 5m with saved == 0.
	var hasRunsStatus, hasRunsStartedAt, hasRunsFinishedAt, hasRunsSource, hasRunsTrigger, hasRunsCounts bool
	_ = db.Query(`PRAGMA table_info(runs)`, func(st *sqlite.Stmt) error {
		switch st.ColumnText(1) {
		case "status":
			hasRunsStatus = true
		case "started_at":
			hasRunsStartedAt = true
		case "finished_at":
			hasRunsFinishedAt = true
		case "source":
			hasRunsSource = true
		case "trigger":
			hasRunsTrigger = true
		case "counts":
			hasRunsCounts = true
		}
		return nil
	})
	staleRunCutoff := time.Now().UTC().Add(-20 * time.Minute).Format(time.RFC3339)
	staleXSchedCutoff := time.Now().UTC().Add(-5 * time.Minute).Format(time.RFC3339)
	var staleRunningReaped int64
	var staleXSchedRunIDs []string
	if hasRunsStatus && hasRunsStartedAt {
		_ = db.Query(`SELECT COUNT(*) FROM runs WHERE status = 'running' AND COALESCE(started_at,'') != '' AND started_at < ?`,
			func(st *sqlite.Stmt) error { staleRunningReaped = st.ColumnInt64(0); return nil }, staleRunCutoff)
		if hasRunsSource && hasRunsTrigger {
			countsExpr := "''"
			if hasRunsCounts {
				countsExpr = "COALESCE(counts,'')"
			}
			_ = db.Query(`SELECT run_id, `+countsExpr+` FROM runs
				WHERE status = 'running' AND source = 'x' AND trigger = 'scheduled'
				  AND COALESCE(started_at,'') != '' AND started_at < ? AND started_at >= ?`,
				func(st *sqlite.Stmt) error {
					rid := st.ColumnText(0)
					rawCounts := strings.TrimSpace(st.ColumnText(1))
					savedVal := 0
					if rawCounts != "" {
						var cm map[string]any
						if json.Unmarshal([]byte(rawCounts), &cm) == nil {
							if v, ok := cm["saved"].(float64); ok {
								savedVal = int(v)
							}
						}
					}
					if savedVal == 0 {
						staleXSchedRunIDs = append(staleXSchedRunIDs, rid)
					}
					return nil
				}, staleXSchedCutoff, staleRunCutoff)
		}
	}

	// --- Pass P (Wave 72 Area B/I P2-7): Clear stale non-NULL error on processed tweet_media with vision_summary ---
	var staleMediaErrorsCleared int64
	_ = db.Query(`SELECT COUNT(*) FROM tweet_media
		WHERE COALESCE(processed_at,'') != ''
		  AND trim(COALESCE(vision_summary,'')) != ''
		  AND COALESCE(error,'') != ''`,
		func(st *sqlite.Stmt) error { staleMediaErrorsCleared = st.ColumnInt64(0); return nil })

	// --- Pass Q (Wave 72 Area E P1-2): Reclassify stale ai_class IS NULL rejection-rationale tweets ---
	var rejectionRationaleIDs []string
	_ = db.Query(`SELECT tweet_id, COALESCE(ai_summary,'') FROM tweets
		WHERE (ai_class IS NULL OR trim(ai_class) = '')
		  AND trim(COALESCE(ai_summary,'')) != ''`,
		func(st *sqlite.Stmt) error {
			if isRejectionRationaleSummary(st.ColumnText(1)) {
				rejectionRationaleIDs = append(rejectionRationaleIDs, st.ColumnText(0))
			}
			return nil
		})

	// --- Pass R (Wave 77 Area I P2-6): Normalize stale vision errors on ad/story tweet_media rows ---
	var adStoryMediaErrorsNormalized int64
	_ = db.Query(`SELECT COUNT(*) FROM tweet_media m
		JOIN tweets t ON t.tweet_id = m.tweet_id
		WHERE COALESCE(t.ai_class,'') IN ('ad','story')`+bmExclude+`
		  AND COALESCE(m.error,'') NOT IN ('', 'skipped_blank_frame', 'skipped_policy_class')`,
		func(st *sqlite.Stmt) error {
			adStoryMediaErrorsNormalized = st.ColumnInt64(0)
			return nil
		})

	// Pass T (Wave 96): count poisoned 'No text content%' AI summaries on tweets with real text or Vision.
	var poisonedEmptyAIReset int64
	_ = db.Query(`SELECT COUNT(*) FROM tweets
		WHERE COALESCE(ai_summary,'') LIKE 'No text content%'
		  AND (length(trim(coalesce(clean_text,''))) > 0
		    OR length(trim(coalesce(raw_text,''))) > 0
		    OR tweet_id IN (SELECT tweet_id FROM tweet_media WHERE length(trim(coalesce(vision_summary,''))) > 0))`,
		func(st *sqlite.Stmt) error { poisonedEmptyAIReset = st.ColumnInt64(0); return nil })
	// Pass U (Wave 96): count completely empty tweets marked content_state='complete'.
	var emptyCompleteDowngraded int64
	_ = db.Query(`SELECT COUNT(*) FROM tweets
		WHERE content_state='complete'
		  AND length(trim(coalesce(clean_text,''))) = 0
		  AND length(trim(coalesce(raw_text,''))) = 0`,
		func(st *sqlite.Stmt) error { emptyCompleteDowngraded = st.ColumnInt64(0); return nil })
	// Pass V (Wave 96): count duplicate FTS5 rows sharing (kind, ext_id).
	var ftsDupesRemoved int64
	_ = db.Query(`SELECT COUNT(*) - COUNT(DISTINCT kind || ':' || ext_id) FROM fts`,
		func(st *sqlite.Stmt) error { ftsDupesRemoved = st.ColumnInt64(0); return nil })
	if ftsDupesRemoved < 0 {
		ftsDupesRemoved = 0
	}
	totalChanges := len(stubIDs) + len(entityUpdates) + handlesTotal + int(orphanedMedia) +
		len(missingFTSTweets) + len(visionResyncIDs) + len(bareYouTubeFTS) +
		len(transcriptEntityUpdates) + int(adStoryMediaSkipped) +
		int(orphanedChunks) + int(orphanedExtraVecs) +
		int(pendingVideosWithTranscript) + int(literalNullReplies) +
		int(staleErrorsAged) + int(nullFacetsFixed) + int(literalNullRunErrors) +
		int(legacyYTExtraVecs) + int(ytMissingAuthorID) + int(ytMissingAuthorRows) +
		len(strayNonWLTweetIDs) +
		len(orphanVideoIDs) + len(orphanYTChunkGIDs) + len(orphanYTFTSRowIDs) + len(orphanYTExtraVecSources) +
		staleChunkAuthorIDs + staleChunkDateTS +
		int(mockSummariesScrubbed) + len(ytAuthorTweets) + int(stuckLiveVideos) +
		int(staleRunningReaped) + len(staleXSchedRunIDs) +
		int(staleMediaErrorsCleared) + len(rejectionRationaleIDs) + int(adStoryMediaErrorsNormalized) +
		int(bookmarkedMediaUnskipped) +
		int(poisonedEmptyAIReset + emptyCompleteDowngraded + ftsDupesRemoved)
	ftsAuthorResynced := 0

	if !dryRun && totalChanges > 0 {
		if err := db.Exec("BEGIN IMMEDIATE"); err != nil {
			return nil, fmt.Errorf("reconcile-db begin: %w", err)
		}
		committed := false
		defer func() {
			if !committed {
				_ = db.Exec("ROLLBACK")
			}
		}()

		// Apply Pass A: downgrade truncated stubs to 'partial'.
		for _, tid := range stubIDs {
			if _, err := db.ExecArgs(`UPDATE tweets SET content_state = 'partial' WHERE tweet_id = ?`, tid); err != nil {
				return nil, fmt.Errorf("reconcile-db downgrade stub %s: %w", tid, err)
			}
		}

		// Apply Pass B: unescape legacy HTML entities + rewrite FTS body preserving TweetMediaFTSText.
		for _, u := range entityUpdates {
			if _, err := db.ExecArgs(`UPDATE tweets SET clean_text = ?, raw_text = ? WHERE tweet_id = ?`,
				u.cleanText, u.rawText, u.tweetID); err != nil {
				return nil, fmt.Errorf("reconcile-db unescape %s: %w", u.tweetID, err)
			}
			var rids []int64
			_ = db.Query(`SELECT rowid FROM fts WHERE kind = 'tweet' AND ext_id = ?`, func(st *sqlite.Stmt) error {
				rids = append(rids, st.ColumnInt64(0))
				return nil
			}, u.tweetID)
			for _, rid := range rids {
				_, _ = db.ExecArgs(`DELETE FROM fts WHERE rowid = ?`, rid)
			}
			if len(rids) > 0 || u.cleanText != "" {
				ftsAuthor := u.authorHandle
				if norm, ok := modifiedFTSAuthors[ftsAuthorKey{kind: "tweet", extID: u.tweetID}]; ok {
					ftsAuthor = norm
				}
				ftsBody := u.cleanText + TweetMediaFTSText(db, u.tweetID)
				_, _ = db.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)`,
					u.tweetID, ftsAuthor, ftsBody)
			}
		}

		// Apply Pass C: normalize safe X handles across tables + re-sync fts.author.
		for _, h := range tweetHandles {
			if _, err := db.ExecArgs(`UPDATE tweets SET author_handle = ? WHERE tweet_id = ?`, h.handle, h.id); err != nil {
				return nil, fmt.Errorf("reconcile-db normalize tweet handle %s: %w", h.id, err)
			}
		}
		for _, h := range articleHandles {
			if _, err := db.ExecArgs(`UPDATE articles SET author_handle = ? WHERE article_id = ?`, h.handle, h.id); err != nil {
				return nil, fmt.Errorf("reconcile-db normalize article handle %s: %w", h.id, err)
			}
		}
		for _, h := range authorHandles {
			if _, err := db.ExecArgs(`UPDATE authors SET handle = ? WHERE author_id = ?`, h.handle, h.id); err != nil {
				return nil, fmt.Errorf("reconcile-db normalize author handle %s: %w", h.id, err)
			}
		}
		for _, h := range chunkMetaHandles {
			if _, err := db.ExecArgs(`UPDATE chunk_meta SET author = ? WHERE gid = ?`, h.handle, h.gid); err != nil {
				return nil, fmt.Errorf("reconcile-db normalize chunk_meta author %d: %w", h.gid, err)
			}
		}
		for k, normAuthor := range modifiedFTSAuthors {
			type ftsRow struct {
				rowid int64
				title string
				body  string
			}
			var rows []ftsRow
			_ = db.Query(`SELECT rowid, COALESCE(title,''), COALESCE(body,'') FROM fts WHERE kind = ? AND ext_id = ?`,
				func(st *sqlite.Stmt) error {
					rows = append(rows, ftsRow{
						rowid: st.ColumnInt64(0),
						title: st.ColumnText(1),
						body:  st.ColumnText(2),
					})
					return nil
				}, k.kind, k.extID)
			for _, r := range rows {
				_, _ = db.ExecArgs(`DELETE FROM fts WHERE rowid = ?`, r.rowid)
				_, _ = db.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES (?, ?, ?, ?, ?)`,
					k.kind, k.extID, r.title, normAuthor, r.body)
				ftsAuthorResynced++
			}
		}

		// Apply Pass D: delete orphaned tweet_media rows.
		if orphanedMedia > 0 {
			if _, err := db.ExecArgs(`DELETE FROM tweet_media
				WHERE NOT EXISTS (SELECT 1 FROM tweets t WHERE t.tweet_id = tweet_media.tweet_id)`); err != nil {
				return nil, fmt.Errorf("reconcile-db delete orphaned media: %w", err)
			}
			_, _ = db.ExecArgs(`DELETE FROM tweet_media_fts
				WHERE NOT EXISTS (SELECT 1 FROM tweets t WHERE t.tweet_id = tweet_media_fts.tweet_id)`)
		}

		// Apply Pass E: backfill missing main fts rows for complete tweets.
		for _, mt := range missingFTSTweets {
			ftsAuthor := mt.authorHandle
			if norm, ok := modifiedFTSAuthors[ftsAuthorKey{kind: "tweet", extID: mt.tweetID}]; ok {
				ftsAuthor = norm
			}
			ftsBody := mt.text + TweetMediaFTSText(db, mt.tweetID)
			if _, err := db.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)`,
				mt.tweetID, ftsAuthor, ftsBody); err != nil {
				return nil, fmt.Errorf("reconcile-db backfill fts tweet %s: %w", mt.tweetID, err)
			}
		}

		// Apply Pass F: re-sync fts rows for tweets with vision_summary missing '[Image Content]'.
		for _, tid := range visionResyncIDs {
			ReindexTweetFTSWithMedia(db, tid)
		}

		// Apply Pass G: normalize bare YouTube fts ext_id keys to canonical youtube:<vid>:<lang>:<True|False>.
		for _, yt := range bareYouTubeFTS {
			if _, err := db.ExecArgs(`DELETE FROM fts WHERE rowid = ?`, yt.rowid); err != nil {
				return nil, fmt.Errorf("reconcile-db delete bare youtube fts %d: %w", yt.rowid, err)
			}
			var canonExists int64
			_ = db.Query(`SELECT 1 FROM fts WHERE kind = 'youtube' AND ext_id = ? LIMIT 1`,
				func(st *sqlite.Stmt) error {
					canonExists = 1
					return nil
				}, yt.canonExt)
			if canonExists == 0 {
				body := unescapeHTMLEntitiesFully(yt.body)
				if _, err := db.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('youtube', ?, ?, ?, ?)`,
					yt.canonExt, yt.title, yt.author, body); err != nil {
					return nil, fmt.Errorf("reconcile-db insert canonical youtube fts %s: %w", yt.canonExt, err)
				}
			}
		}

		// Apply Pass H: unescape HTML entities in transcripts.text + chunk_spans + matching YouTube fts rows.
		for _, tu := range transcriptEntityUpdates {
			if tu.textDirty && tu.spanDirty {
				if _, err := db.ExecArgs(`UPDATE transcripts SET text = ?, chunk_spans = ? WHERE video_id = ? AND language = ? AND is_generated = ?`,
					tu.newText, tu.newSpans, tu.videoID, tu.language, tu.isGen); err != nil {
					return nil, fmt.Errorf("reconcile-db unescape transcript %s: %w", tu.videoID, err)
				}
			} else if tu.textDirty {
				if _, err := db.ExecArgs(`UPDATE transcripts SET text = ? WHERE video_id = ? AND language = ? AND is_generated = ?`,
					tu.newText, tu.videoID, tu.language, tu.isGen); err != nil {
					return nil, fmt.Errorf("reconcile-db unescape transcript %s: %w", tu.videoID, err)
				}
			} else if tu.spanDirty {
				if _, err := db.ExecArgs(`UPDATE transcripts SET chunk_spans = ? WHERE video_id = ? AND language = ? AND is_generated = ?`,
					tu.newSpans, tu.videoID, tu.language, tu.isGen); err != nil {
					return nil, fmt.Errorf("reconcile-db unescape transcript spans %s: %w", tu.videoID, err)
				}
			}
			canonKey := fmt.Sprintf("youtube:%s:%s:%s", tu.videoID, tu.language, ensureBinary(tu.isGen != 0))
			type ytFTSRow struct {
				rowid  int64
				extID  string
				title  string
				author string
				body   string
			}
			var ytRows []ytFTSRow
			_ = db.Query(`SELECT rowid, ext_id, COALESCE(title,''), COALESCE(author,''), COALESCE(body,'')
				FROM fts WHERE kind = 'youtube' AND (ext_id = ? OR ext_id = ?)`,
				func(st *sqlite.Stmt) error {
					ytRows = append(ytRows, ytFTSRow{
						rowid:  st.ColumnInt64(0),
						extID:  st.ColumnText(1),
						title:  st.ColumnText(2),
						author: st.ColumnText(3),
						body:   st.ColumnText(4),
					})
					return nil
				}, canonKey, tu.videoID)
			for _, r := range ytRows {
				newBody := unescapeHTMLEntitiesFully(r.body)
				if newBody != r.body {
					_, _ = db.ExecArgs(`DELETE FROM fts WHERE rowid = ?`, r.rowid)
					_, _ = db.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('youtube', ?, ?, ?, ?)`,
						r.extID, r.title, r.author, newBody)
				}
			}
		}

		// Apply Pass I: mark excluded ad/story pending tweet_media rows cleanly.
		if adStoryMediaSkipped > 0 {
			nowISO := time.Now().UTC().Format(time.RFC3339)
			if _, err := db.ExecArgs(`UPDATE tweet_media
				SET processed_at = ?, error = 'skipped_policy_class'
				WHERE COALESCE(processed_at,'') = ''
				  AND COALESCE(error,'') = ''
				  AND tweet_id IN (SELECT tweet_id FROM tweets WHERE COALESCE(ai_class,'') IN ('ad','story')`+bmExcludeNoAlias+`)`,
				nowISO); err != nil {
				return nil, fmt.Errorf("reconcile-db mark ad/story media skipped: %w", err)
			}
		}

		// Apply Pass J: delete orphaned tweet/ai|tweet/article vectors from chunk_meta and extra_vecs.
		if orphanedChunks > 0 {
			if _, err := db.ExecArgs(`DELETE FROM chunk_meta
				WHERE (kind = 'tweet' AND source LIKE 'tweet:%'
				       AND NOT EXISTS (SELECT 1 FROM tweets t WHERE t.tweet_id = substr(chunk_meta.source, 7)))
				   OR (source LIKE 'ai|tweet:%'
				       AND NOT EXISTS (SELECT 1 FROM tweets t WHERE t.tweet_id = (CASE WHEN instr(substr(chunk_meta.source, 10), ':') > 0 AND (instr(substr(chunk_meta.source, 10), '|') = 0 OR instr(substr(chunk_meta.source, 10), ':') < instr(substr(chunk_meta.source, 10), '|')) THEN substr(substr(chunk_meta.source, 10), 1, instr(substr(chunk_meta.source, 10), ':') - 1) WHEN instr(substr(chunk_meta.source, 10), '|') > 0 THEN substr(substr(chunk_meta.source, 10), 1, instr(substr(chunk_meta.source, 10), '|') - 1) ELSE substr(chunk_meta.source, 10) END)))
				   OR (kind = 'article' AND source LIKE 'article:%'
				       AND NOT EXISTS (SELECT 1 FROM articles a WHERE a.article_id = substr(chunk_meta.source, 9)))
				   OR (source LIKE 'ai|article:%'
				       AND NOT EXISTS (SELECT 1 FROM articles a WHERE a.article_id = substr(chunk_meta.source, 12)))`); err != nil {
				return nil, fmt.Errorf("reconcile-db delete orphaned chunk_meta: %w", err)
			}
		}
		if orphanedExtraVecs > 0 {
			if _, err := db.ExecArgs(`DELETE FROM extra_vecs
				WHERE kind = 'tweet' AND source LIKE 'tweet:%'
				  AND NOT EXISTS (SELECT 1 FROM tweets t WHERE t.tweet_id = substr(extra_vecs.source, 7))`); err != nil {
				return nil, fmt.Errorf("reconcile-db delete orphaned extra_vecs: %w", err)
			}
		}

		// Apply Pass K: sync videos.transcript_status + normalize literal 'null' reply_to_tweet_id.
		if pendingVideosWithTranscript > 0 {
			if _, err := db.ExecArgs(`UPDATE videos SET transcript_status = 'complete'
				WHERE COALESCE(transcript_status,'') = 'pending'
				  AND EXISTS (SELECT 1 FROM transcripts tr WHERE tr.video_id = videos.video_id AND tr.content_state = 'complete')`); err != nil {
				return nil, fmt.Errorf("reconcile-db sync videos transcript_status: %w", err)
			}
		}
		if literalNullReplies > 0 {
			if _, err := db.ExecArgs(`UPDATE tweets SET reply_to_tweet_id = NULL
				WHERE lower(trim(COALESCE(reply_to_tweet_id,''))) = 'null'`); err != nil {
				return nil, fmt.Errorf("reconcile-db normalize literal null reply_to_tweet_id: %w", err)
			}
			if _, err := db.ExecArgs(`UPDATE tweets SET quote_tweet_id = NULL
				WHERE lower(trim(COALESCE(quote_tweet_id,''))) = 'null'`); err != nil {
				return nil, fmt.Errorf("reconcile-db normalize literal null quote_tweet_id: %w", err)
			}
		}
		// Apply Pass L: auto-age stale (>72h or NULL-timestamp) unresolved errors with stale=1, backfill NULL facet, clean literal 'null' runs.errors.
		if staleErrorsAged > 0 {
			if _, err := db.ExecArgs(`UPDATE errors SET stale = 1, resolved = 1
				WHERE resolved = 0 AND ((COALESCE(last_seen_at,'') = '' AND COALESCE(first_seen_at,'') = '') OR (COALESCE(last_seen_at,'') != '' AND last_seen_at < ?))`, staleCutoffISO); err != nil {
				return nil, fmt.Errorf("reconcile-db auto-age stale errors: %w", err)
			}
		}
		if nullFacetsFixed > 0 {
			if _, err := db.ExecArgs(`UPDATE errors SET facet = CASE
				WHEN source = 'system:media' THEN 'media'
				WHEN source = 'system:llm' THEN 'llm'
				WHEN source LIKE 'youtube%' THEN 'youtube'
				WHEN source LIKE 'x%' THEN 'x'
				ELSE 'core' END
				WHERE facet IS NULL`); err != nil {
				return nil, fmt.Errorf("reconcile-db backfill error facets: %w", err)
			}
		}
		if literalNullRunErrors > 0 {
			if _, err := db.ExecArgs(`UPDATE runs SET errors = NULL WHERE lower(trim(COALESCE(errors,''))) = 'null'`); err != nil {
				return nil, fmt.Errorf("reconcile-db normalize literal null runs.errors: %w", err)
			}
		}
		// Apply Pass M (Wave 67): Heal legacy YouTube extra_vecs date_ts/author_id + missing youtube_channels.author_id & authors rows.
		if legacyYTExtraVecs > 0 {
			_, _ = db.ExecArgs(`UPDATE extra_vecs
				SET date_ts = COALESCE((SELECT v.published_ts FROM videos v WHERE v.video_id = substr(extra_vecs.source, 9, 11) AND COALESCE(v.published_ts,0) > 1000000000 LIMIT 1), date_ts),
				    author_id = COALESCE((SELECT 'youtube:'||v.channel_id FROM videos v WHERE v.video_id = substr(extra_vecs.source, 9, 11) AND COALESCE(v.channel_id,'') != '' LIMIT 1), author_id)
				WHERE kind='youtube' AND (COALESCE(date_ts,0) < 1000000000 OR COALESCE(author_id,'') NOT LIKE 'youtube:%')`)
		}
		if ytMissingAuthorID > 0 {
			_, _ = db.ExecArgs(`UPDATE youtube_channels SET author_id = 'youtube:'||channel_id WHERE COALESCE(enabled,0)=1 AND COALESCE(author_id,'') = ''`)
		}
		if ytMissingAuthorRows > 0 {
			nowISO := time.Now().UTC().Format(time.RFC3339)
			_, _ = db.ExecArgs(`INSERT OR IGNORE INTO authors(author_id, platform, handle, name, aliases, first_seen_at, last_seen_at)
				SELECT COALESCE(NULLIF(author_id,''), 'youtube:'||channel_id), 'youtube', COALESCE(handle,''), COALESCE(NULLIF(name,''), handle, channel_id), '[]', ?, ?
				FROM youtube_channels WHERE COALESCE(enabled,0)=1`, nowISO, nowISO)
		}
		if len(strayNonWLTweetIDs) > 0 {
			for _, tid := range strayNonWLTweetIDs {
				_, _ = db.ExecArgs(`DELETE FROM tweets WHERE tweet_id = ?`, tid)
				_, _ = db.ExecArgs(`DELETE FROM fts WHERE kind = 'tweet' AND ext_id = ?`, tid)
				_, _ = db.ExecArgs(`DELETE FROM tweet_media WHERE tweet_id = ?`, tid)
				_, _ = db.ExecArgs(`DELETE FROM tweet_media_fts WHERE tweet_id = ?`, tid)
				if hasChunkMetaTbl > 0 {
					_, _ = db.ExecArgs(`DELETE FROM chunk_meta WHERE source = ? OR source = ?`, "tweet:"+tid, "ai|tweet:"+tid)
				}
				if hasExtraVecsTbl > 0 {
					_, _ = db.ExecArgs(`DELETE FROM extra_vecs WHERE kind = 'tweet' AND source = ?`, "tweet:"+tid)
				}
			}
		}

		if len(orphanVideoIDs) > 0 {
			for _, vid := range orphanVideoIDs {
				_, _ = db.ExecArgs(`DELETE FROM videos WHERE video_id = ?`, vid)
				_, _ = db.ExecArgs(`DELETE FROM transcripts WHERE video_id = ?`, vid)
				_, _ = db.ExecArgs(`DELETE FROM transcript_spans WHERE video_id = ?`, vid)
				_, _ = db.ExecArgs(`DELETE FROM fts WHERE kind = 'youtube' AND (ext_id = ? OR ext_id LIKE ? OR ext_id LIKE ?)`, vid, vid+":%", "youtube:"+vid+":%")
				if hasChunkMetaTbl > 0 {
					_, _ = db.ExecArgs(`DELETE FROM chunk_meta WHERE source LIKE ? OR source LIKE ? OR source LIKE ?`, "youtube:"+vid+":%", "ai|youtube:"+vid+":%", "yt:"+vid+"%")
				}
				if hasExtraVecsTbl > 0 {
					_, _ = db.ExecArgs(`DELETE FROM extra_vecs WHERE kind = 'youtube' AND (source LIKE ? OR source LIKE ?)`, "youtube:"+vid+":%", "yt:"+vid+"%")
				}
			}
		}
		if len(orphanYTChunkGIDs) > 0 && hasChunkMetaTbl > 0 {
			for _, gid := range orphanYTChunkGIDs {
				_, _ = db.ExecArgs(`DELETE FROM chunk_meta WHERE gid = ?`, gid)
			}
		}
		if len(orphanYTFTSRowIDs) > 0 {
			for _, rid := range orphanYTFTSRowIDs {
				_, _ = db.ExecArgs(`DELETE FROM fts WHERE rowid = ?`, rid)
			}
		}
		if len(orphanYTExtraVecSources) > 0 && hasExtraVecsTbl > 0 {
			for _, src := range orphanYTExtraVecSources {
				_, _ = db.ExecArgs(`DELETE FROM extra_vecs WHERE kind = 'youtube' AND source = ?`, src)
			}
		}
		if mockTweetSummaries > 0 {
			if _, err := db.ExecArgs(`UPDATE tweets SET ai_summary = NULL, ai_done_at = NULL WHERE lower(trim(COALESCE(ai_summary,''))) LIKE 'mock fallback%'`); err != nil {
				return nil, fmt.Errorf("reconcile-db scrub mock tweet summaries: %w", err)
			}
		}
		if mockMediaSummaries > 0 {
			if _, err := db.ExecArgs(`UPDATE tweet_media SET vision_summary = NULL, processed_at = NULL, error = '' WHERE lower(trim(COALESCE(vision_summary,''))) LIKE 'mock fallback%'`); err != nil {
				return nil, fmt.Errorf("reconcile-db scrub mock media summaries: %w", err)
			}
		}
		if len(ytAuthorTweets) > 0 {
			nowISO := time.Now().UTC().Format(time.RFC3339)
			resolvedXAuthor := make(map[string]string)
			for _, yt := range ytAuthorTweets {
				normH := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(yt.authorHandle), "@"))
				if normH == "" {
					continue
				}
				canonAID, ok := resolvedXAuthor[normH]
				if !ok {
					_ = db.Query(`SELECT author_id FROM authors
						WHERE LOWER(LTRIM(handle,'@')) = ?
						  AND COALESCE(platform,'') != 'youtube'
						  AND COALESCE(author_id,'') NOT LIKE 'youtube:%'
						ORDER BY CASE WHEN author_id LIKE 'x:%' OR author_id LIKE 'cloud_%' THEN 1 ELSE 0 END, first_seen_at ASC LIMIT 1`,
						func(st *sqlite.Stmt) error {
							canonAID = st.ColumnText(0)
							return nil
						}, normH)
					if canonAID == "" {
						canonAID = "x:" + normH
						canonH := CanonicalHandle(yt.authorHandle)
						_, _ = db.ExecArgs(`INSERT OR IGNORE INTO authors(author_id, platform, handle, name, aliases, first_seen_at, last_seen_at) VALUES (?, 'x', ?, ?, '[]', ?, ?)`,
							canonAID, canonH, yt.authorName, nowISO, nowISO)
					}
					resolvedXAuthor[normH] = canonAID
				}
				_, _ = db.ExecArgs(`UPDATE tweets SET author_id = ? WHERE tweet_id = ?`, canonAID, yt.tweetID)
				if hasChunkMetaTbl > 0 {
					_, _ = db.ExecArgs(`UPDATE chunk_meta SET author_id = ? WHERE source = ? OR source = ?`, canonAID, "tweet:"+yt.tweetID, "ai|tweet:"+yt.tweetID)
				}
				if hasExtraVecsTbl > 0 {
					_, _ = db.ExecArgs(`UPDATE extra_vecs SET author_id = ? WHERE kind = 'tweet' AND source = ?`, canonAID, "tweet:"+yt.tweetID)
				}
			}
		}
		if stuckLiveVideos > 0 && hasVideosRetryAfter {
			nowISO := time.Now().UTC().Format(time.RFC3339)
			if _, err := db.ExecArgs(`UPDATE videos SET retry_attempts = 0, retry_after = ?
				WHERE video_id IN (
					SELECT v.video_id FROM videos v
					JOIN youtube_channels y ON y.channel_id = v.channel_id
					WHERE COALESCE(y.enabled,0) = 1
					  AND COALESCE(v.transcript_status,'') != 'complete'
					  AND (lower(COALESCE(v.transcript_error,'')) LIKE '%live_stream_offline%'
					    OR lower(COALESCE(v.transcript_error,'')) LIKE '%will begin in%'
					    OR lower(COALESCE(v.transcript_error,'')) LIKE '%premieres in%')
					  AND (COALESCE(v.retry_attempts,0) > 0 OR COALESCE(v.retry_after,'') = '')
				)`, nowISO); err != nil {
				return nil, fmt.Errorf("reconcile-db reset stuck live videos: %w", err)
			}
		}
		if staleChunkAuthorIDs > 0 && hasChunkMetaTbl > 0 {
			_, _ = db.ExecArgs(`UPDATE chunk_meta SET author_id = (SELECT t.author_id FROM tweets t WHERE chunk_meta.source = 'tweet:'||t.tweet_id LIMIT 1) WHERE source LIKE 'tweet:%' AND EXISTS (SELECT 1 FROM tweets t WHERE chunk_meta.source = 'tweet:'||t.tweet_id AND COALESCE(t.author_id,'') != '' AND COALESCE(chunk_meta.author_id,'') != t.author_id)`)
		}
		if staleChunkDateTS > 0 && hasChunkMetaTbl > 0 {
			_, _ = db.ExecArgs(`UPDATE chunk_meta SET date_ts = (SELECT t.posted_ts FROM tweets t WHERE chunk_meta.source = 'tweet:'||t.tweet_id LIMIT 1) WHERE source LIKE 'tweet:%' AND (date_ts IS NULL OR date_ts <= 0) AND EXISTS (SELECT 1 FROM tweets t WHERE chunk_meta.source = 'tweet:'||t.tweet_id AND COALESCE(t.posted_ts, 0) > 0)`)
			_, _ = db.ExecArgs(`UPDATE chunk_meta SET date_ts = (SELECT t.posted_ts FROM tweets t WHERE t.tweet_id = (CASE WHEN instr(substr(chunk_meta.source, 10), ':') > 0 AND (instr(substr(chunk_meta.source, 10), '|') = 0 OR instr(substr(chunk_meta.source, 10), ':') < instr(substr(chunk_meta.source, 10), '|')) THEN substr(substr(chunk_meta.source, 10), 1, instr(substr(chunk_meta.source, 10), ':') - 1) WHEN instr(substr(chunk_meta.source, 10), '|') > 0 THEN substr(substr(chunk_meta.source, 10), 1, instr(substr(chunk_meta.source, 10), '|') - 1) ELSE substr(chunk_meta.source, 10) END) LIMIT 1) WHERE source LIKE 'ai|tweet:%' AND (date_ts IS NULL OR date_ts <= 0) AND EXISTS (SELECT 1 FROM tweets t WHERE t.tweet_id = (CASE WHEN instr(substr(chunk_meta.source, 10), ':') > 0 AND (instr(substr(chunk_meta.source, 10), '|') = 0 OR instr(substr(chunk_meta.source, 10), ':') < instr(substr(chunk_meta.source, 10), '|')) THEN substr(substr(chunk_meta.source, 10), 1, instr(substr(chunk_meta.source, 10), ':') - 1) WHEN instr(substr(chunk_meta.source, 10), '|') > 0 THEN substr(substr(chunk_meta.source, 10), 1, instr(substr(chunk_meta.source, 10), '|') - 1) ELSE substr(chunk_meta.source, 10) END) AND COALESCE(t.posted_ts, 0) > 0)`)
		}
		if staleRunningReaped > 0 && hasRunsStatus && hasRunsStartedAt {
			nowISO := time.Now().UTC().Format(time.RFC3339)
			reapErr := `[{"source":"reconcile","code":"STALE_RUNNING_REAPED","message":"Reaped stale running run older than 20 minutes"}]`
			var rerr error
			if hasRunsFinishedAt {
				_, rerr = db.ExecArgs(`UPDATE runs SET status = 'failed', finished_at = COALESCE(NULLIF(finished_at,''), ?), errors = ? WHERE status = 'running' AND COALESCE(started_at,'') != '' AND started_at < ?`,
					nowISO, reapErr, staleRunCutoff)
			} else {
				_, rerr = db.ExecArgs(`UPDATE runs SET status = 'failed', errors = ? WHERE status = 'running' AND COALESCE(started_at,'') != '' AND started_at < ?`,
					reapErr, staleRunCutoff)
			}
			if rerr != nil {
				return nil, fmt.Errorf("reconcile-db reap stale running runs: %w", rerr)
			}
		}
		if len(staleXSchedRunIDs) > 0 && hasRunsStatus && hasRunsStartedAt {
			nowISO := time.Now().UTC().Format(time.RFC3339)
			reapErr := `[{"source":"reconcile","code":"STALE_X_SCHEDULED_REAPED","message":"Reaped x/scheduled run stuck in running > 5 minutes with saved=0"}]`
			for _, rid := range staleXSchedRunIDs {
				var rerr error
				if hasRunsFinishedAt {
					_, rerr = db.ExecArgs(`UPDATE runs SET status = 'failed', finished_at = COALESCE(NULLIF(finished_at,''), ?), errors = ? WHERE run_id = ?`,
						nowISO, reapErr, rid)
				} else {
					_, rerr = db.ExecArgs(`UPDATE runs SET status = 'failed', errors = ? WHERE run_id = ?`,
						reapErr, rid)
				}
				if rerr != nil {
					return nil, fmt.Errorf("reconcile-db reap stale x/scheduled run %s: %w", rid, rerr)
				}
			}
		}
		if staleMediaErrorsCleared > 0 {
			if _, err := db.ExecArgs(`UPDATE tweet_media SET error = ''
				WHERE COALESCE(processed_at,'') != ''
				  AND trim(COALESCE(vision_summary,'')) != ''
				  AND COALESCE(error,'') != ''`); err != nil {
				return nil, fmt.Errorf("reconcile-db clear stale media errors: %w", err)
			}
		}
		if len(rejectionRationaleIDs) > 0 {
			for _, tid := range rejectionRationaleIDs {
				if _, err := db.ExecArgs(`UPDATE tweets SET ai_class = 'story' WHERE tweet_id = ?`, tid); err != nil {
					return nil, fmt.Errorf("reconcile-db reclassify rejection rationale tweet %s: %w", tid, err)
				}
			}
		}
		if adStoryMediaErrorsNormalized > 0 {
			if _, err := db.ExecArgs(`UPDATE tweet_media
				SET error = 'skipped_policy_class'
				WHERE COALESCE(error,'') NOT IN ('', 'skipped_blank_frame', 'skipped_policy_class')
				  AND tweet_id IN (SELECT tweet_id FROM tweets WHERE COALESCE(ai_class,'') IN ('ad','story')`+bmExcludeNoAlias+`)`); err != nil {
				return nil, fmt.Errorf("reconcile-db normalize ad/story media errors: %w", err)
			}
		}
		// Apply Pass S (Wave 93E): bookmarked media must never stay policy-skipped.
		if bookmarkedMediaUnskipped > 0 {
			if _, err := db.ExecArgs(`UPDATE tweet_media SET processed_at = '', error = ''
				WHERE error = 'skipped_policy_class'
				  AND tweet_id IN (SELECT tweet_id FROM tweets WHERE `+bmOnlyNoAlias+`)`); err != nil {
				return nil, fmt.Errorf("reconcile-db unskip bookmarked media: %w", err)
			}
		}
		// Apply Pass T (Wave 96): reset poisoned 'No text content%' AI summaries on tweets with real text or Vision.
		if poisonedEmptyAIReset > 0 {
			if _, err := db.ExecArgs(`UPDATE tweets SET ai_class=NULL, ai_summary=NULL, ai_done_at=NULL
				WHERE COALESCE(ai_summary,'') LIKE 'No text content%'
				  AND (length(trim(coalesce(clean_text,''))) > 0
				    OR length(trim(coalesce(raw_text,''))) > 0
				    OR tweet_id IN (SELECT tweet_id FROM tweet_media WHERE length(trim(coalesce(vision_summary,''))) > 0))`); err != nil {
				return nil, fmt.Errorf("reconcile-db reset poisoned empty ai: %w", err)
			}
		}
		// Apply Pass U (Wave 96): downgrade completely empty tweets marked content_state='complete'.
		if emptyCompleteDowngraded > 0 {
			if _, err := db.ExecArgs(`UPDATE tweets SET content_state='partial'
				WHERE content_state='complete'
				  AND length(trim(coalesce(clean_text,''))) = 0
				  AND length(trim(coalesce(raw_text,''))) = 0`); err != nil {
				return nil, fmt.Errorf("reconcile-db downgrade empty complete tweets: %w", err)
			}
		}
		// Apply Pass V (Wave 96): deduplicate duplicate FTS5 rows sharing (kind, ext_id).
		if ftsDupesRemoved > 0 {
			if _, err := db.ExecArgs(`DELETE FROM fts WHERE rowid NOT IN (SELECT MIN(rowid) FROM fts GROUP BY kind, ext_id)`); err != nil {
				return nil, fmt.Errorf("reconcile-db dedupe fts: %w", err)
			}
		}
		if err := db.Exec("COMMIT"); err != nil {
			return nil, fmt.Errorf("reconcile-db commit: %w", err)
		}
		committed = true
	} else if dryRun {
		ftsAuthorResynced = len(modifiedFTSAuthors)
	}
	if !dryRun {
		_ = db.Exec("CREATE INDEX IF NOT EXISTS idx_transcripts_state_model ON transcripts(content_state, model_name)")
		_ = db.Exec("CREATE INDEX IF NOT EXISTS idx_tweets_state_model ON tweets(content_state, model_name)")
	}

	return map[string]any{
		"dry_run":                          dryRun,
		"stubs_downgraded":                 len(stubIDs),
		"html_entities_fixed":              len(entityUpdates),
		"handles_normalized":               handlesTotal,
		"handles_normalized_tweets":        len(tweetHandles),
		"handles_normalized_articles":      len(articleHandles),
		"handles_normalized_authors":       len(authorHandles),
		"handles_normalized_chunk_meta":    len(chunkMetaHandles),
		"fts_author_resynced":              ftsAuthorResynced,
		"orphaned_media_removed":           orphanedMedia,
		"fts_tweets_backfilled":            len(missingFTSTweets),
		"fts_vision_resynced":              len(visionResyncIDs),
		"fts_youtube_keys_normalized":      len(bareYouTubeFTS),
		"transcript_entities_fixed":        len(transcriptEntityUpdates),
		"ad_story_media_skipped":           adStoryMediaSkipped,
		"orphaned_chunks_removed":          orphanedChunks,
		"orphaned_extra_vecs_removed":      orphanedExtraVecs,
		"videos_transcript_synced":         pendingVideosWithTranscript,
		"literal_null_replies_fixed":       literalNullReplies,
		"stale_errors_aged":                staleErrorsAged,
		"null_facets_fixed":                nullFacetsFixed,
		"literal_null_run_errors_fixed":    literalNullRunErrors,
		"legacy_yt_extra_vecs_healed":      legacyYTExtraVecs,
		"yt_missing_author_id_fixed":       ytMissingAuthorID,
		"yt_missing_author_rows_added":     ytMissingAuthorRows,
		"stray_non_wl_tweets_removed":      len(strayNonWLTweetIDs),
		"orphan_videos_removed":            len(orphanVideoIDs),
		"orphan_yt_chunks_removed":         len(orphanYTChunkGIDs),
		"orphan_yt_fts_removed":            len(orphanYTFTSRowIDs),
		"orphan_yt_extra_vecs_removed":     len(orphanYTExtraVecSources),
		"mock_summaries_scrubbed":          mockSummariesScrubbed,
		"yt_tweet_author_ids_fixed":        len(ytAuthorTweets),
		"stuck_live_videos_reset":          stuckLiveVideos,
		"chunk_meta_author_id_synced":      staleChunkAuthorIDs,
		"chunk_meta_date_ts_backfilled":    staleChunkDateTS,
		"stale_running_runs_reaped":        staleRunningReaped + int64(len(staleXSchedRunIDs)),
		"stale_x_scheduled_runs_reaped":    len(staleXSchedRunIDs),
		"stale_media_errors_cleared":       staleMediaErrorsCleared,
		"rejection_rationale_reclassified": len(rejectionRationaleIDs),
		"ad_story_media_errors_normalized": adStoryMediaErrorsNormalized,
		"bookmarked_media_unskipped":       bookmarkedMediaUnskipped,
		"poisoned_empty_ai_reset":          poisonedEmptyAIReset,
		"empty_complete_downgraded":        emptyCompleteDowngraded,
		"fts_dupes_removed":                ftsDupesRemoved,
		"total_changes":                    totalChanges,
		"elapsed_ms":                       float64(time.Since(started).Milliseconds()),
	}, nil
}
