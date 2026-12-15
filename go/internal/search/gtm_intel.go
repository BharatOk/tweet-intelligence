package search

import (
	"fmt"
	"sort"
	"strings"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// CompareExperts produces a single-call side-by-side GTM comparison showing what
// different watched experts say about one topic across X posts, X articles,
// Vision LLM visual frameworks, and YouTube videos.
func (e *Engine) CompareExperts(topic string, authorsCSV string, days int, limit int) string {
	q := strings.TrimSpace(topic)
	if q == "" {
		return "Provide a topic to compare across experts (e.g. 'cold email deliverability' or 'Clay waterfall enrichment')."
	}
	if limit <= 0 {
		limit = 6
	}
	if limit > 12 {
		limit = 12
	}
	tokens := extractQueryTokens(q, 8)
	if len(tokens) == 0 {
		return fmt.Sprintf("Topic %q has no searchable keywords.", q)
	}

	var authorFilter map[string]bool
	if strings.TrimSpace(authorsCSV) != "" {
		authorFilter = make(map[string]bool)
		for _, part := range strings.Split(authorsCSV, ",") {
			a := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(part), "@"))
			if a != "" {
				authorFilter[a] = true
			}
		}
	}

	var cutoff int64
	if days > 0 {
		cutoff = time.Now().Unix() - int64(days)*86400
	}

	var wlCount int64
	_ = e.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlSQL := ""
	if wlCount > 0 {
		wlSQL = " AND lower(ltrim(COALESCE(t.author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
	}

	type expertHit struct {
		ref     string
		kind    string
		date    string
		ts      int64
		likes   int64
		text    string
		matches int
		vision  bool
	}
	byExpert := make(map[string][]expertHit)
	displayName := make(map[string]string)

	// 1. Search X posts (with Vision LLM summaries joined when available)
	var orConds []string
	var args []any
	for _, tok := range tokens {
		pat := "%" + tok + "%"
		orConds = append(orConds, "(LOWER(COALESCE(t.ai_summary,'')) LIKE ? OR LOWER(COALESCE(t.clean_text,'')) LIKE ? OR LOWER(COALESCE(t.raw_text,'')) LIKE ?)")
		args = append(args, pat, pat, pat)
	}
	where := "WHERE (" + strings.Join(orConds, " OR ") + ") AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story')" + wlSQL
	if cutoff > 0 {
		where += " AND COALESCE(t.posted_ts,0) >= ?"
		args = append(args, cutoff)
	}
	args = append(args, 250)
	_ = e.DB.Query(`SELECT t.tweet_id, LTRIM(COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), '@'),
	                       COALESCE(t.author_name,''), COALESCE(t.posted_ts,0), COALESCE(t.likes,0),
	                       COALESCE(NULLIF(t.ai_summary,''), NULLIF(t.clean_text,''), t.raw_text, '')
	                FROM tweets t `+where+` ORDER BY COALESCE(t.posted_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			handle := strings.TrimSpace(st.ColumnText(1))
			key := strings.ToLower(handle)
			if authorFilter != nil && !authorFilter[key] {
				return nil
			}
			body := strings.TrimSpace(st.ColumnText(5))
			mc := countTokenHits(strings.ToLower(body), tokens)
			if len(tokens) >= 2 && mc < 2 {
				return nil
			}
			if mc == 0 {
				return nil
			}
			if displayName[key] == "" {
				name := strings.TrimSpace(st.ColumnText(2))
				if name != "" && !strings.EqualFold(name, handle) {
					displayName[key] = fmt.Sprintf("%s (@%s)", name, handle)
				} else {
					displayName[key] = "@" + handle
				}
			}
			byExpert[key] = append(byExpert[key], expertHit{
				ref: "tweet:" + st.ColumnText(0), kind: "X post", date: formatDay(st.ColumnInt64(3)),
				ts: st.ColumnInt64(3), likes: st.ColumnInt64(4), text: truncateOneLine(body, 220), matches: mc,
			})
			return nil
		}, args...)

	// 2. Search Vision LLM image analyses for the same topic
	var vConds []string
	var vArgs []any
	for _, tok := range tokens {
		pat := "%" + tok + "%"
		vConds = append(vConds, "(LOWER(COALESCE(m.vision_summary,'')) LIKE ? OR LOWER(COALESCE(m.ocr_text,'')) LIKE ?)")
		vArgs = append(vArgs, pat, pat)
	}
	vWhere := "WHERE (" + strings.Join(vConds, " OR ") + ") AND COALESCE(t.ai_class,'keep') != 'ad'" + wlSQL
	if cutoff > 0 {
		vWhere += " AND COALESCE(t.posted_ts,0) >= ?"
		vArgs = append(vArgs, cutoff)
	}
	vArgs = append(vArgs, 150)
	_ = e.DB.Query(`SELECT m.tweet_id, LTRIM(COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), '@'),
	                       COALESCE(t.author_name,''), COALESCE(t.posted_ts,0), COALESCE(t.likes,0),
	                       COALESCE(NULLIF(m.vision_summary,''), m.ocr_text, '')
	                FROM tweet_media m JOIN tweets t ON t.tweet_id=m.tweet_id `+vWhere+` ORDER BY COALESCE(t.posted_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			handle := strings.TrimSpace(st.ColumnText(1))
			key := strings.ToLower(handle)
			if authorFilter != nil && !authorFilter[key] {
				return nil
			}
			vis := strings.TrimSpace(st.ColumnText(5))
			mc := countTokenHits(strings.ToLower(vis), tokens)
			if len(tokens) >= 2 && mc < 2 {
				return nil
			}
			if mc == 0 {
				return nil
			}
			if displayName[key] == "" {
				displayName[key] = "@" + handle
			}
			byExpert[key] = append(byExpert[key], expertHit{
				ref: "tweet:" + st.ColumnText(0), kind: "X visual", date: formatDay(st.ColumnInt64(3)),
				ts: st.ColumnInt64(3), likes: st.ColumnInt64(4), text: "[vision] " + truncateOneLine(vis, 210), matches: mc + 1, vision: true,
			})
			return nil
		}, vArgs...)

	// 3. Search X Articles
	var aConds []string
	var aArgs []any
	for _, tok := range tokens {
		pat := "%" + tok + "%"
		aConds = append(aConds, "(LOWER(COALESCE(title,'')) LIKE ? OR LOWER(COALESCE(ai_summary,'')) LIKE ? OR LOWER(COALESCE(text,'')) LIKE ?)")
		aArgs = append(aArgs, pat, pat, pat)
	}
	aWhere := "WHERE (" + strings.Join(aConds, " OR ") + ")" + e.watchlistSQL("")
	if cutoff > 0 {
		aWhere += " AND COALESCE(published_ts,0) >= ?"
		aArgs = append(aArgs, cutoff)
	}
	aArgs = append(aArgs, 60)
	_ = e.DB.Query(`SELECT article_id, LTRIM(COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), '@'),
	                       COALESCE(author_name,''), COALESCE(published_ts,0), COALESCE(title,''),
	                       COALESCE(NULLIF(ai_summary,''), NULLIF(text,''), raw_text, '')
	                FROM articles `+aWhere+` ORDER BY COALESCE(published_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			handle := strings.TrimSpace(st.ColumnText(1))
			key := strings.ToLower(handle)
			if authorFilter != nil && !authorFilter[key] {
				return nil
			}
			blob := strings.ToLower(st.ColumnText(4) + " " + st.ColumnText(5))
			mc := countTokenHits(blob, tokens)
			if len(tokens) >= 2 && mc < 2 {
				return nil
			}
			if mc == 0 {
				return nil
			}
			if displayName[key] == "" {
				displayName[key] = "@" + handle
			}
			byExpert[key] = append(byExpert[key], expertHit{
				ref: "article:" + st.ColumnText(0), kind: "X article", date: formatDay(st.ColumnInt64(3)),
				ts: st.ColumnInt64(3), text: fmt.Sprintf("%q — %s", st.ColumnText(4), truncateOneLine(st.ColumnText(5), 180)), matches: mc + 1,
			})
			return nil
		}, aArgs...)

	// 4. Search YouTube videos
	var yConds []string
	var yArgs []any
	for _, tok := range tokens {
		pat := "%" + tok + "%"
		yConds = append(yConds, "(LOWER(COALESCE(v.title,'')) LIKE ? OR LOWER(COALESCE(tr.text,'')) LIKE ?)")
		yArgs = append(yArgs, pat, pat)
	}
	yWhere := "WHERE (" + strings.Join(yConds, " OR ") + ") AND COALESCE(y.enabled,1)=1"
	if cutoff > 0 {
		yWhere += " AND COALESCE(v.published_ts,0) >= ?"
		yArgs = append(yArgs, cutoff)
	}
	yArgs = append(yArgs, 60)
	_ = e.DB.Query(`SELECT v.video_id, COALESCE(NULLIF(y.name,''), NULLIF(y.handle,''), v.channel_id),
	                       COALESCE(v.published_ts,0), COALESCE(v.title,''), COALESCE(y.handle,'')
	                FROM videos v
	                LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id
	                LEFT JOIN transcripts tr ON tr.video_id=v.video_id `+yWhere+`
	                GROUP BY v.video_id ORDER BY COALESCE(v.published_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			ch := strings.TrimSpace(st.ColumnText(1))
			if ch == "" {
				return nil
			}
			ytHandle := strings.TrimSpace(st.ColumnText(4))
			// Unify YouTube creator with matching X watched expert (curated map first, then handle/name overlap).
			normCh := compactAlphaNum(ch)
			key := "yt:" + strings.ToLower(ch)
			if mappedX, _, ok := CuratedXForYT(ytHandle); ok {
				if _, exists := displayName[mappedX]; exists {
					key = mappedX
				}
			}
			if strings.HasPrefix(key, "yt:") {
				for xk, xLbl := range displayName {
					if strings.HasPrefix(xk, "yt:") {
						continue
					}
					if normCh != "" && (compactAlphaNum(xk) == normCh || strings.Contains(compactAlphaNum(xLbl), normCh) || strings.Contains(normCh, compactAlphaNum(xk))) {
						key = xk
						break
					}
				}
			}
			if authorFilter != nil && !authorFilter[strings.ToLower(ch)] && !authorFilter[key] {
				return nil
			}
			title := strings.TrimSpace(st.ColumnText(3))
			mc := countTokenHits(strings.ToLower(title), tokens)
			if mc == 0 {
				mc = 1
			}
			if displayName[key] == "" {
				displayName[key] = ch + " (YouTube)"
			} else if !strings.HasPrefix(key, "yt:") && !strings.Contains(displayName[key], "+ YouTube") {
				displayName[key] = displayName[key] + " + YouTube"
			}
			byExpert[key] = append(byExpert[key], expertHit{
				ref: "youtube:" + st.ColumnText(0), kind: "YouTube", date: formatDay(st.ColumnInt64(2)),
				ts: st.ColumnInt64(2), text: truncateOneLine(title, 200), matches: mc,
			})
			return nil
		}, yArgs...)

	if len(byExpert) == 0 {
		return fmt.Sprintf("No watched experts matched %q. Try broader terms or call search(queries=[%q]).", q, q)
	}

	type expertGroup struct {
		key      string
		label    string
		hits     []expertHit
		topMatch int
		total    int
	}
	var groups []expertGroup
	for k, hits := range byExpert {
		// Dedupe by ref keeping highest match score
		seenRef := make(map[string]int)
		var dedup []expertHit
		for _, h := range hits {
			if idx, ok := seenRef[h.ref]; ok {
				if h.matches > dedup[idx].matches {
					dedup[idx] = h
				}
			} else {
				seenRef[h.ref] = len(dedup)
				dedup = append(dedup, h)
			}
		}
		sort.Slice(dedup, func(i, j int) bool {
			if dedup[i].matches != dedup[j].matches {
				return dedup[i].matches > dedup[j].matches
			}
			if dedup[i].likes != dedup[j].likes {
				return dedup[i].likes > dedup[j].likes
			}
			return dedup[i].ts > dedup[j].ts
		})
		groups = append(groups, expertGroup{
			key: k, label: displayName[k], hits: dedup, topMatch: dedup[0].matches, total: len(dedup),
		})
	}
	sort.Slice(groups, func(i, j int) bool {
		if groups[i].topMatch != groups[j].topMatch {
			return groups[i].topMatch > groups[j].topMatch
		}
		if groups[i].total != groups[j].total {
			return groups[i].total > groups[j].total
		}
		return groups[i].label < groups[j].label
	})
	// Ensure multi-video cross-platform YouTube representation when matching YouTube creators exist
	if len(groups) > limit {
		top := append([]expertGroup(nil), groups[:limit]...)
		ytInTop := 0
		for _, g := range top {
			for _, h := range g.hits {
				if h.kind == "YouTube" {
					ytInTop++
					break
				}
			}
		}
		targetYT := 1
		if limit >= 4 {
			targetYT = 2
		}
		if ytInTop < targetYT && limit >= 2 {
			replaceIdx := limit - 1
			for _, g := range groups[limit:] {
				if ytInTop >= targetYT || replaceIdx < 1 {
					break
				}
				hasYTHit := strings.HasPrefix(g.key, "yt:") || strings.Contains(g.label, "YouTube")
				if !hasYTHit {
					continue
				}
				// Don't overwrite an existing YouTube slot in top
				for replaceIdx >= 1 {
					isYT := strings.HasPrefix(top[replaceIdx].key, "yt:") || strings.Contains(top[replaceIdx].label, "YouTube")
					if !isYT {
						break
					}
					replaceIdx--
				}
				if replaceIdx >= 1 {
					top[replaceIdx] = g
					ytInTop++
					replaceIdx--
				}
			}
		}
		groups = top
	}

	var b strings.Builder
	win := "all time"
	if days > 0 {
		win = fmt.Sprintf("last %d days", days)
	}
	b.WriteString(fmt.Sprintf("EXPERT COMPARISON: %q | %d experts matched | window: %s\n", q, len(groups), win))
	for i, g := range groups {
		b.WriteString(fmt.Sprintf("\n%d. %s (%d matching items)\n", i+1, g.label, g.total))
		// Show up to 3 items per expert, reserving 1 slot for a YouTube hit if unified expert has one
		var picked []expertHit
		var ytHit *expertHit
		for idx := range g.hits {
			if g.hits[idx].kind == "YouTube" {
				ytHit = &g.hits[idx]
				break
			}
		}
		for _, h := range g.hits {
			if len(picked) >= 3 {
				break
			}
			picked = append(picked, h)
		}
		if ytHit != nil && len(picked) == 3 {
			seenYT := false
			for _, p := range picked {
				if p.kind == "YouTube" {
					seenYT = true
					break
				}
			}
			if !seenYT {
				picked[2] = *ytHit
			}
		}
		for _, h := range picked {
			b.WriteString(fmt.Sprintf("   - [%s | %s] %s | ref: %s\n", h.kind, h.date, h.text, h.ref))
		}
	}
	b.WriteString("\nNext: call pull(refs=[...]) to inspect full posts/transcripts/images, or expert_dossier(author=...) to go deep on one creator.")
	return b.String()
}

