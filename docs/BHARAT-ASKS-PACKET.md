# The seven decisions that are yours — surfaced once, 2026-11-19

For Bharat. Per D-062/D-064 and Littlebird's exit ruling (exit-plan §6 Q2): these are business decisions only you can make. They are **not** operational questions — the agent has already decided and executed everything it can. Each is answerable in ~2 minutes. Answer any now or later; nothing stalls while you decide (soak, drain and the ledger sweep keep running). None will be re-asked.

---

## 1. THE ONE ONLY YOU CAN SATISFY — judge the refs on one real GTM loop (exit condition 5c)

Littlebird: "the only exit condition he alone can satisfy." The agent cannot tell you the refs are good — only you can.

**Your real problem used for the test:** a 0.6% cold-email reply rate — "what actually explains a sub-1% reply rate, as opposed to open rate or deliverability?"

**What the agent did, unattended over the live MCP server (full proof: `docs/AGENT-LOOP-LIVE-2026-11-18.txt`, exit code 0):**
- searched 5 angles → 40 rows → a manifest of ~3,078 tokens, mixed kinds: 20 YouTube segments, 9 X articles, 7 X posts, 4 X threads
- chose 8 refs (~783 tokens) and pulled all 8 in **one** tool call
- narrowed with your question → winning ref: a YouTube segment from *"Cold Email is Changing AGAIN in 2026, Do THIS"* (Dean Fiacco / Beanstalk Consulting), on why the reply rate bottoms out and what fixes it
- followed up ("reply-rate benchmark, what counts as good") → 5 more rows
- total context ~4,993 tokens; completed unattended

**The question for you:** are those refs the ones that would actually let you work this problem without opening X? Are they sourced, relevant, and non-repetitive enough? A one-line "yes / no, and why" is all I need. If no, tell me what a good ref would have been and I change the ranking.

---

## 2. Quota / spend — RESOLVED BY EVENTS, no answer needed

The 2026-11-18 "paid key vs 40-day wait" question (`docs/QUOTA-ONE-PAGER.md`, refreshed) is moot: the backlog is draining **for free** through `agy` (~197 done / ~130 pending, gate open, `needs_attention` 0). No spend is being requested. Recorded so it is never re-asked.

## 3. Daily-run provider after the drain — the final small decision

When the drain clears, should steady-state daily captures (~20/day) run on `hydrogen` (the standing mandate; archive descriptions were built with it, consistent retrieval style) or stay on `agy` (free, fast — but speed is irrelevant at 20/day)? Recommendation: **agy for bulk spikes, hydrogen for daily steady-state.** Embeddings are untouched either way (verified from code: local `all-MiniLM-L6-v2`, provider writes text descriptions only). The 10-vs-10 quality comparison was recommended but not run; this is a reversible default choice, not a blocker.

## 4. Home-feed capture scope — your call

Whether the collector may also read your home feed (`x.com/home`) or stays confined to the followed/notifications feed it owns today. Currently confined; your tab is never touched.

## 5. Minimized-window permission — keep live or accept NOTRUN

Capturing from a minimized browser window is currently NOTRUN because it needs a one-click permission you'd have to grant. Say "grant" and I hand you the click; otherwise it stays an honest NOTRUN with that reason.

## 6. Timezone of the retry rows

Some historical retry rows carry `-03:00` offsets while machine schedules are EST (Bharat's day is IST). The queue now wakes them on their own schedule and the drain cleared them. Shifting the stored offsets changes `schtasks` triggers — that decision is yours; documenting which schedules are EST is the agent's and is done.

## 7. Disk margin

~8.15 GB free, above the 5 GiB warn line and 1 GiB resume floor. No action now; you'll be told the moment backups approach the floor, before it becomes an incident.
