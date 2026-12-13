/** Online-time budgets: an outage pauses observation, never establishes source end. */
import { assertSafeTarget, SELECTORS } from './selectors';

type NetworkState = { runId?: string; offlineAt?: number; pausedMs: number; recover: boolean; revision: number; paused?: boolean; pausedAt?: number; pauseStalled?: string; holdAt?: number; heldMs?: number };

/**
 * A locally held pause is a wait for the observer to unpause this document.
 * An MV3 worker restart between the miss report and the unpause leaves nobody
 * who can release it, so the old unbounded `waitForXNetwork` loop wedged the
 * collector with no notification. This is WALL-CLOCK time on purpose: the
 * online clock freezes while paused, so an xOnlineNow-based deadline could
 * never expire here. A genuine `navigator.onLine === false` outage stays
 * unbounded (and is reported through X_NETWORK_STATE) so outages never
 * masquerade as capture misses.
 */
export const X_PAUSE_RECOVERY_TIMEOUT_MS = 120_000;
const states = new WeakMap<Document, NetworkState>();

export function bindXNetwork(doc: Document, runId?: string): void {
  let state = states.get(doc);
  if (!state) {
    state = { pausedMs: 0, recover: false, revision: 0 };
    states.set(doc, state);
    const update = () => {
      const current = states.get(doc)!;
      const offline = doc.defaultView?.navigator.onLine === false;
      if (offline && current.offlineAt === undefined) {
        current.offlineAt = Date.now();
        current.recover = true;
        current.revision++;
      } else if (!offline && current.offlineAt !== undefined) {
        current.pausedMs += Date.now() - current.offlineAt;
        current.offlineAt = undefined;
      }
      xOnlineNow(doc);
      doc.documentElement.setAttribute('data-ti-network', offline ? 'offline' : 'online');
      if (current.runId && typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
        void chrome.runtime.sendMessage({ type: 'X_NETWORK_STATE', payload: {
          run_id: current.runId, offline,
        } }).catch(() => {});
      }
    };
    doc.defaultView?.addEventListener('offline', update);
    doc.defaultView?.addEventListener('online', update);
    update();
  }
  if (runId && state.runId !== runId) {
    state.runId = runId;
    if (typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
      void chrome.runtime.sendMessage({ type: 'X_NETWORK_STATE', payload: { run_id: runId,
        offline: doc.defaultView?.navigator.onLine === false } }).catch(() => {});
    }
  }
}

/** A fresh outage during source recovery is another pause, not a second failed attempt. */
export async function recoverXNetworkOperation<T>(doc: Document, operation: () => Promise<T>,
  sourceFailed: (result: T) => boolean, cancelled: () => boolean = () => false): Promise<T> {
  while (true) {
    if (!await waitForXNetwork(doc, cancelled)) throw new Error('X collection stopped while waiting for network.');
    const revision = states.get(doc)!.revision;
    try {
      const result = await operation();
      if (!sourceFailed(result) || (doc.defaultView?.navigator.onLine !== false && states.get(doc)!.revision === revision)) return result;
    } catch (error: any) {
      if (error?.code !== 'X_PAGE_NOT_MOUNTED' ||
          (doc.defaultView?.navigator.onLine !== false && states.get(doc)!.revision === revision)) throw error;
    }
    // Retry the same canonical operation only after a newly observed outage.
    // With no new outage, the ordinary bounded source failure propagates.
  }
}

/** Pause only collection work, preserving the document and its traversal state. */
export function setXCollectionPaused(doc: Document, paused: boolean): void {
  bindXNetwork(doc);
  const state = states.get(doc)!;
  state.paused = paused;
  state.pausedAt = paused ? Date.now() : undefined;
  if (!paused) state.pauseStalled = undefined;
  doc.documentElement.setAttribute('data-ti-paused', String(paused));
  xOnlineNow(doc);
}

/** Non-consuming check used by the scrape loop to unwind a stranded pause. */
export function xNetworkStalled(doc: Document): boolean {
  return Boolean(states.get(doc)?.pauseStalled);
}

/** Consume the one-shot reason so the run reports the stall exactly once. */
export function consumeXNetworkStall(doc: Document): string | undefined {
  const state = states.get(doc);
  const reason = state?.pauseStalled;
  if (state && reason) state.pauseStalled = undefined;
  return reason;
}

export function xOnlineNow(doc: Document): number {
  bindXNetwork(doc);
  const state = states.get(doc)!;
  const now = Date.now();
  const held = state.paused || doc.defaultView?.navigator.onLine === false;
  if (held && state.holdAt === undefined) state.holdAt = now;
  if (!held && state.holdAt !== undefined) {
    state.heldMs = (state.heldMs || 0) + now - state.holdAt;
    state.holdAt = undefined;
  }
  return (state.holdAt ?? now) - (state.heldMs || 0);
}

export async function waitForXNetwork(doc: Document, cancelled: () => boolean = () => false): Promise<boolean> {
  bindXNetwork(doc);
  while (doc.defaultView?.navigator.onLine === false || states.get(doc)!.paused) {
    if (cancelled()) return false;
    const state = states.get(doc)!;
    // An unpause never arrived (worker restarted / observer lost the run).
    // Release the local gate so every caller unwinds instead of freezing.
    if (state.paused) {
      state.pausedAt ??= Date.now();
      if (Date.now() - state.pausedAt >= X_PAUSE_RECOVERY_TIMEOUT_MS) {
        setXCollectionPaused(doc, false);
        state.pauseStalled = `X collection stayed paused for ${X_PAUSE_RECOVERY_TIMEOUT_MS / 1000}s without an unpause; the observer may have restarted.`;
        return false;
      }
    }
    await new Promise(resolve => setTimeout(resolve, 200));
  }
  if (cancelled()) return false;
  const state = states.get(doc)!;
  if (state.recover) {
    state.recover = false;
    // Retry X's failed request in place; retain the timeline's cursor and seen IDs.
    const primary = doc.querySelector('[data-testid="primaryColumn"], main') || doc.body;
    const retry = Array.from(primary.querySelectorAll('button,a,[role="button"]')).find(el =>
      !el.closest(SELECTORS.tweet) && /^(retry|refresh)$/i.test((el.textContent || '').trim()));
    if (retry) {
      assertSafeTarget(retry);
      (retry as HTMLElement).click();
      // X may retain its error screen while the restarted request is in flight.
      // Give it the same bounded online mount budget as account preflight.
      const end = xOnlineNow(doc) + 8000;
      do {
        await sleepXOnline(doc, 200, cancelled);
        if (cancelled()) return false;
      } while (retry.isConnected && xOnlineNow(doc) < end);
      return waitForXNetwork(doc, cancelled);
    }
  }
  return true;
}

export async function sleepXOnline(doc: Document, ms: number, cancelled: () => boolean = () => false): Promise<void> {
  const end = xOnlineNow(doc) + ms;
  while (await waitForXNetwork(doc, cancelled)) {
    const remaining = end - xOnlineNow(doc);
    if (remaining <= 0) return;
    await new Promise(resolve => setTimeout(resolve, Math.min(200, remaining)));
  }
}
