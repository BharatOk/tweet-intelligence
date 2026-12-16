package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func setupWave47DB(t *testing.T, name string) *Engine {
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
			posted_ts INTEGER, likes INTEGER DEFAULT 0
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
			video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT,
			duration_ms INTEGER, published_ts INTEGER, transcript_status TEXT
		)`,
		`CREATE TABLE transcripts (
			video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL,
			text TEXT, topic_boxes TEXT, box_valid INTEGER DEFAULT 0, content_state TEXT,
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

func TestWave47_WeeklyPulseTopicBoxesVisionAndCrossPlatform(t *testing.T) {
	eng := setupWave47DB(t, "w47_pulse.sqlite")
	now := time.Now().Unix()
	recent := now - 3600

	_, _ = eng.DB.ExecArgs(`INSERT INTO watchlist(handle,last_seen_at) VALUES ('ENowoslawski','2026-12-15T00:00:00Z')`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('tw1','@ENowoslawski','Eric Nowoslawski','Cold email deliverability stack with Clay waterfall enrichment','raw','Clay waterfall deliverability','keep',?,140)`, recent)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('tw_story','@ENowoslawski','Eric Nowoslawski','Quick dashboard screenshot','raw','','keep',?,80)`, recent)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('tw_ad','@ENowoslawski','Eric Nowoslawski','Promo ad screenshot','raw','','ad',?,10)`, recent)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweet_media VALUES ('tw_story',0,'photo','','C:\m\story.jpg','Inbox placement chart hitting 94% on dedicated Microsoft pools','','')`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweet_media VALUES ('tw_ad',0,'photo','','C:\m\ad.jpg','Buy my course 50% off banner','','')`)

	_, _ = eng.DB.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch_eric','Growth Engine X','@ericnowoslawski',1)`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO videos VALUES ('vid_eric','ch_eric','Clay Waterfall Masterclass',900000,?,'complete')`, recent)
	_, _ = eng.DB.ExecArgs(`INSERT INTO transcripts VALUES ('vid_eric','en',0,'Clay waterfall enrichment and deliverability','{"boxes":[{"id":"b1","description":"Waterfall enrichment order for 85% valid emails","chunks":[0,1]},{"id":"b2","description":"Dedicated domain warmup pools","chunks":[2,3]},{"id":"b3","description":"Outro","unclassified":true,"chunks":[4]}]}',1,'complete')`)

	out := eng.WeeklyPulse(7, 10)
	for _, want := range []string{
		"also on YouTube @ericnowoslawski",
		"Inbox placement chart hitting 94%",
		"also on X @enowoslawski",
		"2 topic boxes",
		"Waterfall enrichment order for 85% valid emails",
	} {
		if !strings.Contains(out, want) {
			t.Fatalf("WeeklyPulse missing %q\n---\n%s", want, out)
		}
	}
	if strings.Contains(out, "Buy my course 50% off banner") {
		t.Fatalf("WeeklyPulse leaked ad visual highlight:\n%s", out)
	}

	pd := eng.PulseData(7, 10)
	if len(pd.Videos) != 1 || pd.Videos[0].Boxes != 2 || !strings.Contains(pd.Videos[0].TopTopic, "Waterfall enrichment order") {
		t.Fatalf("PulseData video topic boxes mismatch: %+v", pd.Videos)
	}
}

func TestWave47_ExpertDossierBidirectionalUnificationAndBoxes(t *testing.T) {
	eng := setupWave47DB(t, "w47_dossier.sqlite")
	now := time.Now().Unix()
	recent := now - 7200

	_, _ = eng.DB.ExecArgs(`INSERT INTO watchlist(handle,last_seen_at) VALUES ('ENowoslawski','2026-12-15T00:00:00Z'), ('tharrowofapollo','2026-12-15T00:00:00Z')`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('tw_e1','@ENowoslawski','Eric Nowoslawski','Outbound infrastructure playbook','raw','Outbound infra playbook','keep',?,200)`, recent)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweet_media VALUES ('tw_e1',0,'photo','','','Deliverability scorecard 96% primary inbox','','')`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch_e','Growth Engine X','@ericnowoslawski',1)`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO videos VALUES ('vid_e','ch_e','Cold Email Infrastructure 2026',600000,?,'complete')`, recent)
	_, _ = eng.DB.ExecArgs(`INSERT INTO transcripts VALUES ('vid_e','en',0,'Cold email infra','{"boxes":[{"id":"b1","description":"SPF DKIM DMARC rotation cadence","chunks":[0]},{"id":"b2","description":"Reply-rate diagnostics","chunks":[1]}]}',1,'complete')`)

	// Querying by YouTube handle (@ericnowoslawski) MUST unify with X @ENowoslawski + Vision LLM + real box count
	dosYT := eng.ExpertDossier("@ericnowoslawski", 0, 8)
	for _, want := range []string{
		"@ENowoslawski",
		"WATCHED [A30]",
		"1 media (1 vision-analyzed)",
		"1 YouTube videos (2 topic boxes)",
		"Deliverability scorecard 96% primary inbox",
		"SPF DKIM DMARC rotation cadence",
	} {
		if !strings.Contains(dosYT, want) {
			t.Fatalf("ExpertDossier(@ericnowoslawski) missing %q\n---\n%s", want, dosYT)
		}
	}

	// Querying by X handle (@tharrowofapollo) MUST unify with YouTube @tayloraharen even when channel name differs
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('tw_t1','@tharrowofapollo','Taylor','Cold outbound sequencing','raw','Cold outbound sequencing','keep',?,90)`, recent)
	_, _ = eng.DB.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch_t','Sales Systems Lab','@tayloraharen',1)`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO videos VALUES ('vid_t','ch_t','Outbound Sequencing Breakdown',480000,?,'complete')`, recent)
	_, _ = eng.DB.ExecArgs(`INSERT INTO transcripts VALUES ('vid_t','en',0,'Outbound sequencing','{"boxes":[{"id":"b1","description":"3-touch follow-up cadence","chunks":[0]}]}',1,'complete')`)

	dosX := eng.ExpertDossier("tharrowofapollo", 0, 8)
	for _, want := range []string{
		"Sales Systems Lab",
		"1 YouTube videos (1 topic boxes)",
		"3-touch follow-up cadence",
	} {
		if !strings.Contains(dosX, want) {
			t.Fatalf("ExpertDossier(tharrowofapollo) missing %q\n---\n%s", want, dosX)
		}
	}
}

