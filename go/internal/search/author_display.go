package search

import (
	"strconv"
	"strings"

	"tweet-intelligence/internal/sqlite"
)

// Display-only cross-platform author hints (OF-185 stage 1, ported from
// backend/tweet_intelligence/author_display.py). STRICTLY PRESENTATIONAL:
// never filters, merges, resolves or changes any retrieval result. Curated
// identity set only; never fuzzy name matching. Harsh/Harshbir deliberately
// absent; the two Christians (Plascencia vs Bonnier) stay separate rows.

var curatedXToYT = map[string][2]string{
	"mitchellkeller_": {"mitchellkeller_", "Mitchell Keller"},
	"coldemailchris":  {"coldemailchris", "Christian Plascencia"},
	"cbwritescopy":    {"cbwritescopy", "Christian Bonnier"},
	"nickabraham12":   {"nickabraham12", "Nick Abraham"},
	"deanfiacco":      {"dean_fiacco", "Dean Fiacco"},
	"enowoslawski":    {"ericnowoslawski", "Eric Nowoslawski"},
	"tayloraharen":    {"tayloraharen", "Taylor Haren"},
	"tharrowofapollo": {"tayloraharen", "Taylor Haren"},
	"codyschneider":   {"codyschneiderx", "Cody Schneider"},
}

var curatedYTToX = func() map[string][2]string {
	m := make(map[string][2]string, len(curatedXToYT))
	for x, v := range curatedXToYT {
		m[v[0]] = [2]string{x, v[1]}
	}
	// Wave 72 Area E P2: Canonical X handle for Taylor Haren is @tayloraharen (not legacy @tharrowofapollo).
	m["tayloraharen"] = [2]string{"tayloraharen", "Taylor Haren"}
	return m
}()

func normAuthorHandle(s string) string {
	s = strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(s), "@"))
	if strings.HasPrefix(strings.ToLower(s), "x:") {
		s = s[2:]
	}
	return strings.ToLower(strings.TrimSpace(s))
}

// CrossPlatformNote returns a short curated alias note for one author row, or
// "" for any handle outside the curated 8. onYouTube=false: row is an X
// author, look up its YouTube alias; true: YouTube channel, look up X alias.
// CuratedYTForX returns the curated YouTube handle and display name for an X handle.
func CuratedYTForX(xHandle string) (string, string, bool) {
	hit, ok := curatedXToYT[normAuthorHandle(xHandle)]
	if !ok {
		return "", "", false
	}
	return hit[0], hit[1], true
}

// CuratedXForYT returns the curated X handle and display name for a YouTube handle.
func CuratedXForYT(ytHandle string) (string, string, bool) {
	hit, ok := curatedYTToX[normAuthorHandle(ytHandle)]
	if !ok {
		return "", "", false
	}
	return hit[0], hit[1], true
}

func CrossPlatformNote(handle string, onYouTube bool) string {
	h := normAuthorHandle(handle)
	table := curatedXToYT
	otherPlatform := "YouTube"
	if onYouTube {
		table = curatedYTToX
		otherPlatform = "X"
	}
	hit, ok := table[h]
	if !ok {
		return ""
	}
	shown := hit[0]
	if normAuthorHandle(hit[0]) == h {
		shown = strings.TrimPrefix(CanonicalHandle(handle), "@")
	}
	return " | also on " + otherPlatform + " @" + shown + " (" + hit[1] + ")"
}

// DescribeAuthorCandidates renders live platform+count hints for ambiguous
// candidate handles, e.g. "X @ENowoslawski (72 posts), YouTube
// @ericnowoslawski (49 transcripts)". Pure read; rows are never merged.
func (e *Engine) DescribeAuthorCandidates(candidates []string) string {
	if e == nil || e.DB == nil || len(candidates) == 0 {
		return strings.Join(candidates, ", ")
	}
	parts := make([]string, 0, len(candidates))
	for _, raw := range candidates {
		h := normAuthorHandle(raw)
		if h == "" {
			continue
		}
		var xN, yN int64
		_ = e.DB.Query("SELECT count(*) FROM tweets WHERE lower(ltrim(COALESCE(author_handle,''),'@')) = ? AND COALESCE(ai_class,'keep') != 'ad'",
			func(st *sqlite.Stmt) error { xN = st.ColumnInt64(0); return nil }, h)
		_ = e.DB.Query("SELECT count(*) FROM videos v JOIN youtube_channels y ON v.channel_id=y.channel_id WHERE lower(ltrim(COALESCE(y.handle,''),'@')) = ? AND v.transcript_status='complete' AND COALESCE(y.enabled,0)=1",
			func(st *sqlite.Stmt) error { yN = st.ColumnInt64(0); return nil }, h)
		shown := "@" + strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(raw), "@"))
		var part string
		switch {
		case xN > 0 && yN == 0:
			part = "X " + shown + " (" + strconv.FormatInt(xN, 10) + " posts)"
			part += CrossPlatformNote(h, false)
		case yN > 0 && xN == 0:
			part = "YouTube " + shown + " (" + strconv.FormatInt(yN, 10) + " transcripts)"
			part += CrossPlatformNote(h, true)
		case xN > 0 && yN > 0:
			part = "X+YouTube " + shown + " (" + strconv.FormatInt(xN, 10) + " posts / " + strconv.FormatInt(yN, 10) + " transcripts)"
			part += CrossPlatformNote(h, false)
		default:
			part = shown + " (no saved rows found)"
		}
		parts = append(parts, part)
	}
	if len(parts) == 0 {
		return strings.Join(candidates, ", ")
	}
	return strings.Join(parts, ", ")
}

// CanonicalHandle normalizes an author handle to its canonical "@name" form
// (single leading @, surrounding whitespace trimmed, case preserved) when it
// matches the safe X handle pattern ^[A-Za-z0-9_]{1,15}$ (excluding sentinels).
// Non-handle strings (e.g. display names or "unknown") are returned trimmed
// without prepending "@".
func CanonicalHandle(s string) string {
	trimmed := strings.TrimSpace(s)
	if trimmed == "" {
		return ""
	}
	bare := strings.TrimSpace(strings.TrimPrefix(trimmed, "@"))
	if bare == "" {
		return ""
	}
	if norm, ok := normalizeSafeXHandle(bare); ok {
		return norm
	}
	return trimmed
}
