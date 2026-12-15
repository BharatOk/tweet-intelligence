/**
 * RejectedView component.
 * Dedicated tab listing posts the AI judged pure ads or story/joke posts
 * (hidden from agent manifests). Offers a verdict filter and a Restore
 * button that makes a post visible to agents again.
 * Backend contract: GET /v1/rejected-posts, POST /v1/rejected-posts/{id}/restore.
 */

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { EyeOff, ExternalLink, Undo2, Check, AlertCircle } from 'lucide-react';
import { ApiClient, RejectedPostItem } from '../../api';
import { formatFriendlyDate } from '../state';

interface RejectedViewProps {
  api: ApiClient;
  coreConnected?: boolean;
}

type VerdictFilter = 'all' | 'ad' | 'story';

const PAGE_SIZE = 50;

const FILTERS: Array<{ value: VerdictFilter; label: string }> = [
  { value: 'all', label: 'All' },
  { value: 'ad', label: 'Ads' },
  { value: 'story', label: 'Stories & jokes' },
];

export const RejectedView: React.FC<RejectedViewProps> = ({ api, coreConnected = true }) => {
  const [verdict, setVerdict] = useState<VerdictFilter>('all');
  const [items, setItems] = useState<RejectedPostItem[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [restoring, setRestoring] = useState<Set<string>>(new Set());
  const [statusMessage, setStatusMessage] = useState<{ type: 'success' | 'error'; message: string } | null>(null);
  const requestSeq = useRef(0);
  useEffect(() => () => { requestSeq.current++; }, []);

  const load = useCallback(async (filter: VerdictFilter, nextOffset: number) => {
    const request = ++requestSeq.current;
    setIsLoading(true);
    setLoadError(null);
    try {
      const res = await api.getRejectedPosts(filter, PAGE_SIZE, nextOffset);
      if (request !== requestSeq.current) return;
      if (res.ok && res.data) {
        setItems(res.data.items);
        setTotal(res.data.total);
        setOffset(nextOffset);
      } else {
        setLoadError(res.error?.message || 'Could not load rejected posts.');
      }
    } catch (err: any) {
      if (request === requestSeq.current) setLoadError(err?.message || 'Could not reach Core.');
    } finally {
      if (request === requestSeq.current) setIsLoading(false);
    }
  }, [api]);

  useEffect(() => {
    if (!coreConnected) {
      setLoadError('Core is offline. Rejected posts will load when it reconnects.');
      setItems([]);
      setTotal(0);
      return;
    }
    void load(verdict, 0);
  }, [coreConnected, verdict, load]);

  const handleRestore = async (tweetId: string) => {
    if (restoring.has(tweetId)) return;
    setRestoring(previous => new Set(previous).add(tweetId));
    setStatusMessage(null);
    try {
      const res = await api.restoreRejectedPost(tweetId);
      if (res.ok && res.data?.restored) {
        setStatusMessage({ type: 'success', message: 'Post is visible to agents again.' });
        // Stay on the current page unless the last remaining item on a later page was restored.
        const nextOffset = items.length === 1 && offset > 0 ? Math.max(0, offset - PAGE_SIZE) : offset;
        await load(verdict, nextOffset);
      } else {
        setStatusMessage({ type: 'error', message: res.error?.message || 'Could not restore this post.' });
      }
    } catch (err: any) {
      setStatusMessage({ type: 'error', message: err?.message || 'Could not reach Core.' });
    } finally {
      setRestoring(previous => {
        const next = new Set(previous);
        next.delete(tweetId);
        return next;
      });
    }
  };

  const snippet = (text: string | null) => {
    const value = (text || '').replace(/\s+/g, ' ').trim();
    return value.length > 280 ? `${value.slice(0, 280)}…` : value;
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <EyeOff size={18} style={{ color: 'var(--accent-light)' }} />
          <h2 style={{ fontSize: '18px', fontWeight: 600 }}>Rejected Posts</h2>
        </div>
        <div role="group" aria-label="Filter rejected posts" style={{ display: 'flex', gap: '6px' }}>
          {FILTERS.map(filter => (
            <button
              key={filter.value}
              type="button"
              className={`btn btn-secondary`}
              aria-pressed={verdict === filter.value}
              aria-label={`Filter ${filter.label}`}
              onClick={() => setVerdict(filter.value)}
              style={{ opacity: verdict === filter.value ? 1 : 0.65 }}
            >
              {filter.label}
            </button>
          ))}
        </div>
      </div>

      <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
        Posts the AI classified as pure advertisements or story/joke posts with no actionable GTM content.
        They are hidden from every agent manifest; restoring one shows it to agents again with a fallback description.
      </p>

      {statusMessage && (
        <div
          role="alert"
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '10px 14px',
            borderRadius: '6px',
            backgroundColor: statusMessage.type === 'success' ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)',
            border: `1px solid ${statusMessage.type === 'success' ? '#10B981' : '#EF4444'}`,
            color: statusMessage.type === 'success' ? '#6EE7B7' : '#FCA5A5',
            fontSize: '13px',
          }}
        >
          {statusMessage.type === 'success' ? <Check size={16} /> : <AlertCircle size={16} />}
          <span>{statusMessage.message}</span>
        </div>
      )}

      {loadError && (
        <div className="ti-card" role="alert">
          <p>{loadError}</p>
          {coreConnected && (
            <button type="button" className="btn btn-secondary" onClick={() => void load(verdict, offset)}>Retry</button>
          )}
        </div>
      )}

      {isLoading && items.length === 0 && !loadError && (
        <div className="ti-card" style={{ textAlign: 'center', color: 'var(--text-muted)' }}>Loading rejected posts...</div>
      )}

      {!isLoading && !loadError && items.length === 0 && (
        <div className="ti-card" style={{ textAlign: 'center', color: 'var(--text-muted)' }}>
          No rejected posts for this filter yet.
        </div>
      )}

      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
        {items.map((post) => (
          <div
            key={post.tweet_id}
            className="ti-card"
            style={{ display: 'flex', flexDirection: 'column', gap: '6px', padding: '12px 14px' }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: '10px', alignItems: 'baseline', flexWrap: 'wrap' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                <span className={`status-badge ${post.verdict === 'ad' ? 'error' : 'partial'}`} aria-label={`Verdict ${post.verdict}`}>
                  {post.verdict}
                </span>
                <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>
                  {post.author_name || (post.author_handle ? `@${post.author_handle.replace(/^@/, '')}` : 'Unknown author')}
                </span>
                {post.author_handle && (
                  <span style={{ fontFamily: 'var(--font-mono)', fontSize: '12px', color: 'var(--text-muted)' }}>
                    @{post.author_handle.replace(/^@/, '')}
                  </span>
                )}
                {post.posted_at && (
                  <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>{formatFriendlyDate(post.posted_at)}</span>
                )}
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                {post.url && (
                  <a
                    href={post.url}
                    target="_blank"
                    rel="noreferrer"
                    style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', color: 'var(--accent-light)', fontSize: '12px', textDecoration: 'none' }}
                  >
                    <span>Open post</span>
                    <ExternalLink size={12} />
                  </a>
                )}
                <button
                  type="button"
                  className="btn btn-secondary"
                  aria-label={`Restore post ${post.tweet_id}`}
                  disabled={restoring.has(post.tweet_id)}
                  onClick={() => void handleRestore(post.tweet_id)}
                >
                  <Undo2 size={13} />
                  <span>{restoring.has(post.tweet_id) ? 'Restoring…' : 'Show to agents again'}</span>
                </button>
              </div>
            </div>
            {post.reason && (
              <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                <span style={{ color: 'var(--text-muted)' }}>Reason: </span>{post.reason}
              </div>
            )}
            {post.text && (
              <div style={{ fontSize: '13px', color: 'var(--text-primary)', whiteSpace: 'pre-wrap' }}>
                {snippet(post.text)}
              </div>
            )}
          </div>
        ))}
      </div>

      {total > PAGE_SIZE && !loadError && (
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
          <button
            type="button"
            className="btn btn-secondary"
            aria-label="Previous rejected page"
            disabled={offset === 0 || isLoading}
            onClick={() => void load(verdict, Math.max(0, offset - PAGE_SIZE))}
          >
            Previous
          </button>
          <span role="status" aria-live="polite" style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
            {offset + 1}-{Math.min(offset + PAGE_SIZE, total)} of {total} rejected posts
          </span>
          <button
            type="button"
            className="btn btn-secondary"
            aria-label="Next rejected page"
            disabled={offset + PAGE_SIZE >= total || isLoading}
            onClick={() => void load(verdict, offset + PAGE_SIZE)}
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
};
