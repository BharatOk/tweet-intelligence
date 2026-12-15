/**
 * SourceCard component representing X or YouTube collection status.
 * Shows status chip, items count, coverage date, last success time,
 * plain error list with action, and individual retry button.
 */

import React from 'react';
import { RefreshCw, AlertCircle } from 'lucide-react';
import { formatFriendlyDate } from '../state';

export interface SourceData {
  status: 'idle' | 'running' | 'paused' | 'error' | 'partial' | 'needs_user';
  last_attempt_at?: string | null;
  last_attempted_at?: string | null;
  last_complete_at?: string | null;
  last_completed_at?: string | null;
  items_count: number | null;
  coverage_until: string | null;
  coverage_label?: string | null;
  errors: Array<{
    code: string;
    message: string;
    action?: string;
    retryable?: boolean;
    retry_after?: string | null;
    item_url?: string;
  }>;
}

interface SourceCardProps {
  sourceName: 'x' | 'youtube';
  title: string;
  data: SourceData;
  onRetryError?: (source: string, itemUrl?: string, errorCode?: string) => void;
  isRetrying?: boolean;
}

export const SourceCard: React.FC<SourceCardProps> = ({
  sourceName,
  title,
  data,
  onRetryError,
  isRetrying = false,
}) => {
  const getStatusChipClass = (status: string) => {
    switch (status) {
      case 'running':
        return 'status-badge running';
      case 'paused':
        return 'status-badge paused';
      case 'error':
        return 'status-badge error';
      case 'partial':
        return 'status-badge partial';
      case 'needs_user':
        return 'status-badge blocker';
      case 'idle':
      default:
        return 'status-badge idle';
    }
  };

  const getStatusLabel = (status: string) => {
    switch (status) {
      case 'running':
        return 'Running';
      case 'paused':
        return 'Paused';
      case 'error':
        return 'Error';
      case 'partial':
        return 'Partial';
      case 'needs_user':
        return 'Needs User';
      case 'idle':
      default:
        return 'Ready';
    }
  };

  return (
    <div className="ti-card" role="region" aria-label={`${title} collection status`}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <h3 style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-primary)' }}>
          {title}
        </h3>
        <span className={getStatusChipClass(data.status)}>
          {getStatusLabel(data.status)}
        </span>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', fontSize: '12px' }}>
        <div>
          <span style={{ color: 'var(--text-muted)' }}>Stored records: </span>
          <span style={{ fontWeight: 600, color: 'var(--text-primary)', fontFamily: 'var(--font-mono)' }}>
            {data.items_count == null ? 'Unavailable' : data.items_count.toLocaleString()}
          </span>
        </div>

        <div>
          <span style={{ color: 'var(--text-muted)' }}>Coverage: </span>
          <span style={{ color: 'var(--text-primary)' }}>
            {data.coverage_label || (data.coverage_until ? formatFriendlyDate(data.coverage_until) : 'Unknown')}
          </span>
        </div>

        <div style={{ gridColumn: 'span 2' }}>
          <span style={{ color: 'var(--text-muted)' }}>Last complete: </span>
          <span style={{ color: 'var(--text-primary)' }}>
            {formatFriendlyDate(data.last_complete_at || data.last_completed_at)}
          </span>
        </div>
      </div>

      {sourceName === 'x' && ['partial', 'error'].includes(data.status) && !data.errors?.length && onRetryError && (
        <button type="button" className="btn btn-secondary"
          aria-label={`Retry ${title} collection`} disabled={isRetrying}
          onClick={() => onRetryError('x')}>
          <RefreshCw size={12} className={isRetrying ? 'spin' : ''} />
          <span>Retry collection</span>
        </button>
      )}

      {data.errors && data.errors.length > 0 && (
        <div
          style={{
            marginTop: '6px',
            paddingTop: '8px',
            borderTop: '1px solid var(--border-subtle)',
            display: 'flex',
            flexDirection: 'column',
            gap: '8px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', color: '#F87171', fontWeight: 600 }}>
            <AlertCircle size={14} />
            <span>Errors ({data.errors.length}):</span>
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
            {data.errors.map((err, idx) => (
              <div
                key={idx}
                style={{
                  backgroundColor: 'rgba(239, 68, 68, 0.08)',
                  border: '1px solid rgba(239, 68, 68, 0.3)',
                  borderRadius: '6px',
                  padding: '8px 10px',
                  width: '100%',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '8px',
                  fontSize: '12px',
                }}
              >
                <div style={{ display: 'flex', flexDirection: 'column', gap: '2px', overflow: 'hidden' }}>
                  <span style={{ color: 'var(--text-primary)', fontWeight: 500 }}>
                    {err.message}
                  </span>
                  {err.retry_after && <span>Retry available after {formatFriendlyDate(err.retry_after)}</span>}
                  {err.action && (
                    <span style={{ color: 'var(--text-secondary)', fontSize: '11px' }}>
                      {err.action}
                    </span>
                  )}
                </div>

                {(err.retryable !== false || (sourceName === 'x' && ['MANUAL_RUN_FAILED', 'SCHEDULED_X_RUN_FAILED'].includes(err.code))) && onRetryError && (
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ minHeight: '28px', padding: '2px 8px', fontSize: '11px' }}
                    onClick={() => onRetryError(sourceName, err.item_url, err.code)}
                    disabled={isRetrying || Boolean(err.retry_after && Date.parse(err.retry_after) > Date.now())}
                    aria-label={`Retry ${title} error`}
                  >
                    <RefreshCw size={12} className={isRetrying ? 'spin' : ''} />
                    <span>Retry</span>
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
