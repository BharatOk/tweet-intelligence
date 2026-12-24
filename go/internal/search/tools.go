package search

import (
	"encoding/json"
	"fmt"
	"math"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func (e *Engine) ReadSource(ref string, maxTokens int, cursor *int) (string, error) {
	mainRef := strings.TrimSpace(ref)
	boxID := ""
	if strings.Contains(mainRef, "@box:") {
		spl := strings.SplitN(mainRef, "@box:", 2)
		head, tail := spl[0], spl[1]
		if spl2 := strings.SplitN(tail, "#", 2); len(spl2) == 2 {
			boxID = spl2[0]
			mainRef = head + "#" + spl2[1]
		} else {
			boxID = tail
			mainRef = head
		}
	}
	pr, err := parseManifestRef(mainRef)
	if err != nil {
		return "", err
	}
	if maxTokens <= 0 {
		maxTokens = 3000
	}
	maxTokens = max(300, min(maxTokens, 20000))
	budgetChars := int(float64(maxTokens) * CharsPerToken)

	switch pr.kind {
	case "tweet":
		var url, handle, name, posted, state, clean, raw, threadID, quoteID, replyID string
		found := false
		_ = e.DB.Query("SELECT COALESCE(url,''), COALESCE(author_handle,''), COALESCE(author_name,''), COALESCE(posted_at,''), COALESCE(content_state,'complete'), COALESCE(clean_text,''), COALESCE(raw_text,''), COALESCE(thread_id,''), COALESCE(quote_tweet_id,''), COALESCE(reply_to_tweet_id,'') FROM tweets WHERE tweet_id=? LIMIT 1",
			func(st *sqlite.Stmt) error {
				found = true
				url, handle, name, posted, state = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2), st.ColumnText(3), st.ColumnText(4)
				clean, raw, threadID, quoteID, replyID = st.ColumnText(5), st.ColumnText(6), st.ColumnText(7), st.ColumnText(8), st.ColumnText(9)
				return nil
			}, pr.parts[0])
		if !found {
			return fmt.Sprintf("Tweet %s not found.", pr.parts[0]), nil
		}
		who := handle
		if who == "" {
			who = name
		}
		var extra strings.Builder
		if threadID != "" {
			extra.WriteString("\nthread: thread:" + threadID)
		}
		if quoteID != "" {
			extra.WriteString("\nquotes: tweet:" + quoteID)
		}
		if replyID != "" {
			extra.WriteString("\nreply to: tweet:" + replyID)
		}
		body := clean
		if body == "" {
			body = raw
		}
		if replyID != "" {
			if prefix := e.formatReplyParentLine(replyID); prefix != "" {
				body = prefix + body
			}
		}
		if quoteID != "" {
			body += e.formatQuotedTweetSection(quoteID)
		}
		mediaSec := e.FormatTweetMediaSection(pr.parts[0])
		txt := fmt.Sprintf("[Tweet] %s | %s | %s\n%s%s\n\n%s%s", who, formatDateStr(posted), state, url, extra.String(), body, mediaSec)
		return clipRunes(txt, budgetChars+600), nil

	case "thread":
		var tid, memRaw, cov string
		found := false
		_ = e.DB.Query("SELECT thread_id, COALESCE(members,'[]'), COALESCE(coverage_state,'complete') FROM threads WHERE thread_id=? OR root_tweet_id=? LIMIT 1",
			func(st *sqlite.Stmt) error {
				found = true
				tid, memRaw, cov = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2)
				return nil
			}, pr.parts[0], pr.parts[0])
		if !found {
			return fmt.Sprintf("Thread %s not found.", pr.parts[0]), nil
		}
		var mems []struct {
			TweetID      string `json:"tweet_id"`
			ID           string `json:"id"`
			AuthorHandle string `json:"author_handle"`
			Text         string `json:"text"`
			CleanText    string `json:"clean_text"`
		}
		_ = json.Unmarshal([]byte(memRaw), &mems)
		start := 0
		if cursor != nil && *cursor >= 0 {
			start = *cursor
		}
		var lines []string
		used := 0
		i := start
		for i < len(mems) {
			txt := mems[i].Text
			if txt == "" {
				txt = mems[i].CleanText
			}
			line := fmt.Sprintf("(%d/%d) @%s: %s", i+1, len(mems), strings.TrimPrefix(mems[i].AuthorHandle, "@"), txt)
			mtid := mems[i].TweetID
			if mtid == "" {
				mtid = mems[i].ID
			}
			if mtid != "" {
				line += e.FormatTweetMediaSection(mtid)
			}
			if len(lines) > 0 && used+len(line) > budgetChars {
				break
			}
			lines = append(lines, line)
			used += len(line)
			i++
		}
		more := ""
		if i < len(mems) {
			baseRef := strings.SplitN(ref, "#", 2)[0]
			more = fmt.Sprintf("\n-- more: read_source('%s', cursor=%d)", baseRef, i)
		}
		return fmt.Sprintf("[Thread %s] coverage: %s | %d posts\n\n%s%s", tid, cov, len(mems), strings.Join(lines, "\n\n"), more), nil

	case "article":
		var title, url, handle, name, pub, state, body, spansRaw string
		found := false
		_ = e.DB.Query("SELECT COALESCE(title,''), COALESCE(url,''), COALESCE(author_handle,''), COALESCE(author_name,''), COALESCE(published_at, collected_at, ''), COALESCE(content_state,'complete'), COALESCE(NULLIF(text,''), raw_text, ''), COALESCE(chunk_spans,'[]') FROM articles WHERE article_id=? LIMIT 1",
			func(st *sqlite.Stmt) error {
				found = true
				title, url, handle, name, pub, state, body, spansRaw = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2), st.ColumnText(3), st.ColumnText(4), st.ColumnText(5), st.ColumnText(6), st.ColumnText(7)
				return nil
			}, pr.parts[0])
		if !found {
			return fmt.Sprintf("Article %s not found.", pr.parts[0]), nil
		}
		who := handle
		if who == "" {
			who = name
		}
		start := 0
		if cursor != nil && *cursor >= 0 {
			start = *cursor
		} else {
			var as []articleSpan
			_ = json.Unmarshal([]byte(spansRaw), &as)
			tsp := make([]transcriptSpan, len(as))
			for idx, sp := range as {
				tsp[idx] = transcriptSpan{Text: sp.Text}
			}
			if idx := resolveAnchorIdx(tsp, pr.chunk, pr.anchor, "article"); idx != nil {
				start = as[*idx].StartChar
			}
		}
		if start > len(body) {
			start = len(body)
		}
		end := min(len(body), start+budgetChars)
		if end < len(body) {
			lookEnd := min(len(body), end+300)
			if nl := strings.IndexByte(body[end:lookEnd], '\n'); nl != -1 {
				end += nl
			}
		}
		more := ""
		if end < len(body) {
			baseRef := strings.SplitN(ref, "#", 2)[0]
			more = fmt.Sprintf("\n-- more: read_source('%s', cursor=%d) [%d chars left]", baseRef, end, len(body)-end)
		}
		return fmt.Sprintf("[Article] %s | %s | %s | %s\n%s\n\n%s%s", title, who, formatDateStr(pub), state, url, body[start:end], more), nil

	case "linkedin":
		postID := strings.Join(pr.parts, ":")
		if !linkedInTableExists(e.DB, "linkedin_posts") || !linkedInTableExists(e.DB, "linkedin_experts") {
			return fmt.Sprintf("LinkedIn post %s not found.", postID), nil
		}
		var handle, name, postURL, text, postedAt string
		var likes, comments, reposts int64
		found := false
		_ = e.DB.Query(`SELECT lp.author_handle, COALESCE(lp.author_name,''), COALESCE(lp.post_url,''), lp.text,
			COALESCE(NULLIF(lp.posted_at,''), lp.fetched_at, ''), COALESCE(lp.likes,0), COALESCE(lp.comments,0), COALESCE(lp.reposts,0)
			FROM linkedin_posts lp
			JOIN linkedin_experts le ON lower(le.handle) = lower(lp.author_handle) AND le.enabled = 1
			WHERE lp.post_id=? LIMIT 1`, func(st *sqlite.Stmt) error {
			found = true
			handle, name, postURL, text, postedAt = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2), st.ColumnText(3), st.ColumnText(4)
			likes, comments, reposts = st.ColumnInt64(5), st.ColumnInt64(6), st.ColumnInt64(7)
			return nil
		}, postID)
		if !found {
			return fmt.Sprintf("LinkedIn post %s not found.", postID), nil
		}
		who := "@" + handle
		if strings.TrimSpace(name) != "" {
			who = strings.TrimSpace(name) + " (@" + handle + ")"
		}
		var mediaNotes []string
		if linkedInTableExists(e.DB, "linkedin_media") {
			_ = e.DB.Query(`SELECT media_index, COALESCE(vision_summary,'') FROM linkedin_media WHERE post_id=? ORDER BY media_index ASC`,
				func(st *sqlite.Stmt) error {
					if vs := strings.TrimSpace(st.ColumnText(1)); vs != "" {
						mediaNotes = append(mediaNotes, fmt.Sprintf("[LinkedIn Image %d] %s", st.ColumnInt64(0)+1, vs))
					}
					return nil
				}, postID)
		}
		body := strings.TrimSpace(text)
		if len(mediaNotes) > 0 {
			body += "\n\n" + strings.Join(mediaNotes, "\n")
		}
		txt := fmt.Sprintf("[LinkedIn] %s | %s | likes:%d comments:%d reposts:%d\n%s\n\n%s",
			who, formatDateStr(postedAt), likes, comments, reposts, postURL, body)
		return clipRunes(txt, budgetChars+600), nil

	default: // youtube
		vid := pr.parts[0]
		sqlStr := "SELECT t.language, t.is_generated, COALESCE(t.content_state,'complete'), t.cues_z, COALESCE(t.chunk_spans,'[]'), COALESCE(t.topic_boxes,''), COALESCE(v.title, t.title, ''), COALESCE(v.url,''), COALESCE(v.published_at,''), COALESCE(y.name,'') " +
			"FROM transcripts t LEFT JOIN videos v ON v.video_id=t.video_id LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE t.video_id=? AND COALESCE(y.enabled,0)=1"
		args := []any{vid}
		if len(pr.parts) > 2 {
			gen := 0
			if pr.parts[2] == "True" || pr.parts[2] == "true" || pr.parts[2] == "1" {
				gen = 1
			}
			sqlStr += " AND t.language=? AND t.is_generated=?"
			args = append(args, pr.parts[1], gen)
		}
		sqlStr += " ORDER BY t.is_generated ASC, t.fetched_at DESC LIMIT 1"
		var lang, state, spansRaw, boxesRaw, title, url, pub, chName string
		var gen int64
		var cuesZ []byte
		found := false
		_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
			found = true
			lang = st.ColumnText(0)
			gen = st.ColumnInt64(1)
			state = st.ColumnText(2)
			cuesZ = st.ColumnBlobCopy(3)
			spansRaw = st.ColumnText(4)
			boxesRaw = st.ColumnText(5)
			title = st.ColumnText(6)
			url = st.ColumnText(7)
			pub = st.ColumnText(8)
			chName = st.ColumnText(9)
			return nil
		}, args...)
		if !found {
			return fmt.Sprintf("No saved transcript for video %s.", vid), nil
		}
		type cueItem struct {
			StartMS int64  `json:"start_ms"`
			Text    string `json:"text"`
		}
		var cues []cueItem
		if len(cuesZ) > 0 {
			_ = json.Unmarshal([]byte(decompressZlib(cuesZ)), &cues)
		}
		i := 0
		hasT1 := false
		var t1MS int64
		if cursor != nil && *cursor >= 0 {
			i = *cursor
		} else if pr.chunk != nil || boxID != "" || pr.anchor != "" {
			var spans []transcriptSpan
			_ = json.Unmarshal([]byte(spansRaw), &spans)
			var t0MS *int64
			if boxID != "" && boxesRaw != "" {
				var bdoc struct {
					Boxes []topicBox `json:"boxes"`
				}
				if json.Unmarshal([]byte(boxesRaw), &bdoc) == nil {
					for _, b := range bdoc.Boxes {
						if b.ID == boxID && len(b.Chunks) > 0 {
							firstIdx := b.Chunks[0]
							lastIdx := b.Chunks[len(b.Chunks)-1]
							if firstIdx >= 0 && firstIdx < len(spans) {
								v := spans[firstIdx].StartMS
								t0MS = &v
							}
							if lastIdx+1 >= 0 && lastIdx+1 < len(spans) {
								t1MS = spans[lastIdx+1].StartMS
								hasT1 = true
							}
							break
						}
					}
				}
			}
			if t0MS == nil && (pr.chunk != nil || pr.anchor != "") {
				if idx := resolveAnchorIdx(spans, pr.chunk, pr.anchor, "youtube"); idx != nil {
					v := spans[*idx].StartMS
					t0MS = &v
				}
			}
			if t0MS != nil {
				for k, c := range cues {
					if c.StartMS >= *t0MS {
						i = k
						break
					}
				}
			}
		}
		vidURL := strings.TrimSpace(url)
		if vidURL == "" && vid != "" {
			vidURL = "https://www.youtube.com/watch?v=" + vid
		}
		var lines []string
		used := 0
		for i < len(cues) && (!hasT1 || cues[i].StartMS < t1MS) {
			j := i
			firstMS := cues[i].StartMS
			var buf []string
			for j < len(cues) && (!hasT1 || cues[j].StartMS < t1MS) && (len(buf) == 0 || cues[j].StartMS-firstMS < 25000) {
				buf = append(buf, unescapeHTMLEntitiesFully(cues[j].Text))
				j++
			}
			line := fmt.Sprintf("%s %s", formatYouTubeTimestampLink(vidURL, firstMS, -1), strings.Join(buf, " "))
			if len(lines) > 0 && used+len(line) > budgetChars {
				break
			}
			lines = append(lines, line)
			used += len(line)
			i = j
		}
		more := ""
		if i < len(cues) {
			baseRef := strings.SplitN(ref, "#", 2)[0]
			more = fmt.Sprintf("\n-- more: read_source('%s', cursor=%d) [%d cues left]", baseRef, i, len(cues)-i)
		}
		autoLbl := ""
		if gen != 0 {
			autoLbl = " (auto)"
		}
		return fmt.Sprintf("[YouTube] %s | %s | %s | transcript %s%s, %s\n%s\n\n%s%s",
			title, chName, formatDateStr(pub), lang, autoLbl, state, url, strings.Join(lines, "\n"), more), nil
	}
}

