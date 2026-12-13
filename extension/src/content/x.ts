/**
 * Tweet Intelligence: Main Content Script Coordinator for Twitter / X.
 *
 * Responsibilities:
 * 1. Preflight account check: verify logged-in handle == @OverTimeBharat
 * 2. Routing: navigate safely from Notifications to /i/timeline, verify "Posts" heading (NEVER use Home fallback)
 * 3. Challenge / Rate Limit detection: immediate halt with 1-hour bounded guard
 * 4. Conservative viewport scrolling and overlap detection
 * 5. Progressive batching (1-25 records) sent to service worker via X_BATCH
 * 6. Strict safety: assert prohibited social buttons (like, repost, reply, bookmark) are NEVER clicked
 */

import { SELECTORS, assertSafeTarget, isProhibitedElement } from './selectors';
import { bindXNetwork, waitForXNetwork, sleepXOnline, xOnlineNow, setXCollectionPaused, recoverXNetworkOperation, xNetworkStalled, consumeXNetworkStall, X_PAUSE_RECOVERY_TIMEOUT_MS } from './network';
import { extractTweet, handleShowMore, findShowMoreControl, normalizeHandle, ExtractedTweet, isQuoteContainer } from './extract';
import { extractArticle, ExtractedArticle } from './articles';
import { buildObservedThread, mergeObservedOrder } from './threads';
import { ExtensionResponse, XBatchPayload, XCaptureMissPayload, XChallengePayload, XPendingFinalResult, X_LIVE_ACTIVITY_STORAGE_KEY, X_PENDING_CAPTURE_MISSES_KEY, X_PENDING_FINAL_RESULTS_KEY } from '../messages';

export function formatDetailFailureForRun(error: any): string {
  const message = typeof error?.message === 'string' && error.message
    ? error.message
    : 'Temporary X detail extraction failed.';
  const code = typeof error?.code === 'string' ? error.code : 'DETAIL_EXTRACTION_FAILED';
  const context = typeof error?.technical_context === 'string' ? error.technical_context : undefined;
  return `${message.slice(0, 1200)} [detail_code=${code.slice(0, 80)}${context ? `; detail_context=${context.slice(0, 1800)}` : ''}]`;
}

export const EXPECTED_X_ACCOUNT = '@OverTimeBharat';
export const RATE_LIMIT_GUARD_DURATION_MS = 60 * 60 * 1000; // 1 hour bounded guard
export const ACCOUNT_MOUNT_TIMEOUT_MS = 30_000;
const ACCOUNT_MOUNT_POLL_INTERVAL_MS = 500;

/**
 * D-097/D-103/§18: a settled bottom reached while the collector is still
 * cheap-skipping already-seen/captured cards is NOT source exhaustion
 * (D-096: the followed feed is effectively non-exhaustible). In build mode
 * suppress sourceEndObserved and keep scrolling until the existing hard effort
 * bound (maxScrolls / the 30-minute online budget), then fail LOUDLY with a
 * classified, region-specific message when zero genuinely-new items committed.
 * Never a clean success. (§18: the old fixed 24-check ceiling fired inside a
 * captured-dense prefix before uncaptured posts could be reached.)
 */
const LIVE_SKIP_STAGE_MIN_INTERVAL_MS = 2_000; // throttle stage writes so skip-scroll does not spam storage

/**
 * D-106: X's own "Something went wrong / Retry" page is a temporary source
 * error until repeated identical failure proves otherwise. Recovery is bounded
 * to 3 attempts PER RUN and lives in the traversal loop, never in preflight
 * (preflight runs on every scroll and would loop). A failed recovery is a
 * CLASSIFIED, resumable X_SOURCE_UNAVAILABLE failure, never a clean success
 * and never a misclassified NOT_LOGGED_IN logout.
 */
export const X_RELOAD_RECOVERY_MAX_ATTEMPTS = 3;
const X_RELOAD_REMOUNT_TIMEOUT_MS = 8_000; // wall-clock bound per Retry click; online budget is paused while waiting
const X_RELOAD_POLL_INTERVAL_MS = 200;
export const X_SOURCE_UNAVAILABLE_ACTION = 'ACTION (D-106): web-research whether X limits deep-scroll on the followed timeline before treating this as a deliberate block; this run is resumable from its committed cursor.';

export interface PreflightResult {
  ok: boolean;
  status: 'READY' | 'WRONG_ACCOUNT' | 'NOT_LOGGED_IN' | 'SOURCE_UNAVAILABLE';
  currentHandle?: string;
  error?: string;
}

export interface ChallengeDetectionResult {
  detected: boolean;
  type?: 'CHALLENGE_REQUIRED' | 'RATE_LIMITED';
  reason?: string;
  blockedUntil?: number;
}

export interface XTimelineMiss {
  code: 'X_CAPTURE_WEIRD_ISSUE' | 'X_SHOW_MORE_MISSED';
  message: string;
  item_id?: string;
  href?: string;
}

export interface TimelineCollectionResult {
  records: Array<{ kind: 'tweet' | 'thread' | 'article'; [key: string]: any }>;
  hitOverlap: boolean;
  overlapId?: string;
  totalCollected: number;
  /** D-103: every dropped card or failed expansion is returned here, never quiet. */
  misses: XTimelineMiss[];
}

/**
 * Detects the currently logged-in account handle from navigation or switcher DOM nodes.
 */
export function detectLoggedInAccount(root: Document | Element): { loggedIn: boolean; handle?: string; name?: string } {
  const switcher = root.querySelector(SELECTORS.accountSwitcher) || root.querySelector(SELECTORS.profileLink);
  if (!switcher) {
    // Fallback: check any user name container in navigation
    const nav = root.querySelector('nav');
    if (!nav) return { loggedIn: false };
    const navUser = nav.querySelector(SELECTORS.userName);
    if (!navUser) return { loggedIn: false };
    const match = navUser.textContent?.match(/@([A-Za-z0-9_]+)/);
    if (match) {
      return { loggedIn: true, handle: `@${match[1]}` };
    }
    return { loggedIn: false };
  }

  const text = switcher.textContent || '';
  const match = text.match(/@([A-Za-z0-9_]+)/);
  if (match) {
    return { loggedIn: true, handle: `@${match[1]}` };
  }

  // The own-profile navigation link is already identity-bearing while X's
  // account switcher is still rendering its text (also in compact layouts).
  const profileHref = root.querySelector(SELECTORS.profileLink)?.getAttribute('href') || '';
  // X normally uses a relative permalink, but accept an absolute canonical URL
  // too so a markup change cannot silently erase the identity signal.
  const profileHandle = profileHref.match(/^\/([A-Za-z0-9_]{1,15})\/?$/)?.[1] ||
    profileHref.match(/^https?:\/\/(?:www\.)?(?:x|twitter)\.com\/([A-Za-z0-9_]{1,15})\/?$/)?.[1];
  if (profileHandle) return { loggedIn: true, handle: `@${profileHandle}` };

  return { loggedIn: true };
}

/**
 * Preflight check: verifies user is logged in and handle strictly matches expected handle (@OverTimeBharat).
 * Rejects wrong account with actionable status.
 */
export function verifyAccountPreflight(
  root: Document | Element,
  expectedHandle: string = EXPECTED_X_ACCOUNT
): PreflightResult {
  const accountInfo = detectLoggedInAccount(root);
  if (!accountInfo.loggedIn) {
    return {
      ok: false,
      status: 'NOT_LOGGED_IN',
      error: 'No active X account detected. Please log in.',
    };
  }

  if (!accountInfo.handle) {
    return {
      ok: false,
      status: 'NOT_LOGGED_IN',
      error: 'Could not resolve user handle from X interface.',
    };
  }

  const normalizedCurrent = normalizeHandle(accountInfo.handle).toLowerCase();
  const normalizedExpected = normalizeHandle(expectedHandle).toLowerCase();

  if (normalizedCurrent !== normalizedExpected) {
    return {
      ok: false,
      status: 'WRONG_ACCOUNT',
      currentHandle: accountInfo.handle,
      error: `Different X account detected: found ${accountInfo.handle}, expected ${expectedHandle}. Ingestion halted.`,
    };
  }

  return {
    ok: true,
    status: 'READY',
    currentHandle: accountInfo.handle,
  };
}

/**
 * Checks for Arkose challenge, rate limit banner, or restriction markers.
 */
export function detectChallengeOrRateLimit(root: Document | Element): ChallengeDetectionResult {
  const doc = root.nodeType === 9 ? root as Document : root.ownerDocument;
  if (doc?.documentElement.getAttribute('data-ti-x-rate-limited') === 'true') {
    return {
      detected: true, type: 'RATE_LIMITED',
      reason: 'X account request returned HTTP 429; collection stopped. Wait for X to lift its rate limit before retrying.',
      blockedUntil: Date.now() + RATE_LIMIT_GUARD_DURATION_MS,
    };
  }

  // A post quoting an error is not an X challenge. Inspect source UI after
  // excluding tweet prose; challenge frames remain independently checked.
  const body = 'body' in root && (root as Document).body ? (root as Document).body : root;
  const guardCopy = body?.cloneNode(true) as Element | undefined;
  guardCopy?.querySelectorAll(SELECTORS.tweet).forEach(post => post.remove());
  const pageText = guardCopy?.textContent || '';

  // 1. Check challenge selectors
  for (const sel of SELECTORS.challenge) {
    if (root.querySelector(sel)) {
      return {
        detected: true,
        type: 'CHALLENGE_REQUIRED',
        reason: 'Arkose or human verification challenge frame detected.',
        blockedUntil: Date.now() + RATE_LIMIT_GUARD_DURATION_MS,
      };
    }
  }

  // 2. Check rate limit or consent flow keywords
  if (
    pageText.includes('Rate limit exceeded') ||
    pageText.includes('Try again later') ||
    pageText.includes('Cannot retrieve Tweets at this time')
  ) {
    return {
      detected: true,
      type: 'RATE_LIMITED',
      reason: 'X rate limit exceeded marker detected in DOM.',
      blockedUntil: Date.now() + RATE_LIMIT_GUARD_DURATION_MS,
    };
  }

  if (
    pageText.includes('Confirm you are human') ||
    pageText.includes("Confirm you're human") ||
    pageText.includes('suspicious activity')
  ) {
    return {
      detected: true,
      type: 'CHALLENGE_REQUIRED',
      reason: 'Human verification required prompt detected.',
      blockedUntil: Date.now() + RATE_LIMIT_GUARD_DURATION_MS,
    };
  }

  return { detected: false };
}

/**
 * Verifies that the current view contains the "Posts" heading.
 * Strict prohibition: never use /home as a fallback!
 */
export function verifyPostsHeading(root: Document | Element): boolean {
  const headings = Array.from(root.querySelectorAll(SELECTORS.postsHeading));
  return headings.some((h) => {
    if (h.classList?.contains('sr-only')) return false;
    const text = h.textContent?.trim().toLowerCase() || '';
    return text === 'posts' || text === 'timeline' || text.includes('posts');
  });
}

/**
 * Finds the unique new post notification link leading to /i/timeline or /notifications/device_follow.
 * Matches authentic notification card text: "New post notifications for (name) and X others".
 */
export function findNewPostNotificationLink(root: Document | Element): HTMLElement | null {
  const notifications = root.querySelectorAll(
    'article[data-testid="notification"], div[data-testid="cellInnerDiv"], [role="link"]'
  );
  
  // Priority 1: Match notification card specifically for "new post notifications" / "and ... others"
  for (const notif of Array.from(notifications)) {
    const cardText = notif.textContent?.toLowerCase() || '';
    if (
      cardText.includes('new post') &&
      (cardText.includes('notification') || cardText.includes('others') || cardText.includes('for '))
    ) {
      const timelineAnchor = notif.querySelector('a[href*="/i/timeline"], a[href*="timeline"]') as HTMLAnchorElement | null;
      if (timelineAnchor) return timelineAnchor;
      if (notif.matches('[role="link"]')) {
        const textSpan = Array.from(notif.querySelectorAll('span')).find(s => /new post/i.test(s.textContent || ''));
        if (textSpan) return textSpan as HTMLElement;
      }
      const article = notif.querySelector('article') || notif;
      return article as HTMLElement;
    }
  }

  for (const notif of Array.from(notifications)) {
    const timelineAnchor = notif.querySelector('a[href*="/i/timeline"], a[href*="timeline"]') as HTMLAnchorElement | null;
    if (timelineAnchor) return timelineAnchor;

    const cardText = notif.textContent?.toLowerCase() || '';
    if (cardText.includes('new post') || cardText.includes('recent post')) {
      const article = notif.querySelector('article') || notif;
      return article as HTMLElement;
    }
  }

  const directTimeline = root.querySelector('a[href*="/i/timeline"]') as HTMLElement | null;
  if (directTimeline) return directTimeline;

  return null;
}

/**
 * Dispatches a realistic human click sequence (pointerdown, mousedown, pointerup, mouseup, click)
 * with coordinates at the element center. Required for React 18 / Twitter SPA event delegation.
 */
export function dispatchHumanClick(el: HTMLElement): void {
  const rect = el.getBoundingClientRect();
  const x = rect.left + Math.max(10, rect.width / 2);
  const y = rect.top + Math.max(10, rect.height / 2);
  const win = el.ownerDocument?.defaultView || window;
  const opts = { bubbles: true, cancelable: true, view: win, clientX: x, clientY: y };

  try {
    if (typeof (win as any).PointerEvent === 'function') {
      el.dispatchEvent(new PointerEvent('pointerdown', opts));
    }
  } catch {
    // Fallback
  }
  try {
    el.dispatchEvent(new MouseEvent('mousedown', opts));
  } catch {
    // Fallback
  }
  try {
    if (typeof (win as any).PointerEvent === 'function') {
      el.dispatchEvent(new PointerEvent('pointerup', opts));
    }
  } catch {
    // Fallback
  }
  try {
    el.dispatchEvent(new MouseEvent('mouseup', opts));
  } catch {
    // Fallback
  }
  try {
    if (typeof el.click === 'function') {
      el.click();
    }
  } catch {
    // Fallback
  }
}

