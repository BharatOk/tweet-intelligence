/**
 * Background Service Worker for Tweet Intelligence extension.
 * Handles alarms, emergency error caching in chrome.storage.local,
 * message dispatch, outbox loopback forwarding, and 15-minute preflight retries.
 */

import {
  setupAlarms,
  schedulePreflightRetry,
  clearPreflightRetry,
  ALARM_OUTBOX_REPLAY,
  ALARM_SCHEDULE_CHECK,
  ALARM_STATUS_POLL,
  ALARM_PREFLIGHT_RETRY,
  ALARM_WATCHLIST_SYNC,
  PREFLIGHT_RETRY_INTERVAL_MINUTES,
  MAX_PREFLIGHT_RETRIES,
} from './alarms';
import { defaultApiClient, ApiClient } from './api';
import { defaultOutbox, OutboxBatch, isPermanentRejection } from './outbox';
import { ExtensionMessage, ExtensionResponse, EmergencyErrorPayload, X_LIVE_ACTIVITY_STORAGE_KEY, X_PENDING_CAPTURE_MISSES_KEY, X_PENDING_FINAL_RESULTS_KEY } from './messages';
import { DetailDispatchError, detailDispatchFailure, normalizeDetailExtractionResponse } from './detailResponse';
import { XBackgroundFocus } from './xBackgroundFocus';
import { collectXViaDeviceFollow } from './xApiCollector';
import { syncAccountWatchlist, WATCHLIST_SYNC_DEGRADED, WATCHLIST_SYNC_STATUS_KEY } from './xWatchlistSync';
import { JournalWriter, openJournalStore, type RunJournalState } from './runJournal';

// Pattern 1 (Area A.1): the journal is the durable record of what a run actually
// did - committed batches, typed failures, stop acknowledgement, terminal state.
// It is written at the points that already exist and its writes are ordered, but
// they never throw: a journal failure cannot fail a capture.
export const xRunJournal = new JournalWriter(openJournalStore());

export const EMERGENCY_ERROR_STORAGE_KEY = 'emergency_error';
export const LATEST_MANUAL_RUNS_STORAGE_KEY = 'latest_manual_source_runs';
export const LAST_FAILED_X_RUN_STORAGE_KEY = 'last_failed_x_run';
export const BACKEND_NATIVE_HOST_NAME = 'com.sharkoutbound.tweet_intelligence';
// Detail navigation/extraction can spend ~8s in account preflight plus ~18s mounting a thread;
// a cold NAVIGATE_X_DETAIL round-trip was measured at 9,996ms (ord 74), right at the old 10s cap.
// This single budget covers all detail message waits (NAVIGATE + EXTRACT + receiver registration).
const X_DETAIL_RESPONSE_TIMEOUT_MS = 40_000;
// Measured 2026-11-19: the poisoned detail permalink (2123542541257572775) reached readyState=complete
// at ~77.7s, far beyond the old 30s online-time budget. Cover ~2.3x that worst case so slow detail
// loads finish; the main collector-tab load keeps its own 60s budget (measured ~36s).
const X_DETAIL_TAB_LOAD_TIMEOUT_MS = 180_000;

type XResumeCheckpoint = {run_id:string; captured_root_ids:string[]; seen_tweet_ids:string[]; after_tweet_id:string; saved_count:number; window_id?:number; tab_id?:number; detail_tab_id?:number; acknowledged_batch_ids?:string[]; continued_from_run_id?:string; prior_root_count?:number; retry_item_ids?:string[]; browser_session_id?:string; scroll_y?:number; last_item_id?:string; build_mode?:boolean};

type ActiveXCollector = { windowId?: number; tabId?: number; detailTabId?: number; detailBusy?: boolean; sourceStarted?: boolean; expectedAccount?: string; cancelRequested: boolean; checkpoint?: XResumeCheckpoint; requestedRootIds?: Set<string>; paused?: boolean; stopAcknowledged?: boolean; offlineTabs?: Set<number>; networkHeartbeat?: ReturnType<typeof setInterval>; networkWrites?: Promise<void>; lastNetworkWaiting?: boolean; networkClosed?: boolean; focus?: XBackgroundFocus; onlineBudgetGeneration?: number };
const activeXCollectors = new Map<string, ActiveXCollector>();
// In-memory durable claim for the RESUME_RUN window. A manual resume flips Core
// to `running` at worker.ts:1366 but registers activeXCollectors only after two
// awaits (:1368/:1369). recoverInterruptedXCollectors can fire inside that gap,
// see status=running with no live collector, and (on a replayAll throw) call
// pauseRun at :194 - the observed immediate re-pause. This set (mirrored by a
// persisted x_resuming_<id> flag) makes recovery skip a run that is being resumed.
const resumingXRuns = new Set<string>();

// Pattern 3 (Littlebird, 2026-11-18): a run must never be described as stopped
// unless the thing that was collecting it said it stopped. Three separate facts
// were previously collapsed into `collector_stop_acknowledged: true`.
export function xStopReport(collector: ActiveXCollector): {
  collector_stop_acknowledged: boolean;
  collector_status: 'stop_acknowledged' | 'stop_unacknowledged' | 'no_local_collector';
} {
  if (collector.stopAcknowledged === true) {
    return { collector_stop_acknowledged: true, collector_status: 'stop_acknowledged' };
  }
  // No tab was ever opened for this run, so there was nothing to acknowledge.
  // That is a different fact from "asked it to stop and it never answered".
  if (collector.tabId == null) {
    return { collector_stop_acknowledged: false, collector_status: 'no_local_collector' };
  }
  return { collector_stop_acknowledged: false, collector_status: 'stop_unacknowledged' };
}

const X_LOST_RUN_REASON =
  'This run was lost: the extension worker or the browser closed before it could finish, so nothing is collecting it now. Retry to continue from the last saved checkpoint.';

// A run whose worker died cannot be finished by anything: MV3 does not resume an
// in-flight collection. Before this, such a run stayed `running` in the app
// forever - a lost run wearing a running costume. Report it as lost, locally and
// immediately, without touching what was already captured.
export async function reconcileLostXRuns(): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.storage?.local) return;
  const stored = await chrome.storage.local.get(LATEST_MANUAL_RUNS_STORAGE_KEY);
  const current = stored?.[LATEST_MANUAL_RUNS_STORAGE_KEY]?.x;
  if (!current || current.status !== 'running' || activeXCollectors.has(current.run_id)) return;
  // The journal can already hold a terminal event the pointer never received
  // (a run that finished and then lost its manual-run write). Trust the record.
  const recorded = await xRunJournal.replay(current.run_id).catch(() => undefined);
  if (recorded && recorded.status !== 'running' && recorded.status !== 'stopping') return;
  await xRunJournal.append(current.run_id, 'run_lost', {
    detail: { reason: 'worker_restarted_without_terminal_event', saved: recorded?.saved, failed: recorded?.failed },
  });
  await updateManualRunStatus('x', current.run_id, 'lost', X_LOST_RUN_REASON);
}

void reconcileLostXRuns().catch(() => { /* Startup must never block a capture. */ });

async function recordXActivity(runId: string, stage: string, itemId?: string): Promise<void> {
  const collector = activeXCollectors.get(runId);
  if (!collector || collector.cancelRequested || collector.networkClosed || typeof chrome === 'undefined' || !chrome.storage?.local) return;
  try {
    await chrome.storage.local.set({[X_LIVE_ACTIVITY_STORAGE_KEY]: {run_id:runId,stage,...(itemId ? {item_id:itemId} : {}),updated_at:new Date().toISOString()}});
  } catch { /* Optional UI activity must not prevent durable capture/checkpoint handling. */ }
}

async function xBrowserSessionId(): Promise<string | undefined> {
  if (!chrome.storage?.session) return undefined;
  const stored = await chrome.storage.session.get('x_browser_session_id');
  if (typeof stored.x_browser_session_id === 'string') return stored.x_browser_session_id;
  const id = crypto.randomUUID();
  await chrome.storage.session.set({x_browser_session_id:id});
  return id;
}

function validXCheckpoint(value: any, runId: string): value is XResumeCheckpoint {
  if (!value || value.run_id !== runId || !Array.isArray(value.captured_root_ids) || !Array.isArray(value.seen_tweet_ids)) return false;
  if (![...value.captured_root_ids,...value.seen_tweet_ids].every(id => typeof id === 'string' && /^\d+$/.test(id))) return false;
  return value.captured_root_ids.length === 0 ? value.after_tweet_id === '' :
    value.after_tweet_id === value.captured_root_ids.at(-1) && value.seen_tweet_ids.includes(value.after_tweet_id);
}

// OF-106/OF-121 (Area B, journal-resume). The durable journal is the record of
// what was actually committed/saved/failed; the `x_resume_<id>` object is the
// ONLY place the DOM/navigation/session seed lives (scroll_y, tab/window ids,
// browser_session_id, after_tweet_id cursor). Resume must MERGE the two, never
// swap them: a straight journal swap drops the navigation seed and re-scrapes
// the verified prefix (D-020/D-022).
export type ResumeDivergence = {
  saved?: { journal: number; checkpoint: number };
  /** Committed roots the checkpoint claims that the journal cannot corroborate. */
  committed?: { checkpoint_only: string[] };
};

export type ResumeMerge = {
  checkpoint: XResumeCheckpoint | undefined;
  source: 'journal+storage' | 'journal' | 'storage' | 'none';
  journalSaved: number;
  journalCommittedIds: string[];
  journalFailedIds: string[];
  divergence?: ResumeDivergence;
};

const EMPTY_RESUME = (runId: string): XResumeCheckpoint => ({
  run_id: runId, captured_root_ids: [], seen_tweet_ids: [], after_tweet_id: '', saved_count: 0,
});

/**
 * Pure merge of journal facts into a storage checkpoint.
 * `state === undefined` (replay unavailable, or a journal with no committed /
 * saved / failed facts) returns the checkpoint UNCHANGED - the storage + Core
 * fallback, with no regression. The journal never supplies a navigation seed,
 * so committed ids are added to the skip set and the cursor is left untouched.
 */
export function mergeResumeFacts(
  runId: string,
  base: XResumeCheckpoint | undefined,
  state: RunJournalState | undefined,
): ResumeMerge {
  const committed = state?.committed_ids ?? [];
  const failed = state?.failed_ids ?? [];
  const saved = state && Number.isFinite(state.saved) ? state.saved : 0;
  const hasFacts = Boolean(state) && (saved > 0 || (state?.failed ?? 0) > 0 || committed.length > 0 || failed.length > 0);

  if (!state || !hasFacts) {
    return {
      checkpoint: base,
      source: base ? 'storage' : 'none',
      journalSaved: saved,
      journalCommittedIds: committed,
      journalFailedIds: failed,
    };
  }

  const committedSet = new Set(committed);
  const checkpointOnlyRoots = (base?.captured_root_ids ?? []).filter(id => !committedSet.has(id));
  const divergence: ResumeDivergence = {};
  if (base && base.saved_count !== saved) divergence.saved = { journal: saved, checkpoint: base.saved_count };
  if (checkpointOnlyRoots.length) divergence.committed = { checkpoint_only: checkpointOnlyRoots };

  // Start from storage so every DOM/navigation/session/cursor field survives.
  const merged: XResumeCheckpoint = base ? { ...base } : EMPTY_RESUME(runId);
  // The journal is authoritative for committed facts, but never let it undercut
  // a higher Core/checkpoint count: an incomplete journal (JournalWriter
  // swallows failed writes) would otherwise lose committed progress. When the
  // journal is AHEAD - the stale-checkpoint case this fix targets - its higher
  // count wins. Either way the gap is surfaced as a divergence, never resolved
  // silently.
  merged.saved_count = Math.max(saved, base?.saved_count ?? 0);
  // Committed ids are the skip set: union them in so a stale checkpoint can
  // never re-scrape a prefix the journal already committed. The cursor
  // (captured_root_ids / after_tweet_id) is deliberately left at the storage
  // value - that is the navigation seed; advancing it here would replay or skip
  // a prefix (D-020).
  merged.seen_tweet_ids = Array.from(new Set([...(base?.seen_tweet_ids ?? []), ...committed]));
  // Failed ids are retry ids (the same shape the RUN_NOW retry path already
  // uses at worker.ts retry_item_ids), so a durable failure is retried, never
  // silently counted as saved (D-103: no missed items).
  merged.retry_item_ids = Array.from(new Set([...(base?.retry_item_ids ?? []), ...failed]));

  return {
    checkpoint: merged,
    source: base ? 'journal+storage' : 'journal',
    journalSaved: saved,
    journalCommittedIds: committed,
    journalFailedIds: failed,
    ...(Object.keys(divergence).length ? { divergence } : {}),
  };
}

export type JournalReplay = (runId: string) => Promise<RunJournalState | undefined>;

const replayFromJournal: JournalReplay = (runId) =>
  xRunJournal.replay(runId).catch(() => undefined);

/**
 * I/O wrapper: replay the journal with a bounded wait (D-097 liveness - a hung
 * IndexedDB read must not wedge resume), then merge. A disagreement is surfaced
 * to the D-104 universal error channel; it is never silently resolved.
 */
export async function loadResumeWithJournal(
  runId: string,
  base: XResumeCheckpoint | undefined,
  replay: JournalReplay = replayFromJournal,
): Promise<ResumeMerge> {
  let state: RunJournalState | undefined;
  try {
    state = await withTimeout(replay(runId), 8000, 'X journal replay timed out').catch(() => undefined);
  } catch { state = undefined; }
  const merged = mergeResumeFacts(runId, base, state);
  if (merged.divergence) {
    await cacheEmergencyError({
      source: 'worker',
      message: `X resume divergence for run ${runId}: ${JSON.stringify(merged.divergence)}`,
      timestamp: new Date().toISOString(),
    });
  }
  return merged;
}

async function closeCancelledXTabs(runId: string): Promise<void> {
  const key = `x_resume_${runId}`;
  const owned = await chrome.storage.local.get([key, `x_owned_run_${runId}`]);
  const checkpoint = owned[key] as XResumeCheckpoint | undefined;
  const session = await chrome.storage.session?.get('x_browser_session_id');
  if (owned[`x_owned_run_${runId}`] !== true || !validXCheckpoint(checkpoint, runId) ||
      !checkpoint?.browser_session_id || checkpoint.browser_session_id !== session?.x_browser_session_id ||
      checkpoint.window_id == null) return;
  for (const id of new Set([checkpoint.tab_id, checkpoint.detail_tab_id])) {
    if (id == null) continue;
    const tab = await chrome.tabs.get(id).catch(() => null);
    if (tab?.windowId === checkpoint.window_id && /^https:\/\/(?:x\.com|twitter\.com)\//.test(tab.url || '')) {
      await chrome.tabs.remove(id);
    }
  }
}

export async function recordAcknowledgedXBatch(batch: Pick<OutboxBatch,'id'|'run_id'|'items'|'root_ids'>, receipt: any): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.storage?.local || !batch.root_ids?.length) return;
  const key = `x_resume_${batch.run_id}`;
  const previous = (await chrome.storage.local.get([key]))[key] as XResumeCheckpoint | undefined;
  if (!validXCheckpoint(previous,batch.run_id)) throw new Error('Committed X delivery has no valid continuation checkpoint.');
  if (previous.acknowledged_batch_ids?.includes(batch.id)) return;
  const ids = batch.items.filter((r:any)=>r.kind==='tweet').map((r:any)=>String(r.tweet_id));
  if (!batch.root_ids.every(id=>ids.includes(id))) throw new Error('Committed delivery does not contain its claimed root IDs.');
  const completeBundle = batch.items.every((item:any)=>item.kind==='thread' ? item.coverage_state==='complete' : item.content_state==='complete');
  const roots = Array.from(new Set([...previous.captured_root_ids,...(completeBundle ? batch.root_ids : [])]));
  const checkpoint = {...previous,captured_root_ids:roots,
    seen_tweet_ids:Array.from(new Set([...previous.seen_tweet_ids,...(completeBundle ? ids : [])])),after_tweet_id:roots.at(-1)||'',
    saved_count:previous.saved_count+(Number(receipt?.saved)||0),
    acknowledged_batch_ids:[...(previous.acknowledged_batch_ids||[]),batch.id],
    last_item_id: roots.at(-1) || previous.last_item_id,
    scroll_y: typeof previous.scroll_y === 'number' ? previous.scroll_y : undefined};
  await chrome.storage.local.set({[key]:checkpoint});
  const collector=activeXCollectors.get(batch.run_id);if(collector)collector.checkpoint=checkpoint;
  // Pattern 1: `saved` means committed. This is the only place a batch becomes
  // committed, so the journal's count comes from the commit itself, never from a
  // counter another surface keeps (OF-040).
  await xRunJournal.append(batch.run_id, 'batch_committed', {
    ids,
    detail: { batch_id: batch.id, saved: Number(receipt?.saved) || 0 },
  });
}
defaultOutbox.onCommitted = recordAcknowledgedXBatch;

// Outbox replay can hit a stale IndexedDB handle ("The database connection is
// closing"). Reset the handle and retry once before propagating, at both the
// recovery and alarm call sites. Non-closing errors propagate unchanged.
async function replayOutboxResilient(api: any): Promise<void> {
  try {
    await defaultOutbox.replayAll(api);
  } catch (error: any) {
    if (/closing/i.test(error?.message || '')) {
      defaultOutbox.resetConnection();
      await defaultOutbox.replayAll(api);
      return;
    }
    throw error;
  }
}

