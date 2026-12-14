package youtube

import "testing"

const sampleRSS = `<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
 <entry>
  <id>tag:youtube.com,2005:video:abc123XYZ_-</id>
  <yt:videoId>abc123XYZ_-</yt:videoId>
  <title>New Video Title</title>
  <published>2026-12-13T10:00:00+00:00</published>
  <media:group><media:description>desc here</media:description></media:group>
 </entry>
</feed>`

func TestParseRSSEntries(t *testing.T) {
	entries, err := ParseRSSEntries([]byte(sampleRSS))
	if err != nil {
		t.Fatal(err)
	}
	if len(entries) != 1 {
		t.Fatalf("entries=%d", len(entries))
	}
	if got := videoIDFromRSS(entries[0].ID); got != "abc123XYZ_-" {
		t.Fatalf("video id=%q", got)
	}
	if entries[0].Title != "New Video Title" {
		t.Fatalf("title=%q", entries[0].Title)
	}
}

const sampleWatch = `"captions":{"playerCaptionsTracklistRenderer":{"captionTracks":[{"baseUrl":"https://www.youtube.com/api/timedtext?v=abc&lang=en","name":{"simpleText":"English"},"languageCode":"en","kind":"asr"},{"baseUrl":"https://www.youtube.com/api/timedtext?v=abc&lang=de","name":{"simpleText":"Deutsch"},"languageCode":"de"}],"translationLanguages":[]}}`

func TestExtractAndSelectTracks(t *testing.T) {
	tracks, present := ExtractCaptionTracks(sampleWatch)
	if !present || len(tracks) != 2 {
		t.Fatalf("tracks present=%v n=%d", present, len(tracks))
	}
	tr, code := SelectTrack(tracks, present, []string{"en"})
	if code != "" || tr == nil || tr.Language != "en" {
		t.Fatalf("select en: %+v code=%q", tr, code)
	}
	_, code = SelectTrack(tracks, present, []string{"fr"})
	if code != "no_matching_language" {
		t.Fatalf("select fr code=%q want no_matching_language", code)
	}
	_, present = ExtractCaptionTracks(`<html>no captions here</html>`)
	if present {
		t.Fatal("expected present=false")
	}
	_, code = SelectTrack(nil, false, []string{"en"})
	if code != "captions_disabled" {
		t.Fatalf("absent code=%q", code)
	}
}

func TestParseTimedtextAndSpans(t *testing.T) {
	body := []byte(`{"events":[{"tStartMs":0,"dDurationMs":2000,"segs":[{"utf8":"hello "},{"utf8":"world"}]},{"tStartMs":2000,"dDurationMs":1000,"segs":[{"utf8":"\nnext line"}]},{"tStartMs":3000,"dDurationMs":500}]}`)
	cues := ParseTimedtextJSON3(body)
	if len(cues) != 2 {
		t.Fatalf("cues=%d", len(cues))
	}
	if cues[0].Text != "hello world" || cues[0].EndMs != 2000 {
		t.Fatalf("cue0=%+v", cues[0])
	}
	text := ReconstructText(cues)
	if text != "hello world next line" {
		t.Fatalf("text=%q", text)
	}
	spans := GroupSpans(cues)
	if len(spans) != 1 || spans[0].Text != "hello world next line" || spans[0].StartMs != 0 || spans[0].EndMs != 3000 {
		t.Fatalf("spans=%+v", spans)
	}
}

func TestExtractInnertubeKey(t *testing.T) {
	page := `<script>var x={"INNERTUBE_API_KEY":"AIzaSyAO_FJ2SlqU8Q4STEHLGCilw_Y9_11qcW8","OTHER":1};</script>`
	if got := ExtractInnertubeKey(page); got != "AIzaSyAO_FJ2SlqU8Q4STEHLGCilw_Y9_11qcW8" {
		t.Fatalf("key=%q", got)
	}
	if got := ExtractInnertubeKey("<html>no key</html>"); got != "" {
		t.Fatalf("expected empty, got %q", got)
	}
}

