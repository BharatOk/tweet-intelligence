package search

import (
	"encoding/json"
	"fmt"
	"runtime"
	"runtime/debug"
	"sort"
	"strings"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// CompareExperts produces a single-call side-by-side GTM comparison showing what
// different watched experts say about one topic across X posts, X articles,
// Vision LLM visual frameworks, and YouTube videos.
func (e *Engine) CompareExperts(topic string, authorsCSV string, days int, limit int) string {
	return e.CompareExpertsWithExclude(topic, authorsCSV, days, limit, nil)
}

func (e *Engine) CompareExpertsWithExclude(topic string, authorsCSV string, days int, limit int, excl *ExcludeSet) string {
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
	if excl != nil {
		excl.ExpandThreads(e.DB)
	}

	var authorFilter map[string]bool
	if strings.TrimSpace(authorsCSV) != "" {
		authorFilter = make(map[string]bool)
		for _, part := range strings.Split(authorsCSV, ",") {
			a := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(part), "@"))
			if a != "" {
				authorFilter[a] = true
				// Wave 96 (Area E P2-6): expand curated display names & cross-platform aliases.
				if cx, cyt, ok := curatedHandlesByDisplayName(a); ok {
					authorFilter[cx] = true
					authorFilter[cyt] = true
				}
				if cyt, _, ok := CuratedYTForX(a); ok {
					authorFilter[cyt] = true
				}
				if cx, _, ok := CuratedXForYT(a); ok {
					authorFilter[cx] = true
				}
				compact := strings.ReplaceAll(a, " ", "")
				if compact != a {
					authorFilter[compact] = true
				}
				if a == "nick abraham" || a == "nick-abraham" {
					authorFilter["nickabraham12"] = true
					authorFilter["nick-abraham"] = true
				} else if a == "eric nowoslawski" || a == "outboundphd" {
					authorFilter["ericnowoslawski"] = true
					authorFilter["outboundphd"] = true
				}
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
	setXDisplayName := func(key, handle, rawName string) {
		if displayName[key] != "" {
			return
		}
		name := strings.TrimSpace(rawName)
		if _, curatedName, ok := CuratedYTForX(handle); ok && curatedName != "" {
			name = curatedName
		}
		if name != "" && !strings.EqualFold(name, handle) {
			displayName[key] = fmt.Sprintf("%s (@%s)", name, handle)
		} else {
			displayName[key] = "@" + handle
		}
	}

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
	args = append(args, excl.FetchLimit(250, 2000))
	_ = e.DB.Query(`SELECT t.tweet_id, LTRIM(COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), '@'),
	                       COALESCE(t.author_name,''), COALESCE(t.posted_ts,0), COALESCE(t.likes,0),
	                       COALESCE(NULLIF(t.ai_summary,''), NULLIF(t.clean_text,''), t.raw_text, '')
	                FROM tweets t `+where+` ORDER BY COALESCE(t.posted_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("tweet", st.ColumnText(0)) {
				return nil
			}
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
			setXDisplayName(key, handle, st.ColumnText(2))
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
		vConds = append(vConds, "(LOWER(COALESCE(m.vision_summary,'')) LIKE ? OR LOWER(COALESCE(m.ocr_text,'')) LIKE ? OR LOWER(COALESCE(m.alt_text,'')) LIKE ?)")
		vArgs = append(vArgs, pat, pat, pat)
	}
	vWhere := "WHERE (" + strings.Join(vConds, " OR ") + ") AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story')" + wlSQL
	if cutoff > 0 {
		vWhere += " AND COALESCE(t.posted_ts,0) >= ?"
		vArgs = append(vArgs, cutoff)
	}
	vArgs = append(vArgs, excl.FetchLimit(150, 2000))
	_ = e.DB.Query(`SELECT m.tweet_id, LTRIM(COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), '@'),
	                       COALESCE(t.author_name,''), COALESCE(t.posted_ts,0), COALESCE(t.likes,0),
	                       COALESCE(NULLIF(m.vision_summary,''), NULLIF(m.ocr_text,''), m.alt_text, '')
	                FROM tweet_media m JOIN tweets t ON t.tweet_id=m.tweet_id `+vWhere+` ORDER BY COALESCE(t.posted_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("tweet", st.ColumnText(0)) {
				return nil
			}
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
			setXDisplayName(key, handle, st.ColumnText(2))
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
	aArgs = append(aArgs, excl.FetchLimit(60, 1000))
	_ = e.DB.Query(`SELECT article_id, LTRIM(COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), '@'),
	                       COALESCE(author_name,''), COALESCE(published_ts,0), COALESCE(title,''),
	                       COALESCE(NULLIF(ai_summary,''), NULLIF(text,''), raw_text, '')
	                FROM articles `+aWhere+` ORDER BY COALESCE(published_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("article", st.ColumnText(0)) {
				return nil
			}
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
			setXDisplayName(key, handle, st.ColumnText(2))
			byExpert[key] = append(byExpert[key], expertHit{
				ref: "article:" + st.ColumnText(0), kind: "X article", date: formatDay(st.ColumnInt64(3)),
				ts: st.ColumnInt64(3), text: fmt.Sprintf("%q — %s", st.ColumnText(4), truncateOneLine(st.ColumnText(5), 180)), matches: mc + 1,
			})
			return nil
		}, aArgs...)

	// 4. Search YouTube videos (including canonical {"boxes":[...]} topic boxes)
	hasBoxes := e.hasTranscriptTopicBoxesCol()
	var yConds []string
	var yArgs []any
	for _, tok := range tokens {
		pat := "%" + tok + "%"
		if hasBoxes {
			yConds = append(yConds, "(LOWER(COALESCE(v.title,'')) LIKE ? OR LOWER(COALESCE(tr.text,'')) LIKE ? OR LOWER(COALESCE(tr.topic_boxes,'')) LIKE ?)")
			yArgs = append(yArgs, pat, pat, pat)
		} else {
			yConds = append(yConds, "(LOWER(COALESCE(v.title,'')) LIKE ? OR LOWER(COALESCE(tr.text,'')) LIKE ?)")
			yArgs = append(yArgs, pat, pat)
		}
	}
	yWhere := "WHERE (" + strings.Join(yConds, " OR ") + ") AND COALESCE(y.enabled,0)=1"
	if cutoff > 0 {
		yWhere += " AND COALESCE(v.published_ts,0) >= ?"
		yArgs = append(yArgs, cutoff)
	}
	yArgs = append(yArgs, excl.FetchLimit(60, 1000))
	boxSel := "''"
	if hasBoxes {
		boxSel = "COALESCE(MAX(CASE WHEN tr.box_valid=1 THEN tr.topic_boxes END), '')"
	}
	_ = e.DB.Query(`SELECT v.video_id, COALESCE(NULLIF(y.name,''), NULLIF(y.handle,''), v.channel_id),
	                       COALESCE(v.published_ts,0), COALESCE(v.title,''), COALESCE(y.handle,''), `+boxSel+`
	                FROM videos v
	                LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id
	                LEFT JOIN transcripts tr ON tr.video_id=v.video_id `+yWhere+`
	                GROUP BY v.video_id ORDER BY COALESCE(v.published_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("youtube", st.ColumnText(0)) {
				return nil
			}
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
			bestBox, _ := matchTopicBox(st.ColumnText(5), tokens)
			mc := countTokenHits(strings.ToLower(title+" "+bestBox), tokens)
			if mc == 0 {
				mc = 1
			}
			if displayName[key] == "" {
				displayName[key] = ch + " (YouTube)"
			} else if !strings.HasPrefix(key, "yt:") && !strings.Contains(displayName[key], "+ YouTube") {
				displayName[key] = displayName[key] + " + YouTube"
			}
			label := truncateOneLine(title, 180)
			if bestBox != "" {
				label += " — [Topic: " + truncateOneLine(bestBox, 120) + "]"
			}
			byExpert[key] = append(byExpert[key], expertHit{
				ref: "youtube:" + st.ColumnText(0), kind: "YouTube", date: formatDay(st.ColumnInt64(2)),
				ts: st.ColumnInt64(2), text: label, matches: mc,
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
	return e.PlaybookSynthesisWithExclude(topic, days, maxTokens, nil)
}

func (e *Engine) PlaybookSynthesisWithExclude(topic string, days int, maxTokens int, excl *ExcludeSet) string {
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
	if excl != nil {
		excl.ExpandThreads(e.DB)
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
	args = append(args, excl.FetchLimit(200, 2000))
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
			if excl != nil && excl.MatchesKindID("tweet", st.ColumnText(0)) {
				return nil
			}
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
	visHits := e.mediaManifestHitsWithExclude(q, "", days, 6, excl)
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
	aArgs = append(aArgs, excl.FetchLimit(20, 1000))
	_ = e.DB.Query(`SELECT article_id, LTRIM(COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), '@'),
	                       COALESCE(published_ts,0), COALESCE(title,''), COALESCE(NULLIF(ai_summary,''), NULLIF(text,''), '')
	                FROM articles `+aWhere+` ORDER BY COALESCE(published_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("article", st.ColumnText(0)) {
				return nil
			}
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

	// Section 4: YouTube Video Playbooks (relevance-ranked + best-matching topic box)
	var ytLines []string
	hasBoxes := e.hasTranscriptTopicBoxesCol()
	var yConds []string
	var yArgs []any
	for _, tok := range tokens {
		pat := "%" + tok + "%"
		if hasBoxes {
			yConds = append(yConds, "(LOWER(COALESCE(v.title,'')) LIKE ? OR LOWER(COALESCE(tr.text,'')) LIKE ? OR LOWER(COALESCE(tr.topic_boxes,'')) LIKE ?)")
			yArgs = append(yArgs, pat, pat, pat)
		} else {
			yConds = append(yConds, "(LOWER(COALESCE(v.title,'')) LIKE ? OR LOWER(COALESCE(tr.text,'')) LIKE ?)")
			yArgs = append(yArgs, pat, pat)
		}
	}
	yWhere := "WHERE (" + strings.Join(yConds, " OR ") + ") AND COALESCE(y.enabled,0)=1"
	if cutoff > 0 {
		yWhere += " AND COALESCE(v.published_ts,0) >= ?"
		yArgs = append(yArgs, cutoff)
	}
	yArgs = append(yArgs, excl.FetchLimit(40, 1000))
	boxSel := "''"
	if hasBoxes {
		boxSel = "COALESCE(MAX(CASE WHEN tr.box_valid=1 THEN tr.topic_boxes END), '')"
	}
	type ytMeta struct {
		videoID  string
		chName   string
		ts       int64
		title    string
		topicBox string
	}
	var ytMetas []ytMeta
	// Wave 75 Area E P1-1: Select lightweight metadata only in ORDER BY ... LIMIT to avoid
	// SQLite USE TEMP B-TREE materializing 20+ MiB of full transcript blobs in RAM.
	_ = e.DB.Query(`SELECT v.video_id, COALESCE(NULLIF(y.name,''), v.channel_id), COALESCE(v.published_ts,0), COALESCE(v.title,''), `+boxSel+`
	                FROM videos v
	                LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id
	                LEFT JOIN transcripts tr ON tr.video_id=v.video_id `+yWhere+`
	                GROUP BY v.video_id ORDER BY COALESCE(v.published_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("youtube", st.ColumnText(0)) {
				return nil
			}
			ytMetas = append(ytMetas, ytMeta{
				videoID:  st.ColumnText(0),
				chName:   st.ColumnText(1),
				ts:       st.ColumnInt64(2),
				title:    st.ColumnText(3),
				topicBox: st.ColumnText(4),
			})
			return nil
		}, yArgs...)
	trSnippets := make(map[string]string, len(ytMetas))
	if len(ytMetas) > 0 {
		phs := make([]string, len(ytMetas))
		tArgs := make([]any, len(ytMetas))
		for i, m := range ytMetas {
			phs[i] = "?"
			tArgs[i] = m.videoID
		}
		_ = e.DB.Query(`SELECT video_id, COALESCE(substr(text, 1, 4000), '')
		                FROM transcripts WHERE video_id IN (`+strings.Join(phs, ",")+`)
		                ORDER BY is_generated ASC`,
			func(st *sqlite.Stmt) error {
				vid := st.ColumnText(0)
				if _, exists := trSnippets[vid]; !exists {
					trSnippets[vid] = st.ColumnText(1)
				}
				return nil
			}, tArgs...)
	}
	type ytCand struct {
		line  string
		score int
		ts    int64
	}
	var ytCands []ytCand
	for _, m := range ytMetas {
		bestDesc, _ := matchTopicBox(m.topicBox, tokens)
		blob := strings.ToLower(m.title + " " + bestDesc + " " + trSnippets[m.videoID])
		mc := countTokenHits(blob, tokens)
		score := 1
		topicSuffix := ""
		if bestDesc != "" {
			topicSuffix = " — [Topic: " + truncateOneLine(bestDesc, 140) + "]"
		}
		if mc > 0 {
			score = mc + 1
		} else {
			topicSuffix += " (match deeper in transcript)"
		}
		ytCands = append(ytCands, ytCand{
			line: fmt.Sprintf("- [%s | %s] %s%s | ref: youtube:%s\n",
				m.chName, formatDay(m.ts), truncateOneLine(m.title, 180), topicSuffix, m.videoID),
			score: score,
			ts:    m.ts,
		})
	}
	sort.Slice(ytCands, func(i, j int) bool {
		if ytCands[i].score != ytCands[j].score {
			return ytCands[i].score > ytCands[j].score
		}
		return ytCands[i].ts > ytCands[j].ts
	})
	// Prefer multi-token matches when available; fall back to 1-token matches rather than dropping all videos.
	hasMultiYT := len(tokens) >= 2 && len(ytCands) > 0 && ytCands[0].score >= 2
	for _, c := range ytCands {
		if hasMultiYT && c.score < 2 {
			break
		}
		ytLines = append(ytLines, c.line)
	}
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
	return e.TrendingTopicsWithExclude(days, limit, nil)
}

func (e *Engine) TrendingTopicsWithExclude(days int, limit int, excl *ExcludeSet) string {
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
	if excl != nil {
		excl.ExpandThreads(e.DB)
	}

	var wlCount int64
	_ = e.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlSQL := ""
	if wlCount > 0 {
		wlSQL = " AND lower(ltrim(COALESCE(author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
	}

	freq := make(map[string]int)
	authorFreq := make(map[string]map[string]bool)
	authorCounts := make(map[string]int)
	type topPost struct {
		ref, author, date, text string
		likes                   int64
	}
	var posts, fallbackPosts []topPost
	totalRecent := 0
	_ = e.DB.Query(`SELECT tweet_id, LTRIM(COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), '@'),
	                       COALESCE(posted_ts,0), COALESCE(likes,0),
	                       COALESCE(NULLIF(ai_summary,''), NULLIF(clean_text,''), raw_text, '')
	                FROM tweets
	                WHERE COALESCE(posted_ts,0) >= ? AND COALESCE(ai_class,'keep') NOT IN ('ad','story')`+wlSQL+`
	                ORDER BY COALESCE(likes,0) DESC, COALESCE(posted_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("tweet", st.ColumnText(0)) {
				return nil
			}
			txt := st.ColumnText(4)
			if isRetweetText(txt) || strings.Contains(strings.ToLower(txt), "mock fallback") {
				return nil
			}
			totalRecent++
			author := "@" + st.ColumnText(1)
			authorCounts[author]++
			likes := st.ColumnInt64(3)
			unigrams, bigrams := extractTrendingTokens(txt)
			for _, tok := range unigrams {
				freq[tok]++
				if authorFreq[tok] == nil {
					authorFreq[tok] = make(map[string]bool)
				}
				authorFreq[tok][author] = true
			}
			for _, bg := range bigrams {
				freq[bg]++
				if authorFreq[bg] == nil {
					authorFreq[bg] = make(map[string]bool)
				}
				authorFreq[bg][author] = true
			}
			p := topPost{
				ref: "tweet:" + st.ColumnText(0), author: author,
				date: formatDay(st.ColumnInt64(2)), likes: likes,
				text: truncateOneLine(txt, 200),
			}
			if (likes >= 5 || len(strings.TrimSpace(txt)) >= 120) && len(posts) < limit {
				posts = append(posts, p)
			} else if len(fallbackPosts) < limit {
				fallbackPosts = append(fallbackPosts, p)
			}
			return nil
		}, cutoff, excl.FetchLimit(300, 2000))
	if len(posts) < limit {
		for _, fp := range fallbackPosts {
			if len(posts) >= limit {
				break
			}
			posts = append(posts, fp)
		}
	}

	type kv struct {
		k string
		v int
	}
	var themes, singleAuthorThemes []kv
	for k, v := range freq {
		if v < 2 {
			continue
		}
		if len(authorFreq[k]) >= 2 {
			themes = append(themes, kv{k, v})
		} else {
			singleAuthorThemes = append(singleAuthorThemes, kv{k, v})
		}
	}
	if len(themes) < 4 {
		themes = append(themes, singleAuthorThemes...)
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
			unigrams, bigrams := extractTrendingTokens(st.ColumnText(0))
			for _, tok := range unigrams {
				baseFreq[tok]++
			}
			for _, bg := range bigrams {
				baseFreq[bg]++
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

	// Latest Vision LLM highlights in window (deduplicated by tweet_id so multi-image posts don't repeat)
	var visLines []string
	seenVis := make(map[string]bool)
	_ = e.DB.Query(`SELECT m.tweet_id, LTRIM(COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), '@'),
	                       COALESCE(t.posted_ts,0), COALESCE(m.vision_summary,'')
	                FROM tweet_media m JOIN tweets t ON t.tweet_id=m.tweet_id
	                WHERE COALESCE(m.vision_summary,'')!='' AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story') AND COALESCE(t.posted_ts,0) >= ?`+
		strings.ReplaceAll(wlSQL, "author_handle", "t.author_handle")+`
	                ORDER BY COALESCE(t.posted_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			if len(visLines) >= 5 {
				return nil
			}
			tid := st.ColumnText(0)
			if excl != nil && excl.MatchesKindID("tweet", tid) {
				return nil
			}
			visSummary := st.ColumnText(3)
			if isLowSignalVisionSummary(visSummary) {
				return nil
			}
			if seenVis[tid] {
				return nil
			}
			seenVis[tid] = true
			visLines = append(visLines, fmt.Sprintf("- [@%s | %s] %s | ref: tweet:%s\n",
				st.ColumnText(1), formatDay(st.ColumnInt64(2)), truncateOneLine(visSummary, 180), tid))
			return nil
		}, cutoff, excl.FetchLimit(20, 500))
	if len(visLines) > 0 {
		b.WriteString("\n== Recent Visual & Chart Highlights (Vision LLM) ==\n")
		for _, ln := range visLines {
			b.WriteString(ln)
		}
	}

	// Latest enabled YouTube releases with {"boxes":[...]} topic boxes in window (preferring boxed releases first)
	var ytLines []string
	boxSel := "''"
	ytOrder := "COALESCE(v.published_ts,0) DESC"
	if e.hasTranscriptTopicBoxesCol() {
		boxSel = "COALESCE(MAX(CASE WHEN tr.box_valid=1 THEN tr.topic_boxes END), '')"
		ytOrder = "MAX(COALESCE(tr.box_valid,0)) DESC, COALESCE(v.published_ts,0) DESC"
	}
	_ = e.DB.Query(`SELECT v.video_id, COALESCE(NULLIF(y.name,''), NULLIF(y.handle,''), v.channel_id),
	                       COALESCE(v.published_ts,0), COALESCE(v.title,''), `+boxSel+`
	                FROM videos v
	                LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id
                LEFT JOIN transcripts tr ON tr.video_id=v.video_id
                WHERE COALESCE(y.enabled,0)=1 AND COALESCE(v.published_ts,0) >= ?
                GROUP BY v.video_id ORDER BY `+ytOrder+` LIMIT ?`,
		func(st *sqlite.Stmt) error {
			if len(ytLines) >= 5 {
				return nil
			}
			if excl != nil && excl.MatchesKindID("youtube", st.ColumnText(0)) {
				return nil
			}
			_, topDesc := extractTopicBoxStats(st.ColumnText(4))
			suffix := ""
			if topDesc != "" {
				suffix = " — [Topic: " + truncateOneLine(topDesc, 120) + "]"
			}
			ytLines = append(ytLines, fmt.Sprintf("- [%s | %s] %s%s | ref: youtube:%s\n",
				st.ColumnText(1), formatDay(st.ColumnInt64(2)), truncateOneLine(st.ColumnText(3), 160), suffix, st.ColumnText(0)))
			return nil
		}, cutoff, excl.FetchLimit(5, 500))
	if len(ytLines) > 0 {
		b.WriteString("\n== Recent YouTube Releases (Topic Boxes) ==\n")
		for _, ln := range ytLines {
			b.WriteString(ln)
		}
	}

	if totalRecent == 0 && len(visLines) == 0 && len(ytLines) == 0 {
		b.WriteString(fmt.Sprintf("\nNo watched-expert posts, visuals, or YouTube videos found in the last %d days. Try a wider window (e.g. days=30) or call whats_new(days=30).", days))
		return b.String()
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
	return e.CampaignDiagnoseWithExclude(symptom, niche, days, nil)
}

func (e *Engine) CampaignDiagnoseWithExclude(symptom string, niche string, days int, excl *ExcludeSet) string {
	sym := strings.TrimSpace(symptom)
	if sym == "" {
		return "Describe the campaign symptom to diagnose (e.g. '0.6% cold email reply rate', 'high bounce rate', 'low LinkedIn accept rate')."
	}
	var cutoff int64
	if days > 0 {
		cutoff = time.Now().Unix() - int64(days)*86400
	}
	if excl != nil {
		excl.ExpandThreads(e.DB)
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
	authorCap := make(map[string]int)
	totalHits := 0
	for _, dim := range dims {
		var conds []string
		var args []any
		for _, kw := range dim.probes {
			pat := "%" + kw + "%"
			conds = append(conds, "(LOWER(COALESCE(t.ai_summary,'')) LIKE ? OR LOWER(COALESCE(t.clean_text,'')) LIKE ? OR LOWER(COALESCE(t.raw_text,'')) LIKE ?)")
			args = append(args, pat, pat, pat)
		}
		where := "WHERE (" + strings.Join(conds, " OR ") + ") AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story')" + wlSQL
		if cutoff > 0 {
			where += " AND COALESCE(t.posted_ts,0) >= ?"
			args = append(args, cutoff)
		}
		// Wave 76 Area E P1-1: Cap selected text to 1500 chars and LIMIT 40 (only 4 rows/section print).
		args = append(args, excl.FetchLimit(40, 2000))
		type cand struct {
			ref, author, date, text string
			likes                   int64
			score                   int
		}
		var cands []cand
		_ = e.DB.Query(`SELECT t.tweet_id, LTRIM(COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), '@'),
		                       COALESCE(t.posted_ts,0), COALESCE(t.likes,0),
		                       substr(COALESCE(NULLIF(t.ai_summary,''), NULLIF(t.clean_text,''), t.raw_text, ''), 1, 1500)
		                FROM tweets t `+where+` ORDER BY COALESCE(t.likes,0) DESC, COALESCE(t.posted_ts,0) DESC LIMIT ?`,
			func(st *sqlite.Stmt) error {
				tid := st.ColumnText(0)
				if excl != nil && excl.MatchesKindID("tweet", tid) {
					return nil
				}
				ref := "tweet:" + tid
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
		} else {
			picked := 0
			for _, c := range cands {
				if picked >= 4 {
					break
				}
				ak := strings.ToLower(strings.TrimSpace(c.author))
				if authorCap[ak] >= 3 {
					continue
				}
				authorCap[ak]++
				usedRefs[c.ref] = true
				totalHits++
				picked++
				b.WriteString(fmt.Sprintf("- [%s | %s | %d likes] %s | ref: %s\n", c.author, c.date, c.likes, c.text, c.ref))
			}
			if picked == 0 {
				b.WriteString("- (no additional diverse watched-expert matches in window)\n")
			}
		}
		// Wave 76 Area E P1-1: Reclaim transient SQLite/Go pages between dimension queries.
		e.ShrinkMemory()
		runtime.GC()
		debug.FreeOSMemory()
	}

	// 4. Visual Benchmarks (Vision LLM)
	// Wave 70: enforce whole-output max 3 rows per author across Vision section too.
	// Wave 76 Area E P1-1: Lower vision manifest limit from 320 -> 120 (12 * 10).
	visHits := e.mediaManifestHitsWithExclude(sym+" "+niche, "", days, 12, excl)
	var visPicked []int
	for idx, vh := range visHits {
		if len(visPicked) >= 4 {
			break
		}
		ak := strings.ToLower(strings.TrimSpace(vh.Author))
		if ak != "" && !strings.HasPrefix(ak, "@") {
			ak = "@" + ak
		}
		if ak != "" && authorCap[ak] >= 3 {
			continue
		}
		if ak != "" {
			authorCap[ak]++
		}
		visPicked = append(visPicked, idx)
	}
	if len(visPicked) > 0 {
		b.WriteString("\n== 4. Visual Benchmarks & Dashboards (Vision LLM) ==\n")
		for _, idx := range visPicked {
			vh := visHits[idx]
			totalHits++
			b.WriteString(fmt.Sprintf("- [%s | %s] %s | ref: %s\n", vh.Author, vh.Date, vh.Desc, vh.Ref))
		}
	}

	// Wave 76 Area E P1-1: Reclaim transient pages right before Section 5 (YouTube pass).
	e.ShrinkMemory()
	runtime.GC()
	debug.FreeOSMemory()

	// 5. YouTube Diagnostic Breakdowns (enabled channels + {"boxes":[...]} topic boxes)
	if len(symTokens) > 0 {
		hasBoxes := e.hasTranscriptTopicBoxesCol()
		var yConds []string
		var yArgs []any
		for _, tok := range symTokens {
			pat := "%" + tok + "%"
			if hasBoxes {
				yConds = append(yConds, "(LOWER(COALESCE(v.title,'')) LIKE ? OR LOWER(COALESCE(tr.text,'')) LIKE ? OR LOWER(COALESCE(tr.topic_boxes,'')) LIKE ?)")
				yArgs = append(yArgs, pat, pat, pat)
			} else {
				yConds = append(yConds, "(LOWER(COALESCE(v.title,'')) LIKE ? OR LOWER(COALESCE(tr.text,'')) LIKE ?)")
				yArgs = append(yArgs, pat, pat)
			}
		}
		yWhere := "WHERE (" + strings.Join(yConds, " OR ") + ") AND COALESCE(y.enabled,0)=1"
		if cutoff > 0 {
			yWhere += " AND COALESCE(v.published_ts,0) >= ?"
			yArgs = append(yArgs, cutoff)
		}
		yArgs = append(yArgs, excl.FetchLimit(20, 1000))
		boxSel := "''"
		if hasBoxes {
			boxSel = "COALESCE(MAX(CASE WHEN tr.box_valid=1 THEN tr.topic_boxes END), '')"
		}
		// Wave 71: enforce whole-output max 3 rows per author across Section 5 (YouTube)
		// too, unifying YouTube channel handles with X handles via CuratedXForYT.
		type ytDiagMeta struct {
			videoID  string
			dispName string
			ts       int64
			title    string
			topicBox string
			ytHandle string
		}
		var ytDiagMetas []ytDiagMeta
		// Wave 75 Area E P1-1: Lightweight metadata query first, then bounded substr(tr.text,1,4000) for top-N only.
		_ = e.DB.Query(`SELECT v.video_id, COALESCE(NULLIF(y.name,''), NULLIF(y.handle,''), v.channel_id),
		                       COALESCE(v.published_ts,0), COALESCE(v.title,''), `+boxSel+`, COALESCE(y.handle,'')
		                FROM videos v
		                LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id
		                LEFT JOIN transcripts tr ON tr.video_id=v.video_id `+yWhere+`
		                GROUP BY v.video_id ORDER BY COALESCE(v.published_ts,0) DESC LIMIT ?`,
			func(st *sqlite.Stmt) error {
				if excl != nil && excl.MatchesKindID("youtube", st.ColumnText(0)) {
					return nil
				}
				ytDiagMetas = append(ytDiagMetas, ytDiagMeta{
					videoID:  st.ColumnText(0),
					dispName: strings.TrimSpace(st.ColumnText(1)),
					ts:       st.ColumnInt64(2),
					title:    st.ColumnText(3),
					topicBox: st.ColumnText(4),
					ytHandle: strings.TrimSpace(st.ColumnText(5)),
				})
				return nil
			}, yArgs...)
		diagSnippets := make(map[string]string, len(ytDiagMetas))
		if len(ytDiagMetas) > 0 {
			phs := make([]string, len(ytDiagMetas))
			tArgs := make([]any, len(ytDiagMetas))
			for i, m := range ytDiagMetas {
				phs[i] = "?"
				tArgs[i] = m.videoID
			}
			_ = e.DB.Query(`SELECT video_id, COALESCE(substr(text, 1, 4000), '')
			                FROM transcripts WHERE video_id IN (`+strings.Join(phs, ",")+`)
			                ORDER BY is_generated ASC`,
				func(st *sqlite.Stmt) error {
					vid := st.ColumnText(0)
					if _, exists := diagSnippets[vid]; !exists {
						diagSnippets[vid] = st.ColumnText(1)
					}
					return nil
				}, tArgs...)
		}
		type ytDiag struct {
			line      string
			authorKey string
			score     int
			ts        int64
		}
		var ytDiags []ytDiag
		for _, m := range ytDiagMetas {
			bestDesc, _ := matchTopicBox(m.topicBox, symTokens)
			sc := countTokenHits(strings.ToLower(m.title+" "+bestDesc+" "+diagSnippets[m.videoID]), symTokens)
			score := 1
			suffix := ""
			if bestDesc != "" {
				suffix = " — [Topic: " + truncateOneLine(bestDesc, 120) + "]"
			}
			if sc > 0 {
				score = sc + 1
			} else {
				suffix += " (match deeper in transcript)"
			}
			ak := ""
			if mappedX, _, ok := CuratedXForYT(m.ytHandle); ok && mappedX != "" {
				ak = "@" + strings.ToLower(strings.TrimPrefix(mappedX, "@"))
			} else if m.ytHandle == "" {
				if mappedX, _, ok := CuratedXForYT(m.dispName); ok && mappedX != "" {
					ak = "@" + strings.ToLower(strings.TrimPrefix(mappedX, "@"))
				}
			}
			if ak == "" {
				if m.ytHandle != "" {
					ak = "@" + strings.ToLower(strings.TrimPrefix(m.ytHandle, "@"))
				} else if m.dispName != "" {
					ak = strings.ToLower(m.dispName)
				}
			}
			ytDiags = append(ytDiags, ytDiag{
				line: fmt.Sprintf("- [%s | %s] %s%s | ref: youtube:%s\n",
					m.dispName, formatDay(m.ts), truncateOneLine(m.title, 160), suffix, m.videoID),
				authorKey: ak,
				score:     score,
				ts:        m.ts,
			})
		}
		sort.Slice(ytDiags, func(i, j int) bool {
			if ytDiags[i].score != ytDiags[j].score {
				return ytDiags[i].score > ytDiags[j].score
			}
			return ytDiags[i].ts > ytDiags[j].ts
		})
		var ytPicked []ytDiag
		for _, yd := range ytDiags {
			if len(ytPicked) >= 3 {
				break
			}
			if yd.authorKey != "" && authorCap[yd.authorKey] >= 3 {
				continue
			}
			if yd.authorKey != "" {
				authorCap[yd.authorKey]++
			}
			ytPicked = append(ytPicked, yd)
		}
		if len(ytPicked) > 0 {
			b.WriteString("\n== 5. YouTube Diagnostic Breakdowns (Topic Boxes) ==\n")
			for _, yd := range ytPicked {
				totalHits++
				b.WriteString(yd.line)
			}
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
	return e.HookBankWithExclude(topic, days, limit, nil)
}

func (e *Engine) HookBankWithExclude(topic string, days int, limit int, excl *ExcludeSet) string {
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
	if excl != nil {
		excl.ExpandThreads(e.DB)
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
			orConds = append(orConds, "(LOWER(COALESCE(clean_text,'')) LIKE ? OR LOWER(COALESCE(raw_text,'')) LIKE ? OR LOWER(COALESCE(ai_summary,'')) LIKE ?)")
			args = append(args, pat, pat, pat)
		}
		whereParts = append(whereParts, "("+strings.Join(orConds, " OR ")+")")
	}
	if cutoff > 0 {
		whereParts = append(whereParts, "COALESCE(posted_ts,0) >= ?")
		args = append(args, cutoff)
	}
	whereSQL := "WHERE " + strings.Join(whereParts, " AND ") + wlSQL
	args = append(args, excl.FetchLimit(limit*6, 2000))

	visSel := "0"
	hasMediaTable := false
	_ = e.DB.Query("PRAGMA table_info(tweet_media)", func(st *sqlite.Stmt) error { hasMediaTable = true; return nil })
	if hasMediaTable {
		visSel = "EXISTS(SELECT 1 FROM tweet_media m WHERE m.tweet_id=t.tweet_id AND COALESCE(m.vision_summary,'')!='')"
	}

	type hookRow struct {
		ref, author, date, hook string
		likes                   int64
		matches                 int
		hasVisual               bool
	}
	var rows []hookRow
	seenHook := make(map[string]bool)
	_ = e.DB.Query(`SELECT t.tweet_id, LTRIM(COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), '@'),
	                       COALESCE(t.posted_ts,0), COALESCE(t.likes,0), COALESCE(NULLIF(t.clean_text,''), t.raw_text, ''),
	                       COALESCE(t.ai_summary,''), `+visSel+`
	                FROM tweets t `+strings.ReplaceAll(whereSQL, "author_handle", "t.author_handle")+` ORDER BY COALESCE(t.likes,0) DESC, COALESCE(t.posted_ts,0) DESC LIMIT ?`,
		func(st *sqlite.Stmt) error {
			if excl != nil && excl.MatchesKindID("tweet", st.ColumnText(0)) {
				return nil
			}
			txt := strings.TrimSpace(st.ColumnText(4))
			if txt == "" {
				return nil
			}
			summary := strings.TrimSpace(st.ColumnText(5))
			mc := 1
			if len(tokens) > 0 {
				mc = countTokenHits(strings.ToLower(txt+" "+summary), tokens)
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
			normKey := compactAlphaNum(hook)
			if normKey != "" && seenHook[normKey] {
				return nil
			}
			if normKey != "" {
				seenHook[normKey] = true
			}
			rows = append(rows, hookRow{
				ref: "tweet:" + st.ColumnText(0), author: "@" + st.ColumnText(1),
				date: formatDay(st.ColumnInt64(2)), likes: st.ColumnInt64(3), hook: hook, matches: mc,
				hasVisual: st.ColumnInt64(6) == 1,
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
		visTag := ""
		if r.hasVisual {
			visTag = " [+visual]"
		}
		b.WriteString(fmt.Sprintf("%d. [%s | %s | %d likes%s] %q | ref: %s\n", i+1, r.author, r.date, r.likes, visTag, r.hook, r.ref))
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

// matchTopicBox parses canonical {"boxes":[...]} or legacy [...] topic_boxes JSON,
// skipping unclassified boxes, and returns the box description with the highest
// token overlap for the given query tokens (falling back to the first valid box).
func matchTopicBox(raw string, tokens []string) (string, int) {
	raw = strings.TrimSpace(raw)
	if raw == "" {
		return "", 0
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
	} else if json.Unmarshal([]byte(raw), &boxes) != nil {
		return "", 0
	}
	bestDesc := ""
	bestHits := -1
	firstDesc := ""
	for _, bx := range boxes {
		if bx.Unclassified {
			continue
		}
		desc := strings.TrimSpace(firstNonEmptyStr(bx.Description, bx.Summary, bx.Title))
		if desc == "" {
			continue
		}
		if firstDesc == "" {
			firstDesc = desc
		}
		hits := countTokenHits(strings.ToLower(desc), tokens)
		if hits > bestHits {
			bestHits = hits
			bestDesc = desc
		}
	}
	if bestHits > 0 {
		return bestDesc, bestHits
	}
	return firstDesc, 0
}

var trendingExtraStop = map[string]bool{
	"people": true, "post": true, "posts": true, "thread": true, "video": true,
	"year": true, "years": true, "week": true, "weeks": true, "month": true, "months": true,
	"money": true, "business": true, "company": true, "companies": true, "founder": true, "founders": true,
	"world": true, "actually": true, "literally": true, "million": true, "billion": true,
	"https": true, "http": true, "twitter": true, "youtube": true, "watch": true, "read": true,
	"link": true, "reply": true, "share": true, "free": true, "best": true, "real": true,
	"life": true, "game": true, "start": true, "stop": true, "make": true, "making": true,
	"thing": true, "things": true, "time": true, "today": true, "work": true, "working": true,
	"just": true, "like": true, "know": true, "want": true, "need": true, "good": true,
	"great": true, "right": true, "every": true, "never": true, "always": true, "going": true,
	"really": true, "still": true, "think": true, "someone": true, "something": true, "everything": true,
}

func isTrendingStopword(tok string) bool {
	return clusterFiller[tok] || trendingExtraStop[tok] || strings.Contains(tok, "http") || strings.HasPrefix(tok, "@")
}

// extractTrendingTokens tokenizes text into deduplicated unigrams and adjacent
// bigrams, resetting prevClean on any stopword/short/numeric token so both the
// current window and prior-30d baseline compute apples-to-apples surge ratios.
func extractTrendingTokens(text string) (unigrams, bigrams []string) {
	seenUni := make(map[string]bool)
	seenBi := make(map[string]bool)
	prevClean := ""
	for _, raw := range strings.Fields(strings.ToLower(text)) {
		tok := strings.Trim(raw, `"'.,;:!?()[]{}<>/-#`)
		if len(tok) < 4 || stopWords[tok] || isTrendingStopword(tok) || isAllDigits(tok) {
			prevClean = ""
			continue
		}
		if !seenUni[tok] {
			seenUni[tok] = true
			unigrams = append(unigrams, tok)
		}
		if prevClean != "" && prevClean != tok {
			bg := prevClean + " " + tok
			if !seenBi[bg] {
				seenBi[bg] = true
				bigrams = append(bigrams, bg)
			}
		}
		prevClean = tok
		if len(unigrams) >= 30 {
			break
		}
	}
	return unigrams, bigrams
}