let recoveryInFlight: Promise<void> | undefined;
export function recoverInterruptedXCollectors(api: any = defaultApiClient, resume: typeof collectXRun = collectXRun): Promise<void> {
  if(recoveryInFlight)return recoveryInFlight;
  recoveryInFlight=(async()=>{
    if(typeof chrome==='undefined'||!chrome.storage?.local)return;
    const status=await api.getStatus();if(!status.ok || status.data?.storage_busy)return;
    const runs=(status.data?.active_runs||[]).filter((r:any)=>r.source==='x' &&
      (r.status==='running'||r.status==='paused'));
    for(const candidate of runs){
      if(activeXCollectors.has(candidate.run_id) || resumingXRuns.has(candidate.run_id))continue;
      try{
        const resumingKey=`x_resuming_${candidate.run_id}`;
        const ownership=await chrome.storage.local.get([`x_resume_${candidate.run_id}`,`x_owned_run_${candidate.run_id}`,resumingKey]);
        // Other profiles share Core but not this profile's durable continuation.
        if(!ownership[`x_resume_${candidate.run_id}`]&&!ownership[`x_owned_run_${candidate.run_id}`])continue;
        // A durable final result means the scrape already finished. Starting a
        // new collection here would duplicate it; drainPendingXFinalResults
        // owns terminalizing this run instead.
        const finals = await chrome.storage.local.get([X_PENDING_FINAL_RESULTS_KEY]);
        if((finals[X_PENDING_FINAL_RESULTS_KEY] || []).some((entry:any)=>entry?.run_id===candidate.run_id))continue;
        // Persisted claim with no live in-memory marker = stale (SW restarted
        // mid-resume). Drop it so recovery can restart the collector below.
        if(ownership[resumingKey])await chrome.storage.local.remove([resumingKey]);
        const cancelledKey=`x_focus_cancelled_${candidate.run_id}`;
        if((await chrome.storage.local.get([cancelledKey]))[cancelledKey]){
          const cancelled = await api.cancelRun(candidate.run_id);
          if (cancelled.ok && cancelled.data?.status === 'interrupted' && cancelled.data?.stop_reason === 'user_cancelled') {
            await closeCancelledXTabs(candidate.run_id);
          }
          continue;
        }
        if(candidate.status==='paused' && !candidate.coverage?.collector_pause?.recovery_required)continue;
        // Replay unknown acknowledgements first; their root metadata advances the cursor.
        await replayOutboxResilient(api);
        if((await defaultOutbox.getAll()).some(b=>b.run_id===candidate.run_id))throw new Error('Pending X deliveries must commit or be repaired before continuation.');
        const key=`x_resume_${candidate.run_id}`;
        const checkpoint=(await chrome.storage.local.get([key]))[key];
        // Automatic recovery still requires a verified cursor: never guess one
        // from the journal alone (the journal has no navigation seed). The
        // journal MERGE below only corrects the committed/count facts on top of
        // this storage checkpoint (OF-106/OF-121).
        if(!validXCheckpoint(checkpoint,candidate.run_id))throw new Error('X continuation checkpoint is missing or invalid; the verified prefix was not replayed.');
        const run=await api.getRun(candidate.run_id);if(!run.ok)throw new Error(run.error?.message||'Core could not verify this run.');
        if(run.data?.status==='paused'){
          if(!run.data.coverage?.collector_pause?.recovery_required)continue;
          const response=await api.resumeRun(candidate.run_id,true);if(!response.ok)throw new Error(response.error?.message||'Recovery resume was not acknowledged.');
        }else if(run.data?.status!=='running')continue;
        const merged=await loadResumeWithJournal(candidate.run_id,{...checkpoint,saved_count:Number(run.data.counts?.saved)||0});
        void resume(candidate.run_id,merged.checkpoint!).then(result=>{
          if(!result.ok)return cacheEmergencyError({source:'worker',message:result.error?.message||'X continuation failed.',timestamp:new Date().toISOString()});
        }).catch(error=>cacheEmergencyError({source:'worker',message:error.message,timestamp:new Date().toISOString()}));
      }catch(error:any){
        const paused=await api.pauseRun(candidate.run_id).catch(()=>null);
        await cacheEmergencyError({source:'worker',message:`X continuation requires attention: ${error.message}${paused?.ok?' (run paused)':''}`,timestamp:new Date().toISOString()});
      }
    }
  })().finally(()=>{recoveryInFlight=undefined;});
  return recoveryInFlight;
}


export function withTimeout<T>(promise: Promise<T>, timeoutMs: number, message: string,
  paused: () => boolean = () => false, cancelled: () => boolean = () => false,
  generation?: () => number): Promise<T> {
  return new Promise((resolve, reject) => {
    let previous = Date.now();
    let remaining = timeoutMs;
    let wasPaused = paused();
    let lastGeneration = generation?.() ?? 0;
    const timer = setInterval(() => {
      const now = Date.now();
      // A RESUME_RUN grants a fresh online-time budget. When the generation
      // changes, discard everything the previous (pre-pause) segment charged:
      // its elapsed time must not carry into the resumed segment.
      const currentGeneration = generation?.() ?? 0;
      if (currentGeneration !== lastGeneration) {
        remaining = timeoutMs;
        previous = now;
        lastGeneration = currentGeneration;
      }
      const isPaused = paused();
      if (!wasPaused && !isPaused) remaining -= now - previous;
      previous = now;
      wasPaused = isPaused;
      if (cancelled() || remaining <= 0) {
        clearInterval(timer);
        reject(new Error(cancelled() ? 'X collection stopped while waiting.' : message));
      }
    }, Math.min(200, timeoutMs));
    promise.then(
      value => { clearInterval(timer); resolve(value); },
      error => { clearInterval(timer); reject(error); }
    );
  });
}

function xNetworkPaused(collector: ActiveXCollector): boolean {
  return (typeof navigator !== 'undefined' && navigator.onLine === false) || Boolean(collector.offlineTabs?.size);
}

function xCollectorPaused(collector: ActiveXCollector): boolean {
  return collector.paused === true || xNetworkPaused(collector);
}
async function waitForCollectorResume(collector: ActiveXCollector): Promise<void> {
  while (collector.paused && !collector.cancelRequested) await new Promise(resolve => setTimeout(resolve, 100));
  if (collector.cancelRequested) throw new Error('X collection stopped while paused.');
}
async function setCollectorPaused(runId: string, collector: ActiveXCollector, paused: boolean): Promise<void> {
  collector.paused = paused;
  // Before dispatch, this worker gate owns the pause; no content coordinator exists yet.
  if (collector.sourceStarted === false) return;
  const tabs = [collector.tabId, collector.detailTabId].filter((id): id is number => id != null);
  const replies = await Promise.all(tabs.map(async id => {
    const message = {type:'SET_X_COLLECTION_PAUSED', payload:{run_id:runId, paused}};
    try { return await chrome.tabs.sendMessage(id, message); }
    catch (error:any) {
      if (!String(error?.message).includes('Receiving end does not exist')) throw error;
      // A newly loading owned detail document may precede document-idle injection.
      await chrome.scripting.executeScript({target:{tabId:id},files:['content_x.js']});
      return chrome.tabs.sendMessage(id, message);
    }
  }));
  if (replies.some(reply => reply?.ok !== true || reply?.data?.paused !== paused))
    throw new Error('The live X collector did not acknowledge its pause state.');
}

const X_TARGET_CLOSED_MAX_RECOVERIES = 1;

function isXTabUrl(url?: string): boolean {
  return /^https:\/\/(?:x\.com|twitter\.com)\//.test(url || '');
}

async function waitForTabXUrl(tabId: number, timeoutMs: number, collector?: ActiveXCollector): Promise<void> {
  const current = await chrome.tabs.get(tabId);
  if (isXTabUrl(current?.pendingUrl || current?.url)) return;
  let cleanup = () => {};
  try {
    await withTimeout(new Promise<void>((resolve, reject) => {
      const onUpdated = (updatedId: number, info: any, tab?: any) => {
        if (updatedId === tabId && isXTabUrl(info?.url || tab?.pendingUrl || tab?.url)) resolve();
      };
      const onRemoved = (removedId: number) => {
        if (removedId === tabId) reject(new Error('The temporary X tab closed before navigating to X.'));
      };
      cleanup = () => {
        chrome.tabs.onUpdated.removeListener(onUpdated);
        chrome.tabs.onRemoved.removeListener(onRemoved);
      };
      chrome.tabs.onUpdated.addListener(onUpdated);
      chrome.tabs.onRemoved.addListener(onRemoved);
      chrome.tabs.get(tabId).then((tab: any) => {
        if (isXTabUrl(tab?.pendingUrl || tab?.url)) resolve();
      }).catch(reject);
    }), timeoutMs, 'The temporary X tab did not navigate to X within its online-time budget.',
    () => collector ? xCollectorPaused(collector) : typeof navigator !== 'undefined' && navigator.onLine === false,
    () => collector?.cancelRequested === true);
  } finally { cleanup(); }
}

async function waitForTabComplete(tabId: number, timeoutMs: number, collector?: ActiveXCollector, previousDocumentId?: string): Promise<void> {
  const current = await chrome.tabs.get(tabId);
  if (current.status === 'complete' && !previousDocumentId) return;
  let cleanup = () => {};
  try {
    await withTimeout(new Promise<void>((resolve, reject) => {
      const onUpdated = (updatedId: number, info: any) => {
        if (updatedId === tabId && info.status === 'complete' && !previousDocumentId) resolve();
      };
      const onRemoved = (removedId: number) => {
        if (removedId === tabId) reject(new Error('The temporary X tab closed before loading.'));
      };
      let poll: ReturnType<typeof setInterval> | undefined;
      cleanup = () => {
        if (poll !== undefined) clearInterval(poll);
        chrome.tabs.onUpdated.removeListener(onUpdated);
        chrome.tabs.onRemoved.removeListener(onRemoved);
      };
      chrome.tabs.onUpdated.addListener(onUpdated);
      chrome.tabs.onRemoved.addListener(onRemoved);
      chrome.tabs.get(tabId).then((tab: any) => { if (tab.status === 'complete' && !previousDocumentId) resolve(); }).catch(reject);
      if (collector && [collector.tabId, collector.detailTabId].includes(tabId) &&
          /^https:\/\/(?:x\.com|twitter\.com)\//.test(current.pendingUrl || current.url || '') && chrome.scripting?.executeScript) {
        // Document-idle injection can precede unrelated subresources finishing.
        let reading = false;
        const check = () => {
          if (reading) return;
          reading = true;
          chrome.scripting.executeScript({ target: { tabId }, injectImmediately: true, func: () => document.readyState }).then((frames: {frameId: number; documentId?: string; result?: unknown}[]) => {
            if (frames.some(frame => frame.frameId === 0 && ['interactive', 'complete'].includes(frame.result as string) &&
                (!previousDocumentId || (typeof frame.documentId === 'string' && frame.documentId !== previousDocumentId)))) resolve();
          }).catch(() => {}).finally(() => { reading = false; });
        };
        // A reload can leave the old ready document injectable until commit.
        // Keep the main-document readiness shortcut, but require replacement.
        if (previousDocumentId) poll = setInterval(check, 250);
        check();
      }
    }), timeoutMs, 'The temporary X tab did not finish loading within its online-time budget.',
    () => collector ? xCollectorPaused(collector) : typeof navigator !== 'undefined' && navigator.onLine === false,
    () => collector?.cancelRequested === true);
  } finally { cleanup(); }
}

function persistXNetwork(runId: string, collector: ActiveXCollector, force = false): void {
  if (collector.networkClosed) return;
  const waiting = xNetworkPaused(collector);
  if (!force && !waiting && collector.lastNetworkWaiting === waiting) return;
  collector.lastNetworkWaiting = waiting;
  const previous = collector.networkWrites || Promise.resolve();
  collector.networkWrites = previous.then(async () => {
    if (collector.networkClosed) return;
    const result = await defaultApiClient.reportXNetwork(runId, waiting);
    if (!result.ok && !collector.cancelRequested && !collector.networkClosed) await cacheEmergencyError({ source: 'worker',
      timestamp: new Date().toISOString(), message: `Could not persist network waiting for X run ${runId}: ${result.error?.message || 'no acknowledgment'}` });
  }).catch(() => {});
}

type XCollectionDispatchApi = {
  tabs: { sendMessage: (tabId: number, message: any) => Promise<any> };
  scripting: { executeScript: (details: any) => Promise<any> };
};

export async function sendXCollectionMessageWithRecovery(
  api: XCollectionDispatchApi,
  tabId: number,
  message: any,
  isCancelled: () => boolean = () => false
): Promise<any> {
  let result: any;
  let stage = 'initial_send';
  try {
    result = await api.tabs.sendMessage(tabId, message);
  } catch (error: any) {
    if (typeof error?.message !== 'string' || !error.message.includes('Receiving end does not exist')) {
      const cause = /listener indicated an asynchronous response|message port closed/i.test(error?.message || '') ? ' closed_response_channel' :
        /Extension context invalidated/i.test(error?.message || '') ? ' extension_context_invalidated' :
        /No tab with id|frame .*removed|tab was closed/i.test(error?.message || '') ? ' source_tab_closed' : '';
      throw new Error('X collection dispatch failed at initial_send (X_DISPATCH_INITIAL_SEND_FAILED).' + cause);
    }
    try {
      await api.scripting.executeScript({ target: { tabId }, files: ['content_x.js'] });
    } catch {
      throw new Error('X collection dispatch failed at inject_content_script (X_DISPATCH_INJECTION_FAILED).');
    }
    if (isCancelled()) return { cancelled: true };
    stage = 'retry_send';
    try {
      result = await api.tabs.sendMessage(tabId, message);
    } catch {
      throw new Error('X collection dispatch failed at retry_send (X_DISPATCH_RETRY_SEND_FAILED).');
    }
  }
  if (result?.cancelled === true) return result;
  const failure = typeof result?.error === 'string' ? result.error : result?.error?.message;
  if (typeof result?.ok !== 'boolean' || (result.ok === false && (typeof failure !== 'string' || !failure))) {
    throw new Error(`X collection dispatch failed at ${stage} (X_DISPATCH_RESPONSE_MALFORMED): response_type=${result === null ? 'null' : typeof result}, ok_type=${typeof result?.ok}. No collection result was verified.`);
  }
  return result.ok ? result : {...result, error: failure};
}

type NativeStartRuntime = {
  sendNativeMessage: (hostName: string, message: { action: 'START' }, callback: (response: any) => void) => void;
  lastError?: { message?: string };
};

export async function startBackendThroughNativeHost(
  runtime: NativeStartRuntime | null = typeof chrome !== 'undefined' ? chrome.runtime : null
): Promise<ExtensionResponse<{ message: string }>> {
  if (!runtime || typeof runtime.sendNativeMessage !== 'function') {
    return {
      ok: false,
      error: {
        code: 'NATIVE_MESSAGING_UNAVAILABLE',
        message: 'Native messaging is unavailable. Re-run scripts\\install-startup.ps1 after loading the extension in Brave Profile 5.',
      },
    };
  }

  return new Promise((resolve) => {
    runtime.sendNativeMessage(BACKEND_NATIVE_HOST_NAME, { action: 'START' }, (response: any) => {
      const lastError = runtime.lastError;
      if (lastError) {
        resolve({
          ok: false,
          error: {
            code: 'NATIVE_HOST_CONNECTION_FAILED',
            message: `Could not contact the Tweet Intelligence native host: ${lastError.message || 'unknown browser error'}. Run scripts\\install-startup.ps1 and reload the extension in Brave Profile 5.`,
          },
        });
        return;
      }

      if (response?.ok === true && typeof response.message === 'string') {
        resolve({ ok: true, data: { message: response.message } });
        return;
      }

      resolve({
        ok: false,
        error: {
          code: 'BACKEND_START_FAILED',
          message: typeof response?.message === 'string'
            ? response.message
            : 'The native host returned an invalid response. Check the installation and retry.',
        },
      });
    });
  });
}

/**
 * A content script writes a miss here when the MV3 worker restart killed its
 * reply channel. Startup replay is the only reliable point that both has Core
 * access and knows the worker is back; entries that still fail stay queued for
 * the next contact instead of being silently discarded.
 *
 * D-103/D-104: capture errors use the same durability pattern. Both are the
 * observer's only notification channel, so neither may vanish because a single
 * Core call failed or the worker was replaced between detection and delivery.
 */
export const X_PENDING_CAPTURE_ERRORS_KEY = 'x_pending_capture_errors';

let pendingMissDrainInFlight: Promise<void> | undefined;
let pendingCaptureErrorDrainInFlight: Promise<void> | undefined;
/** One drain per queue at a time; startup and run activation can fire together. */
export function drainPendingXMisses(api: any = defaultApiClient): Promise<void> {
  if (pendingMissDrainInFlight) return pendingMissDrainInFlight;
  pendingMissDrainInFlight = drainPendingXReports(api, X_PENDING_CAPTURE_MISSES_KEY, 'miss')
    .finally(() => { pendingMissDrainInFlight = undefined; });
  return pendingMissDrainInFlight;
}

export function drainPendingXCaptureErrors(api: any = defaultApiClient): Promise<void> {
  if (pendingCaptureErrorDrainInFlight) return pendingCaptureErrorDrainInFlight;
  pendingCaptureErrorDrainInFlight = drainPendingXReports(api, X_PENDING_CAPTURE_ERRORS_KEY, 'capture error')
    .finally(() => { pendingCaptureErrorDrainInFlight = undefined; });
  return pendingCaptureErrorDrainInFlight;
}

async function drainPendingXReports(api: any, key: string, label: string): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.storage?.local) return;
  const stored = await chrome.storage.local.get([key]);
  const queue: any[] = Array.isArray(stored?.[key]) ? stored[key] : [];
  if (!queue.length) return;
  const remaining: any[] = [];
  for (const entry of queue) {
    const payload = entry?.payload;
    if (!payload?.run_id || !payload?.code || typeof payload?.message !== 'string') continue;
    try {
      const result = await api.reportXCaptureError(payload.run_id, {
        code: payload.code, message: payload.message, item_id: payload.item_id,
        url: payload.url, scroll_y: payload.scroll_y,
      });
      if (!result?.ok) throw new Error(result?.error?.message || `Core did not acknowledge the pending ${label}`);
    } catch (error: any) {
      remaining.push(entry);
      await cacheEmergencyError({ source: 'worker',
        message: `X run ${payload.run_id}: stranded ${label} ${payload.code} still not persisted: ${error?.message || String(error)}`,
        timestamp: new Date().toISOString() });
    }
  }
  await chrome.storage.local.set({ [key]: remaining });
}

