package embed

import "testing"

func TestWave50EmbedSafeClosedAndNil(t *testing.T) {
	var nilModel *MiniLM8
	if v, err := nilModel.EmbedSafe("hello"); err == nil || v != nil {
		t.Fatalf("nil model EmbedSafe = (%v, %v), want (nil, error)", v, err)
	}
	if v := nilModel.Embed("hello"); v != nil {
		t.Fatalf("nil model Embed = %v, want nil", v)
	}

	closedModel := &MiniLM8{vocab: map[string]int32{"[CLS]": 0, "[SEP]": 1, "[UNK]": 2}}
	if v, err := closedModel.EmbedSafe("hello"); err == nil || v != nil {
		t.Fatalf("closed model EmbedSafe = (%v, %v), want (nil, error)", v, err)
	}
	if v := closedModel.Embed("hello"); v != nil {
		t.Fatalf("closed model Embed = %v, want nil", v)
	}
}
