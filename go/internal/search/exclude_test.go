package search

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestExcludeSetNilAndEmpty(t *testing.T) {
	var nilEx *ExcludeSet
	if nilEx.Active() || nilEx.Len() != 0 || nilEx.Match("tweet:123456789012") {
		t.Fatalf("nil ExcludeSet should be inactive no-op")
	}
	if ex := NewExcludeSet(nil, ""); ex != nil {
		t.Fatalf("empty NewExcludeSet should return nil, got %+v", ex)
	}
	if ex := NewExcludeSet([]string{"", "   ", "malformed", "unknown:123"}, ""); ex != nil {
		t.Fatalf("only malformed refs should return nil, got %+v", ex)
	}
}

func TestExcludeSetXNormalizationAndNonNumericArticle(t *testing.T) {
	ex := NewExcludeSet([]string{
		"  `tweet:2104572840175714434`, ",
		"thread:2105310727892533565.",
		"article:art_1789782865367_06zmx",
		"2105976840456425509",
		"tweet:2123006121606562139#2@4ab0f391",
	}, "")
	if !ex.Active() {
		t.Fatalf("expected active ExcludeSet")
	}
	// Cross-kind X numeric equivalence
	for _, probe := range []string{
		"tweet:2104572840175714434",
		"thread:2104572840175714434",
		"article:2104572840175714434",
		"2104572840175714434",
		"tweet:2105310727892533565",
		"article:2105976840456425509",
		"tweet:2123006121606562139",
		"article:art_1789782865367_06zmx",
		"ARTICLE:ART_1789782865367_06ZMX",
	} {
		if !ex.Match(probe) {
			t.Errorf("expected Match(%q) == true", probe)
		}
	}
	if !ex.MatchXID("art_1789782865367_06zmx") {
		t.Errorf("expected MatchXID for non-numeric article ID")
	}
	if ex.Match("tweet:9999999999999999999") {
		t.Errorf("unexpected match for unrelated tweet")
	}
}

func TestExcludeSetYouTubeCaseAndGranularity(t *testing.T) {
	ex := NewExcludeSet([]string{
		"youtube:HW882ky-744:en:true@box:b10.",
		"youtube:gVtnCF3mmPE:en:True#4@62700",
		"youtube:cV_r1VZ5ivY:en:False",
	}, "")

	// Box-only exclusion: b10 excluded (case-insensitive box), sibling b16 NOT excluded, whole video NOT excluded
	if !ex.Match("youtube:HW882ky-744:en:False@box:B10") {
		t.Errorf("expected box b10 excluded")
	}
	if !ex.MatchYouTubeBox("HW882ky-744", "b10") {
		t.Errorf("expected MatchYouTubeBox(HW882ky-744, b10) == true")
	}
	if ex.Match("youtube:HW882ky-744:en:False@box:b16") {
		t.Errorf("sibling box b16 must NOT be excluded when only b10 is excluded")
	}
	if ex.MatchYouTubeVideo("HW882ky-744") {
		t.Errorf("whole video must NOT be excluded when only b10 is excluded")
	}
	// Case preservation on base64url video ID
	if ex.Match("youtube:hw882ky-744:en:False@box:b10") {
		t.Errorf("YouTube video_id must be case-preserved (hw882ky-744 != HW882ky-744)")
	}

	// Chunk-only exclusion: #4 excluded, #5 and whole video and boxes NOT excluded
	if !ex.Match("youtube:gVtnCF3mmPE:en:True#4@99999") {
		t.Errorf("expected chunk #4 excluded")
	}
	if ex.Match("youtube:gVtnCF3mmPE:en:True#5@99999") {
		t.Errorf("sibling chunk #5 must NOT be excluded")
	}
	if ex.Match("youtube:gVtnCF3mmPE:en:True@box:b1") || ex.MatchYouTubeVideo("gVtnCF3mmPE") {
		t.Errorf("chunk #4 exclusion must NOT nuke whole video or boxes")
	}

	// Whole-video exclusion: excludes video, all boxes, and all chunks
	if !ex.MatchYouTubeVideo("cV_r1VZ5ivY") ||
		!ex.Match("youtube:cV_r1VZ5ivY:en:False@box:b3") ||
		!ex.Match("youtube:cV_r1VZ5ivY:en:true#0") {
		t.Errorf("whole-video exclusion must exclude video, boxes, and chunks")
	}
}

func TestExcludeSetLinkedInAndURN(t *testing.T) {
	ex := NewExcludeSet([]string{
		"linkedin:urn:li:activity:7533177232630984704",
	}, "")
	if !ex.Match("linkedin:7533177232630984704") || !ex.MatchLinkedIn("7533177232630984704") {
		t.Errorf("expected URN activity tail to match linkedin:<id>")
	}
	if !ex.Match("linkedin:urn:li:activity:7533177232630984704") {
		t.Errorf("expected exact URN match")
	}
}

