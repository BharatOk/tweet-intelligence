/** Online-time budgets: an outage pauses observation, never establishes source end. */
import { assertSafeTarget } from './selectors';

type NetworkState = { runId?: string; offlineAt?: number; pausedMs: number; recover: boolean; revision: number };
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

export function xOnlineNow(doc: Document): number {
  bindXNetwork(doc);
  const state = states.get(doc)!;
  return (state.offlineAt ?? Date.now()) - state.pausedMs;
}

export async function waitForXNetwork(doc: Document, cancelled: () => boolean = () => false): Promise<boolean> {
  bindXNetwork(doc);
  while (doc.defaultView?.navigator.onLine === false) {
    if (cancelled()) return false;
    await new Promise(resolve => setTimeout(resolve, 200));
  }
  if (cancelled()) return false;
  const state = states.get(doc)!;
  if (state.recover) {
    state.recover = false;
    // Retry X's failed request in place; retain the timeline's cursor and seen IDs.
    const primary = doc.querySelector('[data-testid="primaryColumn"]') || doc.body;
    const retry = Array.from(primary.querySelectorAll('button,a,[role="button"]')).find(el =>
      !el.closest('article[data-testid="tweet"]') && /^(retry|refresh)$/i.test((el.textContent || '').trim()));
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
