package search

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"sync/atomic"

	"tweet-intelligence/internal/sqlite"
)

const MaxExcludeLedgerBytes = 5 * 1024 * 1024 // 5 MiB read-only safety cap
const genericLedgerWarning = "exclude_ledger_path unreadable or invalid"

var (
	excludeLedgerRefRe = regexp.MustCompile(`(?i)\b(?:tweet|thread|article|youtube|linkedin):[A-Za-z0-9_:@.#-]+`)
	excludeDigitsRe    = regexp.MustCompile(`^\d{10,22}$`)
	winReservedDevRe   = regexp.MustCompile(`(?i)^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)`)
)

// ExcludeSet holds normalized archive refs to exclude BEFORE ranking/pagination caps.
// Safe to call methods on a nil receiver (no-op, 100% backward compatible).
type ExcludeSet struct {
	Exact         map[string]struct{} // normalized lowercase exact keys (or case-preserved YT keys)
	XNumericIDs   map[string]struct{} // numeric X IDs (cross-kind: tweet/thread/article + expanded thread members)
	XNonNumeric   map[string]struct{} // non-numeric article/X IDs (e.g. art_1789782865367_06zmx), lowercased
	ThreadIDs     map[string]struct{} // thread root/IDs for thread-member matching
	YTVideos      map[string]struct{} // case-preserved 11-char YT video IDs (whole-video exclusion)
	YTBoxes       map[string]struct{} // "<case-preserved-vid>@box:<lowercased-bN>" (box-only exclusion)
	YTChunks      map[string]struct{} // "<case-preserved-vid>#<idx>" (chunk-only exclusion)
	LinkedInIDs   map[string]struct{} // normalized lowercase post id / urn / activity tail
	InlineCount   int
	LedgerCount   int
	UniqueCount   int
	LedgerPath    string
	LedgerWarning string
	Warnings      []string
	threadsDone   bool
	hits          int64 // atomic count of matched/excluded items during this request
	// Internal map aliases (same underlying maps) used by package-internal clone helpers
	xIDs       map[string]struct{}
	articleIDs map[string]struct{}
	ytVideos   map[string]struct{}
	ytBoxes    map[string]struct{}
	ytChunks   map[string]struct{}
	liIDs      map[string]struct{}
	rawExact   map[string]struct{}
}

// NewExcludeSet builds an ExcludeSet from inline exclude_refs and/or a read-only
// markdown/text ledger file at ledgerPath. Never fails fatally on missing/invalid paths.
func NewExcludeSet(refs []string, ledgerPaths ...string) *ExcludeSet {
	ledgerPath := ""
	if len(ledgerPaths) > 0 {
		ledgerPath = strings.TrimSpace(ledgerPaths[0])
	}
	if len(refs) == 0 && ledgerPath == "" {
		return nil
	}
	ex := &ExcludeSet{
		Exact:       make(map[string]struct{}, len(refs)+16),
		XNumericIDs: make(map[string]struct{}, len(refs)+16),
		XNonNumeric: make(map[string]struct{}, 8),
		ThreadIDs:   make(map[string]struct{}, 16),
		YTVideos:    make(map[string]struct{}, 16),
		YTBoxes:     make(map[string]struct{}, 16),
		YTChunks:    make(map[string]struct{}, 16),
		LinkedInIDs: make(map[string]struct{}, 16),
		LedgerPath:  ledgerPath,
	}
	ex.xIDs = ex.XNumericIDs
	ex.articleIDs = ex.XNonNumeric
	ex.ytVideos = ex.YTVideos
	ex.ytBoxes = ex.YTBoxes
	ex.ytChunks = ex.YTChunks
	ex.liIDs = ex.LinkedInIDs
	ex.rawExact = ex.Exact

	for _, r := range refs {
		if ex.Add(r) {
			ex.InlineCount++
		}
	}

	if ledgerPath != "" {
		extracted, warn := readLedgerRefs(ledgerPath)
		ex.LedgerWarning = warn
		if warn != "" {
			ex.Warnings = append(ex.Warnings, warn)
		}
		for _, r := range extracted {
			if ex.Add(r) {
				ex.LedgerCount++
			}
		}
	}

	if ex.UniqueCount == 0 && ex.LedgerWarning == "" {
		return nil
	}
	return ex
}