func TestWave47_CompareExpertsAndPlaybookSynthesis(t *testing.T) {
	eng := setupWave47DB(t, "w47_gtm.sqlite")
	now := time.Now().Unix()
	recent := now - 3600

	_, _ = eng.DB.ExecArgs(`INSERT INTO watchlist(handle,last_seen_at) VALUES ('tharrowofapollo','2026-12-15T00:00:00Z')`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('tw1','@tharrowofapollo','Taylor','Cold email deliverability warmup checklist','raw','Cold email deliverability warmup','keep',?,50)`, recent)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('tw_story','@tharrowofapollo','Taylor','Screenshot','raw','','keep',?,40)`, recent)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweet_media VALUES ('tw_story',0,'photo','','','Cold email deliverability warmup visual benchmark 95%','','')`)

	_, _ = eng.DB.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch_t','Sales Systems Lab','@tayloraharen',1)`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch_off','Disabled Channel','@disabled',0)`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO videos VALUES ('vid_t','ch_t','Cold email deliverability warmup deep dive',600000,?,'complete')`, recent)
	_, _ = eng.DB.ExecArgs(`INSERT INTO videos VALUES ('vid_off','ch_off','Cold email deliverability disabled video',600000,?,'complete')`, recent)
	_, _ = eng.DB.ExecArgs(`INSERT INTO transcripts VALUES ('vid_t','en',0,'Cold email deliverability warmup','{"boxes":[{"id":"b1","description":"Domain warmup ramp schedule","chunks":[0]}]}',1,'complete')`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO transcripts VALUES ('vid_off','en',0,'Cold email deliverability warmup','{"boxes":[{"id":"b1","description":"Should not appear","chunks":[0]}]}',1,'complete')`)

	cmp := eng.CompareExperts("cold email deliverability warmup", "", 30, 6)
	if !strings.Contains(cmp, "+ YouTube") {
		t.Fatalf("CompareExperts failed curated X<->YT unification:\n%s", cmp)
	}
	if !strings.Contains(cmp, "visual benchmark 95%") {
		t.Fatalf("CompareExperts missed story Vision LLM highlight:\n%s", cmp)
	}
	if strings.Contains(cmp, "Disabled Channel") {
		t.Fatalf("CompareExperts leaked disabled YouTube channel:\n%s", cmp)
	}

	pb := eng.PlaybookSynthesis("cold email deliverability warmup", 30, 4000)
	if !strings.Contains(pb, "Domain warmup ramp schedule") {
		t.Fatalf("PlaybookSynthesis missing YouTube topic box description:\n%s", pb)
	}
	if strings.Contains(pb, "Disabled Channel") {
		t.Fatalf("PlaybookSynthesis leaked disabled YouTube channel:\n%s", pb)
	}
}
