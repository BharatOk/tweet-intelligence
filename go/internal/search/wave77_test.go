package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestWave77VisionFilterNegationRescue(t *testing.T) {
	// Area E P2-1: Negated data-visual clauses (e.g. tweet:2132046709186502701) must NOT rescue low-signal stills.
	for _, lowSig := range []string{
		"Video conference grid of four people speaking on a webinar. No charts, frameworks, pricing, or numerical data are shown.",
		"Zoom call talking head of a founder. Without charts, dashboards, or email metrics.",
		"Promotional card for an upcoming workshop not showing any chart, graph, or dashboard metrics.",
		"Minimalist title card lacking revenue table or reply rate metrics.",
		"Webcam selfie of a speaker missing any diagram or campaign workflow.",
	} {
		if !isLowSignalVisionSummary(lowSig) {
			t.Fatalf("expected isLowSignalVisionSummary=true for negated clause %q", lowSig)
		}
	}

	// Positive video-call / promo stills with actual charts or dashboards must still be kept.
	for _, keep := range []string{
		"Video conference grid showing a cold email deliverability dashboard with 98.2% inbox rate chart.",
		"Promotional card showing a B2B outbound reply rate chart at 6.4% across 4 domains.",
		"Webcam overlay displaying a campaign workflow diagram and reply rate metrics.",
	} {
		if isLowSignalVisionSummary(keep) {
			t.Fatalf("expected isLowSignalVisionSummary=false for positive visual %q", keep)
		}
	}
}

