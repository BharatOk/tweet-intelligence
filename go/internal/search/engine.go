package search

import (
	"compress/zlib"
	"encoding/json"
	"fmt"
	"io"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"runtime/debug"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
	"unicode"

	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/sqlite"
	"tweet-intelligence/internal/vectors"
)

const (
	SemanticFloor        = 0.20
	WeakCovSim           = 0.55
	WeakFamilyRel        = 0.35
	CharsPerToken        = 3.6
	DescMax              = 380
	NeighborMS           = 120_000
	DefaultFeed          = "https://raw.githubusercontent.com/BharatOk/tweet-intelligence/cloud-x-feed/feed.json"
	DefaultBookmarksFeed = "https://raw.githubusercontent.com/BharatOk/tweet-intelligence/cloud-x-feed/bookmarks_feed.json"
	DefaultLinkedInFeed  = "https://raw.githubusercontent.com/BharatOk/tweet-intelligence/cloud-x-feed/linkedin_feed.json"
)

var stopWords = map[string]bool{
	"the": true, "a": true, "an": true, "and": true, "or": true, "of": true, "to": true, "in": true,
	"on": true, "for": true, "with": true, "is": true, "are": true, "was": true, "were": true, "be": true,
	"been": true, "it": true, "this": true, "that": true, "as": true, "at": true, "by": true, "from": true,
	"how": true, "what": true, "why": true, "when": true, "which": true, "who": true, "do": true, "does": true,
	"did": true, "can": true, "i": true, "we": true, "you": true, "they": true, "my": true, "our": true,
	"your": true, "not": true, "no": true,
}

var clusterFiller = func() map[string]bool {
	m := make(map[string]bool, 220)
	for k := range stopWords {
		m[k] = true
	}
	words := strings.Fields(
		"about above across after again against all almost alone already also although always among another any anyone " +
			"anything around away back based because become been before being below between beyond both came cannot come " +
			"could doing done down during each either else enough even ever every everyone everything far few find first " +
			"five four get gets getting give given goes going good got great had has have having hello here hers herself " +
			"high him himself his however into itself just keep keeps kind know knows large last later least less let like " +
			"likely little long look looking looks lots made make makes making many maybe mean means might more most mostly " +
			"much must myself near need needs never next nice none nothing now off often okay once one ones only onto " +
			"other others otherwise ought over own part parts per perhaps please possible put quite rather really right " +
			"said same say saying says see seem seems seen set several she should show showed showing shows side since " +
			"small some someone something sometimes soon sort still such sure take takes taking talk talking tell tells " +
			"ten than thank thanks their theirs them themselves then there these they thing things think thinking third " +
			"this those though thought three through thus till time times today together too took toward towards true try " +
			"trying turn two under unless until upon use used uses using usually various very want wants way ways well " +
			"went were whatever when where whether which while who whoever whom whose why will within without won work " +
			"working works would yeah yes yet zero",
	)
	for _, w := range words {
		m[w] = true
	}
	return m
}()

// Engine bundles read/write SQLite store, local INT8 MiniLM embedder, and IVF16 index.
type Engine struct {
	DB           *sqlite.DB
	MLM          *embed.MiniLM8
	IVF          *vectors.IVF16
	DataDir      string
	SettingsPath string
	WatchlistDir string

	cacheMu        sync.Mutex
	cache          map[string]*manifestCacheItem
	order          []string
	embedMu        sync.Mutex
	mlmPath        string
	modelAvailable bool
}

type manifestCacheItem struct {
	Ref       string
	Kind      string
	Author    string
	Date      string
	Title     string
	Desc      string
	Prov      string
	Tokens    int
	Ranges    [][2]int64
	BestRef   string
	ChunkGIDs []uint32
}

// OpenEngine loads SQLite, IVF16, vector metadata, and optionally MiniLM INT8 (can be nil for degraded keyword mode).
func OpenEngine(dataDir string) (*Engine, error) {
	dbPath := filepath.Join(dataDir, "ti.sqlite")
	ivfPath := filepath.Join(dataDir, "vectors.ivf16")
	metaPath := filepath.Join(dataDir, "vectors.meta")
	modelPath := filepath.Join(dataDir, "models", "minilm_l6_int8.bin")

	db, err := sqlite.Open(dbPath, false)
	if err != nil {
		return nil, err
	}
	EnsureWave72Schema(db)
	ivf, err := vectors.OpenIVF16(ivfPath, metaPath)
	if err != nil {
		db.Close()
		return nil, err
	}
	// Lazy embedder (Wave 11 P1-3): weights load on first embed/search call
	// and can be released after idle (ti-mcp trimmer), keeping idle RSS low.
	modelAvailable := false
	if _, err := os.Stat(modelPath); err == nil {
		modelAvailable = true
	}
	runtime.GC()
	debug.FreeOSMemory()
	return &Engine{
		DB:             db,
		IVF:            ivf,
		mlmPath:        modelPath,
		modelAvailable: modelAvailable,
		DataDir:        dataDir,
		SettingsPath:   filepath.Join(dataDir, "settings.json"),
		WatchlistDir:   dataDir,
		cache:          make(map[string]*manifestCacheItem, 256),
	}, nil
}

// Embedder lazy-loads the INT8 MiniLM weights on first use (Wave 11 P1-3).
// Returns nil when no model file is available (degraded keyword-only mode).
func (e *Engine) Embedder() *embed.MiniLM8 {
	e.embedMu.Lock()
	defer e.embedMu.Unlock()
	return e.embedderLocked()
}

func (e *Engine) embedderLocked() *embed.MiniLM8 {
	if e.MLM != nil {
		return e.MLM
	}
	if !e.modelAvailable {
		return nil
	}
	mlm, err := embed.LoadMiniLM8(e.mlmPath, 0)
	if err != nil {
		return nil
	}
	e.MLM = mlm
	return e.MLM
}

// EmbedderLoaded reports whether weights are currently resident.
func (e *Engine) EmbedderLoaded() bool {
	e.embedMu.Lock()
	defer e.embedMu.Unlock()
	return e.MLM != nil
}

// EmbedderReady reports whether a model file is available (loaded or not).
func (e *Engine) EmbedderReady() bool {
	return e.modelAvailable
}

// EmbedText embeds one text, lazy-loading weights on first use.
// Input is capped at 2048 runes because MiniLM truncates at 256 WordPiece tokens
// (~1200-1800 chars); capping prevents burning CPU tokenizing 20k-char article tails.
func (e *Engine) EmbedText(text string) ([]float32, bool) {
	if strings.TrimSpace(text) == "" {
		return nil, false
	}
	e.embedMu.Lock()
	defer e.embedMu.Unlock()
	m := e.embedderLocked()
	if m == nil {
		return nil, false
	}
	if len(text) > 2048 {
		text = clipRunes(text, 2048)
	}
	vec := m.Embed(text)
	if len(vec) != embed.Dim {
		return nil, false
	}
	return vec, true
}

// EmbedCached is EmbedText with the SQLite query cache (see embed.MiniLM8.EmbedCached).
// Checks SQLite query_embed_cache BEFORE loading MiniLM weights so cache hits never load the ~15 MiB model.
func (e *Engine) EmbedCached(text string) ([]float32, bool) {
	if vec, ok := embed.LookupQueryCache(e.DB, text); ok {
		return vec, true
	}
	e.embedMu.Lock()
	defer e.embedMu.Unlock()
	m := e.embedderLocked()
	if m == nil {
		return nil, false
	}
	vec, _ := m.EmbedCached(e.DB, text)
	return vec, vec != nil
}

// ReleaseEmbedder frees the INT8 weights + vocab and returns heap pages to the OS.
func (e *Engine) ReleaseEmbedder() {
	e.embedMu.Lock()
	if e.MLM != nil {
		_ = e.MLM.Close()
		e.MLM = nil
	}
	e.embedMu.Unlock()
	runtime.GC()
	debug.FreeOSMemory()
}

// ShrinkMemory asks SQLite to release unused page-cache and temp memory back to the OS.
func (e *Engine) ShrinkMemory() {
	if e == nil || e.DB == nil {
		return
	}
	_ = e.DB.Exec("PRAGMA shrink_memory")
}

func (e *Engine) Close() {
	if e == nil {
		return
	}
	e.embedMu.Lock()
	if e.MLM != nil {
		_ = e.MLM.Close()
		e.MLM = nil
	}
	e.embedMu.Unlock()
	if e.IVF != nil {
		_ = e.IVF.Close()
	}
	if e.DB != nil {
		e.DB.Close()
	}
}