func (e *Engine) ListExperts(limit int) string {
	if limit <= 0 {
		limit = 40
	}
	limit = max(1, min(limit, 200))
	out := []string{"X AUTHORS (handle | name | non-ad posts saved | latest)"}
	xCnt := 0
	// Group by normalized handle so '@alice' and 'alice' rows (both present in
	// the archive from different ingest paths) don't fragment one author.
	wlCase := map[string]string{}
	_ = e.DB.Query("SELECT handle FROM watchlist WHERE handle IS NOT NULL AND handle != ''", func(st *sqlite.Stmt) error {
		raw := strings.TrimSpace(st.ColumnText(0))
		if raw != "" {
			clean := strings.TrimPrefix(raw, "@")
			if clean != "" {
				wlCase[strings.ToLower(clean)] = "@" + clean
			}
		}
		return nil
	})
	_ = e.DB.Query("SELECT COALESCE(MAX(CASE WHEN ltrim(author_handle,'@') != lower(ltrim(author_handle,'@')) THEN ltrim(author_handle,'@') END), MIN(ltrim(author_handle,'@'))), COALESCE(MAX(author_name),''), COUNT(*), COALESCE(MAX(posted_at),'') FROM tweets WHERE author_handle IS NOT NULL AND author_handle != '' AND COALESCE(ai_class,'keep') NOT IN ('ad','story')"+e.watchlistSQL("")+" GROUP BY lower(ltrim(author_handle,'@')) ORDER BY COUNT(*) DESC LIMIT ?",
		func(st *sqlite.Stmt) error {
			xCnt++
			handle := CanonicalHandle(st.ColumnText(0))
			if exact, ok := wlCase[strings.ToLower(strings.TrimPrefix(handle, "@"))]; ok && exact != strings.ToLower(exact) {
				handle = exact
			}
			dispName := strings.TrimSpace(st.ColumnText(1))
			if _, curatedName, ok := CuratedYTForX(handle); ok && curatedName != "" {
				if dispName == "" || !strings.Contains(dispName, " ") {
					dispName = curatedName
				}
			}
			out = append(out, fmt.Sprintf("  %s | %s | %d | %s%s",
				handle, dispName, st.ColumnInt64(2), formatDateStr(st.ColumnText(3)), CrossPlatformNote(handle, false))+linkedInNoteForX(handle))
			return nil
		}, limit)
	if xCnt == 0 {
		out = append(out, "  (none)")
	}
	out = append(out, "YOUTUBE CHANNELS (name | handle | transcripts complete/discovered | latest | tracking)")
	ytCnt := 0
	_ = e.DB.Query("SELECT y.name, COALESCE(y.handle,''), SUM(CASE WHEN v.transcript_status='complete' THEN 1 ELSE 0 END) AS comp, COUNT(v.video_id), COALESCE(MAX(v.published_at),''), y.enabled "+
		"FROM youtube_channels y LEFT JOIN videos v ON v.channel_id=y.channel_id WHERE COALESCE(y.enabled,0)=1 GROUP BY y.channel_id, y.name, y.handle, y.enabled ORDER BY comp DESC LIMIT ?",
		func(st *sqlite.Stmt) error {
			ytCnt++
			trk := "off"
			if st.ColumnInt64(5) != 0 {
				trk = "on"
			}
			out = append(out, fmt.Sprintf("  %s | %s | %d/%d | %s | %s%s",
				st.ColumnText(0), st.ColumnText(1), st.ColumnInt64(2), st.ColumnInt64(3), formatDateStr(st.ColumnText(4)), trk, CrossPlatformNote(st.ColumnText(1), true)))
			return nil
		}, limit)
	if ytCnt == 0 {
		out = append(out, "  (none)")
	}
	if linkedInTableExists(e.DB, "linkedin_experts") {
		out = append(out, "LINKEDIN EXPERTS (handle | name | posts saved | latest)")
		liCnt := 0
		_ = e.DB.Query(`SELECT le.handle, COALESCE(le.display_name,''), COUNT(p.post_id), COALESCE(MAX(COALESCE(NULLIF(p.posted_at,''), p.fetched_at)),'')
			FROM linkedin_experts le
			LEFT JOIN linkedin_posts p ON LOWER(p.author_handle)=LOWER(le.handle)
			WHERE le.enabled = 1
			GROUP BY le.handle, le.display_name
			ORDER BY COUNT(p.post_id) DESC, le.handle ASC LIMIT ?`, func(st *sqlite.Stmt) error {
			liCnt++
			postCnt := st.ColumnInt64(2)
			latestDisp := formatDateStr(st.ColumnText(3))
			if postCnt == 0 {
				latestDisp = "no posts yet"
			}
			out = append(out, fmt.Sprintf("  [LinkedIn] %s | %s | %d | %s", st.ColumnText(0), st.ColumnText(1), postCnt, latestDisp)+linkedInXNote(st.ColumnText(0)))
			return nil
		}, limit)
		if liCnt == 0 {
			out = append(out, "  (none)")
		}
	}
	out = append(out, "Use these names/handles in the author= filter of search(), research(), or expert_dossier().")
	return strings.Join(out, "\n")
}

// linkedInXNote annotates a LinkedIn expert handle with its known X counterpart.
func linkedInXNote(handle string) string {
	switch strings.ToLower(strings.TrimPrefix(strings.TrimSpace(handle), "@")) {
	case "nick-abraham":
		return " (also on X: @NickAbraham12)"
	case "outboundphd":
		return " (also on X: @ENowoslawski)"
	}
	return ""
}

// linkedInNoteForX is the symmetric annotation for X author rows.
func linkedInNoteForX(handle string) string {
	switch strings.ToLower(strings.TrimPrefix(strings.TrimSpace(handle), "@")) {
	case "nickabraham12":
		return " | also on LinkedIn nick-abraham"
	case "enowoslawski":
		return " | also on LinkedIn outboundphd"
	}
	return ""
}

func (e *Engine) WhatsNew(days, maxTokens int) string {
	return e.WhatsNewFiltered(days, maxTokens, false)
}

func (e *Engine) WhatsNewFiltered(days, maxTokens int, bookmarkedOnly bool) string {
	return e.WhatsNewWithExclude(days, maxTokens, bookmarkedOnly, nil)
}

func (e *Engine) WhatsNewWithExclude(days, maxTokens int, bookmarkedOnly bool, excl *ExcludeSet) string {
	if days <= 0 {
		days = 7
	}
	days = max(1, min(days, 365))
	if maxTokens <= 0 {
		maxTokens = 3000
	}
	budget := int(float64(max(500, min(maxTokens, 12000))) * CharsPerToken)
	cutoff := time.Now().Unix() - int64(days)*86400
	if excl != nil {
		excl.ExpandThreads(e.DB)
	}

	type entry struct {
		kind  string
		ts    int64
		ready bool
		line  string
	}
	var items []entry
	stateful := func(desc, state, title string) string {
		if desc != "" {
			return clipWords(desc, DescMax)
		}
		if title != "" {
			return clipWords(title, DescMax)
		}
		if state == "complete" {
			return "(AI description pending)"
		}
		return "(partial capture - no description until the post is captured whole)"
	}

	if bookmarkedOnly {
		cutISO := time.Unix(cutoff, 0).UTC().Format(time.RFC3339)
		_ = e.DB.Query("SELECT COALESCE(author_handle,''), COALESCE(posted_ts,0), COALESCE(ai_summary,''), tweet_id, COALESCE(content_state,'complete'), COALESCE(ai_class,'') "+
			// Wave 92A: Bharat's explicit bookmark is authoritative - never hide ad/story bookmarks.
			// Wave 105 (D-060): never fall back to verbatim clean_text/raw_text in whats_new manifests.
			"FROM tweets WHERE COALESCE(is_bookmarked,0)=1 AND (COALESCE(posted_ts,0) >= ? OR COALESCE(bookmarked_at,'') >= ?) ORDER BY COALESCE(posted_ts,0) DESC, tweet_id DESC LIMIT ?",
			func(st *sqlite.Stmt) error {
				if excl != nil && excl.MatchesKindID("tweet", st.ColumnText(3)) {
					return nil
				}
				pts := st.ColumnInt64(1)
				desc := strings.TrimSpace(st.ColumnText(2))
				aiCls := strings.TrimSpace(st.ColumnText(5))
				if aiCls == "" && isRejectionRationaleSummary(desc) {
					return nil
				}
				items = append(items, entry{"x", pts, desc != "", fmt.Sprintf("X [bookmark] %s %s tweet:%s: %s",
					st.ColumnText(0), formatDay(pts), st.ColumnText(3), stateful(desc, st.ColumnText(4), ""))})
				return nil
			}, cutoff, cutISO, excl.FetchLimit(100, 2000))
	} else {
		wlTweets := e.watchlistSQL("")
		wlT := e.watchlistSQL("t")
		_ = e.DB.Query("SELECT COALESCE(author_handle,''), COALESCE(posted_ts,0), COALESCE(ai_summary,''), tweet_id, COALESCE(content_state,'complete'), COALESCE(ai_class,'') "+
			"FROM tweets WHERE posted_ts >= ? AND length(COALESCE(clean_text,'')) >= 140 AND COALESCE(ai_class,'keep')='keep' AND COALESCE(thread_id,'')=''"+wlTweets+" ORDER BY posted_ts DESC LIMIT ?",
			func(st *sqlite.Stmt) error {
				if excl != nil && excl.MatchesKindID("tweet", st.ColumnText(3)) {
					return nil
				}
				pts := st.ColumnInt64(1)
				desc := strings.TrimSpace(st.ColumnText(2))
				aiCls := strings.TrimSpace(st.ColumnText(5))
				// Wave 72 Area E P1-2: Skip rows where ai_class IS NULL and summary is a rejection rationale.
				if aiCls == "" && isRejectionRationaleSummary(desc) {
					return nil
				}
				items = append(items, entry{"x", pts, desc != "", fmt.Sprintf("X %s %s tweet:%s: %s",
					st.ColumnText(0), formatDay(pts), st.ColumnText(3), stateful(desc, st.ColumnText(4), ""))})
				return nil
			}, cutoff, excl.FetchLimit(200, 2000))

	_ = e.DB.Query("SELECT th.thread_id, COALESCE(t.author_handle,''), COALESCE(t.posted_ts, th.updated_ts, 0), COALESCE(th.ai_summary,''), th.members "+
		"FROM threads th LEFT JOIN tweets t ON t.tweet_id=th.root_tweet_id WHERE th.coverage_state='complete' AND COALESCE(t.posted_ts, th.updated_ts, 0) >= ?"+wlT+" ORDER BY 3 DESC LIMIT ?",
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("thread", st.ColumnText(0)) {
				return nil
			}
			var mems []any
			_ = json.Unmarshal([]byte(st.ColumnText(4)), &mems)
			if len(mems) < 2 {
				return nil
			}
			pts := st.ColumnInt64(2)
			desc := strings.TrimSpace(st.ColumnText(3))
			items = append(items, entry{"x", pts, desc != "", fmt.Sprintf("X thread %s %s thread:%s: %s",
				st.ColumnText(1), formatDay(pts), st.ColumnText(0), stateful(desc, "complete", ""))})
			return nil
		}, cutoff, excl.FetchLimit(200, 2000))

	_ = e.DB.Query("SELECT COALESCE(title,''), COALESCE(author_handle,''), COALESCE(published_ts,0), COALESCE(ai_summary,''), article_id, COALESCE(content_state,'complete') "+
		"FROM articles WHERE published_ts >= ?"+wlTweets+" ORDER BY published_ts DESC",
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("article", st.ColumnText(4)) {
				return nil
			}
			pts := st.ColumnInt64(2)
			desc := strings.TrimSpace(st.ColumnText(3))
			items = append(items, entry{"article", pts, desc != "" || strings.TrimSpace(st.ColumnText(0)) != "", fmt.Sprintf("Article %s %s article:%s: %s",
				st.ColumnText(1), formatDay(pts), st.ColumnText(4), stateful(desc, st.ColumnText(5), st.ColumnText(0)))})
			return nil
		}, cutoff)

	_ = e.DB.Query("SELECT COALESCE(v.title, t.title, ''), COALESCE(y.name,''), MAX(COALESCE(v.published_ts, 0), COALESCE(t.fetched_ts, 0)), v.video_id, t.language, t.is_generated, COALESCE(t.content_state,'complete'), COALESCE(t.topic_boxes,'') "+
		"FROM transcripts t LEFT JOIN videos v ON v.video_id=t.video_id LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE MAX(COALESCE(v.published_ts, 0), COALESCE(t.fetched_ts, 0)) >= ? AND COALESCE(y.enabled,0)=1 ORDER BY 3 DESC",
		func(st *sqlite.Stmt) error {
			pts := st.ColumnInt64(2)
			gen := st.ColumnInt64(5) != 0
			ref := fmt.Sprintf("youtube:%s:%s:%s", st.ColumnText(3), st.ColumnText(4), ensureBinary(gen))
			if excl != nil && excl.MatchesRef(ref) {
				return nil
			}
			boxSummary := ""
			if rawBoxes := strings.TrimSpace(st.ColumnText(7)); rawBoxes != "" {
				type rawBox struct {
					Description  string `json:"description"`
					Title        string `json:"title"`
					Summary      string `json:"summary"`
					Unclassified bool   `json:"unclassified"`
				}
				var boxes []rawBox
				var wrapped struct {
					Boxes []rawBox `json:"boxes"`
				}
				if json.Unmarshal([]byte(rawBoxes), &wrapped) == nil && len(wrapped.Boxes) > 0 {
					boxes = wrapped.Boxes
				} else {
					_ = json.Unmarshal([]byte(rawBoxes), &boxes)
				}
				for _, bx := range boxes {
					if bx.Unclassified {
						continue
					}
					boxSummary = firstNonEmptyStr(bx.Description, bx.Summary, bx.Title)
					if boxSummary != "" {
						break
					}
				}
			}
			vidTitle := strings.TrimSpace(st.ColumnText(0))
			ytDesc := vidTitle
			if boxSummary != "" {
				if ytDesc != "" {
					ytDesc += " — [Topic: " + boxSummary + "]"
				} else {
					ytDesc = "[Topic: " + boxSummary + "]"
				}
			}
			items = append(items, entry{"yt", pts, boxSummary != "", fmt.Sprintf("YouTube %s %s %s: %s",
				st.ColumnText(1), formatDay(pts), ref, stateful(ytDesc, st.ColumnText(6), vidTitle))})
			return nil
		}, cutoff)

		if linkedInTableExists(e.DB, "linkedin_posts") {
			cutISO := time.Unix(cutoff, 0).UTC().Format(time.RFC3339)
			// Collect rows first: the sqlite handle serves one statement at a time,
			// so a nested query inside the callback would deadlock.
			type liRow struct{ pid, handle, name, dtStr, text string }
			var liRows []liRow
			_ = e.DB.Query(`SELECT p.post_id, p.author_handle, COALESCE(p.author_name,''), COALESCE(NULLIF(p.posted_at,''), p.fetched_at, ''), p.text
				FROM linkedin_posts p
				JOIN linkedin_experts le ON LOWER(le.handle)=LOWER(p.author_handle)
				WHERE le.enabled = 1 AND COALESCE(NULLIF(p.posted_at,''), p.fetched_at, '') >= ?
				ORDER BY COALESCE(NULLIF(p.posted_at,''), p.fetched_at, '') DESC LIMIT ?`, func(st *sqlite.Stmt) error {
				if excl != nil && excl.MatchesKindID("linkedin", st.ColumnText(0)) {
					return nil
				}
				liRows = append(liRows, liRow{st.ColumnText(0), st.ColumnText(1), st.ColumnText(2), st.ColumnText(3), st.ColumnText(4)})
				return nil
			}, cutISO, excl.FetchLimit(40, 1000))
			for _, row := range liRows {
				auth := "@" + row.handle
				if nm := strings.TrimSpace(row.name); nm != "" {
					auth = nm
				}
				var pts int64
				if tm, perr := time.Parse(time.RFC3339, row.dtStr); perr == nil {
					pts = tm.Unix()
				} else if tm, perr := time.Parse("2006-01-02T15:04:05", row.dtStr); perr == nil {
					pts = tm.Unix()
				}
				words := len(strings.Fields(row.text))
				liDesc := fmt.Sprintf("[LinkedIn post, %d words]", words)
				var visSumm string
				_ = e.DB.Query(`SELECT COALESCE(vision_summary,'') FROM linkedin_media WHERE post_id=? AND COALESCE(vision_summary,'')!='' ORDER BY media_index ASC LIMIT 1`,
					func(mst *sqlite.Stmt) error { visSumm = strings.TrimSpace(mst.ColumnText(0)); return nil }, row.pid)
				if visSumm != "" {
					liDesc = fmt.Sprintf("[LinkedIn post, %d words; visual: %s]", words, clipWords(visSumm, DescMax-36))
				}
				items = append(items, entry{"linkedin", pts, true, fmt.Sprintf("LinkedIn %s %s linkedin:%s: %s",
					auth, formatDay(pts), row.pid, liDesc)})
			}
		}
	}

	sort.Slice(items, func(i, j int) bool {
		if items[i].ready != items[j].ready {
			return items[i].ready
		}
		return items[i].ts > items[j].ts
	})
	if len(items) == 0 {
		if bookmarkedOnly {
			return fmt.Sprintf("No bookmarked posts in the last %d days.", days)
		}
		return fmt.Sprintf("Nothing added in the last %d days.", days)
	}
	// Reserve up to 6 YouTube slots and 4 Article slots so X volume never crowds out cross-platform updates.
	picked := make([]bool, len(items))
	var chosen []entry
	used := 0
	reserveKind := func(kind string, maxSlots int) {
		cnt := 0
		for i, it := range items {
			if cnt >= maxSlots || it.kind != kind || picked[i] {
				continue
			}
			if len(chosen) > 0 && used+len(it.line) > budget {
				continue
			}
			picked[i] = true
			chosen = append(chosen, it)
			used += len(it.line)
			cnt++
		}
	}
	reserveKind("linkedin", 4)
	reserveKind("yt", 6)
	reserveKind("article", 4)
	for i, it := range items {
		if picked[i] {
			continue
		}
		if len(chosen) > 0 && used+len(it.line) > budget {
			break
		}
		picked[i] = true
		chosen = append(chosen, it)
		used += len(it.line)
	}
	sort.Slice(chosen, func(i, j int) bool {
		if chosen[i].ready != chosen[j].ready {
			return chosen[i].ready
		}
		return chosen[i].ts > chosen[j].ts
	})
	var out []string
	for _, it := range chosen {
		out = append(out, it.line)
	}
	if bookmarkedOnly {
		return fmt.Sprintf("BOOKMARKS (all saved, %d/%d items)\n", len(out), len(items)) + strings.Join(out, "\n")
	}
	return fmt.Sprintf("WHATS NEW (last %d days, %d/%d items)\n", days, len(out), len(items)) + strings.Join(out, "\n")
}