/** Retain an observer error before giving up on it, capped like the miss queue. */
async function queuePendingXCaptureError(key: string, payload: any): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.storage?.local?.set) return;
  try {
    const stored = await chrome.storage.local.get([key]);
    const existing = stored?.[key];
    const queue = Array.isArray(existing) ? existing.slice(-19) : [];
    queue.push({ payload, recorded_at: new Date().toISOString() });
    await chrome.storage.local.set({ [key]: queue });
  } catch { /* The emergency cache remains the last-resort visible channel. */ }
}

/**
 * A finished scrape whose sendResponse died with an MV3 restart has no live
 * collectXRun left to call finishXRun. Its durable result is replayed here - at
 * startup and on each status poll - so Core reaches a terminal state without
 * depending on an in-memory promise. Entries stay queued until Core accepts the
 * terminal result, so a transient Core failure cannot lose the finalization.
 */
let pendingFinalResultDrainInFlight: Promise<void> | undefined;
export function drainPendingXFinalResults(api: any = defaultApiClient): Promise<void> {
  if (pendingFinalResultDrainInFlight) return pendingFinalResultDrainInFlight;
  pendingFinalResultDrainInFlight = drainPendingXFinalResultsNow(api).finally(() => { pendingFinalResultDrainInFlight = undefined; });
  return pendingFinalResultDrainInFlight;
}

function xFinalizationOutcome(result: any): {status: 'completed' | 'partial' | 'failed'; error?: string; saved: number; failed: number; queued: number} {
  const saved = Math.max(0, Number(result?.totalSaved) || 0);
  const failed = Math.max(0, Number(result?.totalFailed) || 0);
  const queued = Math.max(0, Number(result?.totalQueued) || 0);
  const error = typeof result?.error === 'string' && result.error
    ? result.error
    : 'X collection ended while the extension worker restarted; the run is being finalized from its committed cursor.';
  if (queued > 0 || (failed > 0 && saved > 0)) return {status: 'partial', error, saved, failed, queued};
  if (result?.ok !== true || failed > 0) return {status: 'failed', error, saved, failed, queued};
  return {status: 'completed', saved, failed, queued};
}

async function drainPendingXFinalResultsNow(api: any): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.storage?.local) return;
  const stored = await chrome.storage.local.get([X_PENDING_FINAL_RESULTS_KEY]);
  const queue: any[] = Array.isArray(stored?.[X_PENDING_FINAL_RESULTS_KEY]) ? stored[X_PENDING_FINAL_RESULTS_KEY] : [];
  const remaining: any[] = [];
  for (const entry of queue) {
    const runId = entry?.run_id;
    if (typeof runId !== 'string' || !entry?.result || typeof entry.result.ok !== 'boolean') continue;
    // A live collector (or a claimed resume) will finalize this run itself. Do
    // not race it: both paths finishing the same Core run is at best redundant
    // and at worst finalizes a fresh attempt with a stale result.
    if (activeXCollectors.has(runId) || resumingXRuns.has(runId)) { remaining.push(entry); continue; }
    try {
      const run = await api.getRun(runId);
      if (!run.ok) { remaining.push(entry); continue; }
      const status = run.data?.status;
      if (status !== 'running' && status !== 'paused') continue; // Already terminal.
      if (status === 'paused' && run.data?.coverage?.collector_pause?.reason !== 'progress_stalled') {
        // A user/fixer pause is sticky (D-101/OF-184): never auto-release it.
        remaining.push(entry);
        continue;
      }
      // The scrape may have committed a late batch just as the reply channel died.
      await replayOutboxResilient(api);
      const outcome = xFinalizationOutcome(entry.result);
      const body = { status: outcome.status,
        counts: { saved: outcome.saved, failed: outcome.failed, queued_at_finish: outcome.queued },
        ...(outcome.error ? { error: outcome.error } : {}) };
      let finish = await api.finishXRun(runId, body);
      if (!finish.ok && finish.error?.code === 'RUN_NOT_ACTIVE' && status === 'paused') {
        // Core's finish endpoint only accepts `running`; the D-101 watchdog
        // paused this run AFTER the scrape finished, so releasing that system
        // pause is required to record the terminal result. The durable result
        // proves there is nothing left to collect.
        const released = await api.resumeRun(runId);
        if (released.ok) finish = await api.finishXRun(runId, body);
      }
      if (!finish.ok && finish.error?.code !== 'RUN_ALREADY_FINISHED' && !finish.data?.idempotent) {
        remaining.push(entry);
        await cacheEmergencyError({ source: 'worker', timestamp: new Date().toISOString(),
          message: `X run ${runId}: could not finalize after worker restart: ${finish.error?.message || 'no acknowledgment'}` });
        continue;
      }
      // Core may downgrade `completed` to `partial` when unresolved errors exist
      // (including the D-101 stall error that caused this pause). Trust Core's
      // persisted status so the local pointer never claims a cleaner outcome.
      const persisted = finish.data?.status;
      const terminalStatus = persisted === 'completed' || persisted === 'partial' || persisted === 'failed' ? persisted : outcome.status;
      await xRunJournal.append(runId, 'run_finished', { detail: {
        status: terminalStatus, saved: outcome.saved, failed: outcome.failed,
        queued_at_finish: outcome.queued, recovered_after_worker_restart: true,
      } });
      await updateManualRunStatus('x', runId, terminalStatus, outcome.error);
    } catch (error: any) {
      remaining.push(entry);
      await cacheEmergencyError({ source: 'worker', timestamp: new Date().toISOString(),
        message: `X run ${runId}: durable finalization failed: ${error?.message || String(error)}` });
    }
  }
  await chrome.storage.local.set({ [X_PENDING_FINAL_RESULTS_KEY]: remaining });

  // D-101/OF-184 safety net: if Core watchdog paused an X run as progress_stalled
  // but the content script froze before writing a durable final result, there is
  // nothing to replay. Finalize terminal-partial from Core's committed counts so
  // the run does not sit paused forever; it can be resumed from its cursor.
  if (typeof api?.getStatus === 'function') try {
    const statusRes = await api.getStatus();
    const activeRuns: any[] = Array.isArray(statusRes?.data?.active_runs) ? statusRes.data.active_runs : [];
    const stalledXRuns = activeRuns.filter(r => r?.source === 'x' && r?.status === 'paused' && r?.run_id && !activeXCollectors.has(r.run_id) && !resumingXRuns.has(r.run_id));
    for (const ar of stalledXRuns) {
      const runId = String(ar.run_id);
      if (remaining.some(e => e?.run_id === runId)) continue; // already queued/handled
      let runDetail: any;
      try { runDetail = await api.getRun(runId); } catch { continue; }
      if (!runDetail?.ok) continue;
      const rd = runDetail.data;
      if (rd?.status !== 'paused') continue;
      if (rd?.coverage?.collector_pause?.reason !== 'progress_stalled') continue;
      const counts = rd?.counts || {};
      const saved = Math.max(0, Number(counts.saved) || 0);
      const failed = Math.max(0, Number(counts.failed) || 0);
      const updated = Math.max(0, Number(counts.updated) || 0);
      const body = {
        status: (saved > 0 || updated > 0) ? 'partial' : 'failed',
        counts: { saved, failed, queued_at_finish: 0 },
        error: 'X collector stalled with no durable final result (content script froze before finalization). Finalized from committed cursor; resume to continue.',
      };
      let finish = await api.finishXRun(runId, body);
      if (!finish.ok && finish.error?.code === 'RUN_NOT_ACTIVE') {
        const released = await api.resumeRun(runId);
        if (released.ok) finish = await api.finishXRun(runId, body);
      }
      if (!finish.ok && finish.error?.code !== 'RUN_ALREADY_FINISHED' && !finish.data?.idempotent) {
        await cacheEmergencyError({ source: 'worker', timestamp: new Date().toISOString(),
          message: `X run ${runId}: stalled-no-final-result synthesis failed: ${finish.error?.message || 'no acknowledgment'}` });
        continue;
      }
      const persisted = finish.data?.status;
      const terminalStatus = persisted === 'completed' || persisted === 'partial' || persisted === 'failed' ? persisted : body.status;
      await xRunJournal.append(runId, 'run_finished', { detail: {
        status: terminalStatus, saved, failed, queued_at_finish: 0, recovered_after_stall_no_final_result: true,
      } });
      await updateManualRunStatus('x', runId, terminalStatus, body.error);
    }
  } catch (error: any) {
    await cacheEmergencyError({ source: 'worker', timestamp: new Date().toISOString(),
      message: `X stalled-no-final-result sweep failed: ${error?.message || String(error)}` });
  }
}

/** Clears the durable copy once a live collectXRun has received the same result. */
async function clearPendingXFinalResult(runId: string): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.storage?.local) return;
  const stored = await chrome.storage.local.get([X_PENDING_FINAL_RESULTS_KEY]);
  const queue: any[] = Array.isArray(stored?.[X_PENDING_FINAL_RESULTS_KEY]) ? stored[X_PENDING_FINAL_RESULTS_KEY] : [];
  const remaining = queue.filter(entry => entry?.run_id !== runId);
  if (remaining.length !== queue.length) await chrome.storage.local.set({ [X_PENDING_FINAL_RESULTS_KEY]: remaining });
}

export async function cacheEmergencyError(error: EmergencyErrorPayload): Promise<void> {
  if (typeof chrome !== 'undefined' && chrome.storage?.local) {
    await chrome.storage.local.set({ [EMERGENCY_ERROR_STORAGE_KEY]: error });
  }
}

export async function getCachedEmergencyError(): Promise<EmergencyErrorPayload | null> {
  if (typeof chrome !== 'undefined' && chrome.storage?.local) {
    const res = await chrome.storage.local.get([EMERGENCY_ERROR_STORAGE_KEY]);
    return (res[EMERGENCY_ERROR_STORAGE_KEY] as EmergencyErrorPayload) || null;
  }
  return null;
}

export async function clearCachedEmergencyError(): Promise<void> {
  if (typeof chrome !== 'undefined' && chrome.storage?.local) {
    await chrome.storage.local.remove([EMERGENCY_ERROR_STORAGE_KEY]);
  }
}

// ----------------------------------------------------------------------
// Preflight & 15-Minute Retry Engine
// ----------------------------------------------------------------------

export interface PreflightResult {
  allowed: boolean;
  status:
    | 'eligible'
    | 'retrying'
    | 'max_retries_exceeded'
    | 'halt_wrong_account'
    | 'halt_challenge'
    | 'halt_rate_limit';
  condition?: string;
  checkNumber?: number;
  maxChecks?: number;
  nextRetryInMinutes?: number | null;
  action?: string;
}

export async function runPreflightCheck(
  apiClient: any = defaultApiClient,
  storage: any = typeof chrome !== 'undefined' ? chrome.storage?.local : null,
  startBackend: typeof startBackendThroughNativeHost = startBackendThroughNativeHost
): Promise<PreflightResult> {
  // 1. Read stored states
  let stored: any = {};
  if (storage && typeof storage.get === 'function') {
    try {
      stored = await storage.get([
        'x_challenge_state',
        'x_account_state',
        'last_system_status',
        'preflight_retry_state',
      ]);
    } catch {
      stored = {};
    }
  }

  // 2. Check for challenge required (halt immediately, do not retry)
  if (stored.x_challenge_state && (stored.x_challenge_state.active || stored.x_challenge_state.required)) {
    if (storage && typeof storage.set === 'function') {
      await storage.set({
        preflight_retry_state: {
          count: 0,
          halted: true,
          haltReason: 'halt_challenge',
          lastCheckTime: Date.now(),
        },
      });
    }
    await clearPreflightRetry();
    return {
      allowed: false,
      status: 'halt_challenge',
      condition: 'challenge_required',
      action: 'X challenge or captcha detected. Automatic attempt halted. Please solve challenge in browser.',
    };
  }

  // 3. Check for wrong account (halt immediately, do not retry)
  const isWrongAccount =
    stored.x_account_state?.mismatched ||
    (stored.last_system_status?.accounts && stored.last_system_status.accounts.is_matched === false);
  if (isWrongAccount) {
    if (storage && typeof storage.set === 'function') {
      await storage.set({
        preflight_retry_state: {
          count: 0,
          halted: true,
          haltReason: 'halt_wrong_account',
          lastCheckTime: Date.now(),
        },
      });
    }
    await clearPreflightRetry();
    return {
      allowed: false,
      status: 'halt_wrong_account',
      condition: 'wrong_account',
      action: 'Logged into wrong X account. Automatic attempt halted. Please switch to expected account in browser.',
    };
  }

  // 4. Check network & core availability
  let isOnline = true;
  if (typeof navigator !== 'undefined' && 'onLine' in navigator) {
    isOnline = navigator.onLine;
  }

  let coreAvailable = false;
  if (isOnline) {
    try {
      const health = await apiClient.getHealth();
      coreAvailable = Boolean(health && health.ok);
    } catch {
      coreAvailable = false;
    }
  }

  if (isOnline && !coreAvailable) {
    try {
      // Native launcher permits20s dispatch +120s readiness; never mislabel a cold start.
      const started = await withTimeout(startBackend(), 145_000, 'Native start timed out.');
      if (started.ok) {
        const health = await apiClient.getHealth();
        coreAvailable = Boolean(health && health.ok);
      } else {
        await cacheEmergencyError({source:'worker',message:started.error?.message || 'Automatic Core start failed.',timestamp:new Date().toISOString()});
      }
    } catch { coreAvailable = false; }
  }

  // 5. Handle unavailable condition (network or core): retries every 15 minutes for at most 5 checks
  if (!isOnline || !coreAvailable) {
    const condition = !isOnline ? 'network_unavailable' : 'core_unavailable';
    const currentCount = Number(stored.preflight_retry_state?.count || 0);

    if (currentCount < MAX_PREFLIGHT_RETRIES) {
      const nextCount = currentCount + 1;
      if (storage && typeof storage.set === 'function') {
        await storage.set({
          preflight_retry_state: {
            count: nextCount,
            lastCondition: condition,
            lastCheckTime: Date.now(),
            halted: false,
          },
        });
      }
      await schedulePreflightRetry(PREFLIGHT_RETRY_INTERVAL_MINUTES);
      return {
        allowed: false,
        status: 'retrying',
        checkNumber: nextCount,
        maxChecks: MAX_PREFLIGHT_RETRIES,
        nextRetryInMinutes: PREFLIGHT_RETRY_INTERVAL_MINUTES,
        condition,
        action: `Unavailable condition (${condition}). Retry ${nextCount} of ${MAX_PREFLIGHT_RETRIES} scheduled in ${PREFLIGHT_RETRY_INTERVAL_MINUTES}m.`,
      };
    } else {
      // Exceeded 5 checks
      if (storage && typeof storage.set === 'function') {
        await storage.set({
          preflight_retry_state: {
            count: currentCount,
            halted: true,
            haltReason: 'max_retries_exceeded',
            lastCheckTime: Date.now(),
          },
        });
      }
      await clearPreflightRetry();
      const errorPayload: EmergencyErrorPayload = {
        message: `Automatic X preflight failed: ${condition} persisted after ${MAX_PREFLIGHT_RETRIES} checks.`,
        source: 'worker',
        timestamp: new Date().toISOString(),
      };
      if (storage && typeof storage.set === 'function') {
        await storage.set({ [EMERGENCY_ERROR_STORAGE_KEY]: errorPayload });
      } else {
        await cacheEmergencyError(errorPayload);
      }
      return {
        allowed: false,
        status: 'max_retries_exceeded',
        checkNumber: currentCount,
        maxChecks: MAX_PREFLIGHT_RETRIES,
        nextRetryInMinutes: null,
        condition,
        action: `Automatic attempt halted after ${MAX_PREFLIGHT_RETRIES} checks spaced ${PREFLIGHT_RETRY_INTERVAL_MINUTES}m. Manual retry required.`,
      };
    }
  }

  // 6. Preflight passed: reset retry state and clear retry alarm
  if (storage && typeof storage.set === 'function') {
    await storage.set({
      preflight_retry_state: {
        count: 0,
        halted: false,
        lastCheckTime: Date.now(),
      },
    });
  }
  await clearPreflightRetry();
  return {
    allowed: true,
    status: 'eligible',
    action: 'Preflight passed. Eligible to run.',
  };
}

// ----------------------------------------------------------------------
// Global Error & Lifecycle Listeners
// ----------------------------------------------------------------------

if (typeof self !== 'undefined' && 'addEventListener' in self) {
  self.addEventListener('unhandledrejection', (event: any) => {
    const errorPayload: EmergencyErrorPayload = {
      message: event.reason?.message || String(event.reason),
      stack: event.reason?.stack,
      source: 'worker',
      timestamp: new Date().toISOString(),
    };
    cacheEmergencyError(errorPayload).catch(() => {});
  });

  self.addEventListener('error', (event: any) => {
    const errorPayload: EmergencyErrorPayload = {
      message: event.message || 'Unknown service worker error',
      stack: event.error?.stack,
      source: 'worker',
      timestamp: new Date().toISOString(),
    };
    cacheEmergencyError(errorPayload).catch(() => {});
  });
}

// Extension installation & lifecycle
if (typeof chrome !== 'undefined' && chrome.runtime?.onInstalled) {
  chrome.runtime.onInstalled.addListener(async (details: any) => {
    try {
      await setupAlarms();
      if (details?.reason === 'install') {
        await chrome.tabs.create({ url: chrome.runtime.getURL('app.html?setup=1#/settings') });
      }
      // D-121: Reconcile watchlist immediately on install/reload as well as onStartup + 6h alarm.
      void runSilentWatchlistSync();
    } catch (err: any) {
      await cacheEmergencyError({
        message: `Failed to setup alarms: ${err?.message}`,
        stack: err?.stack,
        source: 'worker',
        timestamp: new Date().toISOString(),
      });
    }
  });
}

const STARTUP_WATCHLIST_SYNC_DELAY_MS = 15_000;
let watchlistSyncInFlight: Promise<void> | undefined;