// ChunkRow holds hydrated metadata + text for one chunk from SQLite chunk_meta.
type ChunkRow struct {
	GID      uint32
	Source   string
	Parent   string
	Box      string
	Idx      int
	Kind     string
	Ref      string
	AuthorID string
	Author   string
	Title    string
	URL      string
	DateTS   int64
	State    string
	ThreadID string
	StartMS  int64
	EndMS    int64
	AI       bool
	Usable   bool
	Text     string
	Tokens   map[string]bool
	Vec      []float32
}

func (e *Engine) fetchChunksByGIDs(gids []uint32, loadVec bool) map[uint32]*ChunkRow {
	out := make(map[uint32]*ChunkRow, len(gids))
	if len(gids) == 0 || e.DB == nil {
		return out
	}
	// Deduplicate
	uniq := make([]uint32, 0, len(gids))
	seen := make(map[uint32]bool, len(gids))
	for _, g := range gids {
		if !seen[g] {
			seen[g] = true
			uniq = append(uniq, g)
		}
	}
	for start := 0; start < len(uniq); start += 100 {
		end := min(start+100, len(uniq))
		part := uniq[start:end]
		phs := make([]string, len(part))
		args := make([]any, len(part))
		for i, g := range part {
			phs[i] = "?"
			args[i] = int64(g)
		}
		sqlStr := "SELECT gid, source, COALESCE(parent,''), COALESCE(box,''), idx, kind, ref, " +
			"COALESCE(author_id,''), COALESCE(author,''), COALESCE(title,''), COALESCE(url,''), " +
			"COALESCE(date_ts, -4611686018427387904), COALESCE(state,''), COALESCE(thread_id,''), " +
			"COALESCE(start_ms,-1), COALESCE(end_ms,-1), ai, usable, COALESCE(text,'') " +
			"FROM chunk_meta WHERE gid IN (" + strings.Join(phs, ",") + ")"
		_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
			gid := uint32(st.ColumnInt64(0))
			c := &ChunkRow{
				GID:      gid,
				Source:   st.ColumnText(1),
				Parent:   st.ColumnText(2),
				Box:      st.ColumnText(3),
				Idx:      int(st.ColumnInt64(4)),
				Kind:     st.ColumnText(5),
				Ref:      st.ColumnText(6),
				AuthorID: st.ColumnText(7),
				Author:   st.ColumnText(8),
				Title:    st.ColumnText(9),
				URL:      st.ColumnText(10),
				DateTS:   st.ColumnInt64(11),
				State:    st.ColumnText(12),
				ThreadID: st.ColumnText(13),
				StartMS:  st.ColumnInt64(14),
				EndMS:    st.ColumnInt64(15),
				AI:       st.ColumnInt64(16) != 0,
				Usable:   st.ColumnInt64(17) != 0,
				Text:     st.ColumnText(18),
			}
			c.Tokens = TokenSet(c.Text)
			if loadVec && e.IVF != nil {
				c.Vec = e.IVF.ReadVector(gid)
			}
			out[gid] = c
			return nil
		}, args...)
	}
	return out
}

func TokenizeWords(text string) []string {
	low := strings.ToLower(text)
	var toks []string
	var cur []rune
	flush := func() {
		if len(cur) >= 2 {
			toks = append(toks, string(cur))
		}
		cur = cur[:0]
	}
	for _, r := range low {
		if unicode.IsLetter(r) || unicode.IsDigit(r) || r == '_' {
			cur = append(cur, r)
		} else {
			flush()
		}
	}
	flush()
	return toks
}

func TokenSet(text string) map[string]bool {
	words := TokenizeWords(text)
	set := make(map[string]bool, len(words))
	for _, w := range words {
		set[w] = true
	}
	return set
}

// NormalizeKind maps aliases ('x', 'video', 'transcript', 'all') to ('tweet'|'article'|'youtube'|"").
func NormalizeKind(kind string) (string, error) {
	k := strings.ToLower(strings.TrimSpace(kind))
	switch k {
	case "", "all", "*", "everything":
		return "", nil
	case "tweet", "tweets", "thread", "x", "x_post":
		return "tweet", nil
	case "article", "articles":
		return "article", nil
	case "youtube", "video", "videos", "transcript", "transcripts":
		return "youtube", nil
	case "linkedin", "li", "linkedin_post", "linkedin_posts":
		return "linkedin", nil
	default:
		return "", fmt.Errorf("kind must be one of: tweet, article, youtube, linkedin, all (aliases: x/x_post, video, transcript, li; 'all'/omit = no filter)")
	}
}

// AuthorWeight resolves per-author weight matching Python _search._author_weight semantics, clamped to [0.25, 4.0].
func AuthorWeight(weights map[string]float64, authorID, author string) float64 {
	if len(weights) == 0 {
		return 1.0
	}
	var raw *float64
	if authorID != "" {
		if v, ok := weights[authorID]; ok {
			raw = &v
		}
	}
	if raw == nil && author != "" {
		norm := strings.ToLower(strings.TrimSpace(strings.TrimPrefix(author, "@")))
		for _, cand := range []string{author, "@" + norm, norm} {
			if v, ok := weights[cand]; ok {
				cv := v
				raw = &cv
				break
			}
		}
		if raw == nil {
			for k, v := range weights {
				if strings.ToLower(strings.TrimSpace(strings.TrimPrefix(k, "@"))) == norm {
					cv := v
					raw = &cv
					break
				}
			}
		}
	}
	if raw == nil || math.IsNaN(*raw) || math.IsInf(*raw, 0) || *raw <= 0 {
		return 1.0
	}
	if *raw < 0.25 {
		return 0.25
	}
	if *raw > 4.0 {
		return 4.0
	}
	return *raw
}

// LoadAuthorWeights reads author_weights from data/settings.json (falling back to SQLite settings table).
func (e *Engine) LoadAuthorWeights() map[string]float64 {
	if e.SettingsPath != "" {
		if b, err := os.ReadFile(e.SettingsPath); err == nil {
			var doc struct {
				AuthorWeights map[string]float64 `json:"author_weights"`
			}
			if json.Unmarshal(b, &doc) == nil && len(doc.AuthorWeights) > 0 {
				return doc.AuthorWeights
			}
		}
	}
	if e.DB != nil {
		var raw string
		_ = e.DB.Query("SELECT value_json FROM settings WHERE key='author_weights' LIMIT 1", func(st *sqlite.Stmt) error {
			raw = st.ColumnText(0)
			return nil
		})
		if raw != "" {
			var m map[string]float64
			if json.Unmarshal([]byte(raw), &m) == nil && len(m) > 0 {
				return m
			}
		}
	}
	return nil
}

// AuthorResolution captures resolve_author_filter result including cross-platform disambiguation.
type AuthorResolution struct {
	AuthorID        string
	AuthorIDs       []string
	Ambiguous       bool
	Candidates      []string
	AmbiguousDetail string
}

func (ar AuthorResolution) AllIDs() []string {
	if len(ar.AuthorIDs) > 0 {
		return ar.AuthorIDs
	}
	if ar.AuthorID != "" {
		return []string{ar.AuthorID}
	}
	return nil
}

// curatedHandlesByDisplayName inverts curatedXToYT by display name so full-name
// queries like "Christian Bonnier" or "Christian Plascencia" resolve both X and
// YouTube identities cleanly without cross-contaminating creators who share a first name.
func curatedHandlesByDisplayName(q string) (xHandle string, ytHandle string, ok bool) {
	qn := strings.Join(strings.Fields(strings.ToLower(strings.TrimSpace(q))), " ")
	if qn == "" {
		return "", "", false
	}
	for xh, pair := range curatedXToYT {
		if strings.Join(strings.Fields(strings.ToLower(pair[1])), " ") == qn {
			return xh, pair[0], true
		}
	}
	return "", "", false
}

