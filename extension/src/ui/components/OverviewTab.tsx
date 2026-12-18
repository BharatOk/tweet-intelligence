/**
 * Dashboard landing view — rebuilt from scratch around a one-page,
 * at-a-glance analytics layout: prominent ingestion and LLM charts,
 * gradient KPI cards, activity list and run table, with errors/status kept
 * visible but secondary.
 *
 * All numbers come from real Core endpoints (status, diagnostics, llm/status)
 * and the local outbox. No backend contract is changed here.
 */

import React, { useEffect, useMemo, useState } from 'react';
import {
  Play, Pause, ExternalLink, RefreshCw, AlertTriangle, Activity,
  Database, HardDrive, Layers, CircleCheck, CircleAlert, Image as ImageIcon, Bookmark,
} from 'lucide-react';
import { defaultOutbox } from '../../outbox';
import {
  defaultApiClient, SystemStatusData, DiagnosticsData, LlmStatusData, PulseData,
} from '../../api';
import { WATCHLIST_SYNC_DEGRADED, WATCHLIST_SYNC_STATUS_KEY } from '../../xWatchlistSync';
import {
  computeMainSystemState, getStatusSentence, formatFriendlyDate,
} from '../state';
import { SourceCard } from './SourceCard';
import { AreaChart, BarChart, DonutChart, Sparkline } from './Charts';
import { CopyRefButton } from './CopyRefButton';

interface OverviewTabProps {
  status: SystemStatusData | null;
  isOffline: boolean;
  isStartingRun?: boolean;
  runError?: string | null;
  runErrorAction?: string | null;
  onRunNow: () => void;
  onPauseRun: () => void;
  onResumeRun: (runId?: string) => void;
  /** OF-184: a Run now that coalesced into a self-paused X run, if any. */
  pausedXRunId?: string | null;
  onRetryConnection: () => void;
  onRetrySourceError: (source: string, itemUrl?: string, errorCode?: string) => void;
  retryingSources?: string[];
  onOpenXAccount?: () => void;
  onViewProgress?: () => void;
  /** Injected for tests; defaults to the shared Core API client. */
  api?: Pick<typeof defaultApiClient, 'getSettings'> & Partial<typeof defaultApiClient>;
}

export const latestSourceTime = (...values: (string | null | undefined)[]): string | undefined =>
  values.filter((value): value is string => Boolean(value) && Number.isFinite(Date.parse(value!)))
    .sort((a, b) => Date.parse(b) - Date.parse(a))[0];

export type AccountMismatchPolicy = 'strict_match' | 'warn_only' | 'visible_on_demand';

/**
 * OF-183: `accounts.background_policy` now has a real consumer.
 *
 * The block itself is unconditional and stays in the content-script preflight
 * (content/x.ts) and the Resume guard (worker.ts): a mismatch must never collect
 * from the wrong account, whatever the setting says. The policy only decides
 * how the dashboard presents an ALREADY-BLOCKED mismatch:
 *   strict_match       - prominent error banner (original wording)
 *   visible_on_demand  - prominent error banner, on-demand wording
 *   warn_only          - legacy amber warning banner, still blocked
 * Unknown/missing values fall back to strict_match, so a settings read failure
 * can never soften the notice.
 */
export function accountMismatchNotice(
  policy: string | null | undefined,
  detected: string | null | undefined,
  expected: string | null | undefined
): { className: string; text: string } {
  const heading = `Different X account detected (${detected || 'None'}). Expected ${expected || 'not configured'}.`;
  if (policy === 'warn_only') {
    return {
      className: 'dash-alert dash-alert-warn',
      text: `${heading} Collection is blocked on account mismatch (legacy warn-only policy). Switch accounts in Settings.`,
    };
  }
  if (policy === 'visible_on_demand') {
    return {
      className: 'dash-alert dash-alert-error',
      text: `${heading} Ingestion is blocked on account mismatch. Open X to review the active account, then switch it in Settings.`,
    };
  }
  return {
    className: 'dash-alert dash-alert-error',
    text: `${heading} Ingestion is blocked until the account is switched in Settings.`,
  };
}

const PINK = '#ec4899';
const PURPLE = '#8b5cf6';
const BLUE = '#38bdf8';
const ORANGE = '#fb923c';
const GREEN = '#22c55e';

type Period = 'DAILY' | 'WEEKLY' | 'MONTHLY' | 'YEARLY';
const PERIODS: Record<Period, { count: number; days: number }> = {
  DAILY: { count: 7, days: 1 },
  WEEKLY: { count: 5, days: 7 },
  MONTHLY: { count: 3, days: 30 },
  YEARLY: { count: 2, days: 365 },
};

const shortDate = (value: string | null | undefined) => {
  if (!value) return '—';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
};