// PlaybookSynthesis builds a token-budgeted, cross-platform GTM playbook pack
// for one topic across X posts, Vision LLM chart/dashboard analyses, X articles,
// and YouTube topic boxes.
func (e *Engine) PlaybookSynthesis(topic string, days int, maxTokens int) string {
	q := strings.TrimSpace(topic)
	if q == "" {
		return "Provide a GTM topic to synthesize a playbook for (e.g. 'cold email deliverability' or 'outbound Clay enrichment')."
	}
	if maxTokens <= 0 {
		maxTokens = 3500
	}
	if maxTokens > 12000 {
		maxTokens = 12000
	}
	tokens := extractQueryTokens(q, 8)
	if len(tokens) == 0 {
		return fmt.Sprintf("Topic %q has no searchable keywords.", q)
	}
	var cutoff int64
	if days > 0 {
		cutoff = time.Now().Unix() - int64(days)*86400
	}

	var wlCount int64
	_ = e.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlSQL := ""
	if wlCount > 0 {
		wlSQL = " AND lower(ltrim(COALESCE(t.author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
	}

	var b strings.Builder
	usedTokens := 0
	writeLine := func(s string) bool {
		t := estTokens(s)
		if usedTokens+t > maxTokens {
			return false
		}
		b.WriteString(s)
		usedTokens += t
		return true
	}

	win := "all time"
	if days > 0 {
		win = fmt.Sprintf("last %d days", days)
	}
	writeLine(fmt.Sprintf("GTM PLAYBOOK SYNTHESIS: %q | window: %s | budget: ~%d tok\n", q, win, maxTokens))

	// Section 1: Core X Tactics (watchlist-pure)
	var xLines []string
	var orConds []string
	var args []any
	for _, tok := range tokens {
		pat := "%" + tok + "%"
		orConds = append(orConds, "(LOWER(COALESCE(t.ai_summary,'')) LIKE ? OR LOWER(COALESCE(t.clean_text,'')) LIKE ? OR LOWER(COALESCE(t.raw_text,'')) LIKE ?)")
		args = append(args, pat, pat, pat)
	}
	where := "WHERE (" + strings.Join(orConds, " OR ") + ") AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story')" + wlSQL
	if cutoff > 0 {
		where += " AND COALESCE(t.posted_ts,0) >= ?"
		args = append(args, cutoff)
	}
	args = append(args, 200)
	type xRow struct {
		ref, author, date, body string
		likes                   int64
		score                   int
	}
	var xRows []xRow
	_ = e.DB.Query(`SELECT t.tweet_id, LTRIM(COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), '@'),
	                       COALESCE(t.posted_ts,0), COALESCE(t.likes,0),
	                       COALESCE(NULLIF(t.ai_summary,''), NULLIF(t.clean_text,''), t.raw_text, '')
	                FROM tweets t `+where+` ORDER BY COALESCE(t.likes,0) DESC, COALESCE(t.posted_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			body := strings.TrimSpace(st.ColumnText(4))
			mc := countTokenHits(strings.ToLower(body), tokens)
			if len(tokens) >= 2 && mc < 2 {
				return nil
			}
			if mc == 0 {
				return nil
			}
			xRows = append(xRows, xRow{
				ref: "tweet:" + st.ColumnText(0), author: "@" + st.ColumnText(1),
				date: formatDay(st.ColumnInt64(2)), likes: st.ColumnInt64(3),
				body: truncateOneLine(body, 260), score: mc,
			})
			return nil
		}, args...)
	sort.Slice(xRows, func(i, j int) bool {
		if xRows[i].score != xRows[j].score {
			return xRows[i].score > xRows[j].score
		}
		return xRows[i].likes > xRows[j].likes
	})
	for i := 0; i < len(xRows) && i < 8; i++ {
		r := xRows[i]
		xLines = append(xLines, fmt.Sprintf("- [%s | %s | %d likes] %s | ref: %s\n", r.author, r.date, r.likes, r.body, r.ref))
	}
	if len(xLines) > 0 {
		writeLine("\n== 1. Core X Tactics (Watched Experts) ==\n")
		for _, ln := range xLines {
			if !writeLine(ln) {
				break
			}
		}
	}

	// Section 2: Visual / Chart / Dashboard Frameworks (Vision LLM)
	visHits := e.mediaManifestHits(q, "", days, 6)
	if len(visHits) > 0 {
		writeLine("\n== 2. Visual, Chart & Dashboard Evidence (Vision LLM) ==\n")
		for _, vh := range visHits {
			if !writeLine(fmt.Sprintf("- [%s | %s | rel %.2f] %s | ref: %s\n", vh.Author, vh.Date, vh.Rel, vh.Desc, vh.Ref)) {
				break
			}
		}
	}

	// Section 3: Deep-Dive X Articles
	var artLines []string
	var aConds []string
	var aArgs []any
	for _, tok := range tokens {
		pat := "%" + tok + "%"
		aConds = append(aConds, "(LOWER(COALESCE(title,'')) LIKE ? OR LOWER(COALESCE(ai_summary,'')) LIKE ? OR LOWER(COALESCE(text,'')) LIKE ?)")
		aArgs = append(aArgs, pat, pat, pat)
	}
	aWhere := "WHERE (" + strings.Join(aConds, " OR ") + ")" + e.watchlistSQL("")
	if cutoff > 0 {
		aWhere += " AND COALESCE(published_ts,0) >= ?"
		aArgs = append(aArgs, cutoff)
	}
	aArgs = append(aArgs, 20)
	_ = e.DB.Query(`SELECT article_id, LTRIM(COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), '@'),
	                       COALESCE(published_ts,0), COALESCE(title,''), COALESCE(NULLIF(ai_summary,''), NULLIF(text,''), '')
	                FROM articles `+aWhere+` ORDER BY COALESCE(published_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			blob := strings.ToLower(st.ColumnText(3) + " " + st.ColumnText(4))
			mc := countTokenHits(blob, tokens)
			if len(tokens) >= 2 && mc < 2 {
				return nil
			}
			if mc == 0 {
				return nil
			}
			artLines = append(artLines, fmt.Sprintf("- [@%s | %s] %q — %s | ref: article:%s\n",
				st.ColumnText(1), formatDay(st.ColumnInt64(2)), st.ColumnText(3), truncateOneLine(st.ColumnText(4), 200), st.ColumnText(0)))
			return nil
		}, aArgs...)
	if len(artLines) > 0 {
		writeLine("\n== 3. Deep-Dive X Articles ==\n")
		for i := 0; i < len(artLines) && i < 5; i++ {
			if !writeLine(artLines[i]) {
				break
			}
		}
	}

	// Section 4: YouTube Video Playbooks
	var ytLines []string
	var yConds []string
	var yArgs []any
	for _, tok := range tokens {
		pat := "%" + tok + "%"
		yConds = append(yConds, "(LOWER(COALESCE(v.title,'')) LIKE ? OR LOWER(COALESCE(tr.text,'')) LIKE ?)")
		yArgs = append(yArgs, pat, pat)
	}
	yWhere := "WHERE (" + strings.Join(yConds, " OR ") + ") AND COALESCE(y.enabled,1)=1"
	if cutoff > 0 {
		yWhere += " AND COALESCE(v.published_ts,0) >= ?"
		yArgs = append(yArgs, cutoff)
	}
	yArgs = append(yArgs, 15)
	boxSel := "''"
	if e.hasTranscriptTopicBoxesCol() {
		boxSel = "COALESCE(MAX(CASE WHEN tr.box_valid=1 THEN tr.topic_boxes END), '')"
	}
	_ = e.DB.Query(`SELECT v.video_id, COALESCE(NULLIF(y.name,''), v.channel_id), COALESCE(v.published_ts,0), COALESCE(v.title,''), `+boxSel+`
	                FROM videos v
	                LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id
	                LEFT JOIN transcripts tr ON tr.video_id=v.video_id `+yWhere+`
	                GROUP BY v.video_id ORDER BY COALESCE(v.published_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			_, topDesc := extractTopicBoxStats(st.ColumnText(4))
			topicSuffix := ""
			if topDesc != "" {
				topicSuffix = " — [Topic: " + truncateOneLine(topDesc, 140) + "]"
			}
			ytLines = append(ytLines, fmt.Sprintf("- [%s | %s] %s%s | ref: youtube:%s\n",
				st.ColumnText(1), formatDay(st.ColumnInt64(2)), truncateOneLine(st.ColumnText(3), 180), topicSuffix, st.ColumnText(0)))
			return nil
		}, yArgs...)
	if len(ytLines) > 0 {
		writeLine("\n== 4. YouTube Playbooks ==\n")
		for i := 0; i < len(ytLines) && i < 5; i++ {
			if !writeLine(ytLines[i]) {
				break
			}
		}
	}

	if len(xLines) == 0 && len(visHits) == 0 && len(artLines) == 0 && len(ytLines) == 0 {
		return fmt.Sprintf("No playbook evidence found for %q in %s. Try broadening keywords or removing the day window.", q, win)
	}
	writeLine("\nNext: call pull(refs=[...]) on the top refs above to read full verbatim posts, Vision LLM chart extractions, and video topic boxes; call pin_item(ref=...) to save winning tactics.")
	return b.String()
}

// TrendingTopics produces a one-call GTM Radar summarizing the hottest themes,
// most active watched experts, top-engaged posts, and newest Vision LLM visual
// frameworks over the last N days.
func (e *Engine) TrendingTopics(days int, limit int) string {
	if days <= 0 {
		days = 7
	}
	if days > 90 {
		days = 90
	}
	if limit <= 0 {
		limit = 8
	}
	if limit > 20 {
		limit = 20
	}
	cutoff := time.Now().Unix() - int64(days)*86400

	var wlCount int64
	_ = e.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlSQL := ""
	if wlCount > 0 {
		wlSQL = " AND lower(ltrim(COALESCE(author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
	}

	freq := make(map[string]int)
	authorCounts := make(map[string]int)
	type topPost struct {
		ref, author, date, text string
		likes                   int64
	}
	var posts []topPost
	totalRecent := 0
	_ = e.DB.Query(`SELECT tweet_id, LTRIM(COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), '@'),
	                       COALESCE(posted_ts,0), COALESCE(likes,0),
	                       COALESCE(NULLIF(ai_summary,''), NULLIF(clean_text,''), raw_text, '')
	                FROM tweets
	                WHERE COALESCE(posted_ts,0) >= ? AND COALESCE(ai_class,'keep') NOT IN ('ad','story')`+wlSQL+`
	                ORDER BY COALESCE(likes,0) DESC, COALESCE(posted_ts,0) DESC LIMIT 300`,
		func(st *sqlite.Stmt) error {
			totalRecent++
			author := "@" + st.ColumnText(1)
			authorCounts[author]++
			txt := st.ColumnText(4)
			seen := make(map[string]bool)
			toks := extractQueryTokens(txt, 25)
			var cleanToks []string
			for _, tok := range toks {
				if len(tok) < 4 || clusterFiller[tok] || isAllDigits(tok) {
					continue
				}
				cleanToks = append(cleanToks, tok)
				if !seen[tok] {
					seen[tok] = true
					freq[tok]++
				}
			}
			for i := 0; i+1 < len(cleanToks); i++ {
				bg := cleanToks[i] + " " + cleanToks[i+1]
				if !seen[bg] {
					seen[bg] = true
					freq[bg]++
				}
			}
			if len(posts) < limit {
				posts = append(posts, topPost{
					ref: "tweet:" + st.ColumnText(0), author: author,
					date: formatDay(st.ColumnInt64(2)), likes: st.ColumnInt64(3),
					text: truncateOneLine(txt, 200),
				})
			}
			return nil
		}, cutoff)

	type kv struct {
		k string
		v int
	}
	var themes []kv
	for k, v := range freq {
		if v >= 2 {
			themes = append(themes, kv{k, v})
		}
	}
	sort.Slice(themes, func(i, j int) bool {
		if themes[i].v != themes[j].v {
			return themes[i].v > themes[j].v
		}
		return themes[i].k < themes[j].k
	})
	var activeExperts []kv
	for k, v := range authorCounts {
		activeExperts = append(activeExperts, kv{k, v})
	}
	sort.Slice(activeExperts, func(i, j int) bool {
		if activeExperts[i].v != activeExperts[j].v {
			return activeExperts[i].v > activeExperts[j].v
		}
		return activeExperts[i].k < activeExperts[j].k
	})

	var b strings.Builder
	b.WriteString(fmt.Sprintf("GTM TRENDING RADAR (last %d days) | %d keep posts from %d watched experts\n", days, totalRecent, len(activeExperts)))

	// Compute prior-30d baseline to flag genuine surge lift (↑Nx)
	baseFreq := make(map[string]int)
	baseStart := cutoff - 30*86400
	_ = e.DB.Query(`SELECT COALESCE(NULLIF(ai_summary,''), NULLIF(clean_text,''), raw_text, '')
	                FROM tweets
	                WHERE COALESCE(posted_ts,0) >= ? AND COALESCE(posted_ts,0) < ? AND COALESCE(ai_class,'keep') NOT IN ('ad','story')`+wlSQL+`
	                LIMIT 400`,
		func(st *sqlite.Stmt) error {
			seen := make(map[string]bool)
			var ct []string
			for _, tok := range extractQueryTokens(st.ColumnText(0), 25) {
				if len(tok) < 4 || clusterFiller[tok] || isAllDigits(tok) {
					continue
				}
				ct = append(ct, tok)
				if !seen[tok] {
					seen[tok] = true
					baseFreq[tok]++
				}
			}
			for i := 0; i+1 < len(ct); i++ {
				bg := ct[i] + " " + ct[i+1]
				if !seen[bg] {
					seen[bg] = true
					baseFreq[bg]++
				}
			}
			return nil
		}, baseStart, cutoff)
	if len(themes) > 0 {
		var tParts []string
		for i := 0; i < len(themes) && i < 12; i++ {
			curRate := float64(themes[i].v) / float64(days)
			baseRate := float64(baseFreq[themes[i].k]) / 30.0
			if baseRate > 0 && curRate/baseRate >= 1.5 {
				tParts = append(tParts, fmt.Sprintf("%s (%d, ↑%.1fx)", themes[i].k, themes[i].v, curRate/baseRate))
			} else {
				tParts = append(tParts, fmt.Sprintf("%s (%d)", themes[i].k, themes[i].v))
			}
		}
		b.WriteString("\n== Hottest Themes ==\n- " + strings.Join(tParts, " · ") + "\n")
	}

	if len(activeExperts) > 0 {
		var eParts []string
		for i := 0; i < len(activeExperts) && i < 10; i++ {
			eParts = append(eParts, fmt.Sprintf("%s (%d)", activeExperts[i].k, activeExperts[i].v))
		}
		b.WriteString("\n== Most Active Watched Experts ==\n- " + strings.Join(eParts, " · ") + "\n")
	}

	if len(posts) > 0 {
		b.WriteString("\n== Highest-Signal Posts ==\n")
		for _, p := range posts {
			b.WriteString(fmt.Sprintf("- [%s | %s | %d likes] %s | ref: %s\n", p.author, p.date, p.likes, p.text, p.ref))
		}
	}

	// Latest Vision LLM highlights in window
	var visLines []string
	_ = e.DB.Query(`SELECT m.tweet_id, LTRIM(COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), '@'),
	                       COALESCE(t.posted_ts,0), COALESCE(m.vision_summary,'')
	                FROM tweet_media m JOIN tweets t ON t.tweet_id=m.tweet_id
	                WHERE COALESCE(m.vision_summary,'')!='' AND COALESCE(t.ai_class,'keep') != 'ad' AND COALESCE(t.posted_ts,0) >= ?`+
		strings.ReplaceAll(wlSQL, "author_handle", "t.author_handle")+`
	                ORDER BY COALESCE(t.posted_ts,0) DESC LIMIT 5`,
		func(st *sqlite.Stmt) error {
			visLines = append(visLines, fmt.Sprintf("- [@%s | %s] %s | ref: tweet:%s\n",
				st.ColumnText(1), formatDay(st.ColumnInt64(2)), truncateOneLine(st.ColumnText(3), 180), st.ColumnText(0)))
			return nil
		}, cutoff)
	if len(visLines) > 0 {
		b.WriteString("\n== Recent Visual & Chart Highlights (Vision LLM) ==\n")
		for _, ln := range visLines {
			b.WriteString(ln)
		}
	}

	b.WriteString("\nNext: call compare_experts(topic=...) or playbook_synthesis(topic=...) on any hot theme above.")
	return b.String()
}

func extractQueryTokens(q string, maxToks int) []string {
	words := strings.Fields(strings.ToLower(q))
	var tokens []string
	seen := make(map[string]bool)
	for _, w := range words {
		w = strings.Trim(w, `"'.,;:!?()[]{}<>/-#`)
		if len(w) < 2 || stopWords[w] || seen[w] {
			continue
		}
		seen[w] = true
		tokens = append(tokens, w)
		if maxToks > 0 && len(tokens) >= maxToks {
			break
		}
	}
	return tokens
}

