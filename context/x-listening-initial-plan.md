# X Account-Level Notification & Follow Listening — Initial Architecture Plan (`D-121`)

**Status:** Implemented in Wave 68 (`edeeee2`), hardened in Mega-Wave 69–70 (`abe600d6`, Loop 11 Area A `8.3/10`, 0 P0s, `handles_polled=32`), and explicit refspec + `origin/$Branch` diffing verified live in Wave 71 / Loop 12 (`2d7d0dbc`, 33 handles / 811 records)
**Date:** 2026-12-17
**Owner:** Tweet Intelligence (`Area A — X Capture & Cloud Collector`)

---

## 1. User Problem & Requirements (Verbatim Intent)

Bharat manages his curated X expert list across **multiple devices and browsers** (Brave on Windows 11, Chrome, and the X mobile app on his phone):
- Sometimes he **follows a new expert and turns ON post notifications (bell icon)** — including new experts added over the last few days.
- Sometimes he **turns OFF notifications** for an expert while still following them.
- Sometimes he **unfollows** an expert completely.

**Hard Constraints:**
1. **Account-level source of truth:** Must reflect X's server-side account state regardless of whether changes were made on phone, Chrome, or Brave.
2. **Zero screen interruption:** NEVER open tabs, NEVER steal focus, NEVER attach Chrome Debugger, NEVER pop up UI/prompts on Bharat's screen.
3. **Automatic on Brave startup + continuous silent background sync:** Whenever Bharat opens Brave, a silent background listener immediately reconciles all bell-ON additions, bell-OFF removals, and unfollows (even those made earlier on his phone), and continues syncing silently in the background.
4. **End-to-end propagation:** Changes must flow automatically to both local SQLite (`watchlist` + `data/x_watchlist.json`) AND the 24/7 GitHub Actions cloud collector without dirtying `master`.

---

## 2. Why the Current System Misses This