const timeAgo = (value: string | null | undefined) => {
  if (!value) return 'Time unavailable';
  const d = new Date(value).getTime();
  if (!Number.isFinite(d)) return 'Time unavailable';
  const minutes = Math.max(0, Math.round((Date.now() - d) / 60000));
  if (minutes < 1) return 'Just now';
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} hr ago`;
  return `${Math.round(hours / 24)} d ago`;
};

export const OverviewTab: React.FC<OverviewTabProps> = ({
  status,
  isOffline,
  isStartingRun = false,
  runError = null,
  runErrorAction = null,
  onRunNow,
  onPauseRun,
  onResumeRun,
  pausedXRunId = null,
  onRetryConnection,
  onRetrySourceError,
  retryingSources = [],
  onOpenXAccount,
  onViewProgress,
  api = defaultApiClient,
}) => {
  const [queuedBatches, setQueuedBatches] = useState<number | null>(null);
  const [diagnostics, setDiagnostics] = useState<DiagnosticsData | null>(null);
  const [llm, setLlm] = useState<LlmStatusData | null>(null);
  const [backgroundPolicy, setBackgroundPolicy] = useState<string | null>(null);
  const [watchlistSyncStatus, setWatchlistSyncStatus] = useState<{
    diagnosticCode?: string;
    reason?: string;
    httpStatus?: number;
    shrinkGuarded?: boolean;
    droppedPrevented?: number;
    timestamp?: string;
  } | null>(null);

  // P1-7: Surface WATCHLIST_SYNC_DEGRADED persisted in chrome.storage.local (ti_watchlist_sync_status).
  useEffect(() => {
    let active = true;
    const loadWatchlistStatus = async () => {
      try {
        if (typeof chrome === 'undefined' || typeof chrome.storage?.local?.get !== 'function') return;
        const stored = await chrome.storage.local.get(WATCHLIST_SYNC_STATUS_KEY);
        if (active) {
          setWatchlistSyncStatus((stored?.[WATCHLIST_SYNC_STATUS_KEY] as any) ?? null);
        }
      } catch {
        // Best-effort diagnostics read
      }
    };
    void loadWatchlistStatus();
    const onStorageChanged = (changes: Record<string, { newValue?: unknown }>, areaName: string) => {
      if (areaName === 'local' && WATCHLIST_SYNC_STATUS_KEY in changes && active) {
        setWatchlistSyncStatus((changes[WATCHLIST_SYNC_STATUS_KEY]?.newValue as any) ?? null);
      }
    };
    if (typeof chrome !== 'undefined' && chrome.storage?.onChanged?.addListener) {
      chrome.storage.onChanged.addListener(onStorageChanged);
    }
    return () => {
      active = false;
      if (typeof chrome !== 'undefined' && chrome.storage?.onChanged?.removeListener) {
        chrome.storage.onChanged.removeListener(onStorageChanged);
      }
    };
  }, []);

  // OF-183: read the saved Account Mismatch Policy so it has a real consumer.
  // It changes only the notice below; the capture block is unconditional.
  useEffect(() => {
    let active = true;
    try {
      // Some hosts/tests inject a partial API client with no getSettings; the
      // notice then simply keeps its strict default instead of breaking render.
      if (typeof api?.getSettings !== 'function') return;
      void api.getSettings()
        .then(response => {
          if (!active || !response.ok || !response.data) return;
          const doc = response.data as any;
          setBackgroundPolicy(doc.accounts?.background_policy ?? doc.x?.background_policy ?? null);
        })
        .catch(() => { /* keep the strict default when settings are unavailable */ });
    } catch { /* keep the strict default when settings are unavailable */ }
    return () => { active = false; };
  }, [api]);

  // Local delivery queue — unchanged behaviour.
  useEffect(() => {
    let active = true;
    let request = 0;
    let reading = false;
    const refresh = async () => {
      const current = ++request;
      reading = true;
      try {
        const count = await defaultOutbox.count();
        if (active && current === request) setQueuedBatches(count);
      } catch {
        if (active && current === request) setQueuedBatches(null);
      } finally {
        if (current === request) reading = false;
      }
    };
    void refresh();
    const refreshOnReturn = () => { if (!document.hidden) void refresh(); };
    document.addEventListener('visibilitychange', refreshOnReturn);
    window.addEventListener('focus', refreshOnReturn);
    const timer = window.setInterval(() => { if (!document.hidden && !reading) void refresh(); }, 5000);
    return () => {
      active = false;
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', refreshOnReturn);
      window.removeEventListener('focus', refreshOnReturn);
    };
  }, []);

  // Chart data. Optional calls keep the view safe in environments/tests that
  // only expose getStatus; failures never affect ingestion controls.
  useEffect(() => {
    let active = true;
    const load = async () => {
      const client = (api as typeof defaultApiClient) || defaultApiClient;
      try {
        const fn = client.getDiagnostics || defaultApiClient.getDiagnostics;
        if (fn) {
          const res = await fn.call(typeof client.getDiagnostics === 'function' ? client : defaultApiClient);
          if (active && res?.ok && res.data) setDiagnostics(res.data);
        }
      } catch { /* keep last known data */ }
      try {
        const fn = client.getLlmStatus || defaultApiClient.getLlmStatus;
        if (fn) {
          const res = await fn.call(typeof client.getLlmStatus === 'function' ? client : defaultApiClient);
          if (active && res?.ok && res.data) setLlm(res.data);
        }
      } catch { /* keep last known data */ }
    };
    void load();
    const timer = window.setInterval(() => { if (!document.hidden) void load(); }, 15000);
    return () => { active = false; window.clearInterval(timer); };
  }, [api]);

  const mainState = computeMainSystemState(status, isOffline);
  const statusSentence = getStatusSentence(mainState, status, isOffline);

  const isAccountMismatch = Boolean(status?.accounts && status.accounts.is_matched === false);
  const mismatchNotice = accountMismatchNotice(
    backgroundPolicy,
    status?.accounts?.detected_x_handle,
    status?.accounts?.expected_x_handle
  );
  const isRunning = status?.active_run ? status.active_run.status === 'running' : mainState === 'running';
  const isPaused = status?.active_run ? status.active_run.status === 'paused' : mainState === 'paused';
  // OF-184: a self-paused X run may be hidden behind a newer active run (e.g.
  // the YouTube half of a Run now). Prefer the id surfaced by the coalesced Run
  // now response; otherwise find a still-paused X run in Core's active list.
  const pausedXResumeId = pausedXRunId
    || (diagnostics?.active_runs || []).find(run => run?.source === 'x' && run?.status === 'paused')?.run_id
    || null;

  const defaultSourceData = {
    status: 'idle' as const,
    last_attempt_at: null,
    last_attempted_at: null,
    last_complete_at: null,
    last_completed_at: null,
    items_count: null,
    coverage_until: null,
    errors: [],
  };
  const xSourceData = status?.sources?.x
    ? { ...status.sources.x, coverage_until: status.sources.x.coverage_until ?? null }
    : defaultSourceData;
  const ytSourceData = status?.sources?.youtube
    ? { ...status.sources.youtube, coverage_until: status.sources.youtube.coverage_until ?? null }
    : defaultSourceData;
  const xTotal = xSourceData.items_count ?? 0;
  const ytTotal = ytSourceData.items_count ?? 0;
  const savedTotal = status?.counters?.new_saved ?? 0;
  const attention = status?.counters?.need_attention ?? 0;
  const llmAttention = status?.counters?.llm_needs_attention ?? 0;
  const errorsAttention = status?.counters?.errors_need_attention ?? Math.max(0, attention - llmAttention);
  const donutSegments = [
    { label: 'X (Twitter)', value: xTotal, color: PURPLE },
    { label: 'YouTube', value: ytTotal, color: PINK },
    { label: 'Other', value: Math.max(0, savedTotal - xTotal - ytTotal), color: ORANGE },
  ];
  const donutTotal = donutSegments.reduce((sum, s) => sum + s.value, 0);
  const donutPercent = (value: number) => (donutTotal > 0 ? Math.round((value / donutTotal) * 100) : 0);

  const llmLayers = [
    { key: 'boxes', label: 'Boxes' },
    { key: 'short_posts', label: 'Short' },
    { key: 'long_posts', label: 'Long' },
    { key: 'threads', label: 'Threads' },
    { key: 'articles', label: 'Articles' },
  ];
  const llmDoneTotal = llmLayers.reduce((sum, l) => sum + (llm?.queue?.[l.key]?.done || 0), 0);
  const llmPendingTotal = llmLayers.reduce((sum, l) => sum + (llm?.queue?.[l.key]?.pending || 0), 0);

  // Real per-day ingestion series. X tweets are checkpoints whose snowflake
  // IDs carry their creation time; YouTube items come from the archive search.
  // Both are read-only Core calls with the existing client contract.
  const [seriesDays, setSeriesDays] = useState<{ day: string; x: number; y: number }[] | null>(null);
  const [pulse, setPulse] = useState<PulseData | null>(null);
  const [pulseOpen, setPulseOpen] = useState(true);
  useEffect(() => {
    const client = (api as Partial<typeof defaultApiClient>) || defaultApiClient;
    const hasClientFn = typeof client.getPulse === 'function';
    const fn = hasClientFn ? client.getPulse : defaultApiClient.getPulse;
    if (typeof fn !== 'function') return;
    let active = true;
    fn.call(hasClientFn ? client : defaultApiClient, 7, 10).then((res) => {
      if (active && res?.ok && res.data) setPulse(res.data);
    }).catch(() => {});
    return () => { active = false; };
  }, [api]);
  useEffect(() => {
    let active = true;
    const dayKey = (t: number) => new Date(t).toISOString().slice(0, 10);
    const client = (api as Partial<typeof defaultApiClient>) || defaultApiClient;
    const load = async () => {
      if (typeof client.getDailyStats === 'function') {
        try {
          const res = await client.getDailyStats(30);
          if (active && res?.ok && Array.isArray(res.data?.days)) {
            setSeriesDays(
              res.data.days.map((d) => ({
                day: d.date,
                x: Number(d.x) || 0,
                y: Number(d.youtube) || 0,
              }))
            );
          }
        } catch { /* keep last known series */ }
        return;
      }
      const counts = new Map<string, { x: number; y: number }>();
      try {
        const hasClientCheckpoints = typeof client.getXCheckpoints === 'function';
        const fn = hasClientCheckpoints ? client.getXCheckpoints : defaultApiClient.getXCheckpoints;
        if (typeof fn === 'function') {
          const res = await fn.call(hasClientCheckpoints ? client : defaultApiClient, 500);
          if (active && res?.ok && res.data?.checkpoints) {
            for (const id of res.data.checkpoints) {
              try {
                const ms = Number((BigInt(id) >> 22n) + 1288834974657n);
                const key = dayKey(ms);
                const entry = counts.get(key) || { x: 0, y: 0 };
                entry.x += 1;
                counts.set(key, entry);
              } catch { /* malformed id: skip */ }
            }
          }
        }
      } catch { /* keep last known series */ }
      try {
        const hasClientSearch = typeof client.search === 'function';
        const searchFn = hasClientSearch ? client.search : defaultApiClient.search;
        if (typeof searchFn === 'function') {
          const res = await searchFn.call(hasClientSearch ? client : defaultApiClient, {
            query: '', kind: 'video', days: 30, limit: 500, offset: 0,
          });
          if (active && res?.ok && res.data?.items) {
            for (const item of res.data.items) {
              const key = dayKey(Date.parse((item as any).date || ''));
              if (!key || key === 'NaN') continue;
              const entry = counts.get(key) || { x: 0, y: 0 };
              entry.y += 1;
              counts.set(key, entry);
            }
          }
        }
      } catch { /* keep last known series */ }
      if (active) setSeriesDays(Array.from(counts, ([day, value]) => ({ day, ...value })));
    };
    void load();
    const timer = window.setInterval(() => { if (!document.hidden) void load(); }, 60000);
    return () => { active = false; window.clearInterval(timer); };
  }, [api]);

  const [period, setPeriod] = useState<Period>('DAILY');
  const ingestion = useMemo(() => {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const spec = PERIODS[period];
    const buckets: Array<{ label: string; start: number; end: number }> = [];
    for (let i = 0; i < spec.count; i++) {
      const end = new Date(today);
      end.setDate(today.getDate() - i * spec.days);
      const start = new Date(end);
      start.setDate(end.getDate() - spec.days + 1);
      const label = spec.days === 1
        ? end.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
        : spec.days >= 30
          ? end.toLocaleDateString('en-US', { month: 'short', year: '2-digit' })
          : `${start.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}`;
      buckets.unshift({ label, start: start.getTime(), end: end.getTime() + 86400000 });
    }
    const x = new Array(buckets.length).fill(0);
    const y = new Array(buckets.length).fill(0);
    for (const point of seriesDays || []) {
      const t = Date.parse(`${point.day}T00:00:00Z`);
      if (!Number.isFinite(t)) continue;
      const idx = buckets.findIndex((b) => t >= b.start && t < b.end);
      if (idx >= 0) { x[idx] += point.x; y[idx] += point.y; }
    }
    // Fallback to real run records while the series request is loading.
    if (!seriesDays) {
      for (const run of diagnostics?.latest_runs || []) {
        const t = Date.parse(run.finished_at || run.started_at || '');
        if (!Number.isFinite(t)) continue;
        const idx = buckets.findIndex((b) => t >= b.start && t < b.end);
        if (idx >= 0) { if (run.source === 'x') x[idx] += 1; else if (run.source === 'youtube') y[idx] += 1; }
      }
    }
    return { labels: buckets.map((b) => b.label), x, y };
  }, [seriesDays, diagnostics?.latest_runs, period]);

  const runRows = useMemo(() => {
    const rows = [...(diagnostics?.active_runs || []), ...(diagnostics?.latest_runs || [])];
    const seen = new Set<string>();
    return rows.filter((r) => {
      if (seen.has(r.run_id)) return false;
      seen.add(r.run_id);
      return true;
    }).slice(0, 6);
  }, [diagnostics]);

  const activities = useMemo(() => {
    const grouped = new Map<string, { title: string; detail: string; when: string; count: number }>();
    const add = (code: string, detail: string, when: string) => {
      const key = code;
      const title = code.replace(/_/g, ' ').toLowerCase().replace(/^./, (c) => c.toUpperCase());
      const existing = grouped.get(key);
      if (existing) { existing.count += 1; return; }
      grouped.set(key, { title, detail: detail.slice(0, 120), when, count: 1 });
    };
    for (const line of diagnostics?.recent_errors?.from_errors_log || []) {
      const code = /\[([A-Z_]+)\]/.exec(line)?.[1] || 'EVENT';
      add(code, line.split('] ').slice(-1)[0] || line, timeAgo(/^\[([^\]]+)\]/.exec(line)?.[1]));
    }
    for (const run of diagnostics?.latest_runs || []) {
      const errors = Array.isArray((run as any).errors) ? (run as any).errors : [];
      for (const error of errors) {
        add(error?.code || 'RUN_ERROR', error?.message || '', timeAgo(error?.last_seen_at || error?.timestamp));
      }
    }
    return Array.from(grouped.values()).slice(0, 5);
  }, [diagnostics]);

  const monthRange = (() => {
    const now = new Date();
    const first = new Date(now.getFullYear(), now.getMonth(), 1);
    return `${first.toLocaleDateString('en-US', { month: 'short', day: '2-digit' })} - ${now.toLocaleDateString('en-US', { month: 'short', day: '2-digit' })}`;
  })();

  const handleOpenX = () => {
    if (onOpenXAccount) { onOpenXAccount(); return; }
    if (typeof chrome !== 'undefined' && chrome.tabs?.create) chrome.tabs.create({ url: 'https://x.com' });
    else if (typeof window !== 'undefined') window.open('https://x.com', '_blank', 'noopener,noreferrer');
  };

  return (
    <div className="dash">
      {/* Secondary alerts — visible, but not competing with the charts. */}
      {runError && (
        <div role="alert" aria-live="assertive" className="dash-alert dash-alert-error">
          <AlertTriangle size={15} />
          <span>{runError}{runErrorAction ? ` — ${runErrorAction}` : ''}</span>
        </div>
      )}
      {status?.disk_space?.message && (
        <div role="alert" className="dash-alert dash-alert-warn"><HardDrive size={15} /><span>{status.disk_space.message}</span></div>
      )}
      {isAccountMismatch && (
        <div role="alert" aria-live="assertive" className={mismatchNotice.className}>
          <AlertTriangle size={15} />
          <span>{mismatchNotice.text}</span>
          <button type="button" className="alert-link" onClick={handleOpenX}>Open X <ExternalLink size={12} /></button>
        </div>
      )}
      {status?.bookmarks_auth_expired === true && (
        <div role="alert" aria-live="assertive" className="dash-alert dash-alert-warn" data-testid="bookmarks-auth-expired-banner">
          <AlertTriangle size={15} />
          <span>BOOKMARKS_AUTH_EXPIRED: X bookmarks session expired. Refresh X_AUTH_TOKEN / X_CT0 secrets.</span>
        </div>
      )}
      {watchlistSyncStatus?.diagnosticCode === WATCHLIST_SYNC_DEGRADED && (
        <div role="alert" className="dash-alert dash-alert-warn" data-testid="watchlist-sync-degraded-banner">
          <AlertTriangle size={15} />
          <span>
            Watchlist sync degraded ({WATCHLIST_SYNC_DEGRADED}):{' '}
            {watchlistSyncStatus.shrinkGuarded
              ? `shrink guard prevented dropping ${watchlistSyncStatus.droppedPrevented ?? 'multiple'} handles`
              : `${watchlistSyncStatus.reason || 'unknown'}${watchlistSyncStatus.httpStatus ? ` (HTTP ${watchlistSyncStatus.httpStatus})` : ''}`}
            {watchlistSyncStatus.timestamp ? ` · ${timeAgo(watchlistSyncStatus.timestamp)}` : ''}
          </span>
        </div>
      )}

      {/* Page heading */}
      <header className="dash-head">
        <div className="dash-heading">
          <h1>Dashboard</h1>
          <p>Overview of ingestions and LLM processing</p>
        </div>
        <div className="dash-legend" aria-label="Chart legend">
          <span><i style={{ background: PURPLE }} /> X (Twitter)</span>
          <span><i style={{ background: PINK }} /> YouTube</span>
          <span><i style={{ background: BLUE }} /> LLM layer</span>
        </div>
        <div className="dash-actions">
          {isOffline ? (
            <button type="button" className="btn btn-primary" onClick={onRetryConnection}>
              <RefreshCw size={15} /><span>Retry connection</span>
            </button>
          ) : isRunning ? (
            <>
              <button type="button" className="btn btn-soft" onClick={onPauseRun}><Pause size={15} /><span>Pause</span></button>
              {onViewProgress && <button type="button" className="btn btn-primary" onClick={onViewProgress}>View progress</button>}
            </>
          ) : isPaused ? (
            <button type="button" className="btn btn-primary" onClick={() => onResumeRun(pausedXResumeId ?? undefined)}><Play size={15} /><span>Resume</span></button>
          ) : (
            <button type="button" className="btn btn-primary" disabled={isAccountMismatch || isStartingRun} onClick={onRunNow}>
              {isStartingRun ? <RefreshCw size={15} className="spin" /> : <Play size={15} />}
              <span>{isStartingRun ? 'Starting run...' : 'Run now'}</span>
            </button>
          )}
          {pausedXResumeId && !isPaused && !isOffline && (
            <button type="button" className="btn btn-primary" aria-label="Resume paused X collection" onClick={() => onResumeRun(pausedXResumeId)}>
              <Play size={15} /><span>Resume X collection</span>
            </button>
          )}
        </div>
      </header>

      {/* Hero: ingestion chart + source donut */}
      <section className="panel hero-panel" aria-label="Ingestion overview">
        <div className="panel-head hero-panel-head">
          <div>
            <h2>Ingestion Overview</h2>
            <p>Overview of latest collections by source</p>
          </div>
          <div className="period-tabs" role="group" aria-label="Chart period">
            {(Object.keys(PERIODS) as Period[]).map((p) => (
              <button
                key={p}
                type="button"
                className={`period-tab ${period === p ? 'active' : ''}`}
                aria-pressed={period === p}
                onClick={() => setPeriod(p)}
              >
                {p}
              </button>
            ))}
          </div>
        </div>

        <div className="hero-body">
          <div className="hero-metrics">
            {!status && !isOffline ? (
              <div role="status" aria-label="Waking Core" style={{ display: 'flex', gap: '24px', flexWrap: 'wrap', alignItems: 'center' }}>
                <span style={{ color: 'var(--text-muted)', fontSize: '13px' }}>Waking Core…</span>
                {[0, 1, 2].map((i) => (
                  <span key={i} style={{ display: 'inline-block', width: '72px', height: '44px', borderRadius: '6px', backgroundColor: 'var(--bg-surface-elevated)', opacity: 0.55 }} />
                ))}
              </div>
            ) : (<>
            <div className="hero-metric"><strong>{savedTotal.toLocaleString()}</strong><span>Saved items</span></div>
            <div className="hero-metric"><strong>{latestSourceTime(xSourceData.last_attempt_at || xSourceData.last_attempted_at, ytSourceData.last_attempt_at || ytSourceData.last_attempted_at) ? shortDate(latestSourceTime(xSourceData.last_attempt_at || xSourceData.last_attempted_at, ytSourceData.last_attempt_at || ytSourceData.last_attempted_at)) : '—'}</strong><span>Last attempt</span></div>
            <div className="hero-metric"><strong>{latestSourceTime(xSourceData.last_complete_at || xSourceData.last_completed_at, ytSourceData.last_complete_at || ytSourceData.last_completed_at) ? shortDate(latestSourceTime(xSourceData.last_complete_at || xSourceData.last_completed_at, ytSourceData.last_complete_at || ytSourceData.last_completed_at)) : '—'}</strong><span>Last complete</span></div>
            <div className="hero-metric"><strong>{shortDate(status?.schedule?.next_due_time)}</strong><span>Next due</span></div>
            </>)}
            <button
              type="button"
              className="hero-cta"
              onClick={onViewProgress || onRunNow}
              aria-label="View full collection report"
            >
              <Activity size={14} />
              <span>View full report</span>
            </button>
          </div>

          <div className="hero-chart">
            <AreaChart
              labels={ingestion.labels}
              series={[
                { name: 'X (Twitter)', color: PURPLE, values: ingestion.x },
                { name: 'YouTube', color: PINK, values: ingestion.y },
              ]}
              dualAxis
              ariaLabel={`Ingestion by source, ${period.toLowerCase()} buckets — ${ingestion.labels[0] || ''} to ${ingestion.labels[ingestion.labels.length - 1] || ''}`}
            />
          </div>

          <div className="hero-donut">
            <h3>Traffic</h3>
            <DonutChart
              segments={donutSegments}
              centerValue={(xTotal + ytTotal).toLocaleString()}
              centerLabel="TOTAL ITEMS"
              ariaLabel={`Stored records: X ${xTotal}, YouTube ${ytTotal}`}
            />
            <div className="donut-percentages">
              {donutSegments.map((segment) => (
                <div key={segment.label}>
                  <strong>{donutPercent(segment.value)}%</strong>
                  <span><i style={{ background: segment.color }} />{segment.label}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="counter-strip">
          <div className="counter-box">
            <span className="counter-icon" style={{ background: `${PINK}22`, color: PINK }}><Database size={16} /></span>
            <span className="counter-value">{status?.counters?.new_saved ?? 'Unavailable'}</span>
            <span className="counter-label">Saved items</span>
          </div>
          <div className="counter-box">
            <span className="counter-icon" style={{ background: `${PURPLE}22`, color: PURPLE }}><CircleAlert size={16} /></span>
            <span className="counter-value" style={{ color: attention > 0 ? 'var(--danger)' : undefined }}>{status?.counters?.need_attention ?? 'Unavailable'}</span>
            <span className="counter-label">
              {llmAttention > 0 ? `Need attention (${errorsAttention} errors · ${llmAttention} LLM)` : 'Need attention'}
            </span>
          </div>
          <div className="counter-box">
            <span className="counter-icon" style={{ background: `${BLUE}22`, color: BLUE }}><Layers size={16} /></span>
            <span className="counter-value">{queuedBatches ?? 'Unavailable'}</span>
            <span className="counter-label">Queued batches</span>
          </div>
          <div className="counter-box">
            <span className="counter-icon" style={{ background: `${ORANGE}22`, color: ORANGE }}><Activity size={16} /></span>
            <span className="counter-value">{llm ? llmDoneTotal.toLocaleString() : 'Unavailable'}</span>
            <span className="counter-label">LLM processed</span>
          </div>
          <div className="counter-box" data-testid="bookmarks-counter">
            <span className="counter-icon" style={{ background: `${GREEN}22`, color: GREEN }}><Bookmark size={16} /></span>
            <span className="counter-value">{(status?.bookmarks_count ?? 0).toLocaleString()}</span>
            <span className="counter-label">
              X Bookmarks{status?.bookmarks_status && status.bookmarks_status !== 'ok' ? ` (${status.bookmarks_status})` : ''}
            </span>
          </div>
        </div>

        {/* Elevated above the fold: X Media & Vision LLM Progress bar */}
        {status?.media && (() => {
          const totalMedia = (status.media.total || 0) + (status.media.unregistered_media_tweets || 0);
          const processedMedia = status.media.processed || 0;
          const downloadedMedia = status.media.downloaded || 0;
          const pendingDownload = status.media.pending_download || 0;
          const pendingVision = status.media.pending_vision || 0;
          const failedMedia = status.media.failed || 0;
          const pct = totalMedia > 0 ? Math.min(100, Math.round((processedMedia / totalMedia) * 100)) : 0;
          const mediaTooltip = `${pendingDownload.toLocaleString()} pending download · ${pendingVision.toLocaleString()} pending vision${failedMedia > 0 ? ` · ${failedMedia.toLocaleString()} failed` : ''}`;
          return (
            <div
              aria-label="X Media and Vision LLM progress"
              title={mediaTooltip}
              style={{
                marginTop: '12px',
                padding: '10px 12px',
                borderRadius: '8px',
                background: 'var(--bg-surface-elevated)',
                border: '1px solid var(--border-subtle)',
                display: 'flex',
                flexDirection: 'column',
                gap: '6px',
                fontSize: '12px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', fontWeight: 600, color: 'var(--text-primary)' }}>
                  <ImageIcon size={14} style={{ color: PURPLE }} />
                  <span>X Media &amp; Vision LLM Progress</span>
                  {failedMedia > 0 && (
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
                      {failedMedia.toLocaleString()} failed
                    </span>
                  )}
                </span>
                <span style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', fontSize: '11px' }}>
                  {processedMedia.toLocaleString()} / {totalMedia.toLocaleString()} vision indexed ({pct}%) · {downloadedMedia.toLocaleString()} downloaded · {pendingDownload.toLocaleString()} pending download · {pendingVision.toLocaleString()} pending vision
                </span>
              </div>
              <div
                role="progressbar"
                aria-valuenow={pct}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-label="Vision LLM indexing progress"
                style={{
                  height: '6px',
                  borderRadius: '999px',
                  background: 'var(--border-subtle)',
                  overflow: 'hidden',
                }}
              >
                <div
                  style={{
                    width: `${pct}%`,
                    height: '100%',
                    borderRadius: '999px',
                    background: `linear-gradient(90deg, ${PURPLE}, ${PINK})`,
                    transition: 'width 200ms ease',
                  }}
                />
              </div>
            </div>
          );
        })()}
      </section>

      {/* Gradient KPI cards */}
      <div className="gradient-grid">
        <div className="gradient-card grad-pink">
          <div className="gradient-top"><span>Ingestions</span><strong>{(xTotal + ytTotal).toLocaleString()}</strong></div>
          <small>{monthRange}</small>
          <div className="gradient-art" aria-hidden="true"><span /><span /><span /><span /><span /><span /><span /></div>
        </div>
        <div className="gradient-card grad-purple">
          <div className="gradient-top"><span>Saved items</span><strong>{savedTotal.toLocaleString()}</strong></div>
          <small>{monthRange}</small>
          <Sparkline points={ingestion.x.length >= 2 ? ingestion.x : [0, 0]} />
        </div>
        <div className="gradient-card grad-blue">
          <div className="gradient-top"><span>LLM processed</span><strong>{llm ? llmDoneTotal.toLocaleString() : '—'}</strong></div>
          <small>{monthRange}</small>
          <Sparkline points={ingestion.y.length >= 2 ? ingestion.y : [0, 0]} />
        </div>
        <div className="gradient-card grad-orange">
          <div className="gradient-top"><span>Need attention</span><strong>{attention}</strong></div>
          <small>{llmAttention > 0 ? `${errorsAttention} errors · ${llmAttention} LLM` : monthRange}</small>
          <div className="gradient-art" aria-hidden="true"><span /><span /><span /><span /><span /><span /><span /></div>
        </div>
      </div>

      {/* GTM Pulse executive hero card (Wave 33) */}
      {pulse && (
        <section className="ti-card" aria-label="GTM Pulse" style={{ marginTop: '14px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
            <button
              type="button"
              onClick={() => setPulseOpen((v) => !v)}
              aria-expanded={pulseOpen}
              style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flex: 1, background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-primary)', fontSize: '14px', fontWeight: 600, padding: 0 }}
            >
              <span>GTM Pulse (7d)</span>
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{pulseOpen ? 'Hide' : 'Show'}</span>
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              style={{ minHeight: '26px', padding: '2px 10px', fontSize: '11px' }}
              onClick={() => {
                const lines: string[] = [`# GTM Pulse (Last ${pulse.days} Days)`, ''];
                lines.push('## Top Active Watched Experts');
                if (pulse.experts.length === 0) lines.push('- (none)');
                for (const ex of pulse.experts) lines.push(`- ${ex.handle} — ${ex.posts} posts: ${ex.snippet}`);
                lines.push('', '## Latest X Articles');
                if (pulse.articles.length === 0) lines.push('- (none)');
                for (const a of pulse.articles) lines.push(`- ${a.title} (${a.handle}) \`${a.ref}\``);
                lines.push('', '## Visual & Screenshot Highlights');
                if (pulse.visuals.length === 0) lines.push('- (none)');
                for (const v of pulse.visuals) lines.push(`- ${v.handle} \`${v.ref}\` — ${v.summary}`);
                lines.push('', '## New YouTube Videos & Topic Boxes');
                if (pulse.videos.length === 0) lines.push('- (none)');
                for (const vd of pulse.videos) lines.push(`- ${vd.channel}: "${vd.title}" (${vd.duration}, ${vd.boxes} topic boxes) \`${vd.ref}\``);
                const blob = new Blob([lines.join('\n') + '\n'], { type: 'text/markdown;charset=utf-8' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `gtm-pulse-${new Date().toISOString().slice(0, 10)}.md`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
              }}
            >
              Export Brief (.md)
            </button>
          </div>
          {pulseOpen && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginTop: '10px', fontSize: '12px' }}>
              <div>
                <div style={{ fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>Top Active Watched Experts</div>
                {pulse.experts.length === 0 ? <div style={{ color: 'var(--text-muted)' }}>No expert activity in window.</div>
                  : pulse.experts.slice(0, 5).map((ex) => {
                    const cleanHandle = String(ex.handle || '').replace(/^@/, '');
                    return (
                      <div key={ex.handle} style={{ marginBottom: '3px' }}>
                        <button
                          type="button"
                          onClick={() => {
                            try { sessionStorage.setItem('ti_library_author', cleanHandle); } catch { /* ignore */ }
                            window.location.hash = '#/library';
                            window.dispatchEvent(new CustomEvent('ti:library-author', { detail: cleanHandle }));
                          }}
                          style={{
                            background: 'none', border: 'none', padding: 0, cursor: 'pointer',
                            color: 'var(--accent-light)', fontSize: '12px', textAlign: 'left',
                          }}
                          title={`Filter Library by @${cleanHandle}`}
                        >
                          <strong>{ex.handle}</strong>
                        </button>
                        <span style={{ color: 'var(--text-primary)' }}> — {ex.posts} posts</span>
                      </div>
                    );
                  })}
              </div>
              <div>
                <div style={{ fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>Latest X Articles</div>
                {pulse.articles.length === 0 ? <div style={{ color: 'var(--text-muted)' }}>No new articles.</div>
                  : pulse.articles.slice(0, 5).map((a) => (
                    <div key={a.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', color: 'var(--text-primary)', marginBottom: '4px' }}>
                      <span>{a.title} <span style={{ color: 'var(--text-muted)' }}>{a.handle} · {a.ref}</span></span>
                      <CopyRefButton item={{ ref: a.ref, kind: 'article', id: a.id, author_handle: a.handle }} />
                    </div>
                  ))}
              </div>
              <div>
                <div style={{ fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>Latest Visual / Image Highlights</div>
                {pulse.visuals.length === 0 ? <div style={{ color: 'var(--text-muted)' }}>No indexed visuals yet.</div>
                  : pulse.visuals.slice(0, 5).map((v) => (
                    <div key={`${v.tweet_id}-${v.ref}`} style={{ display: 'flex', gap: '8px', alignItems: 'center', color: 'var(--text-primary)', marginBottom: '4px' }}>
                      {v.serve_url && (() => {
                        const base = ((api as Partial<typeof defaultApiClient>)?.baseUrl || defaultApiClient.baseUrl || '').replace(/\/+$/, '');
                        const mediaHref = /^https?:\/\//i.test(v.serve_url) ? v.serve_url : `${base}${v.serve_url}`;
                        return (
                          <a href={mediaHref} target="_blank" rel="noreferrer">
                            <img src={mediaHref} alt="" loading="lazy" style={{ height: '40px', maxWidth: '64px', objectFit: 'cover', borderRadius: '4px', border: '1px solid var(--border-subtle)' }} />
                          </a>
                        );
                      })()}
                      <span style={{ flex: 1 }}>{v.handle} {v.ref} — {v.summary}</span>
                      <CopyRefButton item={{ ref: v.ref, kind: 'tweet', id: v.tweet_id, author_handle: v.handle }} />
                    </div>
                  ))}
              </div>
              <div>
                <div style={{ fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>New YouTube Videos / Topic Boxes</div>
                {pulse.videos.length === 0 ? <div style={{ color: 'var(--text-muted)' }}>No new videos.</div>
                  : pulse.videos.slice(0, 5).map((v) => (
                    <div key={v.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', color: 'var(--text-primary)', marginBottom: '4px' }}>
                      <span>{v.channel} — {v.title} <span style={{ color: 'var(--text-muted)' }}>({v.duration}, {v.boxes} topic boxes) · {v.ref}</span></span>
                      <CopyRefButton item={{ ref: v.ref, kind: 'video', id: v.id, author_name: v.channel }} />
                    </div>
                  ))}
              </div>
            </div>
          )}
        </section>
      )}

      {/* LLM processing chart + recent activity */}
      <div className="dash-split">
        <section className="panel" aria-label="LLM layer processing">
          <div className="panel-head">
            <div><h2>LLM Processing</h2><p>Items completed per layer</p></div>
            <span className="panel-chip"><Layers size={13} /> {llmPendingTotal} pending</span>
          </div>
          <BarChart
            groups={llmLayers.map((l) => ({
              label: l.label,
              values: [llm?.queue?.[l.key]?.done || 0],
              colors: [PURPLE],
            }))}
            ariaLabel="Completed LLM items by processing layer"
          />
          <div className="llm-foot">
            <span><i style={{ background: PURPLE }} /> Completed</span>
            <span className={llm?.provider_gate?.paused ? 'gate gate-paused' : 'gate'}>
              {llm ? (llm.provider_gate?.paused ? `Gate paused — ${llm.provider_gate.reason || 'provider cooldown'}` : llm.configured ? 'Provider ready' : 'Not configured') : 'LLM state unavailable'}
            </span>
          </div>
        </section>

        <section className="panel" aria-label="Recent activities">
          <div className="panel-head"><div><h2>Recent Activities</h2><p>Latest recorded events</p></div></div>
          <div className="activity-list">
            {activities.length ? activities.map((a, i) => (
              <div className="activity-row" key={i}>
                <span className="activity-icon" style={{ background: i % 2 ? `${PURPLE}22` : `${PINK}22`, color: i % 2 ? PURPLE : PINK }}>
                  {i % 2 ? <Database size={14} /> : <Activity size={14} />}
                </span>
                <div className="activity-copy">
                  <strong>{a.title}{a.count > 1 ? ` · ${a.count}×` : ''}</strong>
                  <span>{a.detail}</span>
                </div>
                <time>{a.when}</time>
              </div>
            )) : (
              <div className="empty-note">No recent events recorded.</div>
            )}
          </div>
        </section>
      </div>

      {/* Run status table — familiar "order status" pattern from the inspiration */}
      <section className="panel runs-panel" aria-label="Run status">
        <div className="panel-head">
          <div><h2>Run Status</h2><p>Recent collection runs</p></div>
          {onViewProgress && <button type="button" className="text-link" onClick={onViewProgress}>View all</button>}
        </div>
        <div className="table-scroll">
          <table className="data-table">
            <thead><tr><th>Run</th><th>Source</th><th>Items</th><th>Status</th><th>Date</th></tr></thead>
            <tbody>
              {runRows.length ? runRows.map((run) => (
                <tr key={run.run_id}>
                  <td className="mono">{run.run_id.replace('run_', '')}</td>
                  <td>{run.source === 'x' ? 'X (Twitter)' : run.source === 'youtube' ? 'YouTube' : run.source}</td>
                  <td className="mono">{status?.active_run?.run_id === run.run_id ? (status.active_run.items_saved + status.active_run.items_failed) : '—'}</td>
                  <td><span className={`table-pill pill-${String(run.status).replace(/[^a-z]/g, '')}`}>{run.status}</span></td>
                  <td>{shortDate(run.finished_at || run.started_at || run.relevant_date)}</td>
                </tr>
              )) : (
                <tr><td colSpan={5} className="empty-note">No runs recorded yet. Use “Run now” to start collection.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Secondary: system state strip */}
      <section className="status-strip" aria-label="System state">
        <div className="status-item">
          <CircleCheck size={15} style={{ color: mainState === 'idle' || mainState === 'running' ? GREEN : ORANGE }} />
          <span className="status-item-label">System</span>
          <strong>{mainState}</strong>
          <small role="status" aria-live="polite" aria-atomic="true" title={statusSentence}>{statusSentence}</small>
        </div>
        <div className="status-item">
          <Layers size={15} style={{ color: PURPLE }} />
          <span className="status-item-label">LLM layer</span>
          <strong>{llm ? (llm.enabled ? 'Enabled' : 'Disabled') : 'Unknown'}</strong>
          <small>{llm ? `${llmPendingTotal} pending · ${llmDoneTotal.toLocaleString()} done` : 'No data'}</small>
        </div>
        <div className="status-item">
          <HardDrive size={15} style={{ color: BLUE }} />
          <span className="status-item-label">Disk</span>
          <strong>{status?.disk_space?.status || 'Unknown'}</strong>
          <small>{status?.disk_space?.free_bytes ? `${(status.disk_space.free_bytes / 1024 ** 3).toFixed(1)} GB free` : 'Unavailable'}</small>
        </div>
        <div
          className="status-item"
          title={status?.media ? `${(status.media.pending_download ?? 0).toLocaleString()} pending download · ${(status.media.pending_vision ?? 0).toLocaleString()} pending vision${(status.media.failed ?? 0) > 0 ? ` · ${status.media.failed.toLocaleString()} failed` : ''}` : undefined}
        >
          <ImageIcon size={15} style={{ color: PURPLE }} />
          <span className="status-item-label">X Media &amp; Vision</span>
          <strong style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
            <span>{status?.media ? `${status.media.downloaded.toLocaleString()} downloaded` : 'Unavailable'}</span>
            {status?.media && (status.media.failed ?? 0) > 0 && (
              <span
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
                {status.media.failed.toLocaleString()} failed
              </span>
            )}
          </strong>
          <small>
            {status?.media
              ? `${status.media.processed.toLocaleString()} vision indexed · ${(status.media.pending_download ?? 0).toLocaleString()} pending download · ${(status.media.pending_vision ?? 0).toLocaleString()} pending vision${
                  status.media.unregistered_media_tweets
                    ? ` · ${Number(status.media.unregistered_media_tweets).toLocaleString()} historical queued`
                    : ''
                }`
              : 'No media data'}
          </small>
        </div>
        <div className="status-item">
          <CircleAlert size={15} style={{ color: attention > 0 ? PINK : GREEN }} />
          <span className="status-item-label">{llmAttention > 0 ? 'Attention' : 'Errors'}</span>
          <strong>{llmAttention > 0 ? `${errorsAttention} errors · ${llmAttention} LLM` : attention}</strong>
          <small>{llmAttention > 0 ? `${attention} total need attention` : 'need attention'}</small>
        </div>
      </section>

      {/* Source health — retained functionality, deliberately quieter than charts. */}
      <section className="source-health" aria-label="Source health">
        <div className="section-title">Source health</div>
        <div className="source-grid">
          <SourceCard
            sourceName="x"
            title="X (Twitter)"
            data={xSourceData}
            isRetrying={retryingSources.includes('x')}
            onRetryError={onRetrySourceError}
          />
          <SourceCard
            sourceName="youtube"
            title="YouTube Channels"
            data={ytSourceData}
            isRetrying={retryingSources.includes('youtube')}
            onRetryError={onRetrySourceError}
          />
        </div>
        {queuedBatches != null && queuedBatches > 0 && (
          <button
            type="button"
            className="btn btn-soft retry-queued"
            disabled={retryingSources.includes('x')}
            onClick={() => onRetrySourceError('x', undefined, 'X_BATCH_QUEUED')}
          >
            <RefreshCw size={14} className={retryingSources.includes('x') ? 'spin' : ''} />
            <span>Retry queued batches</span>
          </button>
        )}
      </section>
    </div>
  );
};
