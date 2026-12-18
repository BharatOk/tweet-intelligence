/**
 * DiagnosticsView component.
 * Displays core connection, DB status, outbox size, free disk, last backup,
 * recent error logs, "Export diagnostics" action, and backend start guidance.
 */

import React, { useState, useEffect, useRef } from 'react';
import { Activity, Download, Terminal, RefreshCw, CheckCircle, XCircle } from 'lucide-react';
import { ApiClient, DiagnosticActiveRun, DiagnosticsData, SystemStatusData } from '../../api';
import { defaultOutbox } from '../../outbox';
import { EmergencyErrorPayload, XLiveActivity, X_LIVE_ACTIVITY_STORAGE_KEY } from '../../messages';
import { formatFriendlyDate } from '../state';

interface DiagnosticsViewProps {
  api: ApiClient;
  runs: Record<string, { run_id: string; status?: string }>;
  onCoreReady?: () => Promise<void>;
  coreConnected?: boolean;
}

export interface DiagnosticRunRow {
  run_id: string;
  source: string;
  active: boolean;
  trackedStatus?: string;
}

export function mergeDiagnosticRunRows(
  activeRuns: DiagnosticActiveRun[],
  trackedRuns: Record<string, { run_id: string; status?: string }>,
  latestRuns: DiagnosticActiveRun[] = []
): DiagnosticRunRow[] {
  const rows = new Map<string, DiagnosticRunRow>();
  for (const run of activeRuns) {
    rows.set(run.run_id, { run_id: run.run_id, source: run.source, active: run.status === 'running' || run.status === 'paused' });
  }
  for (const run of latestRuns) {
    if (!rows.has(run.run_id)) rows.set(run.run_id, {run_id: run.run_id, source: run.source, active: false, trackedStatus: run.status});
  }
  for (const [source, run] of Object.entries(trackedRuns)) {
    if (!rows.has(run.run_id) && !latestRuns.some(latest => latest.source === source || latest.source === 'all')) {
      rows.set(run.run_id, { run_id: run.run_id, source, active: false, trackedStatus: run.status });
    }
  }
  return Array.from(rows.values());
}

export function formatErrorTimestamp(timestamp: string | null | undefined): string {
  return timestamp ? formatFriendlyDate(timestamp) : 'Time unavailable';
}

