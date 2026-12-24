package mcp

import (
	"strings"
	"testing"
)

func TestWave109BrowseManifestBookmarkedKindGuard(t *testing.T) {
	s := &Server{sessions: map[string]chan []byte{}}
	msg, isErr := s.browseManifest("youtube", "", 0, 8, 0, true, nil)
	if !isErr || !strings.Contains(msg, "bookmarked_only=true only supports X tweets") {
		t.Fatalf("expected isErr=true incompatible-kind guard, got isErr=%v msg=%q", isErr, msg)
	}
}
