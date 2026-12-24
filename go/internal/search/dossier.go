package search

import (
	"encoding/json"
	"fmt"
	"math"
	"sort"
	"strings"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// ExpertDossier produces a single-call cross-platform GTM intelligence dossier
// for one creator (X posts + X articles + visual/image frameworks + YouTube
// videos/topic boxes + pinned playbooks).
func (e *Engine) ExpertDossier(author string, days int, limit int) string {
	return e.ExpertDossierWithExclude(author, days, limit, nil)
}

func (e *Engine) ExpertDossierWithExclude(author string, days int, limit int, excl *ExcludeSet) string {
	raw := strings.TrimSpace(author)
	if raw == "" {
		return "Provide an author handle or creator name (e.g. 'NickSaraev', '@ericnowoslawski', or 'Alex Berman'). Call list_experts to see all creators."
	}
	if limit <= 0 {
		limit = 8
	}
	if limit > 25 {
		limit = 25
	}
	var cutoff int64
	if days > 0 {
		cutoff = time.Now().Unix() - int64(days)*86400
	}
	if excl != nil {
		excl.ExpandThreads(e.DB)
	}

	clean := strings.ToLower(strings.TrimPrefix(raw, "@"))
	// Wave 96 (Area E P2-5): unify curated LinkedIn slugs with X/YT identities.
	curatedLIToX := map[string]string{
		"nick-abraham": "nickabraham12",
		"outboundphd":  "enowoslawski",
	}
	curatedXToLI := map[string]string{
		"nickabraham12":   "nick-abraham",
		"enowoslawski":    "outboundphd",
		"ericnowoslawski": "outboundphd",
	}
	like := "%" + clean + "%"
	xLookup := clean
	ytCurated := ""
	liCurated := ""
	if mappedX, ok := curatedLIToX[clean]; ok {
		xLookup = mappedX
		liCurated = clean
	} else if cx, cyt, ok := curatedHandlesByDisplayName(clean); ok {
		xLookup = cx
		ytCurated = cyt
	} else if mappedX, _, ok := CuratedXForYT(clean); ok {
		xLookup = mappedX
	}
	if liCurated == "" {
		if ml, ok := curatedXToLI[xLookup]; ok {
			liCurated = ml
		}
	}
	xLike := "%" + xLookup + "%"

	// Resolve canonical X handle if present in tweets or watchlist (with curated YT->X unification).
	var xHandle, xName string
	var totalTweets, totalArticles, totalMedia, totalVision int64
	var latestTS int64
	_ = e.DB.Query(
		`SELECT COALESCE(MAX(CASE WHEN ltrim(COALESCE(author_handle,''),'@') != lower(ltrim(COALESCE(author_handle,''),'@')) THEN ltrim(COALESCE(author_handle,''),'@') END), MIN(ltrim(COALESCE(author_handle,''),'@'))), COALESCE(MAX(NULLIF(author_name,'')), ''), COUNT(*), COALESCE(MAX(posted_ts), 0)
		 FROM tweets
		 WHERE COALESCE(ai_class,'keep') NOT IN ('ad','story') AND (LOWER(LTRIM(COALESCE(author_handle,''), '@')) IN (?, ?) OR LOWER(LTRIM(COALESCE(author_handle,''), '@')) LIKE ? OR LOWER(COALESCE(author_name,'')) LIKE ?)
		 GROUP BY LOWER(LTRIM(COALESCE(author_handle,''), '@'))
		 ORDER BY (CASE WHEN LOWER(LTRIM(COALESCE(author_handle,''), '@')) IN (?, ?) THEN 0 ELSE 1 END), COUNT(*) DESC
		 LIMIT 1`,
		func(st *sqlite.Stmt) error {
			xHandle = strings.TrimPrefix(CanonicalHandle(st.ColumnText(0)), "@")
			xName = strings.TrimSpace(st.ColumnText(1))
			totalTweets = st.ColumnInt64(2)
			latestTS = st.ColumnInt64(3)
			return nil
		}, clean, xLookup, xLike, like, clean, xLookup,
	)

	// Check watchlist membership.
	inWatchlist := false
	checkHandle := strings.ToLower(xHandle)
	if checkHandle == "" {
		checkHandle = clean
	}
	_ = e.DB.Query(
		`SELECT 1 FROM watchlist WHERE LOWER(LTRIM(handle,'@'))=? LIMIT 1`,
		func(st *sqlite.Stmt) error {
			inWatchlist = true
			return nil
		}, checkHandle,
	)

	// Resolve matching YouTube channel (curated X->YT handle first, then handle/name match).
	var ytChannelID, ytName string
	var ytVideos, ytBoxes int64
	ytExact := clean
	if ytCurated != "" {
		ytExact = ytCurated
	}
	ytMatch := like
	if mappedYT, mappedName, ok := CuratedYTForX(checkHandle); ok {
		ytExact = mappedYT
		if mappedName != "" {
			ytMatch = "%" + strings.ToLower(mappedName) + "%"
		}
	} else if xName != "" {
		ytMatch = "%" + strings.ToLower(xName) + "%"
	}
	ytExactLike := "%" + ytExact + "%"
	_ = e.DB.Query(
		`SELECT y.channel_id, COALESCE(NULLIF(y.name,''), NULLIF(y.handle,''), y.channel_id),
		        (SELECT COUNT(*) FROM videos v WHERE v.channel_id=y.channel_id),
		        (SELECT COUNT(*) FROM transcripts tr JOIN videos v2 ON v2.video_id=tr.video_id WHERE v2.channel_id=y.channel_id AND tr.box_valid=1)
		 FROM youtube_channels y
		 WHERE COALESCE(y.enabled,0)=1 AND (LOWER(LTRIM(COALESCE(y.handle,''),'@')) = ? OR LOWER(COALESCE(y.handle,'')) LIKE ? OR LOWER(COALESCE(y.handle,'')) LIKE ? OR LOWER(COALESCE(y.name,'')) LIKE ? OR LOWER(COALESCE(y.name,'')) LIKE ?)
		 ORDER BY (CASE WHEN LOWER(LTRIM(COALESCE(y.handle,''),'@')) = ? THEN 0 ELSE 1 END), (SELECT COUNT(*) FROM videos v3 WHERE v3.channel_id=y.channel_id) DESC
		 LIMIT 1`,
		func(st *sqlite.Stmt) error {
			ytChannelID = st.ColumnText(0)
			ytName = st.ColumnText(1)
			ytVideos = st.ColumnInt64(2)
			ytBoxes = st.ColumnInt64(3)
			return nil
		}, ytExact, ytExactLike, like, like, ytMatch, ytExact,
	)
	hasBoxesCol := e.hasTranscriptTopicBoxesCol()
	if ytChannelID != "" && hasBoxesCol {
		var realBoxes int64
		_ = e.DB.Query(
			`SELECT COALESCE(tr.topic_boxes,'') FROM transcripts tr JOIN videos v2 ON v2.video_id=tr.video_id WHERE v2.channel_id=? AND tr.box_valid=1`,
			func(st *sqlite.Stmt) error {
				if n, _ := extractTopicBoxStats(st.ColumnText(0)); n > 0 {
					realBoxes += int64(n)
				}
				return nil
			}, ytChannelID,
		)
		if realBoxes > 0 {
			ytBoxes = realBoxes
		}
	}

	// Resolve matching enabled LinkedIn expert (Wave 74 Area J P2-1).
	var liHandle, liName string
	var liPosts int64
	if linkedInTableExists(e.DB, "linkedin_experts") {
		liSlug := clean
		if liCurated != "" {
			liSlug = liCurated
		} else if ml, ok := curatedXToLI[strings.ToLower(xHandle)]; ok {
			liSlug = ml
		} else if normSlug, _, ok := NormalizeLinkedInHandle(raw); ok {
			liSlug = normSlug
		}
		liLike := "%" + liSlug + "%"
		_ = e.DB.Query(
			`SELECT le.handle, COALESCE(le.display_name,''), COUNT(p.post_id)
			 FROM linkedin_experts le
			 LEFT JOIN linkedin_posts p ON LOWER(p.author_handle) = LOWER(le.handle)
			 WHERE le.enabled = 1 AND (LOWER(le.handle) = ? OR LOWER(le.handle) LIKE ? OR LOWER(COALESCE(le.display_name,'')) LIKE ?)
			 GROUP BY le.handle, le.display_name
			 ORDER BY (CASE WHEN LOWER(le.handle) = ? THEN 0 ELSE 1 END), COUNT(p.post_id) DESC
			 LIMIT 1`,
			func(st *sqlite.Stmt) error {
				liHandle = st.ColumnText(0)
				liName = strings.TrimSpace(st.ColumnText(1))
				liPosts = st.ColumnInt64(2)
				return nil
			}, liSlug, liLike, like, liSlug,
		)
	}

	if xHandle == "" && ytChannelID == "" && liHandle == "" {
		return fmt.Sprintf("No creator matching %q found in the archive. Call list_experts to see available X authors, YouTube channels, and LinkedIn experts.", raw)
	}

	if xHandle != "" {
		_ = e.DB.Query(
			`SELECT COUNT(*) FROM articles WHERE LOWER(LTRIM(COALESCE(author_handle,''),'@'))=?`,
			func(st *sqlite.Stmt) error { totalArticles = st.ColumnInt64(0); return nil },
			strings.ToLower(xHandle),
		)
		_ = e.DB.Query(
			`SELECT COUNT(*), COALESCE(SUM(CASE WHEN COALESCE(m.vision_summary,'')!='' OR COALESCE(m.ocr_text,'')!='' THEN 1 ELSE 0 END), 0)
			 FROM tweet_media m JOIN tweets t ON t.tweet_id=m.tweet_id
			 WHERE LOWER(LTRIM(COALESCE(t.author_handle,''),'@'))=? AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story')`,
			func(st *sqlite.Stmt) error {
				totalMedia = st.ColumnInt64(0)
				totalVision = st.ColumnInt64(1)
				return nil
			}, strings.ToLower(xHandle),
		)
	}

	var b strings.Builder
	title := xName
	if _, curatedName, ok := CuratedYTForX(checkHandle); ok && curatedName != "" {
		title = curatedName
	} else if _, curatedName, ok := CuratedXForYT(checkHandle); ok && curatedName != "" {
		title = curatedName
	}
	if title == "" {
		title = ytName
	}
	if title == "" && liHandle != "" {
		if liName != "" && !strings.EqualFold(liName, liHandle) {
			title = fmt.Sprintf("%s (LinkedIn: %s)", liName, liHandle)
		} else {
			title = "LinkedIn: " + liHandle
		}
	}
	if xHandle != "" {
		if title != "" && !strings.EqualFold(title, xHandle) {
			title = fmt.Sprintf("%s (@%s)", title, xHandle)
		} else {
			title = "@" + xHandle
		}
	}
	watchTag := "archive-only"
	if inWatchlist {
		watchTag = "WATCHED [A30]"
	} else if liHandle != "" && xHandle == "" {
		watchTag = "LINKEDIN EXPERT"
	}
	winNote := "all time"
	if days > 0 {
		winNote = fmt.Sprintf("last %d days", days)
	}
	b.WriteString(fmt.Sprintf("EXPERT DOSSIER: %s | %s | window: %s\n", title, watchTag, winNote))
	b.WriteString(fmt.Sprintf("Coverage: %d X posts | %d X articles | %d media (%d vision-analyzed) | %d YouTube videos (%d topic boxes)",
		totalTweets, totalArticles, totalMedia, totalVision, ytVideos, ytBoxes))
	if liHandle != "" {
		b.WriteString(fmt.Sprintf(" | %d LinkedIn posts", liPosts))
	}
	if latestTS > 0 {
		b.WriteString(" | latest X: " + formatDay(latestTS))
	}
	b.WriteString("\n")

	// 1. Pinned playbooks by this expert
	EnsurePinsSchema(e.DB)
	var pinLines []string
	if checkHandle != "" {
		_ = e.DB.Query(
			`SELECT ref, tag, title, note FROM pins WHERE LOWER(LTRIM(author,'@'))=? OR LOWER(author) LIKE ? ORDER BY pinned_ts DESC LIMIT ?`,
			func(st *sqlite.Stmt) error {
				if len(pinLines) >= 5 {
					return nil
				}
				if excl != nil && excl.MatchesRef(st.ColumnText(0)) {
					return nil
				}
				ln := fmt.Sprintf("- [%s] %s — %s", st.ColumnText(1), st.ColumnText(0), st.ColumnText(2))
				if n := strings.TrimSpace(st.ColumnText(3)); n != "" {
					ln += " | note: " + n
				}
				pinLines = append(pinLines, ln)
				return nil
			}, checkHandle, like, excl.FetchLimit(5, 200),
		)
	}
	if len(pinLines) > 0 {
		b.WriteString("\n== Pinned Playbooks ==\n")
		for _, ln := range pinLines {
			b.WriteString(ln + "\n")
		}
	}

	// 2. X Articles
	if xHandle != "" && totalArticles > 0 {
		b.WriteString("\n== X Articles ==\n")
		artCount := 0
		_ = e.DB.Query(
			`SELECT article_id, COALESCE(title,''), COALESCE(published_ts,0), COALESCE(NULLIF(ai_summary,''), NULLIF(text,''), raw_text, '')
			 FROM articles
			 WHERE LOWER(LTRIM(COALESCE(author_handle,''),'@'))=? AND (?=0 OR COALESCE(published_ts,0) >= ?)
			   AND length(trim(COALESCE(NULLIF(text,''), raw_text, ai_summary, ''))) >= 120
			 ORDER BY COALESCE(published_ts,0) DESC LIMIT ?`,
			func(st *sqlite.Stmt) error {
				if artCount >= min(limit, 6) {
					return nil
				}
				aid := st.ColumnText(0)
				if excl != nil && excl.MatchesKindID("article", aid) {
					return nil
				}
				summary := st.ColumnText(3)
				title := sanitizeArticleTitle(st.ColumnText(1), summary)
				b.WriteString(fmt.Sprintf("- [%s] %q — %s | ref: article:%s\n",
					formatDay(st.ColumnInt64(2)), title, truncateOneLine(summary, 180), aid))
				artCount++
				return nil
			}, strings.ToLower(xHandle), cutoff, cutoff, excl.FetchLimit(min(limit, 6), 500),
		)
		if artCount == 0 {
			b.WriteString("- (none in window)\n")
		}
	}

	// 3. Top & Recent X Posts (excluding ads/stories; signal-weighted ranking avoids 0-like throwaways)
	if xHandle != "" {
		b.WriteString("\n== Top & Recent X Posts ==\n")
		type dossierPost struct {
			id, text          string
			ts, likes, mc, vc int64
			rawLen            int64
			score             float64
			qualifies         bool
		}
		nowTS := time.Now().Unix()
		var highSig, fallback []dossierPost
		_ = e.DB.Query(
			`SELECT t.tweet_id, COALESCE(t.posted_ts,0), COALESCE(t.likes,0),
			        COALESCE(NULLIF(t.ai_summary,''), NULLIF(t.clean_text,''), t.raw_text, ''),
			        length(trim(COALESCE(NULLIF(t.clean_text,''), t.raw_text, ''))),
			        (SELECT COUNT(*) FROM tweet_media m WHERE m.tweet_id=t.tweet_id),
			        (SELECT COUNT(*) FROM tweet_media m WHERE m.tweet_id=t.tweet_id AND (COALESCE(m.vision_summary,'')!='' OR COALESCE(m.ocr_text,'')!=''))
			 FROM tweets t
			 WHERE LOWER(LTRIM(COALESCE(t.author_handle,''),'@'))=?
			   AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story')
			   AND (?=0 OR COALESCE(t.posted_ts,0) >= ?)
			 ORDER BY COALESCE(t.posted_ts,0) DESC, COALESCE(t.likes,0) DESC
			 LIMIT ?`,
			func(st *sqlite.Stmt) error {
				tid := st.ColumnText(0)
				if excl != nil && excl.MatchesKindID("tweet", tid) {
					return nil
				}
				dp := dossierPost{
					id: tid, ts: st.ColumnInt64(1), likes: st.ColumnInt64(2),
					text: st.ColumnText(3), rawLen: st.ColumnInt64(4),
					mc: st.ColumnInt64(5), vc: st.ColumnInt64(6),
				}
				dp.qualifies = (dp.likes >= 5) || (dp.rawLen >= 180) || (dp.vc > 0 && dp.rawLen >= 60)
				dp.score = dossierPostScore(dp.likes, dp.rawLen, dp.vc, dp.ts, nowTS)
				if dp.qualifies {
					highSig = append(highSig, dp)
				} else {
					fallback = append(fallback, dp)
				}
				return nil
			}, strings.ToLower(xHandle), cutoff, cutoff, excl.FetchLimit(max(limit*6, 60), 2000),
		)
		sort.Slice(highSig, func(i, j int) bool {
			if highSig[i].score != highSig[j].score {
				return highSig[i].score > highSig[j].score
			}
			if highSig[i].ts != highSig[j].ts {
				return highSig[i].ts > highSig[j].ts
			}
			if highSig[i].likes != highSig[j].likes {
				return highSig[i].likes > highSig[j].likes
			}
			return highSig[i].id < highSig[j].id
		})
		chosen := highSig
		if len(chosen) == 0 {
			chosen = fallback
		}
		if len(chosen) > limit {
			chosen = chosen[:limit]
		}
		for _, dp := range chosen {
			imgBadge := ""
			if dp.mc > 0 {
				if dp.vc > 0 {
					imgBadge = fmt.Sprintf(" [img:%d vision]", dp.mc)
				} else {
					imgBadge = fmt.Sprintf(" [img:%d]", dp.mc)
				}
			}
			b.WriteString(fmt.Sprintf("- [%s | %d likes]%s %s | ref: tweet:%s\n",
				formatDay(dp.ts), dp.likes, imgBadge, truncateOneLine(dp.text, 200), dp.id))
		}
		if len(chosen) == 0 {
			b.WriteString("- (no keep posts in window)\n")
		}
	}

	// 4. Visual / Image Frameworks (Vision LLM highlights, deduplicated per tweet_id)
	if xHandle != "" && totalVision > 0 {
		b.WriteString("\n== Visual & Screenshot Frameworks ==\n")
		visCap := min(limit, 6)
		var rawVis []visualHighlightRow
		_ = e.DB.Query(
			`SELECT m.tweet_id, COALESCE(t.posted_ts,0), COALESCE(NULLIF(m.vision_summary,''), m.ocr_text, '')
			 FROM tweet_media m JOIN tweets t ON t.tweet_id=m.tweet_id
			 WHERE LOWER(LTRIM(COALESCE(t.author_handle,''),'@'))=?
			   AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story')
			   AND (COALESCE(m.vision_summary,'')!='' OR COALESCE(m.ocr_text,'')!='')
			   AND (?=0 OR COALESCE(t.posted_ts,0) >= ?)
			 ORDER BY COALESCE(t.posted_ts,0) DESC, m.media_index ASC LIMIT ?`,
			func(st *sqlite.Stmt) error {
				tid := st.ColumnText(0)
				if excl != nil && excl.MatchesKindID("tweet", tid) {
					return nil
				}
				sum := strings.TrimSpace(st.ColumnText(2))
				if isLowSignalVisionSummary(sum) {
					return nil
				}
				rawVis = append(rawVis, visualHighlightRow{
					TweetID: tid,
					TS:      st.ColumnInt64(1),
					Summary: truncateOneLine(sum, 200),
				})
				return nil
			}, strings.ToLower(xHandle), cutoff, cutoff, excl.FetchLimit(max(visCap*4, 24), 1000),
		)
		dedupVis := dedupVisualHighlights(rawVis, visCap)
		for _, vr := range dedupVis {
			b.WriteString(fmt.Sprintf("- [%s] %s%s | ref: tweet:%s\n",
				formatDay(vr.TS), vr.Summary, formatVisualExtraNote(vr.Extra), vr.TweetID))
		}
		if len(dedupVis) == 0 {
			b.WriteString("- (none in window)\n")
		}
	}

	// 5. YouTube Videos & Topic Boxes (with clickable timestamp deep links)
	if ytChannelID != "" && ytVideos > 0 {
		b.WriteString(fmt.Sprintf("\n== YouTube (%s) ==\n", ytName))
		vCount := 0
		urlCol := "''"
		if e.hasTableColumn("videos", "url") {
			urlCol = "COALESCE(v.url,'')"
		}
		boxSub := "''"
		spanSub := "''"
		if hasBoxesCol {
			boxSub = "COALESCE((SELECT tr.topic_boxes FROM transcripts tr WHERE tr.video_id=v.video_id AND tr.box_valid=1 AND COALESCE(tr.topic_boxes,'')!='' ORDER BY tr.is_generated ASC LIMIT 1), '')"
			if e.hasTableColumn("transcripts", "chunk_spans") {
				spanSub = "COALESCE((SELECT tr.chunk_spans FROM transcripts tr WHERE tr.video_id=v.video_id AND tr.box_valid=1 AND COALESCE(tr.topic_boxes,'')!='' ORDER BY tr.is_generated ASC LIMIT 1), '')"
			}
		}
		_ = e.DB.Query(
			`SELECT v.video_id, COALESCE(v.title,''), COALESCE(v.published_ts,0), COALESCE(v.duration_ms,0),
			        (SELECT COUNT(*) FROM transcripts tr WHERE tr.video_id=v.video_id AND tr.box_valid=1),
			        `+boxSub+`, `+spanSub+`, `+urlCol+`
			 FROM videos v
			 WHERE v.channel_id=? AND (?=0 OR COALESCE(v.published_ts,0) >= ?)
			 ORDER BY COALESCE(v.published_ts,0) DESC LIMIT ?`,
			func(st *sqlite.Stmt) error {
				if vCount >= min(limit, 6) {
					return nil
				}
				vid := st.ColumnText(0)
				if excl != nil && excl.MatchesKindID("youtube", vid) {
					return nil
				}
				vidURL := strings.TrimSpace(st.ColumnText(7))
				if vidURL == "" && vid != "" {
					vidURL = "https://www.youtube.com/watch?v=" + vid
				}
				boxCnt := st.ColumnInt64(4)
				parsedCnt, topDesc, boxStartMS, deepLink := extractTopTopicBoxLink(st.ColumnText(5), st.ColumnText(6), vidURL)
				if parsedCnt > 0 {
					boxCnt = int64(parsedCnt)
				}
				topicSuffix := ""
				if topDesc != "" {
					topicSuffix = " — [Topic: " + truncateOneLine(topDesc, 140) + "]"
				}
				if deepLink != "" && boxStartMS >= 0 {
					topicSuffix += fmt.Sprintf(" [%s](%s)", formatMMSS(boxStartMS), deepLink)
				}
				b.WriteString(fmt.Sprintf("- [%s] %q (%s, %d topic boxes)%s | ref: youtube:%s\n",
					formatDay(st.ColumnInt64(2)), st.ColumnText(1), formatMMSS(st.ColumnInt64(3)), boxCnt, topicSuffix, vid))
				vCount++
				return nil
			}, ytChannelID, cutoff, cutoff, excl.FetchLimit(min(limit, 6), 500),
		)
		if vCount == 0 {
			b.WriteString("- (none in window)\n")
		}
	}

	// 6. LinkedIn Posts (Wave 74 Area J P2-1)
	if liHandle != "" && linkedInTableExists(e.DB, "linkedin_posts") {
		b.WriteString(fmt.Sprintf("\n== LinkedIn Posts (%s) ==\n", liHandle))
		liShown := 0
		cutISO := ""
		if cutoff > 0 {
			cutISO = time.Unix(cutoff, 0).UTC().Format(time.RFC3339)
		}
		_ = e.DB.Query(
			`SELECT post_id, COALESCE(NULLIF(posted_at,''), fetched_at, ''), COALESCE(likes, 0), text
			 FROM linkedin_posts
			 WHERE LOWER(author_handle) = LOWER(?) AND (?='' OR COALESCE(NULLIF(posted_at,''), fetched_at, '') >= ?)
			 ORDER BY COALESCE(NULLIF(posted_at,''), fetched_at, '') DESC LIMIT ?`,
			func(st *sqlite.Stmt) error {
				if liShown >= limit {
					return nil
				}
				pid := st.ColumnText(0)
				if excl != nil && excl.MatchesKindID("linkedin", pid) {
					return nil
				}
				b.WriteString(fmt.Sprintf("- [%s | %d likes] %s | ref: linkedin:%s\n",
					formatDateStr(st.ColumnText(1)), st.ColumnInt64(2), truncateOneLine(st.ColumnText(3), 200), pid))
				liShown++
				return nil
			}, liHandle, cutISO, cutISO, excl.FetchLimit(limit, 1000),
		)
		if liShown == 0 {
			b.WriteString("- (no posts yet)\n")
		}
	}

	b.WriteString("\nNext: pull(refs=[...]) for verbatim content, read_media(ref=...) to inspect attached screenshots, or pin_item(ref, note) to save a playbook.")
	return strings.TrimSpace(b.String())
}

func sanitizeArticleTitle(title, body string) string {
	t := strings.TrimSpace(title)
	if t != "" && !strings.EqualFold(t, "Untitled Article") && !strings.EqualFold(t, "Untitled") {
		return t
	}
	fallback := truncateOneLine(body, 68)
	if fallback != "" {
		return fallback
	}
	return "X Article"
}

// extractTopTopicBoxLink parses topic_boxes JSON (and optional chunk_spans JSON)
// to return (classifiedCount, topDescription, boxStartMS, deepLink).
func extractTopTopicBoxLink(boxesRaw, spansRaw, vidURL string) (int, string, int64, string) {
	boxesRaw = strings.TrimSpace(boxesRaw)
	if boxesRaw == "" {
		return 0, "", -1, ""
	}
	type rawBox struct {
		Description  string `json:"description"`
		Title        string `json:"title"`
		Summary      string `json:"summary"`
		Chunks       []int  `json:"chunks"`
		StartMS      int64  `json:"start_ms"`
		Unclassified bool   `json:"unclassified"`
	}
	var boxes []rawBox
	var wrapped struct {
		Boxes []rawBox `json:"boxes"`
	}
	if json.Unmarshal([]byte(boxesRaw), &wrapped) == nil && len(wrapped.Boxes) > 0 {
		boxes = wrapped.Boxes
	} else {
		_ = json.Unmarshal([]byte(boxesRaw), &boxes)
	}
	var spans []transcriptSpan
	if strings.TrimSpace(spansRaw) != "" {
		_ = json.Unmarshal([]byte(spansRaw), &spans)
	}
	cnt := 0
	topDesc := ""
	var boxStartMS int64 = -1
	for _, bx := range boxes {
		if bx.Unclassified {
			continue
		}
		cnt++
		if topDesc == "" {
			topDesc = firstNonEmptyStr(bx.Description, bx.Summary, bx.Title)
			if bx.StartMS > 0 {
				boxStartMS = bx.StartMS
			} else if len(bx.Chunks) > 0 && bx.Chunks[0] >= 0 && bx.Chunks[0] < len(spans) {
				boxStartMS = spans[bx.Chunks[0]].StartMS
			}
		}
	}
	deepLink := ""
	if boxStartMS >= 0 && vidURL != "" {
		deepLink = formatLink(vidURL, boxStartMS)
	}
	return cnt, topDesc, boxStartMS, deepLink
}

// dossierPostScore computes a signal-weighted composite ranking score for
// ExpertDossier "Top & Recent X Posts", balancing engagement, depth, vision
// framework richness, and recency.
func dossierPostScore(likes, rawLen, vc, ts, nowTS int64) float64 {
	safeLikes := math.Max(0, float64(likes))
	safeLen := math.Max(0, float64(rawLen))
	visionBonus := 0.0
	if vc > 0 {
		visionBonus = 2.5
	}
	recencyBonus := 0.0
	if ts > 0 && nowTS > 0 {
		ageDays := float64(nowTS-ts) / 86400.0
		if ageDays < 0 {
			ageDays = 0
		}
		recencyBonus = 4.0 / (1.0 + ageDays/30.0)
	}
	return math.Log2(1+safeLikes)*3.0 + math.Min(safeLen, 600)/150.0 + visionBonus + recencyBonus
}