// Add parses and inserts one ref string into the ExcludeSet.
// Returns true if the token was a valid non-empty archive ref.
func (ex *ExcludeSet) Add(raw string) bool {
	if ex == nil {
		return false
	}
	s := cleanRefToken(raw)
	if s == "" {
		return false
	}

	// Bare numeric X ID
	if excludeDigitsRe.MatchString(s) {
		ex.insertExact("tweet:" + s)
		ex.XNumericIDs[s] = struct{}{}
		ex.ThreadIDs[s] = struct{}{}
		return true
	}

	colon := strings.IndexByte(s, ':')
	if colon <= 0 || colon == len(s)-1 {
		return false
	}
	prefix := strings.ToLower(s[:colon])
	restRaw := strings.TrimSpace(s[colon+1:])
	if restRaw == "" {
		return false
	}

	switch prefix {
	case "tweet", "thread", "article":
		// Strip any trailing chunk/timestamp anchor (#2@4ab0f391) — tweets/articles are whole-source units
		id := restRaw
		if idx := strings.IndexAny(id, "#@/?"); idx >= 0 {
			id = id[:idx]
		}
		id = strings.TrimRight(id, ".,;:!?-_")
		if id == "" {
			return false
		}
		idLow := strings.ToLower(id)
		ex.insertExact(prefix + ":" + idLow)
		if excludeDigitsRe.MatchString(idLow) {
			ex.XNumericIDs[idLow] = struct{}{}
			ex.ThreadIDs[idLow] = struct{}{}
		} else {
			ex.XNonNumeric[idLow] = struct{}{}
		}
		return true

	case "youtube":
		// Preserve exact case on base64url <video_id>, lowercase :lang:gen and @box:bN
		vid, boxID, chunkIdx := parseYouTubeRefParts(restRaw)
		if vid == "" {
			return false
		}
		if boxID != "" {
			key := vid + "@box:" + boxID
			if _, ok := ex.YTBoxes[key]; !ok {
				ex.YTBoxes[key] = struct{}{}
				ex.UniqueCount++
			}
			ex.Exact["youtube:"+key] = struct{}{}
			return true
		}
		if chunkIdx != "" {
			key := vid + "#" + chunkIdx
			if _, ok := ex.YTChunks[key]; !ok {
				ex.YTChunks[key] = struct{}{}
				ex.UniqueCount++
			}
			ex.Exact["youtube:"+key] = struct{}{}
			return true
		}
		if _, ok := ex.YTVideos[vid]; !ok {
			ex.YTVideos[vid] = struct{}{}
			ex.UniqueCount++
		}
		ex.Exact["youtube:"+vid] = struct{}{}
		return true

	case "linkedin":
		id := strings.ToLower(restRaw)
		if idx := strings.IndexAny(id, "#@?"); idx >= 0 {
			id = id[:idx]
		}
		id = strings.TrimRight(id, ".,;:!?-_")
		if id == "" {
			return false
		}
		if _, ok := ex.LinkedInIDs[id]; !ok {
			ex.LinkedInIDs[id] = struct{}{}
			ex.UniqueCount++
		}
		ex.Exact["linkedin:"+id] = struct{}{}
		if strings.HasPrefix(id, "urn:li:") {
			if lastColon := strings.LastIndexByte(id, ':'); lastColon > 0 && lastColon < len(id)-1 {
				tail := id[lastColon+1:]
				if excludeDigitsRe.MatchString(tail) {
					ex.LinkedInIDs[tail] = struct{}{}
				}
			}
		}
		return true

	default:
		return false
	}
}