func countTokenHits(lowerBlob string, tokens []string) int {
	n := 0
	for _, tok := range tokens {
		if strings.Contains(lowerBlob, tok) {
			n++
		}
	}
	return n
}


// CampaignDiagnose decomposes a GTM campaign symptom (e.g. "0.6% cold email reply rate")
// into 4 diagnostic dimensions (Deliverability & Infra, Targeting & List Enrichment,
// Copy/Offer/CTA, and Visual Benchmarks) from watched experts.
func (e *Engine) CampaignDiagnose(symptom string, niche string, days int) string {
	sym := strings.TrimSpace(symptom)
	if sym == "" {
		return "Describe the campaign symptom to diagnose (e.g. '0.6% cold email reply rate', 'high bounce rate', 'low LinkedIn accept rate')."
	}
	var cutoff int64
	if days > 0 {
		cutoff = time.Now().Unix() - int64(days)*86400
	}
	var wlCount int64
	_ = e.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlSQL := ""
	if wlCount > 0 {
		wlSQL = " AND lower(ltrim(COALESCE(t.author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
	}

	type dimSpec struct {
		title  string
		probes []string
	}
	dims := []dimSpec{
		{"1. Deliverability & Infra", []string{"deliverability", "warmup", "spf", "dkim", "dmarc", "inbox", "domain", "bounce", "spam"}},
		{"2. Targeting & List Enrichment", []string{"targeting", "icp", "enrichment", "clay", "waterfall", "list", "intent", "signal", "lead"}},
		{"3. Copy, Offer & CTA", []string{"copy", "offer", "cta", "subject", "hook", "reply", "personalization", "script", "sequence"}},
	}

	symTokens := extractQueryTokens(sym+" "+niche, 6)
	var b strings.Builder
	win := "all time"
	if days > 0 {
		win = fmt.Sprintf("last %d days", days)
	}
	hdr := fmt.Sprintf("CAMPAIGN DIAGNOSTIC PACK: %q", sym)
	if strings.TrimSpace(niche) != "" {
		hdr += fmt.Sprintf(" | niche: %s", strings.TrimSpace(niche))
	}
	b.WriteString(fmt.Sprintf("%s | window: %s\n", hdr, win))

	usedRefs := make(map[string]bool)
	totalHits := 0
	for _, dim := range dims {
		var conds []string
		var args []any
		for _, kw := range dim.probes {
			pat := "%" + kw + "%"
			conds = append(conds, "(LOWER(COALESCE(t.ai_summary,'')) LIKE ? OR LOWER(COALESCE(t.clean_text,'')) LIKE ?)")
			args = append(args, pat, pat)
		}
		where := "WHERE (" + strings.Join(conds, " OR ") + ") AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story')" + wlSQL
		if cutoff > 0 {
			where += " AND COALESCE(t.posted_ts,0) >= ?"
			args = append(args, cutoff)
		}
		args = append(args, 120)
		type cand struct {
			ref, author, date, text string
			likes                   int64
			score                   int
		}
		var cands []cand
		_ = e.DB.Query(`SELECT t.tweet_id, LTRIM(COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), '@'),
		                       COALESCE(t.posted_ts,0), COALESCE(t.likes,0),
		                       COALESCE(NULLIF(t.ai_summary,''), NULLIF(t.clean_text,''), t.raw_text, '')
		                FROM tweets t `+where+` ORDER BY COALESCE(t.likes,0) DESC, COALESCE(t.posted_ts,0) DESC LIMIT ?`,
			func(st *sqlite.Stmt) error {
				ref := "tweet:" + st.ColumnText(0)
				if usedRefs[ref] {
					return nil
				}
				txt := strings.TrimSpace(st.ColumnText(4))
				low := strings.ToLower(txt)
				sc := countTokenHits(low, dim.probes)*2 + countTokenHits(low, symTokens)*3
				if strings.Contains(txt, "%") || strings.Contains(txt, "$") {
					sc += 2 // boost concrete empirical benchmarks
				}
				if sc == 0 {
					return nil
				}
				cands = append(cands, cand{
					ref: ref, author: "@" + st.ColumnText(1), date: formatDay(st.ColumnInt64(2)),
					likes: st.ColumnInt64(3), text: truncateOneLine(txt, 220), score: sc,
				})
				return nil
			}, args...)
		sort.Slice(cands, func(i, j int) bool {
			if cands[i].score != cands[j].score {
				return cands[i].score > cands[j].score
			}
			return cands[i].likes > cands[j].likes
		})
		b.WriteString(fmt.Sprintf("\n== %s ==\n", dim.title))
		if len(cands) == 0 {
			b.WriteString("- (no watched-expert matches in window)\n")
			continue
		}
		for i := 0; i < len(cands) && i < 4; i++ {
			c := cands[i]
			usedRefs[c.ref] = true
			totalHits++
			b.WriteString(fmt.Sprintf("- [%s | %s | %d likes] %s | ref: %s\n", c.author, c.date, c.likes, c.text, c.ref))
		}
	}

	// 4. Visual Benchmarks (Vision LLM)
	visHits := e.mediaManifestHits(sym+" "+niche, "", days, 4)
	if len(visHits) > 0 {
		b.WriteString("\n== 4. Visual Benchmarks & Dashboards (Vision LLM) ==\n")
		for _, vh := range visHits {
			totalHits++
			b.WriteString(fmt.Sprintf("- [%s | %s] %s | ref: %s\n", vh.Author, vh.Date, vh.Desc, vh.Ref))
		}
	}

	if totalHits == 0 {
		return fmt.Sprintf("No diagnostic evidence matched %q. Try broader GTM terms or remove the day window.", sym)
	}
	b.WriteString("\nNext: pull(refs=[...]) on the top diagnostic items above to inspect full scripts, threads, and Vision LLM chart numbers.")
	return b.String()
}