func TestExcludeSetLedgerFileAndSecurity(t *testing.T) {
	tmp := t.TempDir()
	ledger := filepath.Join(tmp, "ti_reference_ledger.md")
	var sb strings.Builder
	sb.WriteString("# Ledger\n")
	for i := 0; i < 300; i++ {
		sb.WriteString(fmt.Sprintf("- [TI-%03d] `tweet:21000000000000%05d` — note\n", i, i))
	}
	sb.WriteString("- See youtube:HW882ky-744:en:True@box:b10.\n")
	sb.WriteString("- Chunk youtube:gVtnCF3mmPE:en:True#4@62700\n")
	sb.WriteString("- Prose tweet:2199999999999999999--trailing note\n")
	if err := os.WriteFile(ledger, []byte(sb.String()), 0600); err != nil {
		t.Fatal(err)
	}

	t0 := time.Now()
	ex := NewExcludeSet([]string{"linkedin:7533177232630984704"}, ledger)
	elapsed := time.Since(t0)
	if ex == nil || ex.HasWarning() {
		t.Fatalf("unexpected ledger failure: %+v", ex)
	}
	if ex.LedgerCount < 303 || ex.InlineCount != 1 {
		t.Fatalf("unexpected counts: ledger=%d inline=%d unique=%d", ex.LedgerCount, ex.InlineCount, ex.UniqueCount)
	}
	if !ex.Match("tweet:2100000000000000123") || !ex.Match("tweet:2199999999999999999") || !ex.Match("linkedin:7533177232630984704") {
		t.Errorf("union merge failed")
	}
	if elapsed > 200*time.Millisecond {
		t.Errorf("ledger parse too slow: %v", elapsed)
	}

	// Empty file: zero warning, nil if no inline refs
	emptyFile := filepath.Join(tmp, "empty.md")
	_ = os.WriteFile(emptyFile, nil, 0600)
	if exEmpty := NewExcludeSet(nil, emptyFile); exEmpty != nil {
		t.Errorf("expected nil for empty ledger without inline refs, got %+v", exEmpty)
	}

	// Binary NUL-byte file: uniform non-oracle warning
	binFile := filepath.Join(tmp, "fake.sqlite")
	_ = os.WriteFile(binFile, []byte("SQLite format 3\x00tweet:1234567890123"), 0600)

	// Oversized file (>5 MiB)
	bigFile := filepath.Join(tmp, "big.md")
	_ = os.WriteFile(bigFile, make([]byte, MaxExcludeLedgerBytes+10), 0600)

	badPaths := []string{
		filepath.Join(tmp, "does_not_exist.md"),
		tmp, // directory
		binFile,
		bigFile,
		"NUL",
		"CON.md",
		`\\127.0.0.1\c$\nonexistent.md`,
		`//server/share/ledger.md`,
	}
	for _, bp := range badPaths {
		exBad := NewExcludeSet(nil, bp)
		if exBad == nil || exBad.LedgerWarning != genericLedgerWarning {
			t.Errorf("path %q: expected uniform warning %q, got %+v", bp, genericLedgerWarning, exBad)
		}
		if exBad.Active() {
			t.Errorf("path %q: should not load any refs", bp)
		}
	}
}

func TestExcludeSetCloneHitsAndTelemetry(t *testing.T) {
	base := NewExcludeSet([]string{"tweet:2104572840175714434", "linkedin:7533177232630984704"}, "")
	if base == nil {
		t.Fatalf("expected non-nil ExcludeSet")
	}
	base.threadsDone = true
	base.LedgerWarning = "test-warn"
	base.Warnings = []string{"test-warn"}
	if !base.Match("tweet:2104572840175714434") {
		t.Fatalf("expected hit match")
	}
	if base.HitCount() != 1 {
		t.Fatalf("expected HitCount()==1, got %d", base.HitCount())
	}
	cloned := base.Clone()
	cloned.Add("article:art_1789782865367_06zmx")
	if !cloned.threadsDone || cloned.InlineCount != base.InlineCount || cloned.LedgerWarning != "test-warn" {
		t.Fatalf("Clone() dropped metadata fields: %+v", cloned)
	}
	if cloned.UniqueCount != base.UniqueCount+1 {
		t.Fatalf("expected cloned UniqueCount=%d, got %d", base.UniqueCount+1, cloned.UniqueCount)
	}
	tel := cloned.TelemetryLine(cloned.HitCount())
	if !strings.Contains(tel, "exclude_refs:") || !strings.Contains(tel, "excluded 1 known hits") {
		t.Fatalf("unexpected TelemetryLine: %q", tel)
	}
}

func TestExpandThreadsObjectMembers(t *testing.T) {
	db, err := sqlite.Open(filepath.Join(t.TempDir(), "ex_threads.sqlite"), false)
	if err != nil {
		t.Fatal(err)
	}
	defer db.Close()

	if err := db.Exec(`CREATE TABLE threads (thread_id TEXT PRIMARY KEY, root_tweet_id TEXT, members TEXT)`); err != nil {
		t.Fatal(err)
	}
	if err := db.Exec(`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, thread_id TEXT)`); err != nil {
		t.Fatal(err)
	}
	if err := db.Exec(`INSERT INTO threads (thread_id, root_tweet_id, members) VALUES ('2123848516581892181', '2123848516581892181', '[{"tweet_id":"2123850306153062427"}]')`); err != nil {
		t.Fatal(err)
	}
	if err := db.Exec(`INSERT INTO tweets (tweet_id, thread_id) VALUES ('2123848516581892181', '2123848516581892181'), ('2123850306153062427', '2123848516581892181'), ('2123850306153099999', '2123848516581892181')`); err != nil {
		t.Fatal(err)
	}

	ex := NewExcludeSet([]string{"thread:2123848516581892181"})
	ex.ExpandThreads(db)
	if !ex.Match("tweet:2123848516581892181") {
		t.Errorf("expected root tweet excluded")
	}
	if !ex.Match("tweet:2123850306153062427") {
		t.Errorf("expected object-array member tweet excluded")
	}
	if !ex.Match("tweet:2123850306153099999") {
		t.Errorf("expected tweets.thread_id SQL fallback member tweet excluded")
	}
}