func isUnsafeLedgerPath(p string) bool {
	if p == "" || strings.ContainsRune(p, '\x00') {
		return true
	}
	// Block UNC / SMB / Windows device namespace paths (\\server\share, \\.\pipe\..., //server/...)
	if strings.HasPrefix(p, `\\`) || strings.HasPrefix(p, `//`) {
		return true
	}
	// Check every path segment for Windows reserved device names (CON, NUL, PRN, AUX, COM1-9, LPT1-9)
	normalized := strings.ReplaceAll(p, `\`, `/`)
	for _, seg := range strings.Split(normalized, "/") {
		seg = strings.TrimSpace(seg)
		if seg == "" {
			continue
		}
		if winReservedDevRe.MatchString(seg) {
			return true
		}
	}
	return false
}

func readLedgerRefs(path string) ([]string, string) {
	if isUnsafeLedgerPath(path) {
		return nil, genericLedgerWarning
	}
	resolved := path
	if sym, err := filepath.EvalSymlinks(path); err == nil {
		resolved = sym
	}
	if isUnsafeLedgerPath(resolved) {
		return nil, genericLedgerWarning
	}

	info, err := os.Stat(resolved)
	if err != nil || info.IsDir() || !info.Mode().IsRegular() {
		return nil, genericLedgerWarning
	}
	if info.Size() == 0 {
		return nil, ""
	}
	if info.Size() > MaxExcludeLedgerBytes {
		return nil, genericLedgerWarning
	}

	f, err := os.OpenFile(resolved, os.O_RDONLY, 0)
	if err != nil {
		return nil, genericLedgerWarning
	}
	defer f.Close()

	data, err := io.ReadAll(io.LimitReader(f, MaxExcludeLedgerBytes+1))
	if err != nil || len(data) > MaxExcludeLedgerBytes {
		return nil, genericLedgerWarning
	}
	// Reject binary files (e.g., SQLite DBs / executables) via NUL-byte sniff in first 512 bytes
	sniffLen := len(data)
	if sniffLen > 512 {
		sniffLen = 512
	}
	if bytes.IndexByte(data[:sniffLen], 0) >= 0 {
		return nil, genericLedgerWarning
	}
	matches := excludeLedgerRefRe.FindAllString(string(data), -1)
	return matches, ""
}

func cleanRefToken(raw string) string {
	s := strings.TrimSpace(raw)
	s = strings.Trim(s, "`\"'<>[](){}|,;")
	// Cut at double-dash prose markers (e.g. "tweet:123--note")
	if idx := strings.Index(s, "--"); idx > 0 {
		s = s[:idx]
	}
	s = strings.TrimRight(s, ".,;:!?)]}|`\"'@#")
	return strings.TrimSpace(s)
}

func (ex *ExcludeSet) insertExact(key string) {
	if _, ok := ex.Exact[key]; !ok {
		ex.Exact[key] = struct{}{}
		ex.UniqueCount++
	}
}

// parseYouTubeRefParts parses the part after "youtube:" (preserving case on <video_id>):
// - "<vid>" or "<vid>:en:False" -> (vid, "", "")
// - "<vid>@box:b5" or "<vid>:en:False@box:b5" -> (vid, "b5", "")
// - "<vid>#12" or "<vid>:en:True#4@62700" -> (vid, "", "4")
func parseYouTubeRefParts(rest string) (vid, boxID, chunkIdx string) {
	base := rest
	low := strings.ToLower(base)
	if at := strings.Index(low, "@box:"); at >= 0 {
		boxID = strings.TrimSpace(low[at+5:])
		if cut := strings.IndexAny(boxID, "#@:?."); cut >= 0 {
			boxID = boxID[:cut]
		}
		boxID = strings.TrimRight(boxID, "-_")
		base = base[:at]
	} else if hash := strings.IndexByte(base, '#'); hash >= 0 {
		chunkIdx = strings.TrimSpace(low[hash+1:])
		if cut := strings.IndexAny(chunkIdx, "@:?."); cut >= 0 {
			chunkIdx = chunkIdx[:cut]
		}
		chunkIdx = strings.TrimRight(chunkIdx, "-_")
		base = base[:hash]
	}
	if colon := strings.IndexByte(base, ':'); colon >= 0 {
		vid = strings.TrimSpace(base[:colon])
	} else {
		vid = strings.TrimSpace(base)
	}
	vid = strings.TrimRight(vid, ".,;:!?")
	return vid, boxID, chunkIdx
}

