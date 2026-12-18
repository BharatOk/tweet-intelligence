import { useCallback, useEffect, useRef, useState } from 'react';
import { defaultApiClient, SystemStatusData, ChannelItem } from '../api';
import { computeConnectionState, ConnectionState, RunControlAck, reconcileBusySnapshot } from './state';
import { readAllChannels } from './channel-list';
import { retrySource } from './retry-source';
import { defaultOutbox } from '../outbox';

/**
 * One shell controller for both entry points (`app.html` and the popup).
 *
 * Before this file, `app.tsx` and `popup.tsx` each carried their own copy of
 * status polling, channel polling, the re-entrancy guards, the stale-response
 * counters, the run controls and the error string - roughly 200 duplicated
 * lines. Every new view was one omission away from the race those guards exist
 * to prevent, and the two shells could disagree about Core's state.
 *
 * The rules owned here, once:
 *  1. Polling. One owner, one guard pair, one interval table.
 *  2. Connection. `coreReady` is the only gate a view may use.
 *  3. Errors. One structured `AppError`; the API's `{code, message, retryable,
 *     action}` is no longer collapsed to a string at the component boundary.
 */

/** A failure the user can act on, carrying what the backend already computed. */
export interface AppError {
  code: string;
  message: string;
  retryable: boolean;
  action?: string;
}

const OFFLINE_ACTION = 'Start or check the backend core service on 127.0.0.1:3010.';

/**
 * Normalise anything thrown or returned by the API into one shape.
 *
 * The backend computes `retryable` and `action` for every failure; every shell
 * `catch` used to drop them and keep only `message`, which is why the UI could
 * say "could not retry this source" without ever telling him what to do.
 */
export function toAppError(error: unknown, fallbackCode: string, fallbackMessage: string): AppError {
  if (error && typeof error === 'object') {
    const candidate = error as Record<string, unknown>;
    const message = typeof candidate.message === 'string' && candidate.message.trim()
      ? candidate.message
      : fallbackMessage;
    return {
      code: typeof candidate.code === 'string' && candidate.code.trim() ? candidate.code : fallbackCode,
      message,
      retryable: typeof candidate.retryable === 'boolean' ? candidate.retryable : false,
      action: typeof candidate.action === 'string' && candidate.action.trim() ? candidate.action : undefined,
    };
  }
  if (typeof error === 'string' && error.trim()) {
    return { code: fallbackCode, message: error, retryable: false };
  }
  return { code: fallbackCode, message: fallbackMessage, retryable: false };
}

export interface ShellController {
  status: SystemStatusData | null;
  isOffline: boolean;
  connectionState: ConnectionState;
  /** The only connection gate a view may use: Core answered inside the freshness window. */
  coreReady: boolean;
  /**
   * Core answered at all, even if that answer is now stale. Read-only views use
   * this: a stale *status snapshot* means the poll has not refreshed yet, not
   * that Core is down, so a Library search must neither be disabled nor
   * restarted because of it.
   */
  coreReachable: boolean;
  lastSnapshotTime: number | null;
  now: number;
  channels: ChannelItem[];
  isLoadingChannels: boolean;
  channelLoadError: string | null;
  fetchStatus: () => Promise<void>;
  fetchChannels: () => Promise<void>;
  isStartingRun: boolean;
  actionError: AppError | null;
  clearActionError: () => void;
  handleRunNow: () => Promise<void>;
  handlePauseRun: () => Promise<void>;
  /** Optional run id: a self-paused X run may be buried behind a newer active run. */
  handleResumeRun: (runId?: string) => Promise<void>;
  /** OF-184: Run now coalesced into a paused X run; this is the run Resume must continue. */
  pausedXRunId: string | null;
  handleRetrySourceError: (source: string, itemUrl?: string, errorCode?: string) => Promise<void>;
  retryingSources: string[];
}

export interface ShellOptions {
  /** Channel polling interval, or null for "load once" (the full app loads on demand). */
  channelPollMs?: number | null;
}

