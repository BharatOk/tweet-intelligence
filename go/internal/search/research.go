package search

import (
	"encoding/json"
	"fmt"
	"math"
	"sort"
	"strconv"
	"strings"
	"time"

	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/sqlite"
	"tweet-intelligence/internal/vectors"
)

// ResearchParams configures flagship evidence-pack retrieval.
type ResearchParams struct {
	Queries       []string
	MaxTokens     int
	Kind          string
	Author        string
	Days          int
	PerSource     int
	PerAuthor     int
	PreferRecent  bool
	SeedSource    string
	AuthorWeights map[string]float64
	Exclude       *ExcludeSet
}

type ResearchPassage struct {
	Ref           string  `json:"ref"`
	Source        string  `json:"source"`
	Kind          string  `json:"kind"`
	Author        string  `json:"author"`
	Date          string  `json:"date"`
	Title         string  `json:"title"`
	URL           string  `json:"url"`
	Text          string  `json:"text"`
	StartMS       int64   `json:"start_ms"`
	State         string  `json:"state"`
	Thread        string  `json:"thread,omitempty"`
	Score         float64 `json:"score"`
	Cluster       string  `json:"cluster,omitempty"`
	Badges        string  `json:"badges,omitempty"`
	VisionSummary string  `json:"vision_summary,omitempty"`
}

type ResearchResult struct {
	Queries         []string          `json:"queries"`
	Kind            string            `json:"kind,omitempty"`
	Passages        []ResearchPassage `json:"passages"`
	IndexChunks     int               `json:"index_chunks"`
	Degraded        bool              `json:"degraded"`
	NotShown        int               `json:"not_shown"`
	Tokens          int               `json:"tokens"`
	MaxTokens       int               `json:"max_tokens"`
	BestSem         float64           `json:"best_sem"`
	HasBestSem      bool              `json:"-"`
	HasExactMatch   bool              `json:"-"`
	Ambiguous       []string          `json:"ambiguous,omitempty"`
	AmbiguousDetail string            `json:"ambiguous_detail,omitempty"`
	AuthorNotFound  string            `json:"author_not_found,omitempty"`
}

type topicCluster struct {
	Label   string
	Members []uint32
}

// clusterTopics implements greedy leader cosine clustering (threshold 0.82) for presentation.
func clusterTopics(gids []uint32, rows map[uint32]*ChunkRow, scores map[uint32]float64, thresh float64) []topicCluster {
	seen := make(map[uint32]bool, len(gids))
	uniq := make([]uint32, 0, len(gids))
	for _, g := range gids {
		if !seen[g] && rows[g] != nil {
			seen[g] = true
			uniq = append(uniq, g)
		}
	}
	if len(uniq) == 0 {
		return nil
	}
	scoreOf := func(g uint32) float64 {
		if scores != nil {
			return scores[g]
		}
		return 0
	}
	ordered := append([]uint32(nil), uniq...)
	sort.Slice(ordered, func(i, j int) bool {
		si, sj := scoreOf(ordered[i]), scoreOf(ordered[j])
		if si != sj {
			return si > sj
		}
		return rows[ordered[i]].Ref < rows[ordered[j]].Ref
	})

	type rawCl struct {
		leader  uint32
		hasVec  bool
		members []uint32
	}
	var cls []*rawCl
	for _, g := range ordered {
		c := rows[g]
		if len(c.Vec) == 0 {
			cls = append(cls, &rawCl{leader: g, hasVec: false, members: []uint32{g}})
			continue
		}
		var best *rawCl
		bestSim := thresh - 1e-12
		for _, cl := range cls {
			if !cl.hasVec {
				continue
			}
			sim := vectors.Cosine(c.Vec, rows[cl.leader].Vec)
			if sim >= thresh && sim > bestSim {
				bestSim = sim
				best = cl
			}
		}
		if best != nil {
			best.members = append(best.members, g)
		} else {
			cls = append(cls, &rawCl{leader: g, hasVec: true, members: []uint32{g}})
		}
	}

	type outWrap struct {
		tc        topicCluster
		bestScore float64
		bestRef   string
	}
	wrapped := make([]outWrap, 0, len(cls))
	for _, cl := range cls {
		members := append([]uint32(nil), cl.members...)
		sort.Slice(members, func(i, j int) bool {
			si, sj := scoreOf(members[i]), scoreOf(members[j])
			if si != sj {
				return si > sj
			}
			return rows[members[i]].Ref < rows[members[j]].Ref
		})
		df := make(map[string]int)
		authors := make(map[string]int)
		for _, m := range members {
			c := rows[m]
			a := strings.TrimSpace(c.Author)
			if a == "" {
				a = "unknown"
			}
			authors[a]++
			for tok := range c.Tokens {
				if len(tok) < 3 || clusterFiller[tok] || isAllDigits(tok) {
					continue
				}
				df[tok]++
			}
		}
		type kv struct {
			k string
			v int
		}
		tokList := make([]kv, 0, len(df))
		for k, v := range df {
			tokList = append(tokList, kv{k, v})
		}
		sort.Slice(tokList, func(i, j int) bool {
			si := 0
			if len(members) > 1 && tokList[i].v >= 2 {
				si = tokList[i].v
			}
			sj := 0
			if len(members) > 1 && tokList[j].v >= 2 {
				sj = tokList[j].v
			}
			if si != sj {
				return si > sj
			}
			if tokList[i].v != tokList[j].v {
				return tokList[i].v > tokList[j].v
			}
			return tokList[i].k < tokList[j].k
		})
		var topToks []string
		for i := 0; i < len(tokList) && i < 2; i++ {
			topToks = append(topToks, tokList[i].k)
		}
		if len(topToks) == 0 {
			topToks = []string{rows[members[0]].Kind}
		}
		leaderAuth := strings.TrimSpace(rows[members[0]].Author)
		if leaderAuth == "" {
			leaderAuth = "unknown"
		}
		authList := make([]kv, 0, len(authors))
		for k, v := range authors {
			authList = append(authList, kv{k, v})
		}
		sort.Slice(authList, func(i, j int) bool {
			if authList[i].v != authList[j].v {
				return authList[i].v > authList[j].v
			}
			li := authList[i].k == leaderAuth
			lj := authList[j].k == leaderAuth
			if li != lj {
				return li
			}
			return authList[i].k < authList[j].k
		})
		handle := strings.TrimPrefix(authList[0].k, "@")
		if handle == "" {
			handle = "unknown"
		}
		label := fmt.Sprintf("Topic: %s (@%s ×%d)", strings.Join(topToks, ", "), handle, len(members))
		wrapped = append(wrapped, outWrap{
			tc:        topicCluster{Label: label, Members: members},
			bestScore: scoreOf(members[0]),
			bestRef:   rows[members[0]].Ref,
		})
	}
	sort.Slice(wrapped, func(i, j int) bool {
		if wrapped[i].bestScore != wrapped[j].bestScore {
			return wrapped[i].bestScore > wrapped[j].bestScore
		}
		return wrapped[i].bestRef < wrapped[j].bestRef
	})
	res := make([]topicCluster, len(wrapped))
	for i, w := range wrapped {
		res[i] = w.tc
	}
	return res
}

func isAllDigits(s string) bool {
	if s == "" {
		return false
	}
	for _, r := range s {
		if r < '0' || r > '9' {
			return false
		}
	}
	return true
}

func (e *Engine) buildFilter(kind string, authorIDs []string, days int, requireAI int8) (vectors.Filter, bool) {
	flt := vectors.Filter{
		MinFloor:  SemanticFloor,
		MinDateTS: vectors.UnknownDate,
		NProbe:    24,
		RequireAI: requireAI,
	}
	switch kind {
	case "tweet":
		flt.KindMask = 1 << vectors.KindTweet
	case "article":
		flt.KindMask = 1 << vectors.KindArticle
	case "youtube":
		flt.KindMask = 1 << vectors.KindYouTube
	}
	if len(authorIDs) > 0 {
		allowedIDs := make([]string, 0, len(authorIDs)*2)
		seenID := make(map[string]bool, len(authorIDs)*2)
		addID := func(id string) {
			if id != "" && !seenID[id] {
				seenID[id] = true
				allowedIDs = append(allowedIDs, id)
			}
		}
		var aidxs []uint16
		seenIdx := make(map[uint16]bool, len(authorIDs)*2)
		addIdx := func(idx uint16) {
			if !seenIdx[idx] {
				seenIdx[idx] = true
				aidxs = append(aidxs, idx)
			}
		}
		for _, aid := range authorIDs {
			aid = strings.TrimSpace(aid)
			if aid == "" {
				continue
			}
			addID(aid)
			if e.IVF != nil {
				if idx, ok := e.IVF.Meta.AuthorMap[aid]; ok {
					addIdx(idx)
				}
			}
			if e.DB != nil {
				var ytCID string
				_ = e.DB.Query(`SELECT channel_id FROM youtube_channels WHERE author_id=? OR channel_id=? OR lower(ltrim(COALESCE(handle,''),'@'))=lower(ltrim(?,'@')) LIMIT 1`,
					func(st *sqlite.Stmt) error { ytCID = st.ColumnText(0); return nil }, aid, aid, strings.TrimPrefix(aid, "author_"))
				if ytCID != "" {
					addID("youtube:" + ytCID)
					addID(ytCID)
					if e.IVF != nil {
						if idx2, ok2 := e.IVF.Meta.AuthorMap["youtube:"+ytCID]; ok2 {
							addIdx(idx2)
						}
						if idx3, ok3 := e.IVF.Meta.AuthorMap[ytCID]; ok3 {
							addIdx(idx3)
						}
					}
				}
			}
		}
		if len(allowedIDs) == 0 {
			return flt, false
		}
		flt.HasAuthor = true
		flt.AuthorIDs = allowedIDs
		if len(aidxs) > 0 {
			flt.AuthorIdx = aidxs[0]
			flt.AuthorIdxs = aidxs
		} else {
			// Sentinel index so IVF returns 0 hits while extra_vecs/lexical still match AuthorIDs.
			flt.AuthorIdxs = []uint16{0xFFFF}
		}
	}
	if days > 0 {
		flt.MinDateTS = time.Now().Unix() - int64(days)*86400
	}
	return flt, true
}

// chunkLexicalHits runs FTS5 to shortlist matching source IDs and scores constituent usable chunks via IDF.
func (e *Engine) chunkLexicalHits(q string, kind string, authorIDs []string, days int, excludeSrc string, excl *ExcludeSet, want int) []uint32 {
	if e.DB == nil {
		return nil
	}
	var terms []string
	seen := make(map[string]bool)
	for _, t := range TokenizeWords(q) {
		if !stopWords[t] && !seen[t] {
			seen[t] = true
			terms = append(terms, t)
		}
	}
	if len(terms) == 0 {
		return nil
	}
	var srcs []string
	srcSeen := make(map[string]bool)
	for _, useOr := range []bool{false, true} {
		m := FTS5Query(q, useOr)
		if m == "" || (len(terms) == 1 && useOr) {
			continue
		}
		sqlStr := "SELECT kind, ext_id FROM fts WHERE fts MATCH ?"
		args := []any{m}
		if kind != "" {
			sqlStr += " AND kind = ?"
			args = append(args, kind)
		}
		sqlStr += " ORDER BY rank LIMIT ?"
		args = append(args, excl.FetchLimit(35, 2000))
		_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
			k, ext := st.ColumnText(0), st.ColumnText(1)
			s := ext
			if k == "tweet" {
				s = "tweet:" + ext
			} else if k == "article" {
				s = "article:" + ext
			}
			if excl != nil && excl.MatchesSource(s) {
				return nil
			}
			if s != excludeSrc && !srcSeen[s] {
				srcSeen[s] = true
				srcs = append(srcs, s)
			}
			return nil
		}, args...)
		if len(srcs) >= 35 {
			break
		}
	}
	if len(srcs) < 10 {
		if expQ := expandGTMSynonyms(q); expQ != "" {
			if m := FTS5Query(expQ, true); m != "" {
				sqlStr := "SELECT kind, ext_id FROM fts WHERE fts MATCH ?"
				args := []any{m}
				if kind != "" {
					sqlStr += " AND kind = ?"
					args = append(args, kind)
				}
				sqlStr += " ORDER BY rank LIMIT ?"
				args = append(args, excl.FetchLimit(25, 2000))
				_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
					k, ext := st.ColumnText(0), st.ColumnText(1)
					s := ext
					if k == "tweet" {
						s = "tweet:" + ext
					} else if k == "article" {
						s = "article:" + ext
					}
					if excl != nil && excl.MatchesSource(s) {
						return nil
					}
					if s != excludeSrc && !srcSeen[s] {
						srcSeen[s] = true
						srcs = append(srcs, s)
					}
					return nil
				}, args...)
			}
		}
	}
	if len(srcs) == 0 {
		return nil
	}
	minTS := vectors.UnknownDate
	if days > 0 {
		minTS = time.Now().Unix() - int64(days)*86400
	}
	termSet := make(map[string]int, len(terms))
	for idx, t := range terms {
		termSet[t] = idx
	}
	type candChunk struct {
		gid  uint32
		hits []bool
	}
	var cands []candChunk
	candSeen := make(map[uint32]bool)
	for i := 0; i < len(srcs); i += 35 {
		part := srcs[i:min(i+35, len(srcs))]
		phs := make([]string, len(part))
		for j := range part {
			phs[j] = "?"
		}
		inList := strings.Join(phs, ",")
		extraWhere := ""
		var extraArgs []any
		if len(authorIDs) > 0 {
			clause, nextArgs := appendAuthorInClause("author_id", authorIDs, extraArgs)
			extraWhere += clause
			extraArgs = nextArgs
		}
		if minTS > vectors.UnknownDate {
			extraWhere += " AND date_ts >= ?"
			extraArgs = append(extraArgs, minTS)
		}
		for _, col := range []string{"source", "parent"} {
			args := make([]any, 0, len(part)+len(extraArgs))
			for _, s := range part {
				args = append(args, s)
			}
			args = append(args, extraArgs...)
			sqlStr := "SELECT gid, COALESCE(text,'') FROM chunk_meta WHERE usable=1 AND " + col + " IN (" + inList + ")" + extraWhere
			_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
				gid := uint32(st.ColumnInt64(0))
				if candSeen[gid] {
					return nil
				}
				words := TokenizeWords(st.ColumnText(1))
				hits := make([]bool, len(terms))
				anyHit := false
				for _, w := range words {
					if idx, ok := termSet[w]; ok && !hits[idx] {
						hits[idx] = true
						anyHit = true
					}
				}
				if anyHit {
					candSeen[gid] = true
					cands = append(cands, candChunk{gid: gid, hits: hits})
				}
				return nil
			}, args...)
		}
	}
	if len(cands) == 0 {
		return nil
	}
	totalDocs := max(1, e.IVF.NVec)
	idf := make([]float64, len(terms))
	totalIDF := 0.0
	for ti := range terms {
		df := 0
		for _, c := range cands {
			if c.hits[ti] {
				df++
			}
		}
		v := math.Log(1.0 + float64(totalDocs)/float64(1+df))
		idf[ti] = v
		totalIDF += v
	}
	if totalIDF == 0 {
		totalIDF = 1.0
	}
	type sc struct {
		gid uint32
		s   float64
	}
	scored := make([]sc, 0, len(cands))
	for _, c := range cands {
		s := 0.0
		for ti := range terms {
			if c.hits[ti] {
				s += idf[ti]
			}
		}
		if s > 0 {
			scored = append(scored, sc{c.gid, s / totalIDF})
		}
	}
	sort.Slice(scored, func(i, j int) bool {
		if scored[i].s != scored[j].s {
			return scored[i].s > scored[j].s
		}
		return scored[i].gid < scored[j].gid
	})
	if len(scored) > want {
		scored = scored[:want]
	}
	out := make([]uint32, len(scored))
	for i, x := range scored {
		out[i] = x.gid
	}
	return out
}