// ExpandThreads resolves any excluded X/thread IDs against the SQLite threads & tweets tables
// (batched in chunks of 200 to stay far below SQLite's variable limit) so excluding
// `thread:<root_id>` also excludes all non-root member `tweet_id`s across every tool.
func (ex *ExcludeSet) ExpandThreads(db *sqlite.DB) {
	if ex == nil || db == nil || ex.threadsDone || len(ex.XNumericIDs) == 0 {
		return
	}
	ex.threadsDone = true

	ids := make([]string, 0, len(ex.XNumericIDs))
	for id := range ex.XNumericIDs {
		ids = append(ids, id)
	}

	const batchSize = 200
	foundThreads := make(map[string]struct{})
	for i := 0; i < len(ids); i += batchSize {
		end := i + batchSize
		if end > len(ids) {
			end = len(ids)
		}
		chunk := ids[i:end]
		ph := make([]string, len(chunk))
		args := make([]any, 0, len(chunk)*2)
		for j, id := range chunk {
			ph[j] = "?"
			args = append(args, id)
		}
		for _, id := range chunk {
			args = append(args, id)
		}
		inClause := strings.Join(ph, ",")
		q := "SELECT thread_id, root_tweet_id, COALESCE(members,'') FROM threads WHERE thread_id IN (" + inClause + ") OR root_tweet_id IN (" + inClause + ")"
		_ = db.Query(q, func(st *sqlite.Stmt) error {
			tid := strings.TrimSpace(st.ColumnText(0))
			rid := strings.TrimSpace(st.ColumnText(1))
			memJSON := strings.TrimSpace(st.ColumnText(2))
			if tid != "" {
				foundThreads[tid] = struct{}{}
				ex.ThreadIDs[tid] = struct{}{}
				ex.XNumericIDs[tid] = struct{}{}
			}
			if rid != "" {
				ex.ThreadIDs[rid] = struct{}{}
				ex.XNumericIDs[rid] = struct{}{}
			}
			if memJSON != "" {
				var strMembers []string
				if json.Unmarshal([]byte(memJSON), &strMembers) == nil {
					for _, m := range strMembers {
						if m = strings.TrimSpace(m); m != "" {
							ex.XNumericIDs[m] = struct{}{}
						}
					}
				} else {
					var objMembers []struct {
						TweetID string `json:"tweet_id"`
					}
					if json.Unmarshal([]byte(memJSON), &objMembers) == nil {
						for _, om := range objMembers {
							if m := strings.TrimSpace(om.TweetID); m != "" {
								ex.XNumericIDs[m] = struct{}{}
							}
						}
					}
				}
			}
			return nil
		}, args...)
	}

	// Also fetch any tweets whose thread_id is in foundThreads (handles cases where members JSON is partial)
	if len(foundThreads) > 0 {
		tids := make([]string, 0, len(foundThreads))
		for tid := range foundThreads {
			tids = append(tids, tid)
		}
		for i := 0; i < len(tids); i += batchSize {
			end := i + batchSize
			if end > len(tids) {
				end = len(tids)
			}
			chunk := tids[i:end]
			ph := make([]string, len(chunk))
			args := make([]any, len(chunk))
			for j, tid := range chunk {
				ph[j] = "?"
				args[j] = tid
			}
			q := "SELECT tweet_id FROM tweets WHERE thread_id IN (" + strings.Join(ph, ",") + ")"
			_ = db.Query(q, func(st *sqlite.Stmt) error {
				if twid := strings.TrimSpace(st.ColumnText(0)); twid != "" {
					ex.XNumericIDs[twid] = struct{}{}
				}
				return nil
			}, args...)
		}
	}
}