// D-121: Silent single-flight account-level X watchlist sync (zero tabs, zero notifications).
// Verifies expectedAccount when configured, persists last sync diagnostics to chrome.storage.local,
// and surfaces WATCHLIST_SYNC_DEGRADED in emergency diagnostics instead of swallowing errors.
export function runSilentWatchlistSync(): Promise<void> {
  if (watchlistSyncInFlight) return watchlistSyncInFlight;
  watchlistSyncInFlight = (async () => {
    // P1-6 (fail-closed): never run authoritative watchlist sync without first reading Core settings.
    const recordSettingsUnavailable = async (detail: string) => {
      const timestamp = new Date().toISOString();
      const degradedRecord = {
        ok: false,
        aborted: true,
        reason: 'settings_unavailable',
        diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        handlesCount: 0,
        timestamp,
      };
      try {
        if (typeof chrome !== 'undefined' && chrome.storage?.local?.set) {
          await chrome.storage.local.set({ [WATCHLIST_SYNC_STATUS_KEY]: degradedRecord });
        }
      } catch {
        // Best-effort diagnostics storage
      }
      await cacheEmergencyError({
        message: `${WATCHLIST_SYNC_DEGRADED}: Watchlist sync aborted — settings_unavailable (${detail})`,
        source: 'worker',
        timestamp,
      });
    };

    let expectedAccount: string | undefined;
    try {
      const settings = await defaultApiClient.getSettings();
      if (!settings?.ok || !settings?.data) {
        await recordSettingsUnavailable(settings?.error?.message || 'Core settings unavailable');
        return;
      }
      const rawExpected =
        (settings.data as any)?.accounts?.expected_x_handle ??
        (settings.data as any)?.x?.expected_account;
      if (typeof rawExpected === 'string' && rawExpected.trim()) {
        expectedAccount = rawExpected.trim();
      }
    } catch (err: any) {
      await recordSettingsUnavailable(err?.message || String(err || 'Core settings unavailable'));
      return;
    }

    const result = await syncAccountWatchlist(
      {},
      expectedAccount ? { expectedAccount } : {},
    );
    const timestamp = result.timestamp || new Date().toISOString();
    const statusRecord = {
      ok: result.ok,
      aborted: result.aborted,
      reason: result.reason,
      diagnosticCode: result.diagnosticCode,
      httpStatus: result.httpStatus,
      shrinkGuarded: Boolean(result.shrinkGuarded),
      droppedPrevented: result.droppedPrevented,
      handlesCount: result.handles.length,
      totalFollowing: result.totalFollowing,
      pagesFetched: result.pagesFetched,
      completePagination: result.completePagination,
      timestamp,
    };
    try {
      if (typeof chrome !== 'undefined' && chrome.storage?.local?.set) {
        await chrome.storage.local.set({ [WATCHLIST_SYNC_STATUS_KEY]: statusRecord });
      }
    } catch {
      // Best-effort diagnostics storage
    }
    if (!result.ok || result.aborted || result.shrinkGuarded || result.diagnosticCode === WATCHLIST_SYNC_DEGRADED) {
      const detail = result.shrinkGuarded
        ? `shrink_guarded (prevented dropping ${result.droppedPrevented ?? 'multiple'} handles)`
        : `${result.reason || 'unknown'}${result.httpStatus ? ` (HTTP ${result.httpStatus})` : ''}`;
      await cacheEmergencyError({
        message: `${WATCHLIST_SYNC_DEGRADED}: Watchlist sync degraded — ${detail}`,
        source: 'worker',
        timestamp,
      });
    }
  })()
    .catch(async (err: any) => {
      const timestamp = new Date().toISOString();
      const message = err?.message || String(err || 'unknown error');
      try {
        if (typeof chrome !== 'undefined' && chrome.storage?.local?.set) {
          await chrome.storage.local.set({
            [WATCHLIST_SYNC_STATUS_KEY]: {
              ok: false,
              aborted: true,
              reason: 'exception',
              diagnosticCode: WATCHLIST_SYNC_DEGRADED,
              error: message,
              timestamp,
            },
          });
        }
      } catch {
        // Best-effort diagnostics storage
      }
      await cacheEmergencyError({
        message: `${WATCHLIST_SYNC_DEGRADED}: Watchlist sync threw — ${message}`,
        stack: err?.stack,
        source: 'worker',
        timestamp,
      });
    })
    .finally(() => {
      watchlistSyncInFlight = undefined;
    });
  return watchlistSyncInFlight;
}

if (typeof chrome !== 'undefined' && chrome.runtime?.onStartup) {
  chrome.runtime.onStartup.addListener(async () => {
    try {
      const existing = typeof chrome.alarms?.getAll === 'function'
        ? await chrome.alarms.getAll()
        : [];
      const names = new Set((existing || []).map((a: any) => a?.name));
      if (
        !names.has(ALARM_OUTBOX_REPLAY) ||
        !names.has(ALARM_SCHEDULE_CHECK) ||
        !names.has(ALARM_STATUS_POLL) ||
        !names.has(ALARM_WATCHLIST_SYNC)
      ) {
        await setupAlarms();
      }
    } catch (err: any) {
      await cacheEmergencyError({
        message: `Failed to verify alarms on startup: ${err?.message}`,
        stack: err?.stack,
        source: 'worker',
        timestamp: new Date().toISOString(),
      });
    }
    // D-121: Reconcile phone/other-browser X bell changes silently 15s after startup.
    setTimeout(() => {
      void runSilentWatchlistSync();
    }, STARTUP_WATCHLIST_SYNC_DELAY_MS);
  });
}

export async function runScheduledXCheck(): Promise<void> {
  const preflight = await runPreflightCheck(
    defaultApiClient,
    typeof chrome !== 'undefined' ? chrome.storage?.local : undefined
  );
  if (!preflight.allowed) return;
  const scheduledRun = await defaultApiClient.startRun('x', 'scheduled');
  if (scheduledRun.ok && scheduledRun.data?.run_id) {
    const collection = await collectXRun(
      scheduledRun.data.run_id,
      undefined,
      (scheduledRun.data as any).coalesced === true,
      'scheduled',
    );
    if (!collection.ok) {
      await cacheEmergencyError({
        message: collection.error?.message || 'The scheduled X run did not finish successfully.',
        source: 'worker',
        timestamp: new Date().toISOString(),
      });
    }
  } else if (
    scheduledRun.error?.code !== 'SCHEDULE_NOT_DUE' &&
    scheduledRun.error?.code !== 'SCHEDULE_DATE_ALREADY_CONSUMED' &&
    scheduledRun.error?.code !== 'SCHEDULED_X_ACTIVE_RUN'
  ) {
    await cacheEmergencyError({
      message: scheduledRun.error?.message || 'Could not start the scheduled X run.',
      source: 'worker',
      timestamp: new Date().toISOString(),
    });
  }
}

const IDLE_STATUS_POLL_MS = 15 * 60 * 1000;

async function hasOpenExtensionUi(): Promise<boolean> {
  if (typeof chrome === 'undefined') return false;
  try {
    if (typeof (chrome.runtime as any)?.getContexts === 'function') {
      const contexts = await (chrome.runtime as any).getContexts({ contextTypes: ['TAB', 'POPUP'] });
      if (Array.isArray(contexts) && contexts.length > 0) return true;
    }
  } catch { /* ignore unsupported getContexts */ }
  try {
    if (typeof chrome.tabs?.query === 'function' && typeof chrome.runtime?.getURL === 'function') {
      const tabs = await chrome.tabs.query({ url: `${chrome.runtime.getURL('')}*` });
      if (Array.isArray(tabs) && tabs.length > 0) return true;
    }
  } catch { /* ignore */ }
  return false;
}

export async function shouldPollStatusOnAlarm(nowMs: number = Date.now()): Promise<boolean> {
  if (activeXCollectors.size > 0 || resumingXRuns.size > 0) return true;
  if ((await defaultOutbox.count()) > 0) return true;
  if (await hasOpenExtensionUi()) return true;
  if (typeof chrome !== 'undefined' && chrome.storage?.local) {
    const stored = await chrome.storage.local.get([
      X_PENDING_FINAL_RESULTS_KEY,
      X_PENDING_CAPTURE_ERRORS_KEY,
      'last_system_status',
      'last_status_time',
    ]);
    const pendingFinal = stored?.[X_PENDING_FINAL_RESULTS_KEY];
    if (Array.isArray(pendingFinal) && pendingFinal.length > 0) return true;
    const pendingErrs = stored?.[X_PENDING_CAPTURE_ERRORS_KEY];
    if (Array.isArray(pendingErrs) && pendingErrs.length > 0) return true;
    const activeRuns = stored?.last_system_status?.active_runs;
    if (Array.isArray(activeRuns) && activeRuns.length > 0) return true;
    const lastTime = Number(stored?.last_status_time || 0);
    if (!Number.isFinite(lastTime) || lastTime <= 0 || nowMs - lastTime >= IDLE_STATUS_POLL_MS) {
      return true;
    }
    return false;
  }
  return true;
}

// Alarm dispatch (single-flight per alarm lane to prevent MV3 overlapping wake races)
const inFlightAlarms = new Set<string>();
if (typeof chrome !== 'undefined' && chrome.alarms?.onAlarm) {
  chrome.alarms.onAlarm.addListener(async (alarm: any) => {
    const lane = alarm?.name === ALARM_PREFLIGHT_RETRY ? ALARM_SCHEDULE_CHECK : String(alarm?.name || '');
    if (!lane || inFlightAlarms.has(lane)) return;
    inFlightAlarms.add(lane);
    try {
      if (alarm.name === ALARM_OUTBOX_REPLAY) {
        const outboxCount = await defaultOutbox.count();
        if (outboxCount > 0) {
          const health = await defaultApiClient.getHealth();
          if (health.ok) {
            await replayOutboxResilient(defaultApiClient);
          }
        }
      } else if (alarm.name === ALARM_SCHEDULE_CHECK || alarm.name === ALARM_PREFLIGHT_RETRY) {
        // Daily schedule check & preflight retry
        await runScheduledXCheck();
      } else if (alarm.name === ALARM_STATUS_POLL) {
        if (!(await shouldPollStatusOnAlarm())) {
          return;
        }
        // Finalize any scrape whose reply died with a worker restart before
        // considering recovery/re-collection of still-running runs.
        await drainPendingXFinalResults();
        await drainPendingXCaptureErrors();
        await recoverInterruptedXCollectors();
        // Background cache update
        const status = await defaultApiClient.getStatus();
        if (status.ok && chrome.storage?.local) {
          await chrome.storage.local.set({
            last_system_status: status.data,
            last_status_time: Date.now(),
          });
        }
      } else if (alarm.name === ALARM_WATCHLIST_SYNC) {
        await runSilentWatchlistSync();
      }
    } catch (err: any) {
      await cacheEmergencyError({
        message: `Alarm handler error (${alarm.name}): ${err?.message}`,
        stack: err?.stack,
        source: 'worker',
        timestamp: new Date().toISOString(),
      });
    } finally {
      inFlightAlarms.delete(lane);
    }
  });
}

// Message listener
if (typeof chrome !== 'undefined' && chrome.runtime?.onMessage) {
  chrome.runtime.onMessage.addListener(
    (message: ExtensionMessage<any>, _sender: any, sendResponse: (res: ExtensionResponse<any>) => void) => {
      handleMessage(message, _sender || {})
        .then((res) => sendResponse(res))
        .catch((err) => {
          sendResponse({
            ok: false,
            error: {
              code: 'WORKER_ERROR',
              message: err?.message || 'Error processing message in service worker',
            },
          });
        });
      return true; // Keep channel open for async reply
    }
  );
}

