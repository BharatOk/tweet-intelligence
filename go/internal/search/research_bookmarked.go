package search

import (
	"sort"
	"strconv"
	"strings"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// ResearchBookmarked runs token-budgeted evidence-pack retrieval scoped strictly to
// Bharat's bookmarked X posts (COALESCE(is_bookmarked,0)=1), preserving D-128 parity.
func (e *Engine) ResearchBookmarked(qs []string, author string, days int, maxTok int, perAuth int) *ResearchResult {
	res, _ := e.ResearchBookmarkedE(qs, author, days, maxTok, perAuth, true)
	return res
}

// ResearchBookmarkedE returns SQL errors explicitly and honors preferRecent + FTS5 ranking.
func (e *Engine) ResearchBookmarkedE(qs []string, author string, days int, maxTok int, perAuth int, preferRecent bool) (*ResearchResult, error) {
	return e.ResearchBookmarkedWithExclude(qs, author, days, maxTok, perAuth, preferRecent, nil)
}

// ResearchBookmarkedWithExclude runs bookmarked evidence-pack retrieval with pre-truncation exclusions.
func (e *Engine) ResearchBookmarkedWithExclude(qs []string, author string, days int, maxTok int, perAuth int, preferRecent bool, excl *ExcludeSet) (*ResearchResult, error) {
	if maxTok <= 0 {
		maxTok = 6000
	}
	maxTok = max(500, min(maxTok, 20000))
	if perAuth <= 0 {
		perAuth = 4
	}
	perAuth = max(1, min(perAuth, 20))
	nChunks := 0
	if e != nil && e.IVF != nil {
		nChunks = e.IVF.NVec
	}
	res := &ResearchResult{
		Queries:     qs,
		Kind:        "tweet",
		Passages:    []ResearchPassage{},
		IndexChunks: nChunks,
		MaxTokens:   maxTok,
	}
	if e == nil || e.DB == nil {
		return res, nil
	}
	if excl != nil {
		excl.ExpandThreads(e.DB)
	}
	type cand struct {
		tid      string
		handle   string
		url      string
		dateStr  string
		postedTS int64
		txt      string
		summary  string
		score    float64
	}
	candMap := make(map[string]*cand)
	for _, q := range qs {
		words := TokenizeWords(q)
		var activeWords []string
		for _, w := range words {
			if !stopWords[w] {
				activeWords = append(activeWords, w)
			}
		}
		var args []any
		where := "WHERE COALESCE(is_bookmarked,0)=1"
		if len(activeWords) > 0 {
			var conds []string
			for _, w := range activeWords {
				pat := "%" + w + "%"
				conds = append(conds, "(LOWER(COALESCE(clean_text,'')) LIKE ? OR LOWER(COALESCE(ai_summary,'')) LIKE ? OR LOWER(COALESCE(author_handle,'')) LIKE ?)")
				args = append(args, pat, pat, pat)
				if len(conds) >= 12 {
					break
				}
			}
			if len(conds) > 0 {
				where += " AND (" + strings.Join(conds, " OR ") + ")"
			}
		}
		if strings.TrimSpace(author) != "" {
			aNorm := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(author), "@"))
			where += " AND LOWER(ltrim(COALESCE(author_handle,''),'@'))=?"
			args = append(args, aNorm)
		}
		if days > 0 {
			cutoff := time.Now().Unix() - int64(days)*86400
			where += " AND COALESCE(posted_ts,0) >= ?"
			args = append(args, cutoff)
		}
		args = append(args, excl.FetchLimit(64, 2000))
		qerr := e.DB.Query(`SELECT tweet_id, COALESCE(author_handle,''), COALESCE(url,''),
			COALESCE(NULLIF(posted_at,''), collected_at, ''), COALESCE(posted_ts,0),
			COALESCE(NULLIF(clean_text,''), raw_text, ''), COALESCE(ai_summary,'')
			FROM tweets `+where+`
			ORDER BY COALESCE(posted_ts,0) DESC, COALESCE(NULLIF(bookmarked_at,''), collected_at, '') DESC
			LIMIT ?`, func(st *sqlite.Stmt) error {
			tid := st.ColumnText(0)
			if excl != nil && excl.MatchesKindID("tweet", tid) {
				return nil
			}
			txt := strings.TrimSpace(st.ColumnText(5))
			summ := strings.TrimSpace(st.ColumnText(6))
			handle := strings.TrimPrefix(st.ColumnText(1), "@")
			lowTxt := strings.ToLower(txt)
			lowSumm := strings.ToLower(summ)
			lowAuth := strings.ToLower(handle)
			sc := 0.5
			if len(activeWords) > 0 {
				hits := 0.0
				for _, w := range activeWords {
					if strings.Contains(lowSumm, w) {
						hits += 1.2
					}
					if strings.Contains(lowTxt, w) {
						hits += 1.0
					}
					if strings.Contains(lowAuth, w) {
						hits += 0.8
					}
				}
				sc = hits / float64(len(activeWords))
			}
			if prev, ok := candMap[tid]; ok {
				if sc > prev.score {
					prev.score = sc
				}
				return nil
			}
			candMap[tid] = &cand{
				tid:      tid,
				handle:   handle,
				url:      strings.TrimSpace(st.ColumnText(2)),
				dateStr:  st.ColumnText(3),
				postedTS: st.ColumnInt64(4),
				txt:      txt,
				summary:  summ,
				score:    sc,
			}
			return nil
		}, args...)
		if qerr != nil {
			return nil, qerr
		}
		// FTS5 BM25 boost on bookmarked tweets when FTS5 index is present.
		if len(activeWords) > 0 {
			var ftsTerms []string
			for _, w := range activeWords {
				cleanW := strings.ReplaceAll(w, `"`, "")
				if cleanW != "" {
					ftsTerms = append(ftsTerms, `"`+cleanW+`"`)
				}
			}
			if len(ftsTerms) > 0 {
				ftsQuery := strings.Join(ftsTerms, " OR ")
				ftsArgs := []any{ftsQuery}
				ftsWhere := "WHERE f.fts MATCH ? AND f.kind='tweet' AND COALESCE(t.is_bookmarked,0)=1"
				if strings.TrimSpace(author) != "" {
					aNorm := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(author), "@"))
					ftsWhere += " AND LOWER(ltrim(COALESCE(t.author_handle,''),'@'))=?"
					ftsArgs = append(ftsArgs, aNorm)
				}
				if days > 0 {
					cutoff := time.Now().Unix() - int64(days)*86400
					ftsWhere += " AND COALESCE(t.posted_ts,0) >= ?"
					ftsArgs = append(ftsArgs, cutoff)
				}
				ftsArgs = append(ftsArgs, excl.FetchLimit(64, 2000))
				if ftsErr := e.DB.Query(`SELECT t.tweet_id, COALESCE(t.author_handle,''), COALESCE(t.url,''),
					COALESCE(NULLIF(t.posted_at,''), t.collected_at, ''), COALESCE(t.posted_ts,0),
					COALESCE(NULLIF(t.clean_text,''), t.raw_text, ''), COALESCE(t.ai_summary,''), bm25(fts)
					FROM fts f JOIN tweets t ON t.tweet_id = f.ext_id `+ftsWhere+`
					ORDER BY bm25(fts) ASC LIMIT ?`, func(st *sqlite.Stmt) error {
					tid := st.ColumnText(0)
					if excl != nil && excl.MatchesKindID("tweet", tid) {
						return nil
					}
					bm, _ := strconv.ParseFloat(st.ColumnText(7), 64)
					ftsScore := 1.0 / (1.0 + max(0.0, -bm))
					if prev, ok := candMap[tid]; ok {
						prev.score += 0.5 + ftsScore
						return nil
					}
					candMap[tid] = &cand{
						tid:      tid,
						handle:   strings.TrimPrefix(st.ColumnText(1), "@"),
						url:      strings.TrimSpace(st.ColumnText(2)),
						dateStr:  st.ColumnText(3),
						postedTS: st.ColumnInt64(4),
						txt:      strings.TrimSpace(st.ColumnText(5)),
						summary:  strings.TrimSpace(st.ColumnText(6)),
						score:    0.5 + ftsScore,
					}
					return nil
				}, ftsArgs...); ftsErr != nil && !strings.Contains(strings.ToLower(ftsErr.Error()), "no such table") {
					return nil, ftsErr
				}
			}
		}
	}
	aw := e.LoadAuthorWeights()
	nowUnix := time.Now().Unix()
	cands := make([]*cand, 0, len(candMap))
	for _, c := range candMap {
		if preferRecent && c.postedTS > 0 {
			ageDays := float64(max(int64(0), nowUnix-c.postedTS)) / 86400.0
			c.score *= 1.0 + 0.25/(1.0+ageDays/30.0)
		}
		if w, ok := aw[strings.ToLower(c.handle)]; ok && w > 0 {
			c.score *= w
		}
		cands = append(cands, c)
	}
	sort.Slice(cands, func(i, j int) bool {
		if cands[i].score != cands[j].score {
			return cands[i].score > cands[j].score
		}
		if cands[i].postedTS != cands[j].postedTS {
			return cands[i].postedTS > cands[j].postedTS
		}
		return cands[i].tid > cands[j].tid
	})
	perAuthCnt := make(map[string]int)
	usedTok := 0
	var allPassages []ResearchPassage
	for _, c := range cands {
		authKey := strings.ToLower(c.handle)
		if perAuthCnt[authKey] >= perAuth {
			continue
		}
		body := c.txt
		if ms := e.FormatTweetMediaSection(c.tid); ms != "" {
			if strings.TrimSpace(body) == "" {
				body = ms
			} else {
				body = strings.TrimSpace(body) + "\n" + ms
			}
		}
		cost := int(float64(len(body))/CharsPerToken) + 48
		if usedTok+cost > maxTok {
			if len(allPassages) > 0 {
				res.NotShown++
				continue
			}
			maxChars := int(float64(max(64, maxTok-48)) * CharsPerToken)
			runes := []rune(body)
			if len(runes) > maxChars && maxChars > 3 {
				body = string(runes[:maxChars-3]) + "..."
				cost = int(float64(len(body))/CharsPerToken) + 48
			}
		}
		perAuthCnt[authKey]++
		usedTok += cost
		allPassages = append(allPassages, ResearchPassage{
			Ref:    "tweet:" + c.tid,
			Source: "tweet:" + c.tid,
			Kind:   "tweet",
			Author: "@" + c.handle,
			Date:   formatDateStr(c.dateStr),
			URL:    c.url,
			Text:   body,
			Badges: "bookmarked",
		})
	}
	res.Passages = allPassages
	res.Tokens = usedTok
	return res, nil
}
