/**
 * LinkedIn Experts tab (Wave 72 Area J / D-129).
 * Mirrors ChannelsTab.tsx design language for managing cloud-scraped LinkedIn
 * experts: 100% cloud scraping of full untruncated posts + multi-image
 * carousels with zero LinkedIn login required.
 */

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Plus, Trash2, AlertCircle, RefreshCw, ExternalLink } from 'lucide-react';
import { ApiClient, LinkedInExpert, LinkedInStatusData, defaultApiClient } from '../../api';
import { formatFriendlyDate } from '../state';

export interface LinkedInValidationResult {
  isValid: boolean;
  error?: string;
  handle?: string;
  profileUrl?: string;
}

/**
 * Validates and canonicalizes a LinkedIn profile URL or slug.
 * Accepts:
 *   - https://www.linkedin.com/in/nick-abraham/
 *   - linkedin.com/in/outboundphd?utm_source=...
 *   - nick-abraham (or @nick-abraham)
 */
export function validateLinkedInInput(
  rawInput: string,
  existingExperts: LinkedInExpert[] = []
): LinkedInValidationResult {
  const trimmed = (rawInput || '').trim();
  if (!trimmed) {
    return { isValid: false, error: 'Enter a LinkedIn profile URL (e.g. https://www.linkedin.com/in/nick-abraham/) or slug.' };
  }
  if (trimmed.length > 2048) {
    return { isValid: false, error: 'LinkedIn profile input must not exceed 2048 characters.' };
  }

  let slug = '';
  const looksLikeUrl = /^https?:\/\//i.test(trimmed) || /^(?:www\.)?linkedin\.com\//i.test(trimmed) || trimmed.includes('/');

  if (looksLikeUrl) {
    const withScheme = /^https?:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`;
    let parsed: URL;
    try {
      parsed = new URL(withScheme);
    } catch {
      return { isValid: false, error: 'Invalid LinkedIn profile URL format.' };
    }
    const host = parsed.hostname.toLowerCase();
    if (host !== 'linkedin.com' && !host.endsWith('.linkedin.com')) {
      return { isValid: false, error: 'Only linkedin.com profile URLs (/in/<slug>) are supported.' };
    }
    const match = parsed.pathname.match(/^\/in\/([^/?#]+)/i);
    if (!match || !match[1]) {
      return { isValid: false, error: 'Paste a LinkedIn personal profile link containing /in/<slug>.' };
    }
    slug = decodeURIComponent(match[1]).trim().toLowerCase();
  } else {
    slug = trimmed.replace(/^@/, '').toLowerCase();
  }

  if (!/^[a-z0-9][a-z0-9._-]{1,99}$/.test(slug)) {
    return { isValid: false, error: 'Invalid LinkedIn handle or slug format.' };
  }

  const isDuplicate = existingExperts.some((e) => {
    const existingHandle = (e.handle || e.slug || '').replace(/^@/, '').toLowerCase();
    return existingHandle === slug;
  });
  if (isDuplicate) {
    return { isValid: false, error: `Already tracking @${slug}.` };
  }

  return {
    isValid: true,
    handle: slug,
    profileUrl: `https://www.linkedin.com/in/${slug}/`,
  };
}

function expertBadgeClass(expert: LinkedInExpert): string {
  const status = (expert.status || '').toLowerCase();
  if (expert.last_error || ['error', 'failed', 'partial'].includes(status)) return 'error';
  if (expert.enabled === false || status === 'paused') return 'paused';
  return status || 'active';
}

function expertBadgeLabel(expert: LinkedInExpert): string {
  if (expert.last_error) return 'Error';
  if (expert.status) return expert.status;
  return expert.enabled === false ? 'Paused' : 'Active';
}

const CLOUD_FEED_SETUP_MESSAGE =
  'Cloud feed not yet populated — add APIFY_TOKEN in GitHub Secrets and run the LinkedIn Cloud Collector workflow.';

export interface LinkedInTabProps {
  api?: ApiClient;
}

