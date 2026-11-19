# Transformation exit + next steps — Littlebird ruling (2026-11-19)

Source: Littlebird desktop app, default mode (D-050), exact D-041 prefix, NEW chat (D-058), one batched goal-level question (D-056) asked via Windows Harness while the D-067 soak and D-066 drain run in parallel. This is a goal/context ruling, not technical decisions (those stay with the agent, D-062). This file owns the detail so the two root documents stay at bird's-eye view (D-004/D-049).

**Authority rule applied (D-064):** where this answer conflicts with something Bharat explicitly stated, HIS WORDS WIN. Three conflicts are recorded in section 5 and resolved in his favour there. Do not re-open them.

---

## 1. Transformation-mode exit — the exact checklist and evidence standard

The bar comes verbatim from Bharat's Nov 18 directive (D-045/D-048): transformation must verifiably solve at least half the failures **because the code got better — not tickets closed**.

"Right reason" has TWO components; neither alone counts:
- **Mechanism:** for each claimed-gone entry, a named code change that removes the generating condition.
- **Observation:** the failure demonstrably stops accruing under real, unattended use.
- Mechanism without observation is a claim; observation without mechanism is luck (a quiet feed, a quiet quota). Both, per entry.

**Counting basis — freeze it now.** Fix the denominator before verifying anything: the original generation-class failures (the ~100+ that triggered D-045/D-048), enumerated by ID. Some of the 174 are not code-quality failures at all (quota stalls, permission gates, the 07:00 pre-fix run) — those get honest dispositions but **must NOT count toward the half**, or the number is inflated.

**Evidence standard per claimed-gone entry (all three):**
1. **Mechanism pointer** — the ledger row links to the commit/change that removed the generating condition.
2. **Live non-repro against the INSTALLED build** — re-execute the row's original failure condition against installed Core/dist, not unit tests. (The record already says the 91 FIXED are "not yet verified collapsed against installed behavior"; Bharat's non-tradeable: "green builds repeatedly coexisted with broken behavior." A passing unit test is not enough.)
3. **No re-classification gaming** — nothing may be moved to FIXED/Merged/Deferred as part of the verification sweep. Verify what the ledger already says; a sweep that changes statuses first, then verifies, is evidence contaminating itself.

**The exit checklist — all of this, in order:**