// WeeklyPulse is an executive GTM digest over the curated archive for the
// last `days` days (default 7, clamp 1..90) with at most `limit` rows per
// section (default 10, clamp 1..30). Zero-pollution: expert/article/media
// rows are watchlist-gated whenever the watchlist table is non-empty.
// extractTopicBoxStats parses either {"boxes":[...]} or legacy [...] topic_boxes JSON,
// skipping unclassified boxes, and returns (count, topDescription).
func extractTopicBoxStats(raw string) (int, string) {
	raw = strings.TrimSpace(raw)
	if raw == "" {
		return 0, ""
	}
	type rawBox struct {
		Description  string `json:"description"`
		Title        string `json:"title"`
		Summary      string `json:"summary"`
		Unclassified bool   `json:"unclassified"`
	}
	var boxes []rawBox
	var wrapped struct {
		Boxes []rawBox `json:"boxes"`
	}
	if json.Unmarshal([]byte(raw), &wrapped) == nil && len(wrapped.Boxes) > 0 {
		boxes = wrapped.Boxes
	} else {
		_ = json.Unmarshal([]byte(raw), &boxes)
	}
	cnt := 0
	topDesc := ""
	for _, bx := range boxes {
		if bx.Unclassified {
			continue
		}
		cnt++
		if topDesc == "" {
			topDesc = firstNonEmptyStr(bx.Description, bx.Summary, bx.Title)
		}
	}
	return cnt, topDesc
}

func (e *Engine) hasTableColumn(table, col string) bool {
	if e == nil || e.DB == nil || table == "" || col == "" {
		return false
	}
	found := false
	_ = e.DB.Query("PRAGMA table_info("+table+")", func(st *sqlite.Stmt) error {
		if strings.EqualFold(st.ColumnText(1), col) {
			found = true
		}
		return nil
	})
	return found
}

func (e *Engine) hasTranscriptTopicBoxesCol() bool {
	return e.hasTableColumn("transcripts", "topic_boxes")
}

type visualHighlightRow struct {
	TweetID  string
	Handle   string
	Summary  string
	URL      string
	ServeURL string
	TS       int64
	Extra    int
}

// dedupVisualHighlights collapses multi-image tweets into at most 1 slot while
// counting additional images on the same tweet for "(+N more imgs)" annotation.
func dedupVisualHighlights(rows []visualHighlightRow, limit int) []visualHighlightRow {
	seenTweet := make(map[string]bool)
	idxByTweet := make(map[string]int)
	capHint := len(rows)
	if limit > 0 && limit < capHint {
		capHint = limit
	}
	out := make([]visualHighlightRow, 0, capHint)
	for _, r := range rows {
		if r.TweetID == "" {
			continue
		}
		if seenTweet[r.TweetID] {
			if idx, ok := idxByTweet[r.TweetID]; ok {
				out[idx].Extra++
			}
			continue
		}
		if limit > 0 && len(out) >= limit {
			continue
		}
		seenTweet[r.TweetID] = true
		idxByTweet[r.TweetID] = len(out)
		out = append(out, r)
	}
	return out
}

func formatVisualExtraNote(extra int) string {
	if extra <= 0 {
		return ""
	}
	return fmt.Sprintf(" (+%d more imgs)", extra)
}

func clampPulseParams(days, limit int) (int, int) {
	if days <= 0 {
		days = 7
	}
	days = max(1, min(days, 90))
	if limit <= 0 {
		limit = 10
	}
	limit = max(1, min(limit, 30))
	return days, limit
}

func isRetweetText(s string) bool {
	t := strings.TrimSpace(s)
	return len(t) >= 4 && strings.EqualFold(t[:4], "RT @")
}

func isRawRetweet(s string) bool {
	return isRetweetText(s)
}

// isRejectionRationaleSummary detects LLM rejection-rationale text stored in
// ai_summary on rows where ai_class was left NULL/empty.
func isRejectionRationaleSummary(summary string) bool {
	low := strings.ToLower(strings.TrimSpace(summary))
	if low == "" {
		return false
	}
	for _, pfx := range []string{
		"no —",
		"no –",
		"no -",
		"no:",
		"no,",
		"skip",
		"not relevant",
		"rejected",
		"off-topic",
		"off topic",
		"low signal",
		"low-signal",
		"irrelevant",
		"the post is a",
		"this is a",
		"this post is",
		"this tweet is",
	} {
		if strings.HasPrefix(low, pfx) {
			return true
		}
	}
	for _, sub := range []string{
		"not relevant",
		"excluded because",
		"does not contain",
		"no actionable",
		"promotional post",
		"purely promotional",
		"off-topic",
		"personal update",
	} {
		if strings.Contains(low, sub) {
			return true
		}
	}
	return false
}

var negatedClauseRe = regexp.MustCompile("(?i)\\b(?:no|without|neither|lack(?:s|ing)?|missing|not\\s+(?:showing|containing|displaying))\\b[^.;\\n]*")
var contrastBreakRe = regexp.MustCompile("(?i)[,;]\\s+(?:but|however|although|though|yet)\\b")

func stripNegatedClauses(norm string) string {
	return negatedClauseRe.ReplaceAllString(contrastBreakRe.ReplaceAllString(norm, ". "), " ")
}

func isLowSignalVisionSummary(s string) bool {
	low := strings.ToLower(strings.TrimSpace(s))
	if low == "" {
		return true
	}
	// Wave 76 Area E P2-1: Normalize hyphens/underscores so "job-search results" matches "job search results".
	norm := strings.NewReplacer("-", " ", "_", " ").Replace(low)
	// Wave 78 Area E/B P3: Strip negated clauses while preserving positive contrast clauses.
	posNorm := stripNegatedClauses(norm)
	for _, pat := range []string{
		"blurry",
		"heavily blurred",
		"overexposed",
		"unreadable",
		"mock fallback",
		"plain, neutral colored surface",
		"blank frame",
		"no readable text",
		// Unconditional low-signal classes (never rescued by generic "slide"/"email"/"%"):
		"qr code",
		"job search results",
		"job board",
	} {
		if strings.Contains(norm, pat) {
			return true
		}
	}
	// Promo / title-card class: only rescued by explicit quantitative visual terms (chart/graph/dashboard/table/metrics).
	for _, pat := range []string{
		"title card",
		"promotional card",
		"promotional slide",
	} {
		if strings.Contains(norm, pat) {
			hasDataVisual := false
			for _, sig := range []string{"chart", "graph", "dashboard", "table", "metric"} {
				if strings.Contains(posNorm, sig) {
					hasDataVisual = true
					break
				}
			}
			if !hasDataVisual {
				return true
			}
		}
	}
	// Wave 72 Area E P2: Filter selfie / webcam / video-call / headshot stills with no GTM text/charts/data.
	isPortraitStill := false
	for _, pat := range []string{
		"selfie",
		"webcam",
		"video call",
		"zoom call",
		"headshot",
		"talking head",
		"standing on a balcony",
		"video conference grid",
		"portrait of a",
		"portrait of a man",
		"portrait of a woman",
		"person speaking to camera",
		"person looking at camera",
		"smiling at the camera",
		"close up of a person",
		"man smiling",
		"woman smiling",
	} {
		if strings.Contains(norm, pat) {
			isPortraitStill = true
			break
		}
	}
	if isPortraitStill {
		hasGTMSignal := false
		for _, sig := range []string{
			"chart", "graph", "dashboard", "spreadsheet", "table", "metric",
			"revenue", "reply rate", "open rate", "email", "slide",
			"diagram", "workflow", "funnel", "inbox", "campaign", "%", "$",
		} {
			if strings.Contains(posNorm, sig) {
				hasGTMSignal = true
				break
			}
		}
		if !hasGTMSignal {
			return true
		}
	}
	return false
}

func (e *Engine) WeeklyPulse(days, limit int) string {
	return e.WeeklyPulseWithExclude(days, limit, nil)
}

func (e *Engine) WeeklyPulseWithExclude(days, limit int, excl *ExcludeSet) string {
	days, limit = clampPulseParams(days, limit)
	cutoff := time.Now().Unix() - int64(days)*86400
	if excl != nil {
		excl.ExpandThreads(e.DB)
	}

	var wlCount int64
	_ = e.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlFilter := ""
	if wlCount > 0 {
		wlFilter = ` AND lower(ltrim(author_handle,'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)`
	}
	displayHandle := func(h string) string {
		h = strings.TrimSpace(h)
		if h == "" {
			return "@unknown"
		}
		if !strings.HasPrefix(h, "@") {
			h = "@" + h
		}
		return h
	}

	var b strings.Builder
	fmt.Fprintf(&b, "WEEKLY PULSE — executive GTM digest, last %d days (top %d/section)", days, limit)

	// Most Active Curated Experts.
	b.WriteString("\n\n== Most Active Curated Experts ==\n")
	type expert struct {
		handle  string
		count   int64
		snippet string
	}
	expByNorm := map[string]*expert{}
	var experts []*expert
	_ = e.DB.Query("SELECT COALESCE(author_handle,''), COALESCE(NULLIF(clean_text,''), raw_text, ''), COALESCE(posted_ts,0) FROM tweets WHERE posted_ts >= ? AND (ai_class IS NULL OR ai_class='keep')"+wlFilter+" ORDER BY posted_ts DESC LIMIT 500",
		func(st *sqlite.Stmt) error {
			txt := st.ColumnText(1)
			if isRetweetText(txt) || strings.Contains(strings.ToLower(txt), "mock fallback") {
				return nil
			}
			norm := strings.ToLower(strings.TrimSpace(strings.TrimPrefix(st.ColumnText(0), "@")))
			if norm == "" {
				return nil
			}
			ex, ok := expByNorm[norm]
			if !ok {
				ex = &expert{handle: displayHandle(st.ColumnText(0)), snippet: clipWords(strings.Join(strings.Fields(txt), " "), 140)}
				expByNorm[norm] = ex
				experts = append(experts, ex)
			}
			ex.count++
			return nil
		}, cutoff)
	sort.Slice(experts, func(i, j int) bool {
		if experts[i].count != experts[j].count {
			return experts[i].count > experts[j].count
		}
		return experts[i].handle < experts[j].handle
	})
	if len(experts) == 0 {
		b.WriteString("- (none in window)\n")
	}
	for i, ex := range experts {
		if i >= limit {
			break
		}
		fmt.Fprintf(&b, "- %s — %d posts%s — %q\n", ex.handle, ex.count, CrossPlatformNote(ex.handle, false), ex.snippet)
	}

	// New X Articles.
	b.WriteString("\n== New X Articles ==\n")
	artCount := 0
	var artLines []string
	if e.hasTableColumn("articles", "text") {
		_ = e.DB.Query("SELECT article_id, COALESCE(title,''), COALESCE(author_handle,''), COALESCE(text,'') FROM articles WHERE COALESCE(published_ts,0) >= ? AND length(COALESCE(text,'')) >= 120"+wlFilter+" ORDER BY published_ts DESC LIMIT ?",
			func(st *sqlite.Stmt) error {
				if artCount >= limit {
					return nil
				}
				if excl != nil && excl.MatchesKindID("article", st.ColumnText(0)) {
					return nil
				}
				title := sanitizeArticleTitle(st.ColumnText(1), st.ColumnText(3))
				artLines = append(artLines, fmt.Sprintf("- %q %s article:%s", title, displayHandle(st.ColumnText(2)), st.ColumnText(0)))
				artCount++
				return nil
			}, cutoff, excl.FetchLimit(limit, 500))
	} else {
		_ = e.DB.Query("SELECT article_id, COALESCE(title,''), COALESCE(author_handle,'') FROM articles WHERE COALESCE(published_ts,0) >= ?"+wlFilter+" ORDER BY published_ts DESC LIMIT ?",
			func(st *sqlite.Stmt) error {
				if artCount >= limit {
					return nil
				}
				if excl != nil && excl.MatchesKindID("article", st.ColumnText(0)) {
					return nil
				}
				title := sanitizeArticleTitle(st.ColumnText(1), "")
				artLines = append(artLines, fmt.Sprintf("- %q %s article:%s", title, displayHandle(st.ColumnText(2)), st.ColumnText(0)))
				artCount++
				return nil
			}, cutoff, excl.FetchLimit(limit, 500))
	}
	if artCount == 0 {
		b.WriteString("- (none in window)\n")
	}
	for _, ln := range artLines {
		b.WriteString(ln + "\n")
	}

	// Visual / Image Highlights (deduplicated per tweet_id).
	b.WriteString("\n== Visual / Image Highlights ==\n")
	visCount := 0
	var visLines []string
	var rawVis []visualHighlightRow
	_ = e.DB.Query("SELECT tm.tweet_id, COALESCE(t.author_handle,''), COALESCE(tm.vision_summary,'') FROM tweet_media tm JOIN tweets t ON t.tweet_id = tm.tweet_id "+
		"WHERE t.posted_ts >= ? AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story') AND COALESCE(tm.vision_summary,'')!='' AND (1=1"+strings.Replace(wlFilter, "author_handle", "t.author_handle", 1)+") ORDER BY t.posted_ts DESC, tm.media_index ASC LIMIT ?",
		func(st *sqlite.Stmt) error {
			tid := st.ColumnText(0)
			if excl != nil && excl.MatchesKindID("tweet", tid) {
				return nil
			}
			summary := strings.TrimSpace(st.ColumnText(2))
			if isLowSignalVisionSummary(summary) {
				return nil
			}
			rawVis = append(rawVis, visualHighlightRow{
				TweetID: tid,
				Handle:  displayHandle(st.ColumnText(1)),
				Summary: clipWords(strings.Join(strings.Fields(summary), " "), 160),
			})
			return nil
		}, cutoff, excl.FetchLimit(max(limit*4, 24), 1000))
	for _, vr := range dedupVisualHighlights(rawVis, limit) {
		visLines = append(visLines, fmt.Sprintf("- %s tweet:%s — %s%s", vr.Handle, vr.TweetID, vr.Summary, formatVisualExtraNote(vr.Extra)))
		visCount++
	}
	if visCount == 0 {
		b.WriteString("- (none in window)\n")
	}
	for _, ln := range visLines {
		b.WriteString(ln + "\n")
	}

	// New YouTube Videos & Topic Boxes.
	b.WriteString("\n== New YouTube Videos & Topic Boxes ==\n")
	vidCount := 0
	var vidLines []string
	hasBoxesCol := e.hasTranscriptTopicBoxesCol()
	boxSub := "''"
	if hasBoxesCol {
		boxSub = "COALESCE((SELECT tr.topic_boxes FROM transcripts tr WHERE tr.video_id=v.video_id AND tr.box_valid=1 AND COALESCE(tr.topic_boxes,'')!='' ORDER BY tr.is_generated ASC LIMIT 1), '')"
	}
	_ = e.DB.Query("SELECT v.video_id, COALESCE(v.title,''), COALESCE(NULLIF(y.name,''), NULLIF(y.handle,''), 'YouTube'), COALESCE(v.duration_ms,0), (SELECT COUNT(*) FROM transcripts tr WHERE tr.video_id=v.video_id AND tr.box_valid=1), COALESCE(y.handle,''), "+boxSub+" FROM videos v LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE COALESCE(v.published_ts,0) >= ? AND COALESCE(y.enabled,0)=1 AND COALESCE(v.transcript_status,'') NOT IN ('unavailable','short_skipped','excluded','captions_disabled') AND (COALESCE(v.duration_ms,0) > 0 OR EXISTS (SELECT 1 FROM transcripts tr2 WHERE tr2.video_id=v.video_id AND tr2.content_state='complete')) ORDER BY v.published_ts DESC LIMIT ?",
		func(st *sqlite.Stmt) error {
			if vidCount >= limit {
				return nil
			}
			if excl != nil && excl.MatchesKindID("youtube", st.ColumnText(0)) {
				return nil
			}
			boxCnt := st.ColumnInt64(4)
			parsedCnt, topDesc := extractTopicBoxStats(st.ColumnText(6))
			if parsedCnt > 0 {
				boxCnt = int64(parsedCnt)
			}
			topicSuffix := ""
			if topDesc != "" {
				topicSuffix = " — [Topic: " + clipWords(strings.Join(strings.Fields(topDesc), " "), 120) + "]"
			}
			xNote := CrossPlatformNote(st.ColumnText(5), true)
			vidLines = append(vidLines, fmt.Sprintf("- %s%s — %q (%s, %d topic boxes)%s youtube:%s", st.ColumnText(2), xNote, st.ColumnText(1), formatMMSS(st.ColumnInt64(3)), boxCnt, topicSuffix, st.ColumnText(0)))
			vidCount++
			return nil
		}, cutoff, excl.FetchLimit(limit, 500))
	if vidCount == 0 {
		b.WriteString("- (none in window)\n")
	}
	for _, ln := range vidLines {
		b.WriteString(ln + "\n")
	}

	return strings.TrimSpace(b.String())
}