export const LinkedInTab: React.FC<LinkedInTabProps> = ({ api = defaultApiClient }) => {
  const [experts, setExperts] = useState<LinkedInExpert[]>([]);
  const [linkedInStatus, setLinkedInStatus] = useState<LinkedInStatusData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [inputValue, setInputValue] = useState('');
  const [inputError, setInputError] = useState<string | null>(null);
  const [isAdding, setIsAdding] = useState(false);

  const [isSyncing, setIsSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [removingHandle, setRemovingHandle] = useState<string | null>(null);
  const [togglingHandle, setTogglingHandle] = useState<string | null>(null);

  const mountedRef = useRef(true);
  const loadSeqRef = useRef(0);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      loadSeqRef.current += 1;
    };
  }, []);

  const loadExperts = useCallback(async () => {
    const seq = ++loadSeqRef.current;
    setIsLoading(true);
    try {
      const statusPromise =
        typeof api.getLinkedInStatus === 'function'
          ? api.getLinkedInStatus().catch(() => null)
          : Promise.resolve(null);
      const [res, statusRes] = await Promise.all([api.getLinkedInExperts(), statusPromise]);
      if (!mountedRef.current || seq !== loadSeqRef.current) return;
      if (statusRes && statusRes.ok && statusRes.data) {
        setLinkedInStatus(statusRes.data);
      }
      if (res.ok && res.data) {
        setExperts(res.data.experts || []);
        setLoadError(null);
      } else {
        setLoadError(res.error?.message || 'Could not load tracked LinkedIn experts.');
      }
    } catch (error: any) {
      if (!mountedRef.current || seq !== loadSeqRef.current) return;
      setLoadError(error?.message || 'Could not load tracked LinkedIn experts.');
    } finally {
      if (mountedRef.current && seq === loadSeqRef.current) {
        setIsLoading(false);
      }
    }
  }, [api]);

  useEffect(() => {
    void loadExperts();
  }, [loadExperts]);

  const handleAddExpert = async () => {
    setInputError(null);
    setActionError(null);
    const validation = validateLinkedInInput(inputValue, experts);
    if (!validation.isValid || !validation.profileUrl) {
      setInputError(validation.error || 'Invalid LinkedIn profile URL.');
      return;
    }

    setIsAdding(true);
    try {
      const res = await api.addLinkedInExpert(validation.profileUrl);
      if (!mountedRef.current) return;
      if (res.ok) {
        setInputValue('');
        await loadExperts();
      } else {
        setInputError(res.error?.message || 'Could not add LinkedIn expert.');
      }
    } catch (error: any) {
      if (!mountedRef.current) return;
      setInputError(error?.message || 'Could not add LinkedIn expert.');
    } finally {
      if (mountedRef.current) setIsAdding(false);
    }
  };

  const handleRemoveExpert = async (expert: LinkedInExpert) => {
    const handle = expert.handle || expert.slug || '';
    if (!handle) return;
    setActionError(null);
    setRemovingHandle(handle);
    try {
      const res = await api.deleteLinkedInExpert(handle);
      if (!mountedRef.current) return;
      if (res.ok) {
        setExperts((prev) => prev.filter((item) => (item.handle || item.slug) !== handle));
      } else {
        setActionError(res.error?.message || `Could not remove @${handle}.`);
      }
    } catch (error: any) {
      if (!mountedRef.current) return;
      setActionError(error?.message || `Could not remove @${handle}.`);
    } finally {
      if (mountedRef.current) setRemovingHandle(null);
    }
  };

  const handleToggleExpert = async (expert: LinkedInExpert) => {
    const handle = expert.handle || expert.slug || '';
    if (!handle) return;
    const nextEnabled = expert.enabled === false;
    setActionError(null);
    setTogglingHandle(handle);
    try {
      const res = await api.toggleLinkedInExpert(handle, nextEnabled);
      if (!mountedRef.current) return;
      if (res.ok) {
        setExperts((prev) =>
          prev.map((item) =>
            (item.handle || item.slug) === handle
              ? { ...item, enabled: nextEnabled, status: nextEnabled ? 'active' : 'paused' }
              : item
          )
        );
      } else {
        setActionError(res.error?.message || `Could not update @${handle}.`);
      }
    } catch (error: any) {
      if (!mountedRef.current) return;
      setActionError(error?.message || `Could not update @${handle}.`);
    } finally {
      if (mountedRef.current) setTogglingHandle(null);
    }
  };

  const handleSyncNow = async () => {
    setActionError(null);
    setSyncMessage(null);
    setIsSyncing(true);
    try {
      const res = await api.syncLinkedInNow();
      if (!mountedRef.current) return;
      if (res.ok) {
        const data = res.data;
        if (data?.missing_optional || data?.linkedin_feed_missing) {
          setSyncMessage(CLOUD_FEED_SETUP_MESSAGE);
        } else {
          const posts = typeof data?.posts_fetched === 'number' ? data.posts_fetched : data?.fetched;
          const msg =
            data?.message ||
            (typeof posts === 'number'
              ? `LinkedIn sync completed (${posts} post${posts === 1 ? '' : 's'} fetched).`
              : 'LinkedIn cloud sync triggered.');
          setSyncMessage(msg);
        }
        await loadExperts();
      } else {
        setActionError(res.error?.message || 'Could not start LinkedIn sync.');
      }
    } catch (error: any) {
      if (!mountedRef.current) return;
      setActionError(error?.message || 'Could not start LinkedIn sync.');
    } finally {
      if (mountedRef.current) setIsSyncing(false);
    }
  };

  const statusLastError =
    typeof linkedInStatus?.last_error === 'string' && linkedInStatus.last_error.trim().length > 0
      ? linkedInStatus.last_error.trim()
      : null;

  const showFeedSetupBanner = Boolean(
    !syncMessage &&
      linkedInStatus &&
      (linkedInStatus.missing_optional ||
        linkedInStatus.linkedin_feed_missing ||
        linkedInStatus.post_count === 0)
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {/* Header + Sync Now */}
      <div
        className="ti-card"
        style={{
          display: 'flex',
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '12px',
          flexWrap: 'wrap',
        }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: '3px', flex: 1, minWidth: '220px' }}>
          <h2 style={{ fontSize: '15px', fontWeight: 600, color: 'var(--text-primary)', margin: 0 }}>
            LinkedIn Experts
          </h2>
          <p style={{ fontSize: '12px', color: 'var(--text-muted)', margin: 0 }}>
            100% cloud scraping of full untruncated posts and multi-image carousels — no LinkedIn login needed.
          </p>
        </div>

        <button
          type="button"
          className="btn btn-secondary"
          onClick={() => { void handleSyncNow(); }}
          disabled={isSyncing}
          aria-label="Sync Now"
        >
          <RefreshCw size={14} className={isSyncing ? 'spin' : undefined} />
          <span>{isSyncing ? 'Syncing…' : 'Sync Now'}</span>
        </button>
      </div>

      {/* Add Expert Form */}
      <div className="ti-card" style={{ gap: '8px' }}>
        <label
          htmlFor="linkedin-expert-input"
          style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}
        >
          Add LinkedIn Expert
        </label>

        <div style={{ display: 'flex', gap: '8px' }}>
          <input
            id="linkedin-expert-input"
            type="text"
            className="form-input"
            placeholder="https://www.linkedin.com/in/nick-abraham/ or nick-abraham"
            value={inputValue}
            maxLength={2048}
            onChange={(e) => {
              setInputValue(e.target.value);
              if (inputError) setInputError(null);
            }}
            onKeyDown={(e) => {
              if (e.key === 'Enter') { void handleAddExpert(); }
            }}
            disabled={isAdding}
            aria-describedby={inputError ? 'linkedin-input-error' : undefined}
          />

          <button
            type="button"
            className="btn btn-primary"
            style={{ minWidth: '108px' }}
            onClick={() => { void handleAddExpert(); }}
            disabled={isAdding || !inputValue.trim()}
          >
            {isAdding ? (
              <RefreshCw size={14} className="spin" />
            ) : (
              <>
                <Plus size={14} />
                <span>Add Expert</span>
              </>
            )}
          </button>
        </div>

        {inputError && (
          <div
            id="linkedin-input-error"
            role="alert"
            style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', color: '#F87171' }}
          >
            <AlertCircle size={13} />
            <span>{inputError}</span>
          </div>
        )}
      </div>

      {statusLastError && (
        <div
          role="alert"
          data-testid="linkedin-error-banner"
          className="ti-card"
          style={{
            padding: '10px 12px',
            fontSize: '12px',
            color: '#F87171',
            borderColor: 'var(--status-error, #EF4444)',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <AlertCircle size={14} style={{ flexShrink: 0 }} />
          <span>{statusLastError}</span>
        </div>
      )}

      {showFeedSetupBanner && (
        <div
          role="status"
          data-testid="linkedin-setup-banner"
          className="ti-card"
          style={{
            padding: '10px 12px',
            fontSize: '12px',
            color: 'var(--text-primary)',
            borderColor: 'var(--border-subtle, rgba(148, 163, 184, 0.35))',
          }}
        >
          {CLOUD_FEED_SETUP_MESSAGE}
        </div>
      )}

      {syncMessage && (
        <div
          role="status"
          className="ti-card"
          style={{ padding: '8px 12px', fontSize: '12px', color: 'var(--text-primary)' }}
        >
          {syncMessage}
        </div>
      )}

      {actionError && (
        <div
          role="alert"
          className="ti-card"
          style={{ padding: '8px 12px', fontSize: '12px', color: '#F87171', borderColor: 'var(--status-error, #EF4444)' }}
        >
          {actionError}
        </div>
      )}

      {loadError && (
        <div
          role="alert"
          className="ti-card"
          style={{
            padding: '10px 12px',
            fontSize: '12px',
            color: '#F87171',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '8px',
          }}
        >
          <span>{loadError}</span>
          <button
            type="button"
            className="btn btn-secondary"
            disabled={isLoading}
            onClick={() => { void loadExperts(); }}
          >
            Retry
          </button>
        </div>
      )}

      {/* Experts List */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0 4px' }}>
          <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)' }}>
            TRACKED EXPERTS ({loadError && experts.length === 0 ? 'Unavailable' : experts.length})
          </span>
        </div>

        {experts.length === 0 ? (
          <div
            className="ti-card"
            style={{
              textAlign: 'center',
              padding: '24px 16px',
              color: 'var(--text-muted)',
              fontSize: '13px',
            }}
          >
            {isLoading ? (
              <span role="status">Loading LinkedIn experts…</span>
            ) : loadError ? (
              'Retry to load your tracked LinkedIn experts.'
            ) : (
              'No LinkedIn experts tracked yet. Paste a profile URL above to start cloud scraping.'
            )}
          </div>
        ) : (
          experts.map((expert) => {
            const handle = expert.handle || expert.slug || '';
            const displayName = expert.display_name || handle;
            const profileUrl = expert.profile_url || `https://www.linkedin.com/in/${handle}/`;
            const postCount = expert.post_count ?? 0;
            const mediaCount = expert.media_count ?? 0;

            return (
              <div
                key={handle}
                className="ti-card"
                style={{
                  display: 'flex',
                  flexDirection: 'row',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: '10px 12px',
                  gap: '10px',
                }}
              >
                <div style={{ display: 'flex', flexDirection: 'column', gap: '3px', overflow: 'hidden', flex: 1 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                    <span
                      style={{
                        fontSize: '13px',
                        fontWeight: 600,
                        color: 'var(--text-primary)',
                        whiteSpace: 'nowrap',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                      }}
                      title={displayName}
                    >
                      {displayName}
                    </span>

                    <a
                      href={profileUrl}
                      target="_blank"
                      rel="noreferrer"
                      style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '3px',
                        fontSize: '11px',
                        fontFamily: 'var(--font-mono)',
                        color: 'var(--accent)',
                        textDecoration: 'none',
                      }}
                    >
                      <span>@{handle}</span>
                      <ExternalLink size={11} />
                    </a>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '11px', color: 'var(--text-muted)', flexWrap: 'wrap' }}>
                    <span>
                      {postCount} {postCount === 1 ? 'post' : 'posts'}
                      {mediaCount > 0 ? ` · ${mediaCount} ${mediaCount === 1 ? 'image' : 'images'}` : ''}
                    </span>
                    <span>•</span>
                    <span>Last synced: {formatFriendlyDate(expert.last_synced_at)}</span>
                  </div>

                  {expert.last_error && (
                    <div
                      role="alert"
                      title={expert.last_error}
                      style={{ fontSize: '11px', color: '#F87171', marginTop: '2px', overflowWrap: 'anywhere' }}
                    >
                      <AlertCircle size={11} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
                      {expert.last_error.length > 160 ? `${expert.last_error.slice(0, 160)}…` : expert.last_error}
                    </div>
                  )}
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
                  <span
                    className={`status-badge ${expertBadgeClass(expert)}`}
                    style={{ fontSize: '10px', padding: '1px 6px', textTransform: 'capitalize' }}
                  >
                    {expertBadgeLabel(expert)}
                  </span>

                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ fontSize: '11px', padding: '2px 8px' }}
                    disabled={togglingHandle !== null || removingHandle !== null}
                    onClick={() => { void handleToggleExpert(expert); }}
                    aria-label={`${expert.enabled === false ? 'Enable' : 'Disable'} ${displayName}`}
                    aria-pressed={expert.enabled !== false}
                  >
                    {togglingHandle === handle ? 'Saving…' : expert.enabled === false ? 'Enable' : 'Disable'}
                  </button>

                  <button
                    type="button"
                    className="icon-btn"
                    style={{ color: '#9CA3AF' }}
                    disabled={removingHandle !== null || togglingHandle !== null}
                    onClick={() => { void handleRemoveExpert(expert); }}
                    aria-label={`Remove ${displayName}`}
                    title="Remove LinkedIn expert"
                  >
                    <Trash2 size={15} />
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