func (e *Engine) Research(p ResearchParams) (*ResearchResult, error) {
	qs := make([]string, 0, 8)
	for _, q := range p.Queries {
		if t := strings.TrimSpace(q); t != "" {
			qs = append(qs, t)
			if len(qs) >= 8 {
				break
			}
		}
	}
	if len(qs) == 0 && strings.TrimSpace(p.SeedSource) == "" {
		return nil, fmt.Errorf("Provide at least one non-empty query.")
	}
	maxTok := p.MaxTokens
	if maxTok <= 0 {
		maxTok = 6000
	}
	maxTok = max(500, min(maxTok, 20000))
	perSrc := p.PerSource
	if perSrc <= 0 {
		perSrc = 2
	}
	perSrc = max(1, min(perSrc, 5))
	perAuth := p.PerAuthor
	if perAuth <= 0 {
		perAuth = 4
	}
	perAuth = max(1, min(perAuth, 20))

	nChunks := 0
	if e.IVF != nil {
		nChunks = e.IVF.NVec
	}
	res := &ResearchResult{
		Queries:     qs,
		Passages:    []ResearchPassage{},
		IndexChunks: nChunks,
		MaxTokens:   maxTok,
	}
	wantedKind, err := NormalizeKind(p.Kind)
	if err != nil {
		return nil, err
	}
	res.Kind = wantedKind
	excl := p.Exclude
	if strings.TrimSpace(p.SeedSource) != "" {
		excl = cloneExcludeWithSeed(p.Exclude, p.SeedSource)
	}
	if excl != nil {
		excl.ExpandThreads(e.DB)
	}
	if wantedKind == "linkedin" {
		return e.researchLinkedIn(res, qs, p.Author, p.Days, maxTok, perAuth, excl), nil
	}
	var authorIDs []string
	if strings.TrimSpace(p.Author) != "" {
		ar := e.ResolveAuthorFilter(p.Author)
		if ar.Ambiguous {
			res.Ambiguous = ar.Candidates
			res.AmbiguousDetail = ar.AmbiguousDetail
			return res, nil
		}
		if ar.AuthorID == "" {
			res.AuthorNotFound = p.Author
			return res, nil
		}
		authorIDs = ar.AllIDs()
	}
	flt, ok := e.buildFilter(wantedKind, authorIDs, p.Days, 0)
	if !ok {
		return res, nil
	}

	const synthGIDBase uint32 = 0x80000000
	synthGIDBySrc := make(map[string]uint32)
	synthSrcByGID := make(map[uint32]string)
	nextSynthGID := synthGIDBase
	getSynthGID := func(src string) uint32 {
		if g, exists := synthGIDBySrc[src]; exists {
			return g
		}
		g := nextSynthGID
		nextSynthGID++
		synthGIDBySrc[src] = g
		synthSrcByGID[g] = src
		return g
	}

	var ranked [][]uint32
	exactResearchGIDs := make(map[uint32]bool)
	for _, q := range qs {
		var qVec []float32
		qVec, _ = e.EmbedCached(q)
		if qVec == nil {
			res.Degraded = true
		} else {
			var merged []vectors.ScoredHit
			if e.IVF != nil && nChunks > 0 {
				hits, best, hasBest, err := e.IVF.Search(qVec, flt, excl.FetchLimit(200, 2000), false)
				if err != nil {
					return nil, err
				}
				if hasBest && (!res.HasBestSem || best > res.BestSem) {
					res.BestSem = best
					res.HasBestSem = true
				}
				merged = append(merged, hits...)
			}
			// Bounded extra_vecs cosine scan merged with IVF hits before RRF.
			var extraHits []vectors.ScoredHit
			e.scoreExtraVecs(qVec, flt, func(src string, sim float64) {
				if excl != nil && excl.MatchesSource(src) {
					return
				}
				if p.SeedSource != "" && (strings.EqualFold(src, p.SeedSource) || strings.HasPrefix(strings.ToLower(src), strings.ToLower(p.SeedSource)+":") || strings.HasPrefix(strings.ToLower(src), strings.ToLower(p.SeedSource)+"#")) {
					return
				}
				if !res.HasBestSem || sim > res.BestSem {
					res.BestSem = sim
					res.HasBestSem = true
				}
				extraHits = append(extraHits, vectors.ScoredHit{GID: getSynthGID(src), Score: sim})
			})
			if len(extraHits) > 100 {
				sort.Slice(extraHits, func(i, j int) bool {
					if extraHits[i].Score != extraHits[j].Score {
						return extraHits[i].Score > extraHits[j].Score
					}
					return extraHits[i].GID < extraHits[j].GID
				})
				extraHits = extraHits[:100]
			}
			if len(extraHits) > 0 {
				merged = append(merged, extraHits...)
				sort.Slice(merged, func(i, j int) bool {
					if merged[i].Score != merged[j].Score {
						return merged[i].Score > merged[j].Score
					}
					return merged[i].GID < merged[j].GID
				})
				mergedCap := excl.FetchLimit(260, 2000)
				if len(merged) > mergedCap {
					merged = merged[:mergedCap]
				}
			}
			if len(merged) > 0 {
				ids := make([]uint32, len(merged))
				for i, h := range merged {
					ids[i] = h.GID
				}
				ranked = append(ranked, ids)
			}
		}
		if e.IVF != nil && nChunks > 0 {
			if lex := e.chunkLexicalHits(q, wantedKind, authorIDs, p.Days, p.SeedSource, excl, 200); len(lex) > 0 {
				ranked = append(ranked, lex)
			}
		}
		if (wantedKind == "" || wantedKind == "youtube") && e.DB != nil {
			ytTitleHits, ytExactHits := e.queryYTTitleHits(q, authorIDs, getSynthGID, excl)
			if len(ytTitleHits) > 0 {
				ranked = append(ranked, ytTitleHits)
			}
			for _, eg := range ytExactHits {
				exactResearchGIDs[eg] = true
			}
		}
		if wantedKind == "" || wantedKind == "tweet" {
			if visTids := e.researchMediaFTSHits(q, authorIDs, p.Days, p.SeedSource, excl, 60); len(visTids) > 0 {
				vIDs := make([]uint32, 0, len(visTids))
				for _, tid := range visTids {
					vIDs = append(vIDs, getSynthGID("tweet:"+tid))
				}
				ranked = append(ranked, vIDs)
			}
		}
	}

	var seedGIDs []uint32
	seedExcluded := make(map[uint32]bool)
	if p.SeedSource != "" {
		_ = e.DB.Query("SELECT gid FROM chunk_meta WHERE lower(source)=lower(?) OR lower(source) LIKE lower(?) OR lower(source) LIKE lower(?) ORDER BY idx LIMIT 12", func(st *sqlite.Stmt) error {
			g := uint32(st.ColumnInt64(0))
			seedGIDs = append(seedGIDs, g)
			seedExcluded[g] = true
			return nil
		}, p.SeedSource, p.SeedSource+":%", p.SeedSource+"#%")
		var seedVecs [][]float32
		for i := 0; i < len(seedGIDs) && i < 6; i++ {
			if sv := e.IVF.ReadVector(seedGIDs[i]); sv != nil {
				seedVecs = append(seedVecs, sv)
			}
		}
		// Wave 64 + Wave 72 P1-3: fallback to extra_vecs when SeedSource is only indexed in extra_vecs
		// including bare youtube:<vid> matching youtube:<vid>:en:true#0.
		if len(seedVecs) == 0 {
			_ = e.DB.Query("SELECT vec FROM extra_vecs WHERE lower(source)=lower(?) OR lower(source) LIKE lower(?) OR lower(source) LIKE lower(?) OR lower(source) LIKE lower(?) LIMIT 6", func(st *sqlite.Stmt) error {
				sv := make([]float32, embed.Dim)
				if embed.DecodeVecInto(st.ColumnBlobCopy(0), sv) {
					seedVecs = append(seedVecs, sv)
				}
				return nil
			}, p.SeedSource, p.SeedSource+"#%", p.SeedSource+":%", p.SeedSource+":%#%")
		}
		for _, sv := range seedVecs {
			sflt := flt
			sflt.MinFloor = math.Max(SemanticFloor, 0.35)
			var merged []vectors.ScoredHit
			if e.IVF != nil && nChunks > 0 {
				hits, _, _, _ := e.IVF.Search(sv, sflt, excl.FetchLimit(120, 2000), false)
				for _, h := range hits {
					if !seedExcluded[h.GID] {
						merged = append(merged, h)
					}
				}
			}
			e.scoreExtraVecs(sv, sflt, func(src string, sim float64) {
				if excl != nil && excl.MatchesSource(src) {
					return
				}
				lowSrc, lowSeed := strings.ToLower(src), strings.ToLower(p.SeedSource)
				if lowSrc == lowSeed || strings.HasPrefix(lowSrc, lowSeed+":") || strings.HasPrefix(lowSrc, lowSeed+"#") {
					return
				}
				merged = append(merged, vectors.ScoredHit{GID: getSynthGID(src), Score: sim})
			})
			sort.Slice(merged, func(i, j int) bool { return merged[i].Score > merged[j].Score })
			seedCap := excl.FetchLimit(100, 1000)
			ids := make([]uint32, 0, min(seedCap, len(merged)))
			for _, h := range merged {
				ids = append(ids, h.GID)
				if len(ids) >= seedCap {
					break
				}
			}
			if len(ids) > 0 {
				ranked = append(ranked, ids)
			}
		}
	}

	fused := make(map[uint32]float64)
	for _, list := range ranked {
		for rank, gid := range list {
			fused[gid] += 1.0 / float64(60+rank+1)
		}
	}
	if len(fused) == 0 {
		return res, nil
	}

	// Hydrate synthetic GIDs (extra_vecs / tweet_media_fts) before temporal decay.
	var synthInFused []uint32
	for gid := range fused {
		if gid >= synthGIDBase {
			synthInFused = append(synthInFused, gid)
		}
	}
	synthRows := e.hydrateSynthSources(synthInFused, synthSrcByGID)
	for _, gid := range synthInFused {
		if synthRows[gid] == nil {
			delete(fused, gid)
		}
	}
	if len(fused) == 0 {
		return res, nil
	}

	nowSec := float64(time.Now().Unix())
	var recs []vectors.ChunkMeta
	var authorsTbl []string
	if e.IVF != nil && e.IVF.Meta != nil {
		recs = e.IVF.Meta.Records
		authorsTbl = e.IVF.Meta.Authors
	}
	halfLife, boostWeight, stalePenalty, staleAgeDays := detectTemporalIntent(p.Queries, p.PreferRecent)
	for gid := range fused {
		var decay float64 = 0.3
		ageDays := 9999.0
		dts := vectors.UnknownDate
		if gid >= synthGIDBase {
			if c := synthRows[gid]; c != nil {
				dts = c.DateTS
			}
		} else if int(gid) < len(recs) {
			dts = recs[gid].DateTS
		}
		if dts != vectors.UnknownDate && dts > 0 {
			ageDays = math.Max(0.0, (nowSec-float64(dts))/86400.0)
			decay = math.Exp(-math.Log(2.0) * ageDays / halfLife)
		}
		fused[gid] *= 1.0 + boostWeight*decay
		if p.Days == 0 && stalePenalty < 1.0 && ageDays > staleAgeDays {
			fused[gid] *= stalePenalty
		}
		if len(p.AuthorWeights) > 0 {
			if gid >= synthGIDBase {
				if c := synthRows[gid]; c != nil {
					if w := AuthorWeight(p.AuthorWeights, c.AuthorID, c.Author); w != 1.0 {
						fused[gid] *= w
					}
				}
			} else if int(gid) < len(recs) {
				aid := ""
				aidx := recs[gid].AuthorIdx
				if int(aidx) < len(authorsTbl) {
					aid = authorsTbl[aidx]
				}
				w := AuthorWeight(p.AuthorWeights, aid, "")
				if w != 1.0 {
					fused[gid] *= w
				}
			}
		}
	}

	if len(exactResearchGIDs) > 0 {
		maxScore := 0.0
		for _, sc := range fused {
			if sc > maxScore {
				maxScore = sc
			}
		}
		for eg := range exactResearchGIDs {
			if _, ok := fused[eg]; ok {
				fused[eg] = maxScore*10.0 + 1.0
				res.HasExactMatch = true
			}
		}
	}

	order := make([]uint32, 0, len(fused))
	for g := range fused {
		order = append(order, g)
	}
	sort.Slice(order, func(i, j int) bool {
		if fused[order[i]] != fused[order[j]] {
			return fused[order[i]] > fused[order[j]]
		}
		return order[i] < order[j]
	})
	if len(order) > 400 {
		order = order[:400]
	}
	topScore := fused[order[0]]

	// Hydrate metadata + unit vectors for ordered pool (at most 400 chunks -> ~600 KB)
	var realOrder []uint32
	for _, g := range order {
		if g < synthGIDBase {
			realOrder = append(realOrder, g)
		}
	}
	rows := e.fetchChunksByGIDs(realOrder, true)
	for _, g := range order {
		if g >= synthGIDBase {
			if c := synthRows[g]; c != nil {
				rows[g] = c
			}
		}
	}
	allowedTweets := e.filterResearchTweetCandidates(order, rows)
	if len(p.AuthorWeights) > 0 {
		resorted := false
		for _, g := range order {
			if c := rows[g]; c != nil && c.Author != "" {
				wByID := AuthorWeight(p.AuthorWeights, c.AuthorID, "")
				wFull := AuthorWeight(p.AuthorWeights, c.AuthorID, c.Author)
				if wByID == 1.0 && wFull != 1.0 {
					fused[g] *= wFull
					resorted = true
				}
			}
		}
		if resorted {
			sort.Slice(order, func(i, j int) bool {
				if fused[order[i]] != fused[order[j]] {
					return fused[order[i]] > fused[order[j]]
				}
				return order[i] < order[j]
			})
			topScore = fused[order[0]]
		}
	}
	hasX := false
	for _, g := range order {
		if c := rows[g]; c != nil && c.Kind != "youtube" {
			hasX = true
			break
		}
	}
	perSrcCnt := make(map[string]int)
	perAuthCnt := make(map[string]int)
	seenRef := make(map[string]bool)
	var chosen []uint32
	usedTok := 0
	ytTok := 0
	trimmedLowRel := 0
	for _, g := range order {
		if res.HasExactMatch && topScore > 0 && len(chosen) > 0 && fused[g]/topScore < 0.15 {
			trimmedLowRel++
			continue
		}
		c := rows[g]
		if c == nil || c.Text == "" {
			continue
		}
		// Wave 98A: related_content never returns retweet rows.
		if p.SeedSource != "" && isRetweetText(c.Text) {
			continue
		}
		if c.Kind == "tweet" {
			if idx := strings.IndexByte(c.Source, ':'); idx > 0 && c.Source[:idx] == "tweet" {
				if !allowedTweets[strings.TrimSpace(c.Source[idx+1:])] {
					continue
				}
			}
		}
		if g >= synthGIDBase && perSrcCnt[c.Source] > 0 {
			continue
		}
		if excl != nil && (excl.MatchesSource(c.Source) || (c.Ref != "" && excl.MatchesRef(c.Ref)) || (c.ThreadID != "" && excl.MatchesKindID("thread", c.ThreadID))) {
			continue
		}
		if p.SeedSource != "" && (strings.EqualFold(c.Source, p.SeedSource) || strings.HasPrefix(strings.ToLower(c.Source), strings.ToLower(p.SeedSource)+":") || strings.HasPrefix(strings.ToLower(c.Source), strings.ToLower(p.SeedSource)+"#")) {
			continue
		}
		cost := estTokens(c.Text) + 45
		if wantedKind == "" && hasX && c.Kind == "youtube" && ytTok+cost > maxTok/2 {
			continue
		}
		// Wave 96 (Area E P2-4): never return duplicate passages for the same canonical ref
		// (e.g. raw tweet text + ai_summary for the same tweet), and unify X+YT author keys.
		if c.Ref != "" && seenRef[c.Ref] {
			continue
		}
		authKey := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(c.Author), "@"))
		if cx, _, ok := curatedHandlesByDisplayName(authKey); ok {
			authKey = cx
		} else if cx, _, ok := CuratedXForYT(authKey); ok {
			authKey = cx
		}
		if authKey == "" {
			authKey = c.AuthorID
		}
		if perSrcCnt[c.Source] >= perSrc || perAuthCnt[authKey] >= perAuth {
			continue
		}
		if len(c.Vec) > 0 && len(chosen) > 0 {
			dup := false
			for _, cg := range chosen {
				if prev := rows[cg]; prev != nil && len(prev.Vec) > 0 && vectors.Cosine(c.Vec, prev.Vec) > 0.93 {
					dup = true
					break
				}
			}
			if dup {
				continue
			}
		}
		if usedTok+cost > maxTok {
			continue
		}
		chosen = append(chosen, g)
		usedTok += cost
		if c.Kind == "youtube" {
			ytTok += cost
		}
		if c.Ref != "" {
			seenRef[c.Ref] = true
		}
		perSrcCnt[c.Source]++
		perAuthCnt[authKey]++
	}

	clusters := clusterTopics(chosen, rows, fused, 0.82)
	labelOf := make(map[uint32]string, len(chosen))
	orderedChosen := make([]uint32, 0, len(chosen))
	for _, cl := range clusters {
		for _, m := range cl.Members {
			labelOf[m] = cl.Label
			orderedChosen = append(orderedChosen, m)
		}
	}
	if len(orderedChosen) == 0 {
		orderedChosen = chosen
	}

	passages := make([]ResearchPassage, 0, len(orderedChosen))
	for _, g := range orderedChosen {
		c := rows[g]
		passages = append(passages, ResearchPassage{
			Ref:     c.Ref,
			Source:  c.Source,
			Kind:    c.Kind,
			Author:  c.Author,
			Date:    formatDay(c.DateTS),
			Title:   c.Title,
			URL:     c.URL,
			Text:    c.Text,
			StartMS: c.StartMS,
			State:   c.State,
			Thread:  e.validThreadID(c.ThreadID),
			Score:   math.Round((fused[g]/topScore)*1000) / 1000,
			Cluster: labelOf[g],
		})
	}
	// Wave 33: annotate tweet passages with media/quote-parent badges.
	{
		var ids []string
		for _, p := range passages {
			if p.Kind == "tweet" {
				if idx := strings.IndexByte(p.Source, ':'); idx > 0 && p.Source[:idx] == "tweet" {
					ids = append(ids, strings.TrimSpace(p.Source[idx+1:]))
				}
			}
		}
		badges := e.tweetBadges(ids)
		visByTweet := e.tweetVisionSummaries(ids)
		var missingDateIDs []string
		for _, p := range passages {
			if p.Kind == "tweet" && p.Date == "unknown date" {
				if idx := strings.IndexByte(p.Source, ':'); idx > 0 {
					missingDateIDs = append(missingDateIDs, strings.TrimSpace(p.Source[idx+1:]))
				}
			}
		}
		fallbackTweetDates := make(map[string]int64)
		if len(missingDateIDs) > 0 && e.DB != nil {
			phs := make([]string, len(missingDateIDs))
			dArgs := make([]any, len(missingDateIDs))
			for i, id := range missingDateIDs {
				phs[i] = "?"
				dArgs[i] = id
			}
			_ = e.DB.Query("SELECT tweet_id, COALESCE(posted_ts, 0) FROM tweets WHERE tweet_id IN ("+strings.Join(phs, ",")+") AND COALESCE(posted_ts, 0) > 0",
				func(st *sqlite.Stmt) error {
					fallbackTweetDates[st.ColumnText(0)] = st.ColumnInt64(1)
					return nil
				}, dArgs...)
		}
		for i := range passages {
			if passages[i].Kind != "tweet" {
				continue
			}
			if idx := strings.IndexByte(passages[i].Source, ':'); idx > 0 {
				tid := strings.TrimSpace(passages[i].Source[idx+1:])
				passages[i].Badges = badges[tid]
				passages[i].VisionSummary = visByTweet[tid]
				if passages[i].Date == "unknown date" {
					if ts := fallbackTweetDates[tid]; ts > 0 {
						passages[i].Date = formatDay(ts)
					}
				}
			}
		}
	}
	res.Passages = passages
	res.Tokens = usedTok
	res.NotShown = max(0, len(order)-len(chosen)-trimmedLowRel)
	return res, nil
}

// queryYTTitleHits finds enabled YouTube videos whose title or video_id matches q,
// scoped to authorIDs when an author filter is active, and distinguishes exact
// video_id or full normalized title matches so callers can pin them to rank #1.
// Collects rows into a slice before follow-up DB lookups to avoid mutex re-entrancy.
func (e *Engine) queryYTTitleHits(q string, authorIDs []string, getSynthGID func(string) uint32, excl *ExcludeSet) ([]uint32, []uint32) {
	if e.DB == nil {
		return nil, nil
	}
	qClean := strings.ToLower(strings.TrimSpace(q))
	if len(qClean) < 4 {
		return nil, nil
	}
	normQ := strings.Join(strings.Fields(qClean), " ")
	type ytVidMatch struct {
		vid   string
		exact bool
	}
	var matched []ytVidMatch
	likePat := "%" + qClean + "%"
	sqlStr := "SELECT v.video_id, COALESCE(v.title,'') FROM videos v JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE COALESCE(y.enabled,0)=1 AND (LOWER(COALESCE(v.title,'')) LIKE ? OR LOWER(v.video_id) = ?)"
	args := []any{likePat, qClean}
	if len(authorIDs) > 0 {
		ph := make([]string, len(authorIDs))
		for i := range authorIDs {
			ph[i] = "?"
		}
		inClause := strings.Join(ph, ",")
		sqlStr += " AND (y.author_id IN (" + inClause + ") OR ('youtube:' || y.channel_id) IN (" + inClause + "))"
		for _, aid := range authorIDs {
			args = append(args, aid)
		}
		for _, aid := range authorIDs {
			args = append(args, aid)
		}
	}
	sqlStr += " ORDER BY CASE WHEN LOWER(v.video_id) = ? THEN 0 WHEN LOWER(TRIM(COALESCE(v.title,''))) = ? THEN 1 ELSE 2 END, COALESCE(v.published_ts,0) DESC LIMIT ?"
	args = append(args, qClean, qClean, excl.FetchLimit(12, 500))
	_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
		vid := strings.TrimSpace(st.ColumnText(0))
		if vid == "" || (excl != nil && excl.MatchesKindID("youtube", vid)) {
			return nil
		}
		title := strings.Join(strings.Fields(strings.ToLower(strings.TrimSpace(st.ColumnText(1)))), " ")
		isExact := strings.EqualFold(vid, qClean) || (title != "" && title == normQ) || (len(normQ) >= 20 && title != "" && strings.Contains(title, normQ))
		matched = append(matched, ytVidMatch{vid: vid, exact: isExact})
		return nil
	}, args...)

	var ytTitleHits, ytExactHits []uint32
	for _, m := range matched {
		var exSrc string
		prefix := "youtube:" + m.vid + ":"
		_ = e.DB.Query("SELECT source FROM extra_vecs WHERE kind='youtube' AND source >= ? AND source < ? LIMIT 1", func(s2 *sqlite.Stmt) error {
			exSrc = s2.ColumnText(0)
			return nil
		}, prefix, "youtube:"+m.vid+";")
		var gid uint32
		if exSrc != "" {
			gid = getSynthGID(exSrc)
		} else {
			var trLang string
			var trGen int64
			_ = e.DB.Query("SELECT language, is_generated FROM transcripts WHERE video_id=? AND COALESCE(content_state,'complete')='complete' LIMIT 1", func(s3 *sqlite.Stmt) error {
				trLang = s3.ColumnText(0)
				trGen = s3.ColumnInt64(1)
				return nil
			}, m.vid)
			if trLang != "" {
				gid = getSynthGID(fmt.Sprintf("youtube:%s:%s:%v", m.vid, trLang, trGen != 0))
			}
		}
		if gid != 0 {
			ytTitleHits = append(ytTitleHits, gid)
			if m.exact {
				ytExactHits = append(ytExactHits, gid)
			}
		}
	}
	return ytTitleHits, ytExactHits
}

// researchLinkedIn serves Research(kind="linkedin") exclusively from
// linkedin_posts_fts / linkedin_posts joined to enabled linkedin_experts,
// never falling through to X tweets or articles.
func (e *Engine) researchLinkedIn(res *ResearchResult, qs []string, author string, days int, maxTok int, perAuth int, excl *ExcludeSet) *ResearchResult {
	if e == nil || e.DB == nil || !linkedInTableExists(e.DB, "linkedin_posts") {
		return res
	}
	seen := make(map[string]bool)
	perAuthCnt := make(map[string]int)
	usedTok := 0
	var allPassages []ResearchPassage

	queryOnce := func(matchExpr string) {
		if matchExpr == "" {
			return
		}
		var args []any
		where := "WHERE linkedin_posts_fts MATCH ? AND le.enabled = 1"
		args = append(args, matchExpr)
		if strings.TrimSpace(author) != "" {
			aNorm := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(author), "@"))
			if slug, _, ok := NormalizeLinkedInHandle(author); ok {
				aNorm = slug
			}
			where += " AND (LOWER(p.author_handle)=? OR LOWER(COALESCE(p.author_name,'')) LIKE ?)"
			args = append(args, aNorm, "%"+aNorm+"%")
		}
		if days > 0 {
			cutISO := time.Now().UTC().Add(-time.Duration(days) * 24 * time.Hour).Format(time.RFC3339)
			where += " AND COALESCE(NULLIF(p.posted_at,''), p.fetched_at, '') >= ?"
			args = append(args, cutISO)
		}
		args = append(args, excl.FetchLimit(24, 2000))
		_ = e.DB.Query(`SELECT p.post_id, p.author_handle, COALESCE(p.author_name,''), COALESCE(p.post_url,''),
			COALESCE(NULLIF(p.posted_at,''), p.fetched_at, ''), p.text
			FROM linkedin_posts_fts f
			JOIN linkedin_posts p ON p.post_id = f.post_id
			JOIN linkedin_experts le ON LOWER(le.handle) = LOWER(p.author_handle)
			`+where+`
			ORDER BY bm25(linkedin_posts_fts) ASC, COALESCE(NULLIF(p.posted_at,''), p.fetched_at, '') DESC
			LIMIT ?`, func(st *sqlite.Stmt) error {
			pid := st.ColumnText(0)
			if seen[pid] || (excl != nil && excl.MatchesKindID("linkedin", pid)) {
				return nil
			}
			handle := st.ColumnText(1)
			authKey := strings.ToLower(handle)
			if perAuthCnt[authKey] >= perAuth {
				return nil
			}
			name := strings.TrimSpace(st.ColumnText(2))
			authorDisp := "@" + handle
			if name != "" {
				authorDisp = name + " (@" + handle + ")"
			}
			postURL := strings.TrimSpace(st.ColumnText(3))
			dt := formatDateStr(st.ColumnText(4))
			txt := strings.TrimSpace(st.ColumnText(5))
			cost := int(float64(len(txt))/CharsPerToken) + 32
			if usedTok+cost > maxTok && len(allPassages) > 0 {
				res.NotShown++
				return nil
			}
			seen[pid] = true
			perAuthCnt[authKey]++
			usedTok += cost
			rel := math.Round(math.Max(0.45, 1.0-float64(len(allPassages))*0.05)*1000) / 1000
			allPassages = append(allPassages, ResearchPassage{
				Ref:     "linkedin:" + pid,
				Source:  "linkedin:" + pid,
				Kind:    "linkedin",
				Author:  authorDisp,
				Date:    dt,
				URL:     postURL,
				Text:    txt,
				StartMS: -1,
				State:   "complete",
				Score:   rel,
			})
			return nil
		}, args...)
	}

	for _, q := range qs {
		before := len(allPassages)
		fq := FTS5Query(q, false)
		queryOnce(fq)
		if len(allPassages) == before {
			fqOr := FTS5Query(q, true)
			if fqOr != fq {
				queryOnce(fqOr)
			}
		}
	}

	if len(allPassages) > 0 && linkedInTableExists(e.DB, "linkedin_media") {
		for i := range allPassages {
			pid := strings.TrimPrefix(allPassages[i].Ref, "linkedin:")
			_ = e.DB.Query(`SELECT COALESCE(vision_summary,'') FROM linkedin_media WHERE post_id=? AND COALESCE(vision_summary,'')!='' ORDER BY media_index ASC LIMIT 1`,
				func(st *sqlite.Stmt) error {
					allPassages[i].VisionSummary = strings.TrimSpace(st.ColumnText(0))
					return nil
				}, pid)
		}
	}
	res.Passages = allPassages
	res.Tokens = usedTok
	return res
}

