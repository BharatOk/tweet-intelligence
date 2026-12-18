package search

import "testing"

func TestWave78VisionContrastClausePreservesPositiveChart(t *testing.T) {
	keepCases := []string{
		"A 2x3 video-call grid. No pricing shown, but a chart of MRR is displayed.",
		"Promotional slide, no revenue numbers, but a chart of MRR is shown.",
	}
	for _, tc := range keepCases {
		if isLowSignalVisionSummary(tc) {
			t.Fatalf("expected isLowSignalVisionSummary=false (kept) for %q", tc)
		}
	}

	filterCase := "A 2x3 video-call grid showing five men. No charts, frameworks, pricing, or numerical data are shown."
	if !isLowSignalVisionSummary(filterCase) {
		t.Fatalf("expected isLowSignalVisionSummary=true (filtered) for %q", filterCase)
	}
}
