/**
 * Overview tab for Tweet Intelligence popup.
 * Renders status card with plain sentence, separate COMPLETE vs ATTEMPTED dates,
 * next due time, compact counters, primary action buttons (Run now/Pause/Resume),
 * account mismatch blocker alert, and two source cards (X & YouTube).
 */

import React, { useEffect, useState } from 'react';
import { defaultOutbox } from '../../outbox';
import { Play, Pause, ExternalLink, RefreshCw, AlertTriangle } from 'lucide-react';
import { SystemStatusData } from '../../api';
import {
  computeMainSystemState,
  getStatusSentence,
  formatFriendlyDate,
} from '../state';
import { SourceCard } from './SourceCard';

interface OverviewTabProps {
  status: SystemStatusData | null;
  isOffline: boolean;
  isStartingRun?: boolean;
  runError?: string | null;
  /** What the backend says the user can do about it - never dropped by the shell. */
  runErrorAction?: string | null;
  onRunNow: () => void;
  onPauseRun: () => void;
  onResumeRun: () => void;
  onRetryConnection: () => void;
  onRetrySourceError: (source: string, itemUrl?: string, errorCode?: string) => void;
  retryingSources?: string[];
  onOpenXAccount?: () => void;
  onViewProgress?: () => void;
}

export const latestSourceTime = (...values: (string | null | undefined)[]): string | undefined =>
  values.filter((value): value is string => Boolean(value) && Number.isFinite(Date.parse(value!)))
    .sort((a, b) => Date.parse(b) - Date.parse(a))[0];

