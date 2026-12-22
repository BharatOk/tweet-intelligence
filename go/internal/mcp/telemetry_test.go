package mcp

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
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

func TestMCPTelemetryPersistReloadCapAndCorruptResilience(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "mcp_telemetry.json")

	// Missing file loads cleanly as empty.
	var empty MCPTelemetry
	empty.Load(path)
	if empty.Snapshot().TotalCalls != 0 {
		t.Fatalf("missing file should keep empty ring")
	}

	// Write 100 calls with long tool names; file must stay < 8 KiB and retain newest 64.
	var src MCPTelemetry
	longPrefix := strings.Repeat("x", 120)
	for i := 1; i <= 100; i++ {
		src.Record(fmt.Sprintf("%s_%03d", longPrefix, i), time.Duration(i)*time.Millisecond)
	}
	if err := src.Flush(path); err != nil {
		t.Fatalf("flush failed: %v", err)
	}
	fi, err := os.Stat(path)
	if err != nil {
		t.Fatalf("stat failed: %v", err)
	}
	if fi.Size() >= maxTelemetryFileBytes {
		t.Fatalf("persisted telemetry file too large: %d >= %d", fi.Size(), maxTelemetryFileBytes)
	}

	var dst MCPTelemetry
	dst.Load(path)
	snap := dst.Snapshot()
	if snap.TotalCalls != 100 {
		t.Fatalf("expected reloaded total_calls=100, got %d", snap.TotalCalls)
	}
	if snap.MaxMS != 100 || snap.LastCallMS != 100 {
		t.Fatalf("expected newest 64 retained with max=100 last=100, got %+v", snap)
	}
	if len(snap.RecentTools) != 10 {
		t.Fatalf("expected 10 recent tools, got %d", len(snap.RecentTools))
	}

	// Corrupt / partial JSON must never panic or poison an empty ring.
	corruptPath := filepath.Join(dir, "corrupt.json")
	if err := os.WriteFile(corruptPath, []byte(`{"total_calls": 9, "entries": [{"t": "bad`), 0o644); err != nil {
		t.Fatalf("write corrupt: %v", err)
	}
	var res MCPTelemetry
	res.Load(corruptPath)
	if res.Snapshot().TotalCalls != 0 {
		t.Fatalf("corrupt JSON must fall back to empty ring, got %+v", res.Snapshot())
	}
}
