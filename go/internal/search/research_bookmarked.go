package search

import (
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
	seen := make(map[string]bool)
	perAuthCnt := make(map[string]int)
	usedTok := 0
	var allPassages []ResearchPassage
	for _, q := range qs {
		words := TokenizeWords(q)
		var args []any
		where := "WHERE COALESCE(is_bookmarked,0)=1"
		if len(words) > 0 {
			var conds []string
			for _, w := range words {
				if stopWords[w] {
					continue
				}
				pat := "%" + w + "%"
				conds = append(conds, "(LOWER(COALESCE(clean_text,'')) LIKE ? OR LOWER(COALESCE(ai_summary,'')) LIKE ? OR LOWER(COALESCE(author_handle,'')) LIKE ?)")
				args = append(args, pat, pat, pat)
			}
			if len(conds) > 0 {
				where += " AND (" + strings.Join(conds, " OR ") + ")"
			}
		}
		if strings.TrimSpace(author) != "" {
			aNorm := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(author), "@"))
			where += " AND LOWER(COALESCE(author_handle,''))=?"
			args = append(args, aNorm)
		}
		if days > 0 {
			cutISO := time.Now().UTC().Add(-time.Duration(days) * 24 * time.Hour).Format(time.RFC3339)
			where += " AND COALESCE(NULLIF(created_at,''), collected_at, '') >= ?"
			args = append(args, cutISO)
		}
		args = append(args, 24)
		_ = e.DB.Query(`SELECT tweet_id, COALESCE(author_handle,''), COALESCE(url,''),
			COALESCE(NULLIF(created_at,''), collected_at, ''), COALESCE(clean_text,'')
			FROM tweets `+where+`
			ORDER BY COALESCE(NULLIF(bookmarked_at,''), NULLIF(created_at,''), collected_at, '') DESC
			LIMIT ?`, func(st *sqlite.Stmt) error {
			tid := st.ColumnText(0)
			if seen[tid] {
				return nil
			}
			handle := strings.TrimPrefix(st.ColumnText(1), "@")
			authKey := strings.ToLower(handle)
			if perAuthCnt[authKey] >= perAuth {
				return nil
			}
			txt := strings.TrimSpace(st.ColumnText(4))
			cost := int(float64(len(txt))/CharsPerToken) + 32
			if usedTok+cost > maxTok && len(allPassages) > 0 {
				res.NotShown++
				return nil
			}
			seen[tid] = true
			perAuthCnt[authKey]++
			usedTok += cost
			allPassages = append(allPassages, ResearchPassage{
				Ref:    "tweet:" + tid,
				Source: "tweet:" + tid,
				Kind:   "tweet",
				Author: "@" + handle,
				Date:   formatDateStr(st.ColumnText(3)),
				URL:    strings.TrimSpace(st.ColumnText(2)),
				Text:   txt,
				Badges: "bookmarked",
			})
			return nil
		}, args...)
	}
	res.Passages = allPassages
	res.Tokens = usedTok
	return res
}