func TestWave77YouTubeDeepTranscriptScoring(t *testing.T) {
	db := setupWave46DB(t)
	_, _ = db.ExecArgs(`ALTER TABLE tweets ADD COLUMN likes INTEGER DEFAULT 0`)
	_, _ = db.ExecArgs(`ALTER TABLE transcripts ADD COLUMN box_valid INTEGER DEFAULT 0`)

	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels(channel_id, name, handle, enabled) VALUES ('ch_w77', 'Alex Berman', '@alexberman', 1)`)

	// Newer video whose match only appears deep past the 4000-char snippet window.
	_, _ = db.ExecArgs(`INSERT INTO videos(video_id, channel_id, title, published_ts) VALUES ('vid_w77_deep', 'ch_w77', 'Founder Q&A Episode 99', ?)`, now-60)
	deepTranscript := strings.Repeat("general agency banter intro story ", 160) + " deliverability waterfall bounce fix"
	_, _ = db.ExecArgs(`INSERT INTO transcripts(video_id, language, is_generated, text, content_state) VALUES ('vid_w77_deep', 'en', 0, ?, 'complete')`, deepTranscript)

	// Older video whose match appears directly in title + opening transcript snippet.
	_, _ = db.ExecArgs(`INSERT INTO videos(video_id, channel_id, title, published_ts) VALUES ('vid_w77_snip', 'ch_w77', 'Cold Email Deliverability Waterfall Fix', ?)`, now-7200)
	snipTranscript := "Step by step deliverability waterfall and bounce rate fix for cold email teams."
	_, _ = db.ExecArgs(`INSERT INTO transcripts(video_id, language, is_generated, text, content_state) VALUES ('vid_w77_snip', 'en', 0, ?, 'complete')`, snipTranscript)

	eng := &Engine{DB: db}

	// Single-token PlaybookSynthesis keeps both videos: snippet match MUST outrank newer deep match, and deep match MUST be labeled.
	play := eng.PlaybookSynthesis("deliverability", 0, 3500)
	idxSnip := strings.Index(play, "youtube:vid_w77_snip")
	idxDeep := strings.Index(play, "youtube:vid_w77_deep")
	if idxSnip < 0 || idxDeep < 0 {
		t.Fatalf("PlaybookSynthesis missing expected videos (snip=%d deep=%d): %s", idxSnip, idxDeep, play)
	}
	if idxSnip > idxDeep {
		t.Fatalf("expected snippet match vid_w77_snip to rank above deep match vid_w77_deep in PlaybookSynthesis: %s", play)
	}
	if !strings.Contains(play, "(match deeper in transcript) | ref: youtube:vid_w77_deep") {
		t.Fatalf("expected deep-match label on vid_w77_deep in PlaybookSynthesis: %s", play)
	}
	if strings.Contains(play, "(match deeper in transcript) | ref: youtube:vid_w77_snip") {
		t.Fatalf("snippet match vid_w77_snip must not be labeled deep match in PlaybookSynthesis: %s", play)
	}

	// CampaignDiagnose: snippet match MUST outrank newer deep match, and deep match MUST carry label.
	diag := eng.CampaignDiagnose("deliverability bounce", "", 0)
	dSnip := strings.Index(diag, "youtube:vid_w77_snip")
	dDeep := strings.Index(diag, "youtube:vid_w77_deep")
	if dSnip < 0 || dDeep < 0 {
		t.Fatalf("CampaignDiagnose missing expected videos (snip=%d deep=%d): %s", dSnip, dDeep, diag)
	}
	if dSnip > dDeep {
		t.Fatalf("expected snippet match vid_w77_snip to rank above deep match vid_w77_deep in CampaignDiagnose: %s", diag)
	}
	if !strings.Contains(diag, "(match deeper in transcript) | ref: youtube:vid_w77_deep") {
		t.Fatalf("expected deep-match label on vid_w77_deep in CampaignDiagnose: %s", diag)
	}
	if strings.Contains(diag, "(match deeper in transcript) | ref: youtube:vid_w77_snip") {
		t.Fatalf("snippet match vid_w77_snip must not be labeled deep match in CampaignDiagnose: %s", diag)
	}
}

func TestWave77ReconcileDBAdStoryMediaErrors(t *testing.T) {
	dir := t.TempDir()
	db := setupReconcileTestDB(t, dir)
	EnsureWave72Schema(db)

	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('watched_w77')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, content_state, ai_class) VALUES
		('tw_ad_503', '@watched_w77', 'Promo ad', 'complete', 'ad'),
		('tw_story_503', '@watched_w77', 'Personal story', 'complete', 'story'),
		('tw_ad_blank', '@watched_w77', 'Ad blank frame', 'complete', 'ad'),
		('tw_keep_503', '@watched_w77', 'Actionable GTM keep', 'complete', 'keep')`)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, error) VALUES
		('tw_ad_503', 0, 'photo', 'https://pbs.twimg.com/ad503.jpg', 'vision HTTP 503 service unavailable'),
		('tw_story_503', 0, 'photo', 'https://pbs.twimg.com/story503.jpg', 'vision HTTP 503 timeout'),
		('tw_ad_blank', 0, 'photo', 'https://pbs.twimg.com/blank.jpg', 'skipped_blank_frame'),
		('tw_keep_503', 0, 'photo', 'https://pbs.twimg.com/keep503.jpg', 'vision HTTP 503 service unavailable')`)
	db.Close()

	dryRes, err := ReconcileDB(dir, true)
	if err != nil {
		t.Fatalf("ReconcileDB(dryRun=true) error: %v", err)
	}
	if got := dryRes["ad_story_media_errors_normalized"]; got != int64(2) {
		t.Fatalf("dryRun ad_story_media_errors_normalized = %v (%T), want int64(2)", got, got)
	}

	applyRes, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("ReconcileDB(dryRun=false) error: %v", err)
	}
	if got := applyRes["ad_story_media_errors_normalized"]; got != int64(2) {
		t.Fatalf("apply ad_story_media_errors_normalized = %v (%T), want int64(2)", got, got)
	}

	db2, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), true)
	if err != nil {
		t.Fatalf("reopen db readonly: %v", err)
	}
	defer db2.Close()

	errOf := func(tid string) string {
		var out string
		_ = db2.Query(`SELECT COALESCE(error,'') FROM tweet_media WHERE tweet_id=?`, func(st *sqlite.Stmt) error {
			out = st.ColumnText(0)
			return nil
		}, tid)
		return out
	}
	if got := errOf("tw_ad_503"); got != "skipped_policy_class" {
		t.Fatalf("tw_ad_503 error = %q, want skipped_policy_class", got)
	}
	if got := errOf("tw_story_503"); got != "skipped_policy_class" {
		t.Fatalf("tw_story_503 error = %q, want skipped_policy_class", got)
	}
	if got := errOf("tw_ad_blank"); got != "skipped_blank_frame" {
		t.Fatalf("tw_ad_blank error = %q, want skipped_blank_frame (untouched)", got)
	}
	if got := errOf("tw_keep_503"); got != "vision HTTP 503 service unavailable" {
		t.Fatalf("tw_keep_503 error = %q, want original 503 error preserved on keep tweet", got)
	}

	pass2, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("second ReconcileDB error: %v", err)
	}
	if got := pass2["ad_story_media_errors_normalized"]; got != int64(0) {
		t.Fatalf("second ReconcileDB must be idempotent: ad_story_media_errors_normalized = %v, want 0", got)
	}
}
