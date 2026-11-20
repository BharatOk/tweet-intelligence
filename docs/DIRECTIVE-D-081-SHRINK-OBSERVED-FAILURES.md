# D-081 — SHRINK `ObservedFailures.md` BY AT LEAST HALF; TRANSFORMATION STAYS ON UNTIL IT DOES (PERMANENT, CORRECTIVE)

Status: **PERMANENT, direct user directive, 2026-11-20. Amendments D-048 (transformation completion gate) and D-080 (no blockers).**

## Bharat's verbatim words (recorded exactly)

> Another thing I've noticed that I want to point out. my transformation ask was that the with after the transformation the size of the observed failures file should go by at least half. and the smaller the size the better since that means the least amount of or zero active failures. but I've noticed that since that file was handed over to you its size has now grown to 200 kilobytes. you cannot turn off your transformation mode nor declare this project even halfway complete when until the size of that file truthfully radically decreases because when a lot of the problems are solved. add all this in the context documents too. how can you ever sit idly when the size of this file is too high. continue plz

## Measured facts at recording (read-only, this session)

- `ObservedFailures.md` current size: **214,043 bytes (~209 KiB)**, 1,157 lines, **174 `| OF-` table rows**.
- Earliest git revision available (`6427538`, 2026-10-12): **180,283 chars** — i.e. the file has GROWN ~19% since the handover-era baseline, not shrunk.
- D-048 already said: transformation stays ON until at least half of the 100+ observed failures are verifiably solved or gone; a ledger with 100+ entries is itself evidence the code is not good enough.
- D-081 sharpens D-048 with an explicit, measurable target: the FILE SIZE must truthfully halve (toward ~90 KiB or less from the ~180 KiB handover baseline, and every byte below is better), and the reduction must come from **problems genuinely solved**, not from relabeling, hiding, or deleting honest records.

## The rule, made operational

1. **Transformation mode stays ON and the project is NOT "halfway complete"** until the file has *truthfully* shrunk by at least half. No declaration of completion, no turning off transformation mode, no Littlebird end-of-work ask while the file is still large.
2. **The metric is byte size of `ObservedFailures.md`, trending down toward zero.** "The smaller the better since that means the least amount of or zero active failures." A growing file is active proof the transformation is NOT done.
3. **Reduction must be earned by solved problems.** Close a failure only when the defect is verifiably fixed on the installed build (evidence recorded, status changed honestly). Never reach the number by silent deletion, status-only relabeling, hiding rows, or moving honest records out of sight. Archiving fully-closed history to a separate file is allowed ONLY if the ledger's honest open-failure record is preserved and the size drop reflects genuinely closed work (counsel + evidence first).
4. **Idle is impossible while the file is high.** reinforces D-079/D-080: with a ~209 KiB ledger there is always concrete work — re-probe a deferred row against the installed build, fix a real gap, or close a proven-fixed entry. Never say "nothing to do / blocked / gated."
5. **Never fabricate a closure.** Every status change cites the exact installed-build evidence (MCP/HTTP/test) that proves the failure no longer reproduces. A NOT PROVEN / PARTIAL row stays so until proven otherwise.
6. **Reconcile the embeddings verifier's newly-found gaps honestly** (D-080): they are real defects and must be driven to closure like any other row — filed with evidence if not fixed in the same pass, never suppressed just to make the file smaller.

## Relationship to other directives
- Amends D-048: replaces the qualitative "at least half of 100+ failures solved" with the concrete byte-size halving target + the no-halfway-declaration rule.
- Compounds D-079 (test everything, never idle) and D-080 (full access, no blockers): the ledger size is now the primary visible progress metric for transformation mode.

## First actions under D-081
- Establish the exact handover baseline and the required target size; record the starting number.
- Audit what is driving the 214 KB (per-entry verbosity vs genuinely-open rows); decide the honest reduction method with counsel before editing.
- Drive open/re-probe-able rows to verified closure on the installed build, one evidenced commit at a time.