/**
 * Safely clicks the notification link to navigate to /i/timeline.
 * Strictly verifies target element is safe and asserts heading after navigation.
 */
export function navigateToTimelineFromNotifications(
  root: Document | Element
): { ok: boolean; targetUrl?: string; error?: string } {
  const link = findNewPostNotificationLink(root);
  if (!link) {
    return {
      ok: false,
      error: 'Could not find new post notification link pointing to timeline.',
    };
  }

  // Safety Assertion: Prohibit clicking like, bookmark, reply, etc.
  assertSafeTarget(link);

  const href = link.getAttribute('href') || '/i/timeline';
  try {
    dispatchHumanClick(link);
    return { ok: true, targetUrl: href };
  } catch (err: any) {
    return { ok: false, error: `Failed clicking notification link: ${err?.message || String(err)}` };
  }
}

/**
 * Clicks Twitter's back button or invokes history.back() to return to the timeline (D-139).
 * Guarantees that automation never gets stuck on a tweet permalink page.
 */
export function navigateBackToTimeline(doc: Document = document): boolean {
  const backBtn = (
    doc.querySelector('[data-testid="app-bar-back"]') ||
    doc.querySelector('button[aria-label="Back"]') ||
    doc.querySelector('button[data-testid="TopNavBar-back"]') ||
    doc.querySelector('div[data-testid="app-bar-back"]')
  ) as HTMLElement | null;

  if (backBtn) {
    try {
      assertSafeTarget(backBtn);
      dispatchHumanClick(backBtn);
      return true;
    } catch {
      // Fallback
    }
  }

  const win = doc.defaultView || (typeof window !== 'undefined' ? window : null);
  if (win && win.history && typeof win.history.back === 'function') {
    try {
      win.history.back();
      return true;
    } catch {}
  }

  return false;
}

/**
 * Recovers back to /i/timeline via the notifications route if stuck or off timeline.
 */
export async function recoverToTimeline(
  doc: Document = document,
  shouldStop: () => boolean = () => false
): Promise<boolean> {
  if (shouldStop()) return false;
  if (verifyPostsHeading(doc)) return true;

  const currentWin = doc.defaultView || (typeof window !== 'undefined' ? window : null);

  // If on /notifications, click the notification card directly
  if (currentWin?.location.pathname.includes('/notifications')) {
    if (shouldStop()) return false;
    navigateToTimelineFromNotifications(doc);
    for (let i = 0; i < 16; i++) {
      await new Promise((r) => setTimeout(r, 250));
      if (shouldStop()) return false;
      if (verifyPostsHeading(doc)) return true;
    }
  }

  if (shouldStop()) return false;
  // Navigate to /notifications via sidebar link or location
  const notifNavLink = doc.querySelector('a[data-testid="AppTabBar_Notifications_Link"], a[href="/notifications"]') as HTMLElement | null;
  if (notifNavLink) {
    dispatchHumanClick(notifNavLink);
  } else if (currentWin) {
    currentWin.location.href = 'https://x.com/notifications';
  }

  // Wait for notifications route
  for (let i = 0; i < 20; i++) {
    await new Promise((r) => setTimeout(r, 250));
    if (shouldStop()) return false;
    if (currentWin?.location.pathname.includes('/notifications')) break;
  }

  // Click notification card to mount timeline
  if (shouldStop()) return false;
  navigateToTimelineFromNotifications(doc);
  for (let i = 0; i < 20; i++) {
    await new Promise((r) => setTimeout(r, 250));
    if (shouldStop()) return false;
    if (verifyPostsHeading(doc)) return true;
  }

  return !shouldStop() && verifyPostsHeading(doc);
}

/**
 * Groups records into progressive batches of 1 to 25 items.
 */
export function createBatches<T>(items: T[], batchSize: number = 25): T[][] {
  const batches: T[][] = [];
  const boundedSize = Math.max(1, Math.min(25, batchSize));
  for (let i = 0; i < items.length; i += boundedSize) {
    batches.push(items.slice(i, i + boundedSize));
  }
  return batches;
}

/**
 * A miss report must never block the collector: a lost worker reply resolves as a failure.
 */
export const X_MISS_REPORT_TIMEOUT_MS = 8000;

/**
 * D-083: a temporary detail read must never own the whole timeline loop.
 * The worker's detail budget is ONLINE time and can be frozen by its paused
 * predicate (collector.paused / offline tabs / navigator.onLine) or stretched by
 * recursive thread-member verification, so the worker is not a bounded reply
 * source. The content side therefore carries its own online-time deadline that
 * always settles while the collector is actually running, and routes the stall
 * through the D-101 miss channel instead of freezing silently (Core's 180s
 * progress watchdog was the only detector before this).
 */
export const X_DETAIL_REQUEST_TIMEOUT_MS = 150_000;

/**
 * The last unbounded content→worker wait in the main capture path was the X_BATCH
 * acknowledgement. An MV3 service-worker restart mid-batch leaves the reply
 * callback unfired, so `await sendBatchToWorker` in flushRecords wedged the whole
 * timeline loop before the next detail request (the exact silent-stall symptom
 * detected only by Core's 180s progress watchdog). Use the same online-time
 * clock as the detail deadline, kept under that watchdog, so the wait always
 * settles while the collector is live and routes through the D-101 miss channel.
 */
export const X_BATCH_ACK_TIMEOUT_MS = 120_000;

/**
 * A miss that cannot reach the observer is written to extension storage rather
 * than dropped. MV3 service-worker restarts kill the reply channel and replace
 * the in-memory collector, so neither a retry nor the worker's in-memory state
 * can be trusted here. The worker drains this queue on its next startup and
 * reports every entry to Core's run.errors.
 */
export function rememberUnsentMiss(payload: XCaptureMissPayload, reason: string): void {
  if (typeof chrome === 'undefined' || !chrome.storage?.local?.set) return;
  void Promise.resolve(chrome.storage.local.get?.([X_PENDING_CAPTURE_MISSES_KEY]))
    .then((stored: any) => {
      const existing = stored?.[X_PENDING_CAPTURE_MISSES_KEY];
      const queue = Array.isArray(existing) ? existing.slice(-19) : [];
      queue.push({ payload, reason, recorded_at: new Date().toISOString() });
      return chrome.storage.local.set({ [X_PENDING_CAPTURE_MISSES_KEY]: queue });
    })
    .catch(() => {});
}

export async function reportXCaptureMiss(payload: XCaptureMissPayload): Promise<ExtensionResponse<any>> {
  if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) {
    rememberUnsentMiss(payload, 'NO_WORKER');
    return { ok: false, error: { code: 'NO_WORKER', message: 'Extension worker unavailable for miss report.' } };
  }
  return new Promise((resolve) => {
    let timer: ReturnType<typeof setTimeout> | undefined;
    let settled = false;
    const finish = (response: ExtensionResponse<any>) => {
      if (settled) return;
      settled = true;
      if (timer !== undefined) clearTimeout(timer);
      if (!response.ok) rememberUnsentMiss(payload, response.error?.code || 'MISS_REPORT_FAILED');
      resolve(response);
    };
    timer = setTimeout(() => finish({ ok: false,
      error: { code: 'X_MISS_REPORT_TIMEOUT', message: 'Miss report was not acknowledged by the observer in time.' } }), X_MISS_REPORT_TIMEOUT_MS);
    try {
      chrome.runtime.sendMessage({ type: 'X_CAPTURE_MISS', payload }, (response: ExtensionResponse<any>) => {
        finish(response || { ok: false, error: { code: 'NO_WORKER_RESPONSE', message: 'Miss report not acknowledged.' } });
      });
    } catch (error: any) {
      finish({ ok: false, error: { code: 'X_MISS_REPORT_FAILED', message: error?.message || 'Miss report could not be sent.' } });
    }
  });
}

/**
 * Durable run finalization. The final scrape result normally travels back on the
 * in-flight START_X_COLLECTION sendResponse promise inside collectXRun. An MV3
 * service-worker restart destroys that promise AND the collectXRun invocation,
 * so finishXRun is never called and Core keeps the run `running` until the D-101
 * watchdog pauses it. Writing the outcome here first means the next worker can
 * terminalise the run from storage even when no reply channel survived.
 * Cancellations are deliberately excluded: CANCEL_RUN owns that terminal state.
 */
export async function rememberXFinalResult(runId: string, result: any): Promise<void> {
  if (!runId || !result || result.cancelled === true) return;
  if (typeof chrome === 'undefined' || !chrome.storage?.local?.set) return;
  try {
    const stored = await chrome.storage.local.get?.([X_PENDING_FINAL_RESULTS_KEY]);
    const queue: XPendingFinalResult[] = Array.isArray(stored?.[X_PENDING_FINAL_RESULTS_KEY]) ? stored[X_PENDING_FINAL_RESULTS_KEY] : [];
    const entry: XPendingFinalResult = {
      run_id: runId,
      result: {
        ok: result.ok === true,
        totalSaved: Math.max(0, Number(result.totalSaved) || 0),
        totalFailed: Math.max(0, Number(result.totalFailed) || 0),
        totalQueued: Math.max(0, Number(result.totalQueued) || 0),
        ...(Number.isFinite(result.totalTimelineItems) ? { totalTimelineItems: result.totalTimelineItems } : {}),
        ...(typeof result.error === 'string' ? { error: result.error } : {}),
      },
      recorded_at: new Date().toISOString(),
    };
    // One entry per run, newest last, bounded like the miss queue.
    const pending = [...queue.filter(item => item?.run_id !== runId), entry].slice(-20);
    await chrome.storage.local.set({ [X_PENDING_FINAL_RESULTS_KEY]: pending });
  } catch { /* Best effort: the live reply still carries the result when the worker survives. */ }
}

export async function sendBatchToWorker(
  runId: string,
  records: any[],
  rootIds: string[] = [],
  doc: Document = document
): Promise<ExtensionResponse<any>> {
  if (typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
    return new Promise((resolve) => {
      let settled = false;
      const finish = (response: ExtensionResponse<any>) => {
        if (settled) return;
        settled = true;
        clearInterval(deadline);
        resolve(response);
      };
      // Online time, like requestXDetailRecord: an outage or a deliberate pause
      // freezes the deadline instead of raising a false miss. A wall-clock cap
      // covers the stranded-pause case where waitForXNetwork is not in this
      // call stack: if the worker restarts mid-pause, xOnlineNow stays frozen
      // and the online deadline never fires. The cap is generous enough to let
      // a legitimate pause be recovered by waitForXNetwork (120s) plus the
      // full online budget.
      const expiresAt = xOnlineNow(doc) + X_BATCH_ACK_TIMEOUT_MS;
      const wallExpiresAt = Date.now() + X_BATCH_ACK_TIMEOUT_MS + X_PAUSE_RECOVERY_TIMEOUT_MS + 15_000;
      const deadline = setInterval(() => {
        if (xNetworkStalled(doc) || Date.now() >= wallExpiresAt || xOnlineNow(doc) >= expiresAt) finish({ ok: false,
          error: { code: 'X_BATCH_ACK_TIMEOUT', message: `X batch of ${records.length} record(s) for run ${runId} was not acknowledged within ${X_BATCH_ACK_TIMEOUT_MS / 1000} online seconds [batch_code=X_BATCH_ACK_TIMEOUT]` } });
      }, 250);
      try {
        chrome.runtime.sendMessage(
          {
            type: 'X_BATCH',
            payload: { run_id: runId, records, root_ids:rootIds },
          },
          (response: ExtensionResponse<any>) => {
            finish(response || {
              ok: false,
              error: { code: 'NO_WORKER_RESPONSE', message: 'The extension worker did not acknowledge the X batch.' },
            });
          }
        );
      } catch (error: any) {
        finish({ ok: false, error: { code: 'X_BATCH_SEND_FAILED', message: error?.message || 'The X batch could not be dispatched.' } });
      }
    });
  }
  // Standalone/test fallback
  return { ok: true, data: { accepted: records.length, saved: records.length, run_id: runId } };
}

/** Extracts one item from a temporary status page after X has mounted its thread. */
function articleContainsExactStatusId(article: Element, tweetId: string): boolean {
  return extractTweet(article)?.tweet_id === tweetId;
}

function canObserveXPage(doc: Document): boolean {
  return doc.visibilityState !== 'hidden' && (doc.defaultView?.innerHeight || 0) > 0;
}

const X_PAGE_HIDDEN_ERROR = 'X capture failed because native background rendering did not provide a visible page and rendered viewport.';
function hiddenPageError(doc: Document): string {
  const win = doc.defaultView;
  return `${X_PAGE_HIDDEN_ERROR} ${JSON.stringify({visibility: doc.visibilityState,
    width: win?.innerWidth, height: win?.innerHeight, focused: doc.hasFocus(),
    ready: doc.readyState, path: win?.location.pathname, cards: doc.querySelectorAll(SELECTORS.tweet).length})}`;
}

/**
 * D-106/D-102: the visible, plain-text X Retry/Refresh control. Returning the
 * element (not just a boolean) lets the loop click a stable, identified control
 * instead of a guessed coordinate or a stale document reference.
 */
export function findXReloadRetryControl(doc: Document): HTMLElement | null {
  const primary = doc.querySelector('[data-testid="primaryColumn"], main') || doc.body;
  return (Array.from(primary.querySelectorAll('button,a,[role="button"]')).find(el =>
    !el.closest(SELECTORS.tweet) && /^(retry|refresh)$/i.test((el.textContent || '').trim()))
  ) as HTMLElement | null ?? null;
}

export function pageReloadError(doc: Document): string | undefined {
  const primary = doc.querySelector('[data-testid="primaryColumn"], main') || doc.body;
  const retry = findXReloadRetryControl(doc);
  const error = Array.from(primary.querySelectorAll('span,p,div,h1,h2,[role="heading"]')).some(el =>
    !el.closest(SELECTORS.tweet) && /^(?:something went wrong(?:[.,]\s*.*)?|looks like you lost your connection\.\s*please check it and try again\.)$/i.test((el.textContent || '').replace(/\s+/g, ' ').trim()));
  return retry && error ? 'X page did not mount; X reports a reload error.' : undefined;
}