// PulseData is the structured twin of WeeklyPulse for the dashboard GTM
// Pulse card (GET /v1/pulse): same windows, gates, and ordering.
type PulseExpert struct {
	Handle  string `json:"handle"`
	Posts   int64  `json:"posts"`
	Snippet string `json:"snippet"`
}
type PulseArticle struct {
	ID     string `json:"id"`
	Title  string `json:"title"`
	Handle string `json:"handle"`
	Ref    string `json:"ref"`
}
type PulseVisual struct {
	TweetID  string `json:"tweet_id"`
	Handle   string `json:"handle"`
	Summary  string `json:"summary"`
	ServeURL string `json:"serve_url,omitempty"`
	Ref      string `json:"ref"`
}
type PulseVideo struct {
	ID         string `json:"id"`
	Title      string `json:"title"`
	Channel    string `json:"channel"`
	DurationMS int64  `json:"duration_ms"`
	Duration   string `json:"duration"`
	Boxes      int64  `json:"boxes"`
	TopTopic   string `json:"top_topic,omitempty"`
	Ref        string `json:"ref"`
}
type PulseResult struct {
	Days     int            `json:"days"`
	Limit    int            `json:"limit"`
	Experts  []PulseExpert  `json:"experts"`
	Articles []PulseArticle `json:"articles"`
	Visuals  []PulseVisual  `json:"visuals"`
	Videos   []PulseVideo   `json:"videos"`
}

func (e *Engine) PulseData(days, limit int) PulseResult {
	days, limit = clampPulseParams(days, limit)
	cutoff := time.Now().Unix() - int64(days)*86400
	var wlCount int64
	_ = e.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlFilter := ""
	if wlCount > 0 {
		wlFilter = ` AND lower(ltrim(author_handle,'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)`
	}
	displayHandle := func(h string) string {
		h = strings.TrimSpace(h)
		if h == "" {
			return "@unknown"
		}
		if !strings.HasPrefix(h, "@") {
			h = "@" + h
		}
		return h
	}
	out := PulseResult{Days: days, Limit: limit, Experts: []PulseExpert{}, Articles: []PulseArticle{}, Visuals: []PulseVisual{}, Videos: []PulseVideo{}}

	expByNorm := map[string]*PulseExpert{}
	var experts []*PulseExpert
	_ = e.DB.Query("SELECT COALESCE(author_handle,''), COALESCE(NULLIF(clean_text,''), raw_text, '') FROM tweets WHERE posted_ts >= ? AND (ai_class IS NULL OR ai_class='keep')"+wlFilter+" ORDER BY posted_ts DESC LIMIT 500",
		func(st *sqlite.Stmt) error {
			norm := strings.ToLower(strings.TrimSpace(strings.TrimPrefix(st.ColumnText(0), "@")))
			if norm == "" {
				return nil
			}
			ex, ok := expByNorm[norm]
			if !ok {
				ex = &PulseExpert{Handle: displayHandle(st.ColumnText(0)), Snippet: clipWords(strings.Join(strings.Fields(st.ColumnText(1)), " "), 140)}
				expByNorm[norm] = ex
				experts = append(experts, ex)
			}
			ex.Posts++
			return nil
		}, cutoff)
	sort.Slice(experts, func(i, j int) bool {
		if experts[i].Posts != experts[j].Posts {
			return experts[i].Posts > experts[j].Posts
		}
		return experts[i].Handle < experts[j].Handle
	})
	for i, ex := range experts {
		if i >= limit {
			break
		}
		out.Experts = append(out.Experts, *ex)
	}

	if e.hasTableColumn("articles", "text") {
		_ = e.DB.Query("SELECT article_id, COALESCE(title,''), COALESCE(author_handle,''), COALESCE(text,'') FROM articles WHERE COALESCE(published_ts,0) >= ? AND length(COALESCE(text,'')) >= 120"+wlFilter+" ORDER BY published_ts DESC LIMIT ?",
			func(st *sqlite.Stmt) error {
				title := sanitizeArticleTitle(st.ColumnText(1), st.ColumnText(3))
				out.Articles = append(out.Articles, PulseArticle{ID: st.ColumnText(0), Title: title, Handle: displayHandle(st.ColumnText(2)), Ref: "article:" + st.ColumnText(0)})
				return nil
			}, cutoff, limit)
	} else {
		_ = e.DB.Query("SELECT article_id, COALESCE(title,''), COALESCE(author_handle,'') FROM articles WHERE COALESCE(published_ts,0) >= ?"+wlFilter+" ORDER BY published_ts DESC LIMIT ?",
			func(st *sqlite.Stmt) error {
				title := sanitizeArticleTitle(st.ColumnText(1), "")
				out.Articles = append(out.Articles, PulseArticle{ID: st.ColumnText(0), Title: title, Handle: displayHandle(st.ColumnText(2)), Ref: "article:" + st.ColumnText(0)})
				return nil
			}, cutoff, limit)
	}

	var rawVis []visualHighlightRow
	_ = e.DB.Query("SELECT tm.tweet_id, COALESCE(t.author_handle,''), COALESCE(tm.vision_summary,''), COALESCE(tm.local_path,'') FROM tweet_media tm JOIN tweets t ON t.tweet_id = tm.tweet_id "+
		"WHERE t.posted_ts >= ? AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story') AND COALESCE(tm.vision_summary,'')!='' AND (1=1"+strings.Replace(wlFilter, "author_handle", "t.author_handle", 1)+") ORDER BY t.posted_ts DESC, tm.media_index ASC LIMIT ?",
		func(st *sqlite.Stmt) error {
			summary := strings.TrimSpace(st.ColumnText(2))
			serveURL := ""
			if lp := strings.TrimSpace(st.ColumnText(3)); lp != "" {
				serveURL = "/v1/media/x/" + filepath.Base(lp)
			}
			rawVis = append(rawVis, visualHighlightRow{
				TweetID:  st.ColumnText(0),
				Handle:   displayHandle(st.ColumnText(1)),
				Summary:  clipWords(strings.Join(strings.Fields(summary), " "), 160),
				ServeURL: serveURL,
			})
			return nil
		}, cutoff, max(limit*4, 24))
	for _, vr := range dedupVisualHighlights(rawVis, limit) {
		out.Visuals = append(out.Visuals, PulseVisual{
			TweetID:  vr.TweetID,
			Handle:   vr.Handle,
			Summary:  vr.Summary + formatVisualExtraNote(vr.Extra),
			ServeURL: vr.ServeURL,
			Ref:      "tweet:" + vr.TweetID,
		})
	}

	hasBoxesCol := e.hasTranscriptTopicBoxesCol()
	boxSub := "''"
	if hasBoxesCol {
		boxSub = "COALESCE((SELECT tr.topic_boxes FROM transcripts tr WHERE tr.video_id=v.video_id AND tr.box_valid=1 AND COALESCE(tr.topic_boxes,'')!='' ORDER BY tr.is_generated ASC LIMIT 1), '')"
	}
	_ = e.DB.Query("SELECT v.video_id, COALESCE(v.title,''), COALESCE(NULLIF(y.name,''), NULLIF(y.handle,''), 'YouTube'), COALESCE(v.duration_ms,0), (SELECT COUNT(*) FROM transcripts tr WHERE tr.video_id=v.video_id AND tr.box_valid=1), "+boxSub+" FROM videos v LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE COALESCE(v.published_ts,0) >= ? AND COALESCE(y.enabled,0)=1 AND COALESCE(v.transcript_status,'') NOT IN ('unavailable','short_skipped','excluded','captions_disabled') AND (COALESCE(v.duration_ms,0) > 0 OR EXISTS (SELECT 1 FROM transcripts tr2 WHERE tr2.video_id=v.video_id AND tr2.content_state='complete')) ORDER BY v.published_ts DESC LIMIT ?",
		func(st *sqlite.Stmt) error {
			dms := st.ColumnInt64(3)
			boxCnt := st.ColumnInt64(4)
			parsedCnt, topDesc := extractTopicBoxStats(st.ColumnText(5))
			if parsedCnt > 0 {
				boxCnt = int64(parsedCnt)
			}
			if topDesc != "" {
				topDesc = clipWords(strings.Join(strings.Fields(topDesc), " "), 120)
			}
			out.Videos = append(out.Videos, PulseVideo{ID: st.ColumnText(0), Title: st.ColumnText(1), Channel: st.ColumnText(2), DurationMS: dms, Duration: formatMMSS(dms), Boxes: boxCnt, TopTopic: topDesc, Ref: "youtube:" + st.ColumnText(0)})
			return nil
		}, cutoff, limit)
	return out
}

// DailyBrief composes deterministic plain newspaper front page matching brief.py.
func (e *Engine) DailyBrief(hours int) string {
	txt, _, _ := e.BriefBundleWithExclude(hours, nil)
	return txt
}

func (e *Engine) DailyBriefWithExclude(hours int, excl *ExcludeSet) string {
	txt, _, _ := e.BriefBundleWithExclude(hours, excl)
	return txt
}

// BriefSections returns the structured per-section daily brief for the last N
// hours, backed by the same single-pass BriefBundle computation as DailyBrief.
func (e *Engine) BriefSections(hours int) (map[string][]map[string]any, []string) {
	_, sections, gaps := e.BriefBundleWithExclude(hours, nil)
	return sections, gaps
}

// BriefBundle computes both the plain-text daily brief and its structured
// sections in a single pass so HTTP /v1/brief and MCP daily_brief never drift.
func (e *Engine) BriefBundle(hours int) (string, map[string][]map[string]any, []string) {
	return e.BriefBundleWithExclude(hours, nil)
}