func (e *Engine) ResolveAuthorFilter(filter string) AuthorResolution {
	q := strings.ToLower(strings.TrimSpace(strings.TrimPrefix(filter, "@")))
	if q == "" || e.DB == nil {
		return AuthorResolution{}
	}
	targetHandles := make(map[string]bool)
	hasCuratedIdentity := false
	if cx, cyt, ok := curatedHandlesByDisplayName(q); ok {
		targetHandles[cx] = true
		targetHandles[cyt] = true
		hasCuratedIdentity = true
	}
	if cyt, _, ok := CuratedYTForX(q); ok {
		targetHandles[q] = true
		targetHandles[cyt] = true
		hasCuratedIdentity = true
	}
	if cx, _, ok := CuratedXForYT(q); ok {
		targetHandles[cx] = true
		targetHandles[q] = true
		hasCuratedIdentity = true
	}
	type cand struct {
		id       string
		platform string
		handle   string
		name     string
	}
	var exact, partial []cand
	_ = e.DB.Query(
		"SELECT author_id, COALESCE(platform,''), COALESCE(handle,''), COALESCE(name,''), COALESCE(aliases,'[]') FROM authors",
		func(st *sqlite.Stmt) error {
			c := cand{
				id:       st.ColumnText(0),
				platform: st.ColumnText(1),
				handle:   st.ColumnText(2),
				name:     st.ColumnText(3),
			}
			var aliases []string
			_ = json.Unmarshal([]byte(st.ColumnText(4)), &aliases)
			nh := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(c.handle), "@"))
			nn := strings.ToLower(strings.TrimSpace(c.name))
			nid := strings.ToLower(strings.TrimSpace(c.id))
			if q == nid || q == nh || q == nn || (nh != "" && targetHandles[nh]) {
				exact = append(exact, c)
				return nil
			}
			for _, al := range aliases {
				nal := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(al), "@"))
				if nal == q || (nal != "" && targetHandles[nal]) {
					exact = append(exact, c)
					return nil
				}
			}
			if strings.Contains(nh, q) || strings.Contains(nn, q) {
				partial = append(partial, c)
			}
			return nil
		},
	)
	matches := exact
	if len(matches) == 0 {
		matches = partial
	}
	if len(matches) == 0 {
		// Also check youtube_channels or tweets directly if authors table lacked entry
		return AuthorResolution{}
	}
	if len(matches) == 1 {
		return AuthorResolution{AuthorID: matches[0].id, AuthorIDs: []string{matches[0].id}}
	}
	// Wave 64: if all matches belong to the same (platform, canonical handle) — e.g.
	// legacy author_<handle> + numeric X author_id — resolve to the row with the most items
	// instead of returning a false AMBIGUOUS_AUTHOR.
	// Wave 64+65: if all matches share the exact same canonical handle (including
	// cross-platform X + YouTube rows for the same creator like tayloraharen, or
	// legacy author_<handle> + numeric X author_id), resolve to the row with the
	// most items instead of returning a false AMBIGUOUS_AUTHOR.
	sameIdentity := true
	firstHandle := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(matches[0].handle), "@"))
	if firstHandle == "" {
		sameIdentity = false
	} else {
		for _, c := range matches[1:] {
			if strings.ToLower(strings.TrimPrefix(strings.TrimSpace(c.handle), "@")) != firstHandle {
				sameIdentity = false
				break
			}
		}
	}
	if !sameIdentity && hasCuratedIdentity {
		allInCurated := true
		for _, c := range matches {
			nh := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(c.handle), "@"))
			if !targetHandles[nh] && strings.ToLower(strings.TrimSpace(c.name)) != q {
				allInCurated = false
				break
			}
		}
		if allInCurated {
			sameIdentity = true
		}
	}
	if !sameIdentity {
		firstName := strings.ToLower(strings.TrimSpace(matches[0].name))
		if firstName != "" {
			allSameName := true
			for _, c := range matches[1:] {
				if strings.ToLower(strings.TrimSpace(c.name)) != firstName {
					allSameName = false
					break
				}
			}
			if allSameName {
				sameIdentity = true
			}
		}
	}
	if sameIdentity {
		bestID := matches[0].id
		var bestCnt int64 = -1
		for _, c := range matches {
			var cnt int64
			if c.platform == "youtube" {
				_ = e.DB.Query("SELECT count(*) FROM videos v JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE y.author_id=? AND COALESCE(y.enabled,0)=1",
					func(st *sqlite.Stmt) error { cnt = st.ColumnInt64(0); return nil }, c.id)
			} else {
				_ = e.DB.Query("SELECT count(*) FROM tweets WHERE author_id=?",
					func(st *sqlite.Stmt) error { cnt = st.ColumnInt64(0); return nil }, c.id)
			}
			if cnt > bestCnt || (cnt == bestCnt && !strings.HasPrefix(c.id, "author_") && strings.HasPrefix(bestID, "author_")) {
				bestCnt = cnt
				bestID = c.id
			}
		}
		allIDs := make([]string, 0, len(matches))
		seenIDs := make(map[string]bool, len(matches))
		for _, c := range matches {
			if c.id != "" && !seenIDs[c.id] {
				seenIDs[c.id] = true
				allIDs = append(allIDs, c.id)
			}
		}
		return AuthorResolution{AuthorID: bestID, AuthorIDs: allIDs}
	}
	cands := make([]string, 0, len(matches))
	details := make([]string, 0, len(matches))
	for _, c := range matches {
		label := c.handle
		if label == "" {
			label = c.name
		}
		if label == "" {
			label = c.id
		}
		cands = append(cands, label)
		var cnt int64
		if c.platform == "youtube" {
			_ = e.DB.Query("SELECT count(*) FROM videos v JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE y.author_id=? AND COALESCE(y.enabled,0)=1",
				func(st *sqlite.Stmt) error { cnt = st.ColumnInt64(0); return nil }, c.id)
		} else {
			_ = e.DB.Query("SELECT count(*) FROM tweets WHERE author_id=?",
				func(st *sqlite.Stmt) error { cnt = st.ColumnInt64(0); return nil }, c.id)
		}
		details = append(details, fmt.Sprintf("%s (%s, %d items)%s", label, c.platform, cnt, CrossPlatformNote(c.handle, c.platform == "youtube")))
	}
	return AuthorResolution{
		Ambiguous:       true,
		Candidates:      cands,
		AmbiguousDetail: strings.Join(details, "; "),
	}
}

// SearchParams configures hybrid REST / legacy search.
type SearchParams struct {
	Query          string
	Kind           string
	Author         string
	Days           int
	Historical     bool
	Limit          int
	Offset         int
	CaptureStatus  string
	HasMedia       bool
	WatchlistOnly  bool
	BookmarkedOnly bool
	AuthorWeights  map[string]float64
	Exclude        *ExcludeSet
}

// SearchResult matches Python search_content() HTTP payload shape.
type SearchResult struct {
	Items      []map[string]any `json:"items"`
	Total      int              `json:"total"`
	Limit      int              `json:"limit"`
	Offset     int              `json:"offset"`
	Degraded   bool             `json:"degraded"`
	Query      string           `json:"query"`
	Ambiguous  bool             `json:"-"`
	Candidates []string         `json:"-"`
}

var xIDPattern = regexp.MustCompile(`(\d{10,})$`)

func xCanonicalIdentity(kind, cid, url string) string {
	if kind != "tweet" && kind != "thread" && kind != "article" {
		return ""
	}
	if m := xIDPattern.FindStringSubmatch(cid); len(m) > 1 {
		return m[1]
	}
	if m := xIDPattern.FindStringSubmatch(url); len(m) > 1 {
		return m[1]
	}
	return ""
}

// FTS5Query builds safe FTS5 MATCH string ('"tok1" AND "tok2"' or OR fallback).
func FTS5Query(q string, useOr bool) string {
	toks := TokenizeWords(q)
	if len(toks) == 0 {
		return ""
	}
	seen := make(map[string]bool, len(toks))
	uniq := make([]string, 0, len(toks))
	for _, t := range toks {
		if !stopWords[t] && !seen[t] {
			seen[t] = true
			uniq = append(uniq, `"`+t+`"`)
		}
	}
	if len(uniq) == 0 {
		for _, t := range toks {
			if !seen[t] {
				seen[t] = true
				uniq = append(uniq, `"`+t+`"`)
			}
		}
	}
	sep := " AND "
	if useOr {
		sep = " OR "
	}
	return strings.Join(uniq, sep)
}

