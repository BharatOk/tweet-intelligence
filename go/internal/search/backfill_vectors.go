package search

import (
	"encoding/json"
	"fmt"
	"path/filepath"
	"runtime"
	"runtime/debug"
	"strings"
	"time"

	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/sqlite"
)

type backfillSpan struct {
	ChunkIndex int    `json:"chunk_index"`
	Text       string `json:"text"`
	StartMs    int64  `json:"start_ms"`
	EndMs      int64  `json:"end_ms"`
}

type missingTweetRow struct {
	tweetID  string
	authorID string
	dateTS   int64
	text     string
}

type missingArticleRow struct {
	articleID string
	authorID  string
	dateTS    int64
	text      string
}

type missingYTVideo struct {
	videoID      string
	language     string
	isGen        bool
	authorID     string
	dateTS       int64
	missingSpans []backfillSpan
}

// BackfillVectors scans SQLite for complete watchlist tweets and complete
// enabled YouTube transcripts that are missing from BOTH chunk_meta and
// extra_vecs, and (when dryRun is false) embeds up to limit items into
// extra_vecs using local INT8 MiniLM. Direct SQLite path (no IVF16 load) keeps
// Peak WS well under 50 MiB.
func BackfillVectors(dataDir string, limit int, dryRun bool) (map[string]any, error) {
	return backfillVectorsWithEmbedder(dataDir, limit, dryRun, nil)
}

const (
	// BackfillVectorsMaxLimit caps per-run embedding work so a single invocation
	// never stalls MCP/health or bloats >50 MiB RAM.
	BackfillVectorsMaxLimit   = 500
	BackfillVectorsYieldEvery = 25
)

// BackfillVectorsMaxDuration caps wall-clock time per backfill-vectors run.
var BackfillVectorsMaxDuration = 4 * time.Minute

