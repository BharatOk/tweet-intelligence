/**
 * DiagnosticsView component.
 * Displays core connection, DB status, outbox size, free disk, last backup,
 * recent error logs, "Export diagnostics" action, and backend start guidance.
 */

import React, { useState, useEffect } from 'react';
import { Activity, Download, Terminal, RefreshCw, CheckCircle, XCircle } from 'lucide-react';
import { ApiClient, SystemStatusData } from '../../api';
import { defaultOutbox } from '../../outbox';
import { formatFriendlyDate } from '../state';

interface DiagnosticsViewProps {
  api: ApiClient;
}

export const DiagnosticsView: React.FC<DiagnosticsViewProps> = ({ api }) => {
  const [status, setStatus] = useState<SystemStatusData | null>(null);
  const [outboxCount, setOutboxCount] = useState<number>(0);
  const [recentErrors, setRecentErrors] = useState<any[]>([]);
  const [isChecking, setIsChecking] = useState<boolean>(false);
  const [isCoreOnline, setIsCoreOnline] = useState<boolean>(false);
  const [exportMessage, setExportMessage] = useState<string | null>(null);
  const [showStartCmd, setShowStartCmd] = useState<boolean>(false);

  const runDiagnosticsCheck = async () => {
    setIsChecking(true);
    try {
      const [statusRes, count, errRes] = await Promise.all([
        api.getStatus(),
        defaultOutbox.count(),
        api.getErrors(5),
      ]);

      if (statusRes.ok && statusRes.data) {
        setStatus(statusRes.data);
        setIsCoreOnline(true);
      } else {
        setIsCoreOnline(false);
      }

      setOutboxCount(count);

      if (errRes.ok && errRes.data) {
        setRecentErrors(errRes.data.errors || []);
      }
    } catch {
      setIsCoreOnline(false);
    } finally {
      setIsChecking(false);
    }
  };

  useEffect(() => {
    runDiagnosticsCheck();
  }, []);

  const handleExportDiagnostics = () => {
    const report = {
      timestamp: new Date().toISOString(),
      core_online: isCoreOnline,
      system_status: status,
      outbox_pending_count: outboxCount,
      recent_errors: recentErrors,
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

    setExportMessage('Diagnostics report downloaded successfully.');
    setTimeout(() => setExportMessage(null), 4000);
  };

  const formatBytes = (bytes: number): string => {
    if (!bytes || bytes <= 0) return '0 B';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    const idx = Math.floor(Math.log(bytes) / Math.log(1024));
    return `${(bytes / Math.pow(1024, idx)).toFixed(2)} ${units[idx]}`;
  };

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
            onClick={runDiagnosticsCheck}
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
              onClick={() => setShowStartCmd(!showStartCmd)}
            >
              <Terminal size={13} />
              <span>Start backend</span>
            </button>
          )}
        </div>

        {/* Database Status */}
        <div className="ti-card">
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>DuckDB Storage</span>
          <div style={{ fontSize: '15px', fontWeight: 600, marginTop: '4px', textTransform: 'capitalize' }}>
            {status?.db?.status || 'Unknown'}
          </div>
          <span style={{ fontSize: '11px', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
            {status?.db?.path || 'data/tweet_intelligence.duckdb'}
          </span>
        </div>

        {/* IndexedDB Outbox Size */}
        <div className="ti-card">
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>IndexedDB Outbox Queue</span>
          <div style={{ fontSize: '20px', fontWeight: 700, fontFamily: 'var(--font-mono)', marginTop: '4px' }}>
            {outboxCount} batches
          </div>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            {outboxCount === 0 ? 'All batches committed to core' : 'Pending loopback replay'}
          </span>
        </div>

        {/* Free Disk Space */}
        <div className="ti-card">
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Free Disk Space</span>
          <div style={{ fontSize: '18px', fontWeight: 600, marginTop: '4px', fontFamily: 'var(--font-mono)' }}>
            {status?.storage?.free_disk_bytes ? formatBytes(status.storage.free_disk_bytes) : 'N/A'}
          </div>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            Data dir: {status?.storage?.data_folder || 'data/'}
          </span>
        </div>

        {/* Last Backup */}
        <div className="ti-card">
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Last Verified Backup</span>
          <div style={{ fontSize: '14px', fontWeight: 500, marginTop: '4px' }}>
            {formatFriendlyDate(status?.storage?.last_backup_at)}
          </div>
        </div>
      </div>

      {/* Start Backend Command Helper */}
      {showStartCmd && (
        <div
          className="ti-card"
          style={{
            backgroundColor: '#0B0F19',
            border: '1px solid var(--accent)',
            gap: '8px',
          }}
        >
          <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--accent-light)' }}>
            To start the backend daemon, run this command in terminal:
          </span>
          <code
            style={{
              padding: '8px 12px',
              backgroundColor: 'var(--bg-surface)',
              borderRadius: '4px',
              fontFamily: 'var(--font-mono)',
              fontSize: '12px',
              color: 'var(--text-primary)',
            }}
          >
            .venv\Scripts\python.exe -m uvicorn backend.tweet_intelligence.core:app --host 127.0.0.1 --port 3010
          </code>
        </div>
      )}

      {/* Error Log Summary */}
      <div className="ti-card" style={{ gap: '10px' }}>
        <h3 style={{ fontSize: '14px', fontWeight: 600 }}>Recent Error Logs</h3>
        {recentErrors.length === 0 ? (
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', padding: '8px 0' }}>
            No recent errors logged in runs.errors.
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
                    {formatFriendlyDate(err.timestamp)}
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