export function useShellController(options: ShellOptions = {}): ShellController {
  const channelPollMs = options.channelPollMs ?? null;

  const [status, setStatus] = useState<SystemStatusData | null>(null);
  const [isOffline, setIsOffline] = useState(false);
  const [lastSnapshotTime, setLastSnapshotTime] = useState<number | null>(null);
  const [now, setNow] = useState<number>(Date.now());
  const [channels, setChannels] = useState<ChannelItem[]>([]);
  const [isLoadingChannels, setIsLoadingChannels] = useState(true);
  const [channelLoadError, setChannelLoadError] = useState<string | null>(null);
  const [isStartingRun, setIsStartingRun] = useState(false);
  const [actionError, setActionError] = useState<AppError | null>(null);
  const [pausedXRunId, setPausedXRunId] = useState<string | null>(null);
  const [retryingSources, setRetryingSources] = useState<string[]>([]);

  const statusRequest = useRef(0);
  const channelRequest = useRef(0);
  const statusReading = useRef(false);
  const channelsReading = useRef(false);
  const deliveryRetryError = useRef(false);
  const retryingSourcesRef = useRef(new Set<string>());
  const acknowledgedControl = useRef<RunControlAck | null>(null);
  const lastWakeAttemptMs = useRef(0);

  // Any request still in flight when the shell unmounts must not write state.
  useEffect(() => () => { statusRequest.current++; channelRequest.current++; }, []);

  const fetchStatus = useCallback(async () => {
    const request = ++statusRequest.current;
    statusReading.current = true;
    // Wave 11 P1-2: when the Go core is asleep (0.0 MB idle), wake it once via
    // the native host (START_BACKEND) with a 15s cooldown so a persistently
    // offline core can never loop, show progress, and re-poll shortly after.
    const wakeCoreOnce = () => {
      const now = Date.now();
      if (now - lastWakeAttemptMs.current < 15000) return;
      lastWakeAttemptMs.current = now;
      setActionError({ code: 'WAKING_CORE', message: 'Waking Core...', retryable: true, action: OFFLINE_ACTION });
      try {
        void chrome?.runtime?.sendMessage({ type: 'START_BACKEND' }).catch(() => {});
      } catch { /* extension messaging unavailable (tests/native) */ }
      setTimeout(() => { void fetchStatus(); }, 600);
    };
    try {
      const res = await defaultApiClient.getStatus();
      if (request !== statusRequest.current) return;
      if (!res.ok || !res.data) {
        setIsOffline(true);
        wakeCoreOnce();
        return;
      }
      // A busy snapshot retains older counters; it must not undo a newer control ACK.
      const reconciled = reconcileBusySnapshot(res.data, acknowledgedControl.current);
      if (reconciled !== res.data) {
        setStatus(reconciled);
      } else {
        acknowledgedControl.current = null;
        setStatus(res.data);
      }
      const xErrors = res.data.sources?.x?.errors;
      if (
        deliveryRetryError.current &&
        Array.isArray(xErrors) &&
        !xErrors.some(e => ['DB_COMMIT_FAILED', 'X_BATCH_QUEUED'].includes(e.code)) &&
        await defaultOutbox.count().catch(() => null) === 0 &&
        request === statusRequest.current
      ) {
        deliveryRetryError.current = false;
        setActionError(null);
      }
      setIsOffline(false);
      setLastSnapshotTime(Date.now());
      setActionError((prev) => (prev?.code === 'WAKING_CORE' ? null : prev));
    } catch {
      if (request === statusRequest.current) {
        setIsOffline(true);
        wakeCoreOnce();
      }
    } finally {
      if (request === statusRequest.current) statusReading.current = false;
    }
  }, []);

  const fetchChannels = useCallback(async () => {
    const request = ++channelRequest.current;
    channelsReading.current = true;
    setIsLoadingChannels(true);
    try {
      const list = await readAllChannels(defaultApiClient);
      if (request !== channelRequest.current) return;
      setChannels(list);
      setChannelLoadError(null);
    } catch (error: unknown) {
      if (request === channelRequest.current) {
        setChannelLoadError(toAppError(error, 'CHANNELS_UNAVAILABLE', 'Could not load tracked channels.').message);
      }
    } finally {
      if (request === channelRequest.current) {
        channelsReading.current = false;
        setIsLoadingChannels(false);
      }
    }
  }, []);

  // Status, freshness clock, and refresh-on-return. One owner, one guard.
  useEffect(() => {
    void fetchStatus();
    void fetchChannels();

    const refreshOnReturn = () => {
      if (typeof document !== 'undefined' && document.hidden) return;
      setNow(Date.now());
      void fetchStatus();
    };
    document.addEventListener('visibilitychange', refreshOnReturn);
    window.addEventListener('focus', refreshOnReturn);

    const statusInterval = setInterval(() => {
      if (typeof document !== 'undefined' && document.hidden) return;
      if (!statusReading.current) void fetchStatus();
    }, 5000);
    const clock = setInterval(() => {
      if (typeof document !== 'undefined' && document.hidden) return;
      setNow(Date.now());
    }, 1000);

    return () => {
      document.removeEventListener('visibilitychange', refreshOnReturn);
      window.removeEventListener('focus', refreshOnReturn);
      clearInterval(statusInterval);
      clearInterval(clock);
    };
  }, [fetchStatus, fetchChannels]);

  useEffect(() => {
    if (!channelPollMs) return;
    const onVisible = () => {
      if (typeof document !== 'undefined' && !document.hidden && !channelsReading.current) {
        void fetchChannels();
      }
    };
    const interval = setInterval(() => {
      if (typeof document !== 'undefined' && document.hidden) return;
      if (!channelsReading.current) void fetchChannels();
    }, channelPollMs);
    document.addEventListener('visibilitychange', onVisible);
    return () => {
      clearInterval(interval);
      document.removeEventListener('visibilitychange', onVisible);
    };
  }, [channelPollMs, fetchChannels]);

  const connectionState = computeConnectionState(isOffline, lastSnapshotTime, now);
  // One rule for every view. Library used `!== 'offline'` while Settings used
  // `=== 'connected'`, so the same Core state produced a live screen in one tab
  // and a disabled one in another (OF-039). The two capabilities are now named
  // and owned here instead of chosen per view: `coreReady` gates actions that
  // need a live control channel; `coreReachable` gates read-only queries.
  const coreReady = connectionState === 'connected';
  const coreReachable = connectionState !== 'offline';

  const clearActionError = useCallback(() => setActionError(null), []);

  const handleRunNow = useCallback(async () => {
    setIsStartingRun(true);
    deliveryRetryError.current = false;
    setActionError(null);
    try {
      if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) {
        // D-130: Standalone localhost Dashboard mode (no browser extension required).
        // Trigger cloud X sync, YouTube sync, and LinkedIn sync directly over loopback HTTP.
        const tasks: Array<Promise<any>> = [];
        if (typeof (defaultApiClient as any).syncXCloud === 'function') tasks.push((defaultApiClient as any).syncXCloud());
        if (typeof (defaultApiClient as any).syncYoutubeNow === 'function') tasks.push((defaultApiClient as any).syncYoutubeNow());
        if (typeof (defaultApiClient as any).syncLinkedInNow === 'function') tasks.push((defaultApiClient as any).syncLinkedInNow());
        if (tasks.length === 0) {
          throw { code: 'CORE_SYNC_UNAVAILABLE', message: 'Direct HTTP sync client is unavailable.' };
        }
        const settled = await Promise.allSettled(tasks);
        const anyOk = settled.some((r) => r.status === 'fulfilled' && r.value?.ok);
        if (!anyOk) {
          const firstErr = settled.find((r) => r.status === 'fulfilled' && !r.value?.ok) as PromiseFulfilledResult<any> | undefined;
          throw firstErr?.value?.error ?? { code: 'RUN_START_FAILED', message: 'Could not sync X, YouTube, or LinkedIn from local Core.' };
        }
        setPausedXRunId(null);
        await fetchStatus();
        return;
      }
      const response = await new Promise<any>((resolve) => {
        chrome.runtime.sendMessage({ type: 'RUN_NOW', payload: { source: 'all' } }, (result: any) => {
          const runtimeError = chrome.runtime.lastError;
          resolve(runtimeError
            ? { ok: false, error: { code: 'WORKER_UNAVAILABLE', message: runtimeError.message || 'The extension worker did not respond.' } }
            : result);
        });
      });
      if (!response?.ok) {
        throw response?.error ?? { message: 'The extension worker did not confirm that both source runs started.' };
      }
      // OF-184: Run now can coalesce into a self-paused X run and capture
      // nothing. Surface the explicit Resume path instead of leaving a plain
      // success with no visible way out of the paused state.
      const xResult = response?.data?.sources?.x;
      if (xResult?.needs_explicit_resume === true && typeof xResult.run_id === 'string') {
        setPausedXRunId(xResult.run_id);
        setActionError({
          code: 'X_RUN_NEEDS_RESUME',
          message: 'X collection is paused — Run now did not collect anything. Use Resume to continue it.',
          retryable: false,
          action: 'Resume X collection',
        });
      } else {
        setPausedXRunId(null);
      }
      await fetchStatus();
    } catch (error: unknown) {
      setActionError(toAppError(error, 'RUN_START_FAILED', 'Could not start X and YouTube collection.'));
    } finally {
      setIsStartingRun(false);
    }
  }, [fetchStatus]);

  const handleRunControl = useCallback(async (type: 'PAUSE_RUN' | 'RESUME_RUN', runIdOverride?: string) => {
    // A paused X run can be buried behind a newer active run, so callers may
    // pass the exact run id to resume (OF-184).
    const runId = runIdOverride || status?.active_run?.run_id;
    if (!runId) return;
    deliveryRetryError.current = false;
    setActionError(null);
    try {
      if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) {
        // D-130: Standalone localhost mode — control Core run directly via loopback HTTP.
        const response = type === 'PAUSE_RUN'
          ? await defaultApiClient.pauseRun(runId)
          : await defaultApiClient.resumeRun(runId);
        if (!response?.ok) {
          throw response?.error ?? { message: 'Core did not acknowledge this run action.' };
        }
        const ackStatus = response.data?.status;
        if (ackStatus === 'running' || ackStatus === 'paused') {
          acknowledgedControl.current = { runId, status: ackStatus };
          setStatus(previous => previous?.active_run?.run_id === runId
            ? { ...previous, active_run: { ...previous.active_run, status: ackStatus } } : previous);
          if (type === 'RESUME_RUN') setPausedXRunId(null);
        }
        await fetchStatus();
        return;
      }
      const response = await chrome.runtime.sendMessage({ type, payload: { run_id: runId } });
      if (!response?.ok) {
        throw response?.error ?? { message: 'The collector did not acknowledge this action.' };
      }
      const ackStatus = response.data?.status;
      if (response.data?.run_id === runId && (ackStatus === 'running' || ackStatus === 'paused')) {
        acknowledgedControl.current = { runId, status: ackStatus };
        setStatus(previous => previous?.active_run?.run_id === runId
          ? { ...previous, active_run: { ...previous.active_run, status: ackStatus } } : previous);
        // Any acknowledged Resume ends the pause, including the no-live-collector
        // path whose reply has no `status` field.
        if (type === 'RESUME_RUN') setPausedXRunId(null);
      }
      await fetchStatus();
    } catch (error: unknown) {
      setActionError(toAppError(error, 'RUN_CONTROL_FAILED', 'Could not change the run state.'));
    }
  }, [status?.active_run?.run_id, fetchStatus]);

  const handleRetrySourceError = useCallback(async (source: string, itemUrl?: string, errorCode?: string) => {
    if (retryingSourcesRef.current.has(source)) return;
    retryingSourcesRef.current.add(source);
    setRetryingSources([...retryingSourcesRef.current]);
    deliveryRetryError.current = false;
    setActionError(null);
    try {
      const response = await retrySource(defaultApiClient, source, itemUrl, errorCode);
      if (response.ok && response.data?.errors?.length) {
        throw { code: 'SOURCE_RETRY_INCOMPLETE', message: response.data.errors.join('; ') };
      }
      if (!response.ok) {
        throw response.error ?? { message: 'Could not retry this source.' };
      }
      await fetchStatus();
    } catch (error: unknown) {
      deliveryRetryError.current = ['DB_COMMIT_FAILED', 'X_BATCH_QUEUED'].includes(errorCode || '');
      setActionError(toAppError(error, 'SOURCE_RETRY_FAILED', 'Could not retry this source.'));
    } finally {
      retryingSourcesRef.current.delete(source);
      setRetryingSources([...retryingSourcesRef.current]);
    }
  }, [fetchStatus]);

  return {
    status,
    isOffline,
    connectionState,
    coreReady,
    coreReachable,
    lastSnapshotTime,
    now,
    channels,
    isLoadingChannels,
    channelLoadError,
    fetchStatus,
    fetchChannels,
    isStartingRun,
    actionError,
    clearActionError,
    handleRunNow,
    handlePauseRun: useCallback(() => handleRunControl('PAUSE_RUN'), [handleRunControl]),
    handleResumeRun: useCallback((runId?: string) => handleRunControl('RESUME_RUN', runId), [handleRunControl]),
    pausedXRunId,
    handleRetrySourceError,
    retryingSources,
  };
}

/** The offline action every shell shows, so both entry points say the same thing. */
export const OFFLINE_ACTION_HINT = OFFLINE_ACTION;