func backfillVectorsWithEmbedder(dataDir string, limit int, dryRun bool, embedFn func(string) ([]float32, bool)) (map[string]any, error) {
	started := time.Now()
	if limit <= 0 {
		limit = 200
	}
	if limit > BackfillVectorsMaxLimit {
		limit = BackfillVectorsMaxLimit
	}
	dbPath := filepath.Join(dataDir, "ti.sqlite")
	db, err := sqlite.Open(dbPath, dryRun)
	if err != nil {
		return nil, fmt.Errorf("open db: %w", err)
	}
	defer db.Close()

	hasExtraVecs := false
	if !dryRun {
		_, _ = db.ExecArgs(`CREATE TABLE IF NOT EXISTS extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB NOT NULL)`)
		hasExtraVecs = true
	} else {
		_ = db.Query("SELECT 1 FROM sqlite_master WHERE type='table' AND name='extra_vecs' LIMIT 1", func(st *sqlite.Stmt) error {
			hasExtraVecs = true
			return nil
		})
	}

	// Check whether chunk_meta exists (some minimal test DBs may omit it).
	hasChunkMeta := false
	_ = db.Query("SELECT 1 FROM sqlite_master WHERE type='table' AND name='chunk_meta' LIMIT 1", func(st *sqlite.Stmt) error {
		hasChunkMeta = true
		return nil
	})
	hasChunkUsable := false
	if hasChunkMeta {
		_ = db.Query("PRAGMA table_info(chunk_meta)", func(st *sqlite.Stmt) error {
			if st.ColumnText(1) == "usable" {
				hasChunkUsable = true
			}
			return nil
		})
	}

	// 1. Find complete tweets missing usable vectors from BOTH chunk_meta and extra_vecs.
	// Loop 26: watchlist gate removed — ALL complete non-empty tweets are eligible
	// (ad/story exclusions below retained). The old wlCond stranded 60 non-watchlist
	// complete tweets with no vector in either store.
	var wlCount int64
	_ = db.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error {
		wlCount = st.ColumnInt64(0)
		return nil
	})
	// Wave 93E: bookmarked tweets count as watchlist; guard the column so minimal
	// test schemas without is_bookmarked keep working.
	hasBmCol := false
	_ = db.Query(`SELECT COUNT(*) FROM pragma_table_info('tweets') WHERE name='is_bookmarked'`, func(st *sqlite.Stmt) error {
		hasBmCol = st.ColumnInt64(0) > 0
		return nil
	})
	bmOr := ""
	if hasBmCol {
		bmOr = " OR COALESCE(t.is_bookmarked,0)=1"
	}
	// Loop 26: wlCond intentionally empty (watchlist restriction removed). bmOr still
	// exempts bookmarked ad/story tweets from the ai_class exclusion below (Wave 93E).
	wlCond := ""
	_ = wlCount
	chunkTweetGuard := ""
	if hasChunkMeta {
		if hasChunkUsable {
			chunkTweetGuard = " AND NOT EXISTS (SELECT 1 FROM chunk_meta cm WHERE cm.kind='tweet' AND cm.source = 'tweet:' || t.tweet_id AND COALESCE(cm.usable,1)=1)"
		} else {
			chunkTweetGuard = " AND NOT EXISTS (SELECT 1 FROM chunk_meta cm WHERE cm.kind='tweet' AND cm.source = 'tweet:' || t.tweet_id)"
		}
	}
	extraTweetGuard := ""
	if hasExtraVecs {
		extraTweetGuard = " AND NOT EXISTS (SELECT 1 FROM extra_vecs ev WHERE ev.kind='tweet' AND ev.source = 'tweet:' || t.tweet_id)"
	}
	var missingTweets []missingTweetRow
	if qErr := db.Query(`SELECT t.tweet_id, COALESCE(t.author_id,''), COALESCE(t.posted_ts,0),
			COALESCE(NULLIF(t.clean_text,''), t.raw_text, '')
		FROM tweets t
		WHERE t.content_state='complete'
		  AND (COALESCE(t.ai_class,'') NOT IN ('ad','story')`+bmOr+`)
		  AND length(trim(COALESCE(NULLIF(t.clean_text,''), t.raw_text, ''))) > 0`+wlCond+chunkTweetGuard+extraTweetGuard+`
		ORDER BY COALESCE(t.posted_ts,0) DESC, t.tweet_id DESC`, func(st *sqlite.Stmt) error {
		missingTweets = append(missingTweets, missingTweetRow{
			tweetID:  st.ColumnText(0),
			authorID: st.ColumnText(1),
			dateTS:   st.ColumnInt64(2),
			text:     st.ColumnText(3),
		})
		return nil
	}); qErr != nil {
		return nil, fmt.Errorf("query missing tweets: %w", qErr)
	}

	// 2. Find complete enabled YouTube transcripts whose spans are missing from
	// BOTH chunk_meta (kind='youtube') and extra_vecs (kind='youtube').
	// Normalize youtube source keys to lowercase for True/true parity between
	// Python-exported chunk_meta and Go-written extra_vecs.
	chunkYTSpans := make(map[string]bool)
	chunkYTBases := make(map[string]bool)
	if hasChunkMeta {
		_ = db.Query("SELECT source, idx FROM chunk_meta WHERE kind='youtube'", func(st *sqlite.Stmt) error {
			src := strings.ToLower(strings.TrimSpace(st.ColumnText(0)))
			idx := int(st.ColumnInt64(1))
			if src != "" {
				chunkYTSpans[fmt.Sprintf("%s#%d", src, idx)] = true
				chunkYTBases[src] = true
			}
			return nil
		})
	}
	extraYTSources := make(map[string]bool)
	if hasExtraVecs {
		_ = db.Query("SELECT source FROM extra_vecs WHERE kind='youtube'", func(st *sqlite.Stmt) error {
			src := strings.ToLower(strings.TrimSpace(st.ColumnText(0)))
			if src != "" {
				extraYTSources[src] = true
			}
			return nil
		})
	}

	var missingYTVideos []missingYTVideo
	totalMissingYTSpans := 0
	if qErr := db.Query(`SELECT t.video_id, t.language, t.is_generated, COALESCE(t.chunk_spans,''), COALESCE(t.text,''),
			COALESCE(NULLIF(y.author_id,''), v.channel_id, ''), COALESCE(v.published_ts, t.fetched_ts, 0)
		FROM transcripts t
		JOIN videos v ON v.video_id = t.video_id
		JOIN youtube_channels y ON y.channel_id = v.channel_id
		WHERE COALESCE(t.content_state,'complete')='complete'
		  AND COALESCE(y.enabled, 0) = 1
		ORDER BY COALESCE(v.published_ts, t.fetched_ts, 0) DESC, t.video_id ASC`, func(st *sqlite.Stmt) error {
		vid := st.ColumnText(0)
		lang := st.ColumnText(1)
		isGen := st.ColumnInt64(2) != 0
		spansRaw := st.ColumnText(3)
		fullText := strings.TrimSpace(st.ColumnText(4))
		authorID := st.ColumnText(5)
		dateTS := st.ColumnInt64(6)

		var spans []backfillSpan
		if strings.TrimSpace(spansRaw) != "" {
			_ = json.Unmarshal([]byte(spansRaw), &spans)
		}
		if len(spans) == 0 && fullText != "" {
			spans = []backfillSpan{{ChunkIndex: 0, Text: fullText}}
		}
		if len(spans) == 0 {
			return nil
		}

		baseKey := strings.ToLower(fmt.Sprintf("youtube:%s:%s:%v", vid, lang, isGen))
		var miss []backfillSpan
		for i, sp := range spans {
			txt := strings.TrimSpace(sp.Text)
			if txt == "" {
				continue
			}
			if sp.ChunkIndex == 0 && i > 0 {
				sp.ChunkIndex = i
			}
			spanKey := fmt.Sprintf("%s#%d", baseKey, sp.ChunkIndex)
			if chunkYTSpans[spanKey] || extraYTSources[spanKey] || extraYTSources[baseKey] {
				continue
			}
			// If chunk_meta covers this transcript without matching idx (e.g., whole-video fallback),
			// check whether chunk_meta had any chunks for this base when spans was synthesized.
			if len(spans) == 1 && strings.TrimSpace(spansRaw) == "" && chunkYTBases[baseKey] {
				continue
			}
			sp.Text = txt
			miss = append(miss, sp)
		}
		if len(miss) > 0 {
			missingYTVideos = append(missingYTVideos, missingYTVideo{
				videoID:      vid,
				language:     lang,
				isGen:        isGen,
				authorID:     authorID,
				dateTS:       dateTS,
				missingSpans: miss,
			})
			totalMissingYTSpans += len(miss)
		}
		return nil
	}); qErr != nil {
		return nil, fmt.Errorf("query missing youtube transcripts: %w", qErr)
	}

	// 3. Find complete articles missing vectors from BOTH chunk_meta and extra_vecs.
	var missingArticles []missingArticleRow
	artChunkGuard := ""
	if hasChunkMeta {
		if hasChunkUsable {
			artChunkGuard = " AND NOT EXISTS (SELECT 1 FROM chunk_meta cm WHERE cm.kind='article' AND cm.source = 'article:' || a.article_id AND COALESCE(cm.usable,1)=1)"
		} else {
			artChunkGuard = " AND NOT EXISTS (SELECT 1 FROM chunk_meta cm WHERE cm.kind='article' AND cm.source = 'article:' || a.article_id)"
		}
	}
	artExtraGuard := ""
	if hasExtraVecs {
		artExtraGuard = " AND NOT EXISTS (SELECT 1 FROM extra_vecs ev WHERE ev.kind='article' AND ev.source = 'article:' || a.article_id)"
	}
	// Loop 26: watchlist restriction removed for articles too (4 complete articles stranded).
	artWlCond := ""
	hasArticles := false
	_ = db.Query("SELECT 1 FROM sqlite_master WHERE type='table' AND name='articles' LIMIT 1", func(st *sqlite.Stmt) error {
		hasArticles = true
		return nil
	})
	if hasArticles {
		if qErr := db.Query(`SELECT a.article_id, COALESCE(a.author_id,''), COALESCE(a.published_ts,0),
				trim(COALESCE(a.title,'') || char(10) || COALESCE(NULLIF(a.text,''), NULLIF(a.raw_text,''), ''))
			FROM articles a
			WHERE COALESCE(a.content_state,'complete')='complete'
			  AND length(trim(COALESCE(NULLIF(a.text,''), NULLIF(a.raw_text,''), a.title, ''))) > 0`+artWlCond+artChunkGuard+artExtraGuard+`
			ORDER BY COALESCE(a.published_ts,0) DESC, a.article_id DESC`, func(st *sqlite.Stmt) error {
			missingArticles = append(missingArticles, missingArticleRow{
				articleID: st.ColumnText(0),
				authorID:  st.ColumnText(1),
				dateTS:    st.ColumnInt64(2),
				text:      st.ColumnText(3),
			})
			return nil
		}); qErr != nil {
			return nil, fmt.Errorf("query missing articles: %w", qErr)
		}
	}

	if dryRun {
		return map[string]any{
			"dry_run":                  true,
			"limit":                    limit,
			"missing_tweets":           len(missingTweets),
			"missing_articles":         len(missingArticles),
			"missing_youtube_videos":   len(missingYTVideos),
			"missing_youtube_spans":    totalMissingYTSpans,
			"embedded_tweets":          0,
			"embedded_articles":        0,
			"embedded_youtube_spans":   0,
			"remaining_tweets":         len(missingTweets),
			"remaining_articles":       len(missingArticles),
			"remaining_youtube_videos": len(missingYTVideos),
			"remaining_youtube_spans":  totalMissingYTSpans,
			"elapsed_ms":               float64(time.Since(started).Milliseconds()),
		}, nil
	}

	if len(missingTweets) == 0 && len(missingArticles) == 0 && totalMissingYTSpans == 0 {
		return map[string]any{
			"dry_run":                  false,
			"limit":                    limit,
			"missing_tweets":           0,
			"missing_articles":         0,
			"missing_youtube_videos":   0,
			"missing_youtube_spans":    0,
			"embedded_tweets":          0,
			"embedded_articles":        0,
			"embedded_youtube_spans":   0,
			"remaining_tweets":         0,
			"remaining_articles":       0,
			"remaining_youtube_videos": 0,
			"remaining_youtube_spans":  0,
			"elapsed_ms":               float64(time.Since(started).Milliseconds()),
		}, nil
	}

	// Load MiniLM once when no test embedder is injected.
	var mlm *embed.MiniLM8
	if embedFn == nil {
		modelPath := filepath.Join(dataDir, "models", "minilm_l6_int8.bin")
		loaded, lerr := embed.LoadMiniLM8(modelPath, 0)
		if lerr != nil {
			return nil, fmt.Errorf("load minilm model: %w", lerr)
		}
		mlm = loaded
		defer func() {
			mlm = nil
			runtime.GC()
			debug.FreeOSMemory()
		}()
		embedFn = func(text string) ([]float32, bool) {
			if strings.TrimSpace(text) == "" {
				return nil, false
			}
			if len(text) > 2048 {
				text = clipRunes(text, 2048)
			}
			vec := mlm.Embed(text)
			if len(vec) != embed.Dim {
				return nil, false
			}
			return vec, true
		}
	}

	budget := limit
	embeddedTweets := 0
	embeddedYTSpans := 0
	completedYTVideos := 0
	embeddedTotal := 0
	yields := 0
	timedOut := false
	maybeYield := func() {
		embeddedTotal++
		if embeddedTotal%BackfillVectorsYieldEvery == 0 {
			runtime.GC()
			debug.FreeOSMemory()
			time.Sleep(15 * time.Millisecond)
			yields++
		}
	}
	budgetExhausted := func() bool {
		if budget <= 0 {
			return true
		}
		if BackfillVectorsMaxDuration > 0 && time.Since(started) >= BackfillVectorsMaxDuration {
			timedOut = true
			return true
		}
		return false
	}

	// Embed missing tweets up to budget.
	for _, tw := range missingTweets {
		if budgetExhausted() {
			break
		}
		txt := strings.TrimSpace(tw.text)
		if extra := TweetMediaFTSText(db, tw.tweetID); extra != "" {
			txt = strings.TrimSpace(txt + "\n" + extra)
		}
		vec, ok := embedFn(txt)
		if !ok || len(vec) != embed.Dim {
			continue
		}
		var pts any
		if tw.dateTS > 0 {
			pts = tw.dateTS
		}
		if _, werr := db.ExecArgs(
			"INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
			"tweet:"+tw.tweetID, "tweet", tw.authorID, pts, embed.EncodeVec(vec),
		); werr != nil {
			continue
		}
		_, _ = db.ExecArgs("UPDATE tweets SET model_name='all-MiniLM-L6-v2' WHERE tweet_id=?", tw.tweetID)
		embeddedTweets++
		budget--
		maybeYield()
	}

	// Embed missing YouTube spans with remaining budget; stamp model_name ONLY
	// when all spans for that transcript are embedded.
	for _, yt := range missingYTVideos {
		if budgetExhausted() {
			break
		}
		embeddedForVideo := 0
		for _, sp := range yt.missingSpans {
			if budgetExhausted() {
				break
			}
			vec, ok := embedFn(sp.Text)
			if !ok || len(vec) != embed.Dim {
				continue
			}
			srcKey := fmt.Sprintf("youtube:%s:%s:%v#%d", yt.videoID, yt.language, yt.isGen, sp.ChunkIndex)
			var pts any
			if yt.dateTS > 0 {
				pts = yt.dateTS
			}
			if _, werr := db.ExecArgs(
				"INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
				srcKey, "youtube", yt.authorID, pts, embed.EncodeVec(vec),
			); werr != nil {
				continue
			}
			embeddedForVideo++
			embeddedYTSpans++
			budget--
			maybeYield()
		}
		if embeddedForVideo == len(yt.missingSpans) {
			isGenInt := 0
			if yt.isGen {
				isGenInt = 1
			}
			_, _ = db.ExecArgs(
				"UPDATE transcripts SET model_name='all-MiniLM-L6-v2' WHERE video_id=? AND language=? AND is_generated=?",
				yt.videoID, yt.language, isGenInt,
			)
			completedYTVideos++
		}
	}

	// Embed missing articles with remaining budget.
	embeddedArticles := 0
	for _, art := range missingArticles {
		if budgetExhausted() {
			break
		}
		txt := strings.TrimSpace(art.text)
		vec, ok := embedFn(txt)
		if !ok || len(vec) != embed.Dim {
			continue
		}
		var pts any
		if art.dateTS > 0 {
			pts = art.dateTS
		}
		if _, werr := db.ExecArgs(
			"INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
			"article:"+art.articleID, "article", art.authorID, pts, embed.EncodeVec(vec),
		); werr != nil {
			continue
		}
		_, _ = db.ExecArgs("UPDATE articles SET model_name='all-MiniLM-L6-v2' WHERE article_id=?", art.articleID)
		embeddedArticles++
		budget--
		maybeYield()
	}
	if embeddedTotal > 0 {
		_ = db.CheckpointTruncate()
	}

	remainingTweets := len(missingTweets) - embeddedTweets
	remainingArticles := len(missingArticles) - embeddedArticles
	remainingYTVideos := len(missingYTVideos) - completedYTVideos
	remainingYTSpans := totalMissingYTSpans - embeddedYTSpans

	return map[string]any{
		"dry_run":                  false,
		"limit":                    limit,
		"missing_tweets":           len(missingTweets),
		"missing_articles":         len(missingArticles),
		"missing_youtube_videos":   len(missingYTVideos),
		"missing_youtube_spans":    totalMissingYTSpans,
		"embedded_tweets":          embeddedTweets,
		"embedded_articles":        embeddedArticles,
		"embedded_youtube_spans":   embeddedYTSpans,
		"remaining_tweets":         remainingTweets,
		"remaining_articles":       remainingArticles,
		"remaining_youtube_videos": remainingYTVideos,
		"remaining_youtube_spans":  remainingYTSpans,
		"timed_out":                timedOut,
		"yields":                   yields,
		"elapsed_ms":               float64(time.Since(started).Milliseconds()),
	}, nil
}