// NewExcludeSetFromInputs is an alias for NewExcludeSet used by MCP handlers.
func NewExcludeSetFromInputs(refs []string, ledgerPath string) *ExcludeSet {
	return NewExcludeSet(refs, ledgerPath)
}

// Active returns true if at least one normalized exclusion ref is loaded.
func (ex *ExcludeSet) Active() bool {
	if ex == nil {
		return false
	}
	return ex.UniqueCount > 0 || len(ex.Exact) > 0 || len(ex.XNumericIDs) > 0 || len(ex.XNonNumeric) > 0 || len(ex.ThreadIDs) > 0 || len(ex.YTVideos) > 0 || len(ex.YTBoxes) > 0 || len(ex.YTChunks) > 0 || len(ex.LinkedInIDs) > 0
}

// Empty returns true when ex is nil or holds zero normalized exclusion refs.
func (ex *ExcludeSet) Empty() bool {
	return !ex.Active()
}

// MatchesRef returns true if an archive ref string is excluded.
func (ex *ExcludeSet) MatchesRef(ref string) bool {
	return ex.Match(ref)
}

// MatchesSource returns true if a chunk source string is excluded.
func (ex *ExcludeSet) MatchesSource(source string) bool {
	return ex.Match(source)
}

// MatchesKindID checks whether a typed archive item (tweet, thread, article, youtube, linkedin) is excluded.
func (ex *ExcludeSet) MatchesKindID(kind, id string) bool {
	if !ex.Active() || id == "" {
		return false
	}
	switch strings.ToLower(strings.TrimSpace(kind)) {
	case "tweet", "article":
		return ex.MatchXID(id)
	case "thread":
		return ex.MatchThread(id)
	case "youtube":
		return ex.MatchYouTubeVideo(id)
	case "linkedin":
		return ex.MatchLinkedIn(id)
	default:
		return ex.Match(kind + ":" + id)
	}
}

// HasWarning returns true if exclude_ledger_path produced a non-fatal warning.
func (ex *ExcludeSet) HasWarning() bool {
	return ex != nil && ex.LedgerWarning != ""
}

// HitCount returns the number of matched/excluded items recorded against this ExcludeSet.
func (ex *ExcludeSet) HitCount() int {
	if ex == nil {
		return 0
	}
	return int(atomic.LoadInt64(&ex.hits))
}

func (ex *ExcludeSet) recordHit(matched bool) bool {
	if matched && ex != nil {
		atomic.AddInt64(&ex.hits, 1)
	}
	return matched
}

// Clone returns a deep copy preserving all lookup maps and metadata fields.
func (ex *ExcludeSet) Clone() *ExcludeSet {
	if ex == nil {
		return nil
	}
	dupMap := func(m map[string]struct{}) map[string]struct{} {
		out := make(map[string]struct{}, len(m))
		for k := range m {
			out[k] = struct{}{}
		}
		return out
	}
	c := &ExcludeSet{
		Exact:         dupMap(ex.Exact),
		XNumericIDs:   dupMap(ex.XNumericIDs),
		XNonNumeric:   dupMap(ex.XNonNumeric),
		ThreadIDs:     dupMap(ex.ThreadIDs),
		YTVideos:      dupMap(ex.YTVideos),
		YTBoxes:       dupMap(ex.YTBoxes),
		YTChunks:      dupMap(ex.YTChunks),
		LinkedInIDs:   dupMap(ex.LinkedInIDs),
		InlineCount:   ex.InlineCount,
		LedgerCount:   ex.LedgerCount,
		UniqueCount:   ex.UniqueCount,
		LedgerPath:    ex.LedgerPath,
		LedgerWarning: ex.LedgerWarning,
		Warnings:      append([]string(nil), ex.Warnings...),
		threadsDone:   ex.threadsDone,
		hits:          atomic.LoadInt64(&ex.hits),
	}
	c.xIDs = c.XNumericIDs
	c.articleIDs = c.XNonNumeric
	c.ytVideos = c.YTVideos
	c.ytBoxes = c.YTBoxes
	c.ytChunks = c.YTChunks
	c.liIDs = c.LinkedInIDs
	c.rawExact = c.Exact
	return c
}

