/**
 * ChannelAddModal preview modal before adding a resolved YouTube channel.
 * Shows resolved channel title, handle, canonical URL, verification time, and avatar.
 */

import React from 'react';
import { X, Check } from 'lucide-react';
import { ChannelResolveResponse } from '../../api';
import { formatFriendlyDate } from '../state';
import { useDialogFocus } from './useDialogFocus';

interface ChannelAddModalProps {
  channel: ChannelResolveResponse;
  isAdding: boolean;
  error?: string | null;
  onConfirm: () => void;
  onCancel: () => void;
  returnFocus?: HTMLElement | null;
}

export const ChannelAddModal: React.FC<ChannelAddModalProps> = ({
  channel,
  isAdding,
  error,
  onConfirm,
  onCancel,
  returnFocus,
}) => {
  const dialogRef = useDialogFocus(true, isAdding, onCancel, returnFocus);
  return (
    <div
      ref={dialogRef}
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="preview-modal-title"
    >
      <div className="modal-content" style={{ maxWidth: '400px' }}>
        <div className="modal-header">
          <h3 id="preview-modal-title" style={{ fontSize: '15px', fontWeight: 600 }}>
            Confirm Channel Addition
          </h3>
          <button
            type="button"
            className="icon-btn"
            onClick={onCancel}
            aria-label="Close modal"
            disabled={isAdding}
          >
            <X size={16} />
          </button>
        </div>

        <div className="modal-body">
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            {channel.avatar_url ? (
              <img
                src={channel.avatar_url}
                alt={channel.title}
                style={{ width: '48px', height: '48px', borderRadius: '50%', objectFit: 'cover' }}
              />
            ) : (
              <div
                style={{
                  width: '48px',
                  height: '48px',
                  borderRadius: '50%',
                  backgroundColor: 'var(--bg-surface-elevated)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: '18px',
                  fontWeight: 600,
                  color: 'var(--accent-light)',
                }}
              >
                {((channel.title || (channel as any).name || channel.handle || channel.channel_id || '?').charAt(0)).toUpperCase()}
              </div>
            )}

            <div style={{ display: 'flex', flexDirection: 'column', gap: '2px', overflow: 'hidden' }}>
              <span style={{ fontSize: '15px', fontWeight: 600, color: 'var(--text-primary)' }}>
                {channel.title || (channel as any).name || channel.handle || channel.channel_id}
              </span>
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
                {channel.handle || `@${channel.channel_id}`}
              </span>
            </div>
          </div>

          <div
            style={{
              backgroundColor: 'var(--bg-app)',
              padding: '10px 12px',
              borderRadius: '6px',
              display: 'flex',
              flexDirection: 'column',
              gap: '6px',
              fontSize: '12px',
            }}
          >
            <div>
              <span style={{ color: 'var(--text-muted)' }}>Channel ID: </span>
              <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-primary)' }}>
                {channel.channel_id}
              </span>
            </div>

            <div>
              <span style={{ color: 'var(--text-muted)' }}>Verified at: </span>
              <span style={{ color: 'var(--text-primary)' }}>
                {formatFriendlyDate(channel.verified_at)}
              </span>
            </div>

            <div>
              <span style={{ color: 'var(--text-muted)' }}>Canonical URL: </span>
              <a
                href={channel.canonical_url}
                target="_blank"
                rel="noreferrer"
                style={{ color: 'var(--accent-light)', textDecoration: 'none', wordBreak: 'break-all' }}
              >
                {channel.canonical_url}
              </a>
            </div>
          </div>

          <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
            Adding this channel will immediately initiate a 7-day bootstrap discovery for recent videos.
          </p>
        </div>

        {error && <div role="alert" style={{padding: '0 16px', color: '#FCA5A5'}}>{error}</div>}
        <div className="modal-footer">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={onCancel}
            disabled={isAdding}
          >
            Cancel
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={onConfirm}
            disabled={isAdding}
          >
            <Check size={14} />
            <span>{isAdding ? 'Adding...' : 'Confirm Add'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
