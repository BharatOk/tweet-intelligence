package search

import (
	"fmt"
	"path/filepath"
	"strconv"
	"strings"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// Twitter Snowflake epoch: 2010-11-04T01:42:54.657Z.
const twitterEpochMS int64 = 1288834974657

// SnowflakeTime derives the exact UTC creation timestamp from a 64-bit Twitter/X
// Snowflake tweet ID without any network call. Returns (zero, false) for
// non-numeric or pre-Snowflake sequential IDs.
func SnowflakeTime(tweetID string) (time.Time, bool) {
	idStr := strings.TrimSpace(tweetID)
	if len(idStr) < 15 || len(idStr) > 20 {
		return time.Time{}, false
	}
	id, err := strconv.ParseUint(idStr, 10, 64)
	if err != nil {
		return time.Time{}, false
	}
	unixMS := int64(id>>22) + twitterEpochMS
	t := time.UnixMilli(unixMS).UTC()
	if t.Year() < 2010 || t.Year() > 2035 {
		return time.Time{}, false
	}
	return t, true
}

// BackfillPostedDates scans tweets with missing posted_at / posted_ts and fills
// them deterministically from their 64-bit Snowflake tweet_id in one SQLite
// transaction. Direct-SQLite path (no IVF/embedder load) keeps Peak WS < 20 MiB.
func BackfillPostedDates(dataDir string) (map[string]any, error) {
	started := time.Now()
	dbPath := filepath.Join(dataDir, "ti.sqlite")
	db, err := sqlite.Open(dbPath, false)
	if err != nil {
		return nil, fmt.Errorf("open sqlite %s: %w", dbPath, err)
	}
	defer db.Close()

	type cand struct {
		id string
	}
	var cands []cand
	if err := db.Query(
		`SELECT tweet_id FROM tweets
		 WHERE posted_at IS NULL OR TRIM(COALESCE(posted_at,''))='' OR posted_ts IS NULL OR posted_ts=0`,
		func(st *sqlite.Stmt) error {
			cands = append(cands, cand{id: st.ColumnText(0)})
			return nil
		},
	); err != nil {
		return nil, fmt.Errorf("query null posted_at tweets: %w", err)
	}

	updated := 0
	skipped := 0
	if len(cands) > 0 {
		_ = db.Exec("BEGIN IMMEDIATE")
		for _, c := range cands {
			t, ok := SnowflakeTime(c.id)
			if !ok {
				skipped++
				continue
			}
			iso := t.Format(time.RFC3339)
			ts := t.Unix()
			if _, err := db.ExecArgs(
				`UPDATE tweets SET posted_at=?, posted_ts=? WHERE tweet_id=?`,
				iso, ts, c.id,
			); err == nil {
				updated++
				_, _ = db.ExecArgs(
					`UPDATE extra_vecs SET date_ts=? WHERE source=? AND (date_ts IS NULL OR date_ts=0)`,
					ts, "tweet:"+c.id,
				)
			} else {
				skipped++
			}
		}
		_ = db.Exec("COMMIT")
	}

	var hasChunkMeta int64
	_ = db.Query(`SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='chunk_meta'`, func(st *sqlite.Stmt) error {
		hasChunkMeta = st.ColumnInt64(0)
		return nil
	})
	var chunkMetaDatesUpdated int64
	if hasChunkMeta > 0 {
		if n, uerr := db.ExecArgs(`UPDATE chunk_meta
			SET date_ts = (SELECT t.posted_ts FROM tweets t WHERE chunk_meta.source = 'tweet:'||t.tweet_id LIMIT 1)
			WHERE source LIKE 'tweet:%' AND (date_ts IS NULL OR date_ts <= 0)
			  AND EXISTS (SELECT 1 FROM tweets t WHERE chunk_meta.source = 'tweet:'||t.tweet_id AND COALESCE(t.posted_ts, 0) > 0)`); uerr == nil {
			chunkMetaDatesUpdated += int64(n)
		}
		if n, uerr := db.ExecArgs(`UPDATE chunk_meta
			SET date_ts = (SELECT t.posted_ts FROM tweets t WHERE t.tweet_id = (CASE WHEN instr(substr(chunk_meta.source, 10), ':') > 0 AND (instr(substr(chunk_meta.source, 10), '|') = 0 OR instr(substr(chunk_meta.source, 10), ':') < instr(substr(chunk_meta.source, 10), '|')) THEN substr(substr(chunk_meta.source, 10), 1, instr(substr(chunk_meta.source, 10), ':') - 1) WHEN instr(substr(chunk_meta.source, 10), '|') > 0 THEN substr(substr(chunk_meta.source, 10), 1, instr(substr(chunk_meta.source, 10), '|') - 1) ELSE substr(chunk_meta.source, 10) END) LIMIT 1)
			WHERE source LIKE 'ai|tweet:%' AND (date_ts IS NULL OR date_ts <= 0)
			  AND EXISTS (SELECT 1 FROM tweets t WHERE t.tweet_id = (CASE WHEN instr(substr(chunk_meta.source, 10), ':') > 0 AND (instr(substr(chunk_meta.source, 10), '|') = 0 OR instr(substr(chunk_meta.source, 10), ':') < instr(substr(chunk_meta.source, 10), '|')) THEN substr(substr(chunk_meta.source, 10), 1, instr(substr(chunk_meta.source, 10), ':') - 1) WHEN instr(substr(chunk_meta.source, 10), '|') > 0 THEN substr(substr(chunk_meta.source, 10), 1, instr(substr(chunk_meta.source, 10), '|') - 1) ELSE substr(chunk_meta.source, 10) END) AND COALESCE(t.posted_ts, 0) > 0)`); uerr == nil {
			chunkMetaDatesUpdated += int64(n)
		}
	}

	var remaining int64
	_ = db.Query(
		`SELECT COUNT(*) FROM tweets WHERE posted_at IS NULL OR TRIM(COALESCE(posted_at,''))='' OR posted_ts IS NULL OR posted_ts=0`,
		func(st *sqlite.Stmt) error {
			remaining = st.ColumnInt64(0)
			return nil
		},
	)

	return map[string]any{
		"scanned":                     len(cands),
		"updated":                     updated,
		"skipped":                     skipped,
		"chunk_meta_dates_backfilled": chunkMetaDatesUpdated,
		"remaining_null":              remaining,
		"elapsed_ms":                  float64(time.Since(started).Milliseconds()),
	}, nil
}
