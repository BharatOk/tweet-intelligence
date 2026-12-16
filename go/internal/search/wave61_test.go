package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func setupWave61DB(t *testing.T, name string) *Engine {
	t.Helper()
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, name), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY, last_seen_at TEXT)`,
		`CREATE TABLE tweets (
			tweet_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT,
			clean_text TEXT, raw_text TEXT, ai_summary TEXT, ai_class TEXT,
			posted_at TEXT, posted_ts INTEGER, likes INTEGER DEFAULT 0
		)`,
		`CREATE TABLE articles (
			article_id TEXT PRIMARY KEY, title TEXT, author_handle TEXT,
			author_name TEXT, text TEXT, raw_text TEXT, ai_summary TEXT,
			published_ts INTEGER
		)`,
		`CREATE TABLE tweet_media (
			tweet_id TEXT NOT NULL, media_index INTEGER NOT NULL, media_type TEXT,
			remote_url TEXT, local_path TEXT, vision_summary TEXT, ocr_text TEXT, alt_text TEXT,
			PRIMARY KEY (tweet_id, media_index)
		)`,
		`CREATE TABLE youtube_channels (
			channel_id TEXT PRIMARY KEY, name TEXT, handle TEXT, enabled INTEGER DEFAULT 1
		)`,
		`CREATE TABLE videos (
			video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, url TEXT,
			duration_ms INTEGER, published_at TEXT, published_ts INTEGER, transcript_status TEXT
		)`,
		`CREATE TABLE transcripts (
			video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL,
			title TEXT, text TEXT, chunk_spans TEXT, topic_boxes TEXT,
			box_valid INTEGER DEFAULT 0, fetched_at TEXT,
			PRIMARY KEY (video_id, language, is_generated)
		)`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema %q: %v", s, err)
		}
	}
	EnsurePinsSchema(db)
	return &Engine{DB: db, DataDir: dir}
}

func TestWave61_CanonicalMixedCaseHandleConsistency(t *testing.T) {
	eng := setupWave61DB(t, "w61_handles.sqlite")
	now := time.Now().Unix()

	// Insert lowercase variant first so non-deterministic SQLite grouping would pick lowercase.
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('t1','mitchellkeller_','Mitchell Keller','Post one','Post one','Summary one','keep','2026-12-15T10:00:00Z',?,15)`, now-300)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('t2','@MitchellKeller_','Mitchell Keller','Post two','Post two','Summary two','keep','2026-12-15T11:00:00Z',?,25)`, now-200)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('t3','MitchellKeller_','Mitchell Keller','Post three','Post three','Summary three','keep','2026-12-15T12:00:00Z',?,35)`, now-100)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('t4','alllower','All Lower','Post four','Post four','Summary four','keep','2026-12-15T12:00:00Z',?,10)`, now-100)

	experts := eng.ListExperts(20)
	if !strings.Contains(experts, "  @MitchellKeller_ | Mitchell Keller | 3 |") {
		t.Fatalf("ListExperts did not emit canonical mixed-case handle @MitchellKeller_:\n%s", experts)
	}
	if strings.Contains(experts, "@mitchellkeller_") {
		t.Fatalf("ListExperts leaked lowercase @mitchellkeller_:\n%s", experts)
	}
	if !strings.Contains(experts, "  @alllower | All Lower | 1 |") {
		t.Fatalf("ListExperts missing fallback lowercase handle @alllower:\n%s", experts)
	}

	dossier := eng.ExpertDossier("mitchellkeller_", 0, 8)
	if !strings.Contains(dossier, "EXPERT DOSSIER: Mitchell Keller (@MitchellKeller_)") {
		t.Fatalf("ExpertDossier did not emit matching mixed-case @MitchellKeller_:\n%s", dossier)
	}
}

func TestWave61_ExpertDossierSignalWeightedRanking(t *testing.T) {
	now := time.Now().Unix()

	// Direct composite score sanity checks.
	playbookScore := dossierPostScore(120, 320, 0, now-15*86400, now)
	recentLongZeroLikes := dossierPostScore(0, 220, 0, now-3600, now)
	if playbookScore <= recentLongZeroLikes {
		t.Fatalf("expected 120-like playbook (%.2f) to outrank 0-like recent post (%.2f)", playbookScore, recentLongZeroLikes)
	}
	withVision := dossierPostScore(10, 120, 1, now-86400, now)
	withoutVision := dossierPostScore(10, 120, 0, now-86400, now)
	if withVision <= withoutVision {
		t.Fatalf("expected vision bonus to increase score (%.2f vs %.2f)", withVision, withoutVision)
	}

	eng := setupWave61DB(t, "w61_dossier_rank.sqlite")
	longPlaybook := "Full 2026 cold email deliverability architecture: split Google Workspace and Microsoft 365 tenant pools, cap 18 sends per inbox, rotate secondary domains every 45 days, and verify bounce rates daily before scaling outbound volume."
	longZeroLike := "Detailed breakdown of how we structure Clay waterfall enrichment across Prospeo, LeadMagic, and MillionVerifier so catch-all enterprise domains stay under 1.5% hard bounce rate across every outbound campaign."
	visionCaption := "Architecture diagram of our multi-inbox warmup and reply-triage routing pipeline."

	// 1. Brand-new 0-like throwaway (must fall into fallback and NOT appear).
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('tw_throw','@AlexOps','Alex Ops','Peace of mind as a service','Peace of mind as a service','','keep','2026-12-16T02:00:00Z',?,0)`, now-60)
	// 2. Short 0-like post with vision media (<60 chars rawLen -> must NOT qualify).
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('tw_short_vis','@AlexOps','Alex Ops','Check this out','Check this out','','keep','2026-12-16T01:30:00Z',?,0)`, now-1800)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweet_media VALUES ('tw_short_vis',0,'photo','','','Tiny meme screenshot','','')`)
	// 3. High-signal playbook (15 days old, 120 likes -> must rank #1).
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('tw_playbook','@AlexOps','Alex Ops',?,?,?,'keep','2026-12-01T10:00:00Z',?,120)`, longPlaybook, longPlaybook, "Deliverability tenant pool playbook", now-15*86400)
	// 4. Recent substantive 0-like post (rawLen >= 180 -> qualifies).
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('tw_long0','@AlexOps','Alex Ops',?,?,?,'keep','2026-12-16T00:00:00Z',?,0)`, longZeroLike, longZeroLike, "Clay waterfall bounce control breakdown", now-7200)
	// 5. Recent vision post (vc > 0 && rawLen >= 60 -> qualifies).
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('tw_vis','@AlexOps','Alex Ops',?,?,?,'keep','2026-12-15T23:00:00Z',?,1)`, visionCaption, visionCaption, "Multi-inbox warmup routing diagram", now-10800)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweet_media VALUES ('tw_vis',0,'photo','','','Flowchart of multi-inbox warmup and reply triage','','')`)

	out := eng.ExpertDossier("@AlexOps", 0, 5)
	if strings.Contains(out, "Peace of mind as a service") || strings.Contains(out, "tweet:tw_throw") {
		t.Fatalf("ExpertDossier leaked 0-like throwaway into Top & Recent X Posts:\n%s", out)
	}
	topSection := out
	if i := strings.Index(out, "== Top & Recent X Posts =="); i >= 0 {
		topSection = out[i:]
		if j := strings.Index(topSection, "== Visual"); j >= 0 {
			topSection = topSection[:j]
		}
	}
	if strings.Contains(topSection, "tweet:tw_short_vis") {
		t.Fatalf("ExpertDossier leaked <60-char 0-like vision post into Top & Recent X Posts:\n%s", out)
	}
	idxPlaybook := strings.Index(out, "tweet:tw_playbook")
	idxVis := strings.Index(out, "tweet:tw_vis")
	idxLong0 := strings.Index(out, "tweet:tw_long0")
	if idxPlaybook < 0 || idxVis < 0 || idxLong0 < 0 {
		t.Fatalf("ExpertDossier missing expected qualifying posts:\n%s", out)
	}
	if idxPlaybook > idxLong0 || idxPlaybook > idxVis {
		t.Fatalf("expected high-signal playbook to rank #1 above lower-signal recent posts:\n%s", out)
	}
}

