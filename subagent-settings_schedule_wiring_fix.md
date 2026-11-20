# Settings-to-scheduler wiring diagnosis

## Result
No code was changed because the schedule semantics needed for the requested mapping are not specified consistently enough to choose safely.

## Evidence
- `outputs/ACCEPTANCE.md:21`: Gate 17 says “X extension scheduling and core YouTube scheduling run independently at the configured local time.”
- `outputs/REQUIREMENTS.md:12`: X and YouTube “schedule independently at configurable local time.”
- `outputs/API-CONTRACTS.md:15`: X starts from an extension alarm; “the core independently schedules YouTube.”
- `backend/tweet_intelligence/config.py:16-20`: persisted defaults include X `09:00`, YouTube `09:30`, shared `timezone`, and `automatic_enabled`.
- `backend/tweet_intelligence/scheduler.py:529-545`: `is_source_due()` preserves automatic enablement, reads shared `timezone`, then independently selects `x_time` for X and `youtube_time` for YouTube.
- `extension/src/ui/components/SettingsView.tsx:15-26, 184-247`: Settings presents one “Daily Ingestion Schedule” hour/minute/time-zone tuple. It normalizes time from `x_time`, then saves the tuple as `local_hour`, `local_minute`, and `time_zone`.
- The current contract does not define whether the single UI time controls X only, controls both sources (which would eliminate the existing distinct 09:00/09:30 schedule), or should become two source-specific UI times.

## Decision needed before source edits
Choose one:
1. The existing Settings time controls X only; YouTube keeps its independent persisted `youtube_time`.
2. The existing Settings time controls both X and YouTube.
3. Settings should expose separate X and YouTube time controls.

The delegated brief says to stop if this distinction is ambiguous, so I stopped before changing `config.py`, `scheduler.py`, tests, or the UI.

## Verification boundary
No tests were run. No live runtime schedule check was attempted. The existing worktree contained unrelated dirty and untracked files at inspection; none were modified by this task.
