package mcp

import (
	"encoding/json"
	"fmt"
	"testing"
	"time"
)

func TestMCPTelemetryEmptySnapshotNonNullRecentTools(t *testing.T) {
	var tel MCPTelemetry
	snap := tel.Snapshot()
	if snap.TotalCalls != 0 {
		t.Fatalf("expected 0 total_calls, got %d", snap.TotalCalls)
	}
	if snap.RecentTools == nil {
		t.Fatalf("expected non-null recent_tools slice")
	}
	raw, err := json.Marshal(snap)
	if err != nil {
		t.Fatalf("marshal snapshot: %v", err)
	}
	var m map[string]any
	if err := json.Unmarshal(raw, &m); err != nil {
		t.Fatalf("unmarshal snapshot: %v", err)
	}
	if _, ok := m["recent_tools"].([]any); !ok {
		t.Fatalf("expected recent_tools to serialize as JSON array, got %T (%s)", m["recent_tools"], string(raw))
	}
	if snap.HeapAllocMiB <= 0 || snap.SysMiB <= 0 {
		t.Fatalf("expected positive heap/sys stats, got heap=%v sys=%v", snap.HeapAllocMiB, snap.SysMiB)
	}
}

func TestMCPTelemetryRingWraparoundAndPercentiles(t *testing.T) {
	var tel MCPTelemetry
	// Write 100 calls into a 64-slot ring buffer:
	// First 36 calls are huge (500ms) and must be evicted after wraparound.
	for i := 0; i < 36; i++ {
		tel.Record(fmt.Sprintf("old_%d", i), 500*time.Millisecond)
	}
	// Last 64 calls are 1ms..64ms.
	for i := 1; i <= 64; i++ {
		tel.Record(fmt.Sprintf("new_%d", i), time.Duration(i)*time.Millisecond)
	}

	snap := tel.Snapshot()
	if snap.TotalCalls != 100 {
		t.Fatalf("expected total_calls=100, got %d", snap.TotalCalls)
	}
	if snap.MaxMS != 64 {
		t.Fatalf("expected old 500ms entries evicted and max_ms=64, got %v", snap.MaxMS)
	}
	if snap.LastCallMS != 64 {
		t.Fatalf("expected last_call_ms=64, got %v", snap.LastCallMS)
	}
	if !(snap.P50MS <= snap.P95MS && snap.P95MS <= snap.MaxMS) {
		t.Fatalf("percentile invariant broken: p50=%v p95=%v max=%v", snap.P50MS, snap.P95MS, snap.MaxMS)
	}
	if snap.P50MS != 32 || snap.P95MS != 61 {
		t.Fatalf("unexpected percentiles for 1..64: p50=%v p95=%v", snap.P50MS, snap.P95MS)
	}
	if len(snap.RecentTools) != 10 || snap.RecentTools[0] != "new_64" || snap.RecentTools[9] != "new_55" {
		t.Fatalf("unexpected recent_tools ordering: %v", snap.RecentTools)
	}
}

func TestMCPTelemetryServerSnapshotNilSafe(t *testing.T) {
	var s *Server
	snap := s.TelemetrySnapshot()
	if snap.RecentTools == nil {
		t.Fatalf("nil Server TelemetrySnapshot must return non-null recent_tools")
	}
	srv := NewServer(nil, nil)
	srv.telemetry.Record("ping", 5*time.Millisecond)
	s2 := srv.TelemetrySnapshot()
	if s2.TotalCalls != 1 || len(s2.RecentTools) != 1 || s2.RecentTools[0] != "ping" {
		t.Fatalf("unexpected server telemetry snapshot: %+v", s2)
	}
}