func TestWave61_PullTopicBoxTitleAndSummaryHeader(t *testing.T) {
	eng := setupWave61DB(t, "w61_pull_box.sqlite")
	now := time.Now().Unix()

	_, _ = eng.DB.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch1','Growth Engine X','@ericnowoslawski',1)`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO videos VALUES ('vid61','ch1','Cold Email Infra 2026','https://www.youtube.com/watch?v=vid61',900000,'2026-12-15T10:00:00Z',?,'complete')`, now-3600)

	spansJSON := `[
		{"start_ms":10000,"end_ms":40000,"text":"Split your Microsoft and Google tenant pools before ramping."},
		{"start_ms":45000,"end_ms":75000,"text":"Run Prospeo first, then LeadMagic, then MillionVerifier."},
		{"start_ms":80000,"end_ms":110000,"text":"Track positive reply rate separately from total reply rate."}
	]`
	boxesJSON := `{"boxes":[
		{"id":"b1","title":"Dedicated Microsoft Warmup Pools","summary":"Step-by-step DNS rotation and ramp cadence for 94% inbox placement.","description":"Legacy b1 desc","chunks":[0]},
		{"id":"b2","description":"Clay Waterfall Enrichment Order","chunks":[1]},
		{"id":"b3","title":"Reply Rate Diagnostics","summary":"reply rate diagnostics","chunks":[2]}
	]}`
	_, _ = eng.DB.ExecArgs(`INSERT INTO transcripts VALUES ('vid61','en',0,'Cold Email Infra 2026','full transcript text',?,?,1,'2026-12-15T12:00:00Z')`, spansJSON, boxesJSON)

	// Case 1: Box with Title + distinct Summary.
	_, body1, _, _, err := eng.renderPullRef("youtube:vid61@box:b1", map[string]bool{})
	if err != nil {
		t.Fatalf("renderPullRef b1 error: %v", err)
	}
	wantPrefix1 := "Topic Box [b1]: Dedicated Microsoft Warmup Pools\nSummary: Step-by-step DNS rotation and ramp cadence for 94% inbox placement.\n"
	if !strings.HasPrefix(body1, wantPrefix1) {
		t.Fatalf("b1 body missing Title+Summary header before chunks:\ngot:\n%s\nwant prefix:\n%s", body1, wantPrefix1)
	}
	if !strings.Contains(body1, "Split your Microsoft and Google tenant pools") {
		t.Fatalf("b1 body missing verbatim transcript chunk:\n%s", body1)
	}

	// Case 2: Legacy box with Description only (no Title or Summary).
	_, body2, _, _, err := eng.renderPullRef("youtube:vid61@box:b2", map[string]bool{})
	if err != nil {
		t.Fatalf("renderPullRef b2 error: %v", err)
	}
	wantPrefix2 := "Topic Box [b2]: Clay Waterfall Enrichment Order\n"
	if !strings.HasPrefix(body2, wantPrefix2) {
		t.Fatalf("b2 body missing Description fallback header:\ngot:\n%s\nwant prefix:\n%s", body2, wantPrefix2)
	}
	if strings.Contains(body2, "Summary:") {
		t.Fatalf("b2 body should not emit Summary when empty:\n%s", body2)
	}

	// Case 3: Box where Summary matches Title case-insensitively (should not duplicate).
	_, body3, _, _, err := eng.renderPullRef("youtube:vid61@box:b3", map[string]bool{})
	if err != nil {
		t.Fatalf("renderPullRef b3 error: %v", err)
	}
	if !strings.HasPrefix(body3, "Topic Box [b3]: Reply Rate Diagnostics\n") {
		t.Fatalf("b3 body missing Title header:\n%s", body3)
	}
	if strings.Contains(body3, "Summary:") {
		t.Fatalf("b3 body emitted duplicate Summary matching Title:\n%s", body3)
	}
}

func TestWave61_TruncateOneLineWordBoundaryAndPunctuationTrim(t *testing.T) {
	// Long word after an early space must snap to word boundary, never cut mid-word.
	got := truncateOneLine("Hi supercalifragilisticexpialidocious world", 20)
	if got != "Hi…" {
		t.Fatalf("expected clean word-boundary snap 'Hi…', got %q", got)
	}

	// Trailing punctuation before the word boundary must be trimmed cleanly.
	gotPunct := truncateOneLine("Cold email, deliverability, and outbound systems", 13)
	if gotPunct != "Cold email…" {
		t.Fatalf("expected trimmed punctuation 'Cold email…', got %q", gotPunct)
	}

	// Multi-byte UTF-8 rune safety.
	gotUTF8 := truncateOneLine("🚀 Launch cold email campaigns cleanly", 14)
	if gotUTF8 != "🚀 Launch…" {
		t.Fatalf("expected intact UTF-8 word boundary '🚀 Launch…', got %q", gotUTF8)
	}

	// Short strings and whitespace collapsing remain untouched without ellipsis.
	if short := truncateOneLine("  Keep   it   clean  ", 40); short != "Keep it clean" {
		t.Fatalf("unexpected short result %q", short)
	}
}