func (e *Engine) BriefBundleWithExclude(hours int, excl *ExcludeSet) (string, map[string][]map[string]any, []string) {
	if hours <= 0 {
		hours = 24
	}
	hours = max(1, min(hours, 24*14))
	cutoff := time.Now().Unix() - int64(hours)*3600

	type briefItem struct {
		ref        string
		extraID    string
		url        string
		who        string
		date       string
		title      string
		body       string
		summary    string
		excerpt    string
		state      string
		serveURL   string
		members    int
		topicBoxes []string
		scoreText  string
		score      float64
		ts         int64
	}
	nicheTerms := []string{
		"cold email", "cold outreach", "outbound", "lead gen", "leadgen", "lead generation",
		"prospecting", "pipeline", "deliverability", "inbox", "sender", "domain", "warmup",
		"appointment setting", "booked call", "reply rate", "sequence", "campaign", "copywriting",
		"offer", "icp", "list building", "clay", "instantly", "smartlead", "apollo", "gtm", "sdr", "agency",
	}
	isWordByte := func(b byte) bool {
		return (b >= 'a' && b <= 'z') || (b >= '0' && b <= '9')
	}
	containsNicheTerm := func(low, term string) bool {
		idx := 0
		for {
			pos := strings.Index(low[idx:], term)
			if pos < 0 {
				return false
			}
			absPos := idx + pos
			endPos := absPos + len(term)
			leftOK := absPos == 0 || !isWordByte(low[absPos-1])
			rightOK := endPos == len(low) || !isWordByte(low[endPos])
			if leftOK && rightOK {
				return true
			}
			idx = absPos + 1
		}
	}
	scoreItem := func(kind, text string, ageH float64) float64 {
		base := map[string]float64{"articles": 30, "posts": 20, "threads": 24, "videos": 18, "visuals": 16, "quick": 6}[kind]
		low := " " + strings.ToLower(text) + " "
		niche := 0
		for _, t := range nicheTerms {
			if containsNicheTerm(low, t) {
				niche++
			}
		}
		depth := minFloat(10.0, float64(len(text))/600.0)
		fresh := math.Max(0.0, 12.0-ageH/2.0)
		return base + 8.0*float64(min(niche, 3)) + depth + fresh
	}
	parseBriefTopicBoxes := func(rawBoxes string) []string {
		rawBoxes = strings.TrimSpace(rawBoxes)
		if rawBoxes == "" {
			return []string{}
		}
		type rawBox struct {
			Description  string `json:"description"`
			Title        string `json:"title"`
			Summary      string `json:"summary"`
			Unclassified bool   `json:"unclassified"`
		}
		var boxes []rawBox
		var wrapped struct {
			Boxes []rawBox `json:"boxes"`
		}
		if json.Unmarshal([]byte(rawBoxes), &wrapped) == nil && len(wrapped.Boxes) > 0 {
			boxes = wrapped.Boxes
		} else {
			_ = json.Unmarshal([]byte(rawBoxes), &boxes)
		}
		out := []string{}
		for _, bx := range boxes {
			if bx.Unclassified {
				continue
			}
			if s := strings.TrimSpace(firstNonEmptyStr(bx.Description, bx.Summary, bx.Title)); s != "" {
				out = append(out, s)
			}
		}
		return out
	}

	now := float64(time.Now().Unix())
	ageH := func(ts int64) float64 {
		if ts <= 0 {
			return 72
		}
		return math.Max(0, (now-float64(ts))/3600.0)
	}

	var articles, posts, quick, threads, videos, visuals, linkedin []briefItem
	gaps := []string{}

	var wlCount int64
	_ = e.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlFilter := ""
	wlFilterTw := ""
	wlFilterT := ""
	if wlCount > 0 {
		wlFilter = " AND lower(ltrim(COALESCE(author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
		wlFilterTw = " AND lower(ltrim(COALESCE(tw.author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
		wlFilterT = " AND lower(ltrim(COALESCE(t.author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
	}

	if excl != nil {
		excl.ExpandThreads(e.DB)
	}
	_ = e.DB.Query("SELECT article_id, COALESCE(url,''), COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), COALESCE(title,''), COALESCE(published_ts,0), COALESCE(content_state,'complete'), COALESCE(ai_summary,''), COALESCE(NULLIF(text,''), raw_text, '') "+
		"FROM articles WHERE published_ts >= ? AND length(COALESCE(text,'')) >= 120"+wlFilter+" ORDER BY published_ts DESC LIMIT ?",
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("article", st.ColumnText(0)) {
				return nil
			}
			ts := st.ColumnInt64(4)
			aiSum := st.ColumnText(6)
			fullTxt := st.ColumnText(7)
			body := aiSum
			if body == "" {
				body = fullTxt
			}
			title := sanitizeArticleTitle(st.ColumnText(3), body)
			sTxt := title + " " + aiSum + " " + fullTxt
			articles = append(articles, briefItem{
				ref: "article:" + st.ColumnText(0), url: st.ColumnText(1), who: st.ColumnText(2),
				date: formatDay(ts), title: title, body: body, summary: aiSum, excerpt: fullTxt,
				state: st.ColumnText(5), scoreText: sTxt, score: scoreItem("articles", sTxt, ageH(ts)), ts: ts,
			})
			return nil
		}, cutoff, excl.FetchLimit(40, 1000))

	_ = e.DB.Query("SELECT tweet_id, COALESCE(url,''), COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), COALESCE(posted_ts,0), COALESCE(content_state,'complete'), COALESCE(ai_summary,''), COALESCE(NULLIF(clean_text,''), raw_text, ''), COALESCE(ai_class,'') "+
		"FROM tweets WHERE posted_ts >= ? AND (COALESCE(thread_id,'')='' OR NOT EXISTS (SELECT 1 FROM threads th WHERE th.thread_id=tweets.thread_id))"+wlFilter+" ORDER BY posted_ts DESC LIMIT ?",
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("tweet", st.ColumnText(0)) {
				return nil
			}
			aiCls := strings.TrimSpace(st.ColumnText(7))
			if aiCls != "" && aiCls != "keep" {
				return nil
			}
			ts := st.ColumnInt64(3)
			txt := st.ColumnText(6)
			body := st.ColumnText(5)
			if aiCls == "" && isRejectionRationaleSummary(body) {
				return nil
			}
			if isRawRetweet(txt) || isRawRetweet(body) {
				return nil
			}
			if body == "" {
				body = txt
			}
			if st.ColumnText(4) != "complete" && len(gaps) < 20 {
				gaps = append(gaps, fmt.Sprintf("tweet:%s (%s, %s)", st.ColumnText(0), st.ColumnText(2), st.ColumnText(4)))
			}
			sTxt := body + " " + txt
			it := briefItem{
				ref: "tweet:" + st.ColumnText(0), url: st.ColumnText(1), who: st.ColumnText(2),
				date: formatDay(ts), body: body, summary: body, excerpt: txt,
				state: st.ColumnText(4), scoreText: sTxt, ts: ts,
			}
			flat := strings.Join(strings.Fields(txt), " ")
			if len(flat) >= 240 {
				it.score = scoreItem("posts", sTxt, ageH(ts))
				posts = append(posts, it)
			} else {
				it.score = scoreItem("quick", sTxt, ageH(ts))
				quick = append(quick, it)
			}
			return nil
		}, cutoff, excl.FetchLimit(80, 2000))

	_ = e.DB.Query("SELECT th.thread_id, COALESCE(tw.url,''), COALESCE(NULLIF(tw.author_handle,''), tw.author_name, 'unknown'), COALESCE(tw.posted_ts, th.updated_ts, 0), COALESCE(th.coverage_state,'complete'), COALESCE(th.ai_summary,''), COALESCE(th.members,'[]') "+
		"FROM threads th LEFT JOIN tweets tw ON tw.tweet_id=th.root_tweet_id WHERE COALESCE(tw.posted_ts, th.updated_ts, 0) >= ?"+wlFilterTw+" ORDER BY 4 DESC LIMIT ?",
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("thread", st.ColumnText(0)) {
				return nil
			}
			ts := st.ColumnInt64(3)
			var mems []struct {
				Text string `json:"text"`
			}
			_ = json.Unmarshal([]byte(st.ColumnText(6)), &mems)
			fullTxt := ""
			for _, m := range mems {
				fullTxt += " " + m.Text
			}
			body := st.ColumnText(5)
			if body == "" && len(mems) > 0 {
				body = mems[0].Text
			}
			if isRawRetweet(body) || (len(mems) > 0 && isRawRetweet(mems[0].Text)) {
				return nil
			}
			root := st.ColumnText(0)
			url := st.ColumnText(1)
			if url == "" {
				url = "https://x.com/i/status/" + root
			}
			sTxt := body + " " + fullTxt
			threads = append(threads, briefItem{
				ref: "thread:" + root, url: url, who: st.ColumnText(2), date: formatDay(ts),
				body: body, summary: body, state: st.ColumnText(4), members: len(mems),
				scoreText: sTxt, score: scoreItem("threads", sTxt, ageH(ts)), ts: ts,
			})
			return nil
		}, cutoff, excl.FetchLimit(40, 1000))

	_ = e.DB.Query("SELECT v.video_id, COALESCE(v.url,''), COALESCE(NULLIF(y.name,''), NULLIF(y.handle,''), 'YouTube'), COALESCE(v.title, t.title, ''), MAX(COALESCE(v.published_ts, 0), COALESCE(t.fetched_ts, 0)), COALESCE(t.content_state, v.transcript_status, 'pending'), COALESCE(t.language,''), COALESCE(t.is_generated, 0), COALESCE(t.text,''), COALESCE(t.topic_boxes,'') "+
		"FROM videos v LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id "+
		"LEFT JOIN transcripts t ON t.video_id=v.video_id AND t.rowid=(SELECT rowid FROM transcripts WHERE video_id=v.video_id ORDER BY is_generated ASC, fetched_ts DESC LIMIT 1) "+
		"WHERE MAX(COALESCE(v.published_ts, 0), COALESCE(t.fetched_ts, 0)) >= ? AND COALESCE(y.enabled,0)=1 ORDER BY 5 DESC LIMIT ?",
		func(st *sqlite.Stmt) error {
			vid := st.ColumnText(0)
			if excl != nil && excl.MatchesKindID("youtube", vid) {
				return nil
			}
			url := st.ColumnText(1)
			if url == "" {
				url = "https://www.youtube.com/watch?v=" + vid
			}
			ts := st.ColumnInt64(4)
			lang := strings.TrimSpace(st.ColumnText(6))
			gen := st.ColumnInt64(7) != 0
			ref := "youtube:" + vid
			if lang != "" {
				ref = fmt.Sprintf("youtube:%s:%s:%s", vid, lang, ensureBinary(gen))
			}
			title := strings.TrimSpace(st.ColumnText(3))
			boxes := parseBriefTopicBoxes(st.ColumnText(9))
			topicSummary := ""
			if len(boxes) > 0 {
				top := boxes
				if len(top) > 3 {
					top = top[:3]
				}
				topicSummary = strings.Join(top, "; ")
			}
			body := title
			if topicSummary != "" {
				if body != "" {
					body += " — [Topics: " + topicSummary + "]"
				} else {
					body = "[Topics: " + topicSummary + "]"
				}
			}
			sTxt := title + " " + strings.Join(boxes, " ") + " " + clipRunes(st.ColumnText(8), 1200)
			videos = append(videos, briefItem{
				ref: ref, url: url, who: st.ColumnText(2), date: formatDay(ts), title: title,
				body: body, summary: topicSummary, state: st.ColumnText(5), topicBoxes: boxes,
				scoreText: sTxt, score: scoreItem("videos", sTxt, ageH(ts)), ts: ts,
			})
			return nil
		}, cutoff, excl.FetchLimit(40, 1000))

	var rawBriefVis []visualHighlightRow
	_ = e.DB.Query("SELECT tm.tweet_id, COALESCE(t.author_handle,''), COALESCE(tm.vision_summary,''), COALESCE(t.url,''), COALESCE(t.posted_ts,0), COALESCE(tm.local_path,''), COALESCE(NULLIF(t.clean_text,''), t.raw_text, '') "+
		"FROM tweet_media tm JOIN tweets t ON t.tweet_id = tm.tweet_id "+
		"WHERE t.posted_ts >= ? AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story') AND COALESCE(tm.vision_summary,'')!=''"+wlFilterT+" ORDER BY t.posted_ts DESC, tm.media_index ASC LIMIT ?",
		func(st *sqlite.Stmt) error {
			if isRawRetweet(st.ColumnText(6)) {
				return nil
			}
			twID := st.ColumnText(0)
			if excl != nil && excl.MatchesKindID("tweet", twID) {
				return nil
			}
			who := strings.TrimSpace(st.ColumnText(1))
			if who != "" && !strings.HasPrefix(who, "@") {
				who = "@" + who
			}
			summary := strings.Join(strings.Fields(strings.TrimSpace(st.ColumnText(2))), " ")
			if summary == "" {
				return nil
			}
			url := st.ColumnText(3)
			if url == "" {
				url = "https://x.com/i/status/" + twID
			}
			ts := st.ColumnInt64(4)
			serveURL := ""
			if lp := strings.TrimSpace(st.ColumnText(5)); lp != "" {
				serveURL = "/v1/media/x/" + filepath.Base(lp)
			}
			rawBriefVis = append(rawBriefVis, visualHighlightRow{
				TweetID: twID, Handle: who, Summary: summary, URL: url, ServeURL: serveURL, TS: ts,
			})
			return nil
		}, cutoff, excl.FetchLimit(60, 1000))
	for _, vr := range dedupVisualHighlights(rawBriefVis, 0) {
		sum := vr.Summary + formatVisualExtraNote(vr.Extra)
		visuals = append(visuals, briefItem{
			ref: "tweet:" + vr.TweetID, extraID: vr.TweetID, url: vr.URL, who: vr.Handle, date: formatDay(vr.TS),
			body: sum, summary: sum, serveURL: vr.ServeURL,
			scoreText: vr.Summary, score: scoreItem("visuals", vr.Summary, ageH(vr.TS)), ts: vr.TS,
		})
	}

	// Wave 72 Area E P2: Dedupe daily_brief entries sharing the same retweet-origin text/summary.
	seenBriefNorm := make(map[string]bool)
	briefNormKey := func(s string) string {
		s = strings.TrimSpace(s)
		if strings.HasPrefix(strings.ToUpper(s), "RT @") {
			if colon := strings.IndexByte(s, ':'); colon > 3 && colon < 40 {
				s = strings.TrimSpace(s[colon+1:])
			}
		}
		low := strings.ToLower(strings.Join(strings.Fields(s), " "))
		if len(low) > 120 {
			low = low[:120]
		}
		if len(low) < 28 {
			return ""
		}
		return low
	}
	rankCap := func(list []briefItem, capN int) []briefItem {
		sort.Slice(list, func(i, j int) bool {
			if list[i].score != list[j].score {
				return list[i].score > list[j].score
			}
			return list[i].ts > list[j].ts
		})
		deduped := make([]briefItem, 0, min(len(list), capN))
		for _, it := range list {
			k1 := briefNormKey(it.excerpt)
			k2 := briefNormKey(it.summary)
			if (k1 != "" && seenBriefNorm[k1]) || (k2 != "" && seenBriefNorm[k2]) {
				continue
			}
			if k1 != "" {
				seenBriefNorm[k1] = true
			}
			if k2 != "" {
				seenBriefNorm[k2] = true
			}
			deduped = append(deduped, it)
			if len(deduped) >= capN {
				break
			}
		}
		return deduped
	}
	totalArticles, totalPosts, totalQuick, totalThreads, totalVideos, totalVisuals := len(articles), len(posts), len(quick), len(threads), len(videos), len(visuals)
	var totalTweetsInWindow int64
	_ = e.DB.Query("SELECT COUNT(*) FROM tweets WHERE posted_ts >= ? AND (COALESCE(thread_id,'')='' OR NOT EXISTS (SELECT 1 FROM threads th WHERE th.thread_id=tweets.thread_id)) AND COALESCE(ai_class,'keep')='keep' AND UPPER(LTRIM(COALESCE(NULLIF(clean_text,''), raw_text, ''))) NOT LIKE 'RT @%'"+wlFilter, func(st *sqlite.Stmt) error { totalTweetsInWindow = st.ColumnInt64(0); return nil }, cutoff)
	articles = rankCap(articles, 6)
	posts = rankCap(posts, 8)
	quick = rankCap(quick, 8)
	threads = rankCap(threads, 6)
	videos = rankCap(videos, 3)
	visuals = rankCap(visuals, 5)
	if linkedInTableExists(e.DB, "linkedin_posts") {
		cutISO := time.Unix(cutoff, 0).UTC().Format(time.RFC3339)
		_ = e.DB.Query(`SELECT p.post_id, COALESCE(p.post_url,''), p.author_handle, COALESCE(p.author_name,''),
			COALESCE(NULLIF(p.posted_at,''), p.fetched_at, ''), p.text
			FROM linkedin_posts p
			JOIN linkedin_experts le ON LOWER(le.handle)=LOWER(p.author_handle)
			WHERE le.enabled = 1 AND COALESCE(NULLIF(p.posted_at,''), p.fetched_at, '') >= ?
			ORDER BY COALESCE(NULLIF(p.posted_at,''), p.fetched_at, '') DESC LIMIT ?`, func(st *sqlite.Stmt) error {
			pid := st.ColumnText(0)
			if excl != nil && excl.MatchesKindID("linkedin", pid) {
				return nil
			}
			who := "@" + st.ColumnText(2)
			if nm := strings.TrimSpace(st.ColumnText(3)); nm != "" {
				who = nm + " (@" + st.ColumnText(2) + ")"
			}
			dtStr := st.ColumnText(4)
			ts := cutoff
			if tm, perr := time.Parse(time.RFC3339, dtStr); perr == nil {
				ts = tm.Unix()
			}
			txt := strings.TrimSpace(st.ColumnText(5))
			linkedin = append(linkedin, briefItem{
				ref: "linkedin:" + pid, url: st.ColumnText(1), who: who,
				date: formatDay(ts), body: txt, summary: txt, excerpt: txt,
				state: "complete", scoreText: txt, score: scoreItem("posts", txt, ageH(ts)), ts: ts,
			})
			return nil
		}, cutISO, excl.FetchLimit(30, 1000))
	}
	linkedin = rankCap(linkedin, 6)

	// Cross-platform convergence: niche GTM terms present in BOTH X and YouTube items.
	type convEntry struct {
		topic      string
		xRefs      []string
		ytRefs     []string
		xAuthors   []string
		ytChannels []string
	}
	xPool := make([]briefItem, 0, len(articles)+len(posts)+len(quick)+len(threads)+len(visuals))
	xPool = append(xPool, articles...)
	xPool = append(xPool, posts...)
	xPool = append(xPool, quick...)
	xPool = append(xPool, threads...)
	xPool = append(xPool, visuals...)

	var convergence []convEntry
	if len(xPool) > 0 && len(videos) > 0 {
		xLows := make([]string, len(xPool))
		for i, it := range xPool {
			xLows[i] = strings.ToLower(it.scoreText)
		}
		ytLows := make([]string, len(videos))
		for i, it := range videos {
			ytLows[i] = strings.ToLower(it.scoreText)
		}
		for _, term := range nicheTerms {
			var xRefs, xAuthors, ytRefs, ytChannels []string
			seenXRef := map[string]bool{}
			seenXAuth := map[string]bool{}
			for i, low := range xLows {
				if containsNicheTerm(low, term) {
					if !seenXRef[xPool[i].ref] {
						seenXRef[xPool[i].ref] = true
						xRefs = append(xRefs, xPool[i].ref)
					}
					if xPool[i].who != "" && !seenXAuth[xPool[i].who] {
						seenXAuth[xPool[i].who] = true
						xAuthors = append(xAuthors, xPool[i].who)
					}
				}
			}
			if len(xRefs) == 0 {
				continue
			}
			seenYTRef := map[string]bool{}
			seenYTCh := map[string]bool{}
			for i, low := range ytLows {
				if containsNicheTerm(low, term) {
					if !seenYTRef[videos[i].ref] {
						seenYTRef[videos[i].ref] = true
						ytRefs = append(ytRefs, videos[i].ref)
					}
					if videos[i].who != "" && !seenYTCh[videos[i].who] {
						seenYTCh[videos[i].who] = true
						ytChannels = append(ytChannels, videos[i].who)
					}
				}
			}
			if len(ytRefs) == 0 {
				continue
			}
			convergence = append(convergence, convEntry{
				topic: term, xRefs: xRefs, ytRefs: ytRefs, xAuthors: xAuthors, ytChannels: ytChannels,
			})
		}
		sort.Slice(convergence, func(i, j int) bool {
			ti := len(convergence[i].xRefs) + len(convergence[i].ytRefs)
			tj := len(convergence[j].xRefs) + len(convergence[j].ytRefs)
			if ti != tj {
				return ti > tj
			}
			mi := min(len(convergence[i].xRefs), len(convergence[i].ytRefs))
			mj := min(len(convergence[j].xRefs), len(convergence[j].ytRefs))
			if mi != mj {
				return mi > mj
			}
			return convergence[i].topic < convergence[j].topic
		})
		if len(convergence) > 8 {
			convergence = convergence[:8]
		}
	}

	sections := map[string][]map[string]any{
		"articles":    {},
		"posts":       {},
		"quick":       {},
		"threads":     {},
		"videos":      {},
		"visuals":     {},
		"linkedin":    {},
		"convergence": {},
	}
	for _, it := range articles {
		sections["articles"] = append(sections["articles"], map[string]any{
			"ref": it.ref, "url": it.url, "author": it.who,
			"title": it.title, "date": it.date, "state": it.state,
			"summary": clipWords(it.summary, 400), "excerpt": clipWords(it.excerpt, 300),
			"score": math.Round(it.score*10) / 10,
		})
	}
	for _, it := range posts {
		sections["posts"] = append(sections["posts"], map[string]any{
			"ref": it.ref, "url": it.url, "author": it.who,
			"date": it.date, "state": it.state,
			"summary": clipWords(it.summary, 400), "excerpt": clipWords(it.excerpt, 300),
			"score": math.Round(it.score*10) / 10,
		})
	}
	for _, it := range quick {
		sections["quick"] = append(sections["quick"], map[string]any{
			"ref": it.ref, "url": it.url, "author": it.who,
			"date": it.date, "state": it.state,
			"summary": clipWords(it.summary, 400), "excerpt": clipWords(it.excerpt, 300),
			"score": math.Round(it.score*10) / 10,
		})
	}
	for _, it := range threads {
		sections["threads"] = append(sections["threads"], map[string]any{
			"ref": it.ref, "url": it.url, "author": it.who,
			"date": it.date, "state": it.state, "members": it.members,
			"summary": clipWords(it.summary, 400),
			"score":   math.Round(it.score*10) / 10,
		})
	}
	for _, it := range videos {
		tb := it.topicBoxes
		if tb == nil {
			tb = []string{}
		}
		sections["videos"] = append(sections["videos"], map[string]any{
			"ref": it.ref, "url": it.url, "channel": it.who,
			"title": it.title, "date": it.date, "state": it.state,
			"summary": clipWords(it.summary, 400), "topic_boxes": tb,
			"score": math.Round(it.score*10) / 10,
		})
	}
	for _, it := range visuals {
		sections["visuals"] = append(sections["visuals"], map[string]any{
			"ref": it.ref, "tweet_id": it.extraID, "url": it.url, "author": it.who,
			"date": it.date, "summary": clipWords(it.body, 200), "serve_url": it.serveURL,
			"score": math.Round(it.score*10) / 10,
		})
	}
	for _, it := range linkedin {
		sections["linkedin"] = append(sections["linkedin"], map[string]any{
			"ref": it.ref, "url": it.url, "author": it.who,
			"date": it.date, "state": it.state,
			"summary": clipWords(it.summary, 400), "excerpt": clipWords(it.excerpt, 300),
			"score": math.Round(it.score*10) / 10,
		})
	}
	for _, c := range convergence {
		sections["convergence"] = append(sections["convergence"], map[string]any{
			"topic":       c.topic,
			"x_count":     len(c.xRefs),
			"yt_count":    len(c.ytRefs),
			"total_count": len(c.xRefs) + len(c.ytRefs),
			"x_refs":      c.xRefs,
			"yt_refs":     c.ytRefs,
			"x_authors":   c.xAuthors,
			"yt_channels": c.ytChannels,
		})
	}

	today := time.Now().UTC().Format("2006-01-02")
	out := []string{fmt.Sprintf("THE BRIEF - last %dh - %s", hours, today)}
	renderSec := func(title string, list []briefItem, maxC int) {
		if len(list) == 0 {
			return
		}
		out = append(out, title)
		for _, it := range list {
			b := it.body
			if b == "" {
				b = it.title
			}
			flag := ""
			if it.state != "" && it.state != "complete" && it.state != "keep" {
				flag = fmt.Sprintf(" [%s]", it.state)
			}
			out = append(out, fmt.Sprintf("  - %s (%s)%s: %s  [%s]", it.who, it.date, flag, clipWords(b, maxC), it.ref))
		}
		out = append(out, "")
	}
	renderSec("LONG-FORM", articles, 300)
	renderSec("WHAT EXPERTS ARE SAYING", posts, 300)
	renderSec("IN BRIEF", quick, 140)
	renderSec("THREADS", threads, 300)
	renderSec("NEW VIDEOS", videos, 300)
	renderSec("LINKEDIN", linkedin, 300)

	if len(visuals) > 0 {
		out = append(out, "VISUAL HIGHLIGHTS")
		for _, it := range visuals {
			out = append(out, fmt.Sprintf("  - %s %s (%s): %s", it.who, it.ref, it.date, clipWords(it.body, 160)))
		}
		out = append(out, "")
	}
	if len(convergence) > 0 {
		out = append(out, "CROSS-PLATFORM CONVERGENCE")
		for _, c := range convergence {
			out = append(out, fmt.Sprintf("  - %s (X: %d, YouTube: %d) — X[%s] + YT[%s]",
				c.topic, len(c.xRefs), len(c.ytRefs),
				strings.Join(c.xRefs, ", "), strings.Join(c.ytRefs, ", ")))
		}
		out = append(out, "")
	}
	if wlCount > 0 {
		var wlActive int64
		_ = e.DB.Query("SELECT COUNT(DISTINCT lower(ltrim(author_handle,'@'))) FROM tweets WHERE lower(ltrim(author_handle,'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)", func(st *sqlite.Stmt) error { wlActive = st.ColumnInt64(0); return nil })
		out = append(out, fmt.Sprintf("Watchlist health: %d/%d active", wlActive, wlCount))
		out = append(out, "")
	}
	if len(gaps) > 0 {
		out = append(out, "GAPS (stored but not complete)")
		for _, g := range gaps {
			out = append(out, "  - "+g)
		}
		out = append(out, "")
	}
	shownTweets := len(posts) + len(quick)
	totalTw := int(totalTweetsInWindow)
	if totalTw < totalPosts+totalQuick {
		totalTw = totalPosts + totalQuick
	}
	overflowNote := ""
	if totalTw > shownTweets || totalArticles > len(articles) || totalThreads > len(threads) || totalVideos > len(videos) || totalVisuals > len(visuals) {
		overflowNote = fmt.Sprintf(" (showing top %d/%d X posts, %d/%d articles, %d/%d threads, %d/%d videos, %d/%d visuals in window — use search(queries=[\"\"]) to browse all)",
			shownTweets, totalTw, len(articles), totalArticles, len(threads), totalThreads, len(videos), totalVideos, len(visuals), totalVisuals)
	}
	out = append(out, fmt.Sprintf("-- %d articles, %d long posts, %d in brief, %d threads, %d videos, %d visuals, %d convergence.%s",
		len(articles), len(posts), len(quick), len(threads), len(videos), len(visuals), len(convergence), overflowNote))
	return strings.TrimSpace(strings.Join(out, "\n")), sections, gaps
}