// HookBank extracts high-engagement opening hooks and headline angles from watched
// experts for any GTM topic, ranked by likes and topic relevance.
func (e *Engine) HookBank(topic string, days int, limit int) string {
	q := strings.TrimSpace(topic)
	if limit <= 0 {
		limit = 10
	}
	if limit > 25 {
		limit = 25
	}
	var cutoff int64
	if days > 0 {
		cutoff = time.Now().Unix() - int64(days)*86400
	}
	var wlCount int64
	_ = e.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlSQL := ""
	if wlCount > 0 {
		wlSQL = " AND lower(ltrim(COALESCE(author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
	}

	tokens := extractQueryTokens(q, 6)
	var whereParts []string
	var args []any
	whereParts = append(whereParts, "COALESCE(ai_class,'keep') NOT IN ('ad','story')")
	if len(tokens) > 0 {
		var orConds []string
		for _, tok := range tokens {
			pat := "%" + tok + "%"
			orConds = append(orConds, "(LOWER(COALESCE(clean_text,'')) LIKE ? OR LOWER(COALESCE(ai_summary,'')) LIKE ?)")
			args = append(args, pat, pat)
		}
		whereParts = append(whereParts, "("+strings.Join(orConds, " OR ")+")")
	}
	if cutoff > 0 {
		whereParts = append(whereParts, "COALESCE(posted_ts,0) >= ?")
		args = append(args, cutoff)
	}
	whereSQL := "WHERE " + strings.Join(whereParts, " AND ") + wlSQL
	args = append(args, limit*6)

	type hookRow struct {
		ref, author, date, hook string
		likes                   int64
		matches                 int
	}
	var rows []hookRow
	_ = e.DB.Query(`SELECT tweet_id, LTRIM(COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), '@'),
	                       COALESCE(posted_ts,0), COALESCE(likes,0), COALESCE(NULLIF(clean_text,''), raw_text, '')
	                FROM tweets `+whereSQL+` ORDER BY COALESCE(likes,0) DESC, COALESCE(posted_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			txt := strings.TrimSpace(st.ColumnText(4))
			if txt == "" {
				return nil
			}
			mc := 1
			if len(tokens) > 0 {
				mc = countTokenHits(strings.ToLower(txt), tokens)
				if mc == 0 {
					return nil
				}
			}
			// Extract first line or first sentence as the opening hook.
			hook := txt
			if nl := strings.IndexByte(hook, '\n'); nl > 15 {
				hook = hook[:nl]
			}
			hook = truncateOneLine(hook, 180)
			rows = append(rows, hookRow{
				ref: "tweet:" + st.ColumnText(0), author: "@" + st.ColumnText(1),
				date: formatDay(st.ColumnInt64(2)), likes: st.ColumnInt64(3), hook: hook, matches: mc,
			})
			return nil
		}, args...)

	if len(rows) == 0 {
		return fmt.Sprintf("No watched-expert hooks found for %q.", q)
	}
	sort.Slice(rows, func(i, j int) bool {
		if rows[i].matches != rows[j].matches {
			return rows[i].matches > rows[j].matches
		}
		return rows[i].likes > rows[j].likes
	})
	// Enforce per-author diversity cap (max 2 hooks per expert first, then backfill if needed)
	var diverse []hookRow
	var overflow []hookRow
	perAuth := make(map[string]int)
	for _, r := range rows {
		if perAuth[r.author] < 2 {
			perAuth[r.author]++
			diverse = append(diverse, r)
		} else {
			overflow = append(overflow, r)
		}
	}
	for _, r := range overflow {
		if len(diverse) >= limit {
			break
		}
		diverse = append(diverse, r)
	}
	rows = diverse
	if len(rows) > limit {
		rows = rows[:limit]
	}

	var b strings.Builder
	label := q
	if label == "" {
		label = "all GTM topics"
	}
	b.WriteString(fmt.Sprintf("GTM HOOK BANK: %q | %d high-engagement hooks\n\n", label, len(rows)))
	for i, r := range rows {
		b.WriteString(fmt.Sprintf("%d. [%s | %s | %d likes] %q | ref: %s\n", i+1, r.author, r.date, r.likes, r.hook, r.ref))
	}
	b.WriteString("\nNext: call pull(refs=[...]) on any hook above to read the full post/thread, or pin_item(ref=..., tag='hooks') to save it.")
	return b.String()
}

func compactAlphaNum(s string) string {
	var b strings.Builder
	for _, r := range strings.ToLower(s) {
		if (r >= 'a' && r <= 'z') || (r >= '0' && r <= '9') {
			b.WriteRune(r)
		}
	}
	return b.String()
}
