package mcp

import (
	"fmt"
	"os"
	"path/filepath"
	"testing"
	"time"
)

// Loop 4 STEP-4.2: by_tool accuracy, persistence round-trip and < 8 KiB cap.
func TestWaveL4ByToolAccuracy(t *testing.T) {
	var tel MCPTelemetry
	tel.RecordTool("search", 10*time.Millisecond, false)
	tel.RecordTool("search", 30*time.Millisecond, true)
	tel.RecordTool("pull", 5*time.Millisecond, false)

	snap := tel.Snapshot()
	if snap.ByTool == nil {
		t.Fatal("by_tool must be a non-nil map")
	}
	s := snap.ByTool["search"]
	if s.Calls != 2 || s.Errors != 1 || s.MaxMS != 30 || s.LastMS != 30 {
		t.Fatalf("search stats = %+v", s)
	}
	p := snap.ByTool["pull"]
	if p.Calls != 1 || p.Errors != 0 || p.MaxMS != 5 {
		t.Fatalf("pull stats = %+v", p)
	}
}

func TestWaveL4ByToolRoundTrip(t *testing.T) {
	path := filepath.Join(t.TempDir(), "mcp_telemetry.json")
	var src MCPTelemetry
	src.RecordTool("search", 12*time.Millisecond, false)
	src.RecordTool("search", 7*time.Millisecond, true)
	src.RecordTool("archive_status", 3*time.Millisecond, false)
	if err := src.Flush(path); err != nil {
		t.Fatalf("flush: %v", err)
	}
	var dst MCPTelemetry
	dst.Load(path)
	got := dst.Snapshot().ByTool
	if got["search"].Calls != 2 || got["search"].Errors != 1 || got["search"].MaxMS != 12 {
		t.Fatalf("reloaded search = %+v", got["search"])
	}
	if got["archive_status"].Calls != 1 {
		t.Fatalf("reloaded archive_status = %+v", got["archive_status"])
	}
}

func TestWaveL4ByToolCappedAndUnder8KiB(t *testing.T) {
	path := filepath.Join(t.TempDir(), "mcp_telemetry.json")
	var tel MCPTelemetry
	for i := 0; i < maxTelemetryTools+10; i++ {
		tel.RecordTool(fmt.Sprintf("tool_%02d_padded_name_to_grow_file", i), time.Duration(i)*time.Millisecond, i%2 == 0)
	}
	snap := tel.Snapshot()
	if len(snap.ByTool) > maxTelemetryTools {
		t.Fatalf("by_tool must cap at %d, got %d", maxTelemetryTools, len(snap.ByTool))
	}
	if err := tel.Flush(path); err != nil {
		t.Fatalf("flush: %v", err)
	}
	fi, err := os.Stat(path)
	if err != nil {
		t.Fatal(err)
	}
	if fi.Size() >= maxTelemetryFileBytes {
		t.Fatalf("persisted telemetry %d B must stay < %d B", fi.Size(), maxTelemetryFileBytes)
	}
}
