package llm

import (
	"os"
	"path/filepath"
	"testing"
)

func TestLoadConfigLayersTolerateNumericFields(t *testing.T) {
	doc := `{"llm":{"provider":"http","model":"m1","box_min_minutes":12,"layers":{"short_tweet":{"endpoint":"https://example.com/short","prompt":"p"},"topic_boxes":{"endpoint":"https://example.com/boxes","timeout":600,"box_chunk_window":30}}}}`
	dir := t.TempDir()
	if err := os.WriteFile(filepath.Join(dir, "settings.json"), []byte(doc), 0o644); err != nil {
		t.Fatal(err)
	}
	cfg, err := LoadConfig(dir)
	if err != nil {
		t.Fatal(err)
	}
	if got := cfg.Layers["short_tweet"]["endpoint"]; got != "https://example.com/short" {
		t.Fatalf("short_tweet endpoint=%q", got)
	}
	if got := cfg.Layers["topic_boxes"]["endpoint"]; got != "https://example.com/boxes" {
		t.Fatalf("topic_boxes endpoint=%q", got)
	}
	if cfg.BoxMinMinutes != 12 {
		t.Fatalf("box_min_minutes=%v want 12", cfg.BoxMinMinutes)
	}
}

func TestParseShortBatch(t *testing.T) {
	text := `{"results":[{"id":"1","verdict":"keep","description":"specific tactic desc","topics":["gtm"]},{"id":"2","verdict":"ad","description":"pure promo"},{"id":"999","verdict":"keep","description":"not requested"}]}`
	got, err := parseShortBatch(text, []string{"1", "2", "3"})
	if err != nil {
		t.Fatal(err)
	}
	if got["1"].Verdict != "keep" || got["1"].Description != "specific tactic desc" {
		t.Fatalf("1=%+v", got["1"])
	}
	if got["2"].Verdict != "ad" {
		t.Fatalf("2=%+v", got["2"])
	}
	if _, ok := got["999"]; ok {
		t.Fatal("unrequested id accepted")
	}
	if len(got) != 2 {
		t.Fatalf("len=%d", len(got))
	}
}

func TestParseDetailedBatchRejectsInputEcho(t *testing.T) {
	echo := `{"results":[{"id":"tweet:1","kind":"X post","title":"","content":"raw echo"}]}`
	if _, err := parseDetailedBatch(echo, []string{"tweet:1"}); err == nil {
		t.Fatal("input echo must be rejected")
	}
	good := `{"results":[{"id":"tweet:1","description":"a real description","topics":["gtm"]}]}`
	got, err := parseDetailedBatch(good, []string{"tweet:1"})
	if err != nil {
		t.Fatal(err)
	}
	if got["tweet:1"] != "a real description" {
		t.Fatalf("got=%q", got["tweet:1"])
	}
}

func TestParseTopicsCoverage(t *testing.T) {
	text := `{"topics":[{"description":"First topic here.","chunk_ids":[0,1]},{"description":"Second topic here.","chunk_ids":[3]}]}`
	boxes, err := parseTopics(text, 5)
	if err != nil {
		t.Fatal(err)
	}
	covered := map[int]bool{}
	for _, b := range boxes {
		for _, c := range b.Chunks {
			covered[c] = true
		}
	}
	for i := 0; i < 5; i++ {
		if !covered[i] {
			t.Fatalf("chunk %d uncovered in %+v", i, boxes)
		}
	}
	if boxes[0].ID != "b1" {
		t.Fatalf("ids not renumbered: %+v", boxes[0])
	}
}

func TestTopicBoxWindows(t *testing.T) {
	// Python semantics: a trailing remainder < max(20, window/4) merges into
	// the previous window, so 250 chunks at window 120 collapse to one window.
	ws := topicBoxWindows(250, 120)
	if len(ws) != 1 || ws[0] != [2]int{0, 250} {
		t.Fatalf("windows=%v", ws)
	}
	ws = topicBoxWindows(300, 120)
	if len(ws) != 3 || ws[0] != [2]int{0, 120} || ws[2] != [2]int{240, 300} {
		t.Fatalf("windows300=%v", ws)
	}
	ws = topicBoxWindows(130, 120)
	// No previous window exists on the first pass, so no merge: Python parity.
	if len(ws) != 2 || ws[0] != [2]int{0, 120} || ws[1] != [2]int{120, 130} {
		t.Fatalf("merge windows=%v", ws)
	}
}

func TestStripJSONTruncated(t *testing.T) {
	v, err := stripJSON("{\"results\":[{\"id\":\"1\",\"verdict\":\"keep\",\"description\":\"ok\"}")
	if err != nil {
		t.Fatal(err)
	}
	m, ok := v.(map[string]any)
	if !ok {
		t.Fatalf("type %T", v)
	}
	if _, ok := m["results"]; !ok {
		t.Fatalf("results missing in %v", m)
	}
}

func TestBoxReserveFor(t *testing.T) {
	if got := boxReserveFor(25); got != 2 {
		t.Fatalf("reserve(25)=%d want 2", got)
	}
	if got := boxReserveFor(40); got != 2 {
		t.Fatalf("reserve(40)=%d want 2", got)
	}
	if got := boxReserveFor(9); got != 2 {
		t.Fatalf("reserve(9)=%d want 2", got)
	}
	if got := boxReserveFor(5); got != 2 {
		t.Fatalf("reserve(5)=%d want 2", got)
	}
	if got := boxReserveFor(4); got != 0 {
		t.Fatalf("reserve(4)=%d want 0", got)
	}
	if got := boxReserveFor(0); got != 0 {
		t.Fatalf("reserve(0)=%d want 0", got)
	}
}