// SearchContent executes hybrid IVF16 semantic + SQLite FTS5 BM25 search with RRF fusion.
func (e *Engine) SearchContent(p SearchParams) (*SearchResult, error) {
	if e == nil || e.DB == nil {
		return &SearchResult{Items: []map[string]any{}, Limit: p.Limit, Offset: p.Offset, Query: p.Query}, nil
	}
	if p.Exclude != nil {
		p.Exclude.ExpandThreads(e.DB)
	}
	if p.Limit <= 0 {
		p.Limit = 50
	}
	if p.Limit > 200 {
		p.Limit = 200
	}
	if p.Offset < 0 {
		p.Offset = 0
	}
	wantedKind, err := NormalizeKind(p.Kind)
	if err != nil {
		return nil, err
	}
	var resAuth AuthorResolution
	if strings.TrimSpace(p.Author) != "" {
		resAuth = e.ResolveAuthorFilter(p.Author)
		if resAuth.Ambiguous {
			return &SearchResult{
				Items:      []map[string]any{},
				Ambiguous:  true,
				Candidates: resAuth.Candidates,
				Limit:      p.Limit,
				Offset:     p.Offset,
				Query:      p.Query,
			}, nil
		}
		if resAuth.AuthorID == "" {
			return &SearchResult{
				Items:  []map[string]any{},
				Total:  0,
				Limit:  p.Limit,
				Offset: p.Offset,
				Query:  p.Query,
			}, nil
		}
	}

	qTrim := strings.TrimSpace(p.Query)
	if qTrim == "" {
		return e.emptyQueryBrowseMulti(p, wantedKind, resAuth.AllIDs())
	}

	// Build vector filter (base non-AI chunks for REST content items, just like search.py)
	flt := vectors.Filter{
		RequireAI: 1,
		MinFloor:  SemanticFloor,
		NProbe:    24,
		MinDateTS: vectors.UnknownDate,
	}
	switch wantedKind {
	case "tweet":
		flt.KindMask = 1 << vectors.KindTweet
	case "article":
		flt.KindMask = 1 << vectors.KindArticle
	case "youtube":
		flt.KindMask = 1 << vectors.KindYouTube
	}
	authIDs := resAuth.AllIDs()
	if len(authIDs) > 0 {
		flt.AuthorIDs = authIDs
		if e.IVF != nil {
			var aidxs []uint16
			for _, aid := range authIDs {
				if aidx, ok := e.IVF.Meta.AuthorMap[aid]; ok {
					aidxs = append(aidxs, aidx)
				}
			}
			if len(aidxs) > 0 {
				flt.HasAuthor = true
				flt.AuthorIdx = aidxs[0]
				flt.AuthorIdxs = aidxs
			}
		}
		// An author with no IVF chunks (FTS/extra_vecs-only, e.g. never embedded
		// into chunk_meta) must not zero the search: the keyword and
		// extra_vecs branches still run, and hydrateSources enforces the
		// author filter on every hit.
	}
	if p.Days > 0 {
		flt.MinDateTS = time.Now().Unix() - int64(p.Days)*86400
	}

	var qVec []float32
	degraded := false
	qVec, _ = e.EmbedCached(qTrim)
	if qVec == nil {
		degraded = true
	}

	// 1. Semantic branch (per-source best chunk)
	type semInfo struct {
		sim float64
		gid uint32
		idx int32
	}
	semBySource := make(map[string]semInfo)
	if qVec != nil && e.IVF != nil {
		ivfK := 350
		if !p.Exclude.Empty() {
			ivfK = p.Exclude.FetchLimit(350, 2000)
		}
		hits, _, _, err := e.IVF.Search(qVec, flt, ivfK, false)
		if err != nil {
			return nil, err
		}
		gids := make([]uint32, len(hits))
		for i, h := range hits {
			gids[i] = h.GID
		}
		metaRows := e.fetchChunksByGIDs(gids, false)
		for _, h := range hits {
			c := metaRows[h.GID]
			if c == nil || c.AI {
				continue
			}
			if p.Exclude != nil && p.Exclude.MatchesSource(c.Source) {
				continue
			}
			prev, ok := semBySource[c.Source]
			if !ok || h.Score > prev.sim {
				semBySource[c.Source] = semInfo{sim: h.Score, gid: h.GID, idx: int32(c.Idx)}
			}
		}
		// Score any extra_vecs from live sync-cloud additions
		e.scoreExtraVecs(qVec, flt, func(src string, sim float64) {
			if p.Exclude != nil && p.Exclude.MatchesSource(src) {
				return
			}
			prev, ok := semBySource[src]
			if !ok || sim > prev.sim {
				semBySource[src] = semInfo{sim: sim, gid: 0, idx: 0}
			}
		})
	}

	type rankPair struct {
		key string
		val float64
	}
	semList := make([]rankPair, 0, len(semBySource))
	for k, v := range semBySource {
		semList = append(semList, rankPair{k, v.sim})
	}
	sort.Slice(semList, func(i, j int) bool {
		if semList[i].val != semList[j].val {
			return semList[i].val > semList[j].val
		}
		return semList[i].key < semList[j].key
	})
	if len(semList) > 150 {
		semList = semList[:150]
	}
	semRank := make(map[string]int, len(semList))
	for i, rp := range semList {
		semRank[rp.key] = i + 1
	}

	// 2. Keyword branch via FTS5 BM25 (tier1 AND first, then tier2 OR)
	kwOrder := make([]string, 0, 150)
	kwSeen := make(map[string]bool)
	for _, useOr := range []bool{false, true} {
		matchStr := FTS5Query(qTrim, useOr)
		if matchStr == "" || (len(strings.Fields(matchStr)) == 1 && useOr) {
			continue
		}
		sqlStr := "SELECT kind, ext_id FROM fts WHERE fts MATCH ?"
		args := []any{matchStr}
		if wantedKind != "" {
			sqlStr += " AND kind = ?"
			args = append(args, wantedKind)
		}
		kwSQLCap := 150
		if !p.Exclude.Empty() {
			kwSQLCap = p.Exclude.FetchLimit(150, 2000)
		}
		sqlStr += " ORDER BY rank LIMIT ?"
		args = append(args, kwSQLCap)
		_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
			k := st.ColumnText(0)
			ext := st.ColumnText(1)
			srcKey := ext
			if k == "tweet" {
				srcKey = "tweet:" + ext
			} else if k == "article" {
				srcKey = "article:" + ext
			}
			if p.Exclude != nil && p.Exclude.MatchesSource(srcKey) {
				return nil
			}
			if !kwSeen[srcKey] {
				kwSeen[srcKey] = true
				kwOrder = append(kwOrder, srcKey)
			}
			return nil
		}, args...)
		if len(kwOrder) >= 150 {
			break
		}
	}
	if len(kwOrder) > 150 {
		kwOrder = kwOrder[:150]
	}
	kwRank := make(map[string]int, len(kwOrder))
	for i, s := range kwOrder {
		kwRank[s] = i + 1
	}

	// Collect all union keys
	unionKeys := make(map[string]bool, len(semRank)+len(kwRank))
	for k := range semRank {
		unionKeys[k] = true
	}
	for k := range kwRank {
		unionKeys[k] = true
	}

	// Hydrate source metadata from SQLite
	sourcesList := make([]string, 0, len(unionKeys))
	for k := range unionKeys {
		sourcesList = append(sourcesList, k)
	}
	hydrated := e.hydrateSourcesMulti(sourcesList, wantedKind, resAuth.AllIDs(), p.Days, p.CaptureStatus)

	nowSec := float64(time.Now().Unix())
	type rankedItem struct {
		item  map[string]any
		score float64
		ts    int64
		cid   string
		kind  string
	}
	richness := map[string]int{"article": 2, "thread": 1, "tweet": 0, "youtube": 0}
	byIdent := make(map[string]rankedItem)
	nonX := make([]rankedItem, 0, len(hydrated))

	// Wave 33 HasMedia filter: only tweets with downloaded local media pass.
	var mediaTweetIDs map[string]bool
	if p.HasMedia {
		mediaTweetIDs = make(map[string]bool)
		_ = e.DB.Query("SELECT DISTINCT tweet_id FROM tweet_media WHERE COALESCE(local_path,'')<>''", func(st *sqlite.Stmt) error {
			mediaTweetIDs[st.ColumnText(0)] = true
			return nil
		})
	}

	for srcKey, item := range hydrated {
		if p.HasMedia && (item.kind != "tweet" || !mediaTweetIDs[item.id]) {
			continue
		}
		sr, hasSem := semRank[srcKey]
		kr, hasKw := kwRank[srcKey]
		var semTerm, kwTerm float64
		if hasSem {
			semTerm = 0.7 / (60.0 + float64(sr))
		}
		if hasKw {
			kwTerm = 0.3 / (60.0 + float64(kr))
		}
		fused := semTerm + kwTerm
		normFusion := fused / (1.0 / 61.0)
		var recDecay *float64
		finalScore := normFusion
		dateTS := item.dateTS
		if p.Days <= 0 && !p.Historical && dateTS != vectors.UnknownDate && dateTS > 0 {
			ageDays := math.Max(0.0, (nowSec-float64(dateTS))/86400.0)
			d := math.Exp(-math.Log(2.0) * ageDays / 90.0)
			recDecay = &d
			finalScore = 0.9*normFusion + 0.1*d
		}
		aw := 1.0
		if len(p.AuthorWeights) > 0 {
			aw = AuthorWeight(p.AuthorWeights, item.authorID, item.author)
			if aw != 1.0 {
				finalScore *= aw
			}
		}
		var semSim any
		if sinfo, ok := semBySource[srcKey]; ok {
			semSim = math.Round(sinfo.sim*1e6) / 1e6
			if snippet := e.bestChunkSnippet(srcKey, sinfo.idx); snippet != "" && len(item.matchedSpans) == 0 {
				item.matchedSpans = []string{clipRunes(snippet, 280)}
			}
		}
		if len(item.matchedSpans) == 0 && item.fallbackText != "" {
			item.matchedSpans = []string{clipRunes(item.fallbackText, 280)}
		}
		// Relevance floor for non-empty queries: a semantic-only hit below
		// 0.35 is embedding noise. Without this, gibberish queries return
		// ~150 unrelated items that merely clear the 0.20 IVF floor.
		if !hasKw {
			if sinfo, ok := semBySource[srcKey]; !ok || sinfo.sim < 0.35 {
				continue
			}
		}
		cleanText := ""
		if len(item.matchedSpans) > 0 {
			cleanText = item.matchedSpans[0]
		}
		rc := map[string]any{
			"semantic_similarity": semSim,
			"fused_score":         math.Round(fused*1e6) / 1e6,
			"normalized_fusion":   math.Round(normFusion*1e6) / 1e6,
			"author_weight":       math.Round(aw*1e4) / 1e4,
			"final_score":         math.Round(finalScore*1e6) / 1e6,
		}
		if hasSem {
			rc["semantic_rank"] = sr
		} else {
			rc["semantic_rank"] = nil
		}
		if hasKw {
			rc["keyword_rank"] = kr
		} else {
			rc["keyword_rank"] = nil
		}
		if recDecay != nil {
			rc["recency_decay"] = math.Round(*recDecay*1e6) / 1e6
		} else {
			rc["recency_decay"] = nil
		}

		obj := map[string]any{
			"id":                item.id,
			"canonical_id":      item.canonicalID,
			"author_id":         nullableStr(item.authorID),
			"kind":              item.kind,
			"url":               item.url,
			"date":              item.dateISO,
			"author":            item.author,
			"capture_status":    item.captureStatus,
			"thread_nodes":      nil,
			"coverage_state":    nil,
			"clean_text":        cleanText,
			"ai_summary":        item.aiSummary,
			"language":          item.language,
			"is_generated":      item.isGenerated,
			"title":             item.title,
			"matched_spans":     item.matchedSpans,
			"unread_media":      item.unreadMedia,
			"coverage_warnings": []string{},
			"rank_components":   rc,
			"final_score":       finalScore,
		}
		if item.aiClass != nil {
			obj["ai_class"] = *item.aiClass
		}

		ri := rankedItem{item: obj, score: finalScore, ts: dateTS, cid: item.canonicalID, kind: item.kind}
		xid := xCanonicalIdentity(item.kind, item.canonicalID, item.url)
		if xid == "" {
			nonX = append(nonX, ri)
			continue
		}
		if prev, exists := byIdent[xid]; exists {
			if ri.score > prev.score || (ri.score == prev.score && richness[ri.kind] > richness[prev.kind]) {
				byIdent[xid] = ri
			}
		} else {
			byIdent[xid] = ri
		}
	}

	combined := make([]rankedItem, 0, len(nonX)+len(byIdent))
	combined = append(combined, nonX...)
	for _, ri := range byIdent {
		combined = append(combined, ri)
	}
	sort.Slice(combined, func(i, j int) bool {
		if combined[i].score != combined[j].score {
			return combined[i].score > combined[j].score
		}
		if combined[i].ts != combined[j].ts {
			return combined[i].ts > combined[j].ts
		}
		if combined[i].cid != combined[j].cid {
			return combined[i].cid < combined[j].cid
		}
		return combined[i].kind < combined[j].kind
	})
	total := len(combined)
	if p.Offset >= total {
		return &SearchResult{Items: []map[string]any{}, Total: total, Limit: p.Limit, Offset: p.Offset, Degraded: degraded, Query: p.Query}, nil
	}
	end := min(p.Offset+p.Limit, total)
	paged := make([]map[string]any, 0, end-p.Offset)
	for _, ri := range combined[p.Offset:end] {
		paged = append(paged, ri.item)
	}
	return &SearchResult{
		Items:    paged,
		Total:    total,
		Limit:    p.Limit,
		Offset:   p.Offset,
		Degraded: degraded,
		Query:    p.Query,
	}, nil
}

