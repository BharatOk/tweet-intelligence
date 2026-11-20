# D-083 — Root-cause and permanently fix EVERY failure and anomaly during the 1000-item soak

**ID:** D-083
**Scope:** A / B (X durability soak), global working rule
**Type:** direct user directive, durable, corrective
**Issued:** 2026-11-20 (after ordinal 97)

## Verbatim

> Clarification: every time an X run fails or anything at all weired happens during a thousand item run, do not ignore it find the root cause yourself and make sure nothing of that sort ever happens again please continue

## Rule (imperative form)

1. During the 1000-item X soak, **never ignore** any run failure, terminal error, or anything at all unusual/weird — no "noticed, not fixed" hand-offs, no treating an anomaly as background noise.
2. For **every** such event, **find the root cause yourself**: read the source and the journal evidence, form a mechanism, verify it against the code and the data. Do not stop at "retryable" or "transient" as an explanation.
3. **Make sure nothing of that sort ever happens again** — put in a real, permanent fix for the defect class, not just a recovery for the single instance. Verify the fix against the installed build (D-039/D-079/D-082), not merely a unit test or a declaration.
4. **Continue** the soak afterward per the standing contract (same child, no item-zero restart, no fabrication, 1000 stands).

## How this relates to existing directives

- Sharpens **D-067** (child reports stuck states/exceptions to main; main fixes the content script): D-083 makes it explicit that main must personally root-cause and permanently eliminate each failure/anomaly class, and must not defer it as "noticed, not fixed."
- Reinforces **D-019** (hold/fix the first missed expansion/thread/article/stall without supervision), **D-076** (verify, do not merely declare a thing gated/blocked), **D-079/D-080** (test everything, full autonomy), **D-082** (test like a user, never assume done).
- Reconciliation with method constraints (unchanged): a permanent fix that touches protected MCP/retrieval/manifest files still needs counsel >9.4 AND Littlebird endorsement (D-054/D-063); an ordinary capture/harness fix needs counsel >9.4 before the method is chosen (D-071). A mid-run fix must not disturb the live run, cause an item-zero restart, fabricate data, or break single-writer/single-browser invariants. D-083 grants no shortcut past those gates — it removes the option to ignore or merely hand off an anomaly, not the requirement to fix it safely and verifiably.

## Known anomaly classes under this directive (owner files hold live detail)

- **Re-pause on resume** — ROOT-CAUSED & FIXED (`374a997`: durable claim + outbox IDB lifecycle; validated ord 92).
- **`detail_navigation_timeout` on the 10 s `NAVIGATE_X_DETAIL` budget** — terminal failure class confirmed ord 97; measured cold round-trip ~9,996 ms vs 10,000 ms budget. Permanent fix PENDING under this directive (needs counsel >9.4; a mid-run extension reload would disturb the live run, so apply at a safe boundary).
- **Upsert-only stall / top-of-feed re-scan after resume** — root cause found (`worker.ts:928-931` reloads `/notifications` at TOP on resume; D-072 disables the overlap stop). Not a data-loss failure; the "reach genuinely-new older posts" decision is counsel-gated separately.

Live evidence and next actions live in `work areas\A - X capture (notes).md` and the soak journal.