/** Reuse the owned X document through the site's ordinary SPA history route. */
export async function navigateXDetail(doc: Document, statusUrl: string, tweetId: string): Promise<void> {
  if (!await waitForXNetwork(doc)) throw new Error('X navigation cancelled while waiting for network.');
  const win = doc.defaultView;
  const target = new URL(statusUrl);
  if (!win || !['https://x.com', 'https://twitter.com'].includes(target.origin) ||
      target.origin !== win.location.origin ||
      target.pathname.match(/^\/[^/]+\/status\/(\d+)\/?$/)?.[1] !== String(tweetId)) {
    throw new Error('X detail navigation rejected an invalid origin or post identity.');
  }
  if (win.location.pathname !== target.pathname) {
    // Match the state carried by X's own canonical-post link navigation.
    const state = { key: win.crypto.randomUUID(), state: {
      contextTweetId: String(tweetId), fromApp: true, previousPath: win.location.pathname,
    } };
    win.history.pushState(state, '', target.pathname);
    win.dispatchEvent(new win.PopStateEvent('popstate', { state }));
  }
  win.scrollTo({ top: 0, behavior: 'instant' });
  for (let pass = 0; pass < 32; pass++) {
    await waitForXNetwork(doc);
    const guard = detectChallengeOrRateLimit(doc);
    if (guard.detected) throw new Error(guard.reason);
    if (win.location.pathname !== target.pathname) throw new Error('X detail navigation left the requested post.');
    // Navigation establishes the requested card, not completion of unrelated media/replies.
    // The extractor independently settles canonical text and verifies thread/article ends.
    if (Array.from(doc.querySelectorAll(SELECTORS.tweet)).some(card => articleContainsExactStatusId(card, tweetId))) return;
    const reloadError = pageReloadError(doc);
    if (reloadError) throw Object.assign(new Error(reloadError), { code: 'X_PAGE_NOT_MOUNTED' });
    await sleepXOnline(doc, 250);
  }
  throw Object.assign(new Error(`X detail navigation did not mount requested post ${tweetId} within 8 seconds.`), {
    code: doc.querySelector(SELECTORS.tweet) ? 'DETAIL_NAVIGATION_FAILED' : 'X_PAGE_NOT_MOUNTED',
  });
}

export async function extractXDetailRecord(
  doc: Document,
  options: { tweetId: string; expectThread: boolean; expectArticle?: boolean; expectQuotedThread?: boolean; expectedAccount?: string; cancelled?: () => boolean; articlePreviewFollowed?: boolean }
): Promise<{ record?: any; error?: string }> {
  const cancelled = options.cancelled || (() => false);
  if (!await waitForXNetwork(doc, cancelled)) return { error: 'X collection stopped while waiting for network.' };
  const initialStatusId = doc.defaultView?.location.pathname.match(/\/status\/(\d+)(?:\/|$)/)?.[1];
  const leftRequestedPost = () => Boolean(initialStatusId &&
    doc.defaultView?.location.pathname.match(/\/status\/(\d+)(?:\/|$)/)?.[1] !== options.tweetId);

  // A completed navigation can precede the first rendered viewport.
  // Wait briefly for that evidence; never accept a persistently hidden page.
  for (let pass = 0; pass < 6 && !canObserveXPage(doc); pass++) {
    if (!await waitForXNetwork(doc, cancelled)) return { error: 'X collection stopped before its detail viewport mounted.' };
    await sleepXOnline(doc, 500, cancelled);
  }
  if (!canObserveXPage(doc)) return { error: hiddenPageError(doc) };
  const preflight = await new XContentCoordinator(options.expectedAccount).runPreflight(doc, cancelled);
  if (!preflight.ok) return { error: preflight.error || 'The temporary X detail tab is not signed in to the expected account.' };
  if (options.expectThread) {
    // Retain each observation before X recycles its DOM node on scrolling.
    const observed = new Map<string, ExtractedTweet & { article_preview_detected: boolean; quoted_thread_detected: boolean }>();
    const observedOrder: string[] = [];
    let consistentOrder = true;
    let parsedEveryCard = true;
    let bottomChecks = 0;
    let previousSignature = '';
    let sourceEnd = false;
    let unresolved = false;
    let contextBoundaryId: string | undefined;
    // D-103: a card that cannot be bound is a dropped X item. Keep its identity
    // in coverage so the partial-coverage miss is actionable, not just a count.
    const unparsedCards = new Map<string, { href?: string; text?: string }>();
    const noteUnparsed = (card: Element) => {
      const href = card.querySelector('a[href*="/status/"]')?.getAttribute('href') || undefined;
      const text = (card.querySelector(SELECTORS.tweetText)?.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 120);
      const key = href || text || 'unidentified';
      if (!unparsedCards.has(key)) unparsedCards.set(key, { ...(href ? { href } : {}), ...(text ? { text } : {}) });
    };
    const win = doc.defaultView;
    // If traversal reaches bottom late, finish its already-started settlement.
    // Any new content/loading resets bottomChecks and ends this bounded grace.
    for (let pass = 0; pass < 26 || (bottomChecks > 0 && pass < 29); pass++) {
      if (!await waitForXNetwork(doc, cancelled)) return { error: 'X collection stopped during detail extraction.' };
      if (leftRequestedPost()) return { error: `X detail left requested post ${options.tweetId}; extraction stopped.` };
      if (!canObserveXPage(doc)) return { error: hiddenPageError(doc) };
      const reloadError = pageReloadError(doc);
      if (reloadError) return { error: reloadError };
      const guard = detectChallengeOrRateLimit(doc);
      if (guard.detected) return { error: guard.reason };
      const primary = doc.querySelector('[data-testid="primaryColumn"], main') || doc.body;
      // Recommendations are a separate source, even when their author matches.
      const boundary = Array.from(primary.querySelectorAll('h1,h2,h3,[role="heading"]')).find(el =>
        /^(discover more|sourced from across x)$/i.test((el.textContent || '').replace(/\s+/g, ' ').trim()));
      const inConversation = (el: Element) => !boundary || Boolean(el.compareDocumentPosition(boundary) & Node.DOCUMENT_POSITION_FOLLOWING);
      const snapshot: string[] = [];
      for (const article of Array.from(primary.querySelectorAll(SELECTORS.tweet))) {
        const before = extractTweet(article);
        // A recommendation can render before its heading. Remove that earlier observation
        // once the visible boundary establishes that it is outside this conversation.
        if (!inConversation(article)) {
          if (before) {
            observed.delete(before.tweet_id);
            const index = observedOrder.indexOf(before.tweet_id);
            if (index >= 0) observedOrder.splice(index, 1);
          }
          continue;
        }
        if (!before || !before.author_handle) { noteUnparsed(article); parsedEveryCard = false; continue; }
        if (findShowMoreControl(article)) await handleShowMore(article, { cancelled });
        if (!await waitForXNetwork(doc, cancelled)) return { error: 'X collection stopped during detail extraction.' };
        const item = extractTweet(article);
        if (!item || item.tweet_id !== before.tweet_id) { noteUnparsed(article); parsedEveryCard = false; continue; }
        observed.set(item.tweet_id, { ...item, article_preview_detected: Boolean(article.querySelector(SELECTORS.articlePreview)),
          quoted_thread_detected: (item.tweet_id === options.tweetId && options.expectQuotedThread === true) ||
            Array.from(article.querySelectorAll('[data-testid="quoteTweet"], [data-slot="embedded-tweet-frame"], [role="link"]')).some(el => isQuoteContainer(el) &&
              (el.querySelector(SELECTORS.tweetText) || el.querySelector(SELECTORS.articlePreview)) && Array.from(el.querySelectorAll('span')).some(span =>
                /^(show this thread|show thread)$/i.test((span.textContent || '').replace(/\s+/g, ' ').trim()))) });
        snapshot.push(item.tweet_id);
      }
      consistentOrder = mergeObservedOrder(observedOrder, snapshot) && consistentOrder;
      // The authored chain ends before the first third-party reply tree.
      // Its end must settle; exhausting every unrelated reply is not required.
      const prefix = buildObservedThread(observedOrder.map(id => observed.get(id)!), options.tweetId, false);
      contextBoundaryId = prefix?.context_replies[0]?.tweet_id;
      const contextBoundary = contextBoundaryId ? Array.from(primary.querySelectorAll(SELECTORS.tweet))
        .find(card => articleContainsExactStatusId(card, contextBoundaryId!)) : undefined;
      const sourceBoundary = contextBoundary || boundary;
      const beforeSourceEnd = (el: Element) => !sourceBoundary || Boolean(el.compareDocumentPosition(sourceBoundary) & Node.DOCUMENT_POSITION_FOLLOWING);
      const conversation = doc.createRange();
      conversation.selectNodeContents(primary);
      if (sourceBoundary) conversation.setEndBefore(sourceBoundary);
      unresolved = Array.from(primary.querySelectorAll('a,button,[role="button"]')).filter(beforeSourceEnd).some(el =>
        /^(show this thread|show thread|show more replies|show additional replies)$/i.test((el.textContent || '').replace(/\s+/g, ' ').trim())) ||
        /This Post (?:is unavailable|was deleted)|sensitive content|Age-restricted/i.test(conversation.cloneContents().textContent || '');
      const height = Math.max(doc.documentElement.scrollHeight, doc.body.scrollHeight);
      const atBottom = !!win && ((!!sourceBoundary && sourceBoundary.getBoundingClientRect().top <= win.innerHeight) ||
        (height > 0 && win.scrollY + win.innerHeight >= height - 8));
      const signature = JSON.stringify((prefix?.members || []).map(item => [item.tweet_id, item.raw_text]));
      bottomChecks = atBottom && !hasVisibleProgressbar(doc, undefined, sourceBoundary) && !unresolved && signature === previousSignature ? bottomChecks + 1 : 0;
      previousSignature = signature;
      if (bottomChecks >= 3 && observed.has(options.tweetId)) { sourceEnd = true; break; }
      if (!atBottom && win) {
        const root = Array.from(primary.querySelectorAll(SELECTORS.tweet)).find(card => articleContainsExactStatusId(card, options.tweetId));
        const articleBottom = root?.querySelector(SELECTORS.articleBody) ? root.getBoundingClientRect().bottom : 0;
        // Its mounted prose is retained above; reach the replies rather than timing out inside a tall article.
        const step = Math.max(Math.min(650, (win.innerHeight || 800) * 0.8), articleBottom - win.innerHeight * 0.8);
        win.scrollBy({ top: step, behavior: 'instant' });
      }
      await sleepXOnline(doc, 1000, cancelled);
    }
    const finalGuard = detectChallengeOrRateLimit(doc);
    if (finalGuard.detected) return { error: finalGuard.reason };
    if (!sourceEnd && !unresolved && observed.size === 1 && observed.has(options.tweetId) && hasVisibleProgressbar(doc)) {
      return { error: `X thread loading stalled; continuation for ${options.tweetId} did not finish loading.` };
    }
    const record = buildObservedThread(observedOrder.map(id => observed.get(id)!), options.tweetId, sourceEnd && consistentOrder && parsedEveryCard);
    if (!record) return { error: `X detail page did not mount tweet ${options.tweetId}.` };
    // A visible thread control can belong to a quote nested inside this single post.
    // Follow that quote chain only after the own authored prefix has a verified end.
    const canonicalRoot = Array.from(doc.querySelectorAll(SELECTORS.tweet)).find(card => articleContainsExactStatusId(card, options.tweetId));
    const nestedQuote = canonicalRoot && Array.from(canonicalRoot.querySelectorAll('[data-testid="quoteTweet"], [data-slot="embedded-tweet-frame"], [role="link"]')).some(el =>
      isQuoteContainer(el) && Boolean(el.querySelector(SELECTORS.tweetText)));
    if (sourceEnd && consistentOrder && parsedEveryCard && !unresolved && record.members.length === 1 && nestedQuote) {
      return extractXDetailRecord(doc, {...options, expectThread:false, expectQuotedThread:true});
    }
    record.coverage = { ...record.coverage, ...{ bottom_checks: bottomChecks, unresolved_continuation: unresolved,
      consistent_order: consistentOrder, parsed_every_card: parsedEveryCard, verification_revision: 2, context_boundary_tweet_id: contextBoundaryId || null,
      unparsed_cards: Array.from(unparsedCards.values()) } };
    return { record };
  }
  let stablePasses = 0;
  let previousText: string | undefined;
  let previousBody = '';
  let mounted = false;
  let spinnerVisible = false;
  let articleSourceEnd = false;
  let previousHeight = -1;
  const maxPasses = previousBody ? 60 : 36;
  for (let pass = 0; pass < maxPasses; pass++) {
    if (!await waitForXNetwork(doc, cancelled)) return { error: 'X collection stopped during detail extraction.' };
    if (leftRequestedPost()) return { error: `X detail left requested post ${options.tweetId}; extraction stopped.` };
    if (!canObserveXPage(doc)) return { error: hiddenPageError(doc) };
    const reloadError = pageReloadError(doc);
    if (reloadError) return { error: reloadError };
    const articles = Array.from(doc.querySelectorAll(SELECTORS.tweet));
    const root = articles.find((article) => articleContainsExactStatusId(article, options.tweetId));
    if (root) mounted = true;
    const count = articles.length;
    // Only the requested parent can establish canonical text readiness.
    // Reply pagination, sidebar loading and media buffering are separate work.
    spinnerVisible = !root || hasVisibleProgressbar(doc, root);
    const text = root ? extractTweet(root)?.raw_text : undefined;
    const bodyEl = root?.querySelector(SELECTORS.articleBody);
    const body = bodyEl?.textContent || '';
    const win = doc.defaultView;
    // Authored article completion is independent of replies below its body.
    const height = bodyEl && win ? win.scrollY + bodyEl.getBoundingClientRect().bottom :
      Math.max(doc.documentElement.scrollHeight, doc.body.scrollHeight);
    const atArticleEnd = !!body && !!win && height > 0 && win.scrollY + win.innerHeight >= height - 8;
    stablePasses = !spinnerVisible && text === previousText && body === previousBody &&
      (!body || (atArticleEnd && height === previousHeight)) ? stablePasses + 1 : 0;
    previousHeight = height;
    previousText = text;
    previousBody = body;
    const requiredStablePasses = options.expectThread ? 8 : 4;
    const articleReady = !options.expectArticle || Boolean(body || root?.querySelector(SELECTORS.articlePreview));
    if (stablePasses >= requiredStablePasses && mounted && articleReady && (!options.expectThread || count > 1)) {
      articleSourceEnd = atArticleEnd;
      break;
    }
    if (body && win && !atArticleEnd) {
      // A very tall inline article body (tens of thousands of characters) can exceed the
      // whole settle budget when every pass advances only a fraction of the viewport: the
      // geometric authored end is then never observed even though the body is already
      // fully present and stable (OF-166). Scale the step up only when the remaining
      // distance could not be covered by the passes left, so anything that already
      // reached the end behaves exactly as before. The unchanged stable-pass and
      // no-spinner requirement still rejects a body that is genuinely still loading.
      const baseStep = Math.min(650, win.innerHeight * 0.8);
      const remaining = height - (win.scrollY + win.innerHeight);
      const passesLeft = Math.max(1, maxPasses - pass - 8);
      const step = Math.max(baseStep, remaining / passesLeft);
      win.scrollBy({ top: step, behavior: 'instant' });
    }
    if (options.expectThread && win) {
      const bottom = Math.max(doc.documentElement.scrollHeight, doc.body.scrollHeight);
      if (typeof win.scrollTo === 'function') win.scrollTo({ top: bottom, behavior: 'smooth' });
      else if (typeof win.scrollBy === 'function') win.scrollBy({ top: 700, behavior: 'smooth' });
    }
    await sleepXOnline(doc, 500, cancelled);
  }

  if (!await waitForXNetwork(doc, cancelled)) return { error: 'X collection stopped during detail extraction.' };
  if (leftRequestedPost()) return { error: `X detail left requested post ${options.tweetId}; extraction stopped.` };
  const articles = Array.from(doc.querySelectorAll(SELECTORS.tweet));
  const root = articles.find((article) => articleContainsExactStatusId(article, options.tweetId));
  if (!root) return { error: `X detail page did not mount tweet ${options.tweetId}.` };
  if (stablePasses < 4) {
    const loading = Array.from(doc.querySelectorAll('[role="progressbar"]')).filter(el => {
      const style = doc.defaultView?.getComputedStyle(el);
      return el.getClientRects().length > 0 && style?.display !== 'none' && style?.visibility !== 'hidden' && style?.opacity !== '0';
    }).map(el => {
      const ancestors: string[] = [];
      for (let parent: Element | null = el; parent && ancestors.length < 8; parent = parent.parentElement) {
        if (parent.hasAttribute('data-testid')) ancestors.push(parent.getAttribute('data-testid')!);
      }
      return { ancestors, in_requested_post: root.contains(el), html: el.outerHTML.slice(0, 180) };
    });
    return { error: `Tweet ${options.tweetId} canonical page did not settle before the source-loading deadline. ${JSON.stringify({ stable_passes: stablePasses, spinner_visible: spinnerVisible, text_chars: previousText?.length, article_chars: previousBody.length, loading }).slice(0, 1800)}` };
  }

  for (const article of [root]) {
    const showMore = findShowMoreControl(article);
    if (showMore) {
      const expansion = await handleShowMore(article, { cancelled });
      if (!await waitForXNetwork(doc, cancelled)) return { error: 'X collection stopped during detail extraction.' };
      if (!expansion.expanded) {
        await reportXCaptureMiss({
          run_id: (doc.documentElement.getAttribute('data-ti-x-run-id') || ''),
          code: 'X_SHOW_MORE_MISSED',
          message: `Show more expansion missed on detail page for ${options.tweetId}; pausing for fix/resume.`,
          item_id: options.tweetId,
          url: doc.defaultView?.location?.href,
          scroll_y: Math.round(doc.defaultView?.scrollY || 0),
          pause: true,
        });
        setXCollectionPaused(doc, true);
        await waitForXNetwork(doc, cancelled);
        if (cancelled?.()) return { error: 'X collection stopped during detail extraction.' };
        return { error: `Tweet ${options.tweetId} still has truncated text after opening its detail page.` };
      }
    }
  }

  const extracted = extractTweet(root);
  if (extracted && extracted.tweet_id !== options.tweetId) {
    return { error: `X detail extraction selected tweet ${extracted.tweet_id} instead of requested tweet ${options.tweetId}.` };
  }
  if (!extracted || findShowMoreControl(root) || root.getAttribute('data-truncated') === 'true') {
    return { error: `Tweet ${options.tweetId} still has truncated text after detail extraction.` };
  }
  const checkedAt = new Date().toISOString();
  // Open the embedded post itself; previews are not the parent's prose.
  // Preserve a thread requirement only when its control/collection intent says so.
  const quotedControl = Array.from(root.querySelectorAll('[data-testid="quoteTweet"], [data-slot="embedded-tweet-frame"], [role="link"]')).find(el =>
    isQuoteContainer(el) && (el.querySelector(SELECTORS.tweetText) || el.querySelector(SELECTORS.articlePreview))) as HTMLElement | undefined;
  if (options.expectQuotedThread && !quotedControl) return { error: `Quoted thread in ${options.tweetId} has no verified opening control.` };
  if (quotedControl) {
    const expectArticle = Boolean(quotedControl.querySelector(SELECTORS.articlePreview));
    const expectThread = (options.expectQuotedThread || Array.from(quotedControl.querySelectorAll('span')).some(span =>
      /^(show this thread|show thread)$/i.test((span.textContent || '').replace(/\s+/g, ' ').trim())));
    assertSafeTarget(quotedControl);
    quotedControl.scrollIntoView?.({ block: 'center' });
    dispatchHumanClick(quotedControl);
    for (let pass = 0; pass < 12; pass++) {
      if (!await waitForXNetwork(doc, cancelled)) return { error: 'Stopped while opening a quoted post.' };
      const path = doc.defaultView?.location.pathname;
      const id = path?.match(/\/status\/(\d+)(?:\/|$)/)?.[1];
      if (id && id !== options.tweetId) return { record: { kind: 'tweet', ...extracted,
        content_state: 'complete', detail_checked_at: checkedAt, quote_tweet_id: id,
        quoted_detail: { tweet_id: id, status_url: `https://x.com${path}`, expect_thread: Boolean(expectThread), expect_article: expectArticle } } };
      await sleepXOnline(doc, 500, cancelled);
    }
    return { error: `Quoted post in ${options.tweetId} did not open.` };
  }
  const articlePreview = root.querySelector(SELECTORS.articlePreview);
  if (articlePreview && !root.querySelector(SELECTORS.articleBody)) {
    if (options.articlePreviewFollowed) return { error: `Article ${options.tweetId} still has no verified full body after opening its preview.` };
    // Article previews can be React link divs or ordinary anchors. Follow the
    // control in this owned detail tab, retaining the surrounding post identity.
    const link = articlePreview.closest('[role="link"], a[href]') as HTMLElement | null;
    if (!link || !root.contains(link)) return { error: `Article preview in ${options.tweetId} has no safe opening control.` };
    assertSafeTarget(link);
    const beforePath = doc.defaultView?.location.pathname;
    link.scrollIntoView?.({ block: 'center' });
    dispatchHumanClick(link);
    let targetId: string | undefined;
    for (let pass = 0; pass < 12; pass++) {
      if (!await waitForXNetwork(doc, cancelled)) return { error: 'X collection stopped while opening an article.' };
      const path = doc.defaultView?.location.pathname;
      targetId = path?.match(/\/(?:status|(?:i\/)?article)\/(\d+)(?:\/|$)/)?.[1];
      if (targetId && (path !== beforePath || doc.querySelector(SELECTORS.articleBody))) break;
      targetId = undefined;
      await sleepXOnline(doc, 500, cancelled);
    }
    if (!targetId) return { error: `Article preview in ${options.tweetId} did not open its full article.` };
    const full = await extractXDetailRecord(doc, { ...options, tweetId: targetId, expectThread: false, articlePreviewFollowed: true });
    if (!full.record?.article || full.record.article.content_state !== 'complete') {
      return { error: full.error || `Article preview in ${options.tweetId} did not yield a verified full body.` };
    }
    if (targetId === options.tweetId) return full;
    const { article, ...quotedPost } = full.record;
    return { record: { kind: 'tweet', ...extracted, content_state: 'complete', detail_checked_at: checkedAt,
      ...(link.querySelector(SELECTORS.userName) ? { quote_tweet_id: targetId } : {}), article_links: [article.url],
      related_records: [quotedPost, { kind: 'article', ...article }] } };
  }
  if (root.querySelector(SELECTORS.articleRoot) || extracted.article_links.length) {
    const article = extractArticle(root, `https://x.com/i/article/${extracted.tweet_id}`);
    if (!article || article.content_state !== 'complete' || !articleSourceEnd) {
      return { error: `Article ${extracted.tweet_id} has no verified full canonical body.` };
    }
    const rawText = `${article.title}\n\n${article.content_text}`;
    const { article_blocks, ...articleMetadata } = article;
    return { record: { kind: 'tweet', ...extracted, raw_text: rawText, clean_text: rawText.replace(/\s+/g, ' ').trim(),
      content_state: 'complete', detail_checked_at: checkedAt,
      article: { ...articleMetadata, blocks: article_blocks, linked_tweet_id: extracted.tweet_id, full_body_checked_at: checkedAt, full_body_source_end_observed: articleSourceEnd } } };
  }
  if (options.expectArticle) return { error: `Article ${options.tweetId} was visible on the timeline but no verified full article was extracted.` };
  return { record: { kind: 'tweet', ...extracted, content_state: 'complete', detail_checked_at: checkedAt } };
}

