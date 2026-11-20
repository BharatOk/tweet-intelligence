# OF-185 — Curated cross-platform author identity map (input to the endorsed fix)

**Created:** 2026-11-20 (checkpoint segment). **Status:** DESIGN INPUT — non-protected data artifact. No code changed; no protected file touched.
**Source:** live `list_experts()` against installed Core (20-tool surface) on 2026-11-20. Counts are "posts saved" (X) and "transcripts complete/discovered" (YouTube) at that moment.
**Why this exists:** Littlebird's D-063 batched ruling (full reply `C:\Users\mohit\.windows-harness\scripts\LB_CLIP_p1reply.txt`, GAP 1) endorsed option (a) `canonical_author_id` with the hard rider that the person-to-handles mapping is **CURATED at this archive's size — never auto-merge on fuzzy name match; a false merge is a citation-integrity failure worse than the ambiguity.** This file is that curated mapping, derived from live data, for whichever implementation path counsel approves. It is safe, reversible, and outside protected retrieval/manifest code.

## The critical false-merge trap (proves "curated only" is correct)

Two DIFFERENT people both display as **"Christian"** on X:
- `@coldemailchris` (X, 164) is **Christian Plascencia** on YouTube (`@coldemailchris`, 56) — same handle.
- `@cbwritescopy` (X, 121) is **Christian Bonnier** on YouTube (`@Cbwritescopy`, 48) — same handle (case differs).

A fuzzy match on the name "Christian" would collapse **four distinct source-author rows (2 people x 2 platforms)** into one identity and corrupt per-source counts, metrics and capture joins. This is the exact failure Littlebird warned against. The map below keys on **matching handles (case-insensitive) first, full name second, and explicit human-style confirmation for handle changes** — never on a bare first name.

## Curated merge set (high confidence — same person across X and YouTube)

| Canonical person | X handle (posts) | YouTube handle (transcripts) | Match basis |
|---|---|---|---|
| Mitchell Keller | `@MitchellKeller_` (239) | `@MitchellKeller_` (48) | identical handle |
| Christian Plascencia | `@coldemailchris` (164) | `@coldemailchris` (56) | identical handle |
| Christian Bonnier | `@cbwritescopy` (121) | `@Cbwritescopy` (48) | identical handle (case-insensitive) |
| Nick Abraham | `@NickAbraham12` (118) | `@nickabraham12` (44) | identical handle (case-insensitive) |
| Dean Fiacco | `@DeanFiacco` (39) | `@Dean_Fiacco` (35) | handle + full name |
| Eric Nowoslawski | `@ENowoslawski` (33) | `@ericnowoslawski` (45) | full name (the original OF-185 repro case) |
| Taylor Haren | `@THArrowOfApollo` (31) | `@TaylorAHaren` (49) | full name (handle differs) |
| Cody Schneider | `@codyschneider` (8) | `@codyschneiderx` (45) | handle prefix + full name |

## Lower-confidence — DO NOT auto-merge; needs an explicit call

| Candidate | X handle | YouTube handle | Why flagged |
|---|---|---|---|
| Harsh / Harshbir Singh | `@harsh_biz` (5) | `@harshbiz` (4) | name mismatch ("Harsh" vs "Harshbir Singh"); likely same person but not certain — leave as two identities until confirmed. |

## Deliberately NOT merged (name overlap is coincidental / different entities)

- No X/YouTube cross-listing found for: Spencer, Sean Longden, Troy, Andre Haykal Jr, Alex Heiden, Shaurs, Daniel Fazio, Varun Mohan, Yassin Baum, Nick Konstantinidis, Treg, Kyle Norton, Will Allred, Tom Osman, Cody's near-namesake check done above, Jason Zhou, Will Breton, Alex Zartarian, Aryan, Leonardo, Rob Hallam.
- Org/brand/AI accounts kept single-platform and never person-merged: Prime Intellect, Porkbun, Flapping Airplanes, Instantly.ai, Client Ascension, Claude (`@claudeai`), Iman Gadzhi, Years Progress, Cua (`@trycua`), DeepSeek.
- YouTube-only, no X presence: Andrew Huberman, Alex Berman, Lex Fridman, Reply, Levi Munneke, Jordan Crawford (Blueprint), Woodpecker.co, Rick Astley, EmailBison, GTM Talks by AI Ark.

## Correct behavior this mapping must produce (Littlebird's "done looks like")

1. `research(author="Eric Nowoslawski")` returns ONE evidence pack containing BOTH the 33 X posts (`@ENowoslawski`) and the 45 YouTube transcripts (`@ericnowoslawski`).
2. `per_author` budget is interpreted **per canonical person** (non-optional cross-cutting point) so the two source rows do not compete and throttle one voice.
3. Interim (rider d): until/whenever the full migration is not applied, `AMBIGUOUS_AUTHOR` must show **platforms + counts** — e.g. candidates `Eric Nowoslawski: X @ENowoslawski (33), YouTube @ericnowoslawski (45)` — so the user can pick, never a bare "candidates @a, @b".
4. Identity is a *grouping key only*: per-source `author_id` rows, counts, metrics and capture joins stay intact. This is a mapping layer, not a collapse of source rows (Littlebird rider 1).

## Completeness proof (verified 2026-11-20, this segment)

Pulled the FULL lists (`list_experts(limit=1000)` → **197 X authors / 19 YouTube channels**, not just the default top 40/19) and machine-checked cross-platform overlap:
- **Exact handle matches (case-insensitive), 4:** `cbwritescopy`, `coldemailchris`, `mitchellkeller_`, `nickabraham12` (→ Christian Bonnier, Christian Plascencia, Mitchell Keller, Nick Abraham).
- **Full-name matches, 6:** Cody Schneider, Dean Fiacco, Eric Nowoslawski, Mitchell Keller, Nick Abraham, Taylor Haren.
- Union of the two sets = **exactly 8 distinct people**, which is precisely the 8 rows in the curated merge table above. **No cross-platform duplicate is hidden beyond the top 40** — the map is complete for this archive. Parser note: `list_experts` prints X as `handle | name`, YouTube as `name | handle` (opposite order); an early parser swapped these and falsely reported 0 handle matches, corrected here.
- The Harsh/Harshbir Singh pair is not an exact name match and stays in the DO-NOT-MERGE section, as intended.

## Gate status

- Littlebird endorsement: YES (D-063 batched ruling, option a + riders).
- OF row filed: YES (OF-185 OPEN in `ObservedFailures.md`).
- Counsel >9.4 for the protected implementation method: **PENDING** (one counsel thread launched this segment; no competing thread). No protected file is edited until it returns and clears the gate.
