package search

import "testing"

func TestDetectTemporalIntentWave56(t *testing.T) {
	hl, bw, sp, sa := detectTemporalIntent([]string{"what cold email tactics work right now"}, true)
	if hl != 21.0 || bw != 1.6 || sp != 0.45 || sa != 180.0 {
		t.Fatalf("urgent temporal intent mismatch: hl=%v bw=%v sp=%v sa=%v", hl, bw, sp, sa)
	}
	hl2, bw2, sp2, _ := detectTemporalIntent([]string{"recent clay enrichment workflows 2026"}, true)
	if hl2 != 60.0 || bw2 != 0.9 || sp2 != 0.70 {
		t.Fatalf("recent temporal intent mismatch: hl=%v bw=%v sp=%v", hl2, bw2, sp2)
	}
	hl3, bw3, sp3, _ := detectTemporalIntent([]string{"cold email deliverability"}, true)
	if hl3 != 180.0 || bw3 != 0.35 || sp3 != 1.0 {
		t.Fatalf("default preferRecent mismatch: hl=%v bw=%v sp=%v", hl3, bw3, sp3)
	}
}

func TestIsTrendingStopwordWave56(t *testing.T) {
	for _, w := range []string{"people", "thread", "youtube", "actually", "https://x.com", "@foo"} {
		if !isTrendingStopword(w) {
			t.Errorf("expected %q to be filtered as trending stopword", w)
		}
	}
	for _, w := range []string{"deliverability", "clay", "outbound", "warmup", "dkim"} {
		if isTrendingStopword(w) {
			t.Errorf("expected GTM term %q NOT to be filtered as stopword", w)
		}
	}
}

func TestSanitizeArticleTitleWave56(t *testing.T) {
	if got := sanitizeArticleTitle("Real Title", "Some body"); got != "Real Title" {
		t.Fatalf("expected Real Title, got %q", got)
	}
	if got := sanitizeArticleTitle("Untitled Article", "Cold email deliverability checklist for 2026 agencies"); got == "Untitled Article" || got == "" {
		t.Fatalf("expected synthesized title for Untitled Article, got %q", got)
	}
	if got := sanitizeArticleTitle("", ""); got != "X Article" {
		t.Fatalf("expected fallback X Article, got %q", got)
	}
}