type hydratedSource struct {
	id            string
	canonicalID   string
	authorID      string
	kind          string
	url           string
	dateISO       string
	dateTS        int64
	author        string
	captureStatus string
	aiSummary     any
	aiClass       *string
	language      any
	isGenerated   any
	title         string
	matchedSpans  []string
	fallbackText  string
	unreadMedia   int
}

func (e *Engine) hydrateSources(sources []string, kindFilter, authorIDFilter string, days int, captureStatus string) map[string]*hydratedSource {
	var ids []string
	if authorIDFilter != "" {
		ids = []string{authorIDFilter}
	}
	return e.hydrateSourcesMulti(sources, kindFilter, ids, days, captureStatus)
}

func (e *Engine) hydrateSourcesMulti(sources []string, kindFilter string, authorIDFilters []string, days int, captureStatus string) map[string]*hydratedSource {
	authorAllowed := make(map[string]bool, len(authorIDFilters))
	for _, id := range authorIDFilters {
		if id != "" {
			authorAllowed[id] = true
		}
	}
	out := make(map[string]*hydratedSource, len(sources))
	var tweetIDs, articleIDs, ytSources []string
	for _, s := range sources {
		if strings.HasPrefix(s, "tweet:") {
			tweetIDs = append(tweetIDs, strings.TrimPrefix(s, "tweet:"))
		} else if strings.HasPrefix(s, "article:") {
			articleIDs = append(articleIDs, strings.TrimPrefix(s, "article:"))
		} else if strings.HasPrefix(s, "youtube:") {
			ytSources = append(ytSources, s)
		}
	}
	minTS := int64(0)
	if days > 0 {
		minTS = time.Now().Unix() - int64(days)*86400
	}
	if len(tweetIDs) > 0 && (kindFilter == "" || kindFilter == "tweet") {
		for s := 0; s < len(tweetIDs); s += 80 {
			part := tweetIDs[s:min(s+80, len(tweetIDs))]
			phs := make([]string, len(part))
			args := make([]any, len(part))
			for i, id := range part {
				phs[i] = "?"
				args[i] = id
			}
			sqlStr := "SELECT tweet_id, COALESCE(url,''), COALESCE(author_id,''), COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), " +
				"COALESCE(posted_at,'unknown'), COALESCE(posted_ts,-4611686018427387904), COALESCE(content_state,'complete'), " +
				"ai_summary, ai_class, COALESCE(NULLIF(clean_text,''), raw_text, ''), COALESCE(unread_media, 0) " +
				"FROM tweets WHERE tweet_id IN (" + strings.Join(phs, ",") + ")"
			_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
				tid := st.ColumnText(0)
				aid := st.ColumnText(2)
				if len(authorAllowed) > 0 && !authorAllowed[aid] {
					return nil
				}
				pts := st.ColumnInt64(5)
				if minTS > 0 && (pts == vectors.UnknownDate || pts < minTS) {
					return nil
				}
				cstate := st.ColumnText(6)
				if captureStatus != "" && cstate != captureStatus {
					return nil
				}
				var aiSumm any
				if !st.ColumnIsNull(7) {
					aiSumm = st.ColumnText(7)
				}
				var aiCls *string
				if !st.ColumnIsNull(8) {
					v := st.ColumnText(8)
					aiCls = &v
				}
				out["tweet:"+tid] = &hydratedSource{
					id:            tid,
					canonicalID:   tid,
					authorID:      aid,
					kind:          "tweet",
					url:           st.ColumnText(1),
					dateISO:       st.ColumnText(4),
					dateTS:        pts,
					author:        st.ColumnText(3),
					captureStatus: cstate,
					aiSummary:     aiSumm,
					aiClass:       aiCls,
					title:         "",
					fallbackText:  st.ColumnText(9),
					unreadMedia:   int(st.ColumnInt64(10)),
				}
				return nil
			}, args...)
		}
	}
	if len(articleIDs) > 0 && (kindFilter == "" || kindFilter == "article") {
		for s := 0; s < len(articleIDs); s += 80 {
			part := articleIDs[s:min(s+80, len(articleIDs))]
			phs := make([]string, len(part))
			args := make([]any, len(part))
			for i, id := range part {
				phs[i] = "?"
				args[i] = id
			}
			sqlStr := "SELECT article_id, COALESCE(url,''), COALESCE(author_id,''), COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), " +
				"COALESCE(title,''), COALESCE(published_at, collected_at, 'unknown'), COALESCE(published_ts,-4611686018427387904), " +
				"COALESCE(content_state,'complete'), ai_summary, COALESCE(NULLIF(text,''), raw_text, '') " +
				"FROM articles WHERE article_id IN (" + strings.Join(phs, ",") + ")"
			_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
				id := st.ColumnText(0)
				aid := st.ColumnText(2)
				if len(authorAllowed) > 0 && !authorAllowed[aid] {
					return nil
				}
				pts := st.ColumnInt64(6)
				if minTS > 0 && (pts == vectors.UnknownDate || pts < minTS) {
					return nil
				}
				cstate := st.ColumnText(7)
				if captureStatus != "" && cstate != captureStatus {
					return nil
				}
				var aiSumm any
				if !st.ColumnIsNull(8) {
					aiSumm = st.ColumnText(8)
				}
				out["article:"+id] = &hydratedSource{
					id:            id,
					canonicalID:   id,
					authorID:      aid,
					kind:          "article",
					url:           st.ColumnText(1),
					title:         st.ColumnText(4),
					dateISO:       st.ColumnText(5),
					dateTS:        pts,
					author:        st.ColumnText(3),
					captureStatus: cstate,
					aiSummary:     aiSumm,
					fallbackText:  st.ColumnText(9),
				}
				return nil
			}, args...)
		}
	}
	if len(ytSources) > 0 && (kindFilter == "" || kindFilter == "youtube") {
		for _, ys := range ytSources {
			parts := strings.Split(ys, ":")
			if len(parts) < 4 {
				continue
			}
			vid, lang, gen := parts[1], parts[2], 0
			if parts[3] == "True" || parts[3] == "true" || parts[3] == "1" {
				gen = 1
			}
			sqlStr := "SELECT COALESCE(v.url,''), COALESCE(NULLIF(y.name,''), y.handle, 'YouTube'), COALESCE(y.author_id,''), " +
				"COALESCE(v.title, t.title, ''), COALESCE(v.published_at, t.fetched_at, 'unknown'), " +
				"COALESCE(v.published_ts, t.fetched_ts, -4611686018427387904), COALESCE(t.content_state,'complete'), " +
				"COALESCE(t.text,'') FROM transcripts t LEFT JOIN videos v ON v.video_id=t.video_id " +
				"LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id " +
				"WHERE t.video_id=? AND t.language=? AND t.is_generated=? AND COALESCE(y.enabled,0)=1 LIMIT 1"
			_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
				aid := st.ColumnText(2)
				if len(authorAllowed) > 0 && !authorAllowed[aid] {
					return nil
				}
				pts := st.ColumnInt64(5)
				if minTS > 0 && (pts == vectors.UnknownDate || pts < minTS) {
					return nil
				}
				cstate := st.ColumnText(6)
				if captureStatus != "" && cstate != captureStatus {
					return nil
				}
				out[ys] = &hydratedSource{
					id:            vid,
					canonicalID:   vid,
					authorID:      aid,
					kind:          "youtube",
					url:           st.ColumnText(0),
					author:        st.ColumnText(1),
					title:         st.ColumnText(3),
					dateISO:       st.ColumnText(4),
					dateTS:        pts,
					captureStatus: cstate,
					language:      lang,
					isGenerated:   gen == 1,
					fallbackText:  st.ColumnText(7),
				}
				return nil
			}, vid, lang, gen)
		}
	}
	return out
}