// FormatPack formats a ResearchResult into the agent-facing Evidence Pack text.
func FormatPack(res *ResearchResult) string {
	if len(res.Ambiguous) > 0 {
		extra := ""
		if res.AmbiguousDetail != "" {
			extra = fmt.Sprintf(" These are separate author rows on different platforms: %s.", res.AmbiguousDetail)
		}
		return fmt.Sprintf("AMBIGUOUS_AUTHOR: candidates %s.%s Re-run with a specific handle.",
			strings.Join(res.Ambiguous, ", "), extra)
	}
	if res.AuthorNotFound != "" {
		return fmt.Sprintf("Author '%s' is not in the archive. Call list_experts to see who is.", res.AuthorNotFound)
	}
	kindTag := ""
	if strings.TrimSpace(res.Kind) != "" {
		kindTag = " | kind=" + strings.TrimSpace(res.Kind)
	}
	if len(res.Passages) == 0 {
		note := ""
		if res.Degraded {
			note = " Semantic model unavailable; keyword matching only."
		}
		if res.Kind == "linkedin" {
			return fmt.Sprintf("EVIDENCE PACK%s | queries: %v | 0 passages (no matching LinkedIn posts found). Try different wording or drop filters.",
				kindTag, res.Queries)
		}
		if len(res.Queries) == 0 {
			return fmt.Sprintf("No relevant passages found for this reference (index: %d chunks).%s Try searching by topic keywords, dropping filters, or calling archive_status to check coverage.",
				res.IndexChunks, note)
		}
		return fmt.Sprintf("No relevant passages for %v (index: %d chunks).%s Try different wording, drop filters, or call archive_status to check coverage.",
			res.Queries, res.IndexChunks, note)
	}
	srcs := make(map[string]bool)
	auths := make(map[string]bool)
	for _, p := range res.Passages {
		srcs[p.Source] = true
		auths[p.Author] = true
	}
	var weak string
	if len(res.Queries) > 0 && !res.Degraded && res.HasBestSem && res.BestSem < WeakCovSim && !res.HasExactMatch {
		weak = fmt.Sprintf("WEAK COVERAGE: best semantic similarity %.2f is below %.2f - rel is rank within query, not match quality; reword before trusting these passages.\n",
			res.BestSem, WeakCovSim)
	}
	var out []string
	out = append(out, fmt.Sprintf("EVIDENCE PACK%s | queries: %v | %d passages, %d sources, %d authors | ~%d/%d tokens",
		kindTag, res.Queries, len(res.Passages), len(srcs), len(auths), res.Tokens, res.MaxTokens))
	if res.Degraded {
		out = append(out, "[DEGRADED: semantic model unavailable; keyword retrieval only]")
	}
	kindLabel := map[string]string{"tweet": "X", "article": "X Article", "youtube": "YouTube", "linkedin": "LinkedIn"}
	currentCluster := ""
	for i, p := range res.Passages {
		if p.Cluster != "" && p.Cluster != currentCluster {
			currentCluster = p.Cluster
			out = append(out, currentCluster)
		}
		lbl := kindLabel[p.Kind]
		if lbl == "" {
			lbl = p.Kind
		}
		when := ""
		if p.StartMS >= 0 {
			when = " @ " + formatMMSS(p.StartMS)
		}
		warn := ""
		if p.State != "" && p.State != "complete" {
			warn = fmt.Sprintf(" [%s]", p.State)
		}
		badges := ""
		if p.Badges != "" {
			badges = " " + p.Badges
		}
		out = append(out, fmt.Sprintf("[%d] %s | %s | %s%s | rel %.3f%s%s", i+1, lbl, p.Author, p.Date, when, p.Score, warn, badges))
		extra := ""
		if p.Thread != "" {
			extra = fmt.Sprintf(" (in thread:%s)", p.Thread)
		}
		out = append(out, fmt.Sprintf("    ref: %s%s | %s", p.Ref, extra, formatLink(p.URL, p.StartMS)))
		if p.Title != "" {
			out = append(out, "    title: "+p.Title)
		}
		out = append(out, "    "+strings.ReplaceAll(strings.TrimSpace(p.Text), "\n", "\n    "))
		if vs := strings.TrimSpace(p.VisionSummary); vs != "" {
			out = append(out, "  ↳ Visual: "+truncateOneLine(vs, 140))
		}
	}
	if res.NotShown > 0 {
		out = append(out, fmt.Sprintf("-- %d more relevant passages not shown. Expand a passage with read_source(ref); narrow with author=/kind=/days=; find similar with related_content(ref).", res.NotShown))
	}
	out = append(out, "-- Archived != endorsed: these are what experts said, not verified facts. Visual media in X posts is analyzed by Vision LLM when downloaded; call read_media(ref) or pull(refs=[...]) to inspect images.")
	return weak + strings.Join(out, "\n")
}

// ----------------------------------------------------------------------
// Manifest-first retrieval: search -> choose -> pull -> narrow
// ----------------------------------------------------------------------

type ManifestParams struct {
	Queries        []string
	RowsPerQuery   int
	Offset         int
	Kind           string
	Author         string
	Days           int
	PreferRecent   bool
	BookmarkedOnly bool
	AuthorWeights  map[string]float64
	Exclude        *ExcludeSet
}

type manifestRow struct {
	Ref          string
	Kind         string
	Family       string
	Author       string
	Date         string
	Title        string
	Desc         string
	Prov         string
	Tokens       int
	Ranges       [][2]int64
	Rel          float64
	Raw          float64
	BestGID      uint32
	ChunkGIDs    []uint32
	Cluster      string
	BoxesPending bool
	Badges       string
}

type topicBox struct {
	ID           string `json:"id"`
	Title        string `json:"title"`
	Summary      string `json:"summary"`
	Description  string `json:"description"`
	Chunks       []int  `json:"chunks"`
	Unclassified bool   `json:"unclassified"`
}

func (e *Engine) rememberManifest(it *manifestRow) {
	e.cacheMu.Lock()
	defer e.cacheMu.Unlock()
	if e.cache == nil {
		e.cache = make(map[string]*manifestCacheItem, 256)
	}
	e.cache[it.Ref] = &manifestCacheItem{
		Ref:       it.Ref,
		Kind:      it.Kind,
		Author:    it.Author,
		Date:      it.Date,
		Title:     it.Title,
		Desc:      it.Desc,
		Prov:      it.Prov,
		Tokens:    it.Tokens,
		Ranges:    it.Ranges,
		ChunkGIDs: it.ChunkGIDs,
	}
	e.order = append(e.order, it.Ref)
	for len(e.cache) > 4000 && len(e.order) > 0 {
		oldest := e.order[0]
		e.order = e.order[1:]
		delete(e.cache, oldest)
	}
}

// tweetBadges annotates tweet ids for search/research manifests (Wave 33):
// "[img:N vision]" / "[img:N]" when the tweet has downloaded media in
// tweet_media (vision/OCR-indexed counts as vision), and "[quote-parent]"
// when the tweet is a non-watchlist author quoted by a watched tweet.
func (e *Engine) tweetBadges(ids []string) map[string]string {
	out := make(map[string]string)
	seen := make(map[string]bool)
	var uniq []string
	for _, id := range ids {
		id = strings.TrimSpace(id)
		if id != "" && !seen[id] {
			seen[id] = true
			uniq = append(uniq, id)
		}
	}
	if len(uniq) == 0 || e.DB == nil {
		return out
	}
	imgBadge := make(map[string]string)
	qpSet := make(map[string]bool)
	for start := 0; start < len(uniq); start += 400 {
		end := min(start+400, len(uniq))
		part := uniq[start:end]
		ph := make([]string, len(part))
		args := make([]any, len(part))
		for i, id := range part {
			ph[i] = "?"
			args[i] = id
		}
		inList := strings.Join(ph, ",")
		_ = e.DB.Query("SELECT tweet_id, COUNT(*), SUM(CASE WHEN COALESCE(vision_summary,'')!='' OR COALESCE(ocr_text,'')!='' THEN 1 ELSE 0 END) FROM tweet_media WHERE tweet_id IN ("+inList+") AND COALESCE(local_path,'')<>'' GROUP BY tweet_id",
			func(st *sqlite.Stmt) error {
				n := st.ColumnInt64(1)
				hasVision := st.ColumnInt64(2) > 0
				badge := fmt.Sprintf("[img:%d]", n)
				if hasVision {
					badge = fmt.Sprintf("[img:%d vision]", n)
				}
				imgBadge[st.ColumnText(0)] = badge
				return nil
			}, args...)
		_ = e.DB.Query("SELECT tweet_id FROM tweets WHERE tweet_id IN ("+inList+") AND lower(ltrim(author_handle,'@')) NOT IN (SELECT lower(ltrim(handle,'@')) FROM watchlist) AND tweet_id IN (SELECT quote_tweet_id FROM tweets WHERE lower(ltrim(author_handle,'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist) AND quote_tweet_id IS NOT NULL AND quote_tweet_id!='')",
			func(st *sqlite.Stmt) error {
				qpSet[st.ColumnText(0)] = true
				return nil
			}, args...)
	}
	for _, id := range uniq {
		var parts []string
		if b := imgBadge[id]; b != "" {
			parts = append(parts, b)
		}
		if qpSet[id] {
			parts = append(parts, "[quote-parent]")
		}
		if len(parts) > 0 {
			out[id] = strings.Join(parts, " ")
		}
	}
	return out
}

func sourceOfRef(ref string) string {
	s := strings.SplitN(ref, "#", 2)[0]
	s = strings.SplitN(s, "@", 2)[0]
	return s
}

func xRefIdentity(ref string) string {
	idx := strings.IndexByte(ref, ':')
	if idx <= 0 {
		return ""
	}
	k := ref[:idx]
	if k != "tweet" && k != "thread" && k != "article" {
		return ""
	}
	rest := strings.SplitN(ref[idx+1:], "#", 2)[0]
	if isAllDigits(rest) {
		return rest
	}
	return ""
}

func rangeLabel(runs [][2]int64) string {
	var parts []string
	for _, r := range runs {
		if r[0] >= 0 && r[1] >= 0 {
			parts = append(parts, fmt.Sprintf("%s-%s", formatMMSS(r[0]), formatMMSS(r[1])))
		}
	}
	return strings.Join(parts, ", ")
}

func chunkRuns(idxs []int) [][2]int {
	if len(idxs) == 0 {
		return nil
	}
	sort.Ints(idxs)
	var out [][2]int
	for _, v := range idxs {
		if len(out) > 0 && v == out[len(out)-1][1]+1 {
			out[len(out)-1][1] = v
		} else if len(out) == 0 || v != out[len(out)-1][1] {
			out = append(out, [2]int{v, v})
		}
	}
	return out
}

func (e *Engine) ManifestSearch(p ManifestParams) (string, error) {
	var qs []string
	for _, q := range p.Queries {
		if t := strings.TrimSpace(q); t != "" {
			qs = append(qs, t)
			if len(qs) >= 6 {
				break
			}
		}
	}
	if len(qs) == 0 {
		return "", fmt.Errorf("Provide 1-6 non-empty queries.")
	}
	rpq := p.RowsPerQuery
	if rpq <= 0 {
		rpq = 8
	}
	rpq = max(1, min(rpq, 25))
	offset := max(0, p.Offset)

	wantedKind, err := NormalizeKind(p.Kind)
	if err != nil {
		return "", err
	}
	if p.Exclude != nil {
		p.Exclude.ExpandThreads(e.DB)
	}
	if p.BookmarkedOnly {
		if wantedKind != "" && wantedKind != "tweet" {
			return "", fmt.Errorf("bookmarked_only=true only supports X tweets (got kind=%q)", wantedKind)
		}
		return e.bookmarkedManifestSearch(qs, p.Author, p.Days, rpq, offset, p.Exclude), nil
	}
	if wantedKind == "linkedin" {
		return e.linkedInManifestSearch(qs, p.Author, p.Days, rpq, offset, p.Exclude), nil
	}
	var authorIDs []string
	if strings.TrimSpace(p.Author) != "" {
		ar := e.ResolveAuthorFilter(p.Author)
		if ar.Ambiguous {
			return fmt.Sprintf("AMBIGUOUS_AUTHOR: candidates %s. Re-run with a specific handle.", e.DescribeAuthorCandidates(ar.Candidates)), nil
		}
		if ar.AuthorID == "" {
			return fmt.Sprintf("Author '%s' is not in the archive. Call list_experts.", p.Author), nil
		}
		authorIDs = ar.AllIDs()
	}
	flt, ok := e.buildFilter(wantedKind, authorIDs, p.Days, 0)
	if !ok || e.IVF == nil || e.IVF.NVec == 0 {
		return "SEARCH UNAVAILABLE: archive index is empty.", nil
	}

	type scoredQuery struct {
		q             string
		fused         map[uint32]float64
		order         []uint32
		deg           bool
		bestSim       *float64
		hasExactMatch bool
	}
	const synthGIDBase uint32 = 0x80000000
	synthGIDBySrc := make(map[string]uint32)
	synthSrcByGID := make(map[uint32]string)
	nextSynthGID := synthGIDBase
	getSynthGID := func(src string) uint32 {
		if g, exists := synthGIDBySrc[src]; exists {
			return g
		}
		g := nextSynthGID
		nextSynthGID++
		synthGIDBySrc[src] = g
		synthSrcByGID[g] = src
		return g
	}

	var allScored []scoredQuery
	neededGIDs := make(map[uint32]bool)
	synthRowsAll := make(map[uint32]*ChunkRow)
	nowSec := float64(time.Now().Unix())
	recs := e.IVF.Meta.Records
	authorsTbl := e.IVF.Meta.Authors

	for _, q := range qs {
		var ranked [][]uint32
		deg := false
		var bestSim *float64
		var qVec []float32
		qVec, _ = e.EmbedCached(q)
		if qVec == nil {
			deg = true
		} else {
			hits, best, hasBest, err := e.IVF.Search(qVec, flt, p.Exclude.FetchLimit(200, 2000), false)
			if err != nil {
				return "", err
			}
			if hasBest {
				b := best
				bestSim = &b
			}
			merged := make([]vectors.ScoredHit, 0, len(hits)+64)
			merged = append(merged, hits...)
			var extraHits []vectors.ScoredHit
			e.scoreExtraVecs(qVec, flt, func(src string, sim float64) {
				if p.Exclude != nil && p.Exclude.MatchesSource(src) {
					return
				}
				if bestSim == nil || sim > *bestSim {
					b := sim
					bestSim = &b
				}
				extraHits = append(extraHits, vectors.ScoredHit{GID: getSynthGID(src), Score: sim})
			})
			if len(extraHits) > 100 {
				sort.Slice(extraHits, func(i, j int) bool {
					if extraHits[i].Score != extraHits[j].Score {
						return extraHits[i].Score > extraHits[j].Score
					}
					return extraHits[i].GID < extraHits[j].GID
				})
				extraHits = extraHits[:100]
			}
			if len(extraHits) > 0 {
				merged = append(merged, extraHits...)
				sort.Slice(merged, func(i, j int) bool {
					if merged[i].Score != merged[j].Score {
						return merged[i].Score > merged[j].Score
					}
					return merged[i].GID < merged[j].GID
				})
				mergedCap := p.Exclude.FetchLimit(260, 2000)
				if len(merged) > mergedCap {
					merged = merged[:mergedCap]
				}
			}
			ids := make([]uint32, len(merged))
			for i, h := range merged {
				ids[i] = h.GID
			}
			ranked = append(ranked, ids)
		}
		if lex := e.chunkLexicalHits(q, wantedKind, authorIDs, p.Days, "", p.Exclude, 200); len(lex) > 0 {
			ranked = append(ranked, lex)
		}
		exactGIDs := make(map[uint32]bool)
		hasExactMatch := false
		if (wantedKind == "" || wantedKind == "youtube") && e.DB != nil {
			ytTitleHits, ytExactHits := e.queryYTTitleHits(q, authorIDs, getSynthGID, p.Exclude)
			if len(ytTitleHits) > 0 {
				ranked = append(ranked, ytTitleHits)
			}
			for _, eg := range ytExactHits {
				exactGIDs[eg] = true
			}
		}
		fused := make(map[uint32]float64)
		for li, lst := range ranked {
			for rank, gid := range lst {
				rrf := 1.0 / float64(60+rank+1)
				fused[gid] += rrf
				// extra_vecs-only YouTube rows are absent from chunk_meta so chunkLexicalHits
				// cannot emit a 2nd RRF list for them; compensate strong semantic top hits.
				if li == 0 && gid >= synthGIDBase && rank < 25 {
					if src, ok := synthSrcByGID[gid]; ok && strings.HasPrefix(src, "youtube:") {
						fused[gid] += rrf
					}
				}
			}
		}
		var synthInQ []uint32
		for gid := range fused {
			if gid >= synthGIDBase {
				if _, ok := synthRowsAll[gid]; !ok {
					synthInQ = append(synthInQ, gid)
				}
			}
		}
		if len(synthInQ) > 0 {
			for g, row := range e.hydrateSynthSources(synthInQ, synthSrcByGID) {
				synthRowsAll[g] = row
			}
		}
		for gid := range fused {
			if gid >= synthGIDBase && synthRowsAll[gid] == nil {
				delete(fused, gid)
			}
		}
		qHalfLife, qBoostWeight, qStalePenalty, qStaleAgeDays := detectTemporalIntent([]string{q}, p.PreferRecent)
		for gid := range fused {
			var decay float64 = 0.3
			ageDays := 9999.0
			dts := vectors.UnknownDate
			if gid >= synthGIDBase {
				if c := synthRowsAll[gid]; c != nil {
					dts = c.DateTS
				}
			} else if int(gid) < len(recs) {
				dts = recs[gid].DateTS
			}
			if dts != vectors.UnknownDate && dts > 0 {
				ageDays = math.Max(0.0, (nowSec-float64(dts))/86400.0)
				decay = math.Exp(-math.Log(2.0) * ageDays / qHalfLife)
			}
			fused[gid] *= 1.0 + qBoostWeight*decay
			if p.Days == 0 && qStalePenalty < 1.0 && ageDays > qStaleAgeDays {
				fused[gid] *= qStalePenalty
			}
			if len(p.AuthorWeights) > 0 {
				if gid >= synthGIDBase {
					if c := synthRowsAll[gid]; c != nil {
						if aw := AuthorWeight(p.AuthorWeights, c.AuthorID, c.Author); aw != 1.0 {
							fused[gid] *= aw
						}
					}
				} else if int(gid) < len(recs) {
					aid := ""
					aidx := recs[gid].AuthorIdx
					if int(aidx) < len(authorsTbl) {
						aid = authorsTbl[aidx]
					}
					aw := AuthorWeight(p.AuthorWeights, aid, "")
					if aw != 1.0 {
						fused[gid] *= aw
					}
				}
			}
		}
		if len(exactGIDs) > 0 {
			maxScore := 0.0
			for _, sc := range fused {
				if sc > maxScore {
					maxScore = sc
				}
			}
			for eg := range exactGIDs {
				if _, ok := fused[eg]; ok {
					fused[eg] = maxScore*10.0 + 1.0
					hasExactMatch = true
				}
			}
		}
		// chunk_order: head 80 + 25 per family
		baseOrder := make([]uint32, 0, len(fused))
		for g := range fused {
			baseOrder = append(baseOrder, g)
		}
		sort.Slice(baseOrder, func(i, j int) bool { return fused[baseOrder[i]] > fused[baseOrder[j]] })
		headCap := p.Exclude.FetchLimit(80, 1200)
		famCap := p.Exclude.FetchLimit(25, 400)
		headLim := min(headCap, len(baseOrder))
		inHead := make(map[uint32]bool, headLim)
		order := make([]uint32, 0, headLim+famCap*3)
		for _, g := range baseOrder[:headLim] {
			inHead[g] = true
			order = append(order, g)
			neededGIDs[g] = true
		}
		famCount := make(map[uint8]int, 3)
		for _, g := range baseOrder {
			var kc uint8
			if g >= synthGIDBase {
				c := synthRowsAll[g]
				if c == nil {
					continue
				}
				switch c.Kind {
				case "youtube":
					kc = 1
				case "article":
					kc = 2
				default:
					kc = 0
				}
			} else if int(g) < len(recs) {
				kc = recs[g].KindCode
			} else {
				continue
			}
			if famCount[kc] >= famCap {
				continue
			}
			famCount[kc]++
			if !inHead[g] {
				order = append(order, g)
				neededGIDs[g] = true
			}
		}
		allScored = append(allScored, scoredQuery{q: q, fused: fused, order: order, deg: deg, bestSim: bestSim, hasExactMatch: hasExactMatch})
	}

	gidsList := make([]uint32, 0, len(neededGIDs))
	for g := range neededGIDs {
		if g < synthGIDBase {
			gidsList = append(gidsList, g)
		}
	}
	chunkMap := e.fetchChunksByGIDs(gidsList, true)
	for g := range neededGIDs {
		if g >= synthGIDBase {
			if row := synthRowsAll[g]; row != nil {
				chunkMap[g] = row
			}
		}
	}

	out := []string{fmt.Sprintf("MANIFESTS for %d queries | no passage text included | choose rows, then pull(refs=[...], budget=...)", len(qs))}
	seenGlob := make(map[string]string)
	richness := map[string]int{"article": 2, "thread": 1, "tweet": 0}
	rowLabels := map[string]string{"tweet": "X post", "thread": "X thread", "article": "X article", "box": "YouTube topic", "segment": "YouTube segment", "linkedin": "LinkedIn"}

	for qn, sq := range allScored {
		type candEntry struct {
			ref  string
			raw  float64
			best uint32
		}
		cands := make(map[string]candEntry)

		// Preload side metadata referenced by chunks in sq.order
		twSet := make(map[string]bool)
		thSet := make(map[string]bool)
		arSet := make(map[string]bool)
		ytSet := make(map[string]bool)
		for _, g := range sq.order {
			c := chunkMap[g]
			if c == nil {
				continue
			}
			par := c.Source
			if c.AI && c.Parent != "" {
				par = c.Parent
			}
			switch {
			case strings.HasPrefix(par, "tweet:"):
				twSet[par[6:]] = true
				if c.ThreadID != "" {
					thSet[c.ThreadID] = true
				}
			case strings.HasPrefix(par, "thread:"):
				thSet[par[7:]] = true
			case strings.HasPrefix(par, "article:"):
				arSet[par[8:]] = true
			case strings.HasPrefix(par, "youtube:"):
				ytSet[par] = true
			}
		}
		tweetInfo := e.fetchTweetSideInfo(twSet)
		threadInfo := e.fetchThreadSideInfo(thSet)
		articleInfo := e.fetchArticleSideInfo(arSet)
		videoInfo := e.fetchVideoSideInfo(ytSet)

		for _, g := range sq.order {
			c := chunkMap[g]
			if c == nil {
				continue
			}
			var refs []string
			if c.AI {
				if c.Kind == "youtube" {
					vi := videoInfo[c.Parent]
					if c.Box != "" && vi != nil {
						for _, b := range vi.boxes {
							if b.ID == c.Box {
								refs = []string{fmt.Sprintf("%s@box:%s", c.Parent, c.Box)}
								break
							}
						}
					}
				} else if c.Parent != "" {
					refs = []string{c.Parent}
				}
			} else if c.Kind == "tweet" {
				if c.ThreadID != "" {
					if th := threadInfo[c.ThreadID]; th != nil && len(th.memberIDs) >= 2 {
						refs = []string{"thread:" + c.ThreadID}
					}
				}
				if len(refs) == 0 {
					refs = []string{c.Source}
				}
			} else if c.Kind == "article" {
				refs = []string{c.Source}
			} else {
				vi := videoInfo[c.Source]
				var hit, real []topicBox
				if vi != nil {
					for _, b := range vi.boxes {
						for _, ci := range b.Chunks {
							if ci == c.Idx {
								hit = append(hit, b)
								if !b.Unclassified {
									real = append(real, b)
								}
								break
							}
						}
					}
				}
				chosenBoxes := real
				if len(chosenBoxes) == 0 {
					chosenBoxes = hit
				}
				for _, b := range chosenBoxes {
					refs = append(refs, fmt.Sprintf("%s@box:%s", c.Source, b.ID))
				}
				if len(refs) == 0 {
					refs = []string{c.Ref}
				}
			}
			if p.Exclude != nil && c.Ref != "" && p.Exclude.MatchesRef(c.Ref) {
				continue
			}
			for _, r := range refs {
				if p.Exclude != nil && (p.Exclude.MatchesRef(r) || p.Exclude.MatchesSource(c.Source)) {
					continue
				}
				if strings.HasPrefix(r, "tweet:") {
					if ti := tweetInfo[r[6:]]; ti != nil && (ti.cls == "ad" || ti.cls == "story") {
						continue
					}
				}
				if _, exists := cands[r]; !exists {
					cands[r] = candEntry{ref: r, raw: sq.fused[g], best: g}
				}
			}
		}

		// Collapse duplicate X sources (article > thread > tweet)
		keptX := make(map[string]string)
		dropped := 0
		for r, ce := range cands {
			xid := xRefIdentity(r)
			if xid == "" {
				continue
			}
			curRef, ok := keptX[xid]
			if !ok {
				keptX[xid] = r
				continue
			}
			curCE := cands[curRef]
			kNew := strings.SplitN(r, ":", 2)[0]
			kCur := strings.SplitN(curRef, ":", 2)[0]
			if ce.raw > curCE.raw || (ce.raw == curCE.raw && richness[kNew] > richness[kCur]) {
				delete(cands, curRef)
				keptX[xid] = r
			} else {
				delete(cands, r)
			}
			dropped++
		}

		candSorted := make([]candEntry, 0, len(cands))
		topRaw := 0.0
		for _, ce := range cands {
			candSorted = append(candSorted, ce)
			if ce.raw > topRaw {
				topRaw = ce.raw
			}
		}
		if topRaw == 0 {
			topRaw = 1.0
		}
		sort.Slice(candSorted, func(i, j int) bool {
			if candSorted[i].raw != candSorted[j].raw {
				return candSorted[i].raw > candSorted[j].raw
			}
			return candSorted[i].ref < candSorted[j].ref
		})

		var items []*manifestRow
		var keptVecs [][]float32
		perVideo := make(map[string]int)
		for _, ce := range candSorted {
			if strings.HasPrefix(ce.ref, "youtube:") && strings.Contains(ce.ref, "#") {
				vsrc := sourceOfRef(ce.ref)
				if perVideo[vsrc] >= 2 {
					continue
				}
				perVideo[vsrc]++
			}
			it := e.buildManifestItem(ce.ref, ce.best, chunkMap[ce.best], tweetInfo, threadInfo, articleInfo, videoInfo)
			if it == nil {
				continue
			}
			if (it.Kind == "tweet" || it.Kind == "thread") && len(chunkMap[ce.best].Vec) > 0 {
				v := chunkMap[ce.best].Vec
				nearDup := false
				for _, kv := range keptVecs {
					if vectors.Cosine(v, kv) > 0.93 {
						nearDup = true
						break
					}
				}
				if nearDup {
					dropped++
					continue
				}
				keptVecs = append(keptVecs, v)
			}
			boostedRaw := ce.raw * recencyBoostForDate(it.Date)
			it.Raw = boostedRaw
			it.BestGID = ce.best
			items = append(items, it)
		}
		if len(items) > 0 {
			sort.SliceStable(items, func(i, j int) bool {
				if items[i].Raw != items[j].Raw {
					return items[i].Raw > items[j].Raw
				}
				return items[i].Ref < items[j].Ref
			})
			maxBoosted := items[0].Raw
			if maxBoosted <= 0 {
				maxBoosted = topRaw
			}
			for _, it := range items {
				it.Rel = math.Min(1.0, math.Round((it.Raw/maxBoosted)*100)/100)
			}
		}

		if wantedKind == "" {
			liItems := e.linkedInManifestHitsWithExclude(sq.q, p.Author, p.Days, min(rpq, 4), p.Exclude)
			if len(liItems) > 0 {
				existingLI := make(map[string]bool, len(items))
				for _, it := range items {
					existingLI[it.Ref] = true
				}
				for _, li := range liItems {
					if !existingLI[li.Ref] {
						existingLI[li.Ref] = true
						items = append(items, li)
					}
				}
			}
		}
		if wantedKind == "" || wantedKind == "tweet" {
			mediaItems := e.mediaManifestHitsWithExclude(sq.q, p.Author, p.Days, min(rpq, 8), p.Exclude)
			if len(mediaItems) > 0 {
				existing := make(map[string]int, len(items))
				for idx, it := range items {
					existing[it.Ref] = idx
				}
				for _, mi := range mediaItems {
					if idx, ok := existing[mi.Ref]; ok {
						if mi.Rel > items[idx].Rel {
							items[idx].Rel = mi.Rel
						}
						if !strings.Contains(items[idx].Desc, "[vision]") && mi.Desc != "" {
							items[idx].Desc = mi.Desc
							items[idx].Prov = "vision"
						}
					} else {
						existing[mi.Ref] = len(items)
						items = append(items, mi)
					}
				}
				sort.SliceStable(items, func(i, j int) bool {
					if items[i].Rel != items[j].Rel {
						return items[i].Rel > items[j].Rel
					}
					return items[i].Raw > items[j].Raw
				})
			}
		}

		if sq.hasExactMatch && len(items) > 1 {
			trimmed := make([]*manifestRow, 0, len(items))
			for _, it := range items {
				if it.Rel >= 0.15 || len(trimmed) == 0 {
					trimmed = append(trimmed, it)
				}
			}
			items = trimmed
		}
		items = paginateBalanced(items, offset, rpq)

		// Deterministic presentation clustering (threshold 0.82).
		// Preserve unclustered rows (e.g., direct Vision LLM mediaManifestHits whose BestGID==0
		// or absent from chunkMap) so screenshot/chart matches are never dropped.
		clusterGIDs := make([]uint32, 0, len(items))
		clusterScores := make(map[uint32]float64, len(items))
		buckets := make(map[uint32][]*manifestRow, len(items))
		var unclustered []*manifestRow
		for _, it := range items {
			if it.BestGID == 0 || chunkMap[it.BestGID] == nil {
				unclustered = append(unclustered, it)
				continue
			}
			clusterGIDs = append(clusterGIDs, it.BestGID)
			clusterScores[it.BestGID] = it.Raw
			buckets[it.BestGID] = append(buckets[it.BestGID], it)
		}
		clusters := clusterTopics(clusterGIDs, chunkMap, clusterScores, 0.82)
		var orderedItems []*manifestRow
		for _, cl := range clusters {
			for _, gid := range cl.Members {
				if len(buckets[gid]) > 0 {
					mem := buckets[gid][0]
					buckets[gid] = buckets[gid][1:]
					mem.Cluster = cl.Label
					orderedItems = append(orderedItems, mem)
				}
			}
		}
		if len(unclustered) > 0 {
			var uncVis, uncLI []*manifestRow
			for _, u := range unclustered {
				if u.Kind == "linkedin" {
					uncLI = append(uncLI, u)
				} else {
					uncVis = append(uncVis, u)
				}
			}
			if len(uncVis) > 0 {
				vLabel := fmt.Sprintf("Topic: Visual & Screenshot Matches (×%d)", len(uncVis))
				for _, u := range uncVis {
					u.Cluster = vLabel
				}
				if len(orderedItems) == 0 || uncVis[0].Rel >= orderedItems[0].Rel {
					orderedItems = append(uncVis, orderedItems...)
				} else {
					orderedItems = append(orderedItems, uncVis...)
				}
			}
			if len(uncLI) > 0 {
				lLabel := fmt.Sprintf("Topic: LinkedIn Matches (×%d)", len(uncLI))
				for _, u := range uncLI {
					u.Cluster = lLabel
				}
				orderedItems = append(orderedItems, uncLI...)
			}
		}
		if len(orderedItems) > 0 {
			items = orderedItems
		}
		// Wave 33: media / quote-parent badges for tweet rows.
		{
			var ids []string
			for _, it := range items {
				if it.Kind == "tweet" {
					if id := xRefIdentity(it.Ref); id != "" {
						ids = append(ids, id)
					}
				}
			}
			badges := e.tweetBadges(ids)
			for _, it := range items {
				if it.Kind == "tweet" {
					it.Badges = badges[xRefIdentity(it.Ref)]
				}
			}
		}
		for _, it := range items {
			e.rememberManifest(it)
		}

		qual := ""
		if sq.bestSim != nil {
			qual = fmt.Sprintf(" | best sem %.2f", *sq.bestSim)
		}
		degNote := ""
		if sq.deg {
			degNote = " | [semantic model unavailable: keyword only]"
		}
		dropNote := ""
		if dropped > 0 {
			dropNote = fmt.Sprintf(" | %d duplicate rows hidden", dropped)
		}
		hasStrongVision := len(items) > 0 && items[0].Prov == "vision" && items[0].Rel >= 0.80
		visNote := ""
		if hasStrongVision {
			visNote = " | [vision match]"
		}
		out = append(out, fmt.Sprintf("\nQUERY %d/%d: %q | %d rows%s%s%s%s", qn+1, len(qs), sq.q, len(items), qual, visNote, degNote, dropNote))
		if sq.bestSim != nil && *sq.bestSim < WeakCovSim && !hasStrongVision && !sq.hasExactMatch {
			out = append(out, fmt.Sprintf("  WEAK COVERAGE: best semantic similarity %.2f is below %.2f - rel is rank within this query, not match quality; reword before trusting these rows.",
				*sq.bestSim, WeakCovSim))
		}
		if len(items) == 0 {
			out = append(out, "  (no relevant rows; try other wording, drop filters, or archive_status)")
		}
		curCluster := ""
		for idx, it := range items {
			if it.Cluster != "" && it.Cluster != curCluster {
				curCluster = it.Cluster
				out = append(out, "  "+curCluster)
			}
			lbl := fmt.Sprintf("Q%d.%d", qn+1, idx+1)
			same := seenGlob[it.Ref]
			if same == "" {
				seenGlob[it.Ref] = lbl
			}
			badges := ""
			if it.Badges != "" {
				badges = " " + it.Badges
			}
			out = append(out, fmt.Sprintf("  %s | rel %.2f | ~%d tok | %s | %s | %s%s",
				lbl, it.Rel, it.Tokens, rowLabels[it.Kind], it.Author, it.Date, badges))
			out = append(out, "      ref: "+it.Ref)
			if same != "" {
				out = append(out, fmt.Sprintf("      (same item as %s; pull it once)", same))
				continue
			}
			if it.Kind == "box" || it.Kind == "segment" {
				rslice := it.Ranges
				if len(rslice) > 8 {
					rslice = rslice[:8]
				}
				if rl := strings.TrimSpace(rangeLabel(rslice)); rl != "" {
					out = append(out, fmt.Sprintf("      video: %s | at %s", it.Title, rl))
				} else {
					out = append(out, fmt.Sprintf("      video: %s", it.Title))
				}
			}
			out = append(out, fmt.Sprintf("      desc [%s]: %s", it.Prov, it.Desc))
		}
	}
	out = append(out, "\nNext: pull(refs=[...]) for chosen rows; narrow(refs=[...], question=...) to re-rank what you already have.")
	return strings.Join(out, "\n"), nil
}

