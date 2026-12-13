package search

import (
	"math"
	"testing"

	"tweet-intelligence/internal/vectors"
)

func TestAuthorWeightAndClamping(t *testing.T) {
	if got := AuthorWeight(nil, "a1", "@alice"); got != 1.0 {
		t.Fatalf("empty weights must return 1.0, got %v", got)
	}
	w := map[string]float64{
		"id_exact": 2.5,
		"@Bob":     10.0,
		"tiny":     0.01,
		"neg":      -3.0,
		"nan":      math.NaN(),
	}
	if got := AuthorWeight(w, "id_exact", "@anyone"); got != 2.5 {
		t.Fatalf("exact id lookup failed: %v", got)
	}
	if got := AuthorWeight(w, "other", "bob"); got != 4.0 {
		t.Fatalf("clamp max 4.0 failed: %v", got)
	}
	if got := AuthorWeight(w, "other", "@tiny"); got != 0.25 {
		t.Fatalf("clamp min 0.25 failed: %v", got)
	}
	if got := AuthorWeight(w, "neg", "neg"); got != 1.0 {
		t.Fatalf("negative weight should default to 1.0, got %v", got)
	}
	if got := AuthorWeight(w, "nan", "nan"); got != 1.0 {
		t.Fatalf("NaN weight should default to 1.0, got %v", got)
	}
}

func TestNormalizeKindAndFTS5Query(t *testing.T) {
	if k, err := NormalizeKind("x"); err != nil || k != "tweet" {
		t.Fatalf("NormalizeKind(x) = %q, %v", k, err)
	}
	if k, err := NormalizeKind("all"); err != nil || k != "" {
		t.Fatalf("NormalizeKind(all) = %q, %v", k, err)
	}
	if _, err := NormalizeKind("podcast"); err == nil {
		t.Fatalf("expected error for unknown kind")
	}
	fts := FTS5Query("cold email 0.6% reply-rate!", true)
	if fts != `"cold" OR "email" OR "reply" OR "rate"` {
		t.Fatalf("unexpected FTS5Query: %q", fts)
	}
}

func TestAnchorResolutionIdxShiftStability(t *testing.T) {
	spans := []transcriptSpan{
		{StartMS: 1000, Text: "intro block"},
		{StartMS: 32000, Text: "target cold email deliverability chunk"},
	}
	// YouTube start_ms anchor wins even if chunk index shifted (e.g. passed #99)
	sh := 99
	idx := resolveAnchorIdx(spans, &sh, "32000", "youtube")
	if idx == nil || *idx != 1 {
		t.Fatalf("expected youtube start_ms anchor -> 1, got %v", idx)
	}
	// X / Article sha1 anchor wins even if chunk index shifted
	digest := sha1Hex8("target cold email deliverability chunk")
	idx2 := resolveAnchorIdx(spans, &sh, digest, "article")
	if idx2 == nil || *idx2 != 1 {
		t.Fatalf("expected article sha1 anchor -> 1, got %v", idx2)
	}
	// Backward compatibility with legacy plain #N
	leg := 0
	idx3 := resolveAnchorIdx(spans, &leg, "", "youtube")
	if idx3 == nil || *idx3 != 0 {
		t.Fatalf("expected legacy index fallback -> 0, got %v", idx3)
	}
}

func TestDeterministicTopicClustering(t *testing.T) {
	vA := make([]float32, vectors.Dim)
	vA[0] = 1.0
	vB := make([]float32, vectors.Dim)
	vB[0] = 0.90
	vB[1] = float32(math.Sqrt(1.0 - 0.90*0.90)) // cos with vA = 0.90 >= 0.82
	vC := make([]float32, vectors.Dim)
	vC[2] = 1.0 // orthogonal

	rows := map[uint32]*ChunkRow{
		1: {GID: 1, Ref: "tweet:1", Kind: "tweet", Author: "@alice", Tokens: TokenSet("deliverability warmup inbox"), Vec: vA},
		2: {GID: 2, Ref: "tweet:2", Kind: "tweet", Author: "@bob", Tokens: TokenSet("deliverability bounce domain"), Vec: vB},
		3: {GID: 3, Ref: "tweet:3", Kind: "tweet", Author: "@carol", Tokens: TokenSet("pricing offer funnel"), Vec: vC},
	}
	scores := map[uint32]float64{1: 0.9, 2: 0.8, 3: 0.5}
	cls := clusterTopics([]uint32{1, 2, 3}, rows, scores, 0.82)
	if len(cls) != 2 {
		t.Fatalf("expected 2 clusters, got %d: %+v", len(cls), cls)
	}
	if len(cls[0].Members) != 2 || cls[0].Members[0] != 1 || cls[0].Members[1] != 2 {
		t.Fatalf("unexpected first cluster members: %+v", cls[0])
	}
	if cls[1].Members[0] != 3 {
		t.Fatalf("expected singleton cluster for gid 3, got %+v", cls[1])
	}
}
