package mcp

import (
	"math"
	"runtime"
	"slices"
	"sync"
	"time"
)

const (
	telemetryRingSize = 64
	memStatsCacheTTL  = time.Second
)

type telemetryEntry struct {
	tool string
	ms   float64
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
	t.buf[t.head] = telemetryEntry{tool: tool, ms: ms}
	t.head = (t.head + 1) % telemetryRingSize
	if t.count < telemetryRingSize {
		t.count++
	}
	t.totalCalls++
	t.lastCallMS = ms
	t.mu.Unlock()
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
