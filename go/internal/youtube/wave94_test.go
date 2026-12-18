package youtube

import (
	"strings"
	"testing"
	"time"
)

// Wave 94 (Area D): a 2-hour transcript must chunk fast, with bounded span
// count and bounded per-span duration/characters, covering the whole timeline.
func TestWave94TwoHourTranscriptChunkingBounds(t *testing.T) {
	const totalMs int64 = 2 * 3600 * 1000
	var cues []cue
	for ms := int64(0); ms < totalMs; ms += 5000 {
		cues = append(cues, cue{
			Text:       strings.Repeat("outbound ", 6), // ~54 chars per cue
			StartMs:    ms,
			DurationMs: 5000,
			EndMs:      ms + 5000,
		})
	}
	start := time.Now()
	spans := GroupSpans(cues)
	elapsed := time.Since(start)
	if elapsed > 2*time.Second {
		t.Fatalf("2h transcript chunking too slow: %v", elapsed)
	}
	if len(spans) < 60 || len(spans) > 1000 {
		t.Fatalf("span count out of bounds for 2h transcript: %d", len(spans))
	}
	if spans[0].StartMs != 0 {
		t.Fatalf("first span must start at 0ms, got %d", spans[0].StartMs)
	}
	if spans[len(spans)-1].EndMs != totalMs {
		t.Fatalf("last span must end at %dms, got %d", totalMs, spans[len(spans)-1].EndMs)
	}
	for i, sp := range spans {
		if sp.ChunkIndex != i {
			t.Fatalf("span %d has ChunkIndex %d", i, sp.ChunkIndex)
		}
		if sp.EndMs-sp.StartMs > 65000 {
			t.Fatalf("span %d exceeds 65s duration bound: %dms", i, sp.EndMs-sp.StartMs)
		}
		if len(sp.Text) > 700 {
			t.Fatalf("span %d exceeds char bound: %d", i, len(sp.Text))
		}
	}
}
