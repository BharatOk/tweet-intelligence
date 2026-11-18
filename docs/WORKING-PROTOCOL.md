# Working Protocol - evidence, browser, verification & ledger mechanics

Topic-owning file for Work Area G's mechanics. Goal-level definition and the user standards
live in `project intelligence.md` (Work Area G); this file owns the detail so that document
stays inside its size budget. One home per fact: if a rule here changes, change it here.

## The ledger is a symptom list, not a plan (D-049)

`ObservedFailures.md` records every app-related failure with Status, established cause (never
stronger than evidence), Evidence, Tried/results, Not-yet-tried, Dependencies, the single
smallest next action, Classification and links. Edit in place with stable IDs; preserve
NOTRUN/BLOCKED; retire only fully verified fixes; git history is the audit trail. It is read to
*notice patterns*, never to work through row by row.

## What a real fix is

A fix is real when the installed system demonstrably stops doing the bad thing, and the
failure stops accruing on its own. Closing a row because a test passes, a build is green, or a
flag changed is not a fix (D-008/D-039).

## Browser discipline

Signed-in browser, one command stream; the user's x.com/home tab is untouched; owned
background tabs only; remote debugging "Allow" at most once per workday (auto-clicked by the
`BraveDebugWatcher` task - never click it manually); every browser-use command uses a timeout
>= 900000 ms; never kill the browser_harness daemon, never `browser-use --reload` unprompted,
never touch brave.exe or user tabs.

## Verification

Prefer `opencode/beam` subagents for verification (medium effort, high for complex diagnosis).
Require written PASS evidence; never claim live PASS from builds, fixtures, flags or counts.
Run a counsel check at load-bearing conclusions before implementing.

## Higher-risk forbiddens (reaffirmed by Littlebird)

No killing browser_harness, no `browser-use --reload`, no user-tab touches, no second DuckDB
owner, no direct production DB opens, no git history rewrites, no deletions beyond
D-042-verified caches.

## Closed paths (do not revisit)

Gemini HTTP-only Start; broad-kill/duplicate Core; longer readiness alone; same-tab Back;
temporary collection window; restore/focus a minimized user window; observer restart/exact-anchor
requirement; single-job-only volume rule; partial-as-complete, placeholder vectors,
queued-as-saved; inbuilt browser trial; unsafe DB limits, prepacking, checkpoint or model-unload
shortcuts; one-track shortcuts; isolated inference as installed proof; app-only conduct
investigation; append-only history and mandatory orchestration.

## Document protocol

`project intelligence.md` plus `project&session notes.md` are the sole copies at repo root.
Both are divided into work areas A-G; one home per fact; over-budget subjects move to
topic-owning files with a one-line pointer. On checkpoint: run the extraction script (D-046),
invoke conversation-to-project-claude incrementally (only the segment since the prior
compaction), then read both documents. Never treat AGENTS.md text as a user prompt. The
filenames with spaces are the approved spelling - do not rename them.

## Test commands

Python: `.\.venv\Scripts\python.exe -m unittest tests.unit.<module>` from the repo root; the
whole backend is `.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"`.
Extension: `node node_modules/vitest/vitest.mjs run --config config/vite.config.ts <file>`;
types: `npx tsc --noEmit` from `config/`; content build: `npm run build:content` from `config/`.