func paginateBalanced(items []*manifestRow, offset, rpq int) []*manifestRow {
	if offset <= 0 {
		return selectBalancedManifest(items, rpq)
	}
	rest := items
	pos := 0
	for len(rest) > 0 {
		pick := selectBalancedManifest(rest, rpq)
		if len(pick) == 0 {
			return nil
		}
		if pos+rpq > offset {
			start := offset - pos
			if start < 0 {
				start = 0
			}
			if start < len(pick) {
				return pick[start:]
			}
			return nil
		}
		pos += len(pick)
		taken := make(map[*manifestRow]bool, len(pick))
		for _, it := range pick {
			taken[it] = true
		}
		next := rest[:0]
		for _, it := range rest {
			if !taken[it] {
				next = append(next, it)
			}
		}
		rest = next
	}
	return nil
}

func isVisionManifestRow(it *manifestRow) bool {
	if it == nil {
		return false
	}
	return it.Prov == "vision" || strings.HasPrefix(it.Desc, "[vision]")
}

func selectBalancedManifest(items []*manifestRow, k int) []*manifestRow {
	if k <= 0 {
		return nil
	}
	// Wave 72 Area E P1-1: Cap [vision] hits to at most min(3, 40% of limit) whenever
	// non-vision text/tweet/YT hits are available so broad GTM queries never return 8/8 [vision].
	nonVisionCount := 0
	for _, it := range items {
		if !isVisionManifestRow(it) {
			nonVisionCount++
		}
	}
	if nonVisionCount > 0 {
		visionCap := (k * 40) / 100
		if visionCap < 1 {
			visionCap = 1
		}
		if visionCap > 3 {
			visionCap = 3
		}
		filtered := make([]*manifestRow, 0, len(items))
		visTaken := 0
		for _, it := range items {
			if isVisionManifestRow(it) {
				if visTaken >= visionCap {
					continue
				}
				visTaken++
			}
			filtered = append(filtered, it)
		}
		items = filtered
	}
	if len(items) <= k {
		return items
	}
	var xItems, ytItems []*manifestRow
	for _, it := range items {
		if it.Family == "youtube" || it.Kind == "box" || it.Kind == "segment" {
			ytItems = append(ytItems, it)
		} else {
			xItems = append(xItems, it)
		}
	}
	// When both X (tweets/threads/articles) and YouTube hits exist, cap YouTube at
	// ceil(k/2) so long YouTube transcripts never drown out X posts on mixed queries.
	if len(xItems) > 0 && len(ytItems) > 0 {
		xTarget := min(len(xItems), (k+1)/2)
		if xTarget < 1 {
			xTarget = 1
		}
		ytCap := k - xTarget
		chosen := make([]*manifestRow, 0, k)
		taken := make(map[*manifestRow]bool, k)
		for i := 0; i < xTarget; i++ {
			chosen = append(chosen, xItems[i])
			taken[xItems[i]] = true
		}
		ytCount := 0
		for _, it := range items {
			if len(chosen) >= k {
				break
			}
			if taken[it] {
				continue
			}
			isYT := it.Family == "youtube" || it.Kind == "box" || it.Kind == "segment"
			if isYT && ytCount >= ytCap {
				continue
			}
			if isYT {
				ytCount++
			}
			chosen = append(chosen, it)
			taken[it] = true
		}
		for _, it := range items {
			if len(chosen) >= k {
				break
			}
			if !taken[it] {
				chosen = append(chosen, it)
				taken[it] = true
			}
		}
		idxOf := make(map[*manifestRow]int, len(items))
		for i, it := range items {
			idxOf[it] = i
		}
		sort.Slice(chosen, func(i, j int) bool { return idxOf[chosen[i]] < idxOf[chosen[j]] })
		if len(chosen) > k {
			chosen = chosen[:k]
		}
		return chosen
	}
	return items[:k]
}

// linkedInManifestHits queries linkedin_posts_fts / linkedin_posts for ManifestSearch.
func (e *Engine) linkedInManifestHits(q string, author string, days int, limit int) []*manifestRow {
	return e.linkedInManifestHitsWithExclude(q, author, days, limit, nil)
}

func (e *Engine) linkedInManifestHitsWithExclude(q string, author string, days int, limit int, excl *ExcludeSet) []*manifestRow {
	if e == nil || e.DB == nil || limit <= 0 || !linkedInTableExists(e.DB, "linkedin_posts") {
		return nil
	}
	fq := FTS5Query(q, false)
	fqOr := FTS5Query(q, true)
	if fq == "" && fqOr == "" {
		return nil
	}
	buildQuery := func(matchExpr string) []*manifestRow {
		if matchExpr == "" {
			return nil
		}
		// strict enabled=1 LinkedIn manifest query
		var args []any
		where := "WHERE linkedin_posts_fts MATCH ? AND le.enabled = 1"
		args = append(args, matchExpr)
		if strings.TrimSpace(author) != "" {
			aNorm := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(author), "@"))
			where += " AND (LOWER(p.author_handle)=? OR LOWER(COALESCE(p.author_name,'')) LIKE ?)"
			args = append(args, aNorm, "%"+aNorm+"%")
		}
		if days > 0 {
			cutISO := time.Now().UTC().Add(-time.Duration(days) * 24 * time.Hour).Format(time.RFC3339)
			where += " AND COALESCE(NULLIF(p.posted_at,''), p.fetched_at, '') >= ?"
			args = append(args, cutISO)
		}
		args = append(args, excl.FetchLimit(limit, 2000))
		var rows []*manifestRow
		_ = e.DB.Query(`SELECT p.post_id, p.author_handle, COALESCE(p.author_name,''), COALESCE(NULLIF(p.posted_at,''), p.fetched_at, ''), p.text, COALESCE(p.media_count, 0)
			FROM linkedin_posts_fts f
			JOIN linkedin_posts p ON p.post_id = f.post_id
			JOIN linkedin_experts le ON LOWER(le.handle) = LOWER(p.author_handle)
			`+where+`
			ORDER BY bm25(linkedin_posts_fts) ASC, COALESCE(NULLIF(p.posted_at,''), p.fetched_at, '') DESC
			LIMIT ?`, func(st *sqlite.Stmt) error {
			if len(rows) >= limit {
				return nil
			}
			pid := st.ColumnText(0)
			if excl != nil && excl.MatchesKindID("linkedin", pid) {
				return nil
			}
			handle := st.ColumnText(1)
			name := strings.TrimSpace(st.ColumnText(2))
			authorDisp := "@" + handle
			if name != "" {
				authorDisp = name + " (@" + handle + ")"
			}
			dt := formatDateStr(st.ColumnText(3))
			txt := strings.TrimSpace(st.ColumnText(4))
			mediaCnt := st.ColumnInt64(5)
			rel := math.Max(0.45, 0.88-float64(len(rows))*0.05)
			rows = append(rows, &manifestRow{
				Ref:    "linkedin:" + pid,
				Kind:   "linkedin",
				Family: "linkedin",
				Author: authorDisp,
				Date:   dt,
				Desc:   linkedInManifestPreview(txt, "", mediaCnt),
				Prov:   "linkedin",
				Tokens: int(float64(len(txt))/CharsPerToken) + 1,
				Rel:    rel,
				Raw:    rel,
			})
			return nil
		}, args...)
		return rows
	}
	rows := buildQuery(fq)
	if len(rows) == 0 && fqOr != fq {
		rows = buildQuery(fqOr)
	}
	return rows
}

// linkedInManifestPreview formats a deterministic, zero-LLM-cost single-line
// preview excerpt (~220 runes, normalized whitespace, ellipsis if truncated)
// with an optional [img:N vision] badge when mediaCount > 0. An AI summary wins
// if one exists.
func linkedInManifestPreview(text, aiSummary string, mediaCount int64) string {
	src := strings.TrimSpace(aiSummary)
	if src == "" {
		src = strings.TrimSpace(text)
	}
	preview := strings.Join(strings.Fields(src), " ")
	if preview == "" {
		preview = "[empty LinkedIn post]"
	} else {
		runes := []rune(preview)
		if len(runes) > 220 {
			preview = strings.TrimSpace(string(runes[:219])) + "…"
		}
	}
	if mediaCount > 0 {
		preview += fmt.Sprintf(" [img:%d vision]", mediaCount)
	}
	return preview
}

func (e *Engine) linkedInManifestSearch(qs []string, author string, days int, rpq int, offset int, excl *ExcludeSet) string {
	out := []string{fmt.Sprintf("MANIFESTS for %d queries | kind=linkedin | no passage text included | choose rows, then pull(refs=[...], budget=...)", len(qs))}
	for qn, q := range qs {
		rows := e.linkedInManifestHitsWithExclude(q, author, days, offset+rpq, excl)
		if offset > 0 {
			if offset < len(rows) {
				rows = rows[offset:]
			} else {
				rows = nil
			}
		}
		out = append(out, "", fmt.Sprintf("Q%d %q (%d rows)", qn+1, q, len(rows)))
		if len(rows) == 0 {
			out = append(out, "  (no LinkedIn matches)")
			continue
		}
		for _, it := range rows {
			out = append(out, fmt.Sprintf("  [LinkedIn] %s | %s | rel %.2f | ~%d tok | %s | ref: %s",
				it.Author, it.Date, it.Rel, it.Tokens, it.Desc, it.Ref))
		}
	}
	return strings.Join(out, "\n")
}

