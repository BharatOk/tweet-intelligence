# D-081 — ObservedFailures.md truthful shrink (work-area owner)

Standing user directive D-081 (see `docs\DIRECTIVE-D-081-SHRINK-OBSERVED-FAILURES.md`): transformation stays ON and project is NOT half-complete until `ObservedFailures.md` truthfully halves (~180 KiB handover baseline → ≤~90 KiB), with every byte below better. Reduction must come from genuinely solved/closed problems — never relabel, hide, delete, or move honest open records. Never idle while high.

## Measured state (2026-11-20, main, read-only)

- File: `ObservedFailures.md` = **124,527 bytes**, 123,942 chars, 877 lines, **186 `| OF-` table rows**.
- Already achieved: ~214 KB at directive recording → 124.5 KB now (~42% cut) via the established D-081 compression protocol (resolved rows reduced to one line; full detail retained in git history at pre-compression commit `80bf9a5` + evidence files).
- Remaining to hit ≤~90 KiB: **~32 KiB** of genuine further closure.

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