function hasVisibleProgressbar(doc: Document, requestedPost?: Element, sourceBoundary?: Element): boolean {
  const win = doc.defaultView;
  return Array.from(doc.querySelectorAll('[role="progressbar"]')).some((el) => {
    if (sourceBoundary && !(el.compareDocumentPosition(sourceBoundary) & Node.DOCUMENT_POSITION_FOLLOWING)) return false;
    // Video playback buffering does not mean that post text or its thread is still loading.
    if (el.closest('[data-testid="videoComponent"], [data-testid="videoPlayer"], [data-testid="tweetPhoto"], [data-testid="sidebarColumn"]')) return false;
    if (requestedPost) {
      // A mounted canonical parent does not depend on other conversation cells loading.
      const cell = el.closest('[data-testid="cellInnerDiv"], main ul > li');
      if ((cell && !cell.contains(requestedPost)) || el.closest('[data-testid="inline_reply_offscreen"]')) return false;
    }
    const style = win?.getComputedStyle(el);
    return el.getClientRects().length > 0 && style?.display !== 'none' &&
      style?.visibility !== 'hidden' && style?.opacity !== '0';
  });
}

async function requestXDetailRecord(
  doc: Document,
  runId: string,
  tweet: ExtractedTweet,
  expectThread: boolean,
  expectArticle: boolean = false,
  expectQuotedThread: boolean = false
): Promise<{ ok: boolean; record?: any; error?: string }> {
  if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) {
    return { ok: false, error: 'Extension worker is unavailable for temporary X detail extraction.' };
  }
  return new Promise((resolve) => {
    let settled = false;
    const finish = (value: { ok: boolean; record?: any; error?: string }) => {
      if (settled) return;
      settled = true;
      clearInterval(deadline);
      resolve(value);
    };
    // Online time, matching the worker's budgets and the rest of this content
    // script: an outage or a deliberate pause freezes the deadline instead of
    // raising a false miss. A wall-clock cap covers the stranded-pause case
    // (worker restarted mid-pause, xOnlineNow frozen, no waitForXNetwork in
    // this stack) so the run fails loudly instead of wedging forever.
    const expiresAt = xOnlineNow(doc) + X_DETAIL_REQUEST_TIMEOUT_MS;
    const wallExpiresAt = Date.now() + X_DETAIL_REQUEST_TIMEOUT_MS + X_PAUSE_RECOVERY_TIMEOUT_MS + 15_000;
    const deadline = setInterval(() => {
      if (xNetworkStalled(doc) || Date.now() >= wallExpiresAt || xOnlineNow(doc) >= expiresAt) finish({ ok: false,
        error: `Temporary X detail read for ${tweet.tweet_id} did not return within ${X_DETAIL_REQUEST_TIMEOUT_MS / 1000} online seconds [detail_code=X_DETAIL_REQUEST_TIMEOUT]` });
    }, 250);
    try {
      chrome.runtime.sendMessage({
        type: 'EXTRACT_X_DETAIL',
        payload: { run_id: runId, tweet_id: tweet.tweet_id, status_url: tweet.url, expect_thread: expectThread, expect_article: expectArticle, expect_quoted_thread: expectQuotedThread },
      }, (response: any) => {
        const lastError = chrome.runtime.lastError;
        if (lastError) return finish({ ok: false, error: lastError.message || 'Temporary X detail extraction failed.' });
        if (response?.ok && response.data?.record) return finish({ ok: true, record: response.data.record });
        finish({ ok: false, error: formatDetailFailureForRun(response?.error) });
      });
    } catch (error: any) {
      finish({ ok: false, error: error?.message || 'Temporary X detail extraction could not be dispatched.' });
    }
  });
}

/**
 * Collects visible timeline tweets, expands "Show more" inline, parses threads & article cards,
 * and halts immediately upon encountering a confirmed known-ID overlap checkpoint.
 */
