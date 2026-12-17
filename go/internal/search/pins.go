package search

import (
	"fmt"
	"strings"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// PinRecord represents a user- or agent-saved high-signal GTM playbook item.
type PinRecord struct {
	Ref      string `json:"ref"`
	Kind     string `json:"kind"`
	Title    string `json:"title"`
	Author   string `json:"author"`
	Note     string `json:"note"`
	Tag      string `json:"tag"`
	PinnedAt string `json:"pinned_at"`
	PinnedTS int64  `json:"pinned_ts"`
}

// EnsurePinsSchema idempotently creates the pins table in SQLite.
func EnsurePinsSchema(db *sqlite.DB) {
	if db == nil {
		return
	}
	_ = db.Exec(`CREATE TABLE IF NOT EXISTS pins (
		ref TEXT PRIMARY KEY,
		kind TEXT NOT NULL DEFAULT '',
		title TEXT NOT NULL DEFAULT '',
		author TEXT NOT NULL DEFAULT '',
		note TEXT NOT NULL DEFAULT '',
		tag TEXT NOT NULL DEFAULT 'playbook',
		pinned_at TEXT NOT NULL,
		pinned_ts INTEGER NOT NULL
	)`)
	_ = db.Exec(`CREATE INDEX IF NOT EXISTS idx_pins_tag_ts ON pins(tag, pinned_ts DESC)`)
}

func normalizePinRef(ref string) (normRef, kind, extID string) {
	r := strings.TrimSpace(ref)
	if r == "" {
		return "", "", ""
	}
	// Strip optional #chunk or @box suffix to identify kind while preserving full ref.
	base := strings.SplitN(strings.SplitN(r, "#", 2)[0], "@", 2)[0]
	if idx := strings.IndexByte(base, ':'); idx > 0 {
		k := strings.ToLower(strings.TrimSpace(base[:idx]))
		id := strings.TrimSpace(base[idx+1:])
		if k == "video" {
			k = "youtube"
			r = "youtube:" + id
		}
		if k == "youtube" {
			if colon := strings.IndexByte(id, ':'); colon > 0 {
				id = id[:colon]
			}
		}
		return r, k, id
	}
	// Bare numeric ID -> assume tweet
	if isAllDigits(base) {
		return "tweet:" + base, "tweet", base
	}
	return r, "item", base
}

// PinItem saves or updates a pinned GTM playbook item in SQLite, enriching
// title and author from the local archive when available.
func (e *Engine) PinItem(ref, note, tag string) (*PinRecord, error) {
	if e == nil || e.DB == nil {
		return nil, fmt.Errorf("database not open")
	}
	EnsurePinsSchema(e.DB)
	normRef, kind, extID := normalizePinRef(ref)
	if normRef == "" {
		return nil, fmt.Errorf("ref is required")
	}
	cleanTag := strings.ToLower(strings.TrimSpace(tag))
	if cleanTag == "" {
		cleanTag = "playbook"
	}
	cleanNote := strings.TrimSpace(note)

	var title, author string
	switch kind {
	case "tweet":
		_ = e.DB.Query(
			`SELECT COALESCE(NULLIF(author_handle,''), author_name, ''), COALESCE(NULLIF(ai_summary,''), NULLIF(clean_text,''), raw_text, '')
			 FROM tweets WHERE tweet_id=? LIMIT 1`,
			func(st *sqlite.Stmt) error {
				author = st.ColumnText(0)
				title = truncateOneLine(st.ColumnText(1), 160)
				return nil
			}, extID,
		)
	case "article":
		_ = e.DB.Query(
			`SELECT COALESCE(NULLIF(author_handle,''), author_name, ''), COALESCE(NULLIF(title,''), ai_summary, '')
			 FROM articles WHERE article_id=? LIMIT 1`,
			func(st *sqlite.Stmt) error {
				author = st.ColumnText(0)
				title = truncateOneLine(st.ColumnText(1), 160)
				return nil
			}, extID,
		)
	case "thread":
		_ = e.DB.Query(
			`SELECT COALESCE(NULLIF(tw.author_handle,''), tw.author_name, ''), COALESCE(NULLIF(th.ai_summary,''), tw.clean_text, '')
			 FROM threads th LEFT JOIN tweets tw ON tw.tweet_id=th.root_tweet_id
			 WHERE th.thread_id=? OR th.root_tweet_id=? LIMIT 1`,
			func(st *sqlite.Stmt) error {
				author = st.ColumnText(0)
				title = truncateOneLine(st.ColumnText(1), 160)
				return nil
			}, extID, extID,
		)
	case "youtube":
		_ = e.DB.Query(
			`SELECT COALESCE(NULLIF(y.name,''), NULLIF(y.handle,''), 'YouTube'), COALESCE(v.title,'')
			 FROM videos v JOIN youtube_channels y ON y.channel_id=v.channel_id
			 WHERE v.video_id=? AND COALESCE(y.enabled,0)=1 LIMIT 1`,
			func(st *sqlite.Stmt) error {
				author = st.ColumnText(0)
				title = truncateOneLine(st.ColumnText(1), 160)
				return nil
			}, extID,
		)
	}
	if author != "" && kind != "youtube" && !strings.HasPrefix(author, "@") {
		author = "@" + author
	}

	now := time.Now().UTC()
	rec := &PinRecord{
		Ref:      normRef,
		Kind:     kind,
		Title:    title,
		Author:   author,
		Note:     cleanNote,
		Tag:      cleanTag,
		PinnedAt: now.Format(time.RFC3339),
		PinnedTS: now.Unix(),
	}
	if _, err := e.DB.ExecArgs(
		`INSERT OR REPLACE INTO pins(ref, kind, title, author, note, tag, pinned_at, pinned_ts)
		 VALUES (?, ?, ?, ?, ?, ?, ?, ?)`,
		rec.Ref, rec.Kind, rec.Title, rec.Author, rec.Note, rec.Tag, rec.PinnedAt, rec.PinnedTS,
	); err != nil {
		return nil, err
	}
	return rec, nil
}

// UnpinItem removes a ref from the pins table. Returns true if a row existed.
func (e *Engine) UnpinItem(ref string) (bool, error) {
	if e == nil || e.DB == nil {
		return false, fmt.Errorf("database not open")
	}
	EnsurePinsSchema(e.DB)
	normRef, _, _ := normalizePinRef(ref)
	if normRef == "" {
		return false, fmt.Errorf("ref is required")
	}
	var exists int64
	_ = e.DB.Query(`SELECT 1 FROM pins WHERE ref=? OR ref=? LIMIT 1`, func(st *sqlite.Stmt) error {
		exists = 1
		return nil
	}, normRef, strings.TrimSpace(ref))
	if exists == 0 {
		return false, nil
	}
	if _, err := e.DB.ExecArgs(`DELETE FROM pins WHERE ref=? OR ref=?`, normRef, strings.TrimSpace(ref)); err != nil {
		return false, err
	}
	return true, nil
}

// ListPins returns saved GTM playbook pins, optionally filtered by tag.
func (e *Engine) ListPins(tag string, limit int) []PinRecord {
	if e == nil || e.DB == nil {
		return []PinRecord{}
	}
	EnsurePinsSchema(e.DB)
	if limit <= 0 {
		limit = 50
	}
	if limit > 200 {
		limit = 200
	}
	cleanTag := strings.ToLower(strings.TrimSpace(tag))
	out := make([]PinRecord, 0, 16)
	var err error
	if cleanTag != "" {
		err = e.DB.Query(
			`SELECT ref, kind, title, author, note, tag, pinned_at, pinned_ts
			 FROM pins WHERE LOWER(tag)=? ORDER BY pinned_ts DESC LIMIT ?`,
			func(st *sqlite.Stmt) error {
				out = append(out, PinRecord{
					Ref: st.ColumnText(0), Kind: st.ColumnText(1), Title: st.ColumnText(2),
					Author: st.ColumnText(3), Note: st.ColumnText(4), Tag: st.ColumnText(5),
					PinnedAt: st.ColumnText(6), PinnedTS: st.ColumnInt64(7),
				})
				return nil
			}, cleanTag, limit,
		)
	} else {
		err = e.DB.Query(
			`SELECT ref, kind, title, author, note, tag, pinned_at, pinned_ts
			 FROM pins ORDER BY pinned_ts DESC LIMIT ?`,
			func(st *sqlite.Stmt) error {
				out = append(out, PinRecord{
					Ref: st.ColumnText(0), Kind: st.ColumnText(1), Title: st.ColumnText(2),
					Author: st.ColumnText(3), Note: st.ColumnText(4), Tag: st.ColumnText(5),
					PinnedAt: st.ColumnText(6), PinnedTS: st.ColumnInt64(7),
				})
				return nil
			}, limit,
		)
	}
	if err != nil {
		return []PinRecord{}
	}
	return out
}

// FormatPinnedPlaybooks renders saved GTM playbooks cleanly for MCP agents.
func (e *Engine) FormatPinnedPlaybooks(tag string, limit int) string {
	pins := e.ListPins(tag, limit)
	var b strings.Builder
	hdr := fmt.Sprintf("PINNED PLAYBOOKS (%d saved)", len(pins))
	if strings.TrimSpace(tag) != "" {
		hdr += fmt.Sprintf(" [tag=%s]", strings.TrimSpace(tag))
	}
	b.WriteString(hdr + "\n")
	if len(pins) == 0 {
		b.WriteString("(no pinned playbooks yet — use pin_item(ref, note, tag) or star items in the Library Dashboard to build Bharat's reusable GTM playbook library)\n")
		return strings.TrimSpace(b.String())
	}
	for i, p := range pins {
		who := p.Author
		if who == "" {
			who = "archive"
		}
		day := formatDay(p.PinnedTS)
		b.WriteString(fmt.Sprintf("%d. [%s] %s | %s | pinned %s\n", i+1, p.Tag, who, p.Ref, day))
		if p.Title != "" {
			b.WriteString("   " + p.Title + "\n")
		}
		if p.Note != "" {
			b.WriteString("   note: " + p.Note + "\n")
		}
	}
	b.WriteString("\nNext: pull(refs=[...]) to load full verbatim text & images for any pinned playbook.")
	return strings.TrimSpace(b.String())
}

func truncateOneLine(s string, maxLen int) string {
	one := strings.Join(strings.Fields(strings.TrimSpace(s)), " ")
	if maxLen <= 1 || len([]rune(one)) <= maxLen {
		return one
	}
	clipped := clipWords(one, maxLen-1)
	if strings.HasSuffix(clipped, "...") {
		return strings.TrimSuffix(clipped, "...") + "…"
	}
	return clipped
}
