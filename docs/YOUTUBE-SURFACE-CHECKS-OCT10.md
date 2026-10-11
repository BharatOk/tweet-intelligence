# YouTube Shorts and stream policy

Source observations: `YOUTUBE-SURFACE-SOURCE-OCT10.json` retains canonical identities, authentic card titles and IDs for current Lex Shorts and NASA upcoming broadcasts, plus verified absent Lex Live tab. NASA was not added to the archive.

Implementation: read selected Videos/Shorts/Live grids; current and legacy Short card formats; proven stream LIVE/Upcoming badges retained as `live_pending`, explicit duration badge on Live grid proves archived replay. Unknown type remains NULL. One nullable videos.content_kind column is added idempotently to existing eight-table databases. Live-pending metadata remains pending without premature caption fetching; next discovery can reclassify an archived replay.

A bounded round-robin grid merge avoids regular videos excluding every Short/stream from the configured cap. The cap limits total discovered candidates and pipeline fetches per channel. This is not a claim of exact global chronological ordering across surfaces whose source dates are unavailable. New-channel bootstrap verifies exact watch-source dates before accepting the seven-day window.

Saved global and per-channel policies govern discovery and already-pending proven kinds. Native RSS discovery joins grid identities to classify kinds and fill beyond the short RSS window; source failures remain explicit. Fixture XML never causes network requests.

Verification: 32 focused discovery/lifecycle/vector-binding tests PASS, including Shorts identity/title, cap/dedup, pending/replay/unknown stream badges, saved policy propagation and no fetch of excluded/pending kinds. Installed controls/discovery filtering and idempotent production migration remain NOTRUN.

Cancellation now polls every0.5s, kills/drains its actual isolated child on Stop/disabled channel and preserves pending/full parents. Worker mock proves kill before120s; installed cancellation remains NOTRUN. Explicit Retry blocked eligibility regression FAIL-before/PASS-after; complete and in-flight rows remain untouched. Source blocks persist a one-hour cooldown, third budgeted local-day block defers until midnight. Early Retry returns409 with deadline and dispatches no fetch. Installed cooldown persistence/UI remains NOTRUN.