export async function collectTimelineTweets(
  root: Document | Element,
  knownCheckpointIds: string[] = [],
  maxPostsPerRun: number = 200,
  onMiss?: (miss: XTimelineMiss) => void
): Promise<TimelineCollectionResult> {
  const tweetEls = Array.from(root.querySelectorAll(SELECTORS.tweet));
  const records: Array<{ kind: 'tweet' | 'thread' | 'article'; [key: string]: any }> = [];
  const misses: XTimelineMiss[] = [];
  const noteMiss = (miss: XTimelineMiss) => { misses.push(miss); onMiss?.(miss); };
  let hitOverlap = false;
  let overlapId: string | undefined;

  for (const tweetEl of tweetEls) {
    // Check if element contains prohibited social action targets
    if (isProhibitedElement(tweetEl)) {
      // tweetEl itself is safe, but we will assert safe targets on individual buttons
    }

    // 1. Extract tweet metadata
    const extracted = extractTweet(tweetEl);
    if (!extracted) {
      const href = tweetEl.querySelector('a[href*="/status/"]')?.getAttribute('href') || undefined;
      noteMiss({ code: 'X_CAPTURE_WEIRD_ISSUE',
        message: 'A timeline card could not be bound to a canonical post; markup may have changed.',
        ...(href ? { href } : {}) });
      continue;
    }

    // 2. Overlap Checkpoint Check: Stop immediately on known ID!
    if (knownCheckpointIds.includes(extracted.tweet_id)) {
      hitOverlap = true;
      overlapId = extracted.tweet_id;
      break; // Halts further collection
    }

    // Stop condition: max posts reached per run (G-08 / D-155)
    if (records.length >= maxPostsPerRun) {
      hitOverlap = true;
      break;
    }

    // 3. Handle inline "Show more" expansion if button present
    const showMoreBtn = findShowMoreControl(tweetEl);
    if (showMoreBtn) {
      const expansion = await handleShowMore(tweetEl);
      if (expansion.expanded) {
        // Re-extract full text after growth
        const reExtracted = extractTweet(tweetEl);
        if (reExtracted) {
          extracted.raw_text = reExtracted.raw_text;
          extracted.clean_text = reExtracted.clean_text;
          extracted.content_state = 'complete';
        } else {
          noteMiss({ code: 'X_SHOW_MORE_MISSED', item_id: extracted.tweet_id,
            message: `Tweet ${extracted.tweet_id} expanded but could not be re-bound after expansion.` });
        }
      } else {
        extracted.content_state = 'partial';
        noteMiss({ code: 'X_SHOW_MORE_MISSED', item_id: extracted.tweet_id,
          message: `Show more expansion failed on tweet ${extracted.tweet_id}; content remains partial.` });
      }
    }

    // 4. Handle article card
    const articleLink =
      tweetEl.querySelector(SELECTORS.articleCard) ||
      tweetEl.querySelector('a[href*="/article/"]') ||
      tweetEl.querySelector('a[href*="/i/article/"]');
    if (articleLink) {
      const article = extractArticle(tweetEl);
      if (article) {
        records.push({
          kind: 'article',
          article_id: article.article_id,
          title: article.title,
          author_handle: article.author_handle,
          author_name: article.author_name,
          url: article.url,
          published_at: article.published_at,
          content_text: article.content_text,
          article_blocks: article.article_blocks,
          content_state: article.content_state,
          total_characters: article.total_characters,
          timestamp: extracted.timestamp,
        });
        continue;
      }
    }

    // 5. Format record
    records.push({
      kind: 'tweet',
      ...extracted,
    });
  }

  return {
    records,
    hitOverlap,
    overlapId,
    totalCollected: records.length,
    misses,
  };
}

/**
 * XContentCoordinator: Orchestrates full execution loop.
 */
export class XContentCoordinator {
  private expectedAccount: string;
  private blockedUntil: number = 0;
  private activeRunId: string | null = null;
  private cancelledRunId: string | null = null;
  private disposed: boolean = false;

  constructor(expectedAccount: string = EXPECTED_X_ACCOUNT) {
    this.expectedAccount = expectedAccount;
  }

  isRateLimited(): boolean {
    return Date.now() < this.blockedUntil;
  }

  getBlockedRemainingMs(): number {
    return Math.max(0, this.blockedUntil - Date.now());
  }

  stopRun(runId: string): boolean {
    if (!runId || this.activeRunId !== runId) return false;
    this.cancelledRunId = runId;
    return true;
  }

  clearRun(runId: string): void {
    if (this.activeRunId === runId) this.activeRunId = null;
    if (this.cancelledRunId === runId) this.cancelledRunId = null;
  }

  /**
   * Retire this coordinator when a newer build of content_x.js is injected.
   * Any in-flight run's `isCancelled()` closes over `this`, so the disposed
   * flag makes its pending waits unwind instead of resuming against a stale
   * closure. Existing listeners/timers belong to the old script and are
   * released by initializeContentScript when it swaps the coordinator.
   */
  dispose(): void {
    this.disposed = true;
    this.activeRunId = null;
    this.cancelledRunId = null;
  }

  async runPreflight(doc: Document = document, isCancelled: () => boolean = () => false): Promise<PreflightResult> {
    const deadline = xOnlineNow(doc) + ACCOUNT_MOUNT_TIMEOUT_MS;
    while (true) {
      if (!await waitForXNetwork(doc, isCancelled)) return { ok: false, status: 'READY', error: 'X collection stopped while waiting for network.' };
      if (this.isRateLimited()) {
        return {
          ok: false,
          status: 'READY',
          error: `Rate limit guard active. Paused for next ${Math.round(this.getBlockedRemainingMs() / 60000)} minutes.`,
        };
      }

      const challenge = detectChallengeOrRateLimit(doc);
      if (challenge.detected) {
        this.blockedUntil = challenge.blockedUntil || Date.now() + RATE_LIMIT_GUARD_DURATION_MS;
        return {
          ok: false,
          status: 'READY',
          error: `${challenge.type}: ${challenge.reason}`,
        };
      }

      if (pageReloadError(doc) && !await waitForXNetwork(doc, isCancelled)) return { ok: false, status: 'READY', error: 'X collection stopped while waiting for network.' };
      const reloadError = pageReloadError(doc);
      // D-106: a reload error is NOT logout. Surface it as a resumable source
      // state; the traversal loop owns the bounded click-Retry recovery.
      if (reloadError) return { ok: false, status: 'SOURCE_UNAVAILABLE', error: reloadError };

      const preflight = verifyAccountPreflight(doc, this.expectedAccount);
      if (preflight.status !== 'NOT_LOGGED_IN' || isCancelled() || xOnlineNow(doc) >= deadline) {
        if (!isCancelled() && preflight.status === 'NOT_LOGGED_IN') {
          const bodyCopy = doc.body.cloneNode(true) as HTMLElement;
          bodyCopy.querySelectorAll('script,style,noscript').forEach(el => el.remove());
          if (!(doc.body.innerText ?? bodyCopy.textContent ?? '').trim()) {
            return { ...preflight, error: 'X page did not mount; its empty page cannot establish account state.' };
          }
        }
        if (doc === document && /^(?:www\.)?x\.com$/.test(location.hostname) && typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
          try {
            // MV3 restarts can leave this fire-and-forget observation unanswered.
            // Never let account bookkeeping own the collector's only reply channel.
            const reported = await new Promise<any>((resolve) => {
              let done = false;
              const settle = (value: any) => { if (!done) { done = true; clearTimeout(timer); resolve(value); } };
              const timer = setTimeout(() => settle(undefined), 8000);
              try {
                Promise.resolve(chrome.runtime.sendMessage({ type: 'X_ACCOUNT_STATE', payload: { handle: preflight.currentHandle || null } }))
                  .then(settle, () => settle(undefined));
              } catch { settle(undefined); }
            });
            if (reported?.ok === false) console.warn('Tweet Intelligence account observation was not persisted:', reported.error?.message);
          } catch (error) { console.warn('Tweet Intelligence account observation could not reach the worker:', error); }
        }
        return preflight;
      }

      await sleepXOnline(doc, Math.min(ACCOUNT_MOUNT_POLL_INTERVAL_MS, deadline - xOnlineNow(doc)), isCancelled);
    }
  }

  async executeTimelineScrape(
    doc: Document = document,
    options: {
      runId: string;
      knownCheckpointIds?: string[];
      maxPostsPerRun?: number;
      buildMode?: boolean;
      expectedAccount?: string;
      resume?: {seenTweetIds:string[];afterTweetId:string;capturedCount:number;savedCount:number;scrollY?:number;lastItemId?:string};
      onBatchSaved?: (batch: any[]) => void;
    }
  ): Promise<{
    ok: boolean;
    totalSaved: number;
    totalFailed: number;
    totalQueued: number;
    totalTimelineItems?: number;
    hitOverlap: boolean;
    cancelled?: boolean;
    overlapId?: string;
    error?: string;
  }> {
    if (options.expectedAccount) this.expectedAccount = options.expectedAccount;
    this.activeRunId = options.runId;
    doc.documentElement.setAttribute('data-ti-x-run-id', options.runId);
    bindXNetwork(doc, options.runId);
    this.cancelledRunId = null;
    const initialSavedCount = options.resume?.savedCount || 0;
    let totalSaved = initialSavedCount;
    let totalFailed = 0;
    let totalQueued = 0;
    let hitOverlap = false;
    let totalCollected = options.resume?.capturedCount || 0;
    const isCancelled = () => this.disposed || this.cancelledRunId === options.runId;
    const cancelledResult = () => ({
      ok: false,
      totalSaved,
      totalFailed,
      totalQueued,
      totalTimelineItems: totalCollected,
      hitOverlap,
      cancelled: true,
      error: 'X collection stopped by user.',
    });

    // 1. Preflight
    const preflight = await this.runPreflight(doc, isCancelled);
    if (isCancelled()) {
      this.clearRun(options.runId);
      return cancelledResult();
    }
    if (!preflight.ok) {
      this.clearRun(options.runId);
      if (preflight.status === 'SOURCE_UNAVAILABLE') {
        // D-106: even before traversal, a reload error is a resumable source
        // state, not a logout. Report the classified code + web-research action.
        const message = `${preflight.error || 'X source unavailable.'} ${X_SOURCE_UNAVAILABLE_ACTION}`;
        if (typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
          try { void Promise.resolve(chrome.runtime.sendMessage({ type: 'X_CAPTURE_ERROR', payload: {
            run_id: options.runId, code: 'X_SOURCE_UNAVAILABLE', message,
          } })).catch(() => {}); } catch {}
        }
        return { ok: false, totalSaved: 0, totalFailed: 1, totalQueued: 0, hitOverlap: false, error: message };
      }
      return { ok: false, totalSaved: 0, totalFailed: 0, totalQueued: 0, hitOverlap: false, error: preflight.error };
    }

    if (isCancelled()) {
      this.clearRun(options.runId);
      return cancelledResult();
    }

    // 2. Traversal: If on a tweet permalink (/status/), navigate back to the timeline first (D-139)
    const win = doc.defaultView || (typeof window !== 'undefined' ? window : null);
    let currentPath = (win?.location.pathname || (typeof window !== 'undefined' ? window.location.pathname : ''));
    if (currentPath.includes('/status/')) {
      this.clearRun(options.runId);
      return { ok: false, totalSaved: 0, totalFailed: 0, totalQueued: 0, hitOverlap: false,
        error: 'X collection requires the timeline to remain open; refusing same-tab status-page back navigation.' };
    }

    if (currentPath.includes('/notifications') || !verifyPostsHeading(doc)) {
      if (isCancelled()) {
        this.clearRun(options.runId);
        return cancelledResult();
      }
      // Allow the notification card and its destination to finish mounting.
      const entryDeadline = xOnlineNow(doc) + 30_000;
      let nextClickAt = 0;
      while (!verifyPostsHeading(doc) && !isCancelled() && xOnlineNow(doc) < entryDeadline) {
        if (!await waitForXNetwork(doc, isCancelled)) break;
        const challenge = detectChallengeOrRateLimit(doc);
        if (challenge.detected) {
          this.clearRun(options.runId);
          return { ok: false, totalSaved: 0, totalFailed: 0, totalQueued: 0, hitOverlap: false, error: challenge.reason };
        }
        // Wait for an identified new-post source, never click a loading or unrelated cell.
        if (Date.now() >= nextClickAt && (win?.location.pathname.includes('/notifications') || !win)) {
          if (navigateToTimelineFromNotifications(doc).ok) nextClickAt = Date.now() + 1500;
        }
        await sleepXOnline(doc, Math.min(250, entryDeadline - xOnlineNow(doc)), isCancelled);
      }
    }

    // 3. Heading verification
    if (isCancelled()) {
      this.clearRun(options.runId);
      return cancelledResult();
    }
    if (!verifyPostsHeading(doc)) {
      this.clearRun(options.runId);
      return {
        ok: false,
        totalSaved: 0,
        totalFailed: 0,
        totalQueued: 0,
        hitOverlap: false,
        error: 'Posts heading missing or timeline not reached. Refusing Home fallback.',
      };
    }

    // Wait for the same mounted source in every runtime, including DOM tests.
    {
      for (let i = 0; i < 12; i++) {
        if (isCancelled()) break;
        if (doc.querySelectorAll(SELECTORS.tweet).length > 0) {
          break;
        }
        await new Promise((r) => setTimeout(r, 250));
      }
    }

    if (isCancelled()) {
      this.clearRun(options.runId);
      return cancelledResult();
    }

    // 4. Continuous Scrolling, Thread/Article Extraction & Overlap Checkpoint Loop
    const knownCheckpointSet = new Set(options.knownCheckpointIds || []);
    const seenTweetIds = new Set<string>(options.resume?.seenTweetIds || []);
    const initialSeenCount = seenTweetIds.size;
    let firstBatchError: string | undefined;
    let errorReportingFailed = false;
    const reportFailure = async (message: string, itemId?: string, code = 'X_CAPTURE_FAILED', fatal = true) => {
      if (fatal) firstBatchError ||= message;
      if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) return;
      const response = await new Promise<ExtensionResponse>((resolve) => {
        const timer = setTimeout(() => resolve({ ok: false }), 10000);
        try {
          chrome.runtime.sendMessage({ type: 'X_CAPTURE_ERROR', payload: {
            run_id: options.runId, code, message, ...(itemId ? { item_id: itemId } : {}),
          } }, (result: ExtensionResponse) => {
            clearTimeout(timer);
            resolve(chrome.runtime.lastError ? { ok: false } : result || { ok: false });
          });
        } catch { clearTimeout(timer); resolve({ ok: false }); }
      });
      if (!response.ok) {
        errorReportingFailed = true;
        firstBatchError = (firstBatchError ? firstBatchError + ' ' : '') + 'Capture error reporting was not acknowledged; stopping this run.';
      }
    };
    const maxPostsPerRun = options.maxPostsPerRun ?? 200;
    const buildMode = options.buildMode === true;
    let overlapId: string | undefined;
    let settledBottomChecks = 0;
    let previousTimelineHeight = -1;
    let sourceEndObserved = false;
    let lastScrollY = typeof options.resume?.scrollY === 'number' ? options.resume!.scrollY! : Math.round((doc.defaultView||window).scrollY||0);
    let lastItemId = options.resume?.lastItemId || options.resume?.afterTweetId || '';
    // §18.6: which region dominated the last settled-bottom skip pass, used only
    // to pick the distinct classified message at the effort bound.
    let skipRegionKind: 'captured' | 'seen-uncaptured' | undefined;
    let lastLiveSkipStageAt = 0;