func (e *Engine) bestChunkSnippet(source string, idx int32) string {
	var txt string
	_ = e.DB.Query("SELECT COALESCE(text,'') FROM chunk_meta WHERE source=? AND idx=? AND ai=0 LIMIT 1", func(st *sqlite.Stmt) error {
		txt = st.ColumnText(0)
		return nil
	}, source, int(idx))
	return txt
}

func (e *Engine) emptyQueryBrowse(p SearchParams, wantedKind, authorID string) (*SearchResult, error) {
	var ids []string
	if authorID != "" {
		ids = []string{authorID}
	}
	return e.emptyQueryBrowseMulti(p, wantedKind, ids)
}

func appendAuthorInClause(col string, authorIDs []string, args []any) (string, []any) {
	if len(authorIDs) == 0 {
		return "", args
	}
	if len(authorIDs) == 1 {
		return " AND " + col + "=?", append(args, authorIDs[0])
	}
	phs := make([]string, len(authorIDs))
	for i, id := range authorIDs {
		phs[i] = "?"
		args = append(args, id)
	}
	return " AND " + col + " IN (" + strings.Join(phs, ",") + ")", args
}

func (e *Engine) emptyQueryBrowseMulti(p SearchParams, wantedKind string, authorIDs []string) (*SearchResult, error) {
	// Empty-query browse (Library chips with no text): one newest-first page
	// per kind with TRUE totals (COUNT(*), not len(page)). The mixed-kind
	// browse fetches offset+limit newest per kind and merges by date; a
	// single-kind browse pages directly in SQL.
	type datedItem struct {
		obj map[string]any
		ts  int64
	}
	mixed := wantedKind == ""
	if p.HasMedia {
		// Media lives only on tweets: HasMedia browse is tweet-only.
		mixed = false
	}
	useMemSlice := mixed || !p.Exclude.Empty()
	fetchLimit := p.Limit
	if useMemSlice {
		fetchLimit = p.Offset + p.Limit
	}
	if !p.Exclude.Empty() {
		fetchLimit = p.Exclude.FetchLimit(p.Offset+p.Limit, 5000)
	}
	cutoff := int64(0)
	if p.Days > 0 {
		cutoff = time.Now().Unix() - int64(p.Days)*86400
	}
	var total int64
	var merged []datedItem

	if wantedKind == "" || wantedKind == "tweet" {
		where := "FROM tweets WHERE 1=1"
		var wargs []any
		if p.BookmarkedOnly {
			// Wave 92A: Bharat's explicit bookmark is authoritative - never hide ad/story bookmarks.
			where += " AND COALESCE(is_bookmarked,0)=1"
		} else if p.WatchlistOnly {
			where += " AND COALESCE(ai_class,'keep') != 'ad'"
			if len(authorIDs) == 0 {
				where += e.watchlistSQL("")
			}
		}
		if len(authorIDs) > 0 {
			clause, nextArgs := appendAuthorInClause("author_id", authorIDs, wargs)
			where += clause
			wargs = nextArgs
		}
		if p.Days > 0 {
			where += " AND posted_ts >= ?"
			wargs = append(wargs, cutoff)
		}
		if p.CaptureStatus != "" {
			where += " AND COALESCE(content_state,'complete')=?"
			wargs = append(wargs, p.CaptureStatus)
		}
		if p.HasMedia {
			where += " AND EXISTS (SELECT 1 FROM tweet_media tm WHERE tm.tweet_id=tweets.tweet_id AND COALESCE(tm.local_path,'')<>'')"
		}
		_ = e.DB.Query("SELECT COUNT(*) "+where, func(st *sqlite.Stmt) error { total += st.ColumnInt64(0); return nil }, wargs...)
		sqlStr := "SELECT tweet_id, COALESCE(url,''), COALESCE(author_id,''), COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), " +
			"COALESCE(posted_at,'unknown'), COALESCE(posted_ts,0), COALESCE(content_state,'complete'), COALESCE(NULLIF(clean_text,''), raw_text, ''), " +
			"ai_summary, ai_class, COALESCE(unread_media,0) " + where + " ORDER BY posted_ts DESC, tweet_id DESC LIMIT ?"
		args := append(append([]any{}, wargs...), fetchLimit)
		if !useMemSlice {
			sqlStr += " OFFSET ?"
			args = append(args, p.Offset)
		}
		_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
			tid := st.ColumnText(0)
			if p.Exclude != nil && p.Exclude.MatchesKindID("tweet", tid) {
				return nil
			}
			var aiS any
			if !st.ColumnIsNull(8) {
				aiS = st.ColumnText(8)
			}
			txt := clipRunes(st.ColumnText(7), 280)
			obj := map[string]any{
				"id":                tid,
				"canonical_id":      tid,
				"author_id":         nullableStr(st.ColumnText(2)),
				"kind":              "tweet",
				"url":               st.ColumnText(1),
				"date":              st.ColumnText(4),
				"author":            st.ColumnText(3),
				"capture_status":    st.ColumnText(6),
				"clean_text":        txt,
				"ai_summary":        aiS,
				"title":             "",
				"matched_spans":     []string{txt},
				"unread_media":      st.ColumnInt64(10),
				"coverage_warnings": []string{},
			}
			if !st.ColumnIsNull(9) {
				obj["ai_class"] = st.ColumnText(9)
			}
			merged = append(merged, datedItem{obj: obj, ts: st.ColumnInt64(5)})
			return nil
		}, args...)
	}

	if !p.HasMedia && !p.BookmarkedOnly && (wantedKind == "" || wantedKind == "article") {
		where := "FROM articles WHERE 1=1"
		var wargs []any
		if p.WatchlistOnly && len(authorIDs) == 0 {
			where += e.watchlistSQL("")
		}
		if len(authorIDs) > 0 {
			clause, nextArgs := appendAuthorInClause("author_id", authorIDs, wargs)
			where += clause
			wargs = nextArgs
		}
		if p.Days > 0 {
			where += " AND COALESCE(published_ts,0) >= ?"
			wargs = append(wargs, cutoff)
		}
		if p.CaptureStatus != "" {
			where += " AND COALESCE(content_state,'complete')=?"
			wargs = append(wargs, p.CaptureStatus)
		}
		_ = e.DB.Query("SELECT COUNT(*) "+where, func(st *sqlite.Stmt) error { total += st.ColumnInt64(0); return nil }, wargs...)
		sqlStr := "SELECT article_id, COALESCE(url,''), COALESCE(author_id,''), COALESCE(NULLIF(author_handle,''), author_name, 'unknown'), " +
			"COALESCE(title,''), COALESCE(NULLIF(published_at,''), collected_at, 'unknown'), COALESCE(published_ts,0), COALESCE(content_state,'complete'), " +
			"ai_summary, COALESCE(NULLIF(text,''), raw_text, ''), COALESCE(unread_media,0) " + where +
			" ORDER BY COALESCE(published_ts,0) DESC, article_id DESC LIMIT ?"
		args := append(append([]any{}, wargs...), fetchLimit)
		if !useMemSlice {
			sqlStr += " OFFSET ?"
			args = append(args, p.Offset)
		}
		_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
			aid := st.ColumnText(0)
			if p.Exclude != nil && p.Exclude.MatchesKindID("article", aid) {
				return nil
			}
			var aiS any
			if !st.ColumnIsNull(8) {
				aiS = st.ColumnText(8)
			}
			txt := clipRunes(st.ColumnText(9), 280)
			obj := map[string]any{
				"id":                aid,
				"canonical_id":      aid,
				"author_id":         nullableStr(st.ColumnText(2)),
				"kind":              "article",
				"url":               st.ColumnText(1),
				"date":              st.ColumnText(5),
				"author":            st.ColumnText(3),
				"capture_status":    st.ColumnText(7),
				"clean_text":        txt,
				"ai_summary":        aiS,
				"title":             st.ColumnText(4),
				"matched_spans":     []string{txt},
				"unread_media":      st.ColumnInt64(10),
				"coverage_warnings": []string{},
			}
			merged = append(merged, datedItem{obj: obj, ts: st.ColumnInt64(6)})
			return nil
		}, args...)
	}

	if !p.HasMedia && !p.BookmarkedOnly && (wantedKind == "" || wantedKind == "youtube") {
		where := "FROM videos v LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE COALESCE(y.enabled,0)=1"
		var wargs []any
		if len(authorIDs) > 0 {
			clause, nextArgs := appendAuthorInClause("y.author_id", authorIDs, wargs)
			where += clause
			wargs = nextArgs
		}
		if p.Days > 0 {
			where += " AND COALESCE(v.published_ts,0) >= ?"
			wargs = append(wargs, cutoff)
		}
		if p.CaptureStatus != "" {
			where += " AND EXISTS (SELECT 1 FROM transcripts t WHERE t.video_id=v.video_id AND COALESCE(t.content_state,'complete')=?)"
			wargs = append(wargs, p.CaptureStatus)
		}
		_ = e.DB.Query("SELECT COUNT(*) "+where, func(st *sqlite.Stmt) error { total += st.ColumnInt64(0); return nil }, wargs...)
		sqlStr := "SELECT v.video_id, COALESCE(v.url,''), COALESCE(y.author_id,''), " +
			"COALESCE(NULLIF(y.name,''), NULLIF(y.handle,''), 'YouTube'), COALESCE(v.title,''), " +
			"COALESCE(NULLIF(v.published_at,''), v.discovered_at, 'unknown'), COALESCE(v.published_ts,0) " + where +
			" ORDER BY COALESCE(v.published_ts,0) DESC, v.video_id DESC LIMIT ?"
		args := append(append([]any{}, wargs...), fetchLimit)
		if !useMemSlice {
			sqlStr += " OFFSET ?"
			args = append(args, p.Offset)
		}
		// Collect rows first; per-video track lookups run AFTER this query
		// completes (DB.Query holds a non-reentrant mutex — nesting deadlocks).
		type vidRow struct {
			vid, url, authorID, author, title, date string
			ts                                      int64
		}
		var vidRows []vidRow
		_ = e.DB.Query(sqlStr, func(st *sqlite.Stmt) error {
			vid := st.ColumnText(0)
			if p.Exclude != nil && p.Exclude.MatchesKindID("youtube", vid) {
				return nil
			}
			vidRows = append(vidRows, vidRow{
				vid: vid, url: st.ColumnText(1), authorID: st.ColumnText(2),
				author: st.ColumnText(3), title: st.ColumnText(4), date: st.ColumnText(5), ts: st.ColumnInt64(6),
			})
			return nil
		}, args...)
		// Batch-fetch preferred transcript track (en/manual first) for all vidRows in one query (eliminates N+1).
		type trackInfo struct {
			lang  string
			gen   bool
			state string
			text  string
		}
		tracksByVid := make(map[string]trackInfo, len(vidRows))
		for s := 0; s < len(vidRows); s += 80 {
			part := vidRows[s:min(s+80, len(vidRows))]
			phs := make([]string, len(part))
			targs := make([]any, len(part))
			for i, vr := range part {
				phs[i] = "?"
				targs[i] = vr.vid
			}
			_ = e.DB.Query("SELECT video_id, language, is_generated, COALESCE(content_state,'complete'), COALESCE(text,'') FROM transcripts "+
				"WHERE video_id IN ("+strings.Join(phs, ",")+") ORDER BY video_id, language='en' DESC, is_generated ASC",
				func(ts *sqlite.Stmt) error {
					vid := ts.ColumnText(0)
					if _, exists := tracksByVid[vid]; !exists {
						tracksByVid[vid] = trackInfo{
							lang:  ts.ColumnText(1),
							gen:   ts.ColumnInt64(2) != 0,
							state: ts.ColumnText(3),
							text:  ts.ColumnText(4),
						}
					}
					return nil
				}, targs...)
		}
		for _, vr := range vidRows {
			url := vr.url
			if url == "" {
				url = "https://www.youtube.com/watch?v=" + vr.vid
			}
			var lang any
			var gen any
			var trackText, trackState string
			if ti, ok := tracksByVid[vr.vid]; ok {
				lang = ti.lang
				gen = ti.gen
				trackState = ti.state
				trackText = ti.text
			}
			state := trackState
			if state == "" {
				state = "complete"
			}
			excerpt := clipRunes(trackText, 280)
			if excerpt == "" {
				excerpt = clipRunes(vr.title, 280)
			}
			obj := map[string]any{
				"id":                vr.vid,
				"canonical_id":      vr.vid,
				"author_id":         nullableStr(vr.authorID),
				"kind":              "youtube",
				"url":               url,
				"date":              vr.date,
				"author":            vr.author,
				"capture_status":    state,
				"clean_text":        excerpt,
				"ai_summary":        nil,
				"language":          lang,
				"is_generated":      gen,
				"title":             vr.title,
				"matched_spans":     []string{excerpt},
				"unread_media":      0,
				"coverage_warnings": []string{},
			}
			merged = append(merged, datedItem{obj: obj, ts: vr.ts})
		}
	}

	if !p.HasMedia && !p.BookmarkedOnly && (wantedKind == "" || wantedKind == "linkedin") && linkedInTableExists(e.DB, "linkedin_posts") {
		liWhere := "FROM linkedin_posts p JOIN linkedin_experts le ON LOWER(le.handle)=LOWER(p.author_handle) WHERE le.enabled = 1"
		var liArgs []any
		if strings.TrimSpace(p.Author) != "" {
			aNorm := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(p.Author), "@"))
			liWhere += " AND (LOWER(p.author_handle)=? OR LOWER(COALESCE(p.author_name,'')) LIKE ?)"
			liArgs = append(liArgs, aNorm, "%"+aNorm+"%")
		}
		if p.Days > 0 {
			cutISO := time.Unix(cutoff, 0).UTC().Format(time.RFC3339)
			liWhere += " AND COALESCE(NULLIF(p.posted_at,''), p.fetched_at, '') >= ?"
			liArgs = append(liArgs, cutISO)
		}
		_ = e.DB.Query("SELECT COUNT(*) "+liWhere, func(st *sqlite.Stmt) error { total += st.ColumnInt64(0); return nil }, liArgs...)
		liSQL := "SELECT p.post_id, COALESCE(p.post_url,''), p.author_handle, COALESCE(p.author_name,''), " +
			"COALESCE(NULLIF(p.posted_at,''), p.fetched_at, ''), p.text " + liWhere +
			" ORDER BY COALESCE(NULLIF(p.posted_at,''), p.fetched_at, '') DESC, p.post_id DESC LIMIT ?"
		liQArgs := append(append([]any{}, liArgs...), fetchLimit)
		if !useMemSlice {
			liSQL += " OFFSET ?"
			liQArgs = append(liQArgs, p.Offset)
		}
		_ = e.DB.Query(liSQL, func(st *sqlite.Stmt) error {
			pid := st.ColumnText(0)
			if p.Exclude != nil && p.Exclude.MatchesKindID("linkedin", pid) {
				return nil
			}
			dtStr := st.ColumnText(4)
			var ts int64
			if tm, perr := time.Parse(time.RFC3339, dtStr); perr == nil {
				ts = tm.Unix()
			} else if len(dtStr) >= 10 {
				if tm2, perr2 := time.Parse("2006-01-02", dtStr[:10]); perr2 == nil {
					ts = tm2.Unix()
				}
			}
			auth := st.ColumnText(2)
			if strings.TrimSpace(st.ColumnText(3)) != "" {
				auth = st.ColumnText(3) + " (@" + st.ColumnText(2) + ")"
			}
			txt := clipRunes(st.ColumnText(5), 280)
			obj := map[string]any{
				"id":                pid,
				"canonical_id":      pid,
				"kind":              "linkedin",
				"url":               st.ColumnText(1),
				"date":              dtStr,
				"author":            auth,
				"capture_status":    "complete",
				"clean_text":        txt,
				"ai_summary":        nil,
				"title":             "",
				"matched_spans":     []string{txt},
				"coverage_warnings": []string{},
			}
			merged = append(merged, datedItem{obj: obj, ts: ts})
			return nil
		}, liQArgs...)
	}

	if mixed {
		sort.SliceStable(merged, func(i, j int) bool {
			if merged[i].ts != merged[j].ts {
				return merged[i].ts > merged[j].ts
			}
			return fmt.Sprint(merged[i].obj["id"]) > fmt.Sprint(merged[j].obj["id"])
		})
	}
	items := make([]map[string]any, 0, p.Limit)
	if useMemSlice {
		if p.Offset < len(merged) {
			end := min(p.Offset+p.Limit, len(merged))
			for _, di := range merged[p.Offset:end] {
				items = append(items, di.obj)
			}
		}
	} else {
		for _, di := range merged {
			items = append(items, di.obj)
		}
	}
	return &SearchResult{Items: items, Total: int(total), Limit: p.Limit, Offset: p.Offset, Query: ""}, nil
}

