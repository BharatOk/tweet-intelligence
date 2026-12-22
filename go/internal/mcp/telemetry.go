package mcp

import (
	"encoding/json"
	"math"
	"os"
	"path/filepath"
	"runtime"
	"slices"
	"sync"
	"time"
)

const (
	telemetryRingSize       = 64
	memStatsCacheTTL        = time.Second
	maxTelemetryFileBytes   = 8192
	maxTelemetryToolNameLen = 64
)

type telemetryEntry struct {
	tool string
	ms   float64
}

type persistedTelemetryEntry struct {
	Tool string  `json:"t"`
	MS   float64 `json:"m"`
}

type persistedTelemetry struct {
	TotalCalls int64                     `json:"total_calls"`
	LastCallMS float64                   `json:"last_call_ms"`
	Entries    []persistedTelemetryEntry `json:"entries"`
}

// MCPTelemetry is a zero-dependency 64-slot ring buffer capturing MCP tool call
// latencies and cached Go heap stats without importing net/http or crypto/*.
type MCPTelemetry struct {
	mu           sync.Mutex
	buf          [telemetryRingSize]telemetryEntry
	head         int
	count        int
	totalCalls   int64
	lastCallMS   float64
	lastMemAt    time.Time
	cachedHeapMB float64
	cachedSysMB  float64
}

// TelemetrySnapshot is the JSON-serializable view exposed via /v1/status.
type TelemetrySnapshot struct {
	TotalCalls   int64    `json:"total_calls"`
	P50MS        float64  `json:"p50_ms"`
	P95MS        float64  `json:"p95_ms"`
	MaxMS        float64  `json:"max_ms"`
	LastCallMS   float64  `json:"last_call_ms"`
	HeapAllocMiB float64  `json:"heap_alloc_mib"`
	SysMiB       float64  `json:"sys_mib"`
	RecentTools  []string `json:"recent_tools"`
}

func round2(v float64) float64 {
	return math.Round(v*100) / 100
}

func clipToolName(name string) string {
	if len(name) <= maxTelemetryToolNameLen {
		return name
	}
	return name[:maxTelemetryToolNameLen]
}

// Record stores a completed MCP tool call in the ring buffer.
func (t *MCPTelemetry) Record(tool string, d time.Duration) {
	if t == nil {
		return
	}
	ms := float64(d.Microseconds()) / 1000.0
	if ms < 0 {
		ms = 0
	}
	t.mu.Lock()
	t.buf[t.head] = telemetryEntry{tool: clipToolName(tool), ms: round2(ms)}
	t.head = (t.head + 1) % telemetryRingSize
	if t.count < telemetryRingSize {
		t.count++
	}
	t.totalCalls++
	t.lastCallMS = round2(ms)
	t.mu.Unlock()
}

// Load restores persisted telemetry from path. Missing or corrupt/oversized JSON
// is ignored safely, leaving an empty 64-slot ring buffer.
func (t *MCPTelemetry) Load(path string) {
	if t == nil || path == "" {
		return
	}
	raw, err := os.ReadFile(path)
	if err != nil || len(raw) == 0 || len(raw) > maxTelemetryFileBytes {
		return
	}
	var p persistedTelemetry
	if err := json.Unmarshal(raw, &p); err != nil {
		return
	}
	entries := p.Entries
	if len(entries) > telemetryRingSize {
		entries = entries[len(entries)-telemetryRingSize:]
	}
	t.mu.Lock()
	t.buf = [telemetryRingSize]telemetryEntry{}
	t.head = 0
	t.count = 0
	for _, e := range entries {
		ms := e.MS
		if ms < 0 || math.IsNaN(ms) || math.IsInf(ms, 0) {
			ms = 0
		}
		t.buf[t.head] = telemetryEntry{tool: clipToolName(e.Tool), ms: round2(ms)}
		t.head = (t.head + 1) % telemetryRingSize
		t.count++
	}
	if p.TotalCalls < int64(t.count) {
		t.totalCalls = int64(t.count)
	} else {
		t.totalCalls = p.TotalCalls
	}
	last := p.LastCallMS
	if last < 0 || math.IsNaN(last) || math.IsInf(last, 0) {
		last = 0
	}
	t.lastCallMS = round2(last)
	t.mu.Unlock()
}