func (e *Engine) bookmarkedManifestSearch(qs []string, author string, days int, rpq int, offset int, excl *ExcludeSet) string {
	if rpq <= 0 {
		rpq = 10
	}
	if offset < 0 {
		offset = 0
	}
	out := []string{fmt.Sprintf("MANIFESTS for %d queries | bookmarked_only=true | no passage text included | choose rows, then pull(refs=[...], budget=...)", len(qs))}
	for qn, q := range qs {
		words := TokenizeWords(q)
		var activeWords []string
		for _, w := range words {
			if !stopWords[w] {
				activeWords = append(activeWords, w)
			}
		}
		var rows []string
		seen := map[string]bool{}
		// Wave 107 (Area E P2): prefer FTS5 BM25 relevance ranking for bookmarked manifests.
		if len(activeWords) > 0 {
			var ftsTerms []string
			for _, w := range activeWords {
				cw := strings.ReplaceAll(w, `"`, "")
				if cw != "" {
					ftsTerms = append(ftsTerms, `"`+cw+`"`)
				}
			}
			if len(ftsTerms) > 0 {
				ftsArgs := []any{strings.Join(ftsTerms, " OR ")}
				ftsWhere := "WHERE f.fts MATCH ? AND f.kind='tweet' AND COALESCE(t.is_bookmarked,0)=1"
				if strings.TrimSpace(author) != "" {
					aNorm := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(author), "@"))
					ftsWhere += " AND LOWER(ltrim(COALESCE(t.author_handle,''),'@')) = ?"
					ftsArgs = append(ftsArgs, aNorm)
				}
				if days > 0 {
					cutoff := time.Now().Unix() - int64(days)*86400
					ftsWhere += " AND COALESCE(t.posted_ts,0) >= ?"
					ftsArgs = append(ftsArgs, cutoff)
				}
				ftsSQL := `SELECT t.tweet_id, COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), COALESCE(t.posted_at,''), COALESCE(t.ai_summary,''), COALESCE(NULLIF(t.clean_text,''), t.raw_text, '')
					FROM fts f JOIN tweets t ON t.tweet_id = f.ext_id ` + ftsWhere + `
					ORDER BY bm25(fts) ASC, COALESCE(t.posted_ts,0) DESC LIMIT ?`
				if excl.Empty() {
					ftsSQL += " OFFSET ?"
					ftsArgs = append(ftsArgs, rpq, offset)
				} else {
					ftsArgs = append(ftsArgs, excl.FetchLimit(offset+rpq, 5000))
				}
				_ = e.DB.Query(ftsSQL, func(st *sqlite.Stmt) error {
					tid := st.ColumnText(0)
					if seen[tid] || (excl != nil && excl.MatchesKindID("tweet", tid)) {
						return nil
					}
					seen[tid] = true
					auth := st.ColumnText(1)
					dt := formatDateStr(st.ColumnText(2))
					desc := strings.TrimSpace(st.ColumnText(3))
					if desc == "" {
						desc = "[undescribed]"
					}
					toks := int(float64(len(st.ColumnText(4)))/CharsPerToken) + 1
					rows = append(rows, fmt.Sprintf("  [X bookmark] %s | %s | ~%d tok | %s | ref: tweet:%s",
						auth, dt, toks, clipWords(desc, DescMax), tid))
					return nil
				}, ftsArgs...)
			}
		}
		if len(rows) == 0 {
			var args []any
			// Wave 92A: Bharat's explicit bookmark is authoritative - never hide ad/story bookmarks.
			where := "WHERE COALESCE(is_bookmarked,0)=1"
			if len(activeWords) > 0 {
				var conds []string
				for _, w := range activeWords {
					pat := "%" + w + "%"
					conds = append(conds, "(LOWER(COALESCE(clean_text,'')) LIKE ? OR LOWER(COALESCE(ai_summary,'')) LIKE ? OR LOWER(COALESCE(author_handle,'')) LIKE ?)")
					args = append(args, pat, pat, pat)
					if len(conds) >= 8 {
						break
					}
				}
				if len(conds) > 0 {
					where += " AND (" + strings.Join(conds, " OR ") + ")"
				}
			}
			if strings.TrimSpace(author) != "" {
				aNorm := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(author), "@"))
				where += " AND LOWER(ltrim(COALESCE(author_handle,''),'@')) = ?"
				args = append(args, aNorm)
			}
			if days > 0 {
				cutoff := time.Now().Unix() - int64(days)*86400
				where += " AND COALESCE(posted_ts,0) >= ?"
				args = append(args, cutoff)
			}
			likeSQL := `SELECT tweet_id, COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), COALESCE(posted_at,''), COALESCE(ai_summary,''), COALESCE(NULLIF(clean_text,''), raw_text, '')
				FROM tweets ` + where + ` ORDER BY COALESCE(posted_ts,0) DESC, tweet_id DESC LIMIT ?`
			if excl.Empty() {
				likeSQL += " OFFSET ?"
				args = append(args, rpq, offset)
			} else {
				args = append(args, excl.FetchLimit(offset+rpq, 5000))
			}
			_ = e.DB.Query(likeSQL, func(st *sqlite.Stmt) error {
				tid := st.ColumnText(0)
				if excl != nil && excl.MatchesKindID("tweet", tid) {
					return nil
				}
				auth := st.ColumnText(1)
				dt := formatDateStr(st.ColumnText(2))
				desc := strings.TrimSpace(st.ColumnText(3))
				if desc == "" {
					// Wave 104 (D-060): never leak verbatim tweet text into manifests.
					desc = "[undescribed]"
				}
				toks := int(float64(len(st.ColumnText(4)))/CharsPerToken) + 1
				rows = append(rows, fmt.Sprintf("  [X bookmark] %s | %s | ~%d tok | %s | ref: tweet:%s",
					auth, dt, toks, clipWords(desc, DescMax), tid))
				return nil
			}, args...)
		}
		if !excl.Empty() {
			if offset >= len(rows) {
				rows = nil
			} else {
				rows = rows[offset:min(offset+rpq, len(rows))]
			}
		}
		out = append(out, "", fmt.Sprintf("Q%d %q (%d rows)", qn+1, q, len(rows)))
		if len(rows) == 0 {
			out = append(out, "  (no bookmarked matches)")
			continue
		}
		out = append(out, rows...)
	}
	return strings.Join(out, "\n")
}

// mediaManifestHits searches tweet_media (vision_summary, ocr_text, alt_text)
// directly so screenshot/image-only text is first-class in ManifestSearch.
func (e *Engine) mediaManifestHits(q string, authorID string, days int, limit int) []*manifestRow {
	return e.mediaManifestHitsWithExclude(q, authorID, days, limit, nil)
}

func (e *Engine) mediaManifestHitsWithExclude(q string, authorID string, days int, limit int, excl *ExcludeSet) []*manifestRow {
	if e == nil || e.DB == nil || limit <= 0 {
		return nil
	}
	words := strings.Fields(strings.ToLower(q))
	var tokens []string
	seenTok := make(map[string]bool)
	for _, w := range words {
		w = strings.Trim(w, `"'.,;:!?()[]{}<>/-`)
		if len(w) < 2 || stopWords[w] || seenTok[w] {
			continue
		}
		seenTok[w] = true
		tokens = append(tokens, w)
		if len(tokens) >= 10 {
			break
		}
	}
	if len(tokens) == 0 {
		return nil
	}
	var wlCount int64
	_ = e.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlSQL := ""
	if wlCount > 0 {
		wlSQL = " AND lower(ltrim(COALESCE(t.author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
	}
	var args []any
	var orConds []string
	for _, tok := range tokens {
		pat := "%" + tok + "%"
		orConds = append(orConds, "(LOWER(COALESCE(m.vision_summary,'')) LIKE ? OR LOWER(COALESCE(m.alt_text,'')) LIKE ?)")
		args = append(args, pat, pat)
	}
	where := "WHERE (" + strings.Join(orConds, " OR ") + ") AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story')" + wlSQL
	if authorID != "" {
		where += " AND (LOWER(COALESCE(t.author_id,''))=LOWER(?) OR LOWER(ltrim(COALESCE(t.author_handle,''),'@'))=LOWER(ltrim(?,'@')))"
		args = append(args, authorID, strings.TrimPrefix(authorID, "x:"))
	}
	if days > 0 {
		cutoff := time.Now().Unix() - int64(days)*86400
		where += " AND COALESCE(t.posted_ts,0) >= ?"
		args = append(args, cutoff)
	}
	// Wave 76 Area E P1-1: Cap media manifest SQL scan (320 -> 120 for CampaignDiagnose).
	args = append(args, max(120, excl.FetchLimit(limit*10, 2000)))

	type hit struct {
		tweetID string
		handle  string
		posted  int64
		text    string
		vis     string
		ocr     string
		alt     string
		score   float64
	}
	bestByTweet := make(map[string]*hit)
	scoreRow := func(st *sqlite.Stmt) error {
		tid := st.ColumnText(0)
		if excl != nil && excl.MatchesKindID("tweet", tid) {
			return nil
		}
		vis := strings.TrimSpace(st.ColumnText(4))
		ocr := strings.TrimSpace(st.ColumnText(5))
		alt := strings.TrimSpace(st.ColumnText(6))
		blob := strings.ToLower(vis + " " + ocr + " " + alt)
		matched := 0
		for _, tok := range tokens {
			if strings.Contains(blob, tok) {
				matched++
			}
		}
		if matched == 0 {
			return nil
		}
		// Require at least 2 token matches for multi-word queries so generic single words don't flood manifests.
		if len(tokens) >= 2 && matched < 2 {
			return nil
		}
		// Wave 72 Area E P1-1: Compute real normalized relevance in [0.40, 0.95] from
		// token coverage + FTS5 bm25(tweet_media_fts) rank instead of saturated 1.00.
		tokRatio := float64(matched) / float64(len(tokens))
		bm25Norm := 0.25
		if rawRank := strings.TrimSpace(st.ColumnText(7)); rawRank != "" {
			if rv, perr := strconv.ParseFloat(rawRank, 64); perr == nil && rv < 0 {
				absR := -rv
				bm25Norm = absR / (absR + 6.0)
			}
		}
		sc := 0.40 + 0.35*tokRatio + 0.15*bm25Norm
		if strings.Contains(blob, strings.ToLower(strings.TrimSpace(q))) {
			sc += 0.05
		}
		if sc < 0.40 {
			sc = 0.40
		}
		if sc > 0.95 {
			sc = 0.95
		}
		if prev, ok := bestByTweet[tid]; !ok || sc > prev.score {
			bestByTweet[tid] = &hit{
				tweetID: tid, handle: st.ColumnText(1), posted: st.ColumnInt64(2),
				text: st.ColumnText(3), vis: vis, ocr: ocr, alt: alt, score: sc,
			}
		}
		return nil
	}

	// Wave 40: FTS5 fast path via tweet_media_fts (falls back to LIKE scan if 0 hits).
	var ftsTokens []string
	for _, tok := range tokens {
		ftsTokens = append(ftsTokens, `"`+strings.ReplaceAll(tok, `"`, "")+`"`)
	}
	if len(ftsTokens) > 0 {
		ftsMatch := strings.Join(ftsTokens, " OR ")
		var ftsArgs []any
		ftsWhere := "WHERE tweet_media_fts MATCH ? AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story')" + wlSQL
		ftsArgs = append(ftsArgs, ftsMatch)
		if authorID != "" {
			ftsWhere += " AND (LOWER(COALESCE(t.author_id,''))=LOWER(?) OR LOWER(ltrim(COALESCE(t.author_handle,''),'@'))=LOWER(ltrim(?,'@')))"
			ftsArgs = append(ftsArgs, authorID, strings.TrimPrefix(authorID, "x:"))
		}
		if days > 0 {
			cutoff := time.Now().Unix() - int64(days)*86400
			ftsWhere += " AND COALESCE(t.posted_ts,0) >= ?"
			ftsArgs = append(ftsArgs, cutoff)
		}
		ftsArgs = append(ftsArgs, max(120, excl.FetchLimit(limit*10, 2000)))
		ftsSQL := `SELECT m.tweet_id, COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), COALESCE(t.posted_ts,0),
		                  COALESCE(NULLIF(t.clean_text,''), t.raw_text, ''), COALESCE(m.vision_summary,''), '', COALESCE(m.alt_text,''), CAST(bm25(tweet_media_fts) AS TEXT)
		           FROM tweet_media_fts f
		           JOIN tweet_media m ON m.tweet_id=f.tweet_id AND m.media_index=f.media_index
		           JOIN tweets t ON t.tweet_id=m.tweet_id ` + ftsWhere + ` ORDER BY bm25(tweet_media_fts) ASC, COALESCE(t.posted_ts,0) DESC LIMIT ?`
		_ = e.DB.Query(ftsSQL, scoreRow, ftsArgs...)
	}
	if len(bestByTweet) == 0 {
		qSQL := `SELECT m.tweet_id, COALESCE(NULLIF(t.author_handle,''), t.author_name, 'unknown'), COALESCE(t.posted_ts,0),
		                COALESCE(NULLIF(t.clean_text,''), t.raw_text, ''), COALESCE(m.vision_summary,''), '', COALESCE(m.alt_text,''), ''
		         FROM tweet_media m JOIN tweets t ON t.tweet_id=m.tweet_id ` + where + ` ORDER BY COALESCE(t.posted_ts,0) DESC LIMIT ?`
		_ = e.DB.Query(qSQL, scoreRow, args...)
	}

	if len(bestByTweet) == 0 {
		return nil
	}
	list := make([]*hit, 0, len(bestByTweet))
	for _, h := range bestByTweet {
		list = append(list, h)
	}
	sort.Slice(list, func(i, j int) bool {
		if list[i].score != list[j].score {
			return list[i].score > list[j].score
		}
		return list[i].posted > list[j].posted
	})
	if len(list) > limit {
		list = list[:limit]
	}
	var out []*manifestRow
	for _, h := range list {
		who := strings.TrimSpace(h.handle)
		if who != "" && !strings.HasPrefix(who, "@") {
			who = "@" + who
		}
		snip := h.vis
		if snip == "" {
			snip = h.alt
		}
		desc := truncateOneLine("[vision] "+snip, DescMax)
		rel := math.Min(0.95, math.Max(0.40, math.Round(h.score*100)/100))
		toks := max(40, int(float64(len(h.text)+len(h.vis)+len(h.ocr))/CharsPerToken))
		out = append(out, &manifestRow{
			Ref:    "tweet:" + h.tweetID,
			Kind:   "tweet",
			Family: "tweet",
			Author: who,
			Date:   formatDay(h.posted),
			Desc:   desc,
			Prov:   "vision",
			Tokens: toks,
			Rel:    rel,
			Raw:    rel,
		})
	}
	return out
}

type tweetSide struct {
	summary string
	cls     string
}
type threadSide struct {
	memberIDs []string
	texts     []string
	coverage  string
	summary   string
}
type articleSide struct {
	summary string
	length  int
	title   string
}
type videoSide struct {
	title  string
	boxes  []topicBox
	spans  []transcriptSpan
	chunks []uint32 // ordered chunk gids for source
}
type transcriptSpan struct {
	StartMS int64  `json:"start_ms"`
	EndMS   int64  `json:"end_ms"`
	TextLen int    `json:"-"`
	Text    string `json:"text"`
}

func (e *Engine) fetchTweetSideInfo(ids map[string]bool) map[string]*tweetSide {
	out := make(map[string]*tweetSide, len(ids))
	if len(ids) == 0 {
		return out
	}
	list := make([]string, 0, len(ids))
	for k := range ids {
		list = append(list, k)
	}
	for s := 0; s < len(list); s += 60 {
		part := list[s:min(s+60, len(list))]
		phs := make([]string, len(part))
		args := make([]any, len(part))
		for i, id := range part {
			phs[i] = "?"
			args[i] = id
		}
		_ = e.DB.Query("SELECT tweet_id, COALESCE(ai_summary,''), COALESCE(ai_class,'') FROM tweets WHERE tweet_id IN ("+strings.Join(phs, ",")+")",
			func(st *sqlite.Stmt) error {
				out[st.ColumnText(0)] = &tweetSide{summary: st.ColumnText(1), cls: st.ColumnText(2)}
				return nil
			}, args...)
	}
	return out
}

func (e *Engine) fetchThreadSideInfo(ids map[string]bool) map[string]*threadSide {
	out := make(map[string]*threadSide, len(ids))
	if len(ids) == 0 {
		return out
	}
	list := make([]string, 0, len(ids))
	for k := range ids {
		list = append(list, k)
	}
	for s := 0; s < len(list); s += 50 {
		part := list[s:min(s+50, len(list))]
		phs := make([]string, len(part))
		args := make([]any, len(part))
		for i, id := range part {
			phs[i] = "?"
			args[i] = id
		}
		_ = e.DB.Query("SELECT thread_id, COALESCE(members,'[]'), COALESCE(coverage_state,'complete'), COALESCE(ai_summary,'') FROM threads WHERE thread_id IN ("+strings.Join(phs, ",")+")",
			func(st *sqlite.Stmt) error {
				var mems []struct {
					TweetID   string `json:"tweet_id"`
					Text      string `json:"text"`
					CleanText string `json:"clean_text"`
				}
				_ = json.Unmarshal([]byte(st.ColumnText(1)), &mems)
				ts := &threadSide{coverage: st.ColumnText(2), summary: st.ColumnText(3)}
				for _, m := range mems {
					ts.memberIDs = append(ts.memberIDs, m.TweetID)
					txt := m.Text
					if txt == "" {
						txt = m.CleanText
					}
					ts.texts = append(ts.texts, txt)
				}
				out[st.ColumnText(0)] = ts
				return nil
			}, args...)
	}
	return out
}

func (e *Engine) fetchArticleSideInfo(ids map[string]bool) map[string]*articleSide {
	out := make(map[string]*articleSide, len(ids))
	if len(ids) == 0 {
		return out
	}
	list := make([]string, 0, len(ids))
	for k := range ids {
		list = append(list, k)
	}
	for s := 0; s < len(list); s += 50 {
		part := list[s:min(s+50, len(list))]
		phs := make([]string, len(part))
		args := make([]any, len(part))
		for i, id := range part {
			phs[i] = "?"
			args[i] = id
		}
		_ = e.DB.Query("SELECT article_id, COALESCE(ai_summary,''), length(COALESCE(NULLIF(text,''), raw_text, '')), COALESCE(title,'') FROM articles WHERE article_id IN ("+strings.Join(phs, ",")+")",
			func(st *sqlite.Stmt) error {
				out[st.ColumnText(0)] = &articleSide{
					summary: st.ColumnText(1),
					length:  int(st.ColumnInt64(2)),
					title:   st.ColumnText(3),
				}
				return nil
			}, args...)
	}
	return out
}

func (e *Engine) fetchVideoSideInfo(srcs map[string]bool) map[string]*videoSide {
	out := make(map[string]*videoSide, len(srcs))
	for src := range srcs {
		parts := strings.Split(src, ":")
		if len(parts) < 4 {
			continue
		}
		vid, lang, gen := parts[1], parts[2], 0
		if parts[3] == "True" || parts[3] == "true" || parts[3] == "1" {
			gen = 1
		}
		vs := &videoSide{}
		_ = e.DB.Query("SELECT COALESCE(v.title, t.title, ''), COALESCE(t.topic_boxes,''), t.box_valid "+
			"FROM transcripts t LEFT JOIN videos v ON v.video_id=t.video_id "+
			"WHERE t.video_id=? AND t.language=? AND t.is_generated=? LIMIT 1",
			func(st *sqlite.Stmt) error {
				vs.title = st.ColumnText(0)
				rawBoxes := st.ColumnText(1)
				valid := st.ColumnInt64(2) != 0
				if valid && rawBoxes != "" {
					var bdoc struct {
						Boxes []topicBox `json:"boxes"`
					}
					if json.Unmarshal([]byte(rawBoxes), &bdoc) == nil && len(bdoc.Boxes) > 0 {
						vs.boxes = bdoc.Boxes
					} else {
						var legacy []topicBox
						if json.Unmarshal([]byte(rawBoxes), &legacy) == nil && len(legacy) > 0 {
							vs.boxes = legacy
						}
					}
				}
				return nil
			}, vid, lang, gen)
		_ = e.DB.Query("SELECT gid, COALESCE(start_ms,-1), COALESCE(end_ms,-1), length(COALESCE(text,'')) FROM chunk_meta WHERE source=? AND ai=0 ORDER BY idx",
			func(st *sqlite.Stmt) error {
				vs.chunks = append(vs.chunks, uint32(st.ColumnInt64(0)))
				vs.spans = append(vs.spans, transcriptSpan{
					StartMS: st.ColumnInt64(1),
					EndMS:   st.ColumnInt64(2),
					TextLen: int(st.ColumnInt64(3)),
				})
				return nil
			}, src)
		out[src] = vs
	}
	return out
}