func (e *Engine) scoreExtraVecs(q []float32, flt vectors.Filter, cb func(source string, sim float64)) {
	if e.DB == nil {
		return
	}
	var vbuf [embed.Dim]float32
	vslice := vbuf[:]
	_ = e.DB.Query(
		"SELECT source, kind, COALESCE(author_id,''), COALESCE(date_ts, -4611686018427387904), vec FROM extra_vecs",
		func(st *sqlite.Stmt) error {
			src := st.ColumnText(0)
			k := st.ColumnText(1)
			aid := st.ColumnText(2)
			dts := st.ColumnInt64(3)
			if len(flt.AuthorIDs) > 0 {
				matched := false
				for _, allowed := range flt.AuthorIDs {
					if aid == allowed {
						matched = true
						break
					}
				}
				if !matched {
					return nil
				}
			} else if flt.HasAuthor {
				if e.IVF != nil && flt.AuthorIdx < uint16(len(e.IVF.Meta.Authors)) && e.IVF.Meta.Authors[flt.AuthorIdx] != aid {
					return nil
				}
			}
			if flt.MinDateTS > vectors.UnknownDate && (dts == vectors.UnknownDate || dts < flt.MinDateTS) {
				return nil
			}
			if flt.KindMask != 0 {
				var code uint8 = vectors.KindTweet
				if k == "article" {
					code = vectors.KindArticle
				} else if k == "youtube" {
					code = vectors.KindYouTube
				}
				if (flt.KindMask & (1 << code)) == 0 {
					return nil
				}
			}
			if !embed.DecodeVecInto(st.ColumnBlobCopy(4), vslice) {
				return nil
			}
			cos := vectors.Cosine(q, vslice)
			if cos >= flt.MinFloor {
				cb(src, cos)
			}
			return nil
		},
	)
}

