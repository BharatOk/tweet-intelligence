package search

import (
	"encoding/json"
	"strings"
	"testing"
	"time"
)

func TestRecencyBoostForDate(t *testing.T) {
	now := time.Now().UTC()
	if got := recencyBoostForDate(now.AddDate(0, 0, -3).Format("2006-01-02")); got != 1.12 {
		t.Fatalf("expected 1.12 for 3d old, got %v", got)
	}
	if got := recencyBoostForDate(now.AddDate(0, 0, -25).Format("2006-01-02")); got != 1.06 {
		t.Fatalf("expected 1.06 for 25d old, got %v", got)
	}
	if got := recencyBoostForDate(now.AddDate(0, 0, -90).Format("2006-01-02")); got != 1.02 {
		t.Fatalf("expected 1.02 for 90d old, got %v", got)
	}
	if got := recencyBoostForDate("2024-01-01"); got != 1.0 {
		t.Fatalf("expected 1.0 for old date, got %v", got)
	}
	if got := recencyBoostForDate(""); got != 1.0 {
		t.Fatalf("expected 1.0 for empty date, got %v", got)
	}
}

func TestExpandGTMSynonymsWave55(t *testing.T) {
	cases := []struct {
		query string
		want  string
	}{
		{"cold email deliverability", "inbox"},
		{"clay waterfall enrichment", "enrichment"},
		{"dkim setup", "spf"},
		{"reply rate drop", "positive reply"},
		{"b2b saas icp", "buyer persona"},
	}
	for _, tc := range cases {
		got := expandGTMSynonyms(tc.query)
		if !strings.Contains(strings.ToLower(got), tc.want) {
			t.Errorf("expandGTMSynonyms(%q) = %q, expected to contain %q", tc.query, got, tc.want)
		}
	}
}

func TestIsTruncatedTweetStub(t *testing.T) {
	if !isTruncatedTweetStub("RT @alexberman: Cold email deliverability in 2026 comes down to three things…") {
		t.Fatalf("expected short RT ending in ellipsis to be detected as truncated stub")
	}
	longNote := strings.Repeat("a", 275) + "…"
	if !isTruncatedTweetStub(longNote) {
		t.Fatalf("expected 276-rune NoteTweet ending in ellipsis to be detected as truncated stub")
	}
	if isTruncatedTweetStub("Normal complete tweet about cold email deliverability.") {
		t.Fatalf("normal complete tweet should not be flagged as truncated stub")
	}
	if isTruncatedTweetStub(strings.Repeat("word ", 120) + "…") {
		t.Fatalf("full 600-char expanded NoteTweet ending in stylistic ellipsis should not be flagged")
	}
}

func TestTruncateOneLineWordBoundaryAndUTF8(t *testing.T) {
	got := truncateOneLine("Corporate outbound playbooks for B2B agencies", 22)
	if !strings.HasSuffix(got, "…") {
		t.Fatalf("expected ellipsis suffix, got %q", got)
	}
	if strings.Contains(got, "playb") {
		t.Fatalf("expected word-boundary cut, got mid-word %q", got)
	}
	// Multi-byte UTF-8 safety
	gotUTF8 := truncateOneLine("🚀 Launch cold email campaigns cleanly", 14)
	if !strings.HasPrefix(gotUTF8, "🚀") {
		t.Fatalf("expected intact leading emoji rune, got %q", gotUTF8)
	}
}

func TestExtractMediaFromJSONStringArray(t *testing.T) {
	raw := json.RawMessage(`["https://pbs.twimg.com/media/abc123.jpg", "https://pbs.twimg.com/media/def456.png"]`)
	items := ExtractMediaFromJSON(raw)
	if len(items) != 2 {
		t.Fatalf("expected 2 media items from string array, got %d", len(items))
	}
	if items[0].MediaType != "photo" || items[0].RemoteURL != "https://pbs.twimg.com/media/abc123.jpg" {
		t.Fatalf("unexpected item[0]: %+v", items[0])
	}
}