async function collectXRun(
  runId: string,
  resume?: XResumeCheckpoint,
  coalesced: boolean = false,
  trigger: 'manual' | 'scheduled' = 'manual',
): Promise<ExtensionResponse<any>> {
  if (activeXCollectors.has(runId)) {
    const paused = activeXCollectors.get(runId)?.paused === true;
    // OF-184: a coalesced self-paused run must say so explicitly, otherwise
    // every later Run now is silently swallowed with zero capture and the user
    // is never told that only Resume can continue it (never auto-resume: D-101
    // pause stickiness).
    return { ok: true, data: { run_id: runId, status: paused ? 'paused' : 'running', coalesced: true, needs_explicit_resume: paused } };
  }
  let browserSessionId: string | undefined;
  let saved = 0;
  let failed = 0;
  let queued = 0;
  const timelineCounts: Record<string, number> = {};
  const collector: ActiveXCollector = { cancelRequested: false, sourceStarted:Boolean(resume?.tab_id), checkpoint:resume, requestedRootIds:new Set(resume?.captured_root_ids || []) };
  activeXCollectors.set(runId, collector);
  // The worker is live again: report any miss a dead worker stranded in storage.
  void drainPendingXMisses().catch(error => cacheEmergencyError({ source: 'worker',
    message: `X run ${runId}: pending miss drain failed: ${error?.message || String(error)}`,
    timestamp: new Date().toISOString() }));
  void drainPendingXCaptureErrors().catch(error => cacheEmergencyError({ source: 'worker',
    message: `X run ${runId}: pending capture-error drain failed: ${error?.message || String(error)}`,
    timestamp: new Date().toISOString() }));
  // The collector is now live; the resume claim is no longer needed. Recovery
  // will skip via activeXCollectors.has() from here on.
  if (resumingXRuns.delete(runId)) {
    void chrome.storage.local.remove([`x_resuming_${runId}`]);
  }
  await xRunJournal.append(runId, 'run_started', {
    detail: { resumed: Boolean(resume), continued_from_run_id: resume?.continued_from_run_id },
  });
  // Every terminal path already reports through updateManualRunStatus; this keeps
  // the journal's terminal event in step with it instead of adding a second list
  // of exit points that can drift.
  let terminalStatus: string | undefined;
  const markTerminal = async (status: string, error?: string): Promise<void> => {
    terminalStatus = status;
    await updateManualRunStatus('x', runId, status, error);
  };
  collector.networkHeartbeat = setInterval(() => {
    if (!collector.paused) persistXNetwork(runId, collector, xNetworkPaused(collector));
  }, 15_000);
  try {
    await recordXActivity(runId, resume ? 'Restoring saved checkpoint' : 'Checking account and saved checkpoints');
    if (!resume) {
      const key=`x_resume_${runId}`;
      const previous=(await chrome.storage.local.get([key]))[key];
      if (coalesced && !previous) {
        const row=await defaultApiClient.getRun(runId);
        if(!row.ok)return row;
        return {ok:true,data:{run_id:runId,status:row.data?.status,coalesced:true,collector_local:false,needs_explicit_resume:row.data?.status==='paused'}};
      }
      if (validXCheckpoint(previous,runId)) {
        const row=await defaultApiClient.getRun(runId);
        if(!row.ok)throw new Error(row.error?.message||'Could not verify the existing X run.');
        if(row.data?.status==='paused')return {ok:true,data:{run_id:runId,status:'paused',coalesced:true,needs_explicit_resume:true}};
        if(row.data?.status!=='running')throw new Error('A terminal X run cannot be restarted from its beginning.');
        const merged=await loadResumeWithJournal(runId,{...previous,saved_count:Number(row.data.counts?.saved)||0});
        resume=merged.checkpoint!;
        collector.sourceStarted=resume.tab_id!=null;
        collector.checkpoint=resume;collector.requestedRootIds=new Set(resume.captured_root_ids);
      }
    }
    if (typeof chrome !== 'undefined' && chrome.storage?.local) {
      await chrome.storage.local.set({[`x_owned_run_${runId}`]:true});
    }
    browserSessionId = await xBrowserSessionId();
    if (browserSessionId && resume && resume.browser_session_id !== browserSessionId) {
      const tab = resume.tab_id != null ? await chrome.tabs?.get?.(resume.tab_id).catch(()=>null) : null;
      const markers = tab?.windowId === resume.window_id && /^https:\/\/(?:x\.com|twitter\.com)\//.test(tab?.url || '') && chrome.scripting?.executeScript
        ? await chrome.scripting.executeScript({target:{tabId:tab.id!},func:()=>document.documentElement.getAttribute('data-ti-x-run-id')}).catch(()=>[]) : [];
      // An extension reload clears storage.session but leaves its owned document alive.
      if (!markers.some((frame:{frameId:number;result?:unknown})=>frame.frameId===0&&frame.result===runId)) {
        resume={...resume,tab_id:undefined,window_id:undefined,detail_tab_id:undefined};
      }
    }


    const rateLimitState = typeof chrome !== 'undefined' && chrome.storage?.local
      ? await chrome.storage.local.get(['xRateLimitedUntil'])
      : {};
    if (Number(rateLimitState.xRateLimitedUntil) > Date.now()) {
      throw new Error('X rate-limit cooldown is active until ' +
        new Date(Number(rateLimitState.xRateLimitedUntil)).toLocaleString() + '; no X page was opened.');
    }

    // D-072a: seed the full captured id set so already-captured cards are cheap
    // skips that do not consume the genuinely-new budget. Fall back to the
    // recent checkpoint window only if the full set cannot be read.
    const captured = await defaultApiClient.getXCapturedIds();
    let knownCheckpointIds: string[] = [];
    if (captured.ok && Array.isArray(captured.data?.ids)) {
      knownCheckpointIds = captured.data!.ids.filter(id => !resume?.retry_item_ids?.includes(id));
    } else {
      const checkpoints = await defaultApiClient.getXCheckpoints();
      if (!checkpoints.ok || !checkpoints.data) {
        throw new Error(captured.error?.message || checkpoints.error?.message || 'Could not read saved X checkpoints; collection was not started.');
      }
      knownCheckpointIds = checkpoints.data.checkpoints.filter(id => !resume?.retry_item_ids?.includes(id));
    }

    let maxPostsPerRun = 200;
    let buildMode = true;
    let buildTargetItems = 3000;
    const settings = await defaultApiClient.getSettings();
    if (!settings.ok || !settings.data) {
      throw new Error('Could not read the configured X account; collection was not started.');
    }
    const expectedAccount = (settings.data as any).accounts?.expected_x_handle ?? (settings.data as any).x?.expected_account;
    if (typeof expectedAccount !== 'string' || !/^@?[A-Za-z0-9_]{1,15}$/.test(expectedAccount.trim())) {
      throw new Error('The configured X account is invalid; correct it in Settings before collecting.');
    }
    collector.expectedAccount = expectedAccount.trim();
    if (settings.ok && settings.data) {
      const value = (settings.data as any).x?.max_posts_per_run ?? (settings.data as any).max_posts_per_run;
      if (value != null && Number.isFinite(Number(value)) && Number(value) > 0) {
        maxPostsPerRun = Number(value);
      }
      const bm = (settings.data as any).x?.build_mode;
      if (typeof bm === 'boolean') buildMode = bm;
      const bt = (settings.data as any).x?.build_target_items;
      if (Number.isFinite(bt)) buildTargetItems = Math.min(10000, Math.max(1, Math.floor(bt)));
    }
    if (buildMode) {
      // D-097: during project build, deep-scroll past items toward target; do not cap at normal run budget.
      maxPostsPerRun = Math.max(maxPostsPerRun, buildTargetItems);
    }

    // Tier 2 zero-DOM API collector (Wave 3B): when identity is positively
    // verified (twid uid <-> device_follow self), collect without opening any
    // tab or attaching the debugger. Any doubt returns undefined and the
    // existing Dual-DOM path below runs untouched.
    let apiResult: any;
    try {
      if (!collector.checkpoint) {
        collector.checkpoint = {...EMPTY_RESUME(runId), browser_session_id: browserSessionId};
      }
      if (typeof chrome !== 'undefined' && chrome.storage?.local) {
        await chrome.storage.local.set({[`x_resume_${runId}`]: collector.checkpoint});
      }
      apiResult = await collectXViaDeviceFollow(
        {
          runId,
          expectedAccount: collector.expectedAccount as string,
          knownCheckpointIds,
          retryItemIds: resume?.retry_item_ids,
          maxPostsPerRun,
        },
        {
          chromeApi: typeof chrome !== 'undefined' ? chrome : undefined,
          dispatchBatch: async (records: any[], rootIds: string[]) => {
            const res = await handleMessage({ type: 'X_BATCH', payload: { run_id: runId, records, root_ids: rootIds } } as any);
            if (res.ok) return { ok: true, saved: Number((res.data as any)?.saved) || records.length };
            if ((res.data as any)?.queued) return { ok: false, queued: true };
            return { ok: false, rejected: true };
          },
          isCancelled: () => collector.cancelRequested,
          waitWhilePaused: () => waitForCollectorResume(collector),
          onDetectedAccount: (screenName) => {
            void defaultApiClient.putSettings({ x: { detected_account: '@' + screenName } } as any).catch(() => {});
          },
          onWatchlistHandles: (handles, mode = 'merge') => {
            void defaultApiClient.postXWatchlist(handles, { mode }).catch(() => {});
          },
        },
      );
    } catch {
      apiResult = undefined;
    }
    let result: any;
    if (apiResult) {
      result = apiResult;
    } else {
      if (typeof chrome === 'undefined' || !chrome.tabs) {
        throw new Error('Browser tab access is unavailable; X collection was not dispatched.');
      }
      let isScheduledRun = trigger === 'scheduled';
      let targetClosedRecoveryAttempts = 0;
      while (true) {
        let attemptAborted = false;
        try {
          collector.focus = new XBackgroundFocus(chrome, (message) => {
            if (message.includes('detach_reason=canceled_by_user')) void chrome.storage.local.set({[`x_focus_cancelled_${runId}`]:true});
            if (collector.tabId != null) void chrome.tabs.sendMessage(collector.tabId, { type: 'STOP_X_COLLECTION', payload: { run_id: runId } }).catch(() => {});
            if (collector.detailTabId != null) void chrome.tabs.remove(collector.detailTabId).catch(() => {});
          });

          // Keep collection rendering independent of the user's minimized window and working tabs.
          await waitForCollectorResume(collector);
          let restoredTab;
          if (resume?.tab_id != null) {
            try { restoredTab = await chrome.tabs.get(resume.tab_id); }
            catch (error: any) {
              // Browser restarts replace tab IDs; the committed cursor remains valid.
              if (!/^No tab with id:/.test(error?.message || '')) throw error;
            }
          }
          if (restoredTab && (restoredTab.windowId !== resume?.window_id || !isXTabUrl(restoredTab.url))) {
            throw new Error('Resume tab does not belong to the selected X collection window.');
          }
          collector.sourceStarted = Boolean(restoredTab);
          let collectionWindow: { id: number; tabs?: Array<{ id?: number; windowId?: number; url?: string; pendingUrl?: string }> } | null = restoredTab ? {id:restoredTab.windowId} : null;
          let lastFocusedError: Error | undefined;
          if (!collectionWindow) {
            try {
              collectionWindow = await chrome.windows.getLastFocused({windowTypes:['normal']});
            } catch (error: any) {
              // No normal window (e.g. the laptop lid closed when the scheduled run fired).
              lastFocusedError = error;
            }
          }
          if (!collectionWindow) {
            // Scheduled runs open their own window; manual runs keep the loud failure as before.
            if (!isScheduledRun) {
              isScheduledRun = await defaultApiClient.getRun(runId)
                .then((run) => Boolean(run.ok && run.data?.trigger === 'scheduled'))
                .catch(() => false);
            }
            if (isScheduledRun) {
              collectionWindow = await chrome.windows.create({type:'normal', focused:true, url:'https://x.com/notifications'});
            } else if (lastFocusedError) {
              throw lastFocusedError;
            }
          }
          collector.windowId = collectionWindow?.id;
          if (collector.windowId == null) throw new Error('No existing browser window is available for X collection.');
          await recordXActivity(runId, 'Opening notifications');
          // A just-created scheduled window already owns its target tab; reuse it.
          const createdTab = collectionWindow?.tabs?.[0];
          const targetTab = restoredTab || createdTab || await chrome.tabs.create({url:'https://x.com/notifications',windowId:collector.windowId,active:false});
          if (targetTab?.id == null || collector.windowId == null) throw new Error('Could not open the X collection window.');
          const tabId = targetTab.id;
          collector.tabId = tabId;
          if (!resume) {
            collector.checkpoint={run_id:runId,captured_root_ids:[],seen_tweet_ids:[],after_tweet_id:'',saved_count:0,window_id:collector.windowId,tab_id:tabId,browser_session_id:browserSessionId};
            await chrome.storage.local.set({[`x_resume_${runId}`]:collector.checkpoint});
          } else {
            collector.checkpoint={...resume,browser_session_id:browserSessionId,window_id:collector.windowId,tab_id:tabId,detail_tab_id:undefined};
            await chrome.storage.local.set({[`x_resume_${runId}`]:collector.checkpoint});
          }
          if (resume && restoredTab) {
            // The retained coordinator must not observe focus loss during owner replacement.
            try {
              const stopped = await withTimeout<ExtensionResponse<any>>(chrome.tabs.sendMessage(tabId, {type:'STOP_X_COLLECTION',payload:{run_id:runId}}), 2000, 'Previous X collector did not acknowledge recovery handoff.');
              if (!stopped?.ok) throw new Error('Previous X collector rejected recovery handoff.');
            } catch(error:any) {
              if (!/Receiving end does not exist/.test(error?.message || '')) throw error;
            }
            collector.sourceStarted = false;
            // Only this extension can detach its previous session. Other debuggers remain untouched.
            try { await chrome.debugger.detach({tabId}); }
            catch(error:any) { if(!/not attached|No tab with id/i.test(error?.message||''))throw error; }
            if(resume.detail_tab_id!=null && resume.detail_tab_id!==tabId){
              const detail=await chrome.tabs.get(resume.detail_tab_id).catch(()=>null);
              if(detail?.windowId===collector.windowId && isXTabUrl(detail.url))await chrome.tabs.remove(detail.id);
            }
          }
          if (collector.cancelRequested) {
            await markTerminal('interrupted');
            return { ok: true, data: { run_id: runId, status: 'interrupted', cancelled: true, ...xStopReport(collector) } };
          }
          // Wave 76 (P1-1): navigate non-X tabs (e.g. chrome://newtab in a freshly created scheduled window)
          // to X and await X URL readiness BEFORE calling focus.enable(tabId), which rejects non-X tabs.
          const targetUrl = targetTab.pendingUrl || targetTab.url || '';
          if (resume && restoredTab && /\/notifications(?:[/?#]|$)/.test(targetUrl)) await chrome.tabs.reload(tabId);
          if (resume || !isXTabUrl(targetUrl) || !/\/(?:notifications|i\/timeline)(?:[/?#]|$)/.test(targetUrl)) {
            await chrome.tabs.update(tabId, { url: 'https://x.com/notifications' });
          }
          await waitForTabXUrl(tabId, 30_000, collector);
          if (collector.cancelRequested) {
            await markTerminal('interrupted');
            return { ok: true, data: { run_id: runId, status: 'interrupted', cancelled: true, ...xStopReport(collector) } };
          }
          await collector.focus.enable(tabId);
          // Main collector tab budget raised 60s -> 180s (recurring main-tab load failures, journal 2026-11-21);
          // matches the detail-tab budget (X_DETAIL_TAB_LOAD_TIMEOUT_MS = 180_000).
          await Promise.race([waitForTabComplete(tabId, 180_000, collector), collector.focus.failure]);

          if (collector.cancelRequested) {
            await markTerminal('interrupted');
            return { ok: true, data: { run_id: runId, status: 'interrupted', cancelled: true, ...xStopReport(collector) } };
          }

          await waitForCollectorResume(collector);
          await recordXActivity(runId, 'Reading followed posts');
          const message = {
            type: 'START_X_COLLECTION',
            payload: { run_id: runId, knownCheckpointIds, max_posts_per_run: maxPostsPerRun, build_mode: buildMode, expected_account: collector.expectedAccount, ...(resume ? {resume:{seenTweetIds:resume.seen_tweet_ids,afterTweetId:resume.after_tweet_id,capturedCount:resume.captured_root_ids.length,savedCount:resume.saved_count,scrollY:resume.scroll_y,lastItemId:resume.last_item_id}} : {}) },
          };
          if (resume && chrome.scripting?.executeScript) {
            try { await chrome.scripting.executeScript({target:{tabId},files:['content_x.js']}); }
            catch {
              await new Promise((r) => setTimeout(r, 500));
              try { await chrome.scripting.executeScript({target:{tabId},files:['content_x.js']}); }
              catch { throw new Error('X collection dispatch failed at inject_content_script (X_DISPATCH_INJECTION_FAILED).'); }
            }
          }
          await waitForCollectorResume(collector);
          collector.sourceStarted = true;
          result = await Promise.race([
            collector.focus.failure,
            withTimeout(sendXCollectionMessageWithRecovery(chrome, tabId, message, () => collector.cancelRequested || attemptAborted),
              30 * 60_000, 'X content script did not return a result within 30 online minutes.',
              () => xCollectorPaused(collector), () => collector.cancelRequested || attemptAborted,
              () => collector.onlineBudgetGeneration ?? 0),
          ]);
          break;
        } catch (domError: any) {
          attemptAborted = true;
          // Wave 76 (P1-2): bounded (max 1) automatic recovery when Chrome closes a scheduled X tab
          // (detach_reason=target_closed), while strictly respecting canceled_by_user and D-021 pauses.
          const errMsg = String(domError?.message || '');
          const isTargetClosed = /detach_reason=target_closed\b/.test(errMsg) && !errMsg.includes('detach_reason=canceled_by_user');
          if (isTargetClosed && targetClosedRecoveryAttempts < X_TARGET_CLOSED_MAX_RECOVERIES && !collector.cancelRequested && !collector.paused) {
            if (!isScheduledRun) {
              isScheduledRun = await defaultApiClient.getRun(runId)
                .then((run) => Boolean(run.ok && run.data?.trigger === 'scheduled'))
                .catch(() => false);
            }
            const focusStored = await chrome.storage.local.get([`x_focus_cancelled_${runId}`]).catch(() => ({} as Record<string, unknown>));
            const focusCancelled = Boolean(focusStored?.[`x_focus_cancelled_${runId}`]);
            if (isScheduledRun && !focusCancelled && !collector.cancelRequested && !collector.paused) {
              targetClosedRecoveryAttempts += 1;
              await collector.focus?.dispose();
              collector.focus = undefined;
              if (collector.detailTabId != null) {
                try { await chrome.tabs.remove(collector.detailTabId); } catch { /* Already closed. */ }
                collector.detailTabId = undefined;
              }
              collector.tabId = undefined;
              collector.sourceStarted = false;
              if (collector.checkpoint) {
                resume = { ...collector.checkpoint, tab_id: undefined, detail_tab_id: undefined };
              }
              await recordXActivity(runId, 'Recovering X collection tab after unexpected tab close');
              await xRunJournal.append(runId, 'run_started', {
                detail: { resumed: Boolean(resume), recovered_target_closed: true, attempt: targetClosedRecoveryAttempts },
              });
              continue;
            }
          }
          throw domError;
        }
      }
    }

    // A live collector received the result: its durable copy is no longer
    // needed. Clearing it prevents a later startup drain from finalizing this
    // same run twice. Any cancel path is owned by CANCEL_RUN, not the drain.
    void clearPendingXFinalResult(runId).catch(() => {});

    if (collector.cancelRequested || result?.cancelled === true) {
      await markTerminal('interrupted');
      return { ok: true, data: { run_id: runId, status: 'interrupted', cancelled: true, ...xStopReport(collector) } };
    }

    await waitForCollectorResume(collector);
    collector.networkClosed = true;
    if (Number.isInteger(result?.totalTimelineItems) && result.totalTimelineItems >= 0) {
      timelineCounts.timeline_items_examined = Math.max(0,result.totalTimelineItems - (resume?.prior_root_count || 0));
    }
    saved = Number.isInteger(result?.totalSaved) && result.totalSaved >= 0 ? result.totalSaved : 0;
    failed = Number.isInteger(result?.totalFailed) && result.totalFailed >= 0 ? result.totalFailed : 0;
    queued = Number.isInteger(result?.totalQueued) && result.totalQueued >= 0 ? result.totalQueued : 0;
    if (queued > 0 && failed === 0) {
      const message = result.error || 'X records are retained in the outbox and not yet acknowledged by Core.';
      const finish = await defaultApiClient.finishXRun(runId, { status: 'partial', counts: { saved, failed, queued_at_finish: queued, ...timelineCounts }, error: message });
      await markTerminal('partial', message);
      return { ok: false, data: { run_id: runId, status: 'partial', queued }, error: {
        code: finish.ok ? 'X_BATCH_QUEUED' : 'RUN_FINISH_FAILED', message: finish.ok ? message : `${message} Core also failed to persist the run result.`,
      } };
    }

    if (!result || result.ok !== true) {
      throw new Error(result?.error || 'X content script reported collection failure.');
    }
    if (failed > 0) {
      const message = result.error || `${failed} X items failed to save.`;
      if (saved > 0) {
        // Bharat's stated preference, recorded in OF-175: a marked partial beats a
        // failed run. Before this, one unverifiable thread member terminalised a run
        // that had already saved 71 items - the failure erased the success. The
        // failed items stay listed in the run's errors, and the committed cursor
        // keeps the linked retry able to re-attempt them.
        const finish = await defaultApiClient.finishXRun(runId, {
          status: 'partial', counts: { saved, failed, queued_at_finish: queued, ...timelineCounts }, error: message,
        });
        await markTerminal('partial', message);
        return {
          ok: false,
          data: { run_id: runId, status: 'partial', counts: { saved, failed, ...timelineCounts } },
          error: { code: finish.ok ? 'X_CAPTURE_PARTIAL' : 'RUN_FINISH_FAILED', message },
        };
      }
      throw new Error(message);
    }

    const finish = await defaultApiClient.finishXRun(runId, {
      status: 'completed', counts: { saved, failed, ...timelineCounts },
    });
    if (!finish.ok) {
      const message = finish.error?.message || 'X collection finished, but the core could not persist its terminal result.';
      await markTerminal('failed', message);
      return { ok: false, error: { code: 'RUN_FINISH_FAILED', message } };
    }
    if (finish.data?.status !== 'success') {
      const message = finish.data?.stop_reason || 'Source saved with unresolved processing errors. Review Diagnostics.';
      await markTerminal('partial', message);
      if (finish.data?.status === 'failed') await recordFailedXRun(runId);
      return { ok: false, data: finish.data, error: { code: 'X_PROCESSING_INCOMPLETE', message } };
    }
    await markTerminal('completed');
    return { ok: true, data: { run_id: runId, status: 'completed', counts: { saved, failed, ...timelineCounts } } };
  } catch (error: any) {
    collector.networkClosed = true;
    const message = error?.message || 'X collection dispatch failed.';
    if (message.includes('X account request returned HTTP 429')) {
      await chrome.storage.local.set({ xRateLimitedUntil: Date.now() + 60 * 60_000 });
    }
    if (collector.cancelRequested) {
      await markTerminal('interrupted', message);
      return { ok: true, data: { run_id: runId, status: 'interrupted', cancelled: true, ...xStopReport(collector) } };
    }
    if (message.startsWith('X collection dispatch failed at ')) {
      await defaultApiClient.reportXCaptureError(runId,{code:'X_DISPATCH_FAILED',message});
    }
    const finish = await defaultApiClient.finishXRun(runId, {
      status: 'failed', counts: { saved, failed, queued_at_finish: queued, ...timelineCounts }, error: message,
    });
    await markTerminal('failed', message);
    if (finish.ok) await recordFailedXRun(runId);
    return {
      ok: false,
      error: {
        code: finish.ok ? 'X_COLLECTION_FAILED' : 'RUN_FINISH_FAILED',
        message: finish.ok ? message : `${message} The core also failed to persist the failed run: ${finish.error?.message || 'unknown error'}`,
      },
    };
  } finally {
    // Record the outcome before teardown: cleanup can fail on a dead tab, and the
    // journal must still say what the run did. `interrupted` is owned by the stop
    // events CANCEL_RUN already wrote, so it gets no terminal event of its own.
    if (terminalStatus && terminalStatus !== 'interrupted') {
      await xRunJournal.append(runId, 'run_finished', {
        detail: { status: terminalStatus, saved, failed, queued_at_finish: queued },
      });
    } else if (!terminalStatus) {
      await xRunJournal.append(runId, 'run_lost', {
        detail: { reason: 'collector_exited_without_terminal_status', saved, failed },
      });
    }
    collector.networkClosed = true;
    if (collector.tabId != null) {
      try { await withTimeout(chrome.tabs.sendMessage(collector.tabId, { type: 'STOP_X_COLLECTION', payload: { run_id: runId } }), 2000, 'X cleanup acknowledgment timed out.'); }
      catch { /* Closed/inactive content script cannot acknowledge. */ }
    }
    await collector.focus?.dispose();
    if (collector.detailTabId != null) {
      try { await chrome.tabs.remove(collector.detailTabId); } catch { /* Already closed. */ }
    }
    if (collector.tabId != null) {
      try { await chrome.tabs.remove(collector.tabId); } catch { /* Already closed. */ }
    }
    if (collector.networkHeartbeat) clearInterval(collector.networkHeartbeat);
    activeXCollectors.delete(runId);
  }
}

let manualRunStorageQueue: Promise<void> = Promise.resolve();

async function withManualRunStorageLock(operation: () => Promise<void>): Promise<void> {
  const next = manualRunStorageQueue.then(operation, operation);
  manualRunStorageQueue = next.catch(() => {});
  await next;
}

async function recordFailedXRun(runId: string): Promise<void> {
  // Retry must be able to find failed runs even when they were scheduled, not
  // manual (OF-168): the latest-manual pointer never records scheduled runs.
  if (typeof chrome === 'undefined' || !chrome.storage?.local) return;
  try {
    await chrome.storage.local.set({ [LAST_FAILED_X_RUN_STORAGE_KEY]: { run_id: runId, failed_at: Date.now() } });
  } catch { /* Retry then falls back to the latest manual run pointer. */ }
}

async function recordManualRun(source: string, runId: string, status = 'running'): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.storage?.local) return;
  await withManualRunStorageLock(async () => {
    const stored = await chrome.storage.local.get(LATEST_MANUAL_RUNS_STORAGE_KEY);
    const runs = stored?.[LATEST_MANUAL_RUNS_STORAGE_KEY] || {};
    await chrome.storage.local.set({
      [LATEST_MANUAL_RUNS_STORAGE_KEY]: {
        ...runs,
        [source]: { run_id: runId, status, updated_at: Date.now() },
      },
    });
  });
}

async function updateManualRunStatus(source: string, runId: string, status: string, error?: string): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.storage?.local) return;
  try {
    await withManualRunStorageLock(async () => {
      const stored = await chrome.storage.local.get(LATEST_MANUAL_RUNS_STORAGE_KEY);
      const runs = stored?.[LATEST_MANUAL_RUNS_STORAGE_KEY] || {};
      const current = runs[source];
      if (!current || current.run_id !== runId) return;
      await chrome.storage.local.set({
        [LATEST_MANUAL_RUNS_STORAGE_KEY]: {
          ...runs,
          [source]: {
            ...current,
            status,
            updated_at: Date.now(),
            error: error || null,
          },
        },
      });
    });
  } catch {
    // A local progress-write failure must not change the collection result.
  }
}

export async function observeSetupAccount(): Promise<string> {
  const tabs = await chrome.tabs.query({ url: ['https://x.com/*', 'https://www.x.com/*'] });
  const handles = new Map<string, string>();
  for (const tab of tabs) {
    if (tab.id == null || tab.status !== 'complete' || tab.discarded) continue;
    let response;
    try {
      response = await chrome.tabs.sendMessage(tab.id, { type: 'GET_X_ACCOUNT' });
    } catch {
      await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ['content_x.js'] });
      response = await chrome.tabs.sendMessage(tab.id, { type: 'GET_X_ACCOUNT' });
    }
    const handle = response?.data?.handle;
    if (response?.ok && response.data.loggedIn && /^@[A-Za-z0-9_]{1,15}$/.test(handle || '')) {
      handles.set(handle.toLowerCase(), handle);
    }
  }
  if (handles.size !== 1) throw new Error(handles.size ? 'Conflicting X accounts detected. Keep one signed-in X account in this browser profile.' : 'Open a signed-in X tab in this browser profile, then check again.');
  return [...handles.values()][0];
}