func clipWords(text string, limit int) string {
	flat := strings.Join(strings.Fields(text), " ")
	runes := []rune(flat)
	if len(runes) <= limit {
		return flat
	}
	head := string(runes[:limit])
	if idx := strings.LastIndex(head, " "); idx > 0 {
		head = head[:idx]
	} else if fields := strings.Fields(flat); len(fields) > 0 {
		head = fields[0]
	}
	return strings.TrimRight(head, " ,;:-") + "..."
}

func clipRunes(text string, n int) string {
	r := []rune(text)
	if len(r) <= n {
		return text
	}
	return string(r[:n])
}

func nullableStr(s string) any {
	if s == "" {
		return nil
	}
	return s
}

func estTokens(s string) int {
	return int(float64(len(s))/CharsPerToken) + 1
}

func formatDay(ts int64) string {
	if ts == vectors.UnknownDate || ts <= 0 {
		return "unknown date"
	}
	return time.Unix(ts, 0).UTC().Format("2006-01-02")
}

func formatDateStr(iso string) string {
	if iso == "" {
		return "unknown date"
	}
	if len(iso) >= 10 {
		return iso[:10]
	}
	return iso
}

func formatMMSS(ms int64) string {
	s := max(int64(0), ms/1000)
	if s >= 3600 {
		return fmt.Sprintf("%d:%02d:%02d", s/3600, (s%3600)/60, s%60)
	}
	return fmt.Sprintf("%d:%02d", s/60, s%60)
}

func formatLink(url string, ms int64) string {
	if ms < 0 || url == "" {
		return url
	}
	sep := "?"
	if strings.Contains(url, "?") {
		sep = "&"
	}
	return fmt.Sprintf("%s%st=%ds", url, sep, ms/1000)
}

func decompressZlib(b []byte) string {
	if len(b) == 0 {
		return ""
	}
	r, err := zlib.NewReader(strings.NewReader(string(b)))
	if err != nil {
		return string(b)
	}
	defer r.Close()
	out, err := io.ReadAll(r)
	if err != nil {
		return string(b)
	}
	return string(out)
}

func sha1Hex8(text string) string {
	return embed.SHA1Hex8([]byte(text))
}

func parseInt64Default(s string, def int64) int64 {
	if s == "" {
		return def
	}
	v, err := strconv.ParseInt(s, 10, 64)
	if err != nil {
		return def
	}
	return v
}

func ensureBinary(b bool) string {
	if b {
		return "True"
	}
	return "False"
}
