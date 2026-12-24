# Work Area G - protocol

> **Live Status (2026-12-25 — Loop 26 / ACTIVE_PLAN v26):**
> - **Mega-Wave 114:** `280` tracked files; Go `9/9` (`go vet` 0), Vitest `41/41` (`323/323`), Python `49/49`; cold MCP `initialize` `422 ms`, `/v1/status` `160 ms`, `/health` max `59 ms`; 8/8 zero-window tasks `Hidden=True`; binaries `vcs.modified=false`; all living `.md` docs synced (`D-093`/`D-134`).
> - **Auditor routing (`bd5205c`, 2026-12-25):** primary auditor = `T3 deepseekfree@higheffort` (single auditor; stop strictly `> 98.9` on `0.0-100.0`); `D-124`/`D-126`/`D-127`/`D-131`/`D-135`/`D-136`/`D-137` clauses superseded/amended by `bd5205c` + Bharat 2026-12-25 override (see `project intelligence.md` Standing Directives); lean context (`D-135` as amended) feeds mandatory bd5205c audit docs + `project intelligence.md` + assigned area docs only.

## 1. What "Done" looks like to him & how things are supposed to work

He never watches this work. He only ever sees its absence of noise.

- The ledger is near-empty, and what remains is an honest NOTRUN with a named reason rather than a comfortable pass.
- Failures stop accruing because the code stopped generating them, not because the rows were closed.
- Nothing in the app ever tells him a comfortable lie, and nothing asks him to re-approve something already settled.
- No session stops to ask him a question Littlebird can answer, and no session spends his time re-deriving what the documents already hold.
- When he does look, the record of what was tried, what was proven and what is still open is short enough to read and specific enough to trust.
- What he would call a failure: a green build presented as a fix, a test suite presented as live proof, a ledger worked row by row for months while the underlying code stays the same.

## 2. All user standards

- The ledger is read for patterns, never worked row by row (D-049). A hundred open rows is evidence the code is not good enough, not a queue to grind.
- A fix is real only when installed behaviour changes and the failure stops accruing; a green build, a passing test or a changed flag is not a fix (D-008/D-039).
- Never claim live PASS from builds, fixtures, flags or counts; preserve NOTRUN/BLOCKED honestly.
- Read a requested file whole in the main session, never a summary of it (D-011).
- Stage named files only; commit and push each intended change; never mass-stage CRLF noise (D-012).
- Browser work: one command stream; his `x.com/home` tab untouched; owned background tabs only; timeouts >= 900000 ms; never kill Brave or `browser_harness` daemons; never run two browser-use invocations concurrently.
- Advisor protocol: Littlebird only, default mode, one batched prompt per exchange, new chat when long (D-050/D-056/D-058). Claude is never consulted.
- Run a counsel check at load-bearing conclusions before implementing.
- Both documents stay divided by work area with the two required subsections detailed; one home per fact; over-budget subjects move to a topic-owning file with a pointer.

## 3. Do not revisit

- Working the ledger row by row. Hard no (D-049).
- Presenting a build, fixture, flag or count as live proof. Hard no.
- Erasing or omitting an untested failure. Hard no.
- Mandatory orchestration / delegation-only execution. Hard no (D-013).
- Claude as advisor or endorser; the cancelled prompt. Hard no (D-063).
- Asking him a question Littlebird or the documents already answer. Hard no.
- Killing Brave or `browser_harness`; `browser-use --reload`; touching his tabs. Hard no.
- Mass-staging the working tree. Hard no (D-012).
- Rewriting or amending pushed history. Hard no.
- Legacy Python/DuckDB backend, Chrome-extension capture, or overflow evidence docs as a working path. Hard no (`D-134`).

## 4. Audit loop protocol (`D-126` / `D-127` / `D-131` / `D-133` / `D-134` / `D-135` / `D-136`)