func minFloat(a, b float64) float64 {
	if a < b {
		return a
	}
	return b
}

func (e *Engine) ArchiveStatus() string {
	hasWatchlist := false
	if err := e.DB.Query("SELECT 1 FROM watchlist LIMIT 1", func(st *sqlite.Stmt) error {
		hasWatchlist = true
		return nil
	}); err != nil {
		hasWatchlist = false
	}
	var twComp, twPart, twNoEmb, twWlNoEmb int64
	_ = e.DB.Query(`SELECT
		SUM(CASE WHEN content_state='complete' THEN 1 ELSE 0 END),
		SUM(CASE WHEN content_state='partial' THEN 1 ELSE 0 END),
		SUM(CASE WHEN length(COALESCE(NULLIF(clean_text,''), raw_text, ''))>0
			AND COALESCE(ai_class,'keep') NOT IN ('ad','story')
			AND NOT EXISTS (SELECT 1 FROM chunk_meta cm WHERE cm.source='tweet:'||tweets.tweet_id AND COALESCE(cm.usable,1)=1)
			AND NOT EXISTS (SELECT 1 FROM extra_vecs ev WHERE ev.source='tweet:'||tweets.tweet_id)
		THEN 1 ELSE 0 END)
		FROM tweets`,
		func(st *sqlite.Stmt) error {
			twComp, twPart, twNoEmb = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2)
			return nil
		})
	if hasWatchlist {
		_ = e.DB.Query(`SELECT COUNT(*) FROM tweets
			WHERE length(COALESCE(NULLIF(clean_text,''), raw_text, ''))>0
				AND COALESCE(ai_class,'keep') NOT IN ('ad','story')
				AND lower(ltrim(COALESCE(author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)
				AND NOT EXISTS (SELECT 1 FROM chunk_meta cm WHERE cm.source='tweet:'||tweets.tweet_id AND COALESCE(cm.usable,1)=1)
				AND NOT EXISTS (SELECT 1 FROM extra_vecs ev WHERE ev.source='tweet:'||tweets.tweet_id)`,
			func(st *sqlite.Stmt) error {
				twWlNoEmb = st.ColumnInt64(0)
				return nil
			})
	}
	var arComp, arPrev, arNoEmb, arWlNoEmb int64
	_ = e.DB.Query(`SELECT
		SUM(CASE WHEN content_state='complete' THEN 1 ELSE 0 END),
		SUM(CASE WHEN content_state='preview' THEN 1 ELSE 0 END),
		SUM(CASE WHEN length(COALESCE(NULLIF(text,''), raw_text, ''))>0
			AND NOT EXISTS (SELECT 1 FROM chunk_meta cm WHERE cm.source='article:'||articles.article_id AND COALESCE(cm.usable,1)=1)
			AND NOT EXISTS (SELECT 1 FROM extra_vecs ev WHERE ev.source='article:'||articles.article_id)
		THEN 1 ELSE 0 END)
		FROM articles`,
		func(st *sqlite.Stmt) error {
			arComp, arPrev, arNoEmb = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2)
			return nil
		})
	if hasWatchlist {
		_ = e.DB.Query(`SELECT COUNT(*) FROM articles
			WHERE length(COALESCE(NULLIF(text,''), raw_text, ''))>0
				AND lower(ltrim(COALESCE(author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)
				AND NOT EXISTS (SELECT 1 FROM chunk_meta cm WHERE cm.source='article:'||articles.article_id AND COALESCE(cm.usable,1)=1)
				AND NOT EXISTS (SELECT 1 FROM extra_vecs ev WHERE ev.source='article:'||articles.article_id)`,
			func(st *sqlite.Stmt) error {
				arWlNoEmb = st.ColumnInt64(0)
				return nil
			})
	}
	var trComp, trZeroVec, trPartialEmb int64
	_ = e.DB.Query(`SELECT
		SUM(CASE WHEN content_state='complete' THEN 1 ELSE 0 END),
		SUM(CASE WHEN content_state='complete' AND has_text AND NOT has_vec THEN 1 ELSE 0 END),
		SUM(CASE WHEN content_state='complete' AND has_text AND has_vec AND no_model THEN 1 ELSE 0 END)
		FROM (
			SELECT content_state,
				length(COALESCE(text,''))>0 AS has_text,
				COALESCE(model_name,'')='' AS no_model,
				(EXISTS (SELECT 1 FROM chunk_meta cm WHERE cm.source = 'youtube:'||transcripts.video_id||':'||transcripts.language||':'||CASE WHEN transcripts.is_generated != 0 THEN 'True' ELSE 'False' END AND COALESCE(cm.usable,1)=1)
				 OR EXISTS (SELECT 1 FROM extra_vecs ev WHERE ev.source = 'youtube:'||transcripts.video_id
					OR ev.source = 'youtube:'||transcripts.video_id||':'||transcripts.language||':'||CASE WHEN transcripts.is_generated != 0 THEN 'true' ELSE 'false' END||'#0'
					OR ev.source = 'youtube:'||transcripts.video_id||':'||transcripts.language||':'||CASE WHEN transcripts.is_generated != 0 THEN 'True' ELSE 'False' END||'#0'
					OR ev.source = 'youtube:'||transcripts.video_id||':'||transcripts.language||':'||CASE WHEN transcripts.is_generated != 0 THEN 'true' ELSE 'false' END
					OR ev.source = 'youtube:'||transcripts.video_id||':'||transcripts.language||':'||CASE WHEN transcripts.is_generated != 0 THEN 'True' ELSE 'False' END)) AS has_vec
			FROM transcripts
		)`,
		func(st *sqlite.Stmt) error {
			trComp, trZeroVec, trPartialEmb = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2)
			return nil
		})
	trNoEmb := trZeroVec + trPartialEmb
	var minD, maxD string
	_ = e.DB.Query("SELECT COALESCE(format('%.10s', MIN(posted_at)),''), COALESCE(format('%.10s', MAX(posted_at)),'') FROM tweets WHERE posted_at IS NOT NULL",
		func(st *sqlite.Stmt) error {
			minD, maxD = st.ColumnText(0), st.ColumnText(1)
			return nil
		})
	if minD == "" {
		_ = e.DB.Query("SELECT COALESCE(MIN(posted_at),''), COALESCE(MAX(posted_at),'') FROM tweets WHERE posted_at IS NOT NULL AND posted_at != ''",
			func(st *sqlite.Stmt) error {
				minD = formatDateStr(st.ColumnText(0))
				maxD = formatDateStr(st.ColumnText(1))
				return nil
			})
	}
	var vs []string
	_ = e.DB.Query("SELECT COALESCE(transcript_status,'unknown'), COUNT(*) FROM videos GROUP BY 1 ORDER BY 2 DESC",
		func(st *sqlite.Stmt) error {
			vs = append(vs, fmt.Sprintf("%s=%d", st.ColumnText(0), st.ColumnInt64(1)))
			return nil
		})
	chunks := 0
	if e.IVF != nil {
		chunks = e.IVF.NVec
	}
	var extraCnt int64
	_ = e.DB.Query("SELECT COUNT(*) FROM extra_vecs", func(st *sqlite.Stmt) error {
		extraCnt = st.ColumnInt64(0)
		return nil
	})
	trLine := fmt.Sprintf("transcripts: complete=%d | without embeddings: %d", trComp, trNoEmb)
	if trPartialEmb > 0 {
		trLine = fmt.Sprintf("transcripts: complete=%d | without embeddings: %d (0-vec=%d, partial-spans=%d)", trComp, trNoEmb, trZeroVec, trPartialEmb)
	}
	twOtherNoEmb := twNoEmb - twWlNoEmb
	if twOtherNoEmb < 0 {
		twOtherNoEmb = 0
	}
	arOtherNoEmb := arNoEmb - arWlNoEmb
	if arOtherNoEmb < 0 {
		arOtherNoEmb = 0
	}
	liLine := ""
	if linkedInTableExists(e.DB, "linkedin_experts") || linkedInTableExists(e.DB, "linkedin_posts") {
		var liExp, liEn, liPosts, liMedia, liVis int64
		if linkedInTableExists(e.DB, "linkedin_experts") {
			_ = e.DB.Query(`SELECT COUNT(*), COALESCE(SUM(CASE WHEN enabled = 1 THEN 1 ELSE 0 END), 0) FROM linkedin_experts`,
				func(st *sqlite.Stmt) error { liExp, liEn = st.ColumnInt64(0), st.ColumnInt64(1); return nil })
		}
		if linkedInTableExists(e.DB, "linkedin_posts") {
			_ = e.DB.Query(`SELECT COUNT(*) FROM linkedin_posts`,
				func(st *sqlite.Stmt) error { liPosts = st.ColumnInt64(0); return nil })
		}
		if linkedInTableExists(e.DB, "linkedin_media") {
			_ = e.DB.Query(`SELECT COUNT(*), COALESCE(SUM(CASE WHEN COALESCE(vision_summary,'')!='' THEN 1 ELSE 0 END), 0) FROM linkedin_media`,
				func(st *sqlite.Stmt) error { liMedia, liVis = st.ColumnInt64(0), st.ColumnInt64(1); return nil })
		}
		liLine = fmt.Sprintf("linkedin: experts=%d (enabled=%d), posts=%d, media=%d (vision=%d)\n", liExp, liEn, liPosts, liMedia, liVis)
	}
	return fmt.Sprintf("ARCHIVE STATUS\n"+
		"tweets: complete=%d, partial=%d | without embeddings: %d (watchlist=%d, other=%d)\n"+
		"articles: complete=%d, preview=%d | without embeddings: %d (watchlist=%d, other=%d)\n"+
		"%s\n"+
		"%s"+
		"video transcript status: %s\n"+
		"tweet date range: %s .. %s\n"+
		"search index: %d IVF16 chunks + %d extra_vecs (hybrid ready)\n"+
		"Items without embeddings are keyword-searchable only. Non-complete items are flagged in results.",
		twComp, twPart, twNoEmb, twWlNoEmb, twOtherNoEmb, arComp, arPrev, arNoEmb, arWlNoEmb, arOtherNoEmb, trLine, liLine, strings.Join(vs, ", "), minD, maxD, chunks, extraCnt)
}

func (e *Engine) ErrorsText(unresolvedOnly bool, facet, source string, limit int, staleOnly bool) string {
	if limit <= 0 {
		limit = 50
	}
	limit = max(1, min(limit, 200))

	var total, unresolved, staleCount int64
	_ = e.DB.Query("SELECT COUNT(*), SUM(CASE WHEN resolved=0 THEN 1 ELSE 0 END), SUM(CASE WHEN stale=1 THEN 1 ELSE 0 END) FROM errors",
		func(st *sqlite.Stmt) error {
			total, unresolved, staleCount = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2)
			return nil
		})

	sqlStr := "SELECT run_id, COALESCE(source,''), COALESCE(facet,''), code, COALESCE(message,''), COALESCE(item_id,''), COALESCE(item_url,''), resolved, COALESCE(action,''), COALESCE(last_seen_at, first_seen_at, 'unknown time'), stale FROM errors WHERE 1=1"
	var args []any
	if unresolvedOnly {
		sqlStr += " AND resolved=0"
	}
	if staleOnly {
		sqlStr += " AND stale=1"
	}
	if facet != "" {
		sqlStr += " AND lower(COALESCE(facet,''))=?"
		args = append(args, strings.ToLower(facet))
	}
	if source != "" {
		sqlStr += " AND lower(COALESCE(source,''))=?"
		args = append(args, strings.ToLower(source))
	}
	sqlStr += " ORDER BY id ASC LIMIT ?"
	args = append(args, limit)

	var itemLines []string
	_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
		runID := st.ColumnText(0)
		src := st.ColumnText(1)
		fac := st.ColumnText(2)
		code := st.ColumnText(3)
		msg := st.ColumnText(4)
		itemID := st.ColumnText(5)
		itemURL := st.ColumnText(6)
		res := st.ColumnInt64(7) != 0
		action := st.ColumnText(8)
		stamp := st.ColumnText(9)
		stale := st.ColumnInt64(10) != 0

		status := "UNRESOLVED"
		if res {
			status = "resolved"
		}
		if stale {
			status += " [stale]"
		}
		where := fac
		if where == "" {
			where = src
		}
		if where == "" {
			where = "unknown"
		}
		item := itemID
		if item == "" {
			item = itemURL
		}
		if item == "" {
			item = runID
		}
		line := fmt.Sprintf("- [%s] [%s] %s: %s", status, where, code, msg)
		if item != "" {
			line += fmt.Sprintf(" (item=%s)", item)
		}
		line += fmt.Sprintf(" (last=%s)", stamp)
		if action != "" {
			line += fmt.Sprintf(" action=%s", action)
		}
		itemLines = append(itemLines, line)
		return nil
	}, args...)

	var hdrExtra strings.Builder
	if facet != "" {
		hdrExtra.WriteString(" facet=" + facet)
	}
	if source != "" {
		hdrExtra.WriteString(" source=" + source)
	}
	if staleOnly {
		hdrExtra.WriteString(" stale_only")
	}
	unresPrefix := ""
	if unresolvedOnly {
		unresPrefix = "unresolved "
	}
	out := []string{
		fmt.Sprintf("Errors: %d unresolved / %d total recorded (%d stale).", unresolved, total, staleCount),
		fmt.Sprintf("Showing %d %serror(s)%s.", len(itemLines), unresPrefix, hdrExtra.String()),
	}
	if len(itemLines) == 0 {
		out = append(out, "No matching errors.")
	} else {
		out = append(out, itemLines...)
	}
	return strings.Join(out, "\n")
}