// Len returns the number of unique normalized exclusion entries.
func (ex *ExcludeSet) Len() int {
	if ex == nil {
		return 0
	}
	return ex.UniqueCount
}

// Match returns true if the given archive ref or chunk source string is excluded.
func (ex *ExcludeSet) Match(ref string) bool {
	if !ex.Active() || ref == "" {
		return false
	}
	s := cleanRefToken(ref)
	if s == "" {
		return false
	}
	if excludeDigitsRe.MatchString(s) {
		_, ok := ex.XNumericIDs[s]
		return ex.recordHit(ok)
	}
	colon := strings.IndexByte(s, ':')
	if colon <= 0 || colon == len(s)-1 {
		return false
	}
	prefix := strings.ToLower(s[:colon])
	restRaw := s[colon+1:]

	switch prefix {
	case "tweet", "thread", "article":
		id := restRaw
		if idx := strings.IndexAny(id, "#@/?"); idx >= 0 {
			id = id[:idx]
		}
		idLow := strings.ToLower(strings.TrimRight(id, ".,;:!?-_"))
		if _, ok := ex.Exact[prefix+":"+idLow]; ok {
			return ex.recordHit(true)
		}
		if _, ok := ex.XNumericIDs[idLow]; ok {
			return ex.recordHit(true)
		}
		if _, ok := ex.XNonNumeric[idLow]; ok {
			return ex.recordHit(true)
		}
		if _, ok := ex.ThreadIDs[idLow]; ok {
			return ex.recordHit(true)
		}
		return false

	case "youtube":
		vid, boxID, chunkIdx := parseYouTubeRefParts(restRaw)
		if vid == "" {
			return false
		}
		if _, ok := ex.YTVideos[vid]; ok {
			return ex.recordHit(true)
		}
		if boxID != "" {
			if _, ok := ex.YTBoxes[vid+"@box:"+boxID]; ok {
				return ex.recordHit(true)
			}
		}
		if chunkIdx != "" {
			if _, ok := ex.YTChunks[vid+"#"+chunkIdx]; ok {
				return ex.recordHit(true)
			}
		}
		return false

	case "linkedin":
		id := strings.ToLower(restRaw)
		if idx := strings.IndexAny(id, "#@?"); idx >= 0 {
			id = id[:idx]
		}
		id = strings.TrimRight(id, ".,;:!?-_")
		if _, ok := ex.LinkedInIDs[id]; ok {
			return ex.recordHit(true)
		}
		if strings.HasPrefix(id, "urn:li:") {
			if lastColon := strings.LastIndexByte(id, ':'); lastColon > 0 && lastColon < len(id)-1 {
				if _, ok := ex.LinkedInIDs[id[lastColon+1:]]; ok {
					return ex.recordHit(true)
				}
			}
		}
		return false

	default:
		return false
	}
}

