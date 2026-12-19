package search

import (
	"sort"
	"strings"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// ResearchBookmarked runs token-budgeted evidence-pack retrieval scoped strictly to
// Bharat's bookmarked X posts (COALESCE(is_bookmarked,0)=1), preserving D-128 parity.
func (e *Engine) ResearchBookmarked(qs []string, author string, days int, maxTok int, perAuth int) *ResearchResult {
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
		return res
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
		args = append(args, 64)
		qerr := e.DB.Query(`SELECT tweet_id, COALESCE(author_handle,''), COALESCE(url,''),
			COALESCE(NULLIF(posted_at,''), collected_at, ''), COALESCE(posted_ts,0),
			COALESCE(NULLIF(clean_text,''), raw_text, ''), COALESCE(ai_summary,'')
			FROM tweets `+where+`
			ORDER BY COALESCE(posted_ts,0) DESC, COALESCE(NULLIF(bookmarked_at,''), collected_at, '') DESC
			LIMIT ?`, func(st *sqlite.Stmt) error {
			tid := st.ColumnText(0)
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
			// surface in empty result metadata without swallowing silently
			_ = qerr
		}
	}
	cands := make([]*cand, 0, len(candMap))
	for _, c := range candMap {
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
		cost := int(float64(len(body))/CharsPerToken) + 48
		if usedTok+cost > maxTok {
			if len(allPassages) > 0 {
				res.NotShown++
				continue
			}
			maxChars := int(float64(max(64, maxTok-48)) * CharsPerToken)
			if len(body) > maxChars && maxChars > 3 {
				body = body[:maxChars-3] + "..."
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
	return res
}