// Legacy MCP tool helpers matching mcp_server.py

func FormatLegacySearchItem(item map[string]any) string {
	kind, _ := item["kind"].(string)
	tag := "[Tweet]"
	switch kind {
	case "article":
		tag = "[Article]"
	case "youtube", "transcript":
		tag = "[YouTube]"
	}
	cid := fmt.Sprint(item["canonical_id"])
	auth := strings.TrimPrefix(fmt.Sprint(item["author"]), "@")
	dt := fmt.Sprint(item["date"])
	st := fmt.Sprint(item["capture_status"])
	hdr := fmt.Sprintf("%s ID: %s | Author: @%s | Date: %s | Status: [%s]", tag, cid, auth, dt, st)
	if u, _ := item["url"].(string); u != "" {
		hdr += "\nURL: " + u
	}
	if ttl, _ := item["title"].(string); ttl != "" {
		hdr += "\nTitle: " + ttl
	}
	if (kind == "youtube" || kind == "transcript") && item["language"] != nil {
		hdr += fmt.Sprintf("\nTrack: Language=%v, Auto-generated=%v", item["language"], item["is_generated"])
	}
	var body []string
	if ct, _ := item["clean_text"].(string); ct != "" {
		body = append(body, ct)
	}
	if rc, ok := item["rank_components"].(map[string]any); ok {
		body = append(body, fmt.Sprintf("[Score: %v | Semantic Rank: %v | Keyword Rank: %v]",
			rc["final_score"], rc["semantic_rank"], rc["keyword_rank"]))
	}
	if um, ok := item["unread_media"].(int); ok && um > 0 {
		body = append(body, "Notice: This item contains media not transcribed/read.")
	}
	return hdr + "\n" + strings.Join(body, "\n")
}

func (e *Engine) GetTweetHTTP(tweetID string) (map[string]any, bool) {
	var out map[string]any
	_ = e.DB.Query("SELECT tweet_id, COALESCE(url,''), COALESCE(author_id,''), COALESCE(author_handle,''), COALESCE(author_name,''), COALESCE(raw_text,''), COALESCE(clean_text,''), COALESCE(posted_at,''), COALESCE(content_state,'complete'), COALESCE(thread_id,''), COALESCE(quote_tweet_id,''), COALESCE(reply_to_tweet_id,''), ai_summary, ai_class, COALESCE(likes,0), COALESCE(replies,0), COALESCE(reposts,0) FROM tweets WHERE tweet_id=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			var aiS any
			if !st.ColumnIsNull(12) {
				aiS = st.ColumnText(12)
			}
			var aiC any
			if !st.ColumnIsNull(13) {
				aiC = st.ColumnText(13)
			}
			out = map[string]any{
				"tweet_id": st.ColumnText(0), "url": st.ColumnText(1), "author_id": st.ColumnText(2),
				"author_handle": st.ColumnText(3), "author_name": st.ColumnText(4),
				"raw_text": st.ColumnText(5), "clean_text": st.ColumnText(6),
				"posted_at": st.ColumnText(7), "content_state": st.ColumnText(8),
				"thread_id": nullableStr(st.ColumnText(9)), "quote_tweet_id": nullableStr(st.ColumnText(10)),
				"reply_to_tweet_id": nullableStr(st.ColumnText(11)),
				"ai_summary":        aiS, "ai_class": aiC,
				"likes": st.ColumnInt64(14), "replies": st.ColumnInt64(15), "reposts": st.ColumnInt64(16),
			}
			return nil
		}, tweetID)
	if out != nil {
		media := e.GetTweetMedia(tweetID)
		if media == nil {
			media = []TweetMedia{}
		}
		out["media"] = media
	}
	return out, out != nil
}

func (e *Engine) GetThreadText(threadID string) string {
	var tid, root, memRaw, cov string
	found := false
	_ = e.DB.Query("SELECT thread_id, COALESCE(root_tweet_id,''), COALESCE(members,'[]'), COALESCE(coverage_state,'complete') FROM threads WHERE thread_id=? OR root_tweet_id=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			found = true
			tid, root, memRaw, cov = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2), st.ColumnText(3)
			return nil
		}, threadID, threadID)
	if !found {
		return fmt.Sprintf("Thread '%s' not found.", threadID)
	}
	var mems []struct {
		AuthorHandle string `json:"author_handle"`
		PostedAt     string `json:"posted_at"`
		Text         string `json:"text"`
		CleanText    string `json:"clean_text"`
		URL          string `json:"url"`
	}
	_ = json.Unmarshal([]byte(memRaw), &mems)
	out := []string{fmt.Sprintf("=== Thread %s (Root: %s | Coverage: [%s] | Posts: %d) ===", tid, root, cov, len(mems)), ""}
	for i, m := range mems {
		txt := m.Text
		if txt == "" {
			txt = m.CleanText
		}
		out = append(out, fmt.Sprintf("[%d/%d] @%s | %s", i+1, len(mems), strings.TrimPrefix(m.AuthorHandle, "@"), m.PostedAt))
		if m.URL != "" {
			out = append(out, "URL: "+m.URL)
		}
		out = append(out, txt, "---")
	}
	return strings.Join(out, "\n")
}

func (e *Engine) GetArticleText(articleID string) string {
	var aid, url, handle, title, pub, state, body string
	found := false
	_ = e.DB.Query("SELECT article_id, COALESCE(url,''), COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), COALESCE(title,''), COALESCE(published_at, collected_at, ''), COALESCE(content_state,'complete'), COALESCE(NULLIF(text,''), raw_text, '') FROM articles WHERE article_id=? OR url=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			found = true
			aid, url, handle, title, pub, state, body = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2), st.ColumnText(3), st.ColumnText(4), st.ColumnText(5), st.ColumnText(6)
			return nil
		}, articleID, articleID)
	if !found {
		return fmt.Sprintf("Article '%s' not found.", articleID)
	}
	return fmt.Sprintf("=== Article: %s ===\nID: %s | Author: %s | Date: %s | Status: [%s]\nURL: %s\n\n%s",
		title, aid, handle, formatDateStr(pub), state, url, body)
}

func (e *Engine) GetRecentTweetsText(limit int, hours int) string {
	return e.GetRecentTweetsTextWithExclude(limit, hours, nil)
}

func (e *Engine) GetRecentTweetsTextWithExclude(limit int, hours int, excl *ExcludeSet) string {
	if limit <= 0 {
		limit = 20
	}
	limit = max(1, min(limit, 100))
	if excl != nil {
		excl.ExpandThreads(e.DB)
	}
	sqlStr := "SELECT tweet_id, COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), COALESCE(posted_at,''), COALESCE(content_state,'complete'), COALESCE(url,''), COALESCE(NULLIF(clean_text,''), raw_text, '') FROM tweets WHERE COALESCE(ai_class,'keep') NOT IN ('ad','story')" + e.watchlistSQL("")
	var args []any
	if hours > 0 {
		sqlStr += " AND posted_ts >= ?"
		args = append(args, time.Now().Unix()-int64(hours)*3600)
	}
	sqlStr += " ORDER BY posted_ts DESC LIMIT ?"
	args = append(args, excl.FetchLimit(limit, 2000))
	out := []string{fmt.Sprintf("=== Recent Tweets (limit %d) ===", limit), ""}
	cnt := 0
	_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
		if cnt >= limit {
			return nil
		}
		if excl != nil && excl.MatchesKindID("tweet", st.ColumnText(0)) {
			return nil
		}
		cnt++
		out = append(out, fmt.Sprintf("[Tweet] ID: %s | Author: %s | Date: %s | Status: [%s]\nURL: %s\n%s\n---",
			st.ColumnText(0), st.ColumnText(1), formatDateStr(st.ColumnText(2)), st.ColumnText(3), st.ColumnText(4), st.ColumnText(5)))
		return nil
	}, args...)
	if cnt == 0 {
		return "No recent tweets found."
	}
	return strings.Join(out, "\n")
}

func (e *Engine) GetChannelVideosText(channelID string, limit int) string {
	return e.GetChannelVideosTextWithExclude(channelID, limit, nil)
}

func (e *Engine) GetChannelVideosTextWithExclude(channelID string, limit int, excl *ExcludeSet) string {
	if limit <= 0 {
		limit = 20
	}
	limit = max(1, min(limit, 100))
	out := []string{fmt.Sprintf("=== Channel Videos: %s ===", channelID), ""}
	cnt := 0
	_ = e.DB.Query("SELECT v.video_id, COALESCE(v.title,''), COALESCE(v.url,''), COALESCE(v.published_at,''), COALESCE(v.transcript_status,'pending') FROM videos v LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE v.channel_id=? AND COALESCE(y.enabled,0)=1 ORDER BY v.published_ts DESC LIMIT ?",
		func(st *sqlite.Stmt) error {
			if cnt >= limit {
				return nil
			}
			if excl != nil && excl.MatchesKindID("youtube", st.ColumnText(0)) {
				return nil
			}
			cnt++
			out = append(out, fmt.Sprintf("- %s | %s | [%s] | %s | %s",
				st.ColumnText(0), formatDateStr(st.ColumnText(3)), st.ColumnText(4), st.ColumnText(1), st.ColumnText(2)))
			return nil
		}, channelID, excl.FetchLimit(limit, 1000))
	if cnt == 0 {
		return fmt.Sprintf("No videos found for channel '%s'.", channelID)
	}
	return strings.Join(out, "\n")
}

// FormatPinnedPlaybooksWithExclude formats saved GTM playbooks with pre-truncation exclusions.
func (e *Engine) FormatPinnedPlaybooksWithExclude(tag string, limit int, excl *ExcludeSet) string {
	if excl.Empty() {
		return e.FormatPinnedPlaybooks(tag, limit)
	}
	if limit <= 0 {
		limit = 50
	}
	excl.ExpandThreads(e.DB)
	EnsurePinsSchema(e.DB)
	tag = strings.TrimSpace(tag)
	var args []any
	sqlStr := `SELECT ref, tag, author, title, note, pinned_ts FROM pins`
	if tag != "" {
		sqlStr += ` WHERE LOWER(tag)=LOWER(?)`
		args = append(args, tag)
	}
	sqlStr += ` ORDER BY pinned_ts DESC LIMIT ?`
	args = append(args, excl.FetchLimit(limit, 1000))
	var lines []string
	_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
		if len(lines) >= limit {
			return nil
		}
		ref := st.ColumnText(0)
		if excl.MatchesRef(ref) {
			return nil
		}
		ln := fmt.Sprintf("- [%s] %s (%s) — %s", st.ColumnText(1), ref, st.ColumnText(2), st.ColumnText(3))
		if n := strings.TrimSpace(st.ColumnText(4)); n != "" {
			ln += " | note: " + n
		}
		lines = append(lines, ln)
		return nil
	}, args...)
	if len(lines) == 0 {
		if tag != "" {
			return fmt.Sprintf("No pinned playbooks matching tag %q (after exclusions).", tag)
		}
		return "No pinned playbooks found (after exclusions)."
	}
	return fmt.Sprintf("PINNED PLAYBOOKS (%d)\n", len(lines)) + strings.Join(lines, "\n")
}

func nullableAny(s string) any {
	if s == "" {
		return nil
	}
	return s
}

func (e *Engine) GetThreadHTTP(threadID string) (map[string]any, bool) {
	var out map[string]any
	_ = e.DB.Query(
		"SELECT thread_id, COALESCE(root_tweet_id,''), COALESCE(tweet_ids,'[]'), COALESCE(members,'[]'), COALESCE(coverage_state,'partial'), COALESCE(updated_at,''), ai_summary "+
			"FROM threads WHERE thread_id=? OR root_tweet_id=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			var tweetIDs, members any
			_ = json.Unmarshal([]byte(st.ColumnText(2)), &tweetIDs)
			_ = json.Unmarshal([]byte(st.ColumnText(3)), &members)
			var aiSum any
			if !st.ColumnIsNull(6) {
				aiSum = st.ColumnText(6)
			}
			out = map[string]any{
				"thread_id":      st.ColumnText(0),
				"root_tweet_id":  nullableAny(st.ColumnText(1)),
				"tweet_ids":      tweetIDs,
				"members":        members,
				"coverage_state": st.ColumnText(4),
				"updated_at":     nullableAny(st.ColumnText(5)),
				"ai_summary":     aiSum,
			}
			return nil
		}, threadID, threadID)
	return out, out != nil
}

func (e *Engine) GetArticleHTTP(articleIDOrURL string, byURL bool) (map[string]any, bool) {
	sqlStr := "SELECT article_id, COALESCE(url,''), COALESCE(linked_tweet_id,''), COALESCE(author_id,''), COALESCE(title,''), COALESCE(author_handle,''), COALESCE(author_name,''), COALESCE(raw_text,''), COALESCE(text,''), COALESCE(preview_text,''), COALESCE(published_at,''), COALESCE(collected_at,''), COALESCE(content_state,'complete'), ai_summary, model_name FROM articles WHERE "
	if byURL {
		sqlStr += "url = ? LIMIT 1"
	} else {
		sqlStr += "article_id = ? OR url = ? LIMIT 1"
	}
	var out map[string]any
	cb := func(st *sqlite.Stmt) error {
		var aiSum, modName any
		if !st.ColumnIsNull(13) {
			aiSum = st.ColumnText(13)
		}
		if !st.ColumnIsNull(14) {
			modName = st.ColumnText(14)
		}
		out = map[string]any{
			"article_id":      st.ColumnText(0),
			"url":             st.ColumnText(1),
			"linked_tweet_id": nullableAny(st.ColumnText(2)),
			"author_id":       nullableAny(st.ColumnText(3)),
			"title":           nullableAny(st.ColumnText(4)),
			"author_handle":   nullableAny(st.ColumnText(5)),
			"author_name":     nullableAny(st.ColumnText(6)),
			"raw_text":        nullableAny(st.ColumnText(7)),
			"text":            nullableAny(st.ColumnText(8)),
			"preview_text":    nullableAny(st.ColumnText(9)),
			"published_at":    nullableAny(st.ColumnText(10)),
			"collected_at":    nullableAny(st.ColumnText(11)),
			"content_state":   st.ColumnText(12),
			"ai_summary":      aiSum,
			"model_name":      modName,
		}
		return nil
	}
	if byURL {
		_ = e.DB.Query(sqlStr, cb, articleIDOrURL)
	} else {
		_ = e.DB.Query(sqlStr, cb, articleIDOrURL, articleIDOrURL)
	}
	return out, out != nil
}

func (e *Engine) GetVideoHTTP(videoID string) (map[string]any, bool) {
	var out map[string]any
	_ = e.DB.Query(
		"SELECT video_id, COALESCE(channel_id,''), COALESCE(url,''), COALESCE(title,''), COALESCE(description,''), COALESCE(duration_ms,0), COALESCE(published_at,''), COALESCE(discovered_at,''), COALESCE(transcript_status,'pending'), COALESCE(transcript_error,''), COALESCE(content_kind,'video') FROM videos WHERE video_id=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			out = map[string]any{
				"video_id":          st.ColumnText(0),
				"channel_id":        nullableAny(st.ColumnText(1)),
				"url":               st.ColumnText(2),
				"title":             st.ColumnText(3),
				"description":       nullableAny(st.ColumnText(4)),
				"duration_ms":       st.ColumnInt64(5),
				"published_at":      nullableAny(st.ColumnText(6)),
				"discovered_at":     nullableAny(st.ColumnText(7)),
				"transcript_status": st.ColumnText(8),
				"transcript_error":  nullableAny(st.ColumnText(9)),
				"content_kind":      st.ColumnText(10),
			}
			return nil
		}, videoID)
	return out, out != nil
}

