# D-081 — ObservedFailures.md truthful shrink (work-area owner)

Standing user directive D-081 (see `docs\DIRECTIVE-D-081-SHRINK-OBSERVED-FAILURES.md`): transformation stays ON and project is NOT half-complete until `ObservedFailures.md` truthfully halves (~180 KiB handover baseline → ≤~90 KiB), with every byte below better. Reduction must come from genuinely solved/closed problems — never relabel, hide, delete, or move honest open records. Never idle while high.

## Measured state (current: 2026-11-20, after rule-3 archive)

- **Active ledger `ObservedFailures.md` = 98,868 bytes**, 65 `| OF-` rows (63 active/open + 2 newly-FIXED OF-053/OF-084) + 1 closed-history pointer line, 55 remaining detail sections. This replaced the pre-archive 124,527-byte / 186-row / 877-line file.
- `ObservedFailures_CLOSED.md` = 24,215 bytes: **121 verified-FIXED/Merged one-line stubs moved verbatim** (111 FIXED + 10 Merged), full detail in git `80bf9a5` + evidence files. Nothing deleted.
- Already achieved: ~214 KB at directive recording → 98.9 KB active ledger now (~54% cut). ~8.9 KiB above the ≤~90 KiB target — needs genuine NEW closures from the soak, never relabeling.
- (Baseline audit figures, pre-archive: 124,527 bytes, 123,942 chars, 877 lines, 186 rows; status split 111 FIXED / 10 Merged / 54 PARTIAL / 8 OPEN / 2 DEFERRED / 1 INVALID; 86,602-byte detail block L196–L877 in 57 sections, all PARTIAL/DEFERRED/OPEN.)

## Structure (why the file is still large)

Two distinct parts:
1. **Compressed table, L1–L194** — 186 one-line rows. Exact Status-column distribution (verified 2026-11-20): **111 FIXED** (104 plain + 4 `FIXED (9d03cf3)` + `FIXED at the run finalizer` + `FIXED (e8b75a3)` + `FIXED (next_llm_job reordered)`), **10 Merged** (9 `Merged` + 1 `MERGED`), **54 PARTIAL**, **8 OPEN**, **2 DEFERRED**, **1 INVALID** — sums to 186. Correction: the "82 `resolved (see git history)`" figure is the *Next-action* text on FIXED rows, not a separate status; do not double-count it. No duplicate OF ids; 5 gaps in the 1–191 range (10/13/14/15/24) are historically merged/retired. This part is already compact (~37 KB for all rows).
2. **Legacy detail block, L196–L877** — 684 lines / **86,602 bytes**, i.e. ~70% of the file, in 57 `## OF-XXX` detail sections. Cross-referenced every section against the table: **54 PARTIAL + 2 DEFERRED + 1 OPEN — ZERO already-closed rows.** So none of this block is "resolved detail already archived"; it is the honest open/partial record and must stay until each row is genuinely closed.

Note: the row-attribution script shows `OF-191` as an 86,909-byte "block" only because it is the last table row and the whole detail block follows it. `OF-191` itself is a one-line OPEN row; it is not the cause.

## Honest reduction paths (only these count)

1. **Close a PARTIAL row** only with installed-build evidence that the defect no longer reproduces (evidence pointer + honest status change). On closure, that row's detail section may be archived to git/evidence per the compression protocol — the byte drop then reflects genuine solved work.
2. **Re-probe a DEFERRED row** against the installed build (needs browser access; currently owned by the soak child — do not disturb the single browser stream).
3. **True OPEN rows** (`OF-191` platform/kind filter asymmetry, `OF-183` inert Account Mismatch Policy select) require real repro/spec or a product decision from Bharat — not closable by relabeling.

Do NOT: mass-relabel PARTIAL→FIXED; delete detail sections while the row stays open; compress open-row prose just to shrink bytes; archive a row that is not verified closed.

## Candidates worth a genuine closure pass (evidence may already exist in-file)

Several PARTIAL rows' "Tried / results" already state fixes installed + tests PASS, with only speculative/NOTRUN edge cases left. Each must be checked individually for real installed-build proof before any status change. Start with soak-adjacent ones where this session has fresh evidence:
- `OF-002` (X stalls without terminal failure) — soak has produced terminal failure reports (`MANUAL_RUN_FAILED`, `X_DISPATCH_INITIAL_SEND_FAILED` with retryable flag) and acknowledged pause/resume control; check whether "reports its cause + acknowledged control" is now fully met or still partial.
- `OF-005` (X capture completeness / navigation reliability) — the 40s NAVIGATE fix (`364c941`) is installed and live-validated (ord 101 breakthrough); narrow the remaining exception scope honestly.
- Rows whose "Not yet tried" is only a NOTRUN of an exotic edge case — verify whether the core scope is actually closed.

## Constraints

- Browser is owned by the single soak child; main does NOT touch browser/DB/Core-write during the soak. Installed-build verification that needs the browser must be deferred to a no-active-run boundary or delegated through the child's cycle prompt with counsel.
- Root docs `project&session notes.md` / `project intelligence.md` are at their 25K/55K ceilings — all D-081 records live here, not there.
- Littlebird end-of-work ask remains blocked until soak target OR honest exhaustion AND this file is ≤~90 KiB.