export const DiagnosticsView: React.FC<DiagnosticsViewProps> = ({ api, runs, onCoreReady, coreConnected }) => {
  const [diagnosticReport, setDiagnosticReport] = useState<DiagnosticsData | null>(null);
  const [status, setStatus] = useState<SystemStatusData | null>(null);
  const [outboxCount, setOutboxCount] = useState<number | null>(null);
  const [outboxReadError, setOutboxReadError] = useState<string | null>(null);
  const [errorReadError, setErrorReadError] = useState<string | null>(null);
  const [errorSource, setErrorSource] = useState<'all' | 'x' | 'youtube' | 'llm' | 'media' | 'core'>('all');
  const [errorTotal, setErrorTotal] = useState(0);
  const [errorHasMore, setErrorHasMore] = useState(false);
  const checkRequest = useRef(0);
  useEffect(() => () => { checkRequest.current++; }, []);
  const [recentErrors, setRecentErrors] = useState<any[]>([]);
  const [isChecking, setIsChecking] = useState<boolean>(false);
  const [isStartingBackend, setIsStartingBackend] = useState<boolean>(false);
  const [isCoreOnline, setIsCoreOnline] = useState<boolean>(false);
  const [exportMessage, setExportMessage] = useState<string | null>(null);
  const [backendStartMessage, setBackendStartMessage] = useState<string | null>(null);
  const [runDetails, setRunDetails] = useState<Record<string, any>>({});
  const [runMessage, setRunMessage] = useState<string | null>(null);
  const [pendingCancelRunId, setPendingCancelRunId] = useState<string | null>(null);
  const [runRefreshError, setRunRefreshError] = useState<string | null>(null);
  const [activeRuns, setActiveRuns] = useState<DiagnosticActiveRun[]>([]);
  const [latestRuns, setLatestRuns] = useState<DiagnosticActiveRun[]>([]);
  const [refreshEpoch, setRefreshEpoch] = useState(0);
  const [emergencyError, setEmergencyError] = useState<EmergencyErrorPayload | null>(null);
  const [xActivity, setXActivity] = useState<XLiveActivity | null>(null);
  useEffect(() => {
    if (typeof chrome === 'undefined' || !chrome.storage?.local) return;
    let active = true;
    void chrome.storage.local.get([X_LIVE_ACTIVITY_STORAGE_KEY, 'emergency_error']).then((stored: any) => {
      if (active) {
        setXActivity(stored[X_LIVE_ACTIVITY_STORAGE_KEY] || null);
        setEmergencyError(stored.emergency_error || null);
      }
    }).catch(() => { if (active) setXActivity(null); });
    const listener = (changes: any, area: string) => {
      if (area === 'local' && changes.emergency_error) setEmergencyError(changes.emergency_error.newValue || null);
      if (area === 'local' && changes[X_LIVE_ACTIVITY_STORAGE_KEY]) setXActivity(changes[X_LIVE_ACTIVITY_STORAGE_KEY].newValue || null);
    };
    chrome.storage.onChanged?.addListener(listener);
    return () => { active = false; chrome.storage.onChanged?.removeListener(listener); };
  }, []);
  const [isIndexing, setIsIndexing] = useState(false);
  const [indexingMessage, setIndexingMessage] = useState<string | null>(null);

  const retryMissingEmbeddings = async () => {
    setIsIndexing(true);
    setIndexingMessage(null);
    try {
      const result = await api.retryMissingEmbeddings();
      if (!result.ok || !result.data) throw new Error(result.error?.message || 'Could not retry indexing.');
      const errors = result.data.errors || [];
      setIndexingMessage(`Indexed ${result.data.total_backfilled} saved items.${errors.length ? ` Still unavailable: ${errors.join('; ')}` : ' No indexing failures reported.'}`);
      await runDiagnosticsCheck();
      setRefreshEpoch(epoch => epoch + 1);
      await onCoreReady?.();
    } catch (error: any) {
      setIndexingMessage(error?.message || 'Could not retry indexing. Saved source text is preserved.');
    } finally {
      setIsIndexing(false);
    }
  };

  const terminalRunCacheRef = useRef<Record<string, any>>({});

  useEffect(() => {
    const TERMINAL_STATUSES = new Set(['success', 'completed', 'partial', 'failed', 'cancelled', 'interrupted']);
    let active = true;
    let refreshing = false;
    let timer: number | undefined;

    const scheduleNext = (hasActiveRuns: boolean) => {
      if (!active) return;
      if (timer !== undefined) window.clearTimeout(timer);
      timer = window.setTimeout(() => { void refreshRuns(true); }, hasActiveRuns ? 2000 : 15000);
    };

    const refreshRuns = async (isPoll: boolean) => {
      if (!active || refreshing) return;
      if (isPoll && typeof document !== 'undefined' && document.hidden) {
        scheduleNext(false);
        return;
      }
      refreshing = true;
      let hasActive = false;
      try {
        const diagnostics = await api.getDiagnostics();
        if (!active) return;
        setDiagnosticReport(diagnostics.ok && diagnostics.data ? diagnostics.data : null);
        const currentActiveRuns = diagnostics.ok && diagnostics.data?.active_runs || [];
        if (diagnostics.ok && diagnostics.data) setActiveRuns(currentActiveRuns);
        const currentLatestRuns = diagnostics.ok && diagnostics.data?.latest_runs || [];
        if (diagnostics.ok && diagnostics.data) setLatestRuns(currentLatestRuns);
        setRunRefreshError(diagnostics.ok && diagnostics.data ? null : diagnostics.error?.message || 'Run list unavailable; showing last known runs.');
        hasActive = currentActiveRuns.length > 0;

        const rows = mergeDiagnosticRunRows(currentActiveRuns, runs, currentLatestRuns);
        const rowsToFetch = rows.filter((run) => run.active || !terminalRunCacheRef.current[run.run_id]);
        const results = await Promise.all(
          rowsToFetch.map(async (run) => [run.run_id, await api.getRun(run.run_id), run.active] as const)
        );
        if (!active) return;
        setRunDetails((previous) => {
          const next = { ...previous };
          for (const run of rows) {
            if (!run.active && terminalRunCacheRef.current[run.run_id] && !next[run.run_id]) {
              next[run.run_id] = terminalRunCacheRef.current[run.run_id];
            }
          }
          for (const [runId, result, isActiveRow] of results) {
            if (result.ok && result.data) {
              next[runId] = result.data;
              if (!isActiveRow && TERMINAL_STATUSES.has(String(result.data.status || ''))) {
                terminalRunCacheRef.current[runId] = result.data;
              }
            } else {
              next[runId] = {
                run_id: runId,
                status: 'unavailable',
                last_verified_status: previous[runId]?.status === 'unavailable' ? previous[runId]?.last_verified_status : previous[runId]?.status,
                errors: [result.error?.message || 'Could not read this run.'],
              };
            }
          }
          return next;
        });
      } finally {
        refreshing = false;
        scheduleNext(hasActive);
      }
    };

    const onVisibility = () => {
      if (typeof document !== 'undefined' && !document.hidden) {
        void refreshRuns(false);
      }
    };
    if (typeof document !== 'undefined') {
      document.addEventListener('visibilitychange', onVisibility);
    }
    void refreshRuns(false);
    return () => {
      active = false;
      if (timer !== undefined) window.clearTimeout(timer);
      if (typeof document !== 'undefined') {
        document.removeEventListener('visibilitychange', onVisibility);
      }
    };
  }, [api, runs, refreshEpoch]);

  useEffect(() => {
    if (!pendingCancelRunId) return;
    const receipt = runDetails[pendingCancelRunId];
    if ((receipt?.status === 'interrupted' || receipt?.status === 'cancelled') && receipt.stop_reason === 'user_cancelled') {
      setRunMessage(`Run ${pendingCancelRunId} interrupted. Recorded Stop was reconciled.`);
      setPendingCancelRunId(null);
    }
  }, [pendingCancelRunId, runDetails]);

  const cancelTrackedRun = async (runId: string) => {
    setRunMessage(null);
    setPendingCancelRunId(null);
    if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) {
      // D-130: Standalone localhost mode — cancel run directly via Core HTTP API.
      try {
        const res = await api.cancelRun(runId);
        if (res.ok) {
          setRunMessage(`Run ${runId} interrupted.`);
          setRefreshEpoch(epoch => epoch + 1);
        } else {
          setRunMessage(res.error?.message || `Could not cancel ${runId}.`);
        }
      } catch (err: any) {
        setRunMessage(err?.message || `Could not cancel ${runId}.`);
      }
      return;
    }
    chrome.runtime.sendMessage({ type: 'CANCEL_RUN', payload: { run_id: runId } }, (response: any) => {
      const runtimeError = chrome.runtime.lastError;
      if (runtimeError) {
        setRunMessage(`Could not stop ${runId}: ${runtimeError.message || 'extension worker did not respond.'}`);
      } else if (!response?.ok) {
        if (response?.data?.stop_intent_retained) setPendingCancelRunId(runId);
        const collectorNote = response?.data?.collector_stop_acknowledged
          ? ` The X collector acknowledged Stop, but the backend run was not marked interrupted.${response.data?.stop_intent_retained ? ' Stop is recorded in this browser and will be retried when Core is available.' : ' Stop could not be retained across a browser restart; retry while this browser is open.'}`
          : '';
        setRunMessage(`${response?.error?.message || `Could not cancel ${runId}.`}${collectorNote}`);
      } else if (response.data?.backend_cancelled && response.data?.collector_stop_acknowledged) {
        setRunMessage(`Run ${runId} interrupted and X collector acknowledged Stop.`);
      } else if (response.data?.backend_cancelled) {
        setRunMessage(response.data?.source === 'youtube'
          ? `Run ${runId} interrupted.`
          : `Run ${runId} marked interrupted, but no X collector acknowledged Stop.`);
      } else {
        setRunMessage(`Run ${runId} was already terminal; no collector Stop was sent.`);
      }
    });
  };

  const runDiagnosticsCheck = async () => {
    const request = ++checkRequest.current;
    const current = () => request === checkRequest.current;
    setIsChecking(true);
    // Each result owns its indicator. A failed or blocked local IndexedDB read
    // cannot discard successful server status or error-log reads.
    const statusCheck = Promise.resolve().then(() => api.getStatus()).then(result => {
        if (!current()) return;
        if (result.ok && result.data) {
          setStatus(result.data);
          setIsCoreOnline(true);
        } else setIsCoreOnline(false);
      }).catch(() => { if (current()) setIsCoreOnline(false); });
    void Promise.resolve().then(() => defaultOutbox.count()).then(count => {
        if (!current()) return;
        setOutboxCount(count);
        setOutboxReadError(null);
      }).catch(() => {
        if (!current()) return;
        setOutboxCount(null);
        setOutboxReadError('Local queued-delivery count unavailable.');
      });
    const isFacetFilter = errorSource === 'llm' || errorSource === 'media' || errorSource === 'core';
    const errorsCheck = Promise.resolve()
      .then(() => (
        isFacetFilter
          ? api.getErrorLog(undefined, 100, 20, { facet: errorSource })
          : api.getErrorLog(errorSource === 'all' ? undefined : errorSource)
      ))
      .then(result => {
        if (!current()) return;
        if (result.ok && result.data) {
          setRecentErrors(result.data.items || []);
          setErrorTotal(result.data.total);
          setErrorHasMore(result.data.has_more);
          setErrorReadError(null);
        } else {
          setRecentErrors([]);
          setErrorTotal(0);
          setErrorHasMore(false);
          setErrorReadError(result.error?.message || 'Could not read recent run errors.');
        }
      }).catch(() => { if (current()) setErrorReadError('Could not read recent run errors.'); });
    await Promise.all([statusCheck, errorsCheck]);
    if (current()) setIsChecking(false);
  };

  useEffect(() => {
    void runDiagnosticsCheck();
  }, [coreConnected, errorSource]);

  const handleStartBackend = async () => {
    setIsStartingBackend(true);
    setBackendStartMessage(null);
    try {
      if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) {
        // D-130: Standalone localhost mode — wake ti-core directly via ti-bridge POST /v1/wake.
        const woke = typeof (api as any).wakeBackend === 'function' ? await (api as any).wakeBackend() : false;
        const health = await api.getHealth();
        if (!health.ok) {
          throw new Error(woke
            ? 'Core wake was accepted, but the health check did not pass yet. Retry in a moment.'
            : 'Could not reach ti-bridge on 127.0.0.1:3011 to wake Core. Verify \\TweetIntelBridge is running.');
        }
        setBackendStartMessage('Tweet Intelligence core is ready.');
        await runDiagnosticsCheck();
        await onCoreReady?.();
        setRefreshEpoch(epoch => epoch + 1);
        return;
      }

      const response: any = await new Promise((resolve, reject) => {
        chrome.runtime.sendMessage({ type: 'START_BACKEND' }, (result: any) => {
          const lastError = chrome.runtime.lastError;
          if (lastError) {
            reject(new Error(lastError.message || 'The extension service worker did not respond.'));
          } else {
            resolve(result);
          }
        });
      });

      if (!response?.ok) {
        throw new Error(response?.error?.message || 'The backend launcher did not start successfully.');
      }

      const health = await api.getHealth();
      if (!health.ok) {
        throw new Error('The launcher returned, but the core health check failed. Check data\\errors.log and retry.');
      }

      setBackendStartMessage(response.data?.message || 'Tweet Intelligence core is ready.');
      await runDiagnosticsCheck();
      await onCoreReady?.();
      setRefreshEpoch(epoch => epoch + 1);
    } catch (error: any) {
      setBackendStartMessage(error?.message || 'Could not start Tweet Intelligence core. Check the installation and retry.');
    } finally {
      setIsStartingBackend(false);
    }
  };

  const handleExportDiagnostics = () => {
    const report = {
      timestamp: new Date().toISOString(),
      core_online: isCoreOnline,
      core_diagnostics: diagnosticReport,
      outbox_pending_count: outboxCount,
      outbox_read_error: outboxReadError,
      recent_errors_read_error: errorReadError,
      browser_emergency_error: emergencyError,

      browser_environment: {
        userAgent: typeof navigator !== 'undefined' ? navigator.userAgent : '',
        language: typeof navigator !== 'undefined' ? navigator.language : '',
      },
    };

    const blob = new Blob([JSON.stringify(report, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `tweet-intelligence-diagnostics-${Date.now()}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    setExportMessage('Diagnostics download requested.');
    setTimeout(() => setExportMessage(null), 4000);
  };

  const formatBytes = (bytes: number): string => {
    if (!bytes || bytes <= 0) return '0 B';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    const idx = Math.floor(Math.log(bytes) / Math.log(1024));
    return `${(bytes / Math.pow(1024, idx)).toFixed(2)} ${units[idx]}`;
  };

  // Cached controls are a fallback when the owner cannot answer, not an
  // additional authority that can resurrect a superseded local run.
  const locallyKnownActive = (diagnosticReport ? [] : Object.entries(runs))
    .filter(([source, tracked]) => !latestRuns.some(latest => latest.run_id !== tracked.run_id && (latest.source === source || latest.source === 'all')))
    .map(([source, tracked]) => {
    const detail = runDetails[tracked.run_id];
    const state = detail?.status === 'unavailable' ? detail.last_verified_status || tracked.status : detail?.status || tracked.status;
    return {run_id:tracked.run_id,source,status:state,relevant_date:detail?.relevant_date || "",started_at:detail?.started_at || null,finished_at:detail?.finished_at || null};
  }).filter(run => run.status === 'running' || run.status === 'paused');

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Activity size={20} style={{ color: 'var(--accent-light)' }} />
          <h2 style={{ fontSize: '18px', fontWeight: 600 }}>System Diagnostics</h2>
        </div>

        <div style={{ display: 'flex', gap: '8px' }}>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => { void runDiagnosticsCheck(); setRefreshEpoch(epoch => epoch + 1); }}
            disabled={isChecking}
          >
            <RefreshCw size={14} className={isChecking ? 'spin' : ''} />
            <span>Check Status</span>
          </button>

          <button
            type="button"
            className="btn btn-primary"
            onClick={handleExportDiagnostics}
          >
            <Download size={14} />
            <span>Export diagnostics</span>
          </button>
        </div>
      </div>

      {exportMessage && (
        <div style={{ fontSize: '12px', color: '#6EE7B7', padding: '8px 12px', backgroundColor: 'rgba(16, 185, 129, 0.1)', borderRadius: '6px' }}>
          {exportMessage}
        </div>
      )}

      {(activeRuns.length > 0 || latestRuns.length > 0 || Object.keys(runs).length > 0) && (
        <section className="ti-card" aria-label="Latest manual run progress">
          <h3 style={{ fontSize: '14px', fontWeight: 600 }}>Run progress</h3>
          {runMessage && <div role="status">{runMessage}</div>}
          {runRefreshError && <div role="status">Run list refresh unavailable: {runRefreshError}. Last known controls are retained.</div>}
          {mergeDiagnosticRunRows([...activeRuns, ...locallyKnownActive], runs, latestRuns).map((tracked) => {
            const run = runDetails[tracked.run_id] || {};
            const counts = run.counts || {};
            const statusValue = run.status || tracked.trackedStatus || 'starting';
            const errors = Array.isArray(run.errors) ? run.errors : [];
            return <div key={tracked.run_id} style={{ borderTop: '1px solid var(--border-subtle)', padding: '10px 0', fontSize: '12px' }}>
              <div><strong>{tracked.source === 'x' ? 'X' : tracked.source === 'youtube' ? 'YouTube' : tracked.source}</strong> · {tracked.run_id}</div>
              <div>Status: {statusValue === 'running' && run.coverage?.network_wait?.waiting ? 'Waiting for network — collection will resume automatically' : statusValue}</div>
              {tracked.source === 'x' && xActivity?.run_id === tracked.run_id && <div>{statusValue === 'running' ? 'Activity' : 'Last activity'}: {xActivity.stage}{xActivity.item_id && <> · Post: {xActivity.item_id}</>} · Updated: {formatFriendlyDate(xActivity.updated_at)}</div>}
              <div>Counts: {statusValue === 'unavailable' ? 'Unavailable' : Object.keys(counts).length > 0 ? Object.entries(counts).map(([key, value]) => `${key}: ${value}`).join(' · ') : 'No item counts recorded yet.'}</div>
              {run.retry_after && <div>Retry available after {formatFriendlyDate(run.retry_after)}</div>}
              {errors.map((error: any, index: number) => <div key={index} style={{ color: error?.resolved ? 'var(--text-secondary)' : 'var(--status-error)' }}>{error?.resolved && 'Resolved: '}{typeof error === 'string' ? error : error.message || JSON.stringify(error)}</div>)}
              {tracked.active && !['success','completed','partial','failed','cancelled','interrupted'].includes(statusValue) && <button type="button" className="btn btn-secondary" style={{ marginTop: '6px' }} onClick={() => void cancelTrackedRun(tracked.run_id)}>Stop this run</button>}
            </div>;
          })}
        </section>
      )}

      {/* Grid of Diagnostics Metrics */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '12px' }}>
        {/* Core Loopback Connection */}
        <div className="ti-card">
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Core API (127.0.0.1:3010)</span>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '4px' }}>
            {isCoreOnline ? (
              <>
                <CheckCircle size={18} style={{ color: 'var(--status-connected)' }} />
                <span style={{ fontSize: '15px', fontWeight: 600, color: 'var(--status-connected)' }}>
                  Connected
                </span>
              </>
            ) : (
              <>
                <XCircle size={18} style={{ color: 'var(--status-error)' }} />
                <span style={{ fontSize: '15px', fontWeight: 600, color: 'var(--status-error)' }}>
                  Offline
                </span>
              </>
            )}
          </div>
          {!isCoreOnline && (
            <button
              type="button"
              className="btn btn-secondary"
              style={{ marginTop: '8px', minHeight: '30px', fontSize: '11px' }}
              onClick={handleStartBackend}
              disabled={isStartingBackend}
            >
              {isStartingBackend ? <RefreshCw size={13} className="spin" /> : <Terminal size={13} />}
              <span>{isStartingBackend ? 'Starting…' : 'Start backend'}</span>
            </button>
          )}
          {backendStartMessage && (
            <div role="status" style={{ fontSize: '11px', color: isCoreOnline ? 'var(--status-connected)' : 'var(--status-error)', marginTop: '6px' }}>
              {backendStartMessage}
            </div>
          )}
        </div>

        {/* Database Status */}
        <div className="ti-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>SQLite Storage</span>
            {isCoreOnline && diagnosticReport?.embed_ready === false && (
              <span
                role="status"
                style={{
                  fontSize: '10px',
                  fontWeight: 600,
                  padding: '1px 6px',
                  borderRadius: '999px',
                  backgroundColor: 'rgba(245, 158, 11, 0.14)',
                  border: '1px solid #F59E0B',
                  color: '#FCD34D',
                }}
              >
                Embeddings not ready
              </span>
            )}
          </div>
          <div style={{ fontSize: '15px', fontWeight: 600, marginTop: '4px', textTransform: 'capitalize' }}>
            {isCoreOnline ? status?.db?.status || 'Unknown' : 'Unavailable'}
          </div>
          <span style={{ fontSize: '11px', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
            {status?.db?.path || 'data/ti.sqlite'}
          </span>
        </div>

        {/* IndexedDB Outbox Size */}
        <div className="ti-card">
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>IndexedDB Outbox Queue</span>
          <div style={{ fontSize: '20px', fontWeight: 700, fontFamily: 'var(--font-mono)', marginTop: '4px' }}>
            {outboxCount === null ? 'Unavailable' : `${outboxCount} batches`}
          </div>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            {outboxCount === null ? 'Queue count has not been verified.' : outboxCount === 0 ? 'No queued batches' : 'Pending loopback replay'}
          </span>
          {outboxReadError && <div role="alert">{outboxReadError}</div>}
        </div>

        {/* Free Disk Space */}
        <div className="ti-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Free Disk Space</span>
            {isCoreOnline && diagnosticReport?.disk_space?.status === 'low' && (
              <span
                role="status"
                style={{
                  fontSize: '10px',
                  fontWeight: 600,
                  padding: '1px 6px',
                  borderRadius: '999px',
                  backgroundColor: 'rgba(239, 68, 68, 0.14)',
                  border: '1px solid #EF4444',
                  color: '#FCA5A5',
                }}
              >
                Low disk space
              </span>
            )}
          </div>
          <div style={{ fontSize: '18px', fontWeight: 600, marginTop: '4px', fontFamily: 'var(--font-mono)' }}>
            {isCoreOnline && diagnosticReport?.disk_space?.free_bytes !== undefined ? formatBytes(diagnosticReport.disk_space.free_bytes) : 'Unavailable'}
          </div>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            Data dir: {diagnosticReport?.disk_space?.target_dir || 'Unavailable'}
          </span>
        </div>

        {/* Last Backup */}
        <div className="ti-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Last Verified Backup</span>
            {isCoreOnline && diagnosticReport?.backup?.stale === true && (
              <span
                role="status"
                style={{
                  fontSize: '10px',
                  fontWeight: 600,
                  padding: '1px 6px',
                  borderRadius: '999px',
                  backgroundColor: 'rgba(245, 158, 11, 0.14)',
                  border: '1px solid #F59E0B',
                  color: '#FCD34D',
                }}
              >
                Backup stale{typeof diagnosticReport.backup.age_hours === 'number' ? ` (${Math.round(diagnosticReport.backup.age_hours)}h)` : ''}
              </span>
            )}
          </div>
          <div style={{ fontSize: '14px', fontWeight: 500, marginTop: '4px' }}>
            {isCoreOnline ? diagnosticReport?.backup?.last_verified_at ? formatFriendlyDate(diagnosticReport.backup.last_verified_at) : 'No verification recorded' : 'Unavailable'}
          </div>
          {isCoreOnline && diagnosticReport?.backup?.lineage_drift && (
            <div role="status" style={{ fontSize: '11px', color: 'var(--status-warning, #d97706)', marginTop: '4px' }}>
              Backup predates recent archive changes — run Backup in Settings.
            </div>
          )}
        </div>

        {/* X Media & Vision */}
        {(() => {
          const media = diagnosticReport?.media ?? status?.media;
          const totalMedia = media ? (media.total ?? 0) + (media.unregistered_media_tweets ?? 0) : 0;
          return (
            <div className="ti-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>X Media &amp; Vision</span>
                {isCoreOnline && media && (media.failed ?? 0) > 0 && (
                  <span
                    role="status"
                    style={{
                      fontSize: '10px',
                      fontWeight: 600,
                      padding: '1px 6px',
                      borderRadius: '999px',
                      backgroundColor: 'rgba(239, 68, 68, 0.14)',
                      border: '1px solid #EF4444',
                      color: '#FCA5A5',
                    }}
                  >
                    {media.failed.toLocaleString()} failed
                  </span>
                )}
              </div>
              <div style={{ fontSize: '18px', fontWeight: 600, marginTop: '4px', fontFamily: 'var(--font-mono)' }}>
                {isCoreOnline && media
                  ? `${(media.processed ?? 0).toLocaleString()} / ${totalMedia.toLocaleString()}`
                  : 'Unavailable'}
              </div>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                {isCoreOnline && media
                  ? `${(media.downloaded ?? 0).toLocaleString()} downloaded · ${(media.pending_download ?? 0).toLocaleString()} pending download · ${(media.pending_vision ?? 0).toLocaleString()} pending vision`
                  : 'Media stats unavailable'}
              </span>
            </div>
          );
        })()}
      </div>

      {/* Error Log Summary */}
      <div className="ti-card" style={{ gap: '10px' }}>
        <h3 style={{ fontSize: '14px', fontWeight: 600 }}>Recent Error Logs</h3>
        <div role="group" aria-label="Filter error logs by source" style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
          {(['all', 'x', 'youtube', 'llm', 'media', 'core'] as const).map(option => (
            <button
              key={option}
              type="button"
              className={`btn ${errorSource === option ? 'btn-primary' : 'btn-secondary'}`}
              aria-pressed={errorSource === option}
              disabled={isChecking}
              onClick={() => setErrorSource(option)}
            >
              {option === 'all' ? 'All' : option === 'x' ? 'X' : option === 'youtube' ? 'YouTube' : option === 'llm' ? 'LLM' : option === 'media' ? 'Media' : 'Core'}
            </button>
          ))}
          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            {errorTotal} recorded{errorHasMore ? '+ showing most recent' : ''}
          </span>
        </div>
        {emergencyError && <div role="alert" style={{ fontSize: '12px', whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>
          <strong>Browser error ({emergencyError.source})</strong> · {formatErrorTimestamp(emergencyError.timestamp)}
          <div>{emergencyError.message}</div>
        </div>}
        {isCoreOnline && diagnosticReport?.recent_errors?.errors_log_stale && (
          <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            Legacy errors.log suppressed (stale: {Math.round(diagnosticReport.recent_errors.errors_log_age_hours || 0)}h old).
          </div>
        )}
        {isCoreOnline && (diagnosticReport?.recent_errors?.from_errors_log || []).map((line, index) => (
          <div key={`core-log-${index}`} style={{ fontSize: '12px', whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>
            {line}
          </div>
        ))}
        <button type="button" className="btn btn-secondary" disabled={!isCoreOnline || isIndexing}
          onClick={() => void retryMissingEmbeddings()}>
          {isIndexing ? 'Retrying indexing…' : 'Retry missing embeddings'}
        </button>
        {indexingMessage && <div role="status">{indexingMessage}</div>}
        {errorReadError && <div role="alert">Recent run errors unavailable: {errorReadError}{recentErrors.length > 0 ? ' Showing last loaded errors.' : ''}</div>}
        {recentErrors.length === 0 ? (
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', padding: '8px 0' }}>
            {errorReadError ? 'Recent run errors unavailable.' : 'No recent run errors.'}
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {recentErrors.map((err, idx) => (
              <div
                key={idx}
                style={{
                  backgroundColor: 'var(--bg-surface-elevated)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: '6px',
                  padding: '8px 10px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '4px',
                  fontSize: '12px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', color: '#F87171', fontWeight: 600 }}>
                  <span>{err.code || 'ERROR'}</span>
                  <span style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 400 }}>
                    {formatErrorTimestamp(err.last_seen_at || err.timestamp || err.first_seen_at)}
                  </span>
                </div>
                <div style={{ color: 'var(--text-primary)' }}>{err.message}</div>
                {err.action && (
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                    Action: {err.action}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
