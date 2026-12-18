package youtube

import "testing"

// Wave 95 (Area D): Innertube description parsing for the bounded backfill.
func TestWave95ParseDescriptionJSON(t *testing.T) {
	body := []byte(`{"videoDetails":{"shortDescription":"Full cold email deliverability playbook."},"microformat":{"playerMicroformatRenderer":{"description":"mf fallback"}}}`)
	if got := parseDescriptionJSON(body); got != "Full cold email deliverability playbook." {
		t.Fatalf("shortDescription: got %q", got)
	}
	body2 := []byte(`{"videoDetails":{"shortDescription":""},"microformat":{"playerMicroformatRenderer":{"description":"mf only"}}}`)
	if got := parseDescriptionJSON(body2); got != "mf only" {
		t.Fatalf("microformat fallback: got %q", got)
	}
	// Regression (live-proven): microformat description as an OBJECT must not
	// discard a valid videoDetails.shortDescription.
	body3 := []byte(`{"videoDetails":{"shortDescription":"kept despite mf object"},"microformat":{"playerMicroformatRenderer":{"description":{"simpleText":"obj"}}}}`)
	if got := parseDescriptionJSON(body3); got != "kept despite mf object" {
		t.Fatalf("object microformat description broke shortDescription: got %q", got)
	}
	if got := parseDescriptionJSON([]byte(`not json`)); got != "" {
		t.Fatalf("invalid json should be empty, got %q", got)
	}
}