// Flush atomically persists the ring buffer (< 8 KiB) to path with Windows NTFS
// rename retry/fallback.
func (t *MCPTelemetry) Flush(path string) error {
	if t == nil || path == "" {
		return nil
	}
	t.mu.Lock()
	entries := make([]persistedTelemetryEntry, 0, t.count)
	start := (t.head - t.count + telemetryRingSize) % telemetryRingSize
	for i := 0; i < t.count; i++ {
		e := t.buf[(start+i)%telemetryRingSize]
		entries = append(entries, persistedTelemetryEntry{Tool: clipToolName(e.tool), MS: round2(e.ms)})
	}
	p := persistedTelemetry{
		TotalCalls: t.totalCalls,
		LastCallMS: round2(t.lastCallMS),
		Entries:    entries,
	}
	t.mu.Unlock()

	raw, err := json.Marshal(p)
	if err != nil {
		return err
	}
	for len(raw) > maxTelemetryFileBytes && len(p.Entries) > 0 {
		p.Entries = p.Entries[1:]
		raw, err = json.Marshal(p)
		if err != nil {
			return err
		}
	}
	if err := os.MkdirAll(filepath.Dir(path), 0o755); err != nil {
		return err
	}
	tmp := path + ".tmp"
	if err := os.WriteFile(tmp, raw, 0o644); err != nil {
		return err
	}
	var renameErr error
	for attempt := 0; attempt < 3; attempt++ {
		renameErr = os.Rename(tmp, path)
		if renameErr == nil {
			return nil
		}
		time.Sleep(20 * time.Millisecond)
	}
	// Windows NTFS fallback when destination handle briefly locks during rename.
	if werr := os.WriteFile(path, raw, 0o644); werr == nil {
		_ = os.Remove(tmp)
		return nil
	}
	_ = os.Remove(tmp)
	return renameErr
}

func percentileSorted(sorted []float64, p float64) float64 {
	n := len(sorted)
	if n == 0 {
		return 0
	}
	idx := int(math.Ceil(p*float64(n))) - 1
	if idx < 0 {
		idx = 0
	}
	if idx >= n {
		idx = n - 1
	}
	return sorted[idx]
}

// Snapshot returns latency percentiles over the last <=64 calls plus heap stats
// cached for 1s so polling /v1/status never triggers stop-the-world ReadMemStats spam.
func (t *MCPTelemetry) Snapshot() TelemetrySnapshot {
	snap := TelemetrySnapshot{
		RecentTools: []string{},
	}
	if t == nil {
		return snap
	}
	now := time.Now()
	t.mu.Lock()
	snap.TotalCalls = t.totalCalls
	snap.LastCallMS = round2(t.lastCallMS)

	n := t.count
	if n > 0 {
		lats := make([]float64, n)
		start := (t.head - n + telemetryRingSize) % telemetryRingSize
		recentLimit := n
		if recentLimit > 10 {
			recentLimit = 10
		}
		recent := make([]string, 0, recentLimit)
		for i := 0; i < n; i++ {
			e := t.buf[(start+i)%telemetryRingSize]
			lats[i] = e.ms
		}
		for i := 0; i < recentLimit; i++ {
			idx := (t.head - 1 - i + telemetryRingSize) % telemetryRingSize
			recent = append(recent, t.buf[idx].tool)
		}
		slices.Sort(lats)
		snap.P50MS = round2(percentileSorted(lats, 0.50))
		snap.P95MS = round2(percentileSorted(lats, 0.95))
		snap.MaxMS = round2(lats[n-1])
		snap.RecentTools = recent
	}

	if t.lastMemAt.IsZero() || now.Sub(t.lastMemAt) >= memStatsCacheTTL {
		var ms runtime.MemStats
		runtime.ReadMemStats(&ms)
		t.cachedHeapMB = round2(float64(ms.HeapAlloc) / (1024 * 1024))
		t.cachedSysMB = round2(float64(ms.Sys) / (1024 * 1024))
		t.lastMemAt = now
	}
	snap.HeapAllocMiB = t.cachedHeapMB
	snap.SysMiB = t.cachedSysMB
	t.mu.Unlock()
	return snap
}