export const OverviewTab: React.FC<OverviewTabProps> = ({
  status,
  isOffline,
  isStartingRun = false,
  runError = null,
  runErrorAction = null,
  onRunNow,
  onPauseRun,
  onResumeRun,
  onRetryConnection,
  onRetrySourceError,
  retryingSources = [],
  onOpenXAccount,
  onViewProgress,
}) => {
  const [queuedBatches, setQueuedBatches] = useState<number | null>(null);
  useEffect(() => {
    let active = true;
    let request = 0;
    let reading = false;
    const refresh = async () => {
      const current = ++request;
      reading = true;
      try { const count = await defaultOutbox.count(); if (active && current === request) setQueuedBatches(count); }
      catch { if (active && current === request) setQueuedBatches(null); }
      finally { if (current === request) reading = false; }
    };
    void refresh();
    const refreshOnReturn = () => { if (!document.hidden) void refresh(); };
    document.addEventListener('visibilitychange', refreshOnReturn);
    window.addEventListener('focus', refreshOnReturn);
    const timer = window.setInterval(() => { if (!reading) void refresh(); }, 5000);
    return () => { active = false; window.clearInterval(timer); document.removeEventListener('visibilitychange', refreshOnReturn); window.removeEventListener('focus', refreshOnReturn); };
  }, []);
  const mainState = computeMainSystemState(status, isOffline);
  const statusSentence = getStatusSentence(mainState, status, isOffline);

  const isAccountMismatch = Boolean(
    status?.accounts && status.accounts.is_matched === false
  );

  const isRunning = status?.active_run ? status.active_run.status === 'running' : mainState === 'running';
  const isPaused = status?.active_run ? status.active_run.status === 'paused' : mainState === 'paused';

  const defaultSourceData = {
    status: 'idle' as const,
    last_attempted_at: null,
    last_completed_at: null,
    items_count: null,
    coverage_until: null,
    errors: [],
  };

  const xSourceData = status?.sources?.x || defaultSourceData;
  const ytSourceData = status?.sources?.youtube || defaultSourceData;

  const handleOpenX = () => {
    if (onOpenXAccount) {
      onOpenXAccount();
      return;
    }
    if (typeof chrome !== 'undefined' && chrome.tabs?.create) {
      chrome.tabs.create({ url: 'https://x.com' });
    } else if (typeof window !== 'undefined') {
      window.open('https://x.com', '_blank');
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {runError && (
        <div
          role="alert"
          aria-live="assertive"
          style={{
            backgroundColor: 'rgba(220, 38, 38, 0.15)',
            border: '1px solid #DC2626',
            borderRadius: '8px',
            padding: '12px 14px',
            color: '#F87171',
            fontSize: '12px',
          }}
        >
          {runError}
          {runErrorAction && (
            <div style={{ marginTop: '6px', color: '#FCA5A5' }}>{runErrorAction}</div>
          )}
        </div>
      )}

      {status?.disk_space?.message && (
        <div role="alert" style={{ padding: '12px 14px', border: '1px solid #D97706', borderRadius: '8px' }}>
          {status.disk_space.message}
        </div>
      )}

      {/* Account mismatch banner */}
      {isAccountMismatch && (
        <div
          style={{
            backgroundColor: 'rgba(220, 38, 38, 0.15)',
            border: '1px solid #DC2626',
            borderRadius: '8px',
            padding: '12px 14px',
            display: 'flex',
            flexDirection: 'column',
            gap: '8px',
          }}
          role="alert"
          aria-live="assertive"
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#F87171', fontWeight: 600 }}>
            <AlertTriangle size={16} />
            <span>Different X account detected</span>
          </div>

          <p style={{ fontSize: '12px', color: '#E5E7EB' }}>
            Detected: <strong>{status?.accounts?.detected_x_handle || 'None'}</strong> | Expected: <strong>{status?.accounts?.expected_x_handle}</strong>. Ingestion blocked until account is switched or bound in Settings.
          </p>

          <button
            type="button"
            className="btn btn-secondary"
            style={{ alignSelf: 'flex-start', minHeight: '30px', padding: '4px 10px', fontSize: '12px' }}
            onClick={handleOpenX}
          >
            <ExternalLink size={13} />
            <span>Open X</span>
          </button>
        </div>
      )}

      {/* Main Status Card */}
      <div className="status-card" role="region" aria-label="System status card">
        <div className="status-card-header">
          <span className={`status-badge ${mainState}`}>
            {mainState}
          </span>

          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            Next due: {formatFriendlyDate(status?.schedule?.next_due_time)}
          </span>
        </div>

        <div className="status-sentence" role="status" aria-live="polite" aria-atomic="true">
          {statusSentence}
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px', fontSize: '11px', marginTop: '2px' }}>
          <div>
            <span style={{ color: 'var(--text-muted)' }}>Last attempted: </span>
            <span style={{ color: 'var(--text-primary)' }}>
              {formatFriendlyDate(
                latestSourceTime(status?.sources?.x?.last_attempted_at, status?.sources?.youtube?.last_attempted_at)
              )}
            </span>
          </div>

          <div>
            <span style={{ color: 'var(--text-muted)' }}>Last complete: </span>
            <span style={{ color: 'var(--text-primary)' }}>
              {formatFriendlyDate(
                latestSourceTime(status?.sources?.x?.last_completed_at, status?.sources?.youtube?.last_completed_at)
              )}
            </span>
          </div>
        </div>

        {/* Compact Counters */}
        <div className="counters-grid">
          <div className="counter-box">
            <span className="counter-value">
              {status?.counters?.new_saved ?? 'Unavailable'}
            </span>
            <span className="counter-label">Saved items</span>
          </div>

          <div className="counter-box">
            <span
              className="counter-value"
              style={{
                color: (status?.counters?.need_attention ?? 0) > 0 ? '#F87171' : 'var(--text-primary)',
              }}
            >
              {status?.counters?.need_attention ?? 'Unavailable'}
            </span>
            <span className="counter-label">Need attention</span>
          </div>

          <div className="counter-box">
            <span className="counter-value">
              {queuedBatches ?? 'Unavailable'}
            </span>
            <span className="counter-label">Queued batches</span>
          </div>
        </div>

        {/* Primary Action Buttons */}
        <div style={{ display: 'flex', gap: '8px', marginTop: '8px' }}>
          {isOffline ? (
            <button
              type="button"
              className="btn btn-primary"
              style={{ width: '100%' }}
              onClick={onRetryConnection}
            >
              <RefreshCw size={14} />
              <span>Retry connection</span>
            </button>
          ) : isRunning ? (
            <>
              <button
                type="button"
                className="btn btn-secondary"
                style={{ flex: 1 }}
                onClick={onPauseRun}
              >
                <Pause size={14} />
                <span>Pause</span>
              </button>
              {onViewProgress && (
                <button
                  type="button"
                  className="btn btn-primary"
                  style={{ flex: 1 }}
                  onClick={onViewProgress}
                >
                  View progress
                </button>
              )}
            </>
          ) : isPaused ? (
            <button
              type="button"
              className="btn btn-primary"
              style={{ width: '100%' }}
              onClick={onResumeRun}
            >
              <Play size={14} />
              <span>Resume</span>
            </button>
          ) : (
            <>
              <button
                type="button"
                className="btn btn-primary"
                style={{ width: '100%' }}
                disabled={isAccountMismatch || isStartingRun}
                onClick={onRunNow}
              >
                {isStartingRun ? (
                  <>
                    <RefreshCw size={14} className="spin" />
                    <span>Starting run...</span>
                  </>
                ) : (
                  <>
                    <Play size={14} />
                    <span>Run now</span>
                  </>
                )}
              </button>
              {isStartingRun && onViewProgress && (
                <button type="button" className="btn btn-secondary" style={{ width: '100%', marginTop: '6px' }} onClick={onViewProgress}>
                  View progress
                </button>
              )}
            </>
          )}
        </div>
        {queuedBatches != null && queuedBatches > 0 && (
          <button type="button" className="btn btn-secondary" style={{ width: '100%', marginTop: '8px' }}
            disabled={retryingSources.includes('x')}
            onClick={() => onRetrySourceError('x', undefined, 'X_BATCH_QUEUED')}>
            <RefreshCw size={14} />
            <span>Retry queued batches</span>
          </button>
        )}
      </div>

      {/* Source Cards */}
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
  );
};