/** An X page URL, as seen by the browser rather than by the content script. */
function isXUrl(url: unknown): boolean {
  return typeof url === 'string' && /^https:\/\/(?:www\.)?(?:x\.com|twitter\.com)(?:\/|$)/.test(url);
}

/**
 * The one trust gate for browser ingress from an X page.
 *
 * Every X message type used to carry its own copy of these four checks, and
 * they had drifted: the run-scoped types required `frameId === 0`, while
 * `X_ACCOUNT_STATE` accepted a subframe. A subframe on x.com could therefore
 * report the logged-in handle, which drives the stored `detected_account` and
 * the "wrong account" banner. `manifest.json` injects `content_x.js` only into
 * the top frame, so requiring frame 0 here matches how the extension actually
 * runs and closes the drift. Run ownership is a separate question and stays
 * with the run-scoped check below.
 */
function isTrustedXFrame(sender: any): boolean {
  if (!chrome.runtime?.id || sender?.id !== chrome.runtime.id || sender?.frameId !== 0) return false;
  const urls = [sender?.url, sender?.tab?.url].filter(value => value !== undefined);
  return urls.length > 0 && urls.every(isXUrl);
}

/** Browser ingress only. A call with no sender is a trusted worker-local operation. */
const RUN_SCOPED_X_MESSAGES = ['X_BATCH','X_CAPTURE_ERROR','EXTRACT_X_DETAIL','X_NETWORK_STATE'];

