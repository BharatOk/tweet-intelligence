package search

import (
	"reflect"
	"strings"
	"testing"
)

func TestWave58_ExtractTrendingTokensStopwordResetAndParity(t *testing.T) {
	// Stopwords (both core stopWords like "and" and trendingExtraStop like "really")
	// MUST reset prevClean so synthetic cross-stopword bigrams are never emitted.
	text := "Cold email and deliverability really boosted outbound reply rates across cold email campaigns"
	u1, b1 := extractTrendingTokens(text)
	u2, b2 := extractTrendingTokens(text)

	if !reflect.DeepEqual(u1, u2) || !reflect.DeepEqual(b1, b2) {
		t.Fatalf("extractTrendingTokens not deterministic: (%v,%v) vs (%v,%v)", u1, b1, u2, b2)
	}

	has := func(list []string, target string) bool {
		for _, v := range list {
			if v == target {
				return true
			}
		}
		return false
	}

	for _, wantUni := range []string{"cold", "email", "deliverability", "boosted", "outbound", "rates", "campaigns"} {
		if !has(u1, wantUni) {
			t.Errorf("missing expected unigram %q in %v", wantUni, u1)
		}
	}
	// Valid adjacent bigrams must be present.
	if !has(b1, "cold email") {
		t.Errorf("missing expected bigram 'cold email' in %v", b1)
	}
	if !has(b1, "boosted outbound") {
		t.Errorf("missing expected bigram 'boosted outbound' in %v", b1)
	}
	// Cross-stopword bigrams must NOT be synthesized.
	for _, banned := range []string{"email deliverability", "deliverability boosted", "outbound rates"} {
		if has(b1, banned) {
			t.Errorf("synthetic cross-stopword bigram %q leaked into %v", banned, b1)
		}
	}
}

func TestWave58_ClickableYouTubeDeepLinks(t *testing.T) {
	vidURL := "https://www.youtube.com/watch?v=abc123XYZ"
	got := formatYouTubeTimestampLink(vidURL, 95000, 140000)
	want := "[1:35-2:20](https://www.youtube.com/watch?v=abc123XYZ&t=95s)"
	if got != want {
		t.Fatalf("formatYouTubeTimestampLink = %q, want %q", got, want)
	}

	// Single-point timestamp when endMS < 0
	single := formatYouTubeTimestampLink("https://youtu.be/abc123XYZ", 3661000, -1)
	wantSingle := "[1:01:01](https://youtu.be/abc123XYZ?t=3661s)"
	if single != wantSingle {
		t.Fatalf("formatYouTubeTimestampLink single = %q, want %q", single, wantSingle)
	}

	// extractTopTopicBoxLink extracts first classified box start_ms & deep link
	boxesJSON := `{"boxes":[{"id":"b0","description":"Intro","unclassified":true,"chunks":[0]},{"id":"b1","description":"Domain warmup framework","unclassified":false,"chunks":[1,2]}]}`
	spansJSON := `[{"start_ms":0,"end_ms":30000,"text":"intro"},{"start_ms":125000,"end_ms":180000,"text":"warmup"}]`
	cnt, desc, startMS, link := extractTopTopicBoxLink(boxesJSON, spansJSON, vidURL)
	if cnt != 1 {
		t.Fatalf("classified box count = %d, want 1", cnt)
	}
	if desc != "Domain warmup framework" {
		t.Fatalf("topDesc = %q, want 'Domain warmup framework'", desc)
	}
	if startMS != 125000 {
		t.Fatalf("boxStartMS = %d, want 125000", startMS)
	}
	if link != "https://www.youtube.com/watch?v=abc123XYZ&t=125s" {
		t.Fatalf("deepLink = %q, want &t=125s deep link", link)
	}
}

func TestWave58_VisualHighlightDedup(t *testing.T) {
	rows := []visualHighlightRow{
		{TweetID: "t1", Handle: "@alice", Summary: "Slide 1: cold email funnel"},
		{TweetID: "t1", Handle: "@alice", Summary: "Slide 2: deliverability chart"},
		{TweetID: "t1", Handle: "@alice", Summary: "Slide 3: warmup schedule"},
		{TweetID: "t1", Handle: "@alice", Summary: "Slide 4: reply rate benchmark"},
		{TweetID: "t2", Handle: "@bob", Summary: "Clay waterfall enrichment diagram"},
		{TweetID: "t3", Handle: "@carol", Summary: "Outbound sequence copy"},
	}

	got := dedupVisualHighlights(rows, 2)
	if len(got) != 2 {
		t.Fatalf("dedupVisualHighlights len = %d, want 2", len(got))
	}
	if got[0].TweetID != "t1" || got[0].Extra != 3 {
		t.Fatalf("slot 0 = %+v, want TweetID=t1 Extra=3", got[0])
	}
	if note := formatVisualExtraNote(got[0].Extra); note != " (+3 more imgs)" {
		t.Fatalf("formatVisualExtraNote(3) = %q, want ' (+3 more imgs)'", note)
	}
	if got[1].TweetID != "t2" || got[1].Extra != 0 {
		t.Fatalf("slot 1 = %+v, want TweetID=t2 Extra=0", got[1])
	}
	if note := formatVisualExtraNote(got[1].Extra); note != "" {
		t.Fatalf("formatVisualExtraNote(0) = %q, want empty", note)
	}

	// FormatPack inline Vision summary line check
	pack := FormatPack(&ResearchResult{
		Queries:     []string{"cold email"},
		IndexChunks: 100,
		MaxTokens:   6000,
		Tokens:      120,
		Passages: []ResearchPassage{
			{
				Ref:           "tweet:t1",
				Source:        "tweet:t1",
				Kind:          "tweet",
				Author:        "@alice",
				Date:          "2026-12-15",
				URL:           "https://x.com/alice/status/t1",
				Text:          "Here is our 2026 deliverability stack.",
				StartMS:       -1,
				Score:         1.0,
				VisionSummary: "Bar chart comparing 94% primary inbox placement with domain rotation vs 61% without.",
			},
		},
	})
	if !strings.Contains(pack, "  ↳ Visual: Bar chart comparing 94% primary inbox placement") {
		t.Fatalf("FormatPack missing inline Vision line:\n%s", pack)
	}
}