func TestParseSrvTranscript(t *testing.T) {
	body := []byte(`<?xml version="1.0" encoding="utf-8" ?><transcript><text start="0" dur="6.68">And me &amp; Tamwar have like only one</text><text start="3.16" dur="8.04">philosophy &lt;em&gt;and&lt;/em&gt; in our mind</text></transcript>`)
	cues := ParseSrvTranscript(body)
	if len(cues) != 2 {
		t.Fatalf("cues=%d (%+v)", len(cues), cues)
	}
	if cues[0].Text != "And me & Tamwar have like only one" || cues[0].StartMs != 0 || cues[0].DurationMs != 6680 || cues[0].EndMs != 6680 {
		t.Fatalf("cue0=%+v", cues[0])
	}
	if cues[1].StartMs != 3160 || cues[1].DurationMs != 8040 {
		t.Fatalf("cue1=%+v", cues[1])
	}
	if got := ReconstructText(cues); got == "" {
		t.Fatal("reconstructed text empty")
	}
}

func TestParsePublished(t *testing.T) {
	stored, ts := parsePublished("2026-12-11T15:57:50-05:00")
	if stored != "2026-12-11T15:57:50-05:00" {
		t.Fatalf("rfc3339 stored=%q", stored)
	}
	if v, ok := ts.(int64); !ok || v != 1797022670 {
		t.Fatalf("rfc3339 ts=%v ok=%v", ts, ok)
	}
	stored, ts = parsePublished("Fri, 11 Dec 2026 20:57:50 +0000")
	if stored != "2026-12-11T20:57:50Z" {
		t.Fatalf("rfc1123z stored=%q", stored)
	}
	if _, ok := ts.(int64); !ok {
		t.Fatalf("rfc1123z ts=%v", ts)
	}
	stored, ts = parsePublished("  ")
	if stored != "" || ts != nil {
		t.Fatalf("empty stored=%q ts=%v", stored, ts)
	}
	stored, ts = parsePublished("not-a-date")
	if stored != "not-a-date" || ts != nil {
		t.Fatalf("garbage stored=%q ts=%v", stored, ts)
	}
}

func TestRetryEligible(t *testing.T) {
	if !retryEligible("failed", 0) || !retryEligible("failed", 2) {
		t.Fatal("failed under cap must be eligible")
	}
	if retryEligible("failed", 3) {
		t.Fatal("failed at cap must not retry")
	}
	for _, s := range []string{"pending", "complete", "no_captions", "captions_disabled", "no_matching_language", "unavailable", "blocked"} {
		if retryEligible(s, 0) {
			t.Fatalf("%s must never retry via failed path", s)
		}
	}
}

func TestParsePublishDateJSON(t *testing.T) {
	web := `{"microformat":{"playerMicroformatRenderer":{"publishDate":"2025-08-09T11:10:34-07:00","uploadDate":"2025-08-09T11:10:34-07:00"}}}`
	if got := parsePublishDateJSON([]byte(web)); got != "2025-08-09T11:10:34-07:00" {
		t.Fatalf("publishDate got=%q", got)
	}
	uploadOnly := `{"microformat":{"playerMicroformatRenderer":{"uploadDate":"2024-09-24T10:53:30-07:00"}}}`
	if got := parsePublishDateJSON([]byte(uploadOnly)); got != "2024-09-24T10:53:30-07:00" {
		t.Fatalf("uploadDate fallback got=%q", got)
	}
	if got := parsePublishDateJSON([]byte(`{"microformat":{}}`)); got != "" {
		t.Fatalf("empty microformat got=%q want empty", got)
	}
	if got := parsePublishDateJSON([]byte(`not json`)); got != "" {
		t.Fatalf("garbage got=%q want empty", got)
	}
}