func (e *Engine) buildManifestItem(
	ref string,
	bestGID uint32,
	bestChunk *ChunkRow,
	tweetInfo map[string]*tweetSide,
	threadInfo map[string]*threadSide,
	articleInfo map[string]*articleSide,
	videoInfo map[string]*videoSide,
) *manifestRow {
	if bestChunk == nil {
		return nil
	}
	src := sourceOfRef(ref)
	it := &manifestRow{
		Ref:       ref,
		Author:    bestChunk.Author,
		Date:      formatDay(bestChunk.DateTS),
		Title:     bestChunk.Title,
		Prov:      "verbatim",
		BestGID:   bestGID,
		ChunkGIDs: []uint32{bestGID},
	}
	switch {
	case strings.HasPrefix(ref, "thread:"):
		th := threadInfo[ref[7:]]
		if th == nil {
			return nil
		}
		var bodySum int
		for _, txt := range th.texts {
			bodySum += estTokens(txt)
		}
		firstTxt := ""
		if len(th.texts) > 0 {
			firstTxt = th.texts[0]
		}
		flag := ""
		if th.coverage != "" && th.coverage != "complete" {
			flag = fmt.Sprintf(" [thread coverage: %s]", th.coverage)
		}
		desc := th.summary
		prov := "AI-summary"
		if desc == "" {
			// Wave 104 (D-060): never leak verbatim thread text into manifests.
			prov = "pending"
			desc = fmt.Sprintf("[undescribed thread, %d posts]", len(th.texts))
			_ = firstTxt
		}
		it.Kind = "thread"
		it.Family = "social"
		it.Tokens = bodySum + 20
		it.Desc = clipWords(desc, 900) + flag
		it.Prov = prov
		return it

	case strings.HasPrefix(ref, "tweet:"):
		var bodyParts []string
		var cgids []uint32
		_ = e.DB.Query("SELECT gid, COALESCE(text,'') FROM chunk_meta WHERE source=? AND ai=0 ORDER BY idx", func(st *sqlite.Stmt) error {
			cgids = append(cgids, uint32(st.ColumnInt64(0)))
			bodyParts = append(bodyParts, st.ColumnText(1))
			return nil
		}, src)
		txt := strings.Join(bodyParts, " ")
		if txt == "" {
			txt = bestChunk.Text
		}
		if len(cgids) > 0 {
			it.ChunkGIDs = cgids
		}
		summ := ""
		if ti := tweetInfo[src[6:]]; ti != nil {
			summ = ti.summary
		}
		prov := "AI-summary"
		desc := clipWords(summ, 900)
		if summ == "" {
			// Wave 104 (D-060): never leak verbatim tweet text into manifests.
			prov = "pending"
			desc = "[undescribed]"
		}
		it.Kind = "tweet"
		it.Family = "social"
		it.Tokens = estTokens(txt) + 15
		it.Desc = desc
		it.Prov = prov
		return it

	case strings.HasPrefix(ref, "article:"):
		a := articleInfo[ref[8:]]
		if a == nil {
			return nil
		}
		var cgids []uint32
		_ = e.DB.Query("SELECT gid FROM chunk_meta WHERE source=? AND ai=0 ORDER BY idx", func(st *sqlite.Stmt) error {
			cgids = append(cgids, uint32(st.ColumnInt64(0)))
			return nil
		}, src)
		if len(cgids) > 0 {
			it.ChunkGIDs = cgids
		}
		prov := "AI-summary"
		desc := a.summary
		if desc == "" {
			prov = "pending"
			desc = strings.TrimSpace("(AI summary pending) " + a.title)
		}
		it.Kind = "article"
		it.Family = "article"
		it.Title = a.title
		it.Tokens = int(float64(a.length)/CharsPerToken) + 20
		it.Desc = clipWords(desc, 900)
		it.Prov = prov
		return it

	default:
		vi := videoInfo[src]
		if vi == nil {
			vi = &videoSide{title: bestChunk.Title}
		}
		it.Family = "video"
		it.Title = vi.title
		if strings.Contains(ref, "@box:") {
			bid := strings.SplitN(ref, "@box:", 2)[1]
			var box *topicBox
			for i := range vi.boxes {
				if vi.boxes[i].ID == bid {
					box = &vi.boxes[i]
					break
				}
			}
			if box == nil {
				return nil
			}
			tokSum := 20
			var cgids []uint32
			var validIdx []int
			for _, ci := range box.Chunks {
				if ci >= 0 && ci < len(vi.spans) {
					validIdx = append(validIdx, ci)
					tl := vi.spans[ci].TextLen
					if tl == 0 {
						tl = len(vi.spans[ci].Text)
					}
					tokSum += int(float64(tl)/CharsPerToken) + 1
				}
				if ci >= 0 && ci < len(vi.chunks) {
					cgids = append(cgids, vi.chunks[ci])
				}
			}
			var ranges [][2]int64
			for _, run := range chunkRuns(validIdx) {
				sMS := vi.spans[run[0]].StartMS
				eMS := spanEndMS(vi.spans, run[1])
				ranges = append(ranges, [2]int64{sMS, eMS})
			}
			if tokSum <= 20 && bestChunk != nil && len(bestChunk.Text) > 80 {
				tokSum = max(20, int(float64(len(bestChunk.Text))/CharsPerToken)+1)
			}
			it.Kind = "box"
			it.Desc = box.Description
			it.Tokens = tokSum
			it.Ranges = ranges
			if len(cgids) > 0 {
				it.ChunkGIDs = cgids
			}
			it.Prov = "AI-summary"
			return it
		}
		// OF-189: No Topic Boxes -> bounded +-120s window
		pos := bestChunk.Idx
		if len(vi.spans) > 0 && pos >= 0 && pos < len(vi.spans) && vi.spans[pos].StartMS >= 0 {
			centerMS := vi.spans[pos].StartMS
			lo, hi := pos, pos
			for lo > 0 && abs64(centerMS-vi.spans[lo-1].StartMS) <= NeighborMS {
				lo--
			}
			for hi+1 < len(vi.spans) && abs64(vi.spans[hi+1].StartMS-centerMS) <= NeighborMS {
				hi++
			}
			tokSum := 20
			var cgids []uint32
			for k := lo; k <= hi; k++ {
				tl := vi.spans[k].TextLen
				if tl == 0 {
					tl = len(vi.spans[k].Text)
				}
				tokSum += int(float64(tl)/CharsPerToken) + 1
				if k < len(vi.chunks) {
					cgids = append(cgids, vi.chunks[k])
				}
			}
			it.Kind = "segment"
			it.Tokens = tokSum
			if len(cgids) > 0 {
				it.ChunkGIDs = cgids
			}
			it.Ranges = [][2]int64{{vi.spans[lo].StartMS, spanEndMS(vi.spans, hi)}}
		} else {
			it.Kind = "segment"
			it.Tokens = estTokens(bestChunk.Text) + 20
			if bestChunk.StartMS >= 0 {
				eMS := bestChunk.EndMS
				if eMS < 0 {
					eMS = bestChunk.StartMS + 60000
				}
				it.Ranges = [][2]int64{{bestChunk.StartMS, eMS}}
			}
		}
		it.BoxesPending = true
		it.Prov = "metadata"
		it.Desc = fmt.Sprintf("%s (segment; Topic Boxes not built for this video — bounded ±2min window)", vi.title)
		return it
	}
}

func spanEndMS(spans []transcriptSpan, pos int) int64 {
	if pos < 0 || pos >= len(spans) {
		return 0
	}
	if spans[pos].EndMS >= 0 {
		return spans[pos].EndMS
	}
	if pos+1 < len(spans) {
		return spans[pos+1].StartMS
	}
	return spans[pos].StartMS + 60000
}

func abs64(x int64) int64 {
	if x < 0 {
		return -x
	}
	return x
}

// ----------------------------------------------------------------------
// Ref parsing, pull(), narrow(), list_boxes()
// ----------------------------------------------------------------------

type parsedRef struct {
	kind   string
	parts  []string
	chunk  *int
	box    string
	tsMS   *int64
	anchor string
}

func parseISODateTS(v string) int64 {
	v = strings.TrimSpace(v)
	if v == "" {
		return vectors.UnknownDate
	}
	for _, layout := range []string{time.RFC3339Nano, time.RFC3339, "2006-01-02T15:04:05", "2006-01-02 15:04:05", "2006-01-02"} {
		if tm, err := time.Parse(layout, v); err == nil {
			return tm.Unix()
		}
	}
	if unixVal, err := strconv.ParseInt(v, 10, 64); err == nil && unixVal > 1000000000 {
		return unixVal
	}
	return vectors.UnknownDate
}

func parseTS(v string) (int64, bool) {
	v = strings.TrimSpace(v)
	if strings.HasSuffix(v, "s") {
		if sec, err := strconv.ParseInt(strings.TrimSuffix(v, "s"), 10, 64); err == nil {
			return sec * 1000, true
		}
		return 0, false
	}
	parts := strings.Split(v, ":")
	switch len(parts) {
	case 2:
		m, e1 := strconv.ParseInt(parts[0], 10, 64)
		s, e2 := strconv.ParseInt(parts[1], 10, 64)
		if e1 == nil && e2 == nil {
			return (m*60 + s) * 1000, true
		}
	case 3:
		h, e1 := strconv.ParseInt(parts[0], 10, 64)
		m, e2 := strconv.ParseInt(parts[1], 10, 64)
		s, e3 := strconv.ParseInt(parts[2], 10, 64)
		if e1 == nil && e2 == nil && e3 == nil {
			return (h*3600 + m*60 + s) * 1000, true
		}
	}
	return 0, false
}

func parseManifestRef(ref string) (*parsedRef, error) {
	main := strings.TrimSpace(ref)
	out := &parsedRef{}
	if strings.Contains(main, "@box:") {
		spl := strings.SplitN(main, "@box:", 2)
		main, out.box = spl[0], spl[1]
		if strings.Contains(out.box, "#") {
			sp2 := strings.SplitN(out.box, "#", 2)
			out.box = sp2[0]
			if iv, err := strconv.Atoi(sp2[1]); err == nil {
				out.chunk = &iv
			}
		}
	} else if strings.Contains(main, "#") {
		spl := strings.SplitN(main, "#", 2)
		main = spl[0]
		frag := spl[1]
		cStr := frag
		if strings.Contains(frag, "@") {
			sp2 := strings.SplitN(frag, "@", 2)
			cStr = sp2[0]
			out.anchor = strings.TrimSpace(sp2[1])
		}
		if iv, err := strconv.Atoi(cStr); err == nil {
			out.chunk = &iv
		}
	} else if strings.Contains(main, "@") {
		spl := strings.SplitN(main, "@", 2)
		main = spl[0]
		ms, ok := parseTS(spl[1])
		if !ok {
			return nil, fmt.Errorf("Bad timestamp '@%s' in ref '%s'.", spl[1], ref)
		}
		out.tsMS = &ms
	}
	if strings.Contains(main, "#") {
		spl := strings.SplitN(main, "#", 2)
		main = spl[0]
		if iv, err := strconv.Atoi(spl[1]); err == nil {
			out.chunk = &iv
		}
	}
	parts := strings.Split(main, ":")
	if len(parts) < 2 || parts[1] == "" ||
		(parts[0] != "tweet" && parts[0] != "thread" && parts[0] != "article" && parts[0] != "youtube" && parts[0] != "linkedin") {
		return nil, fmt.Errorf("Bad ref '%s'.", ref)
	}
	out.kind = parts[0]
	out.parts = parts[1:]
	return out, nil
}

func resolveAnchorIdx(spans []transcriptSpan, chunk *int, anchor, kind string) *int {
	if anchor != "" {
		if kind == "youtube" {
			if ms, err := strconv.ParseInt(anchor, 10, 64); err == nil {
				for idx, sp := range spans {
					if sp.StartMS == ms {
						v := idx
						return &v
					}
				}
			}
		} else {
			for idx, sp := range spans {
				if sha1Hex8(sp.Text) == anchor {
					v := idx
					return &v
				}
			}
		}
	}
	if chunk != nil && *chunk >= 0 && *chunk < len(spans) {
		v := *chunk
		return &v
	}
	return nil
}

func expandBoxIndices(ids []int, spans []transcriptSpan, boxes []topicBox, bid string) []int {
	member := make(map[int]map[string]bool)
	for _, b := range boxes {
		for _, ci := range b.Chunks {
			if member[ci] == nil {
				member[ci] = make(map[string]bool)
			}
			member[ci][b.ID] = true
		}
	}
	chosen := make(map[int]bool, len(ids))
	for _, i := range ids {
		chosen[i] = true
	}
	for _, run := range chunkRuns(ids) {
		for _, spec := range [][2]int{{run[0], -1}, {run[1], 1}} {
			origin, step := spec[0], spec[1]
			prev, k := origin, origin+step
			for k >= 0 && k < len(spans) {
				var gap int64
				if step < 0 {
					gap = spans[origin].StartMS - spanEndMS(spans, k)
				} else {
					gap = spans[k].StartMS - spanEndMS(spans, origin)
				}
				sharedOther := false
				for b := range member[k] {
					if b != bid && member[prev][b] {
						sharedOther = true
						break
					}
				}
				if gap > NeighborMS || !sharedOther {
					break
				}
				chosen[k] = true
				prev, k = k, k+step
			}
		}
	}
	out := make([]int, 0, len(chosen))
	for k := range chosen {
		out = append(out, k)
	}
	sort.Ints(out)
	return out
}

func (e *Engine) Pull(refs []string, budget int) (string, error) {
	var clean []string
	seen := make(map[string]bool)
	for _, r := range refs {
		t := strings.TrimSpace(r)
		if t != "" && !seen[t] {
			seen[t] = true
			clean = append(clean, t)
			if len(clean) >= 40 {
				break
			}
		}
	}
	if len(clean) == 0 {
		return "", fmt.Errorf("Provide at least one ref.")
	}
	if budget <= 0 {
		budget = 8000
	}
	budget = max(500, min(budget, 30000))

	type rendered struct {
		ref   string
		head  string
		body  string
		whole bool
		cost  int
	}
	emitted := make(map[string]bool)
	items := make([]rendered, 0, len(clean))
	for _, ref := range clean {
		h, b, w, c, err := e.renderPullRef(ref, emitted)
		if err != nil {
			items = append(items, rendered{ref: ref, head: fmt.Sprintf("[%s]", ref), body: "ERROR: " + err.Error(), cost: 5})
		} else {
			items = append(items, rendered{ref: ref, head: h, body: b, whole: w, cost: c})
		}
	}

	// Water-filling token budget allocation
	order := append([]rendered(nil), items...)
	sort.Slice(order, func(i, j int) bool { return order[i].cost < order[j].cost })
	remaining, left := budget, len(order)
	alloc := make(map[string]int, len(order))
	for _, it := range order {
		share := max(150, remaining/max(1, left))
		c := min(it.cost, share)
		alloc[it.ref] = c
		remaining -= c
		left--
	}

	var blocks []string
	var truncated []string
	total := 0
	for _, it := range items {
		capTok := alloc[it.ref]
		body := it.body
		if it.whole {
			txt, _ := e.ReadSource(it.ref, capTok, nil)
			if strings.HasPrefix(txt, "[YouTube]") {
				if spl := strings.SplitN(txt, "\n", 3); len(spl) == 3 {
					body = spl[2]
				}
			} else {
				body = txt
			}
			if it.cost > capTok {
				truncated = append(truncated, it.ref)
			}
		} else if it.cost > capTok {
			maxChars := int(float64(capTok) * CharsPerToken)
			if len(body) > maxChars {
				body = body[:maxChars]
				if sp := strings.LastIndex(body, " "); sp > 0 {
					body = body[:sp]
				}
				body += " […truncated]"
			}
			truncated = append(truncated, it.ref)
		}
		blocks = append(blocks, it.head+"\n"+body)
		total += min(it.cost, capTok)
	}
	hdr := fmt.Sprintf("PULL | %d refs | ~%d/%d tokens", len(items), total, budget)
	if len(truncated) > 0 {
		hdr += " | truncated (over their share): " + strings.Join(truncated, ", ") + "; re-pull them alone with a larger budget"
	}
	return hdr + "\n\n" + strings.Join(blocks, "\n\n---\n\n"), nil
}

type articleSpan struct {
	StartChar int    `json:"start_char"`
	Text      string `json:"text"`
}

func (e *Engine) renderPullRef(ref string, emitted map[string]bool) (string, string, bool, int, error) {
	pr, err := parseManifestRef(ref)
	if err != nil {
		return "", "", false, 0, err
	}
	switch pr.kind {
	case "linkedin":
		postID := strings.Join(pr.parts, ":")
		if !linkedInTableExists(e.DB, "linkedin_posts") {
			return ref, "(not found)", false, 5, nil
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
			return ref, "(not found)", false, 5, nil
		}
		authorDisp := "@" + handle
		if strings.TrimSpace(name) != "" {
			authorDisp = strings.TrimSpace(name) + " (@" + handle + ")"
		}
		var mediaNotes []string
		if linkedInTableExists(e.DB, "linkedin_media") {
			_ = e.DB.Query(`SELECT media_index, COALESCE(vision_summary,''), COALESCE(url,'') FROM linkedin_media WHERE post_id=? ORDER BY media_index ASC`,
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
		head := fmt.Sprintf("[%s] LinkedIn | %s | %s | likes:%d comments:%d reposts:%d | %s",
			ref, authorDisp, formatDateStr(postedAt), likes, comments, reposts, postURL)
		return head, body, false, int(float64(len(body))/CharsPerToken) + 1, nil

	case "tweet":
		var url, handle, posted, state, body, quoteID, threadID, replyID string
		found := false
		_ = e.DB.Query("SELECT COALESCE(url,''), COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), COALESCE(posted_at,''), COALESCE(content_state,'complete'), COALESCE(NULLIF(clean_text,''), raw_text, ''), COALESCE(quote_tweet_id,''), COALESCE(thread_id,''), COALESCE(reply_to_tweet_id,'') FROM tweets WHERE tweet_id=? LIMIT 1",
			func(st *sqlite.Stmt) error {
				found = true
				url, handle, posted, state, body, quoteID, threadID, replyID = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2), st.ColumnText(3), st.ColumnText(4), st.ColumnText(5), st.ColumnText(6), st.ColumnText(7)
				return nil
			}, pr.parts[0])
		if !found {
			return ref, "(not found)", false, 5, nil
		}
		if replyID != "" {
			if prefix := e.formatReplyParentLine(replyID); prefix != "" {
				body = prefix + body
			}
		}
		if quoteID != "" {
			body += e.formatQuotedTweetSection(quoteID)
		}
		// Attached X image Vision LLM section (mirrors ReadSource's tweet case).
		body += e.FormatTweetMediaSection(pr.parts[0])
		threadNote := ""
		if threadID != "" {
			threadNote = " | thread:" + threadID
		}
		return fmt.Sprintf("[%s] X post | %s | %s | %s%s | %s", ref, handle, formatDateStr(posted), state, threadNote, url), body, false, estTokens(body), nil

	case "thread":
		var memRaw, cov, rootID, tHandle, tPosted, tURL string
		found := false
		_ = e.DB.Query("SELECT COALESCE(th.members,'[]'), COALESCE(th.coverage_state,'complete'), COALESCE(th.root_tweet_id,''), COALESCE(NULLIF(tw.author_handle,''), tw.author_name, ''), COALESCE(tw.posted_at,''), COALESCE(tw.url,'') FROM threads th LEFT JOIN tweets tw ON tw.tweet_id=th.root_tweet_id WHERE th.thread_id=? OR th.root_tweet_id=? LIMIT 1",
			func(st *sqlite.Stmt) error {
				found = true
				memRaw, cov, rootID, tHandle, tPosted, tURL = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2), st.ColumnText(3), st.ColumnText(4), st.ColumnText(5)
				return nil
			}, pr.parts[0], pr.parts[0])
		if !found {
			return ref, "(not found)", false, 5, nil
		}
		var mems []struct {
			TweetID      string `json:"tweet_id"`
			ID           string `json:"id"`
			AuthorHandle string `json:"author_handle"`
			Text         string `json:"text"`
			CleanText    string `json:"clean_text"`
			QuoteTweetID string `json:"quote_tweet_id"`
		}
		_ = json.Unmarshal([]byte(memRaw), &mems)
		if strings.TrimSpace(tHandle) == "" && len(mems) > 0 {
			tHandle = mems[0].AuthorHandle
		}
		dispHandle := strings.TrimPrefix(strings.TrimSpace(tHandle), "@")
		if dispHandle == "" {
			dispHandle = "unknown"
		}
		if tURL == "" {
			idForURL := rootID
			if idForURL == "" {
				idForURL = pr.parts[0]
			}
			tURL = "https://x.com/i/status/" + idForURL
		}
		lines := make([]string, 0, len(mems)+1)
		lines = append(lines, fmt.Sprintf("@%s · %s · %s", dispHandle, formatDateStr(tPosted), tURL))
		for i, m := range mems {
			t := m.Text
			if t == "" {
				t = m.CleanText
			}
			mtid := m.TweetID
			if mtid == "" {
				mtid = m.ID
			}
			line := fmt.Sprintf("(%d/%d) %s", i+1, len(mems), t)
			qid := strings.TrimSpace(m.QuoteTweetID)
			if qid == "" && mtid != "" {
				_ = e.DB.Query("SELECT COALESCE(quote_tweet_id,'') FROM tweets WHERE tweet_id=? LIMIT 1",
					func(st *sqlite.Stmt) error { qid = strings.TrimSpace(st.ColumnText(0)); return nil }, mtid)
			}
			if qid != "" {
				if qLine := e.formatCompactQuotedTweetLine(qid); qLine != "" {
					line += "\n  " + qLine
				}
			}
			if mtid != "" {
				line += e.FormatTweetMediaSection(mtid)
			}
			lines = append(lines, line)
		}
		body := strings.Join(lines, "\n\n")
		return fmt.Sprintf("[%s] X thread | %d posts | coverage %s", ref, len(mems), cov), body, false, estTokens(body), nil

	case "article":
		var title, url, handle, pub, state, body, spansRaw, linkedTweetID string
		found := false
		linkedCol := "''"
		if e.hasTableColumn("articles", "linked_tweet_id") {
			linkedCol = "COALESCE(linked_tweet_id,'')"
		}
		_ = e.DB.Query("SELECT COALESCE(title,''), COALESCE(url,''), COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), COALESCE(published_at, collected_at, ''), COALESCE(content_state,'complete'), COALESCE(NULLIF(text,''), raw_text, ''), COALESCE(chunk_spans,'[]'), "+linkedCol+" FROM articles WHERE article_id=? LIMIT 1",
			func(st *sqlite.Stmt) error {
				found = true
				title, url, handle, pub, state, body, spansRaw, linkedTweetID = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2), st.ColumnText(3), st.ColumnText(4), st.ColumnText(5), st.ColumnText(6), st.ColumnText(7)
				return nil
			}, pr.parts[0])
		if !found {
			return ref, "(not found)", false, 5, nil
		}
		title = sanitizeArticleTitle(title, body)
		if pr.anchor != "" || pr.chunk != nil {
			var as []articleSpan
			_ = json.Unmarshal([]byte(spansRaw), &as)
			tsp := make([]transcriptSpan, len(as))
			for i, s := range as {
				tsp[i] = transcriptSpan{Text: s.Text}
			}
			if idx := resolveAnchorIdx(tsp, pr.chunk, pr.anchor, "article"); idx != nil {
				sc := as[*idx].StartChar
				if sc > 0 && sc < len(body) {
					body = body[sc:]
				}
			}
		}
		if strings.TrimSpace(linkedTweetID) != "" {
			body += e.FormatTweetMediaSection(strings.TrimSpace(linkedTweetID))
		}
		return fmt.Sprintf("[%s] X article | %s | %s | %s | %s | %s", ref, title, handle, formatDateStr(pub), state, url), body, false, estTokens(body), nil

	default: // youtube
		vid := pr.parts[0]
		sqlStr := "SELECT t.language, t.is_generated, COALESCE(t.chunk_spans,'[]'), COALESCE(t.topic_boxes,''), t.box_valid, COALESCE(v.title, t.title, ''), COALESCE(v.url,''), COALESCE(y.name,''), COALESCE(v.published_at,''), length(COALESCE(t.text,'')) " +
			"FROM transcripts t LEFT JOIN videos v ON v.video_id=t.video_id LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE t.video_id=? AND COALESCE(y.enabled,0)=1"
		args := []any{vid}
		if len(pr.parts) > 2 {
			sqlStr += " AND t.language=? AND t.is_generated=?"
			gen := 0
			if pr.parts[2] == "True" || pr.parts[2] == "true" || pr.parts[2] == "1" {
				gen = 1
			}
			args = append(args, pr.parts[1], gen)
		}
		sqlStr += " ORDER BY t.is_generated, t.fetched_at DESC LIMIT 1"
		var lang, spansRaw, boxesRaw, title, vidURL, chName, pub string
		var gen, valid, txtLen int64
		found := false
		_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
			found = true
			lang = st.ColumnText(0)
			gen = st.ColumnInt64(1)
			spansRaw = st.ColumnText(2)
			boxesRaw = st.ColumnText(3)
			valid = st.ColumnInt64(4)
			title = st.ColumnText(5)
			vidURL = st.ColumnText(6)
			chName = st.ColumnText(7)
			pub = st.ColumnText(8)
			txtLen = st.ColumnInt64(9)
			return nil
		}, args...)
		if !found {
			return ref, "(no saved transcript)", false, 5, nil
		}
		var spans []transcriptSpan
		_ = json.Unmarshal([]byte(spansRaw), &spans)
		var boxes []topicBox
		if valid != 0 && boxesRaw != "" {
			var bdoc struct {
				Boxes []topicBox `json:"boxes"`
			}
			if json.Unmarshal([]byte(boxesRaw), &bdoc) == nil {
				boxes = bdoc.Boxes
			}
		}
		autoLbl := ""
		if gen != 0 {
			autoLbl = " (auto)"
		}
		var startMS int64 = -1
		if pr.tsMS != nil {
			startMS = *pr.tsMS
		} else if pr.box != "" {
			for _, b := range boxes {
				if b.ID == pr.box && len(b.Chunks) > 0 && b.Chunks[0] < len(spans) {
					startMS = spans[b.Chunks[0]].StartMS
					break
				}
			}
		}
		if vidURL == "" && vid != "" {
			vidURL = "https://www.youtube.com/watch?v=" + vid
		}
		head := fmt.Sprintf("[%s] YouTube | %s | %s | %s | transcript %s%s | %s", ref, title, chName, formatDateStr(pub), lang, autoLbl, formatLink(vidURL, startMS))
		if pr.tsMS != nil {
			idx := 0
			bestIdx := -1
			for i, sp := range spans {
				if sp.StartMS <= *pr.tsMS && *pr.tsMS < sp.EndMS {
					bestIdx = i
					break
				}
				if sp.StartMS <= *pr.tsMS {
					idx = i
				}
			}
			if bestIdx < 0 && len(spans) > 0 {
				bestIdx = idx
			}
			if bestIdx >= 0 && bestIdx < len(spans) {
				if rl := strings.TrimSpace(rangeLabel([][2]int64{{spans[bestIdx].StartMS, spanEndMS(spans, bestIdx)}})); rl != "" {
					head += " | at " + rl
				}
				matchedBox := ""
				for _, b := range boxes {
					for _, bi := range b.Chunks {
						if bi == bestIdx {
							matchedBox = b.ID
							break
						}
					}
					if matchedBox != "" {
						break
					}
				}
				if matchedBox != "" {
					pr.box = matchedBox
					pr.chunk = nil
				} else {
					pr.box = ""
					pr.chunk = &bestIdx
				}
			}
		}
		if pr.chunk == nil && pr.box == "" && pr.anchor == "" {
			return head, "", true, int(float64(txtLen)/CharsPerToken) + 1, nil
		}
		src := fmt.Sprintf("youtube:%s:%s:%s", vid, lang, ensureBinary(gen != 0))
		var ids []int
		var core map[int]bool
		var targetBox *topicBox
		if pr.box != "" {
			for i := range boxes {
				if boxes[i].ID == pr.box {
					targetBox = &boxes[i]
					break
				}
			}
			if targetBox == nil {
				return head, "(Topic Box not found or stale; pull a chunk ref or the manifest row again)", false, 20, nil
			}
			var rawIDs []int
			core = make(map[int]bool, len(targetBox.Chunks))
			for _, ci := range targetBox.Chunks {
				if ci >= 0 && ci < len(spans) {
					rawIDs = append(rawIDs, ci)
					core[ci] = true
				}
			}
			ids = expandBoxIndices(rawIDs, spans, boxes, targetBox.ID)
		} else {
			ci := resolveAnchorIdx(spans, pr.chunk, pr.anchor, "youtube")
			if ci != nil && len(boxes) == 0 && spans[*ci].StartMS >= 0 {
				cMS := spans[*ci].StartMS
				lo, hi := *ci, *ci
				for lo > 0 && abs64(cMS-spans[lo-1].StartMS) <= NeighborMS {
					lo--
				}
				for hi+1 < len(spans) && abs64(spans[hi+1].StartMS-cMS) <= NeighborMS {
					hi++
				}
				for k := lo; k <= hi; k++ {
					ids = append(ids, k)
				}
			} else if ci != nil {
				ids = []int{*ci}
			}
		}
		var newIDs []int
		for _, id := range ids {
			key := fmt.Sprintf("%s|%d", src, id)
			if !emitted[key] {
				newIDs = append(newIDs, id)
			}
		}
		var lines []string
		if targetBox != nil {
			boxTitle := strings.TrimSpace(targetBox.Title)
			if boxTitle == "" {
				boxTitle = strings.TrimSpace(targetBox.Description)
			}
			if boxTitle != "" {
				lines = append(lines, fmt.Sprintf("Topic Box [%s]: %s", targetBox.ID, boxTitle))
			} else {
				lines = append(lines, fmt.Sprintf("Topic Box [%s]", targetBox.ID))
			}
			if boxSummary := strings.TrimSpace(targetBox.Summary); boxSummary != "" && !strings.EqualFold(boxSummary, boxTitle) {
				lines = append(lines, fmt.Sprintf("Summary: %s", boxSummary))
			}
		}
		for _, run := range chunkRuns(newIDs) {
			ctx := false
			if core != nil {
				for k := run[0]; k <= run[1]; k++ {
					if !core[k] {
						ctx = true
						break
					}
				}
			}
			var parts []string
			for k := run[0]; k <= run[1]; k++ {
				parts = append(parts, unescapeHTMLEntitiesFully(spans[k].Text))
				emitted[fmt.Sprintf("%s|%d", src, k)] = true
			}
			tsLink := formatYouTubeTimestampLink(vidURL, spans[run[0]].StartMS, spanEndMS(spans, run[1]))
			if ctx {
				tsLink += " (+context)"
			}
			lines = append(lines, fmt.Sprintf("%s %s", tsLink, strings.Join(parts, " ")))
		}
		if skipped := len(ids) - len(newIDs); skipped > 0 {
			lines = append(lines, fmt.Sprintf("(%d chunk(s) already shown under an earlier ref in this call were omitted)", skipped))
		}
		body := strings.Join(lines, "\n")
		return head, body, false, estTokens(body), nil
	}
}