    /**
     * D-106 bounded recovery for X's own reload-error page. Scoped to this run's
     * traversal loop; never called from preflight. Capture state is untouched,
     * so the same run resumes from its captured set with no item-zero/recount.
     */
    let reloadRecoveryAttempts = 0;
    let lastReloadError: string | undefined;
    const reloadHeartbeat = () => {
      // 076662d: keep the Core watchdog's last_seen fresh through the wait.
      if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) return;
      try { const r: any = chrome.runtime.sendMessage({ type: 'X_CHECKPOINT_UPDATE', payload: {
        run_id: options.runId, last_item_id: lastItemId,
      } }); void Promise.resolve(r).catch(() => {}); } catch {}
    };
    const recoverReloadError = async (errorMessage: string): Promise<'recovered' | 'exhausted' | 'cancelled'> => {
      if (isCancelled()) return 'cancelled';
      if (lastReloadError !== errorMessage) { lastReloadError = errorMessage; reloadRecoveryAttempts = 0; }
      while (reloadRecoveryAttempts < X_RELOAD_RECOVERY_MAX_ATTEMPTS) {
        if (isCancelled()) return 'cancelled';
        reloadRecoveryAttempts++;
        reloadHeartbeat();
        const control = findXReloadRetryControl(doc);
        if (!control || !control.isConnected) return 'exhausted';
        const pausedDoc = doc;
        let mounted = false;
        // (f) freeze the online-time budget for the whole remount wait; the
        // wall-clock poll below uses Date.now(), never xOnlineNow/sleepXOnline.
        setXCollectionPaused(pausedDoc, true);
        try {
          assertSafeTarget(control); // D-102: stable, visible-text, safe control
          control.click();
          const wallDeadline = Date.now() + X_RELOAD_REMOUNT_TIMEOUT_MS;
          while (Date.now() < wallDeadline && !isCancelled()) {
            // (c) clicking Retry can remount the document: never act on a stale doc.
            if (!doc.isConnected) {
              const fresh = doc.defaultView?.document;
              if (fresh && fresh !== doc && fresh.isConnected) {
                doc = fresh;
                bindXNetwork(doc, options.runId);
                try { doc.documentElement.setAttribute('data-ti-x-run-id', options.runId); } catch {}
              }
            }
            if (doc.isConnected && !pageReloadError(doc) && doc.querySelectorAll(SELECTORS.tweet).length > 0) {
              mounted = true;
              break;
            }
            await new Promise((r) => setTimeout(r, X_RELOAD_POLL_INTERVAL_MS));
          }
        } finally {
          setXCollectionPaused(pausedDoc, false);
        }
        if (isCancelled()) return 'cancelled';
        reloadHeartbeat();
        if (!mounted || !doc.isConnected || pageReloadError(doc) || doc.querySelectorAll(SELECTORS.tweet).length === 0) continue;
        if (!await waitForXNetwork(doc, isCancelled)) return 'cancelled';
        // (d) account preflight + Posts heading must both pass before continuing.
        if (!verifyPostsHeading(doc)) continue;
        const rechecked = await this.runPreflight(doc, isCancelled);
        reloadHeartbeat();
        if (isCancelled()) return 'cancelled';
        if (rechecked.ok && rechecked.status !== 'SOURCE_UNAVAILABLE') return 'recovered';
      }
      return 'exhausted';
    };

    /**
     * D-097 gap #2: make skip-scrolling observable. The three X_CHECKPOINT_UPDATE
     * heartbeats only refresh the scroll cursor; x_live_activity.stage stayed
     * frozen at "Reading followed posts" for the whole 27-min run. Write the
     * stage directly (content scripts have storage access here), throttled so a
     * long skip-scroll cannot spam storage.
     */
    const writeSkipLiveStage = () => {
      if (typeof chrome === 'undefined' || !chrome.storage?.local?.set) return;
      const now = xOnlineNow(doc);
      if (now - lastLiveSkipStageAt < LIVE_SKIP_STAGE_MIN_INTERVAL_MS) return;
      lastLiveSkipStageAt = now;
      try {
        void Promise.resolve(chrome.storage.local.set({
          [X_LIVE_ACTIVITY_STORAGE_KEY]: {
            run_id: options.runId,
            stage: 'Skipping already-captured posts',
            ...(lastItemId ? { item_id: lastItemId } : {}),
            seen_count: seenTweetIds.size,
            skipped_count: Math.max(0, seenTweetIds.size - initialSeenCount),
            updated_at: new Date().toISOString(),
          },
        })).catch(() => {});
      } catch {}
    };
    try { doc.documentElement.setAttribute('data-ti-x-scroll-y', String(Math.max(0, Math.floor(lastScrollY)))); } catch {}
    const maxScrolls = Math.max(60, maxPostsPerRun) + (options.resume?.seenTweetIds.length || 0); // Do not cap a 220-item run at 60 viewports.
    // §18 build-mode re-anchor: resume.scrollY is a historical scroll OFFSET,
    // not a data cursor. The capture/identity cursor (capturedCount,
    // afterTweetId/lastItemId, savedCount, seenTweetIds, knownCheckpointSet) is
    // fully intact and cheap-skip still applies — this is NOT item-zero and no
    // item is re-saved. Seeking the stale offset drops the collector into a
    // captured-dense recent region where it cheap-skips toward the bound without
    // ever reaching uncaptured older posts. Start from the live feed top
    // (data-cursor semantics) in build mode; non-build mode keeps the original
    // scroll-offset seek unchanged.
    if (lastScrollY > 0 && !buildMode) {
      try { (doc.defaultView || window).scrollTo({ top: lastScrollY, behavior: 'auto' }); } catch {}
    }

    for (let scrollIdx = 0; scrollIdx < maxScrolls; scrollIdx++) {
      if (isCancelled() || xNetworkStalled(doc)) break;
      if (firstBatchError) break;
      if (!await waitForXNetwork(doc, isCancelled)) break;
      if (!canObserveXPage(doc)) { totalFailed++; await reportFailure(hiddenPageError(doc)); break; }
      // D-106: X's own reload page is a temporary source error until 3 identical
      // retries fail. Detect it HERE, at the top of the traversal loop, never in
      // preflight (which is called every scroll and would loop forever). On
      // exhaustion this is a classified, resumable failure, never clean success.
      const reloadError = pageReloadError(doc);
      if (reloadError) {
        const recovery = await recoverReloadError(reloadError);
        if (recovery === 'cancelled') break;
        if (recovery === 'exhausted') {
          totalFailed++;
          const sourceMessage = `${reloadError} Bounded retry recovery failed after ${X_RELOAD_RECOVERY_MAX_ATTEMPTS} attempts. ${X_SOURCE_UNAVAILABLE_ACTION}`;
          await reportFailure(sourceMessage, undefined, 'X_SOURCE_UNAVAILABLE', true);
          break;
        }
        // 'recovered': the Retry control was clicked, the document rebounded,
        // account preflight and the Posts heading were re-verified. Fall through
        // to this SAME iteration; seenTweetIds/knownCheckpointSet are intact, so
        // already-captured items are cheap-skipped with no item-zero or recount.
      }
      // Guard: Strictly ensure browser is on /i/timeline with 'Posts' heading (D-139)
      const currentWin = doc.defaultView || (typeof window !== 'undefined' ? window : null);
      if (
        currentWin?.location.pathname.includes('/status/') ||
        currentWin?.location.pathname.includes('/article/')
      ) {
        await reportFailure('The timeline left its collection route; refusing same-tab detail/back navigation.');
        totalFailed++;
        break;
      }

      // If off timeline or missing Posts heading, recover through notifications route before scanning
      if (!verifyPostsHeading(doc)) {
        await recoverToTimeline(doc, isCancelled);
        if (isCancelled()) break;
        if (!verifyPostsHeading(doc)) {
          await new Promise((r) => setTimeout(r, 500));
          continue;
        }
      }

      let preflight = await this.runPreflight(doc, isCancelled);
      // D-106: an error page that reappeared between top-of-loop detection and
      // preflight takes the same bounded path; never a misclassified logout.
      if (preflight.status === 'SOURCE_UNAVAILABLE') {
        const recovered = await recoverReloadError(preflight.error || 'X reload error before preflight.');
        if (recovered === 'cancelled') break;
        if (recovered === 'recovered') preflight = await this.runPreflight(doc, isCancelled);
      }
      if (!preflight.ok) {
        const sourceUnavailable = preflight.status === 'SOURCE_UNAVAILABLE';
        totalFailed++;
        await reportFailure(
          sourceUnavailable
            ? `${preflight.error || 'X source unavailable.'} ${X_SOURCE_UNAVAILABLE_ACTION}`
            : (preflight.error || 'X account preflight failed.'),
          undefined,
          sourceUnavailable ? 'X_SOURCE_UNAVAILABLE' : 'X_CAPTURE_FAILED',
          true
        );
        break;
      }

      const tweetEls = Array.from(doc.querySelectorAll(SELECTORS.tweet));
      // X can reorder/remove the old anchor. Committed identities, rather than
      // its current position, prevent prefix re-extraction on a restored page.
      const newTweetEls = tweetEls.filter((el) => {
        const item = extractTweet(el);
        return !item || !seenTweetIds.has(item.tweet_id);
      });

      if (newTweetEls.length > 0) {
        settledBottomChecks = 0;
        // §18: a genuinely-new (unseen) card means we are not in a skipped
        // region; clear any prior classification so a later zero-new bound is
        // not mislabeled from a stale settled-bottom pass.
        skipRegionKind = undefined;
        let skippedCapturedThisPass = false;
        const newRecords: Array<{ kind: 'tweet' | 'thread' | 'article'; [key: string]: any }> = [];
        lastScrollY = Math.round((doc.defaultView || window).scrollY || lastScrollY);
        const flushRecords = async (rootId: string) => {
          if (errorReportingFailed) return;
          // Canonical extraction can outlive an account/session transition.
          // Revalidate the owning timeline before handing any source to storage.
          let deliveryAccount = await this.runPreflight(doc, isCancelled);
          if (isCancelled()) return;
          // D-106: a reload error surfaced while re-validating the owner must
          // take the same bounded recovery path, not a misclassified logout.
          if (deliveryAccount.status === 'SOURCE_UNAVAILABLE') {
            const recovered = await recoverReloadError(deliveryAccount.error || 'X reload error before delivery.');
            if (recovered === 'cancelled') return;
            if (recovered === 'recovered') deliveryAccount = await this.runPreflight(doc, isCancelled);
          }
          if (!deliveryAccount.ok) {
            const sourceUnavailable = deliveryAccount.status === 'SOURCE_UNAVAILABLE';
            totalFailed++;
            await reportFailure(
              sourceUnavailable
                ? `${deliveryAccount.error || 'X source unavailable.'} ${X_SOURCE_UNAVAILABLE_ACTION}`
                : (deliveryAccount.error || 'X account changed before capture delivery.'),
              rootId,
              sourceUnavailable ? 'X_SOURCE_UNAVAILABLE' : 'X_CAPTURE_FAILED',
              true
            );
            return;
          }
          // One root and its descendants commit atomically; HTTP staging bounds transport.
          for (const batch of [newRecords.splice(0)]) {
            if (!batch.length) continue;
            if (isCancelled()) break;
            const res = await sendBatchToWorker(options.runId, batch, [rootId], doc);
            if (res.data?.queued) {
              totalQueued += batch.length;
              await reportFailure(res.error?.message || 'X records are queued; Core has not acknowledged their storage.', undefined, 'X_BATCH_QUEUED');
            } else if (res.ok) {
              totalSaved += Number(res.data?.saved) || 0;
              options.onBatchSaved?.(batch);
              if (typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
                try { const r: any = chrome.runtime.sendMessage({ type: 'X_CHECKPOINT_UPDATE', payload: { run_id: options.runId, scroll_y: Math.round((doc.defaultView||window).scrollY||lastScrollY), last_item_id: rootId || lastItemId } }); void Promise.resolve(r).catch(() => {}); } catch {}
              }
            } else if (res.error?.code === 'X_BATCH_ACK_TIMEOUT') {
              // D-101: a batch whose acknowledgement never arrived is a miss,
              // never a silent wedge. Pause for fix/resume exactly like a detail
              // timeout; the run continues from the last committed cursor.
              totalFailed += batch.length;
              const batchTimeoutMessage = res.error?.message || 'The extension worker did not acknowledge an X batch.';
              if (buildMode) {
                await reportFailure(batchTimeoutMessage, rootId, 'X_BATCH_ACK_TIMEOUT', false);
                await reportXCaptureMiss({
                  run_id: options.runId,
                  code: 'X_BATCH_ACK_TIMEOUT',
                  message: `${batchTimeoutMessage} Pausing for fix/resume; run continues from committed cursor after resume.`,
                  item_id: rootId,
                  url: doc.defaultView?.location?.href,
                  scroll_y: Math.round((doc.defaultView || window).scrollY || lastScrollY),
                  pause: true,
                });
                setXCollectionPaused(doc, true);
                await waitForXNetwork(doc, isCancelled);
              } else {
                await reportFailure(batchTimeoutMessage, rootId, 'X_BATCH_ACK_TIMEOUT', true);
              }
            } else {
              totalFailed += batch.length;
              await reportFailure(res.error?.message || 'The extension worker rejected an X batch.', undefined, 'X_BATCH_REJECTED');
            }
          }
          if (!errorReportingFailed && typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
            try { const r: any = chrome.runtime.sendMessage({ type: 'X_CHECKPOINT_UPDATE', payload: { run_id: options.runId, scroll_y: Math.round((doc.defaultView||window).scrollY||lastScrollY), last_item_id: rootId || lastItemId } }); void Promise.resolve(r).catch(() => {}); } catch {}
          }
        };


        for (const tweetEl of newTweetEls) {
          if (isCancelled() || firstBatchError || xNetworkStalled(doc)) break;
          if (!await waitForXNetwork(doc, isCancelled)) break;
          const extracted = extractTweet(tweetEl);
          if (!extracted) {
            totalFailed++;
            const missMessage = 'An X timeline card could not be bound to a canonical post. Markup may have changed.';
            // D-101: an unbindable card is an unclassified timeline miss, never a silent skip.
            // Build mode pauses for the fixer and keeps every cursor anchor for resume.
            if (buildMode) {
              await reportFailure(missMessage, undefined, 'X_CAPTURE_WEIRD_ISSUE', false);
              await reportXCaptureMiss({
                run_id: options.runId,
                code: 'X_CAPTURE_WEIRD_ISSUE',
                message: `${missMessage} Pausing for fix/resume; run continues from committed cursor after resume.`,
                url: doc.defaultView?.location?.href,
                scroll_y: lastScrollY,
                pause: true,
              });
              setXCollectionPaused(doc, true);
              await waitForXNetwork(doc, isCancelled);
            } else {
              await reportFailure(missMessage);
            }
            continue;
          }

          if (seenTweetIds.has(extracted.tweet_id)) continue;
          // D-072a: already-captured = cheap skip. Do not count toward the
          // genuinely-new budget and do not stop the run; the captured region
          // may sit above older uncaptured posts.
          if (knownCheckpointSet.has(extracted.tweet_id)) {
            hitOverlap = true;
            overlapId ||= extracted.tweet_id;
            seenTweetIds.add(extracted.tweet_id);
            skippedCapturedThisPass = true;
            continue;
          }
          if (totalCollected >= maxPostsPerRun) break;
          seenTweetIds.add(extracted.tweet_id);
          totalCollected++;
          lastItemId = extracted.tweet_id;
          lastScrollY = Math.round((doc.defaultView || window).scrollY || lastScrollY);
          try {
            doc.documentElement.setAttribute('data-ti-x-last-item', lastItemId);
            doc.documentElement.setAttribute('data-ti-x-scroll-y', String(Math.max(0, Math.floor(lastScrollY))));
          } catch {}

          // A. Detect detail work without navigating the timeline away from its scrolling document.
          // B. Identify thread intent without dispatching any tweet/status click in the timeline.
          const threadButtons = Array.from(tweetEl.querySelectorAll('a, button, [role="button"], span'));
          const showThreadBtn = threadButtons.find((el) => {
            const t = (el.textContent || '').replace(/\s+/g, ' ').trim().toLowerCase();
            if (t !== 'show this thread' && t !== 'show thread') return false;
            const anchor = el.closest('a[href*="/status/"]');
            return anchor?.getAttribute('href')?.match(/\/status\/(\d+)/)?.[1] === extracted.tweet_id;
          }) as HTMLElement | null;

          // A simple, complete single tweet is already fully visible in the timeline DOM.
          // Extract it directly instead of paying for a new detail tab. The detail path
          // stays reserved for the cases the timeline DOM cannot fully represent:
          // truncated text, threads, XArticles, and embedded quoted posts (whose
          // verification saves an extra related record and cannot be skipped safely).
          const articlePreview = tweetEl.querySelector(SELECTORS.articlePreview);
          const articleLink = tweetEl.querySelector('a[href*="/article/"], a[href*="/i/article/"]');
          const quotedControl = Array.from(tweetEl.querySelectorAll('[data-testid="quoteTweet"], [data-slot="embedded-tweet-frame"], [role="link"]')).find(el =>
            isQuoteContainer(el) && (el.querySelector(SELECTORS.tweetText) || el.querySelector(SELECTORS.articlePreview)));
          const isQuotedThread = threadButtons.some(el => /^(show this thread|show thread)$/i.test((el.textContent || '').replace(/\s+/g, ' ').trim()) && Boolean(el.closest('[data-testid="quoteTweet"], [data-slot="embedded-tweet-frame"], [role="link"]') && isQuoteContainer(el.closest('[data-testid="quoteTweet"], [data-slot="embedded-tweet-frame"], [role="link"]')!)));
          const isTruncated = extracted.content_state === 'partial' || Boolean(findShowMoreControl(tweetEl)) ||
            /(?:\u2026|\.\.\.)$/.test(extracted.raw_text.trim()) || tweetEl.getAttribute('data-truncated') === 'true';
          const needsDetail = isTruncated || Boolean(showThreadBtn) || Boolean(articlePreview || articleLink) ||
            isQuotedThread || Boolean(quotedControl);

          if (!isCancelled() && !needsDetail) {
            // Direct timeline extraction. The record shape matches the detail path's
            // simple-tweet return exactly, so no field is lost to save capture time.
            newRecords.push({ kind: 'tweet', ...extracted, content_state: 'complete', detail_checked_at: new Date().toISOString() });
            if (!await waitForXNetwork(doc, isCancelled)) break;
            await flushRecords(extracted.tweet_id);
            if (totalQueued > 0) break;
            continue;
          }

          if (!isCancelled()) {
            const detail = await requestXDetailRecord(doc, options.runId, extracted, Boolean(showThreadBtn), Boolean(articlePreview), isQuotedThread);
            if (isCancelled()) break;
            if (!detail.ok || !detail.record) {
              totalFailed++;
              const missCode = showThreadBtn ? 'X_SHOW_THREAD_MISSED' : (tweetEl.querySelector(SELECTORS.articlePreview) ? 'X_ARTICLE_EXPANSION_MISSED' : 'X_CAPTURE_WEIRD_ISSUE');
              const missMessage = detail.error || `Tweet ${extracted.tweet_id} detail extraction failed.`;
              if (buildMode) {
                await reportFailure(missMessage, extracted.tweet_id, missCode, false);
                await reportXCaptureMiss({
                  run_id: options.runId,
                  code: missCode as any,
                  message: `${missMessage} Pausing for fix/resume; run continues from committed cursor after resume.`,
                  item_id: extracted.tweet_id,
                  url: extracted.url,
                  scroll_y: lastScrollY,
                  pause: true,
                });
                setXCollectionPaused(doc, true);
                await waitForXNetwork(doc, isCancelled);
              } else {
                await reportFailure(missMessage, extracted.tweet_id, missCode, true);
              }
              if (isCancelled()) break;
              continue;
            }
            if (detail.record.kind === 'thread' && Array.isArray(detail.record.members)) {
              detail.record.members.forEach((node: any) => {
                seenTweetIds.add(node.tweet_id);
                const { article, related_records, article_preview_detected, quoted_thread_detected, ...parent } = node;
                if (node.detail_checked_at) newRecords.push({ kind: 'tweet', ...parent, thread_id: detail.record.thread_id,
                  is_thread_root: node.tweet_id === detail.record.root_tweet_id });
                if (node.detail_checked_at && article) newRecords.push({ kind: 'article', ...article });
                if (node.detail_checked_at && Array.isArray(related_records)) newRecords.push(...related_records);
                delete node.article;
                delete node.related_records;
                delete node.article_preview_detected;
                delete node.quoted_thread_detected;
              });
              if (detail.record.coverage_state !== 'complete') {
                totalFailed++;
                const msg = `Thread ${detail.record.thread_id} was retained with partial coverage: ${detail.record.coverage?.reason || 'source exhaustion was not verified'}.`;
                if (buildMode) {
                  await reportFailure(msg, detail.record.thread_id, 'X_CAPTURE_WEIRD_ISSUE', false);
                  await reportXCaptureMiss({ run_id: options.runId, code: 'X_CAPTURE_WEIRD_ISSUE', message: `${msg} Pausing for fix/resume.`, item_id: detail.record.thread_id, url: extracted.url, scroll_y: lastScrollY, pause: true });
                  setXCollectionPaused(doc, true);
                  await waitForXNetwork(doc, isCancelled);
                  if (isCancelled()) break;
                } else {
                  await reportFailure(msg, detail.record.thread_id);
                }
              }
            }
            if (detail.record.article) newRecords.push({ kind: 'article', ...detail.record.article });
            if (Array.isArray(detail.record.related_records)) newRecords.push(...detail.record.related_records);
            delete detail.record.article;
            delete detail.record.related_records;
            newRecords.push(detail.record);
            if (!await waitForXNetwork(doc, isCancelled)) break;
            await flushRecords(extracted.tweet_id);
            if (totalQueued > 0) break;
            continue;
          }


        }
        // Liveness heartbeat: skipping already-captured cards produces no
        // batch commits. Keep Core watchdog informed the collector is alive.
        if (typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
          try { const r: any = chrome.runtime.sendMessage({ type: 'X_CHECKPOINT_UPDATE', payload: { run_id: options.runId, scroll_y: Math.round((doc.defaultView||window).scrollY||lastScrollY), last_item_id: lastItemId } }); void Promise.resolve(r).catch(() => {}); } catch {}
        }
        // D-097 gap #2: surface the skip-scroll stage so monitoring can tell
        // "alive, skipping captured backlog" from "stuck".
        if (skippedCapturedThisPass && totalSaved - initialSavedCount === 0) writeSkipLiveStage();

      // D-072a: hitOverlap is not a terminal stop (captured cards are cheap skips).
      // D-097 build mode: do not stop at last-saved/old-captured boundary; keep scrolling older until budget/cancel/error.
      // Stop only on error, genuinely-new budget exhaustion, queued backlog, or cancel.
      if (firstBatchError || totalCollected >= maxPostsPerRun || totalQueued > 0) {
        break;
      }
      } else {
        // Seen cards above the bottom are not evidence of timeline exhaustion.
        const height = Math.max(doc.documentElement.scrollHeight, doc.body.scrollHeight);
        const atBottom = !!currentWin && height > 0 && currentWin.scrollY + currentWin.innerHeight >= height - 8;
        settledBottomChecks = atBottom && !hasVisibleProgressbar(doc) && height === previousTimelineHeight
          ? settledBottomChecks + 1 : 0;
        previousTimelineHeight = height;
        // A settled empty shell is not proof that the source ever mounted.
        // But scrolling forever with zero bound tweets is also not progress:
        // it burns the Core watchdog budget and produces a silent stall.
        // After a bounded settle window, fail loudly so the run can be
        // resumed from its committed cursor once the page/source recovers.
        if (settledBottomChecks >= 4) {
          if (tweetEls.length === 0 && settledBottomChecks >= 8) {
            totalFailed++;
            await reportFailure(
              'X timeline mounted no tweet cards after repeated bottom-settled scrolls; refusing to scroll indefinitely with zero progress.',
              undefined,
              'X_CAPTURE_WEIRD_ISSUE',
              true
            );
            break;
          }
          if (tweetEls.length > 0) {
            if (!buildMode) {
              sourceEndObserved = true;
              break;
            }
            // D-097 + §18.6: a settled bottom reached while the visible cards
            // are dominated by already-seen IDs is NOT source exhaustion
            // (D-096: the followed feed is non-exhaustible). Suppress
            // sourceEndObserved and keep skipping to the existing hard effort
            // bound (maxScrolls / 30-min budget); the loop-end guard fails loudly
            // there with a region-specific, classified message — never success.
            const visibleIds = tweetEls
              .map((el) => extractTweet(el)?.tweet_id)
              .filter((id): id is string => typeof id === 'string' && id.length > 0);
            // §18.6 truthfulness: captured-set membership ONLY. seenTweetIds
            // also holds new-but-unsaved and thread IDs, and in this else-branch
            // EVERY extractable card is already seen — OR-ing it makes the old
            // "captured-dominated" test tautological and mislabels failed saves
            // as "already-captured backlog".
            const capturedIds = visibleIds.filter(
              (id) => knownCheckpointSet.has(id)
            ).length;
            const capturedDominated = visibleIds.length > 0 &&
              capturedIds >= Math.ceil(visibleIds.length / 2);
            const zeroNewCommits = totalSaved - initialSavedCount === 0;
            if (zeroNewCommits && visibleIds.length > 0) {
              // Distinct classification drives the bound-time message:
              //  - captured-dominated: genuine "already-captured backlog";
              //  - seen-but-not-captured: inspect X_BATCH/extraction, NEVER
              //    label it a captured backlog and NEVER declare clean success.
              skipRegionKind = capturedDominated ? 'captured' : 'seen-uncaptured';
              // keep scrolling to the effort bound; sourceEndObserved stays
              // false in BOTH cases (D-096); liveness stage written below
            } else {
              // A genuine new commit happened, or no card could be extracted:
              // preserve the old clean settled-end behaviour unchanged.
              sourceEndObserved = true;
              break;
            }
          }
        }
        // Liveness: skip-scrolling through already-captured/seen cards produces
        // no batch commits, but the collector is alive. Report checkpoint so
        // Core watchdog doesn't pause it as stalled.
        if (typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
          try { const r: any = chrome.runtime.sendMessage({ type: 'X_CHECKPOINT_UPDATE', payload: { run_id: options.runId, scroll_y: Math.round((doc.defaultView||window).scrollY||lastScrollY), last_item_id: lastItemId } }); void Promise.resolve(r).catch(() => {}); } catch {}
        }
        // D-097 gap #2: keep x_live_activity.stage meaningful during skip-scroll.
        if (tweetEls.length > 0 && totalSaved - initialSavedCount === 0) writeSkipLiveStage();
      }

      if (isCancelled()) break;

      // Continuous viewport scroll in live browser
      const win = doc.defaultView || (typeof window !== 'undefined' ? window : null);
      if (win && typeof win.scrollBy === 'function') {
        win.scrollBy({ top: 800, behavior: 'smooth' });
        await sleepXOnline(doc, 1200, isCancelled);
        if (isCancelled()) break;
      } else {
        // Without scrolling, traversal cannot establish source completion.
        break;
      }
    }

    if (isCancelled()) {
      this.clearRun(options.runId);
      return cancelledResult();
    }

    // D-072a/D-103/§18: exhaustion is a defect only when the run observed no
    // source end and committed nothing genuinely new. Use the DELTA against the
    // resume seed: a resumed run with savedCount>0 and zero new commits must
    // still fail loudly at the bound, not slip through on totalSaved>0.
    if (!sourceEndObserved && totalCollected < maxPostsPerRun && !firstBatchError && totalQueued === 0 && totalSaved - initialSavedCount === 0) {
      totalFailed++;
      const boundMessage = skipRegionKind === 'seen-uncaptured'
        ? 'X collector reached its effort bound with no new items committed while traversing seen-but-uncaptured posts (not in the captured set; inspect X_BATCH/extraction). Refusing clean success.'
        : skipRegionKind === 'captured'
          ? 'X collector stayed inside the already-captured backlog until its effort bound and committed no new items; refusing to report clean success.'
          : 'X timeline traversal ended before its source end could be verified and saved no new items. Retry; collection may be stalled.';
      await reportFailure(boundMessage, undefined, skipRegionKind ? 'X_CAPTURE_WEIRD_ISSUE' : 'X_CAPTURE_FAILED', true);
    }

    // A stranded pause expired without an unpause: the run must end as a loud,
    // classified miss in Core, never as a silent watchdog-only stall.
    const pauseStall = consumeXNetworkStall(doc);
    if (pauseStall && !isCancelled()) {
      totalFailed++;
      const stallMessage = `${pauseStall} Pausing for fix/resume; run continues from committed cursor after resume.`;
      // A generic "traversal ended" error may already be recorded because the
      // stranded pause produced no saves. The orphaned pause is the real cause.
      if (!firstBatchError || firstBatchError.startsWith('X timeline traversal ended before'))
        firstBatchError = stallMessage;
      await reportFailure(stallMessage, undefined, 'X_COLLECTOR_PAUSE_STALLED', true);
    }

    const result = {
      ok: totalFailed === 0 && totalQueued === 0,
      totalSaved,
      totalFailed,
      totalQueued,
      totalTimelineItems: totalCollected,
      hitOverlap,
      overlapId,
      ...(firstBatchError ? { error: firstBatchError } : {}),
    };
    this.clearRun(options.runId);
    return result;
  }
}