## Progress log

- 2026-11-20: structural audit recorded; no status changes made (no genuine new closure evidence gathered yet). Byte count 124,527. No rows relabeled/deleted/archived.
- 2026-11-20: post-archive re-audit of all 52 remaining PARTIAL rows — NONE has a next-action that delegates its residual edge to another OF id (the OF-053→OF-135 duplicate-ownership pattern was unique). So there are no further honest "duplicate-owner" closures available; the last ~9 KiB requires genuinely NEW installed-build evidence from the soak. Do not re-scan for cheap closures.
- 2026-11-20 (structural re-audit, `_d081_residual.py`): ledger = 99,014 B, 65 rows (52 PARTIAL / 8 OPEN / 2 FIXED / 2 DEFERRED / 1 INVALID), 55 detail sections. ALL 55 sections belong to non-RESOLVED rows; the 2 FIXED rows (OF-053, OF-084) are one-line stubs with NO detail section, and there are 0 orphan sections. So protocol-compliance compression is EXHAUSTED — every remaining byte is full detail that the governing rule REQUIRES for an open/partial/deferred record. Further shrink is impossible without genuinely closing one of those records with new verified evidence. Do not re-audit structure again.
- 2026-11-20 (D-082 repro evidence — HONEST GROWTH, not a regression): ledger 99,014 B -> 99,488 B (+474 B) after adding live-repro evidence pointers to the next-action cells of OPEN rows OF-185/186/187/189/191 (evidence files `docs/OF-185-CROSS-PLATFORM-AUTHOR-REPRO-2026-11-20.json` and `docs/REPRO-OF-186-187-189-191-2026-11-20.md`). This is D-082 (test-like-user) work faithfully recorded on OPEN rows; it grows the ledger and moves slightly away from D-081's size target, but it relabels/hides/deletes NOTHING and no record was closed — fully compliant with the "never relabel/hide" rule. D-081 stays ON; shrink still requires genuine NEW soak closures only.
- 2026-11-20 (D-082 gap 8 / OF-192 — HONEST GROWTH, counsel 9.5/10): a new real gap found by main's user-level citation sweep (`read_source(@box:bN)` ignores the box span) filed as its own OPEN row OF-192 + cross-links on OF-186/OF-190 + directive gap 8; full detail in `docs/D-082-READ-SOURCE-BOX-REF-GAP-2026-11-20.md`. Folding into OF-186 was REJECTED (9.5/10) — it would leave a distinct gap unfiled by the D-082 anti-drift invariant; D-081 does NOT reward minimizing open-row count (it requires shrink via SOLVED problems and forbids relabel/hide/delete). Ledger grows by ~one line; this is faithful D-082 recording, no honest record touched. D-081 stays ON; only genuine NEW soak closures shrink it.
- 2026-11-20 (D-082 gap 9 / OF-193 — HONEST GROWTH, counsel 9.6/10): the same citation sweep found another real gap (`related_content(@box:bN)` -> "No relevant passages" dead end; two-video repro + tweet/#118 controls) filed as its own OPEN row OF-193 + cross-links on OF-192/OF-186/OF-190 + directive gap 9; full detail in the shared evidence file. Folding into OF-192 was REJECTED (9.6/10) — `related_content()` has its own `ref.split('#')` at `mcp_research_tools.py:82` and never calls `research._parse()`, so OF-192's fix would leave OF-193 unfixed (different tool/symptom/locus). Faithful D-082 recording; no honest record touched; D-081 stays ON.

- 2026-11-20 (IMPLEMENTED, counsel 9.5/10 two-pass, independent verifier 9/9 PASS; BOM mojibake regression found+fixed): D-081 rule-3 closed-history archive executed. `ObservedFailures.md` 124,527 -> **98,868 bytes** (-25,659). Created `ObservedFailures_CLOSED.md` (24,215 B) with all **121 verified-FIXED/Merged one-line stubs verbatim** (111 FIXED + 10 Merged); replaced them in the ledger with ONE pointer line; the ledger now carries only active/open failures. All 65 active rows + all 55 remaining detail sections byte-identical to HEAD; nothing hidden/deleted. Honestly closed exactly 2 PARTIAL rows: **OF-053** -> FIXED (own backup-pruning scope verifiably fixed; natural daily boundary PASS 2026-11-19 byte-exact; residual low-disk UI explicitly handed to OF-135, whose Related already lists OF-053) and **OF-084** -> FIXED (fix installed + regression-covered; all 19 channels/915 videos swept, zero multi-track, branch cannot manifest, none fabricated). **OF-094 deliberately KEPT PARTIAL** (44px responsive branch never rendered at <=640px — inspection only; honest uncovered case). Now 63 active/open rows + 2 newly-FIXED = 65 OF rows + pointer. Counsel's first-pass "cannot advance" verdict was refuted: rule 3 explicitly permits archiving verified-closed history with counsel+evidence; my correction is recorded in counsel thread ses_e0881478effeJLSUN1Ov3yRxaY. Still ~9 KiB above the ~90 KiB target — transformation correctly stays ON; the last bytes need genuine NEW closures from the soak (browser-owned), never relabeling.