func (e *Engine) ListBoxes(videoID string) string {
	var lang, boxesRaw, title, chName, vidURL string
	var gen, valid int64
	found := false
	urlCol := "''"
	if e.hasTableColumn("videos", "url") {
		urlCol = "COALESCE(v.url,'')"
	}
	_ = e.DB.Query("SELECT t.language, t.is_generated, COALESCE(t.topic_boxes,''), t.box_valid, COALESCE(v.title, t.title, ''), COALESCE(y.name,''), "+urlCol+" "+
		"FROM transcripts t LEFT JOIN videos v ON v.video_id=t.video_id LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id "+
		"WHERE t.video_id=? AND COALESCE(y.enabled,0)=1 ORDER BY t.is_generated, t.fetched_at DESC LIMIT 1",
		func(st *sqlite.Stmt) error {
			found = true
			lang = st.ColumnText(0)
			gen = st.ColumnInt64(1)
			boxesRaw = st.ColumnText(2)
			valid = st.ColumnInt64(3)
			title = st.ColumnText(4)
			chName = st.ColumnText(5)
			vidURL = strings.TrimSpace(st.ColumnText(6))
			return nil
		}, videoID)
	if !found {
		return fmt.Sprintf("No saved transcript for video %s.", videoID)
	}
	if vidURL == "" && videoID != "" {
		vidURL = "https://www.youtube.com/watch?v=" + videoID
	}
	var bdoc struct {
		Boxes []topicBox `json:"boxes"`
	}
	if valid != 0 && boxesRaw != "" {
		if json.Unmarshal([]byte(boxesRaw), &bdoc) != nil || len(bdoc.Boxes) == 0 {
			var legacy []topicBox
			if json.Unmarshal([]byte(boxesRaw), &legacy) == nil && len(legacy) > 0 {
				bdoc.Boxes = legacy
			}
		}
	}
	if valid == 0 || len(bdoc.Boxes) == 0 {
		return fmt.Sprintf("No Topic Boxes saved for video %s (pull a chunk ref or the whole transcript instead).", videoID)
	}
	var spans []transcriptSpan
	_ = e.DB.Query("SELECT COALESCE(chunk_spans,'[]') FROM transcripts WHERE video_id=? AND language=? AND is_generated=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			_ = json.Unmarshal([]byte(st.ColumnText(0)), &spans)
			return nil
		}, videoID, lang, gen)
	base := fmt.Sprintf("youtube:%s:%s:%s", videoID, lang, ensureBinary(gen != 0))
	out := []string{fmt.Sprintf("TOPIC BOXES | %s | %s | %d boxes | pull(refs=[...]) to read verbatim", title, chName, len(bdoc.Boxes))}
	for _, b := range bdoc.Boxes {
		var r [][2]int64
		for _, ci := range b.Chunks {
			if ci >= 0 && ci < len(spans) {
				r = append(r, [2]int64{spans[ci].StartMS, spanEndMS(spans, ci)})
			}
		}
		atStr := rangeLabel(r)
		if len(r) > 0 {
			atStr = fmt.Sprintf("[%s](%s)", atStr, formatLink(vidURL, r[0][0]))
		}
		out = append(out, fmt.Sprintf("  %s@box:%s | %s | at %s", base, b.ID, b.Description, atStr))
	}
	return strings.Join(out, "\n")
}

// resolveBoxRef resolves a youtube:VID:lang:gen@box:bN ref to its saved
// Topic Box description, constituent chunk indices, and transcript spans.
func (e *Engine) resolveBoxRef(ref string) (string, []int, []transcriptSpan, bool) {
	main := strings.SplitN(ref, "#", 2)[0]
	parts := strings.Split(main, ":")
	if len(parts) < 4 || parts[0] != "youtube" {
		return "", nil, nil, false
	}
	gen := int64(0)
	if strings.Contains(strings.ToLower(parts[3]), "true") {
		gen = 1
	}
	bid := strings.SplitN(main, "@box:", 2)[1]
	bid = strings.SplitN(bid, "#", 2)[0]
	var boxesRaw, spansRaw string
	found := false
	_ = e.DB.Query("SELECT COALESCE(topic_boxes,''), COALESCE(chunk_spans,'[]') FROM transcripts WHERE video_id=? AND language=? AND is_generated=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			found = true
			boxesRaw = st.ColumnText(0)
			spansRaw = st.ColumnText(1)
			return nil
		}, parts[1], parts[2], gen)
	if !found || boxesRaw == "" {
		return "", nil, nil, false
	}
	var doc struct {
		Boxes []topicBox `json:"boxes"`
	}
	if json.Unmarshal([]byte(boxesRaw), &doc) != nil {
		return "", nil, nil, false
	}
	var spans []transcriptSpan
	_ = json.Unmarshal([]byte(spansRaw), &spans)
	for _, b := range doc.Boxes {
		if strings.EqualFold(b.ID, bid) {
			return b.Description, b.Chunks, spans, true
		}
	}
	return "", nil, nil, false
}

func (e *Engine) Narrow(refs []string, question string) (string, error) {
	var clean []string
	seen := make(map[string]bool)
	for _, r := range refs {
		t := strings.TrimSpace(r)
		if t != "" && !seen[t] {
			seen[t] = true
			clean = append(clean, t)
			if len(clean) >= 60 {
				break
			}
		}
	}
	qTrim := strings.TrimSpace(question)
	if len(clean) == 0 || qTrim == "" {
		return "", fmt.Errorf("Provide refs and a new sub-question.")
	}
	qVec, _ := e.EmbedCached(qTrim)
	var terms []string
	tseen := make(map[string]bool)
	for _, t := range TokenizeWords(qTrim) {
		if !stopWords[t] && !tseen[t] {
			tseen[t] = true
			terms = append(terms, t)
		}
	}

	type nrow struct {
		ref    string
		desc   string
		tokens int
		kind   string
		author string
		date   string
		sem    *float64
		kw     float64
		best   string
		prov   string
		at     string
	}
	var rows []nrow
	for _, r := range clean {
		e.cacheMu.Lock()
		cached := e.cache[r]
		e.cacheMu.Unlock()
		isBox := strings.Contains(r, "@box:")
		var boxDesc string
		var boxChunks []int
		var boxSpans []transcriptSpan
		boxFound := false
		var boxSet map[int]bool
		if isBox && cached == nil {
			boxDesc, boxChunks, boxSpans, boxFound = e.resolveBoxRef(r)
			if boxFound {
				boxSet = make(map[int]bool, len(boxChunks))
				for _, ci := range boxChunks {
					boxSet[ci] = true
				}
			}
		}
		var gids []uint32
		if cached != nil {
			gids = cached.ChunkGIDs
		} else {
			src := sourceOfRef(r)
			_ = e.DB.Query("SELECT gid FROM chunk_meta WHERE source=? AND ai=0 ORDER BY idx LIMIT 200", func(st *sqlite.Stmt) error {
				gids = append(gids, uint32(st.ColumnInt64(0)))
				return nil
			}, src)
		}
		hasRealGID := false
		for _, g := range gids {
			if g < 0x80000000 {
				hasRealGID = true
				break
			}
		}
		if !hasRealGID {
			src := sourceOfRef(r)
			var evBest *float64
			var evFound bool
			var evBuf [embed.Dim]float32
			_ = e.DB.Query("SELECT vec FROM extra_vecs WHERE lower(source)=lower(?) OR lower(source) LIKE lower(?) LIMIT 32", func(st *sqlite.Stmt) error {
				evFound = true
				if qVec != nil {
					if embed.DecodeVecInto(st.ColumnBlobCopy(0), evBuf[:]) {
						cos := vectors.Cosine(qVec, evBuf[:])
						if evBest == nil || cos > *evBest {
							cv := cos
							evBest = &cv
						}
					}
				}
				return nil
			}, src, src+"#%")
			if evFound {
				k := "tweet"
				if strings.HasPrefix(src, "youtube:") {
					k = "youtube"
				} else if strings.HasPrefix(src, "article:") {
					k = "article"
				} else if strings.HasPrefix(src, "linkedin:") {
					k = "linkedin"
				} else if strings.HasPrefix(src, "thread:") {
					k = "thread"
				}
				synthMap := e.hydrateSynthSources([]uint32{0x80000001}, map[uint32]string{0x80000001: src})
				desc := "(indexed in extra_vecs)"
				prov := "metadata"
				nAuth, nDate, nTok := "", "", 20
				if sc := synthMap[0x80000001]; sc != nil {
					switch {
					case sc.Kind == "youtube" && sc.Title != "":
						desc = truncateOneLine(sc.Title, 140)
					case k == "tweet" || k == "thread":
						summary := ""
						tid := strings.SplitN(strings.SplitN(strings.TrimPrefix(strings.TrimPrefix(src, "tweet:"), "thread:"), "#", 2)[0], "@", 2)[0]
						_ = e.DB.Query("SELECT COALESCE(ai_summary,'') FROM tweets WHERE tweet_id=?", func(st *sqlite.Stmt) error {
							summary = strings.TrimSpace(st.ColumnText(0))
							return nil
						}, tid)
						if summary != "" {
							desc = truncateOneLine(summary, 140)
							prov = "AI-summary"
						} else {
							desc = fmt.Sprintf("[%s, %d words; call pull(refs=[%q]) for full text]", k, len(strings.Fields(sc.Text)), r)
						}
					default:
						desc = fmt.Sprintf("[%s, %d words; call pull(refs=[%q]) for full text]", k, len(strings.Fields(sc.Text)), r)
					}
					nAuth = sc.Author
					if sc.DateTS != vectors.UnknownDate && sc.DateTS > 0 {
						nDate = time.Unix(sc.DateTS, 0).UTC().Format("2006-01-02")
					}
					if len(sc.Text) > 0 {
						nTok = max(20, len(sc.Text)/4)
					}
				}
				rows = append(rows, nrow{ref: r, desc: desc, tokens: nTok, kind: k, author: nAuth, date: nDate, best: r, sem: evBest, prov: prov})
				continue
			}
			fallbackKind := "tweet"
			switch {
			case strings.HasPrefix(r, "youtube:") || strings.HasPrefix(r, "video:") || strings.HasPrefix(r, "box:"):
				fallbackKind = "youtube"
			case strings.HasPrefix(r, "article:"):
				fallbackKind = "article"
			case strings.HasPrefix(r, "linkedin:"):
				fallbackKind = "linkedin"
			case strings.HasPrefix(r, "thread:"):
				fallbackKind = "thread"
			}
			rows = append(rows, nrow{ref: r, desc: "(not in the index; pull it directly)", kind: fallbackKind, best: r, prov: "metadata"})
			continue
		}
		cmap := e.fetchChunksByGIDs(gids, qVec != nil)
		var bestSem *float64
		bestRef := r
		maxKW := 0.0
		firstChunk := cmap[gids[0]]
		for gi, g := range gids {
			if boxSet != nil && !boxSet[gi] {
				continue
			}
			c := cmap[g]
			if c == nil {
				continue
			}
			if qVec != nil && len(c.Vec) > 0 {
				cos := vectors.Cosine(qVec, c.Vec)
				if bestSem == nil || cos > *bestSem {
					cv := cos
					bestSem = &cv
					if !isBox {
						bestRef = c.Ref
					}
				}
			}
			if len(terms) > 0 {
				hits := 0
				for _, t := range terms {
					if c.Tokens[t] {
						hits++
					}
				}
				kw := float64(hits) / float64(len(terms))
				if kw > maxKW {
					maxKW = kw
				}
			}
		}
		if cached != nil {
			if cached.Kind == "box" {
				bestRef = r
			}
			at := ""
			if (cached.Kind == "box" || cached.Kind == "segment") && len(cached.Ranges) > 0 {
				rl := cached.Ranges
				if len(rl) > 8 {
					rl = rl[:8]
				}
				at = rangeLabel(rl)
			}
			rows = append(rows, nrow{
				ref: r, desc: cached.Desc, tokens: cached.Tokens, kind: cached.Kind,
				author: cached.Author, date: cached.Date, sem: bestSem,
				kw: math.Round(maxKW*100) / 100, best: bestRef, prov: cached.Prov, at: at,
			})
		} else if isBox && boxFound {
			tokSum := 20
			var validIdx []int
			for _, ci := range boxChunks {
				if ci >= 0 && ci < len(boxSpans) {
					validIdx = append(validIdx, ci)
					tl := boxSpans[ci].TextLen
					if tl == 0 {
						tl = len(boxSpans[ci].Text)
					}
					tokSum += int(float64(tl)/CharsPerToken) + 1
				}
			}
			at := ""
			if len(validIdx) > 0 {
				var ranges [][2]int64
				for _, run := range chunkRuns(validIdx) {
					ranges = append(ranges, [2]int64{boxSpans[run[0]].StartMS, spanEndMS(boxSpans, run[1])})
				}
				if len(ranges) > 8 {
					ranges = ranges[:8]
				}
				at = rangeLabel(ranges)
			}
			author, date := "", ""
			if firstChunk != nil {
				author = firstChunk.Author
				date = formatDay(firstChunk.DateTS)
			}
			rows = append(rows, nrow{
				ref: r, desc: boxDesc, tokens: tokSum, kind: "box",
				author: author, date: date, sem: bestSem,
				kw: math.Round(maxKW*100) / 100, best: r, prov: "AI-summary", at: at,
			})
		} else if firstChunk != nil {
			// Wave 107 (Area E P1 / D-060): never emit verbatim passage text in narrow() manifests.
			aiDesc := ""
			if firstChunk.Kind == "tweet" || firstChunk.Kind == "thread" {
				tid := strings.SplitN(strings.SplitN(strings.TrimPrefix(strings.TrimPrefix(r, "tweet:"), "thread:"), "#", 2)[0], "@", 2)[0]
				if tid != "" && tid != r {
					_ = e.DB.Query("SELECT COALESCE(ai_summary,'') FROM tweets WHERE tweet_id=? LIMIT 1", func(st *sqlite.Stmt) error {
						aiDesc = strings.TrimSpace(st.ColumnText(0))
						return nil
					}, tid)
				}
			}
			prov := "AI-summary"
			if aiDesc == "" {
				prov = "metadata"
				aiDesc = fmt.Sprintf("[%s, %d words; call pull(refs=[%q]) for full text]", firstChunk.Kind, len(strings.Fields(firstChunk.Text)), bestRef)
			}
			rows = append(rows, nrow{
				ref: r, desc: clipWords(aiDesc, 240), tokens: estTokens(firstChunk.Text), kind: firstChunk.Kind,
				author: firstChunk.Author, date: formatDay(firstChunk.DateTS), sem: bestSem,
				kw: math.Round(maxKW*100) / 100, best: bestRef, prov: prov,
			})
		}
	}

	sort.Slice(rows, func(i, j int) bool {
		si := 0.25 * rows[i].kw
		if rows[i].sem != nil {
			si += 0.75 * (*rows[i].sem)
		}
		sj := 0.25 * rows[j].kw
		if rows[j].sem != nil {
			sj += 0.75 * (*rows[j].sem)
		}
		return si > sj
	})

	var topSem *float64
	topKW := 0.0
	for _, r := range rows {
		if r.sem != nil && (topSem == nil || *r.sem > *topSem) {
			v := *r.sem
			topSem = &v
		}
		if r.kw > topKW {
			topKW = r.kw
		}
	}
	verdict := "WEAK (keyword only; semantic model unavailable): a fresh search() is likely warranted."
	if topSem != nil {
		if *topSem >= 0.45 {
			verdict = "STRONG: the answer is probably already in hand; pull the top rows."
		} else if *topSem >= 0.30 {
			verdict = "PARTIAL: related material in hand; pull the top rows, then consider a fresh search."
		} else {
			verdict = "WEAK: nothing in hand covers this; a fresh search() is warranted."
		}
	} else if topKW >= 0.6 {
		verdict = "STRONG (keyword)"
	}
	topSemStr := "None"
	if topSem != nil {
		topSemStr = fmt.Sprintf("%.2f", *topSem)
	}
	out := []string{fmt.Sprintf("NARROW %q | %d refs re-scored locally | best sem %s kw %.2f | %s",
		qTrim, len(rows), topSemStr, topKW, verdict)}
	rowLabels := map[string]string{"tweet": "X post", "thread": "X thread", "article": "X article", "box": "YouTube topic", "segment": "YouTube segment", "linkedin": "LinkedIn"}
	for i, r := range rows {
		semStr := "n/a"
		if r.sem != nil {
			semStr = fmt.Sprintf("%.2f", *r.sem)
		}
		atNote := ""
		if r.at != "" {
			atNote = " | best at " + r.at
		}
		lbl := rowLabels[r.kind]
		if lbl == "" {
			lbl = r.kind
		}
		out = append(out, fmt.Sprintf("  %d. sem %s | kw %.2f | ~%d tok | %s | %s | %s%s",
			i+1, semStr, r.kw, r.tokens, lbl, r.author, r.date, atNote))
		out = append(out, "      ref: "+r.best)
		out = append(out, fmt.Sprintf("      desc [%s]: %s", r.prov, clipWords(r.desc, 240)))
	}
	return strings.Join(out, "\n"), nil
}