### `D-126` - Mandatory 4-rule audit loop (PERMANENT)
1. **Rule 1 - Latest product + latest docs:** sync VM == `origin/master` == laptop to one SHA (`D-119`/`D-120`) and give every auditor the latest product (2-commit provenance: source then binary-only rebuild with `vcs.modified=false`) and the latest lean context (`D-135`).
2. **Rule 2 - Neon independent adversarial empirical audit every round:** Neon itself audits living docs vs the live product (`D-124`), never relying only on third-party auditors, and explicitly hunts: *"Are there any gaps that would disappoint Bharat?"*
3. **Rule 3 - Empirical live proof only (never code-only):** every claim, fix, score and sign-off needs live runtime evidence against installed binaries, live SQLite, live HTTP/MCP endpoints.
4. **Rule 4 - 100% A-to-Z T3 final-response reads:** zero truncation, no workarounds, no excuses.

### `D-127` - 2x consecutive honest `>= 9.9/10` release gate (PERMANENT)
- Never stop until **ALL auditors** (Neon self-audit AND the third-party auditors) honestly give `>= 9.9/10` to **EVERY** work area (`A`-`J` + `X-BM`) **TWO CONSECUTIVE ROUNDS**.
- Continue autonomously through build -> deploy -> audit loops. Overwrite `audit_log.md` in place each round (zero appended history; self-audit file retired under `v3.1`).

### `D-131` - Gap-only third-party reporting (2026-12-19)
Third-party auditors report ONLY gaps (severity + exact evidence) and honest numerical scores. They never propose fixes; Neon plans all fixes.

### `D-133` - GitHub MCP push-first execution (2026-12-19)
Use the GitHub MCP push-first for repo operations; `TI Glm` is strictly Windows-only.

### `D-134` - Repo & context purge (2026-12-19, PERMANENT)
Dead/retired files, the legacy Python/DuckDB backend, Chrome-extension remnants and overflow docs are deleted; living docs stay crisp and under their caps. Never re-introduce a retired tree; one home per fact.

### `D-135` - Lean auditor context protocol (2026-12-19, PERMANENT)
- **NEVER** feed `context/AUDIT_LOOP_PROTOCOL.md`, `audit_log.md`, `ACTIVE_PLAN.md`, or ANY unneeded file to auditors (prevents context rot).
- Feed auditors **ONLY** `project intelligence.md` + their assigned `work areas/*.md` file(s).

### `D-136` - Auditor routing (2026-12-19, PERMANENT, supersedes `D-132` for Tweet Intelligence)
- **Primary auditors:** **3 Gemini Tasks web threads with `Neon` as the selected model** - create, steer and message those threads.
- **Full fallback auditor:** T3 **`SubQ Savant 1.4` (`max`)** - unchanged.
- **Mechanical / non-open-ended execution** (builds, deploys, file writes, doc sync): `opencode/muse-ember-1.1-free` (`max`), fallback `SubQ Savant 1.4` (`high`). **Never** use the reasoning auditors for mechanical work.

## 5. Open loops / tasks / jobs

- **Drive the ledger toward emptiness for the right reason** - generators removed, not rows retired.
- **Keep residual NOTRUN classes visible** and exercise them when free (never by disturbing his window).
- **Keep the document split honest:** root registers plus per-area owning files, all inside budget, each area carrying the two required subsections.
- **Compaction protocol** on every checkpoint: extract, incremental update, read both documents.
- **Advisor hygiene:** one batched prompt, default mode, new chat when long, never technical questions.
- **Transformation-mode exit:** when the ledger has collapsed for the right reason, ask Littlebird to confirm turning it off (D-045) and for next goals (D-041). Do not stop.

## 6. Current state (Loop 6 Stage 3 / ACTIVE_PLAN v7, Loop 2 External Audit @ `6e3c956b`)