export async function handleMessage(message: ExtensionMessage<any>, sender?: any): Promise<ExtensionResponse<any>> {
  // Browser ingress always supplies a sender (or {} above). Calls without one
  // are trusted worker-local operations, including recursive member/quote work.
  if (sender !== undefined && RUN_SCOPED_X_MESSAGES.includes(message.type)) {
    const rejected = {ok:false,error:{code:'UNTRUSTED_X_SOURCE',message:'X request rejected: its source frame/run ownership could not be verified.'}};
    if (!isTrustedXFrame(sender) ||
        !Number.isInteger(sender?.tab?.id) || !Number.isInteger(sender?.tab?.windowId)) return rejected;
    const runId = message.payload?.run_id;
    const collector = activeXCollectors.get(runId);
    let windowId = collector?.windowId;
    let tabIds = message.type === 'X_BATCH' ? [collector?.tabId] : [collector?.tabId, collector?.detailTabId];
    if (!collector && (message.type === 'X_BATCH' || message.type === 'X_CAPTURE_ERROR')) {
      // A pending source can outlive worker suspension. Authenticate its target
      // before retaining it. For a batch the handler still verifies the full
      // cursor; for an error with no collector the handler durably queues it
      // instead of dropping the only copy (D-103/D-104, NEW-GAP A2).
      const stored = await chrome.storage.local.get([`x_owned_run_${runId}`, `x_resume_${runId}`]);
      const checkpoint = stored[`x_resume_${runId}`];
      const session = await chrome.storage.session?.get('x_browser_session_id');
      if (stored[`x_owned_run_${runId}`] !== true || !checkpoint?.browser_session_id ||
          checkpoint.browser_session_id !== session?.x_browser_session_id) return rejected;
      windowId = checkpoint.window_id;
      tabIds = message.type === 'X_BATCH' ? [checkpoint.tab_id] : [checkpoint.tab_id, checkpoint.detail_tab_id];
    }
    if (windowId == null || sender.tab.windowId !== windowId || !tabIds.includes(sender.tab.id)) return rejected;
    const current = await chrome.tabs.get(sender.tab.id).catch(() => null);
    if (!current || current.windowId !== windowId || !isXUrl(current.url) ||
        (current.pendingUrl && !isXUrl(current.pendingUrl))) return rejected;
    if (collector?.networkClosed) return {ok:false,error:{code:'RUN_CANCELLED',message:'X request arrived after collection closed.'}};
  }
  switch (message.type) {
    case 'GET_SETUP_ACCOUNT':
    case 'VERIFY_SETUP': {
      try {
        const handle = await observeSetupAccount();
        if (message.type === 'GET_SETUP_ACCOUNT') return { ok: true, data: { handle } };
        if (handle.toLowerCase() !== String(message.payload?.expected_handle || '').toLowerCase()) {
          return { ok: false, error: { code: 'WRONG_ACCOUNT', message: 'The current X account does not match the confirmed setup account.' } };
        }
        const health = await defaultApiClient.getHealth();
        if (!health.ok || !(health.data as any)?.ready) return { ok: false, error: health.error || { code: 'CORE_NOT_READY', message: 'Core is not ready.' } };
        const storage = await defaultApiClient.verifySetup();
        if (!storage.ok) return storage;
        if (!storage.data?.database_write_read || !storage.data.test_row_removed) return { ok: false, error: { code: 'SETUP_STORAGE_FAILED', message: 'Core did not confirm the database write/read check.' } };
        return { ok: true, data: { ...storage.data, core_ready: true, worker_loopback: true, handle } };
      } catch (error: any) {
        return { ok: false, error: { code: 'SETUP_CHECK_FAILED', message: error?.message || 'Setup verification failed. Retry.' } };
      }
    }
    case 'X_ACCOUNT_STATE': {
      const handle = message.payload?.handle;
      const validHandle = handle === null || (typeof handle === 'string' && /^@[A-Za-z0-9_]{1,15}$/.test(handle));
      if (!isTrustedXFrame(sender) || !validHandle) {
        return { ok: false, error: { code: 'UNTRUSTED_ACCOUNT_STATE', message: 'Account observation rejected for an untrusted source.' } };
      }
      const previous = await chrome.storage.local.get('x_account_state');
      if (previous.x_account_state?.reported_handle === handle) return { ok: true, data: { coalesced: true } };
      const result = await defaultApiClient.putSettings({ x: { detected_account: handle } } as any);
      if (result.ok) await chrome.storage.local.set({ x_account_state: { reported_handle: handle } });
      return result;
    }
    case 'X_NETWORK_STATE': {
      const { run_id, offline } = message.payload || {};
      const collector = activeXCollectors.get(run_id);
      const tabId = sender?.tab?.id;
      if (!collector || collector.cancelRequested || collector.networkClosed || !sender?.id || sender.id !== chrome.runtime.id ||
          tabId == null || ![collector.tabId, collector.detailTabId].includes(tabId) || typeof offline !== 'boolean') {
        return { ok: false, error: { code: 'UNTRUSTED_NETWORK_STATE', message: 'Network state rejected for an unowned X tab.' } };
      }
      collector.offlineTabs ??= new Set();
      if (offline) collector.offlineTabs.add(tabId); else collector.offlineTabs.delete(tabId);
      if (!collector.paused) persistXNetwork(run_id, collector);
      return { ok: true };
    }
    case 'PING':
      return { ok: true, data: 'PONG' };

    case 'GET_STATUS': {
      const coreStatus = await defaultApiClient.getStatus();
      const outboxCount = await defaultOutbox.count();
      const emergencyError = await getCachedEmergencyError();

      return {
        ok: true,
        data: {
          core: coreStatus,
          x_collectors: Array.from(activeXCollectors, ([run_id, collector]) => ({ run_id, waiting_for_network: xNetworkPaused(collector), paused: collector.paused === true })),
          outbox_count: outboxCount,
          emergency_error: emergencyError,
          timestamp: Date.now(),
        },
      };
    }

    case 'PREFLIGHT_CHECK': {
      const res = await runPreflightCheck(
        defaultApiClient,
        typeof chrome !== 'undefined' ? chrome.storage?.local : null
      );
      return { ok: true, data: res };
    }

    case 'START_BACKEND':
      return startBackendThroughNativeHost();

    case 'RUN_NOW': {
      const source = message.payload?.source || 'all';

      if (source === 'all') {
        let youtubeRun: any;
        let youtubeStartError: string | null = null;
        try {
          youtubeRun = await defaultApiClient.startRun('youtube', 'manual');
          if (!youtubeRun.ok || !youtubeRun.data?.run_id) {
            youtubeStartError = youtubeRun.error?.message || 'The core did not return a run ID for YouTube collection.';
          } else {
            await recordManualRun('youtube', youtubeRun.data.run_id, youtubeRun.data.status || 'running');
          }
        } catch (error: any) {
          youtubeStartError = error?.message || 'Could not start the YouTube collection run.';
        }

        let xRun: ExtensionResponse<any>;
        try {
          xRun = await handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
        } catch (error: any) {
          xRun = {
            ok: false,
            error: { code: 'X_COLLECTION_FAILED', message: error?.message || 'Could not start X collection.' },
          };
        }

        const failures: string[] = [];
        if (youtubeStartError) failures.push(`YouTube: ${youtubeStartError}`);
        if (!xRun.ok) failures.push(`X: ${xRun.error?.message || 'X collection failed without an error message.'}`);

        const data = {
          sources: {
            youtube: youtubeRun?.ok && youtubeRun.data?.run_id
              ? { run_id: youtubeRun.data.run_id, status: youtubeRun.data.status || 'running' }
              : null,
            x: xRun.data || null,
          },
        };
        if (failures.length > 0) {
          return {
            ok: false,
            data,
            error: { code: 'SOURCE_RUN_FAILED', message: failures.join(' ') },
          };
        }
        return { ok: true, data };
      }

      let retryCheckpoint: XResumeCheckpoint | undefined;
      if (source === 'x' && message.payload?.retry === true) {
        // Retry must continue the failed run's committed cursor even when that run
        // was scheduled, not manual (OF-168): the latest-manual pointer never records
        // scheduled runs, so retries silently ran fresh no-op runs. Prefer the
        // recorded failed run; fall back to the latest manual run.
        const candidates: string[] = [];
        const failedRecord = (await chrome.storage.local.get(LAST_FAILED_X_RUN_STORAGE_KEY))[LAST_FAILED_X_RUN_STORAGE_KEY];
        if (failedRecord?.run_id) candidates.push(failedRecord.run_id);
        const latest = (await chrome.storage.local.get(LATEST_MANUAL_RUNS_STORAGE_KEY))[LATEST_MANUAL_RUNS_STORAGE_KEY]?.x?.run_id;
        if (latest && !candidates.includes(latest)) candidates.push(latest);
        for (const candidateRunId of candidates) {
          const stored = await chrome.storage.local.get([`x_resume_${candidateRunId}`,`x_owned_run_${candidateRunId}`]);
          const checkpoint = stored[`x_resume_${candidateRunId}`];
          if (stored[`x_owned_run_${candidateRunId}`] !== true || !validXCheckpoint(checkpoint,candidateRunId) || !checkpoint.captured_root_ids.length) continue;
          let previous = await defaultApiClient.getRun(candidateRunId);
          const lookupDeadline = Date.now() + 8000;
          while (!previous.ok && previous.error?.code === 'STORAGE_BUSY' && previous.error.retryable && Date.now() < lookupDeadline) {
            await new Promise(resolve => setTimeout(resolve, 500));
            previous = await defaultApiClient.getRun(candidateRunId);
          }
          if (!previous.ok) return previous;
          if (previous.data?.source === 'x' && ['failed', 'partial', 'interrupted'].includes(previous.data.status)) {
            const failedIds = (previous.data.errors||[]).filter((error:any)=>error.code==='X_CAPTURE_FAILED'&&error.item_id).map((error:any)=>String(error.item_id));
            const roots = checkpoint.captured_root_ids.filter(id=>!failedIds.includes(id));
            retryCheckpoint = {...checkpoint,captured_root_ids:roots,seen_tweet_ids:checkpoint.seen_tweet_ids.filter(id=>!failedIds.includes(id)),
              after_tweet_id:roots.at(-1)||'',retry_item_ids:failedIds};
            break;
          }
        }
      }
      const runRes = await defaultApiClient.startRun(source, 'manual');
      const runId = runRes.data?.run_id || `run_${Date.now()}`;

      if (source === 'x') {
        if (!runRes.ok || !runRes.data?.run_id) {
          return runRes.ok
            ? { ok: false, error: { code: 'RUN_CREATE_FAILED', message: 'The core did not return a run ID for X collection.' } }
            : runRes;
        }
        await recordManualRun('x', runRes.data.run_id, runRes.data.status || 'running');
        const continuation = retryCheckpoint && !(runRes.data as any).coalesced ? {...retryCheckpoint,run_id:runRes.data.run_id,
          tab_id:undefined,window_id:undefined,detail_tab_id:undefined,acknowledged_batch_ids:[],saved_count:0,
          continued_from_run_id:retryCheckpoint.run_id,prior_root_count:retryCheckpoint.captured_root_ids.length} : undefined;
        return collectXRun(runRes.data.run_id,continuation,(runRes.data as any).coalesced===true);
      }

      return runRes;
    }

    case 'PAUSE_RUN':
    case 'RESUME_RUN': {
      const runId = message.payload?.run_id;
      if (!runId) return {ok:false,error:{code:'BAD_REQUEST',message:'Missing run_id'}};
      const collector = activeXCollectors.get(runId);
      if (!collector) {
        let run = await defaultApiClient.getRun(runId);
        const lookupDeadline = Date.now() + 8000;
        while (!run.ok && run.error?.code === 'STORAGE_BUSY' && run.error.retryable && Date.now() < lookupDeadline) {
          await new Promise(resolve => setTimeout(resolve, 500));
          run = await defaultApiClient.getRun(runId);
        }
        if (!run.ok) return run;
        if (run.ok && run.data?.source === 'youtube') return message.type === 'PAUSE_RUN' ? defaultApiClient.pauseRun(runId) : defaultApiClient.resumeRun(runId);
        if (message.type === 'RESUME_RUN' && run.ok && run.data?.source === 'x' && run.data.status === 'paused') {
          const key=`x_resume_${runId}`;
          const checkpoint=(await chrome.storage.local.get([key]))[key] as XResumeCheckpoint | undefined;
          if (validXCheckpoint(checkpoint,runId)) {
            // Claim before Core flips to `running` so recovery skips the run
            // across the resume -> activeXCollectors registration gap.
            resumingXRuns.add(runId);
            await chrome.storage.local.set({[`x_resuming_${runId}`]:true});
            const response=await defaultApiClient.resumeRun(runId);
            if (!response.ok) {
              resumingXRuns.delete(runId);
              await chrome.storage.local.remove([`x_resuming_${runId}`]);
              return response;
            }
            await chrome.storage.local.set({[`x_focus_cancelled_${runId}`]:false});
            await updateManualRunStatus('x',runId,'running');
            const merged=await loadResumeWithJournal(runId,{...checkpoint,saved_count:Number(run.data.counts?.saved)||0});
            return collectXRun(runId,merged.checkpoint!);
          }
        }
      }
      if (!collector || collector.cancelRequested) {
        return {ok:false,error:{code:'COLLECTOR_UNAVAILABLE',message:'This run has no live collector to pause or resume.'}};
      }
      const paused = message.type === 'PAUSE_RUN';
      try {
        if (paused) await setCollectorPaused(runId, collector, true);
        if (!paused && collector.sourceStarted && collector.tabId != null) {
          const account = await withTimeout<ExtensionResponse<any>>(chrome.tabs.sendMessage(collector.tabId, {type:'GET_X_ACCOUNT'}),
            8000, 'Could not verify the X account before Resume.');
          if (!account?.ok || !account.data?.loggedIn || !account.data.handle ||
              account.data.handle.toLowerCase() !== collector.expectedAccount?.toLowerCase()) {
            return {ok:false,error:{code:'X_ACCOUNT_MISMATCH',message:'X remains paused: sign in to the configured account before Resume.'}};
          }
        }
        const response = await (paused ? defaultApiClient.pauseRun(runId) : defaultApiClient.resumeRun(runId));
        if (!response.ok) return response; // Keep collection safely held if persistence fails.
        if (!paused) {
          await setCollectorPaused(runId, collector, false);
          // The live collection's 30-minute withTimeout is still running from
          // the original collectXRun. Give it a fresh online budget on Resume
          // so pre-pause time (including a Core stall pause the worker was
          // never told about) is not charged to the resumed segment.
          collector.onlineBudgetGeneration = (collector.onlineBudgetGeneration ?? 0) + 1;
          persistXNetwork(runId, collector);
        }
        await updateManualRunStatus('x',runId,paused ? 'paused' : 'running');
        return {...response,data:{...response.data,collector_pause_acknowledged:true}};
      } catch (error:any) {
        await setCollectorPaused(runId, collector, true).catch(() => {});
        return {ok:false,error:{code:'COLLECTOR_PAUSE_FAILED',message:error.message}};
      }
    }

    case 'CANCEL_RUN': {
      const runId = message.payload?.run_id;
      if (!runId) return { ok: false, error: { code: 'BAD_REQUEST', message: 'Missing run_id' } };
      const collector = activeXCollectors.get(runId);
      if (collector) collector.cancelRequested = true;
      let stopIntentRetained = false;
      try {
        if (typeof chrome !== 'undefined' && chrome.storage?.local) {
          const owned = collector || (await chrome.storage.local.get([`x_owned_run_${runId}`, `x_resume_${runId}`]));
          if (collector || owned?.[`x_owned_run_${runId}`] || owned?.[`x_resume_${runId}`]) {
            await chrome.storage.local.set({[`x_focus_cancelled_${runId}`]:true});
            stopIntentRetained = true;
          }
        }
      } catch { /* Local Stop must still proceed; failed persistence is disclosed below. */ }
      await xRunJournal.append(runId, 'stop_requested', { detail: { stop_intent_retained: stopIntentRetained } });
      let stopAcknowledged = false;
      if (collector?.tabId != null && typeof chrome !== 'undefined' && chrome.tabs) {
        let tabs: any[] = [];
        try {
          tabs = [{ id: collector.tabId }];
        } catch {
          tabs = [];
        }
        const results = await Promise.all(tabs.filter((tab) => tab.id != null).map(async (tab) => {
          try {
            const response = await chrome.tabs.sendMessage(tab.id, { type: 'STOP_X_COLLECTION', payload: { run_id: runId } });
            return response?.ok === true && response?.data?.stopped === true;
          } catch {
            return false;
          }
        }));
        stopAcknowledged = results.some(Boolean);
      }
      if (collector?.detailTabId != null && typeof chrome !== 'undefined' && chrome.tabs) {
        try {
          await chrome.tabs.remove(collector.detailTabId);
          stopAcknowledged = true;
        } catch {
          // The temporary detail tab may already have closed during extraction.
        }
      }
      if (collector) collector.stopAcknowledged = stopAcknowledged;
      // The journal is the durable half of the answer: a stop requested in one
      // worker generation and never acknowledged must still read
      // `stop_unacknowledged` after a restart, never `stopped`.
      const journalStop = async (): Promise<{ acknowledged: boolean; status: string | undefined }> => {
        if (stopAcknowledged) {
          await xRunJournal.append(runId, 'stop_acknowledged', { detail: { stop_intent_retained: stopIntentRetained } });
        }
        const state = await xRunJournal.replay(runId).catch(() => undefined);
        return { acknowledged: stopAcknowledged || state?.status === 'stopped', status: state?.status };
      };
      const stopStatus = (journal: { acknowledged: boolean; status: string | undefined }): string =>
        journal.acknowledged ? 'stop_acknowledged'
          : (collector || journal.status === 'stop_unacknowledged') ? 'stop_unacknowledged'
          : 'no_local_collector';
      await collector?.focus?.dispose();
      const cancelled = await defaultApiClient.cancelRun(runId);
      if (!cancelled.ok) {
        const journal = await journalStop();
        return {
          ...cancelled,
          data: {
            backend_cancelled: false,
            collector_stop_acknowledged: journal.acknowledged,
            collector_status: stopStatus(journal),
            stop_intent_retained: stopIntentRetained,
          },
        } as any;
      }
      const row = cancelled.data as any;
      const backendCancelled = row?.status === 'interrupted' && row?.stop_reason === 'user_cancelled';
      if (backendCancelled && row?.source === 'x' && !collector && typeof chrome !== 'undefined' && chrome.tabs) {
        try {
          const tabs = await chrome.tabs.query({ url: ['https://x.com/*', 'https://twitter.com/*'] });
          const results = await Promise.all(tabs.filter((tab: any) => tab.id != null).map(async (tab: any) => {
            try {
              const response = await chrome.tabs.sendMessage(tab.id, { type: 'STOP_X_COLLECTION', payload: { run_id: runId } });
              return response?.ok === true && response?.data?.stopped === true;
            } catch {
              return false;
            }
          }));
          stopAcknowledged = results.some(Boolean);
          await closeCancelledXTabs(runId);
        } catch {
          stopAcknowledged = false;
        }
      }
      const journal = await journalStop();
      return {
        ...cancelled,
        data: {
          ...row,
          backend_cancelled: backendCancelled,
          collector_stop_acknowledged: journal.acknowledged,
          collector_status: stopStatus(journal),
        },
      };
    }

    case 'REPLAY_OUTBOX': {
      const replayRes = await defaultOutbox.replayAll(defaultApiClient, true);
      return { ok: true, data: replayRes };
    }

    case 'CACHE_EMERGENCY_ERROR': {
      if (message.payload) {
        await cacheEmergencyError(message.payload);
      }
      return { ok: true };
    }

    case 'GET_EMERGENCY_ERROR': {
      const err = await getCachedEmergencyError();
      return { ok: true, data: err };
    }

    case 'CLEAR_EMERGENCY_ERROR': {
      await clearCachedEmergencyError();
      return { ok: true };
    }

    case 'X_CAPTURE_ERROR': {
      const { run_id, code, message: errorMessage, item_id, url, scroll_y } = message.payload || {};
      const errorPayload = { code, message: errorMessage, item_id, url, scroll_y };
      const collector = activeXCollectors.get(run_id);
      if (!collector || collector.cancelRequested) {
        // No live collector (MV3 restart / post-teardown gap): do not drop the
        // only copy. The next startup, status poll, or collector activation
        // replays it to Core's run.errors - the same path stranded misses use.
        await queuePendingXCaptureError(X_PENDING_CAPTURE_ERRORS_KEY, { run_id, ...errorPayload });
        return { ok: false, error: { code: 'RUN_CANCELLED', message: 'Capture error rejected because this collector is no longer active.' } };
      }
      // D-103/D-104: mirror X_CAPTURE_MISS - retry a transient Core failure
      // before the local emergency cache, which is not in /v1/errors.
      let result = await defaultApiClient.reportXCaptureError(run_id, errorPayload);
      for (let attempt = 1; !result.ok && attempt < 3; attempt++) {
        await new Promise(resolve => setTimeout(resolve, 300 * attempt));
        result = await defaultApiClient.reportXCaptureError(run_id, errorPayload);
      }
      if (!result.ok) {
        await queuePendingXCaptureError(X_PENDING_CAPTURE_ERRORS_KEY, { run_id, ...errorPayload });
        await cacheEmergencyError({ source: 'worker', timestamp: new Date().toISOString(),
          message: `X run ${run_id}: ${errorMessage}. Core did not persist this capture error: ${result.error?.message || 'no acknowledgment'}` });
      }
      return result;
    }

    case 'X_CAPTURE_MISS': {
      const { run_id, code, message: errorMessage, item_id, url, scroll_y, pause } = message.payload || {};
      const collector = activeXCollectors.get(run_id);
      if (!collector || collector.cancelRequested) {
        return { ok: false, error: { code: 'RUN_CANCELLED', message: 'Capture miss rejected because this collector is no longer active.' } };
      }
      if (collector.checkpoint && (typeof scroll_y === 'number' || item_id)) {
        collector.checkpoint = { ...collector.checkpoint, scroll_y: typeof scroll_y === 'number' ? Math.max(0, Math.floor(scroll_y)) : collector.checkpoint.scroll_y, last_item_id: item_id || collector.checkpoint.last_item_id };
        await chrome.storage.local.set({ [`x_resume_${run_id}`]: collector.checkpoint });
      }
      // D-101: the miss notification is the whole point of the observer. Retry a
      // transient Core failure before falling back to the local emergency cache,
      // otherwise a single timeout silently loses the only notification channel.
      const errorPayload = { code, message: errorMessage, item_id, url, scroll_y };
      let result = await defaultApiClient.reportXCaptureError(run_id, errorPayload);
      for (let attempt = 1; !result.ok && attempt < 3; attempt++) {
        await new Promise(resolve => setTimeout(resolve, 300 * attempt));
        result = await defaultApiClient.reportXCaptureError(run_id, errorPayload);
      }
      if (!result.ok) await cacheEmergencyError({ source: 'worker', timestamp: new Date().toISOString(),
        message: `X run ${run_id}: ${errorMessage}. Core did not persist this capture miss: ${result.error?.message || 'no acknowledgment'}` });
      if (pause) {
        try {
          await setCollectorPaused(run_id, collector, true);
          const paused = await defaultApiClient.pauseRun(run_id);
          if (!paused.ok) {
            await cacheEmergencyError({ source: 'worker', timestamp: new Date().toISOString(),
              message: `X run ${run_id} paused locally after miss but Core pause was not acknowledged: ${paused.error?.message || 'no acknowledgment'}` });
          }
        } catch (error: any) {
          await cacheEmergencyError({ source: 'worker', timestamp: new Date().toISOString(),
            message: `X run ${run_id} miss pause failed: ${error?.message || String(error)}` });
        }
      }
      return result;
    }

    case 'X_CHECKPOINT_UPDATE': {
      const { run_id, scroll_y, last_item_id } = message.payload || {};
      const collector = activeXCollectors.get(run_id);
      if (!collector?.checkpoint || collector.cancelRequested) return { ok: false, error: { code: 'NO_CHECKPOINT', message: 'No active checkpoint.' } };
      const nextScrollY = typeof scroll_y === 'number' ? Math.max(0, Math.floor(scroll_y)) : undefined;
      const prevScrollY = typeof collector.checkpoint.scroll_y === 'number' ? collector.checkpoint.scroll_y : undefined;
      const regressedNearTop = nextScrollY != null && prevScrollY != null && prevScrollY > 500 && nextScrollY < 100;
      collector.checkpoint = {
        ...collector.checkpoint,
        scroll_y: regressedNearTop ? prevScrollY : (nextScrollY ?? prevScrollY),
        last_item_id: last_item_id || collector.checkpoint.last_item_id,
      };
      await chrome.storage.local.set({ [`x_resume_${run_id}`]: collector.checkpoint });
      persistXNetwork(run_id, collector, true);
      return { ok: true, data: { run_id } };
    }

    case 'X_BATCH': {
      const { run_id, records } = message.payload || {};
      if (!run_id || !Array.isArray(records) || records.length === 0) {
        return {
          ok: false,
          error: { code: 'INVALID_BATCH', message: 'Missing run_id or records array' },
        };
      }
      if (activeXCollectors.get(run_id)?.cancelRequested || activeXCollectors.get(run_id)?.focus?.error) {
        return { ok: false, error: { code: 'RUN_CANCELLED', message: 'X batch rejected because this run was stopped.' } };
      }
      const batchCollector = activeXCollectors.get(run_id);
      if (batchCollector) await waitForCollectorResume(batchCollector);
      const ids=records.filter((r:any)=>r.kind==='tweet').map((r:any)=>String(r.tweet_id));
      const suppliedRoots=message.payload?.root_ids;
      const rootIds=Array.isArray(suppliedRoots) ? suppliedRoots.filter((id:any)=>typeof id==='string'&&ids.includes(id)) :
        Array.from(batchCollector?.requestedRootIds||[]).filter(id=>ids.includes(id));
      // Reserve before the IndexedDB write becomes visible to alarm replay.
      const deliveryId = `batch_${crypto.randomUUID()}`;
      const releaseDelivery = defaultOutbox.reserveDelivery(deliveryId)!;
      try {
        await xRunJournal.append(run_id, 'batch_reserved', { ids, detail: { delivery_id: deliveryId, roots: rootIds } });
        let batchId: string;
        for (;;) {
          try {
            batchId = await defaultOutbox.add({ id:deliveryId, run_id, source: 'x', items: records, root_ids:rootIds });
            break;
          } catch (error: any) {
            const message = `Browser outbox could not retain this capture: ${error?.message || 'storage write failed'}. Free browser storage, then Resume. Keep the collection tabs open.`;
            if (!batchCollector || batchCollector.cancelRequested) {
              await xRunJournal.append(run_id, 'batch_failed', { ids, detail: {
                cause_code: batchCollector?.cancelRequested ? 'RUN_CANCELLED' : 'OUTBOX_WRITE_FAILED', retryable: true, message,
              } });
              return { ok:false, error:{code:batchCollector?.cancelRequested ? 'RUN_CANCELLED' : 'OUTBOX_WRITE_FAILED',message,retryable:true} };
            }
            // The pending content message still owns the complete source. Do not
            // return a queued/saved response or let it scroll past this delivery.
            const paused = await handleMessage({type:'PAUSE_RUN',payload:{run_id}});
            await recordXActivity(run_id, message, rootIds[0] || ids[0]);
            if (!paused.ok) {
              await xRunJournal.append(run_id, 'batch_failed', { ids, detail: {
                cause_code: 'OUTBOX_WRITE_FAILED', retryable: true, message: `${message} Pause failed: ${paused.error?.message || 'no acknowledgment'}`,
              } });
              return {ok:false,error:{code:'OUTBOX_WRITE_FAILED',message:`${message} Pause failed: ${paused.error?.message || 'no acknowledgment'}`,retryable:true}};
            }
            try { await waitForCollectorResume(batchCollector); }
            catch { return {ok:false,error:{code:'RUN_CANCELLED',message:'Collection stopped before this capture could be written to the browser outbox.'}}; }
          }
        }
        await xRunJournal.append(run_id, 'batch_retained', { ids, detail: { batch_id: batchId, roots: rootIds } });
        if (!batchCollector && typeof chrome !== 'undefined' && chrome.runtime?.id) {
          const key=`x_resume_${run_id}`;
          const previous=(await chrome.storage.local.get([key]))[key];
          if (!validXCheckpoint(previous,run_id) || !rootIds.length || sender?.id!==chrome.runtime.id || sender?.tab?.id!==previous.tab_id) {
            const error={code:'COLLECTOR_CONTEXT_LOST',message:'X delivery retained: its owning collector/root checkpoint could not be verified.',retryable:false};
            await defaultOutbox.markRejected(batchId,error);
            await xRunJournal.append(run_id, 'batch_failed', { ids, detail: { batch_id: batchId, cause_code: error.code, retryable: error.retryable, message: error.message } });
            await cacheEmergencyError({source:'worker',message:error.message,timestamp:new Date().toISOString()});
            return {ok:false,data:{queued:true,count:records.length},error};
          }
        }
        try {
          await recordXActivity(run_id, 'Committing capture', rootIds[0] || ids[0]);
          await xRunJournal.append(run_id, 'batch_submitted', { ids, detail: { batch_id: batchId } });
          let res = await defaultApiClient.postBatches({ run_id, records });
          while (res.error?.code === 'LOW_DISK_SPACE' && batchCollector && !batchCollector.cancelRequested) {
            // Keep this source/message and outbox ID; a manual hold must not be
            // bypassed by automatic outbox replay after space becomes available.
            await defaultOutbox.markRejected(batchId, { ...res.error, retryable: false });
            const paused = await handleMessage({ type: 'PAUSE_RUN', payload: { run_id } });
            if (!paused.ok) throw new Error(paused.error?.message || 'Could not persist low-disk pause.');
            await recordXActivity(run_id, 'Paused: free at least 1 GiB, then Resume', rootIds[0] || ids[0]);
            await waitForCollectorResume(batchCollector);
            res = await defaultApiClient.postBatches({ run_id, records });
          }
          if (res.ok) {
            await xRunJournal.append(run_id, 'batch_acknowledged', { ids, detail: { batch_id: batchId, saved: Number(res.data?.saved) || 0 } });
            await recordAcknowledgedXBatch({id:batchId,run_id,items:records,root_ids:rootIds},res.data);
            await defaultOutbox.remove(batchId);
            return { ok: true, data: res.data };
          }
          await defaultOutbox.markRejected(batchId, res.error);
          await xRunJournal.append(run_id, 'batch_failed', { ids, detail: {
            batch_id: batchId, cause_code: res.error?.code, retryable: !isPermanentRejection(res.error), message: res.error?.message,
          } });
          return { ok: false, data: { queued: true, count: records.length }, error: {
            code: isPermanentRejection(res.error) ? 'X_BATCH_REJECTED' : 'X_BATCH_QUEUED',
            message: `X records retained; Core did not acknowledge storage: ${res.error?.message || 'batch rejected'}`,
            retryable: !isPermanentRejection(res.error),
          } };
        } catch {
          await xRunJournal.append(run_id, 'batch_failed', { ids, detail: {
            cause_code: 'X_BATCH_QUEUED', retryable: true, message: 'Core storage is not acknowledged.',
          } });
          return { ok: false, data: { queued: true, count: records.length }, error: {
            code: 'X_BATCH_QUEUED', message: 'X records retained for retry; Core storage is not acknowledged.', retryable: true,
          } };
        }
      } finally { releaseDelivery(); }
    }

    case 'EXTRACT_X_DETAIL': {
      const { run_id, tweet_id, status_url, expect_thread } = message.payload || {};
      const collector = typeof run_id === 'string' ? activeXCollectors.get(run_id) : undefined;
      if (!collector || collector.cancelRequested) {
        return { ok: false, error: { code: 'RUN_CANCELLED', message: 'X detail extraction was stopped before its tab opened.' } };
      }
      const canonicalStatus = String(status_url || '').match(/^https:\/\/(?:x\.com|twitter\.com)\/[^/?#]+\/status\/(\d+)(?:[?#].*)?$/);
      if (!tweet_id || canonicalStatus?.[1] !== String(tweet_id)) {
        return { ok: false, error: { code: 'INVALID_DETAIL_URL', message: 'Could not resolve a stable X status URL for detail extraction.' } };
      }
      if (sender?.tab?.id === collector.tabId) collector.requestedRootIds?.add(String(tweet_id));
      if (typeof chrome === 'undefined' || !chrome.tabs) {
        return { ok: false, error: { code: 'TABS_UNAVAILABLE', message: 'Could not open a temporary X detail tab.' } };
      }
      if (collector.detailBusy) {
        return { ok: false, error: { code: 'DETAIL_TAB_BUSY', message: 'An X detail tab is already active for this run.' } };
      }

      await waitForCollectorResume(collector);
      collector.detailBusy = true;
      let detailTabId = collector.detailTabId;
      let detailTabUrl: string | undefined;
      let dispatchStage = 'create_tab';
      let response: ExtensionResponse<any>;
      let result: any;
      try {
        await recordXActivity(run_id, expect_thread ? 'Reading thread' : message.payload?.expect_article ? 'Reading article' : 'Reading post', String(tweet_id));
        if (!collector.focus) throw new DetailDispatchError('detail_rendering_session_unavailable', 'X background rendering session is unavailable.', { retryable: true, stage: dispatchStage });
        if (detailTabId == null) {
          const tab = await chrome.tabs.create({ url: status_url, active: false, windowId: collector.windowId });
          detailTabId = tab?.id;
          if (detailTabId == null) throw new DetailDispatchError('detail_tab_never_created', 'The browser did not return an ID for the temporary detail tab.', { retryable: true, stage: dispatchStage });
          dispatchStage = 'verify_collection_window';
          if (tab.windowId !== collector.windowId) throw new DetailDispatchError('detail_tab_outside_window', 'The browser placed the X detail tab outside its collection window.', { retryable: true, stage: dispatchStage });
          collector.detailTabId = detailTabId;
          if (collector.checkpoint && chrome.storage?.local) {
            collector.checkpoint = { ...collector.checkpoint, detail_tab_id: detailTabId };
            await chrome.storage.local.set({ [`x_resume_${run_id}`]: collector.checkpoint });
          }
          if (collector.cancelRequested) throw new Error('X collection stopped before the temporary detail tab loaded.');
          dispatchStage = 'enable_background_rendering';
          await collector.focus.enable(detailTabId);
          dispatchStage = 'wait_for_load';
          await Promise.race([waitForTabComplete(detailTabId, X_DETAIL_TAB_LOAD_TIMEOUT_MS, collector), collector.focus.failure]);
        } else {
          dispatchStage = 'verify_collection_window';
          const tab = await chrome.tabs.get(detailTabId);
          if (tab.windowId !== collector.windowId || !/^https:\/\/(?:x\.com|twitter\.com)\//.test(tab.url || '')) {
            throw new DetailDispatchError('detail_tab_off_origin', 'The reusable X detail tab left its owned collection window or X origin.', { retryable: true, stage: dispatchStage });
          }
          dispatchStage = 'navigate_detail';
          const navigation = await withTimeout<ExtensionResponse>(chrome.tabs.sendMessage(detailTabId, {
            type: 'NAVIGATE_X_DETAIL', payload: { run_id, tweet_id, status_url },
          }), X_DETAIL_RESPONSE_TIMEOUT_MS, 'The reusable X detail tab did not navigate within its online-time budget.', () => xCollectorPaused(collector), () => collector.cancelRequested);
          if (!navigation?.ok) {
            // A verified requested URL with no rendered cards uses the existing
            // single blank-shell reload; other navigation failures remain terminal.
            const routed = await chrome.tabs.get(detailTabId);
            if (navigation?.error?.code === 'X_PAGE_NOT_MOUNTED' && routed.url === status_url) result = navigation;
            else throw new DetailDispatchError('detail_navigation_unverified', navigation?.error?.message || 'X detail navigation did not verify the requested post.', { retryable: true, stage: dispatchStage });
          }
        }
        if (collector.cancelRequested) throw new Error('X collection stopped during detail tab navigation.');
        await waitForCollectorResume(collector);
        dispatchStage = 'read_loaded_tab';
        const loadedTab = await chrome.tabs.get(detailTabId);
        detailTabUrl = loadedTab?.url;
        const payload = { run_id, tweet_id, expect_thread: Boolean(expect_thread), expect_article: Boolean(message.payload?.expect_article), expect_quoted_thread: Boolean(message.payload?.expect_quoted_thread), expected_account: collector.expectedAccount };
        if (!result) {
          try {
            dispatchStage = 'initial_send';
            result = await withTimeout(chrome.tabs.sendMessage(detailTabId, { type: 'EXTRACT_X_DETAIL', payload }), X_DETAIL_RESPONSE_TIMEOUT_MS,
              'The temporary X detail tab did not finish extraction within 40 online seconds.', () => xCollectorPaused(collector), () => collector.cancelRequested);
          } catch (error: any) {
            const closedChannel = typeof error?.message === 'string' && error.message.includes('message channel closed before a response was received');
            if (!closedChannel && (typeof error?.message !== 'string' || !error.message.includes('Receiving end does not exist'))) throw error;
            if (closedChannel) {
              dispatchStage = 'wait_for_replacement_document';
              await Promise.race([waitForTabComplete(detailTabId, X_DETAIL_TAB_LOAD_TIMEOUT_MS, collector), collector.focus.failure]);
              await waitForCollectorResume(collector);
              if (collector.cancelRequested) throw new Error('X collection stopped during detail channel recovery.');
              const current = await chrome.tabs.get(detailTabId);
              if (current.windowId !== collector.windowId || current.url !== status_url) throw new DetailDispatchError('replacement_document_off_target', 'The replacement detail document left its owned window or requested post.', { retryable: true, stage: dispatchStage });
              detailTabUrl = current.url;
            }
            dispatchStage = 'inject_content_script';
            await chrome.scripting.executeScript({ target: { tabId: detailTabId }, files: ['content_x.js'] });
            if (collector.cancelRequested) throw new Error('X collection stopped before detail extraction started.');
            dispatchStage = 'retry_send';
            result = await withTimeout(chrome.tabs.sendMessage(detailTabId, { type: 'EXTRACT_X_DETAIL', payload }), X_DETAIL_RESPONSE_TIMEOUT_MS,
              'The temporary X detail tab did not finish extraction within 40 online seconds.', () => xCollectorPaused(collector), () => collector.cancelRequested);
          }
        }
        if (collector.cancelRequested) throw new Error('X collection stopped during detail extraction.');
        // Recover a blank shell or explicitly stalled thread loader once on this owned tab.
        // Rate limits, unresolved controls and other completeness failures never retry.
        if (result?.ok === false && ['X_PAGE_NOT_MOUNTED', 'X_THREAD_LOADING_STALLED'].includes(result?.error?.code)) {
          dispatchStage = 'reload_source_loading';
          const previousFrames = await chrome.scripting.executeScript({ target: { tabId: detailTabId }, injectImmediately: true, func: () => document.readyState });
          const previousDocumentId = previousFrames.find((frame: {frameId: number; documentId?: string}) => frame.frameId === 0)?.documentId;
          if (!previousDocumentId) throw new DetailDispatchError('document_identity_unverified', 'Could not verify the X document identity before source-loading recovery.', { retryable: false, stage: dispatchStage });
          await chrome.tabs.reload(detailTabId);
          await Promise.race([waitForTabComplete(detailTabId, X_DETAIL_TAB_LOAD_TIMEOUT_MS, collector, previousDocumentId), collector.focus.failure]);
          if (collector.cancelRequested) throw new Error('X collection stopped during source-loading recovery.');
          const reloaded = await chrome.tabs.get(detailTabId);
          if (reloaded.url !== status_url) throw new DetailDispatchError('recovery_left_requested_post', 'X source-loading recovery left its requested post.', { retryable: false, stage: dispatchStage });
          dispatchStage = 'inject_after_source_reload';
          await withTimeout(chrome.scripting.executeScript({ target: { tabId: detailTabId }, files: ['content_x.js'], injectImmediately: true }),
            X_DETAIL_RESPONSE_TIMEOUT_MS, 'The replacement X document did not register its receiver within the online-time budget.',
            () => xCollectorPaused(collector), () => collector.cancelRequested);
          await waitForCollectorResume(collector);
          if (collector.cancelRequested) throw new Error('X collection stopped before replacement document extraction.');
          dispatchStage = 'send_after_source_reload';
          result = await withTimeout(chrome.tabs.sendMessage(detailTabId, { type: 'EXTRACT_X_DETAIL', payload }), X_DETAIL_RESPONSE_TIMEOUT_MS,
            'The temporary X detail tab did not finish extraction within 40 online seconds.', () => xCollectorPaused(collector), () => collector.cancelRequested);
        }
        await waitForCollectorResume(collector);
        dispatchStage = 'response_validation';
        response = normalizeDetailExtractionResponse(result, {
          statusUrl: status_url,
          tabUrl: detailTabUrl,
          expectThread: Boolean(expect_thread),
          stage: dispatchStage,
        });
      } catch (error: any) {
        if (collector.cancelRequested) {
          return { ok: false, error: { code: 'RUN_CANCELLED', message: error?.message || 'X detail extraction was cancelled.' } };
        }
        response = detailDispatchFailure(error, {
          statusUrl: status_url,
          tabUrl: detailTabUrl,
          expectThread: Boolean(expect_thread),
          stage: dispatchStage,
        });
      } finally {
        collector.detailBusy = false;
        // Retain the owned detail document until run cleanup. A rejected foreign tab
        // is never retained, and recursive thread-member checks reuse this same tab.
        if (detailTabId != null && collector.detailTabId !== detailTabId) {
          try { await chrome.tabs.remove(detailTabId); } catch { /* Already closed. */ }
        }
      }
      if (response!.ok && response!.data?.record?.quoted_detail) {
        const parent = response!.data.record;
        const detail = await handleMessage({ type: 'EXTRACT_X_DETAIL', payload: {
          run_id, ...parent.quoted_detail,
        } });
        const quoted = detail.ok ? detail.data?.record : undefined;
        const requiresThread = parent.quoted_detail.expect_thread === true;
        const completeThread = quoted?.kind === 'thread' && quoted.coverage_state === 'complete';
        const completeTweet = quoted?.kind === 'tweet' && quoted.content_state === 'complete';
        const completeNestedThread = completeTweet && quoted.quote_tweet_id && quoted.related_records?.some((record:any) =>
          record.kind === 'thread' && record.coverage_state === 'complete' && record.coverage?.member_detail_verified === true &&
          record.tweet_ids?.includes(quoted.quote_tweet_id));
        if (!completeThread && ((!completeNestedThread && requiresThread) || !completeTweet)) {
          return { ok: false, error: { code: requiresThread ? 'QUOTED_THREAD_INCOMPLETE' : 'QUOTED_POST_INCOMPLETE',
            message: detail.error?.message || `Quoted post ${parent.quote_tweet_id} could not be fully verified.`,
            technical_context: detail.error?.technical_context } };
        }
        parent.related_records = [quoted];
        if (completeThread) {
          for (const member of quoted.members) {
            const { article, related_records, article_preview_detected, quoted_thread_detected, ...tweet } = member;
            parent.related_records.push({ kind: 'tweet', ...tweet, thread_id: quoted.thread_id,
              is_thread_root: member.tweet_id === quoted.root_tweet_id });
            if (article) parent.related_records.push({ kind: 'article', ...article });
            if (related_records) parent.related_records.push(...related_records);
            delete member.article;
            delete member.related_records;
            delete member.article_preview_detected;
            delete member.quoted_thread_detected;
          }
        } else {
          if (quoted.article) parent.related_records.push({ kind: 'article', ...quoted.article });
          if (quoted.related_records) parent.related_records.push(...quoted.related_records);
          delete quoted.article;
          delete quoted.related_records;
        }
        delete parent.quoted_detail;
      }
      if (response!.ok && response!.data?.record?.kind === 'thread') {
        const record = response!.data.record;
        const verified: any[] = [];
        for (const member of record.members || []) {
          if (collector.cancelRequested) return { ok: false, error: { code: 'RUN_CANCELLED', message: 'Stopped during thread member verification.' } };
          const detail = await handleMessage({ type: 'EXTRACT_X_DETAIL', payload: {
            run_id, tweet_id: member.tweet_id, status_url: member.url, expect_thread: false,
            expect_article: member.article_preview_detected === true,
            expect_quoted_thread: member.quoted_thread_detected === true ||
              (member.tweet_id === tweet_id && message.payload?.expect_quoted_thread === true),
          } });
          const item = detail.ok ? detail.data?.record : undefined;
          if (!item || item.tweet_id !== member.tweet_id || item.content_state !== 'complete' ||
              item.author_handle?.toLowerCase() !== record.author_handle?.toLowerCase()) {
            if (detail.error?.code === 'RUN_CANCELLED') return detail;
            const reason = detail.error
              ? `${detail.error.code}: ${detail.error.message}`
              : `returned tweet ${item?.tweet_id || 'missing'}, author ${item?.author_handle || 'missing'}, content_state=${item?.content_state || 'missing'}`;
            return { ok: false, error: { code: 'THREAD_MEMBER_INCOMPLETE',
              message: `Thread ${record.thread_id} member ${member.tweet_id} could not be verified: ${reason}`,
              technical_context: detail.error?.technical_context } };
          } else {
            verified.push({ ...member, ...item, text: item.clean_text, verification: 'observed', detail_checked_at: new Date().toISOString() });
          }
        }
        const complete = record.coverage?.source_end_observed && verified.length > 1;
        record.members = verified;
        record.coverage_state = complete ? 'complete' : 'partial';
        record.coverage = { ...record.coverage, member_detail_verified: true,
          reason: complete ? 'Authored prefix retained across viewport traversal, settled at source bottom, and each member verified on its canonical page.' :
            'No verified source end or fewer than two authored members.' };
      }
      return response!;
    }

    case 'X_CHALLENGE': {
      const payload = message.payload;
      if (typeof chrome !== 'undefined' && chrome.storage?.local) {
        await chrome.storage.local.set({
          x_challenge_state: {
            ...payload,
            reported_at: Date.now(),
          },
        });
      }
      return { ok: true, data: payload };
    }

    case 'X_STATUS': {
      if (typeof chrome !== 'undefined' && chrome.storage?.local) {
        const stored = await chrome.storage.local.get(['x_challenge_state', 'x_collection_state']);
        return { ok: true, data: stored };
      }
      return { ok: true, data: {} };
    }

    default:
      return {
        ok: false,
        error: { code: 'UNKNOWN_MESSAGE_TYPE', message: `Unknown message type: ${(message as any).type}` },
      };
  }
}

// Module evaluation also covers service-worker resurrection without browser startup.
if (typeof chrome !== 'undefined' && chrome.runtime?.id && chrome.storage?.local) {
  // Startup order matters: finalize scrapes that already finished (their reply
  // channel died with the previous worker) BEFORE recovery can decide a run is
  // merely interrupted and start collecting it a second time.
  void (async () => {
    await drainPendingXMisses().catch(error => cacheEmergencyError({source:'worker',message:error.message,timestamp:new Date().toISOString()}));
    await drainPendingXCaptureErrors().catch(error => cacheEmergencyError({source:'worker',message:error.message,timestamp:new Date().toISOString()}));
    await drainPendingXFinalResults().catch(error => cacheEmergencyError({source:'worker',message:error.message,timestamp:new Date().toISOString()}));
    await recoverInterruptedXCollectors().catch(error => cacheEmergencyError({source:'worker',message:error.message,timestamp:new Date().toISOString()}));
  })();
}