// recencyBoostForDate applies a gentle recency multiplier so fresh GTM playbooks
// break close semantic/lexical ties ahead of older posts without overriding dominant matches.
func recencyBoostForDate(dateStr string) float64 {
	d := strings.TrimSpace(dateStr)
	if len(d) < 10 {
		return 1.0
	}
	t, err := time.Parse("2006-01-02", d[:10])
	if err != nil {
		return 1.0
	}
	ageDays := time.Since(t).Hours() / 24.0
	switch {
	case ageDays <= 14:
		return 1.12
	case ageDays <= 45:
		return 1.06
	case ageDays <= 120:
		return 1.02
	default:
		return 1.0
	}
}

// expandGTMSynonyms expands high-signal B2B/GTM query terms for fallback lexical recall.
func expandGTMSynonyms(q string) string {
	low := strings.ToLower(q)
	synMap := map[string]string{
		"deliverability":  "inbox placement spf dkim dmarc warmup",
		"dkim":            "spf dmarc authentication dns setup",
		"enrichment":      "waterfall clay apollo data",
		"cold email":      "outbound sequence copywriting deliverability",
		"reply rate":      "positive reply conversion response",
		"waterfall":       "clay enrichment provider cascade",
		"personalization": "first line icebreaker research signal",
		"scraping":        "apollo clay apify lead list",
		"icp":             "target audience buyer persona firmographics",
		"linkedin":        "heyreach social selling dm outreach",
		"instantly":       "smartlead bison sequencer sending inbox",
		"smartlead":       "instantly sequencer deliverability inbox",
		"heyreach":        "linkedin automation dm outreach sequence",
		"clay":            "waterfall enrichment claygent table signal",
		"apollo":          "lead list prospecting scraping database",
		"ai sdr":          "autonomous outbound agent claude workflow",
		"agent":           "automation workflow claude mcp pipeline",
		"claude":          "anthropic mcp agent prompt coding",
		"intent":          "buying signal trigger hiring funding",
		"signal":          "intent trigger job change funding news",
		"follow up":       "sequence cadence bump reply thread",
		"subject line":    "open rate hook preview copywriting",
		"cta":             "call to action soft offer interest",
		"offer":           "value proposition guarantee risk reversal positioning",
		"case study":      "social proof testimonial roi result",
		"agency":          "retainer client acquisition fulfillment outbound",
		"pricing":         "retainer pay per meeting performance offer",
		"bounce":          "verification zero bounce mx deliverability",
		"spam":            "deliverability placement blacklist warmup dmarc",
		"domain":          "secondary mailbox google workspace outlook dns",
		"warmup":          "inbox placement sending ramp deliverability",
		"copywriting":     "hook angle script messaging sequence",
		"hook":            "opening line angle headline attention",
		"outbound":        "cold email linkedin prospecting pipeline gtm",
		"gtm":             "outbound pipeline growth revenue sales",
		"meeting":         "booked call calendar conversion pipeline",
	}
	var keys []string
	for k := range synMap {
		if strings.Contains(low, k) {
			keys = append(keys, k)
		}
	}
	if len(keys) == 0 {
		return ""
	}
	sort.Strings(keys)
	var added []string
	for _, k := range keys {
		added = append(added, synMap[k])
	}
	return strings.Join(added, " ")
}

// detectTemporalIntent inspects queries for temporal urgency cues ("right now",
// "latest", "this week", "2026") so Research and Search strongly favor current
// tactics over multi-year-old posts when the user asks what works now.
func detectTemporalIntent(queries []string, preferRecent bool) (halfLifeDays, boostWeight, stalePenalty, staleAgeDays float64) {
	joined := strings.ToLower(strings.Join(queries, " "))
	urgentCues := []string{"right now", "this week", "today", "latest", "currently", "just dropped", "new in 2026"}
	for _, c := range urgentCues {
		if strings.Contains(joined, c) {
			return 21.0, 1.6, 0.45, 180.0
		}
	}
	recentCues := []string{"this month", "recent", "recently", "2026", "trending"}
	for _, c := range recentCues {
		if strings.Contains(joined, c) {
			return 60.0, 0.9, 0.70, 365.0
		}
	}
	if preferRecent {
		return 180.0, 0.35, 1.0, 0.0
	}
	return 180.0, 0.05, 1.0, 0.0
}

// formatYouTubeTimestampLink formats a clickable Markdown timestamp link
// [MM:SS-MM:SS](https://...&t=Xs) (or [MM:SS](...) when endMS < 0).
func formatYouTubeTimestampLink(vidURL string, startMS, endMS int64) string {
	label := formatMMSS(startMS)
	if endMS >= 0 {
		label = fmt.Sprintf("%s-%s", formatMMSS(startMS), formatMMSS(endMS))
	}
	link := formatLink(vidURL, startMS)
	if link == "" {
		return "[" + label + "]"
	}
	return fmt.Sprintf("[%s](%s)", label, link)
}

// formatCompactQuotedTweetLine fetches a compact 1-line quote preview for thread members.
func (e *Engine) formatCompactQuotedTweetLine(quoteID string) string {
	if e == nil || e.DB == nil || strings.TrimSpace(quoteID) == "" {
		return ""
	}
	var qHandle, qName, qText string
	found := false
	_ = e.DB.Query(
		"SELECT COALESCE(author_handle,''), COALESCE(author_name,''), COALESCE(NULLIF(clean_text,''), raw_text, '') FROM tweets WHERE tweet_id=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			found = true
			qHandle, qName, qText = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2)
			return nil
		}, quoteID,
	)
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
	excerpt := truncateOneLine(qText, 220)
	if excerpt == "" {
		return ""
	}
	return fmt.Sprintf("Quoted @%s: %s", who, excerpt)
}

// researchMediaFTSHits runs a tweet_media_fts lookup for Research, enforcing
// ai_class NOT IN ('ad','story') and watchlist purity.
func (e *Engine) researchMediaFTSHits(q string, authorIDs []string, days int, excludeSrc string, excl *ExcludeSet, limit int) []string {
	if e == nil || e.DB == nil || strings.TrimSpace(q) == "" {
		return nil
	}
	var ftsTokens []string
	seenTok := make(map[string]bool)
	for _, w := range strings.Fields(strings.ToLower(q)) {
		w = strings.Trim(w, `"'.,;:!?()[]{}<>/-`)
		if len(w) < 2 || stopWords[w] || seenTok[w] {
			continue
		}
		seenTok[w] = true
		ftsTokens = append(ftsTokens, `"`+strings.ReplaceAll(w, `"`, "")+`"`)
		if len(ftsTokens) >= 10 {
			break
		}
	}
	if len(ftsTokens) == 0 {
		return nil
	}
	wlSQL := e.watchlistSQL("t")
	ftsMatch := strings.Join(ftsTokens, " OR ")
	ftsWhere := "WHERE tweet_media_fts MATCH ? AND COALESCE(t.ai_class,'keep') NOT IN ('ad','story')" + wlSQL
	args := []any{ftsMatch}
	if len(authorIDs) > 0 {
		var conds []string
		for _, aid := range authorIDs {
			if aid == "" {
				continue
			}
			conds = append(conds, "(LOWER(COALESCE(t.author_id,''))=LOWER(?) OR LOWER(ltrim(COALESCE(t.author_handle,''),'@'))=LOWER(ltrim(?,'@')))")
			args = append(args, aid, strings.TrimPrefix(aid, "x:"))
		}
		if len(conds) > 0 {
			ftsWhere += " AND (" + strings.Join(conds, " OR ") + ")"
		}
	}
	if days > 0 {
		cutoff := time.Now().Unix() - int64(days)*86400
		ftsWhere += " AND COALESCE(t.posted_ts,0) >= ?"
		args = append(args, cutoff)
	}
	if limit <= 0 {
		limit = 60
	}
	args = append(args, excl.FetchLimit(limit*2, 2000))
	sqlStr := `SELECT m.tweet_id
	           FROM tweet_media_fts f
	           JOIN tweet_media m ON m.tweet_id=f.tweet_id AND m.media_index=f.media_index
	           JOIN tweets t ON t.tweet_id=m.tweet_id ` + ftsWhere + `
	           ORDER BY bm25(tweet_media_fts) ASC, COALESCE(t.posted_ts,0) DESC LIMIT ?`
	var out []string
	seen := make(map[string]bool)
	_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
		tid := strings.TrimSpace(st.ColumnText(0))
		if tid == "" || seen[tid] {
			return nil
		}
		if excl != nil && excl.MatchesKindID("tweet", tid) {
			return nil
		}
		if excludeSrc != "" && ("tweet:"+tid == excludeSrc) {
			return nil
		}
		seen[tid] = true
		out = append(out, tid)
		if len(out) >= limit {
			return nil
		}
		return nil
	}, args...)
	if len(out) > limit {
		out = out[:limit]
	}
	return out
}

// hydrateSynthSources hydrates newly synced extra_vecs and tweet_media_fts sources
// into ChunkRow objects so they flow seamlessly through Research's RRF & clustering.
func (e *Engine) hydrateSynthSources(gids []uint32, srcByGID map[uint32]string) map[uint32]*ChunkRow {
	out := make(map[uint32]*ChunkRow, len(gids))
	if len(gids) == 0 || e == nil || e.DB == nil {
		return out
	}
	tweetGIDs := make(map[string]uint32)
	articleGIDs := make(map[string]uint32)
	linkedinGIDs := make(map[string]uint32)
	type ytSynthReq struct {
		gid     uint32
		rawSrc  string
		baseSrc string
		idx     int
	}
	ytByVid := make(map[string][]ytSynthReq)
	var allSrcs []string
	for _, g := range gids {
		src := srcByGID[g]
		if src == "" {
			continue
		}
		allSrcs = append(allSrcs, src)
		if strings.HasPrefix(src, "tweet:") {
			tweetGIDs[strings.TrimPrefix(src, "tweet:")] = g
		} else if strings.HasPrefix(src, "article:") {
			articleGIDs[strings.TrimPrefix(src, "article:")] = g
		} else if strings.HasPrefix(src, "linkedin:") {
			linkedinGIDs[strings.TrimPrefix(src, "linkedin:")] = g
		} else if strings.HasPrefix(src, "youtube:") {
			base := src
			idx := 0
			if hash := strings.IndexByte(src, '#'); hash > 0 {
				base = src[:hash]
				if n, err := strconv.Atoi(src[hash+1:]); err == nil {
					idx = n
				}
			}
			parts := strings.Split(base, ":")
			if len(parts) >= 2 && parts[1] != "" {
				ytByVid[parts[1]] = append(ytByVid[parts[1]], ytSynthReq{gid: g, rawSrc: src, baseSrc: base, idx: idx})
			}
		}
	}
	vecsBySrc := make(map[string][]float32, len(allSrcs))
	for s := 0; s < len(allSrcs); s += 100 {
		part := allSrcs[s:min(s+100, len(allSrcs))]
		phs := make([]string, len(part))
		args := make([]any, len(part))
		for i, v := range part {
			phs[i] = "?"
			args[i] = v
		}
		_ = e.DB.Query("SELECT source, vec FROM extra_vecs WHERE source IN ("+strings.Join(phs, ",")+")",
			func(st *sqlite.Stmt) error {
				if v := embed.DecodeVec(st.ColumnBlobCopy(1)); v != nil {
					vecsBySrc[st.ColumnText(0)] = v
				}
				return nil
			}, args...)
	}
	wlSQL := e.watchlistSQL("")
	if len(tweetGIDs) > 0 {
		tids := make([]string, 0, len(tweetGIDs))
		for id := range tweetGIDs {
			tids = append(tids, id)
		}
		for s := 0; s < len(tids); s += 100 {
			part := tids[s:min(s+100, len(tids))]
			phs := make([]string, len(part))
			args := make([]any, len(part))
			for i, id := range part {
				phs[i] = "?"
				args[i] = id
			}
			_ = e.DB.Query(
				"SELECT tweet_id, COALESCE(url,''), COALESCE(author_id,''), COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), COALESCE(posted_ts,0), COALESCE(content_state,'complete'), COALESCE(thread_id,''), COALESCE(NULLIF(clean_text,''), raw_text, '') FROM tweets WHERE tweet_id IN ("+strings.Join(phs, ",")+") AND COALESCE(ai_class,'keep') NOT IN ('ad','story')"+wlSQL,
				func(st *sqlite.Stmt) error {
					tid := st.ColumnText(0)
					g, ok := tweetGIDs[tid]
					if !ok {
						return nil
					}
					u := st.ColumnText(1)
					if u == "" {
						u = "https://x.com/i/status/" + tid
					}
					dts := st.ColumnInt64(4)
					if dts <= 0 {
						dts = vectors.UnknownDate
					}
					txt := st.ColumnText(7)
					src := "tweet:" + tid
					out[g] = &ChunkRow{
						GID: g, Source: src, Kind: "tweet", Ref: src,
						AuthorID: st.ColumnText(2), Author: st.ColumnText(3),
						URL: u, DateTS: dts, State: st.ColumnText(5), ThreadID: st.ColumnText(6),
						StartMS: -1, EndMS: -1, Usable: true, Text: txt,
						Tokens: TokenSet(txt), Vec: vecsBySrc[src],
					}
					return nil
				}, args...)
		}
	}
	if len(articleGIDs) > 0 {
		aids := make([]string, 0, len(articleGIDs))
		for id := range articleGIDs {
			aids = append(aids, id)
		}
		for s := 0; s < len(aids); s += 100 {
			part := aids[s:min(s+100, len(aids))]
			phs := make([]string, len(part))
			args := make([]any, len(part))
			for i, id := range part {
				phs[i] = "?"
				args[i] = id
			}
			_ = e.DB.Query(
				"SELECT article_id, COALESCE(url,''), COALESCE(author_id,''), COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), COALESCE(title,''), COALESCE(published_ts,0), COALESCE(content_state,'complete'), COALESCE(NULLIF(ai_summary,''), NULLIF(text,''), raw_text, '') FROM articles WHERE article_id IN ("+strings.Join(phs, ",")+")"+wlSQL,
				func(st *sqlite.Stmt) error {
					aid := st.ColumnText(0)
					g, ok := articleGIDs[aid]
					if !ok {
						return nil
					}
					dts := st.ColumnInt64(5)
					if dts <= 0 {
						dts = vectors.UnknownDate
					}
					txt := clipRunes(st.ColumnText(7), 1400)
					src := "article:" + aid
					out[g] = &ChunkRow{
						GID: g, Source: src, Kind: "article", Ref: src,
						AuthorID: st.ColumnText(2), Author: st.ColumnText(3),
						Title: sanitizeArticleTitle(st.ColumnText(4), txt),
						URL:   st.ColumnText(1), DateTS: dts, State: st.ColumnText(6),
						StartMS: -1, EndMS: -1, Usable: true, Text: txt,
						Tokens: TokenSet(txt), Vec: vecsBySrc[src],
					}
					return nil
				}, args...)
		}
	}
	if len(ytByVid) > 0 {
		vids := make([]string, 0, len(ytByVid))
		for vid := range ytByVid {
			vids = append(vids, vid)
		}
		for s := 0; s < len(vids); s += 100 {
			part := vids[s:min(s+100, len(vids))]
			phs := make([]string, len(part))
			args := make([]any, len(part))
			for i, id := range part {
				phs[i] = "?"
				args[i] = id
			}
			_ = e.DB.Query(
				"SELECT v.video_id, COALESCE(v.title,''), COALESCE(v.url,''), COALESCE(y.author_id,''), COALESCE(NULLIF(y.name,''), y.handle, 'YouTube'), COALESCE(v.published_at,''), COALESCE(tr.text,'') "+
					"FROM videos v JOIN youtube_channels y ON y.channel_id=v.channel_id "+
					"LEFT JOIN transcripts tr ON tr.video_id=v.video_id "+
					"WHERE v.video_id IN ("+strings.Join(phs, ",")+") AND COALESCE(y.enabled,0)=1",
				func(st *sqlite.Stmt) error {
					vid := st.ColumnText(0)
					reqs := ytByVid[vid]
					if len(reqs) == 0 {
						return nil
					}
					u := st.ColumnText(2)
					if u == "" {
						u = "https://www.youtube.com/watch?v=" + vid
					}
					dts := parseISODateTS(st.ColumnText(5))
					txt := clipRunes(st.ColumnText(6), 1400)
					toks := TokenSet(txt)
					for _, req := range reqs {
						if _, exists := out[req.gid]; exists {
							continue
						}
						out[req.gid] = &ChunkRow{
							GID: req.gid, Source: req.baseSrc, Idx: req.idx, Kind: "youtube", Ref: req.baseSrc,
							AuthorID: st.ColumnText(3), Author: st.ColumnText(4),
							Title: st.ColumnText(1), URL: u, DateTS: dts, State: "complete",
							StartMS: -1, EndMS: -1, Usable: true, Text: txt,
							Tokens: toks, Vec: vecsBySrc[req.rawSrc],
						}
					}
					return nil
				}, args...)
		}
	}
	if len(linkedinGIDs) > 0 && linkedInTableExists(e.DB, "linkedin_posts") {
		for pid, g := range linkedinGIDs {
			_ = e.DB.Query(`SELECT COALESCE(NULLIF(author_name,''), author_handle, ''), COALESCE(author_handle,''), COALESCE(text,''), COALESCE(NULLIF(posted_at,''), fetched_at, ''), COALESCE(post_url,'') FROM linkedin_posts WHERE post_id=? LIMIT 1`,
				func(st *sqlite.Stmt) error {
					out[g] = &ChunkRow{
						GID:    g,
						Source: "linkedin:" + pid,
						Kind:   "linkedin",
						Ref:    "linkedin:" + pid,
						Author: st.ColumnText(0),
						Text:   st.ColumnText(2),
						DateTS: parseISODateTS(st.ColumnText(3)),
						URL:    st.ColumnText(4),
						Usable: true,
					}
					return nil
				}, pid)
		}
	}
	return out
}

// filterResearchTweetCandidates enforces ai_class NOT IN ('ad','story') and
// watchlist purity on hydrated Research tweet candidates.
func (e *Engine) filterResearchTweetCandidates(order []uint32, rows map[uint32]*ChunkRow) map[string]bool {
	allowed := make(map[string]bool)
	if e == nil || e.DB == nil {
		return allowed
	}
	seen := make(map[string]bool)
	var tids []string
	for _, g := range order {
		c := rows[g]
		if c == nil || c.Kind != "tweet" {
			continue
		}
		if idx := strings.IndexByte(c.Source, ':'); idx > 0 && c.Source[:idx] == "tweet" {
			tid := strings.TrimSpace(c.Source[idx+1:])
			if tid != "" && !seen[tid] {
				seen[tid] = true
				tids = append(tids, tid)
			}
		}
	}
	if len(tids) == 0 {
		return allowed
	}
	wlSQL := e.watchlistSQL("")
	for s := 0; s < len(tids); s += 100 {
		part := tids[s:min(s+100, len(tids))]
		phs := make([]string, len(part))
		args := make([]any, len(part))
		for i, id := range part {
			phs[i] = "?"
			args[i] = id
		}
		_ = e.DB.Query(
			"SELECT tweet_id FROM tweets WHERE tweet_id IN ("+strings.Join(phs, ",")+") AND COALESCE(ai_class,'keep') NOT IN ('ad','story')"+wlSQL,
			func(st *sqlite.Stmt) error {
				allowed[st.ColumnText(0)] = true
				return nil
			}, args...)
	}
	return allowed
}

// tweetVisionSummaries returns the first non-empty Vision LLM summary per tweet_id.
func (e *Engine) tweetVisionSummaries(ids []string) map[string]string {
	out := make(map[string]string)
	if len(ids) == 0 || e == nil || e.DB == nil {
		return out
	}
	seen := make(map[string]bool)
	var uniq []string
	for _, id := range ids {
		id = strings.TrimSpace(id)
		if id != "" && !seen[id] {
			seen[id] = true
			uniq = append(uniq, id)
		}
	}
	for s := 0; s < len(uniq); s += 200 {
		part := uniq[s:min(s+200, len(uniq))]
		phs := make([]string, len(part))
		args := make([]any, len(part))
		for i, id := range part {
			phs[i] = "?"
			args[i] = id
		}
		_ = e.DB.Query(
			"SELECT tweet_id, COALESCE(vision_summary,'') FROM tweet_media WHERE tweet_id IN ("+strings.Join(phs, ",")+") AND COALESCE(vision_summary,'') != '' ORDER BY media_index ASC",
			func(st *sqlite.Stmt) error {
				tid := st.ColumnText(0)
				if _, exists := out[tid]; !exists {
					if vs := strings.TrimSpace(st.ColumnText(1)); vs != "" {
						out[tid] = vs
					}
				}
				return nil
			}, args...)
	}
	return out
}

// validThreadID returns tid only if a matching row exists in `threads`,
// preventing broken `(in thread:<id>)` citations in research() output (Wave 96).
func (e *Engine) validThreadID(tid string) string {
	tid = strings.TrimSpace(tid)
	if tid == "" || e == nil || e.DB == nil {
		return ""
	}
	var exists int64
	_ = e.DB.Query("SELECT 1 FROM threads WHERE thread_id=? LIMIT 1", func(st *sqlite.Stmt) error {
		exists = 1
		return nil
	}, tid)
	if exists == 1 {
		return tid
	}
	return ""
}

// cloneExcludeWithSeed merges an optional ExcludeSet with a SeedSource ref so
// related_content never self-leaks across colliding tweet/article/thread IDs.
func cloneExcludeWithSeed(base *ExcludeSet, seed string) *ExcludeSet {
	seed = strings.TrimSpace(seed)
	if seed == "" {
		return base
	}
	out := NewExcludeSet([]string{seed})
	if base != nil {
		for k := range base.xIDs {
			out.xIDs[k] = struct{}{}
		}
		for k := range base.articleIDs {
			out.articleIDs[k] = struct{}{}
		}
		for k := range base.ytVideos {
			out.ytVideos[k] = struct{}{}
		}
		for k := range base.ytBoxes {
			out.ytBoxes[k] = struct{}{}
		}
		for k := range base.ytChunks {
			out.ytChunks[k] = struct{}{}
		}
		for k := range base.liIDs {
			out.liIDs[k] = struct{}{}
		}
		for k := range base.rawExact {
			out.rawExact[k] = struct{}{}
		}
		out.Warnings = append(out.Warnings, base.Warnings...)
	}
	return out
}
