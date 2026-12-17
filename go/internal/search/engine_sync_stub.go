//go:build ti_mcp

package search

import "time"

// SyncCloud is unavailable in the stdio-only ti-mcp binary (no net/http by design).
func (e *Engine) SyncCloud(feedURL, feedPath string) (map[string]any, error) {
	src := feedURL
	if src == "" {
		src = feedPath
	}
	return map[string]any{
		"fetched": 0, "skipped_existing": 0, "saved": 0, "updated": 0,
		"elapsed_ms": float64(0), "source_url": src,
		"error": "sync-cloud unavailable in ti-mcp (stdio-only binary)",
	}, nil
}

var _ = time.Now

func (e *Engine) SyncBookmarksFeed(feedURL, feedPath string) map[string]any {
	return map[string]any{"fetched": 0, "saved": 0, "updated": 0, "media_upserted": 0}
}

func (e *Engine) SyncLinkedInFeed(feedURL, feedPath string) map[string]any {
	return map[string]any{"fetched": 0, "saved": 0, "media_upserted": 0}
}