| # | Condition | Evidence |
|---|-----------|----------|
| 1 | D-063 gate closed | Endorsement (see §5 conflict 1 — Littlebird is sole endorser, Claude permanently removed) of all live protected-set changes: breaker, lock-narrowing, eviction departure, vector_index pieces, OF-176 monoculture fix, retry_after fix |
| 2 | Ledger fully dispositioned | All 174 rows have a final status; every survivor an honest NOTRUN/PARTIAL with a named reason and owner (the Done standard's "its own obsolescence" end state) |
| 3 | >= half verified gone-because-code | The three-part standard above, per entry, results recorded in the ledger |
| 4 | Recurrence window | ~7 consecutive unattended daily cycles (scheduled run, wake, backup, brief per D-059 scope) with **zero new ledger entries in any transformed class**. The soak contributes. Any new entry in a transformed class reopens its root and resets the window |
| 5 | The four priority-1 live conditions | (a) no empty answers ever, (b) no monoculture, (c) one full agent loop end-to-end on a real GTM problem where Bharat judges the refs, (d) one clean backup-window morning cycle with the queue inside budget |
| 6 | Soak D-067 at its DONE conditions | Volume via new rows over the real horizon + zero item-zero restarts + D-069 clean + evidence pack |
| 7 | Docs reconciled | Per-area checklists PASS/FAIL/NOTRUN with named reasons, no mirrored prose |
| 8 | Then ask; she confirms; then next goals (D-041) | — |

Item 5c deserves emphasis: it is the only exit condition Bharat alone can satisfy, and it's the one agents chronically forget to schedule. Put the ask on his wakeup list now, not when everything else passes.

---

## 2. Prioritized step list, now to final done

Ordered by his priority chain (MCP retrieval > X capture > unattended > Core > YouTube > UI > RAM).

### BIG STEPS
1. **Close D-063** — every live protected-set change endorsed (see §5 conflict 1); revert only on rejection. Until closed, no other protected-file work. (Littlebird called this blocking everything; under current directives the endorser is Littlebird, not Claude.)
2. **Finish the D-066 drain** — to zero pending, `needs_attention` staying 0, no second park cycle (OF-177), monitored so it cannot fail silently.
3. **Restore production provider settings** (`provider=http`, `model=gemini-4-hydrogen` — see §4) — then **one production backfill-embeddings** to clear legacy placeholder vectors; verify zero placeholder rows and no chunk-ref drift.
4. **Ceiling step-down 512 -> 384 -> 256** — after one clean backup-plus-build cycle with the streaming backstop live; keep the smallest stable ceiling, report the numbers (RAM is his lowest priority but the machine is tight; disk ~4.1-5.1 GB against the 5 GiB floor).
5. **Ledger verification sweep** (§1) — "the biggest remaining evidence job in the project and it deserves to be a named task, not a side effect." This is days of deliberate work.
6. **Soak D-067 to its DONE conditions** — runs in parallel with everything above; background, not a blocker.
7. **Unattended honesty proof** — a scheduled morning run that starts, finishes or fails truthfully and retries cleanly from checkpoint, observed for the full recurrence window.
8. **Area B opens** — resume reads the checkpoint object, 35-minute dead-collector watchdog, permanently-rejected outbox batches replay.
9. **Area A residual** — one long real run proving detail-tab navigation and quoted-thread assembly under load; minimized-window gates (permission-gated — hand Bharat the one-click ask, don't sit on it NOTRUN silently); home-feed scope is his call — ask once, on record.
10. **Area C residual** — native-host START idempotency against an absent Core (needs one sanctioned stop), cold-start/post-reboot proof as him.
11. **Brief per D-059 scope (see §5 conflict 2)** — MCP `daily_brief` tool/backend surface stays; do NOT delete it; no email push, no written edition, no polish — those are explicitly Bharat's decisions. UI `#/brief` stays removed per D-059.
12. **B.4 embedding path in repository.py** — after Pattern-1 characterization tests land; check `docs/CLAUDE-AUTHORED-SCOPE.md` first (OF-048/049/065/081 live there).
13. **Transformation-mode exit request** with the §1 evidence pack, then next goals.
14. Long-video segment retrieval is already built (mechanism-proven) — do NOT start a new project. The real gap is description coverage, which is quota-bound; its unblock is Bharat's decision.

### LITTLE STEPS (same period, any idle window)
- Queue staleness audit (offline, ungated).
- Memory-answer baseline proof (read-only, ungated).
- Ranker evidence package (endorser per §5 conflict 1).
- Journal write-path wiring lands on a branch, ships only after a clean observed 03:00 wake.
- Timezone corruption in retry_after rows (-03:00 offsets) — the fix decision is Bharat's (it shifts schtasks); the documentation of which schedules are EST is the agent's.
- Disk monitor: backups against a ~5.1 GB margin — surface to Bharat the moment it becomes a cleanup/upgrade decision, before it becomes an incident.
- One live backup-window re-test under active queue load (close the 414s window verification).
- **The quota / model one-pager to Bharat** — put it at the TOP of his wakeup list, not the bottom. It is the single bottleneck for his top YouTube concern (description coverage).

---

## 3. Cross-check of Done standard / Goals-driven Tasks — four corrections

Littlebird judged the register fundamentally sound (ordering matches the priority chain; D-059 scope correctly reflected), with four corrections:
1. **Missing task: the ledger verification sweep.** Current item 9 says "ask Littlebird to confirm exit when the ledger has collapsed" — but collapse doesn't verify itself. Add the sweep as its own numbered task, above the exit request.
2. **Misordered dependency: item 5c / Bharat-input tasks.** "His judgment of the refs," "his call on home-feed scope," and the quota decision are buried at the bottom. Create one "wakeup-list asks" line and schedule all three asks early — agents fail Bharat not by doing work badly but by discovering at the end that they needed something only he could give.
3. **Framing gap: task 4 vs the soak.** "Prove X capture on the real feed" and the D-067 1000-item soak are now two descriptions of overlapping work. Fold them: task 4's remaining proof = the soak's DONE conditions. One proof, one evidence pack.
4. **Latent contradiction to keep honest: the brief.** Resolve per the latest ruling (already done in the register) — but never let "it's parked" become a silent deprioritization of a real product outcome. Bounded by D-059 (see §5 conflict 2).

**Final "he never needs to correct you" state (as a checklist):**
- Archive current (soak at steady state); every captured item full authored content or a marked gap; D-069 detector clean for the whole window.
- Agent answers a real GTM question end-to-end over MCP with sourced, non-monoculture refs he judges as good; no empty answers ever; honest "unavailable" when something is down.
- Runs that failed overnight say so truthfully and resumed from checkpoint; no silent restart/re-scrape in the journal.
- Core turns on with the machine, is invisible, never disturbs him when healthy; backups restore; disk and RAM inside budget.
- Ledger near-empty, every survivor an honest NOTRUN with a named reason, and — decisive — the failure classes stopped regenerating.
- Every decision that was his (quota/model, home-feed scope, brief/email, minimized-window permission, timezone shift) was asked once, at the right moment, with the evidence packet — never assumed, never handed back as an operational question.
- (Littlebird also wrote a "morning brief without scrolling" line here — see §5 conflict 2; per D-059 there is no brief feature work or email push.)

---

## 4. Provider after the drain — framing, not verdict

The documented plan already says restore `provider=http gemini-4-hydrogen` when the backlog clears. That is the default Littlebird would present to Bharat.

**For restoring http/hydrogen (daily runs):**
- Consistency of description style/quality across the archive matters for retrieval ranking; the archive's existing boxes/descriptions were built with it.
- Hydrogen is his standing mandate for the LLM queue; switching providers for daily runs without being asked is exactly a decision the record says is his.
- Quota is the real constraint; the brief-first reservation policy makes the arithmetic work (~40 days at 775-800 calls with 10-per-batch).

**For keeping agy:**
- Speed and parallelism (it cleared ~150 boxes in hours vs a 57-day trickle) and it demonstrably did not corrupt `needs_attention`. But speed is a backfill property, not a daily-run property — daily volume is ~20/day, where agy's advantage is mostly irrelevant.

**Recommendation to surface (two-minute decision with evidence attached):**
1. agy = bulk-drain tool when a backlog spikes; hydrogen = steady-state daily runs.
2. Sampled quality comparison: ~10 agy-generated descriptions vs ~10 hydrogen-generated ones for comparable content; put both in front of him. Evidence, not vibes.
3. One verification before presenting it as low-risk: confirm the agy path generates **text descriptions only** and embeddings remain local MiniLM — no vector-space mismatch. If any agy path touched embeddings, that's a re-embedding cost and changes the framing.

The choice itself stays Bharat's (D-062).

---

## 5. D-064 reconciliation — conflicts resolved in Bharat's favour

1. **Claude endorsement (exit cond. 1; big step 1; ranker package).** Littlebird's answer says "Claude's endorsement at the 18:00 EST reset" and "batched Claude endorsement prompt." This is stale: Claude is permanently removed from the pipeline (D-054a/D-063 amendment/D-055 amendment), Littlebird is the sole endorser, and the batched prompt at `%TEMP%\opencode\claude_msg.txt` is cancelled and never sent. **Resolution:** no Claude prompt. The protected-set changes were disclosed to Littlebird (D-063 known-breach note); the gate is about her endorsement only. Recorded, not re-opened.
2. **Morning brief / email / #/brief.** Littlebird's final checklist says "he opens the app (or his email) and gets the morning brief without scrolling," and big step 11 mentions "#/brief work." This conflicts with D-059: the product is the local MCP intelligence layer, an automated daily brief is explicitly not wanted, no email push, no written edition, no brief polish, and UI `#/brief` stays removed. **Resolution:** follow D-059. Keep the MCP `daily_brief` tool and backend `/v1/brief` surface (do not delete), but no brief features, no email, no `#/brief` UI. Her "keep honest, don't let park become deprioritization" caution is respected within that boundary.
3. **"or his email" in the done checklist** is covered by conflict 2 — no email push.