// MatchXID checks an X numeric/canonical ID (and optional threadID) directly.
func (ex *ExcludeSet) MatchXID(id string) bool {
	if !ex.Active() || id == "" {
		return false
	}
	low := strings.ToLower(strings.TrimSpace(id))
	if _, ok := ex.XNumericIDs[low]; ok {
		return ex.recordHit(true)
	}
	if _, ok := ex.XNonNumeric[low]; ok {
		return ex.recordHit(true)
	}
	if _, ok := ex.ThreadIDs[low]; ok {
		return ex.recordHit(true)
	}
	if _, ok := ex.Exact["tweet:"+low]; ok {
		return ex.recordHit(true)
	}
	if _, ok := ex.Exact["thread:"+low]; ok {
		return ex.recordHit(true)
	}
	if _, ok := ex.Exact["article:"+low]; ok {
		return ex.recordHit(true)
	}
	return false
}

// MatchThread checks whether a thread_id is excluded.
func (ex *ExcludeSet) MatchThread(threadID string) bool {
	if !ex.Active() || threadID == "" {
		return false
	}
	low := strings.ToLower(strings.TrimSpace(threadID))
	if _, ok := ex.ThreadIDs[low]; ok {
		return ex.recordHit(true)
	}
	_, ok := ex.XNumericIDs[low]
	return ex.recordHit(ok)
}

// MatchLinkedIn checks a LinkedIn post ID directly.
func (ex *ExcludeSet) MatchLinkedIn(id string) bool {
	if !ex.Active() || id == "" {
		return false
	}
	return ex.Match("linkedin:" + id)
}

// MatchYouTubeVideo checks whether an entire YouTube video is excluded (case-preserved).
func (ex *ExcludeSet) MatchYouTubeVideo(vid string) bool {
	if !ex.Active() || vid == "" {
		return false
	}
	_, ok := ex.YTVideos[strings.TrimSpace(vid)]
	return ex.recordHit(ok)
}

// MatchYouTubeBox checks whether a YouTube video or specific topic box is excluded.
func (ex *ExcludeSet) MatchYouTubeBox(vid, boxID string) bool {
	if !ex.Active() || vid == "" {
		return false
	}
	v := strings.TrimSpace(vid)
	if _, ok := ex.YTVideos[v]; ok {
		return ex.recordHit(true)
	}
	if boxID != "" {
		_, ok := ex.YTBoxes[v+"@box:"+strings.ToLower(strings.TrimSpace(boxID))]
		return ex.recordHit(ok)
	}
	return false
}

// FetchLimit expands a SQL LIMIT so pre-truncation Go filtering can backfill
// the full requested count without hitting SQLite's variable-number limit.
func (ex *ExcludeSet) FetchLimit(want, capMax int) int {
	if !ex.Active() {
		return want
	}
	count := ex.UniqueCount
	if m := len(ex.Exact); m > count {
		count = m
	}
	if m := len(ex.XNumericIDs); m > count {
		count = m
	}
	n := want + count + 24
	if capMax > 0 && n > capMax {
		n = capMax
	}
	if n < want {
		return want
	}
	return n
}

// TelemetryLine returns a compact, zero-bloat telemetry summary line when active or warning.
func (ex *ExcludeSet) TelemetryLine(excludedHits int) string {
	if ex == nil || (!ex.Active() && ex.LedgerWarning == "") {
		return ""
	}
	var parts []string
	if ex.Active() {
		if ex.LedgerCount > 0 && ex.InlineCount > 0 {
			parts = append(parts, fmt.Sprintf("exclude_refs: %d unique (%d ledger + %d inline, excluded %d known hits)", ex.UniqueCount, ex.LedgerCount, ex.InlineCount, excludedHits))
		} else if ex.LedgerCount > 0 {
			parts = append(parts, fmt.Sprintf("exclude_refs: %d unique from ledger (excluded %d known hits)", ex.UniqueCount, excludedHits))
		} else {
			parts = append(parts, fmt.Sprintf("exclude_refs: %d unique (excluded %d known hits)", ex.UniqueCount, excludedHits))
		}
	}
	if ex.LedgerWarning != "" {
		parts = append(parts, fmt.Sprintf("exclude_ledger_warning: %s", ex.LedgerWarning))
	}
	return "[" + strings.Join(parts, " | ") + "]"
}