- Tracked repo files: **288**.
- Suites: Go **10/10** PASS (`go vet` 0), Vitest standalone dashboard **41/41** files (**326/326** tests incl. `OverviewTab.bookmarks.test.tsx`), Python **58/58** OK (`UserByRestId` + `404 != auth expiry`).
- Loop 1 External Audit (`SubQ Savant 1.4 'Max' Effort`, `ordinal:53`): `Locked-1: 88`, `Locked-2: 85`, `Area E: 92` (Bird's-eye: `A: 68`, `X-BM: 92`, `B: 88`, `C: 93`, `D: 88`, `F: 95`, `G: 82`, `H: 95`, `I: 93`, `J: 94`). Target: `>96` stop, `D-127` `>= 99/100` x2.
- Bridge `HWND=0`, WS `< 10 MiB` steady-state (`6.4–7.6 MiB` measured), `/health` `200` in `96 ms`, wake `672 ms`; 8/8 `\TweetIntel*` tasks `Hidden=True`; `backup` `10,133 ms`, `integrity_check=ok`, **19 tables verified**; `ti-mcp` peak WS/Private `< 24 MiB` (`D-125`).
- Live X Bell Sync (`D-121`/`D-130`): mandatory & green (`run 50579907012`, `471` following, `34` bell-ON handles, `cdp-share` `127.0.0.1:9333` `running: true`, zero prompts). Remaining manual gates: cold-start/reboot & packaging e2e (`NOTRUN`).
- **Vitest & cloud-feed refs (2026-12-19):** plain `cd config && npx vitest run` now `41/41` files (`326/326`) via `config/vitest.config.ts` (root pinned to the repo, absolute includes, `server.fs.allow`); `git fetch origin cloud-x-feed` updates only `FETCH_HEAD`, so read `FETCH_HEAD` or fetch `+cloud-x-feed:refs/remotes/origin/cloud-x-feed` before trusting `origin/cloud-x-feed`.
- **Line endings (2026-12-19):** the Windows working tree is true CRLF (`bare_LF=0`); the Git index/blobs are normalized to LF (`i/lf` per `git ls-files --eol`), so Git blobs must never be described as CRLF.

## Decision Log (moved from project intelligence.md, Mega-Wave 102)

- **Authority/evidence (global).** Later words govern; green builds coexisted with broken behavior, so live proof rules. Model feedback is hypothesis (D-005/D-008).
- **Startup/ownership (C).** Core alone owns SQLite (Go default Wave 9+, DuckDB retired); HTTP/temp inspection avoids a second owner. Never restart a healthy owner (D-028/D-032).
- **Navigation/fidelity (A).** Cloud collector (`cloud-x-feed`) + zero-DOM API + `D-121` bell sync replace brittle DOM scraping; detail-tab identity/quote/end checks remain fallback invariants (D-025/D-026).
- **Rendering/windows (B).** Background tabs/workers must never steal focus or disturb user windows; notice dismissal is cancellation; explicit Resume clears only after ACK (D-017/D-018).
- **Continuation/delivery (B).** Pause preserves source/deadlines; durable seen IDs permit unseen/reordered capture; root/descendants/receipt commit atomically; ACK before outbox deletion; terminal rows immutable (`409`) (D-020–D-024).
- **Network/availability (A/B).** Exclude offline intervals from budgets; distinguish rate-limit cooldown from outage; unavailability is explicit (D-027/D-033).
- **Transcripts (D).** Isolated API worker, full parent/raw cues/hash/track/end/spans/vectors, staging until ACK, no translation substitution, no caption fallback for genuinely uncaptioned videos (D-029–D-031/D-086).
- **Settings/retrieval/resources (E/F).** Fail-closed atomic settings RMW; loopback Host/Origin CORS guard; filters precede ranking; 0 `net/http` / 0 `crypto/*` / `.data < 1 MiB` Go binaries; verified `VACUUM INTO` backups (D-110).
- **Records/conduct (G).** Replace stale lines immediately (D-093); root caps `<= 35K`/`<= 15K` CRLF; 4-rule Audit Loop Protocol + 2× consecutive >= 9.9/10 release gate (D-118/D-124/D-126/D-127); single-SHA pre-flight + full-context read (D-119/D-120).
- **Littlebird authority (global).** Bharat's explicit words always outrank Littlebird (D-064); technical & operational decisions belong to the agent (D-062/D-098).