// GetVideoTopicBoxesHTTP mirrors lab Python video_boxes: per transcript
// track, boxes are exposed only when box_valid=1, with chunk ranges and
// token estimates derived from chunk_spans.
func (e *Engine) GetVideoTopicBoxesHTTP(videoID string) (map[string]any, bool) {
	type spanRow struct {
		StartMS *int64 `json:"start_ms"`
		EndMS   *int64 `json:"end_ms"`
		Text    string `json:"text"`
	}
	runsOf := func(ids []int) [][2]int64 {
		seen := map[int]bool{}
		var uniq []int
		for _, id := range ids {
			if !seen[id] {
				seen[id] = true
				uniq = append(uniq, id)
			}
		}
		sort.Ints(uniq)
		var out [][2]int64
		for _, id := range uniq {
			if len(out) > 0 && int64(id) == out[len(out)-1][1]+1 {
				out[len(out)-1][1] = int64(id)
			} else {
				out = append(out, [2]int64{int64(id), int64(id)})
			}
		}
		return out
	}
	tracks := []map[string]any{}
	_ = e.DB.Query("SELECT language, is_generated, COALESCE(chunk_spans,'[]'), COALESCE(topic_boxes,''), box_valid FROM transcripts WHERE video_id=? ORDER BY is_generated, language",
		func(st *sqlite.Stmt) error {
			lang := st.ColumnText(0)
			gen := st.ColumnInt64(1) != 0
			valid := st.ColumnInt64(4) != 0
			var spans []spanRow
			_ = json.Unmarshal([]byte(st.ColumnText(2)), &spans)
			boxes := []map[string]any{}
			if valid {
				var doc struct {
					Boxes []topicBox `json:"boxes"`
				}
				if json.Unmarshal([]byte(st.ColumnText(3)), &doc) == nil {
					for _, b := range doc.Boxes {
						var ids []int
						estTokens := 0
						for _, ci := range b.Chunks {
							if ci >= 0 && ci < len(spans) {
								ids = append(ids, ci)
								estTokens += len([]rune(spans[ci].Text)) / 4
							}
						}
						ranges := [][2]any{}
						for _, r := range runsOf(ids) {
							var startMs, endMs any
							if spans[r[0]].StartMS != nil {
								startMs = *spans[r[0]].StartMS
							}
							if spans[r[1]].EndMS != nil {
								endMs = *spans[r[1]].EndMS
							}
							ranges = append(ranges, [2]any{startMs, endMs})
						}
						if ranges == nil {
							ranges = [][2]any{}
						}
						if ids == nil {
							ids = []int{}
						}
						boxes = append(boxes, map[string]any{
							"id": b.ID, "description": b.Description, "unclassified": b.Unclassified,
							"chunk_ids": ids, "est_tokens": estTokens, "ranges_ms": ranges,
						})
					}
				}
			}
			status := "pending"
			if valid {
				status = "done"
			}
			tracks = append(tracks, map[string]any{
				"language": lang, "is_generated": gen, "status": status,
				"chunk_count": len(spans), "boxes": boxes,
			})
			return nil
		}, videoID)
	if len(tracks) == 0 {
		return nil, false
	}
	return map[string]any{"video_id": videoID, "tracks": tracks}, true
}

func (e *Engine) GetChannelVideosHTTP(channelID string, limit, offset int) (map[string]any, bool) {
	var exists bool
	_ = e.DB.Query("SELECT 1 FROM youtube_channels WHERE channel_id=? LIMIT 1", func(st *sqlite.Stmt) error {
		exists = true
		return nil
	}, channelID)
	if !exists {
		return nil, false
	}
	if limit <= 0 {
		limit = 50
	}
	if limit > 100 {
		limit = 100
	}
	if offset < 0 {
		offset = 0
	}
	var total, storedCount, pendingCount, attentionCount int64
	_ = e.DB.Query(`SELECT COUNT(*),
		COALESCE(SUM(CASE WHEN COALESCE(transcript_status,'pending')='complete' THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN COALESCE(transcript_status,'pending') IN ('pending','fetching') THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN COALESCE(transcript_status,'pending') NOT IN ('complete','pending','fetching') THEN 1 ELSE 0 END),0)
		FROM videos WHERE channel_id=?`, func(st *sqlite.Stmt) error {
		total = st.ColumnInt64(0)
		storedCount = st.ColumnInt64(1)
		pendingCount = st.ColumnInt64(2)
		attentionCount = st.ColumnInt64(3)
		return nil
	}, channelID)
	hasRetryAfter := false
	_ = e.DB.Query("PRAGMA table_info(videos)", func(st *sqlite.Stmt) error {
		if st.ColumnText(1) == "retry_after" {
			hasRetryAfter = true
		}
		return nil
	})
	retryExpr := "''"
	if hasRetryAfter {
		retryExpr = "COALESCE(retry_after,'')"
	}
	items := make([]map[string]any, 0)
	_ = e.DB.Query(
		"SELECT video_id, COALESCE(title,''), COALESCE(url,''), COALESCE(published_at,''), COALESCE(transcript_status,'pending'), COALESCE(transcript_error,''), COALESCE(content_kind,'video'), "+retryExpr+" "+
			"FROM videos WHERE channel_id=? ORDER BY published_ts DESC, video_id ASC LIMIT ? OFFSET ?",
		func(st *sqlite.Stmt) error {
			items = append(items, map[string]any{
				"video_id":          st.ColumnText(0),
				"title":             st.ColumnText(1),
				"url":               st.ColumnText(2),
				"published_at":      nullableAny(st.ColumnText(3)),
				"transcript_status": st.ColumnText(4),
				"transcript_error":  nullableAny(st.ColumnText(5)),
				"content_kind":      st.ColumnText(6),
				"retry_after":       nullableAny(st.ColumnText(7)),
				"transcripts":       []map[string]any{},
			})
			return nil
		}, channelID, limit, offset)
	for _, it := range items {
		vid, _ := it["video_id"].(string)
		tracks := make([]map[string]any, 0)
		_ = e.DB.Query(
			"SELECT language, is_generated, COALESCE(content_sha256,''), COALESCE(fetched_at,''), COALESCE(content_state,'complete'), COALESCE(model_name,''), COALESCE(length(text),0) "+
				"FROM transcripts WHERE video_id=? ORDER BY language ASC, is_generated ASC",
			func(ts *sqlite.Stmt) error {
				hasVec := ts.ColumnText(5) != ""
				tracks = append(tracks, map[string]any{
					"language":        ts.ColumnText(0),
					"is_generated":    ts.ColumnInt64(1) != 0,
					"content_sha256":  nullableAny(ts.ColumnText(2)),
					"fetched_at":      nullableAny(ts.ColumnText(3)),
					"content_state":   ts.ColumnText(4),
					"has_parent_text": ts.ColumnInt64(6) > 0,
					"has_embeddings":  hasVec,
					"model_name":      nullableAny(ts.ColumnText(5)),
				})
				return nil
			}, vid)
		it["transcripts"] = tracks
	}
	return map[string]any{
		"channel_id":      channelID,
		"items":           items,
		"total":           total,
		"stored_count":    storedCount,
		"pending_count":   pendingCount,
		"attention_count": attentionCount,
		"limit":           limit,
		"offset":          offset,
	}, true
}

func (e *Engine) GetTranscriptsHTTP(videoID, language string, hasGen bool, isGen bool) (any, bool, bool) {
	sqlStr := "SELECT video_id, language, is_generated, COALESCE(content_sha256,''), COALESCE(title,''), COALESCE(text,''), cues_z, COALESCE(fetched_at,''), COALESCE(content_state,'complete'), COALESCE(model_name,''), COALESCE(topic_boxes,'[]') FROM transcripts WHERE video_id=?"
	args := []any{videoID}
	if language != "" {
		sqlStr += " AND language=?"
		args = append(args, language)
	}
	if hasGen {
		sqlStr += " AND is_generated=?"
		if isGen {
			args = append(args, 1)
		} else {
			args = append(args, 0)
		}
	}
	sqlStr += " ORDER BY language ASC, is_generated ASC"
	var tracks []map[string]any
	_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
		cuesZ := st.ColumnBlobCopy(6)
		var cues any = []any{}
		if len(cuesZ) > 0 {
			_ = json.Unmarshal([]byte(decompressZlib(cuesZ)), &cues)
		}
		var boxes any = []any{}
		_ = json.Unmarshal([]byte(st.ColumnText(10)), &boxes)
		tracks = append(tracks, map[string]any{
			"video_id":       st.ColumnText(0),
			"language":       st.ColumnText(1),
			"is_generated":   st.ColumnInt64(2) != 0,
			"content_sha256": nullableAny(st.ColumnText(3)),
			"title":          st.ColumnText(4),
			"text":           st.ColumnText(5),
			"cues":           cues,
			"fetched_at":     nullableAny(st.ColumnText(7)),
			"content_state":  st.ColumnText(8),
			"model_name":     nullableAny(st.ColumnText(9)),
			"topic_boxes":    boxes,
		})
		return nil
	}, args...)
	if len(tracks) == 0 {
		return nil, false, false
	}
	if language != "" && hasGen {
		return tracks[0], true, true
	}
	return tracks, false, true
}

func (e *Engine) ensureChannelAuthorRow(authorID string) bool {
	cid := strings.TrimPrefix(strings.TrimSpace(authorID), "youtube:")
	if cid == "" {
		return false
	}
	var chID, chName, chHandle string
	found := false
	_ = e.DB.Query("SELECT channel_id, COALESCE(name,''), COALESCE(handle,'') FROM channels WHERE channel_id=? OR 'youtube:'||channel_id=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			found = true
			chID, chName, chHandle = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2)
			return nil
		}, cid, authorID)
	if !found {
		return false
	}
	nowISO := time.Now().UTC().Format(time.RFC3339)
	_, err := e.DB.ExecArgs("INSERT OR IGNORE INTO authors(author_id,platform,handle,name,aliases,first_seen_at,last_seen_at) VALUES (?,'youtube',?,?,'[]',?,?)",
		authorID, chHandle, chName, nowISO, nowISO)
	_ = chID
	return err == nil
}

func (e *Engine) GetAuthorHTTP(authorID string) (map[string]any, bool) {
	var out map[string]any
	load := func() {
		_ = e.DB.Query(
			"SELECT author_id, COALESCE(platform,'x'), COALESCE(handle,''), COALESCE(name,''), COALESCE(aliases,'[]') FROM authors WHERE author_id=? LIMIT 1",
			func(st *sqlite.Stmt) error {
				var aliases []string
				_ = json.Unmarshal([]byte(st.ColumnText(4)), &aliases)
				if aliases == nil {
					aliases = []string{}
				}
				out = map[string]any{
					"author_id": st.ColumnText(0),
					"platform":  st.ColumnText(1),
					"handle":    nullableAny(st.ColumnText(2)),
					"name":      nullableAny(st.ColumnText(3)),
					"aliases":   aliases,
				}
				return nil
			}, authorID)
	}
	load()
	if out == nil && e.ensureChannelAuthorRow(authorID) {
		load()
	}
	return out, out != nil
}

func (e *Engine) UpdateAuthorAliasesHTTP(authorID string, aliases []string) ([]string, bool) {
	var exists bool
	_ = e.DB.Query("SELECT 1 FROM authors WHERE author_id=? LIMIT 1", func(st *sqlite.Stmt) error {
		exists = true
		return nil
	}, authorID)
	if !exists {
		if !e.ensureChannelAuthorRow(authorID) {
			return nil, false
		}
	}
	if aliases == nil {
		aliases = []string{}
	}
	enc, _ := json.Marshal(aliases)
	_, err := e.DB.ExecArgs("UPDATE authors SET aliases=? WHERE author_id=?", string(enc), authorID)
	if err != nil {
		return nil, false
	}
	return aliases, true
}

func (e *Engine) GetRejectedPostsHTTP(verdict string, limit, offset int) map[string]any {
	if limit < 1 {
		limit = 50
	}
	if limit > 200 {
		limit = 200
	}
	if offset < 0 {
		offset = 0
	}
	cond := "ai_class IN ('ad','story')"
	var args []any
	if verdict == "ad" || verdict == "story" {
		cond = "ai_class = ?"
		args = append(args, verdict)
	}
	var total int64
	_ = e.DB.Query("SELECT COUNT(*) FROM tweets WHERE "+cond, func(st *sqlite.Stmt) error {
		total = st.ColumnInt64(0)
		return nil
	}, args...)
	items := make([]map[string]any, 0)
	qArgs := append(append([]any{}, args...), limit, offset)
	_ = e.DB.Query(
		"SELECT tweet_id, COALESCE(url,''), COALESCE(author_handle,''), COALESCE(author_name,''), COALESCE(posted_at,''), COALESCE(ai_class,''), COALESCE(ai_summary,''), COALESCE(clean_text, raw_text, '') "+
			"FROM tweets WHERE "+cond+" ORDER BY ai_done_at DESC LIMIT ? OFFSET ?",
		func(st *sqlite.Stmt) error {
			items = append(items, map[string]any{
				"tweet_id":      st.ColumnText(0),
				"url":           st.ColumnText(1),
				"author_handle": nullableAny(st.ColumnText(2)),
				"author_name":   nullableAny(st.ColumnText(3)),
				"posted_at":     nullableAny(st.ColumnText(4)),
				"verdict":       st.ColumnText(5),
				"reason":        nullableAny(st.ColumnText(6)),
				"text":          nullableAny(st.ColumnText(7)),
			})
			return nil
		}, qArgs...)
	return map[string]any{"total": total, "items": items}
}

// watchlistSQL returns an AND-clause restricting author_handle to the configured X watchlist
// when the watchlist table is non-empty. Pass "" for unqualified author_handle or a table alias like "t".
func (e *Engine) watchlistSQL(alias string) string {
	if e == nil || e.DB == nil {
		return ""
	}
	var wlCount int64
	_ = e.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	if wlCount == 0 {
		return ""
	}
	col := "author_handle"
	if alias != "" {
		col = alias + ".author_handle"
	}
	return " AND lower(ltrim(COALESCE(" + col + ",''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
}

// formatQuotedTweetSection fetches and formats a quoted tweet's text and Vision LLM media analysis.
func (e *Engine) formatQuotedTweetSection(quoteID string) string {
	if e == nil || e.DB == nil || strings.TrimSpace(quoteID) == "" {
		return ""
	}
	var qHandle, qName, qPosted, qText string
	found := false
	_ = e.DB.Query("SELECT COALESCE(author_handle,''), COALESCE(author_name,''), COALESCE(posted_at,''), COALESCE(NULLIF(clean_text,''), raw_text, '') FROM tweets WHERE tweet_id=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			found = true
			qHandle, qName, qPosted, qText = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2), st.ColumnText(3)
			return nil
		}, quoteID)
	if !found {
		return ""
	}
	who := strings.TrimPrefix(strings.TrimSpace(qHandle), "@")
	if who == "" {
		who = strings.TrimSpace(qName)
	}
	if who == "" {
		who = "unknown"
	}
	qMedia := e.FormatQuotedMediaSection(quoteID)
	return fmt.Sprintf("\n\n[Quoted @%s | %s | tweet:%s]\n%s%s", who, formatDateStr(qPosted), quoteID, strings.TrimSpace(qText), qMedia)
}

// formatReplyParentLine fetches the parent tweet for a reply and formats a concise
// context line to prepend above the reply body in Pull and ReadSource.
func (e *Engine) formatReplyParentLine(replyID string) string {
	if e == nil || e.DB == nil || strings.TrimSpace(replyID) == "" {
		return ""
	}
	var pHandle, pName, pText string
	found := false
	_ = e.DB.Query(
		"SELECT COALESCE(author_handle,''), COALESCE(author_name,''), COALESCE(NULLIF(clean_text,''), raw_text, '') FROM tweets WHERE tweet_id=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			found = true
			pHandle, pName, pText = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2)
			return nil
		}, replyID,
	)
	if !found {
		return ""
	}
	who := strings.TrimPrefix(strings.TrimSpace(pHandle), "@")
	if who == "" {
		who = strings.TrimSpace(pName)
	}
	if who == "" {
		who = "unknown"
	}
	excerpt := truncateOneLine(pText, 220)
	if excerpt == "" {
		return ""
	}
	return fmt.Sprintf("Replying to @%s: %q\n\n", who, excerpt)
}