/**
 * Generation marker for the injected content script, derived from the runtime
 * source of the collection functions. A rebuilt content_x.js produces a
 * different marker even when it is injected into a tab that already ran an
 * older build. initializeContentScript uses the marker to replace a stale
 * coordinator (whose methods close over the OLD build's functions) instead of
 * reusing it — the exact class of bug where a fixed requestXDetailRecord was
 * on disk but never executed on RESUME_RUN. Same-build re-injections keep the
 * marker and reuse the coordinator, so listeners/timers are not duplicated.
 */
function hashContentGeneration(parts: string[]): string {
  let hash = 2166136261; // FNV-1a
  const source = parts.join('\u0000');
  for (let i = 0; i < source.length; i++) {
    hash ^= source.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return (hash >>> 0).toString(36);
}

export const CONTENT_SCRIPT_GENERATION = hashContentGeneration([
  XContentCoordinator.toString(), // every coordinator method, in one fingerprint
  initializeContentScript.toString(), // the whole message receiver
  formatDetailFailureForRun.toString(),
  detectLoggedInAccount.toString(),
  verifyAccountPreflight.toString(),
  detectChallengeOrRateLimit.toString(),
  verifyPostsHeading.toString(),
  findNewPostNotificationLink.toString(),
  dispatchHumanClick.toString(),
  navigateToTimelineFromNotifications.toString(),
  navigateBackToTimeline.toString(),
  recoverToTimeline.toString(),
  createBatches.toString(),
  reportXCaptureMiss.toString(),
  rememberUnsentMiss.toString(),
  sendBatchToWorker.toString(),
  articleContainsExactStatusId.toString(),
  canObserveXPage.toString(),
  hiddenPageError.toString(),
  pageReloadError.toString(),
  findXReloadRetryControl.toString(),
  navigateXDetail.toString(),
  extractXDetailRecord.toString(),
  hasVisibleProgressbar.toString(),
  requestXDetailRecord.toString(),
  collectTimelineTweets.toString(),
  xOnlineNow.toString(),
  bindXNetwork.toString(),
  waitForXNetwork.toString(),
  xNetworkStalled.toString(),
  consumeXNetworkStall.toString(),
  setXCollectionPaused.toString(),
  sleepXOnline.toString(),
  recoverXNetworkOperation.toString(),
  extractTweet.toString(),
  handleShowMore.toString(),
  findShowMoreControl.toString(),
  extractArticle.toString(),
  buildObservedThread.toString(),
  mergeObservedOrder.toString(),
  assertSafeTarget.toString(),
  isProhibitedElement.toString(),
]);

// Top-level initialization in browser content script context
export function initializeContentScript(): XContentCoordinator {
  const pageWindow = typeof window !== 'undefined' ? window as any : undefined;
  const existingCoordinator: XContentCoordinator | undefined = pageWindow?.__tweetIntelligenceX;
  const generationChanged = pageWindow?.__tweetIntelligenceXVersion !== CONTENT_SCRIPT_GENERATION;
  let coordinator: XContentCoordinator;
  if (existingCoordinator && !generationChanged) {
    coordinator = existingCoordinator;
  } else {
    // A new build (or a first injection) must run with THIS script's closures.
    // Retire the previous coordinator so its in-flight waits unwind.
    if (existingCoordinator && typeof existingCoordinator.dispose === 'function') {
      try { existingCoordinator.dispose(); } catch { /* Older build without dispose. */ }
    }
    coordinator = new XContentCoordinator();
  }
  if (pageWindow) {
    pageWindow.__tweetIntelligenceX = coordinator;
    pageWindow.__tweetIntelligenceXVersion = CONTENT_SCRIPT_GENERATION;
  }

  if (typeof chrome !== 'undefined' && chrome.runtime?.onMessage) {
    const previousListener = pageWindow?.__tweetIntelligenceXMessageListener;
    if (previousListener) {
      try {
        chrome.runtime.onMessage.removeListener(previousListener);
      } catch {
        // A listener from the previous extension runtime may no longer be removable.
      }
    }
    const messageListener = (message: any, sender: any, sendResponse: (res: any) => void) => {
      if (['START_X_COLLECTION', 'STOP_X_COLLECTION'].includes(message?.type) &&
          (!chrome.runtime.id || sender?.id !== chrome.runtime.id)) {
        sendResponse({ ok: false, error: { code: 'UNTRUSTED_X_CONTROL', message: 'X control rejected an untrusted sender.' } });
        return false;
      }
      if (message?.type === 'GET_X_ACCOUNT') {
        if (sender?.id !== chrome.runtime.id) return false;
        sendResponse({ ok: true, data: detectLoggedInAccount(document) });
        return false;
      }
      if (message?.type === 'NAVIGATE_X_DETAIL') {
        const { run_id, tweet_id, status_url } = message.payload || {};
        if (!run_id || !tweet_id || sender?.id !== chrome.runtime.id) {
          sendResponse({ ok: false, error: { code: 'DETAIL_SENDER_URL_MISMATCH', message: 'X navigation rejected an untrusted sender or missing run/post identity.' } });
          return false;
        }
        bindXNetwork(document, run_id);
        recoverXNetworkOperation(document, () => navigateXDetail(document, status_url, String(tweet_id)), () => false)
          .then(() => sendResponse({ ok: true }))
          .catch((error: any) => sendResponse({ ok: false, error: { code: error?.code || 'DETAIL_NAVIGATION_FAILED', message: error.message } }));
        return true;
      }
      if (message && message.type === 'EXTRACT_X_DETAIL') {
        const runId = message.payload?.run_id;
        const tweetId = message.payload?.tweet_id;
        // This message is sent by the extension service worker to a content script.
        // Chrome's MessageSender.tab is absent for extension-originated messages;
        // authenticate the extension sender and validate the receiving page's status ID.
        const senderUrl = sender?.url || '';
        const senderId = sender?.id || '';
        const pageTweetId = location.pathname.match(/\/status\/(\d+)(?:\/|$)/)?.[1];
        if (!runId || !tweetId || senderId !== chrome.runtime.id || pageTweetId !== String(tweetId)) {
          const pageUrl = `${location.origin}${location.pathname}`.slice(0, 300);
          const safeSenderUrl = (() => {
            try {
              const url = new URL(senderUrl);
              return `${url.origin}${url.pathname}`.slice(0, 300);
            } catch {
              return String(senderUrl).split(/[?#]/, 1)[0].slice(0, 300);
            }
          })();
          sendResponse({
            ok: false,
            error: {
              code: 'DETAIL_SENDER_URL_MISMATCH',
              message: 'The detail extraction handler rejected the request because its sender or page URL did not match the requested tweet.',
              technical_context: JSON.stringify({
                stage: 'content_sender_url_guard',
                expected_tweet_id: String(tweetId).slice(0, 40),
                sender_url: safeSenderUrl,
                page_url: pageUrl,
                expect_thread: Boolean(message.payload?.expect_thread),
              }),
            },
          });
          return false;
        }
        bindXNetwork(document, runId);
        recoverXNetworkOperation(document, () => extractXDetailRecord(document, { tweetId, expectThread: Boolean(message.payload?.expect_thread), expectArticle: Boolean(message.payload?.expect_article), expectQuotedThread: Boolean(message.payload?.expect_quoted_thread), expectedAccount: message.payload?.expected_account }), result => Boolean(result.error?.startsWith('X page did not mount;')))
          .then((result) => result.record
            ? sendResponse({ ok: true, data: { record: result.record } })
            : sendResponse({ ok: false, error: { code: result.error?.startsWith('X page did not mount;') ? 'X_PAGE_NOT_MOUNTED' : result.error?.startsWith('X thread loading stalled;') ? 'X_THREAD_LOADING_STALLED' : 'DETAIL_EXTRACTION_FAILED', message: result.error || 'Could not verify complete detail content.' } }))
          .catch((error: any) => {
            sendResponse({
              ok: false,
              error: {
                code: 'DETAIL_EXTRACTION_EXCEPTION',
                message: 'X detail extraction failed unexpectedly.',
                technical_context: JSON.stringify({
                  stage: 'content_detail_extraction',
                  exception_name: typeof error?.name === 'string' ? error.name.slice(0, 80) : 'Error',
                }),
              },
            });
          });
        return true;
      }
      if (message && message.type === 'START_X_COLLECTION') {
        const runId = message.payload?.run_id || `run_${Date.now()}`;
        const knownCheckpointIds = message.payload?.knownCheckpointIds || [];
        const maxPostsPerRun = message.payload?.max_posts_per_run ?? message.payload?.maxPostsPerRun ?? 200;
        const buildMode = message.payload?.build_mode === true;
        coordinator
          .executeTimelineScrape(document, { runId, knownCheckpointIds, maxPostsPerRun, buildMode, expectedAccount: message.payload?.expected_account, resume:message.payload?.resume })
          .then(async (res) => {
            // Persist BEFORE replying: if the MV3 worker dies in this gap, the
            // result still exists for the next worker to finalize from storage.
            await rememberXFinalResult(runId, res);
            sendResponse(res);
          })
          .catch(async (err) => {
            coordinator.clearRun(runId);
            const failure = {
              ok: false,
              totalSaved: 0,
              totalFailed: 0,
              totalQueued: 0,
              hitOverlap: false,
              error: err?.message || 'Scrape execution failed',
            };
            await rememberXFinalResult(runId, failure);
            sendResponse(failure);
          });
        return true; // Keep message channel open for async response
      }
      if (message?.type === 'SET_X_COLLECTION_PAUSED') {
        const { run_id, paused } = message.payload || {};
        if (!run_id || typeof paused !== 'boolean' || sender?.id !== chrome.runtime.id) {
          sendResponse({ok:false, error:{code:'UNTRUSTED_PAUSE', message:'Untrusted collection pause.'}});
          return false;
        }
        bindXNetwork(document, run_id);
        setXCollectionPaused(document, paused);
        if (paused && typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
          try {
            const liveScrollY = Math.round((document.defaultView||window).scrollY||0);
            const trackedScrollY = Number(document.documentElement.getAttribute('data-ti-x-scroll-y') || '0');
            const scroll_y = Math.max(0, Math.floor(liveScrollY), Number.isFinite(trackedScrollY) ? trackedScrollY : 0);
            const r:any = chrome.runtime.sendMessage({ type: 'X_CHECKPOINT_UPDATE', payload: { run_id, scroll_y, last_item_id: document.documentElement.getAttribute('data-ti-x-last-item') || '' } });
            void Promise.resolve(r).catch(()=>{});
          } catch {}
        }
        sendResponse({ok:true, data:{run_id, paused}});
        return false;
      }
      if (message && message.type === 'STOP_X_COLLECTION') {
        const runId = message.payload?.run_id;
        const stopped = typeof runId === 'string' && coordinator.stopRun(runId);
        sendResponse({ ok: true, data: { run_id: runId, stopped } });
      }
    };
    chrome.runtime.onMessage.addListener(messageListener);
    if (pageWindow) pageWindow.__tweetIntelligenceXMessageListener = messageListener;
  }

  return coordinator;
}

if (typeof window !== 'undefined' && typeof document !== 'undefined') {
  const coordinator = initializeContentScript();
  // Observe the signed-in identity after mounting; no navigation or collection.
  if (/^(?:www\.)?x\.com$/.test(location.hostname) && typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
    void coordinator.runPreflight(document);
  }
}