Today's Tier-2 collector (`extension/src/xApiCollector.ts`) only polls `https://x.com/i/api/2/notifications/device_follow.json` and posts discovered handles with `mode: "merge"`:
1. **Quiet new experts are invisible:** `device_follow.json` is a *timeline of recent notification tweets*, not the list of accounts with notifications enabled. A newly bell-enabled expert who hasn't tweeted recently does not appear.
2. **Turning OFF notifications or unfollowing is never detected:** Because `mode: "merge"` only adds handles (to avoid dropping quiet experts who didn't tweet recently), turning off someone's bell or unfollowing them never removes them from `watchlist`.
3. **Cloud collector lags behind local watchlist:** `.github/workflows/x-cloud-collector.yml` reads `config/x_watchlist.json` from `master`, so local changes never reach 24/7 cloud collection until manually pushed.

---

## 3. Recommended 10× Architecture: Silent Account-Level Bell Sync

### 3.1. Extension Service Worker — Zero-Tab Authoritative Sync (`extension/src/xWatchlistSync.ts`)
Runs 100% invisibly inside the Manifest V3 Service Worker using existing `cookies` + `host_permissions` (`https://x.com/*`) — **zero new Chrome permissions, zero tabs, zero DOM, zero debugger**.

**Triggers:**
1. **On Brave Startup (`chrome.runtime.onStartup` + `chrome.runtime.onInstalled`):** Fires silently 15 seconds after browser launch so any follows/bell toggles made on Bharat's phone or Chrome while Brave was closed are reconciled immediately.
2. **Periodic Background Alarm (`ALARM_WATCHLIST_SYNC`, every 6 hours):** Catches phone/Chrome changes made while Brave stays open all day.
3. **Belt-and-Suspenders Merge (`device_follow.json`):** Existing notification timeline collection continues to merge active posters between full sweeps.

**Exact Server-Side API Strategy:**
- Read `auth_token`, `ct0`, and `twid` cookies silently via `chrome.cookies.get`. Extract numeric `selfUserId` from `twid` (`u=<id>`). Never log cookie values.
- Paginate X's signed-in Following endpoint:
  ```
  GET https://x.com/i/api/1.1/friends/list.json?user_id=<selfUserId>&count=200&skip_status=true&include_user_entities=false&cursor=<cursor>
  ```
  with headers: `authorization: Bearer <X_WEB_BEARER>`, `x-csrf-token: <ct0>`, `x-twitter-auth-type: OAuth2Session`, `x-twitter-active-user: yes`, `credentials: 'include'`.
- **Every returned user object carries the authoritative server-side bell state:**
  - `user.notifications === true` → **Bell ON (Active Expert)** → included in authoritative set.
  - `user.notifications === false` → **Still following, Bell OFF** → excluded (removed if previously watched).
  - User absent from complete pagination → **Unfollowed** → excluded (removed if previously watched).
- **Completion & Safety Gate:**
  - Only mark `completePagination = true` if every page returned HTTP 200 and `next_cursor_str === "0"` (safety ceiling: 25 pages / 5,000 follows).
  - If any page fails (401/403/429/network error), **abort authoritative replace** (never drop handles on partial data), log a non-intrusive diagnostic note, and retry with exponential backoff on the next alarm.
  - Verify account identity matches `expectedAccount` before dispatching.

### 3.2. Backend Authoritative Diff & Protection (`go/internal/httpapi/server.go`)
`POST /v1/x/watchlist` receives:
```json
{
  "handles": ["..."],
  "mode": "authoritative",
  "source": "x_friends_notifications_sync",
  "complete_pagination": true,
  "total_following": 142
}
```
- **Zero-Wipe Guardrails:**
  - Rejects empty lists (`400 EMPTY_WATCHLIST`).
  - Refuses authoritative deletes unless `complete_pagination: true` (or explicit `force: true`).
  - Existing shrinkage guard (`> 4` handles or `> 20%` of `>= 10`) prevents accidental mass wipes from unexpected API truncation.
  - **Consecutive-Scan Confirmation (for intentional bulk un-notifies > 4 handles):** If two consecutive complete-pagination scans (e.g., >= 30 min apart) return the *exact same* reduced handle hash, treat it as verified intentional user pruning and apply it cleanly.
- **Exact Lifecycle on Add vs Remove:**
  - **Added handles:** Inserted into SQLite `watchlist`, written to `data/x_watchlist.json`, logged with `added: [...]` in response, and triggers immediate silent cloud sync + background catch-up pull so recent posts are indexed fast.
  - **Removed handles (Bell OFF or Unfollowed):** Deleted from SQLite `watchlist`, removed from `data/x_watchlist.json`, logged with `removed: [...]`. Both Tier-2 (`commitXBatchBytes`) and Tier-1 cloud collector stop collecting new tweets from them immediately.
  - **Historical Tweets Policy (Non-Destructive Default):** Already-archived tweets from removed experts remain in `ti.sqlite` for historical search (so past research/insights are never lost), while active monitoring, `brief`, `whats_new`, and `weekly_pulse` filter strictly to the current active `watchlist`.

### 3.3. Silent Cloud Collector Sync Without Dirtying `master`
- **Orphan Branch Source of Truth (`cloud-x-feed:watchlist.json`):**
  - Update `.github/workflows/x-cloud-collector.yml` to fetch `watchlist.json` from the existing data-only orphan branch `cloud-x-feed` first, falling back to `config/x_watchlist.json` on `master` if `cloud-x-feed:watchlist.json` doesn't exist yet.
  - Update `scripts/sync_watchlist_cloud.ps1` to support `-Branch cloud-x-feed -RemoteConfigRelPath watchlist.json` (and allow creating the file if absent on `cloud-x-feed`).
  - Whenever `POST /v1/x/watchlist` produces a **non-empty diff** (`len(added) > 0 || len(removed) > 0`), `ti-core.exe` spawns `sync_watchlist_cloud.ps1` completely windowless (`CREATE_NO_WINDOW`) in the background (reusing existing `git credential fill` — zero prompts, zero commits on `master`).
  - Within <= 15 minutes, GitHub Actions automatically starts pre-collecting new experts and stops polling muted/unfollowed accounts 24/7 even while Bharat's laptop is closed.

---

## 4. Edge Cases & Mitigations

| Edge Case | Handling |
|---|---|
| X rate-limits (`HTTP 429`) mid-pagination | Abort authoritative replace immediately; never drop handles; retry after `x-rate-limit-reset` or next 6h alarm. |
| Brave opened while logged out of X or wrong X account | `twid` missing or mismatch against `expectedAccount` → skip silently; no changes to watchlist. |
| X changes `1.1/friends/list.json` availability | Detect non-200 / missing `notifications` field, fall back safely to `device_follow.json` `mode: "merge"`, persist `WATCHLIST_SYNC_DEGRADED` in Chrome `storage.local` (`ti_watchlist_sync_status`), and surface `watchlist-sync-degraded-banner` in `OverviewTab.tsx` (never silently break or wipe). |
| User adds expert on phone, opens Brave 2 days later | `chrome.runtime.onStartup` runs 15s after launch → detects new `notifications: true` handle → updates local DB + `cloud-x-feed:watchlist.json` + triggers immediate Tier-2 catch-up. |
| User turns OFF bell on phone (still following) | Next Brave startup / 6h alarm sees `notifications: false` → removes from `watchlist` + syncs `cloud-x-feed:watchlist.json` → stops future collection while preserving historical archive. |
| Laptop offline when Brave starts | Extension queues watchlist sync or retries on next alarm; `ti-core` retries `cloud-x-feed` sync on next `TweetIntelCloudSync` tick if `data/x_watchlist.json` hash differs from last pushed hash. |

---

## 5. Rollout & Verification Checklist

1. **Wave 68 (`edeeee2` / `644b438`, Shipped & Unit-Tested):**
   - Added `context/x-listening-initial-plan.md` & registered directive `D-121` in `project intelligence.md`, `CONTEXT_INDEX.md`, and `context/USER_PROMPTS_VERBATIM.md`.
   - Implemented `extension/src/xWatchlistSync.ts` + unit tests (`extension/src/xWatchlistSync.test.ts`, expanded to 11 tests in Mega-Wave 69; full suite **64/64 files, 784/784 tests** with `testTimeout: 30000` in Mega-Wave 70; built into root `dist/worker.js`).
   - Wired `chrome.runtime.onStartup` + 6h `ALARM_WATCHLIST_SYNC` in `extension/src/worker.ts` & `extension/src/alarms.ts`.
   - Updated `go/internal/httpapi/server.go` (`handleWatchlist` `complete_pagination` gate + `added`/`removed` diff + windowless `sync_watchlist_cloud.ps1` trigger) and `.github/workflows/x-cloud-collector.yml` (prefers `cloud-x-feed:watchlist.json` with `config/x_watchlist.json` fallback).
2. **Mega-Wave 69 (`70a38df` / `e721c11`, Verified in Loop 10 — Partial Closure):**
   - Verified in code + `dist/worker.js`: `expectedAccount` verification via `account/settings.json`, `onInstalled` trigger, `WATCHLIST_SYNC_DEGRADED` status/emergency error emission, `effectiveMode` reporting on `shrink_guarded`, and PS 5.1 dry-run create path in `scripts/sync_watchlist_cloud.ps1`.
   - **Loop 10 Empirical Gaps Surfaced:** (a) `sync_watchlist_cloud.ps1` defaults still targeted `master:config/x_watchlist.json` while the workflow reads/preserves only `cloud-x-feed:watchlist.json` (causing workflow overwrite and live `watchlist.json` HTTP 404 / `handles_polled=30`); (b) `handleWatchlist` consecutive-scan confirmation ignored persisted `recorded_at` (missing ≥30m window); (c) `WATCHLIST_CLOUD_SYNC_FAILED` logged only to stderr/`TI_HTTP_LOG=1` (not DB `errors` ledger) and `WATCHLIST_SYNC_DEGRADED` / `ti_watchlist_sync_status` lacked Core ledger + dedicated UI Diagnostics surfacing; (d) `worker.ts` caught `getSettings()` failure and proceeded without `expectedAccount` (fail-open).
3. **Mega-Wave 70 (`abe600d6`, Verified in Loop 11 — Area A `8.3/10`, 0 P0s):**
   - Unified `cloud-x-feed:watchlist.json` (**32 handles** incl. `@maxmaxionlabs`, matching SQLite & `data/x_watchlist.json`); live `feed.json` proved `handles_polled=32, collector_status=ok, records=777, errors=[]` at `19:19:24Z` (with honest `degraded_partial` telemetry during external FxEmbed 403 waves).
   - Enforced persisted `recorded_at` **≥30m** elapsed window in `handleWatchlist` consecutive-scan bulk-prune confirmation and fail-closed `expectedAccount` on `getSettings()` failure.
   - Persisted `WATCHLIST_SYNC_DEGRADED` in Chrome `storage.local` (`ti_watchlist_sync_status`) and surfaced `watchlist-sync-degraded-banner` in `OverviewTab.tsx`, while `go/internal/httpapi/server.go` writes `WATCHLIST_CLOUD_SYNC_FAILED` to SQLite `errors`.
4. **Wave 71 (Active — Area A P1 Refspec Hygiene):**
   - `scripts/sync_watchlist_cloud.ps1` uses explicit refspec fetch (`+refs/heads/$Branch:refs/remotes/origin/$Branch`) + `origin/$Branch` diffing (`git ls-tree`/`git show`, NOT `FETCH_HEAD`) so stale local `origin/cloud-x-feed` refs can never silently skip removal-only syncs.
