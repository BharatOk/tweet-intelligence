package mcp

import (
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestToolDefsExposeExcludeParams(t *testing.T) {
	srv := NewServer(nil, nil)
	defs := srv.ToolDefs()
	byName := make(map[string]ToolDef, len(defs))
	for _, d := range defs {
		byName[d.Name] = d
	}

	discoveryTools := []string{
		"search", "research", "related_content", "whats_new", "daily_brief",
		"weekly_pulse", "expert_dossier", "pinned_playbooks", "compare_experts",
		"playbook_synthesis", "trending_topics", "campaign_diagnose", "hook_bank",
		"search_tweets", "get_recent_tweets", "get_tweets_by_author",
		"search_youtube_transcripts", "get_channel_videos", "search_all",
	}
	for _, name := range discoveryTools {
		def, ok := byName[name]
		if !ok {
			t.Fatalf("missing discovery tool %q in ToolDefs", name)
		}
		props, _ := def.InputSchema["properties"].(map[string]any)
		if props == nil {
			t.Fatalf("tool %q has nil properties", name)
		}
		er, ok := props["exclude_refs"].(map[string]any)
		if !ok || er["type"] != "array" {
			t.Errorf("tool %q missing array exclude_refs schema: %#v", name, props["exclude_refs"])
		}
		el, ok := props["exclude_ledger_path"].(map[string]any)
		if !ok || el["type"] != "string" {
			t.Errorf("tool %q missing string exclude_ledger_path schema: %#v", name, props["exclude_ledger_path"])
		}
	}

	// Verify tools/list hides [LEGACY] by default and exposes all 19 when TI_SHOW_LEGACY_TOOLS=1.
	t.Setenv("TI_SHOW_LEGACY_TOOLS", "")
	rawDef, ok := srv.HandleJSONRPC([]byte(`{"jsonrpc":"2.0","id":1,"method":"tools/list"}`))
	if !ok {
		t.Fatal("expected tools/list response")
	}
	var respDef struct {
		Result struct {
			Tools []ToolDef `json:"tools"`
		} `json:"result"`
	}
	if err := json.Unmarshal(rawDef, &respDef); err != nil {
		t.Fatalf("unmarshal default tools/list: %v", err)
	}
	for _, d := range respDef.Result.Tools {
		if strings.HasPrefix(d.Description, "[LEGACY") {
			t.Errorf("legacy tool %q leaked into default tools/list", d.Name)
		}
	}

	t.Setenv("TI_SHOW_LEGACY_TOOLS", "1")
	rawLeg, ok := srv.HandleJSONRPC([]byte(`{"jsonrpc":"2.0","id":2,"method":"tools/list"}`))
	if !ok {
		t.Fatal("expected legacy tools/list response")
	}
	var respLeg struct {
		Result struct {
			Tools []ToolDef `json:"tools"`
		} `json:"result"`
	}
	if err := json.Unmarshal(rawLeg, &respLeg); err != nil {
		t.Fatalf("unmarshal legacy tools/list: %v", err)
	}
	if len(respLeg.Result.Tools) <= len(respDef.Result.Tools) {
		t.Fatalf("expected more tools with TI_SHOW_LEGACY_TOOLS=1 (%d vs %d)", len(respLeg.Result.Tools), len(respDef.Result.Tools))
	}
}

func TestParseExcludeAndWarnings(t *testing.T) {
	if got := parseExclude(map[string]any{}); got != nil {
		t.Fatalf("expected nil ExcludeSet when no exclude params passed, got %#v", got)
	}

	dir := t.TempDir()
	ledger := filepath.Join(dir, "ti_reference_ledger.md")
	content := "# Ledger\n- tweet:2104572840175714434\n- youtube:HW882ky-744:en:true@box:b10\n- linkedin:7300000000000000001\n"
	if err := os.WriteFile(ledger, []byte(content), 0o600); err != nil {
		t.Fatalf("write ledger: %v", err)
	}

	excl := parseExclude(map[string]any{
		"exclude_refs":        []any{"article:art_1789782865367_06zmx"},
		"exclude_ledger_path": ledger,
	})
	if excl == nil {
		t.Fatal("expected non-nil ExcludeSet")
	}
	if len(excl.Warnings) != 0 {
		t.Fatalf("unexpected warnings for valid ledger: %v", excl.Warnings)
	}
	if !excl.MatchesKindID("tweet", "2104572840175714434") {
		t.Error("expected ledger tweet ref to match")
	}
	if !excl.MatchesKindID("article", "art_1789782865367_06zmx") {
		t.Error("expected inline non-numeric article ref to match")
	}
	if !excl.MatchesRef("youtube:HW882ky-744:en:true@box:b10") {
		t.Error("expected ledger youtube box ref to match")
	}
	if excl.MatchesRef("youtube:HW882ky-744:en:true@box:b16") {
		t.Error("sibling youtube box b16 must not be excluded by b10")
	}
	if !excl.MatchesKindID("linkedin", "7300000000000000001") {
		t.Error("expected ledger linkedin ref to match")
	}
	out := appendExcludeWarnings("ok", excl)
	wantOut := "ok\n\n[exclude_refs: 4 unique (3 ledger + 1 inline, excluded 4 known hits)]"
	if out != wantOut {
		t.Errorf("expected telemetry suffix %q, got %q", wantOut, out)
	}
	if strings.Contains(out, "[exclude warning:") {
		t.Errorf("unexpected warning suffix for valid ledger: %q", out)
	}

	bad := parseExclude(map[string]any{
		"exclude_ledger_path": filepath.Join(dir, "does_not_exist.md"),
	})
	if bad == nil || len(bad.Warnings) != 1 || bad.Warnings[0] != "exclude_ledger_path unreadable or invalid" {
		t.Fatalf("expected uniform non-oracle warning, got %#v", bad)
	}
	warned := appendExcludeWarnings("body", bad)
	if !strings.Contains(warned, "[exclude warning: exclude_ledger_path unreadable or invalid]") {
		t.Errorf("missing warning suffix in %q", warned)
	}
}
