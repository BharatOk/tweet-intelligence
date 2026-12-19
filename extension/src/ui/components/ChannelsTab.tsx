/**
 * Channels tab for managing YouTube channels.
 * Features inline handle/URL input with validation, preview modal,
 * channel rows with toggle, status, last-checked date, and soft removal confirmation.
 */

import React, { useEffect, useRef, useState } from 'react';
import { Plus, Trash2, AlertCircle, RefreshCw } from 'lucide-react';
import {
  ApiClient,
  ChannelItem,
  ChannelResolveResponse,
  ChannelVideoItem,
  ErrorLog,
  defaultApiClient,
} from '../../api';
import { validateChannelInput, formatFriendlyDate } from '../state';
import { ChannelAddModal } from './ChannelAddModal';
import { useDialogFocus } from './useDialogFocus';

interface ChannelVideoInfo {
  items: ChannelVideoItem[];
  total: number;
  stored_count?: number;
  pending_count?: number;
  attention_count?: number;
  error?: string;
}

/** Display label for any observed transcript status; unknown values stay literal. */
function transcriptStatusLabel(status: string): string {
  const labels: Record<string, string> = {
    complete: 'Stored',
    pending: 'Queued - not yet stored',
    fetching: 'Fetching - not yet stored',
    partial: 'Partial transcript',
    no_captions: 'No captions',
    no_matching_language: 'No matching language',
    captions_disabled: 'Captions disabled',
    blocked: 'Blocked by YouTube',
    unavailable: 'Video unavailable',
    timeout: 'Fetch timed out',
    failed: 'Fetch failed',
    cancelled: 'Cancelled',
  };
  return labels[status.toLowerCase()] || status.replace(/_/g, ' ');
}

function formatRetryAfterLabel(retryAfter: string): string {
  const parsed = Date.parse(retryAfter);
  if (!Number.isNaN(parsed) && parsed <= Date.now()) {
    return 'Retry due (next sync)';
  }
  return `Next retry: ${formatFriendlyDate(retryAfter)}`;
}

function summarizeVideos(info: (ChannelVideoInfo & { stored_count?: number; pending_count?: number; attention_count?: number }) | undefined) {
  if (!info) return null;
  if (typeof info.stored_count === 'number' && typeof info.pending_count === 'number' && typeof info.attention_count === 'number') {
    return { stored: info.stored_count, pending: info.pending_count, attention: info.attention_count, total: info.total };
  }
  let stored = 0;
  let pending = 0;
  let attention = 0;
  for (const video of info.items) {
    if (video.transcript_status === 'complete') stored += 1;
    else if (video.transcript_status === 'pending' || video.transcript_status === 'fetching') pending += 1;
    else attention += 1;
  }
  return { stored, pending, attention, total: info.total };
}

interface ChannelsTabProps {
  api?: ApiClient;
  channels: ChannelItem[];
  isLoading: boolean;
  loadError?: string | null;
  onRetryLoad?: () => void;
  onResolveChannel: (input: string) => Promise<ChannelResolveResponse | null>;
  onAddChannel: (channelId: string, metadata?: { name?: string; handle?: string; rss_url?: string }) => Promise<boolean>;
  onToggleChannel: (channelId: string, enabled: boolean) => Promise<void>;
  onUpdateLanguages?: (channelId: string, languages: string[]) => Promise<boolean>;
  onDeleteChannel: (channelId: string) => Promise<void>;
}

export const ChannelsTab: React.FC<ChannelsTabProps> = ({
  api = defaultApiClient,
  channels,
  isLoading,
  loadError = null,
  onRetryLoad,
  onResolveChannel,
  onAddChannel,
  onToggleChannel,
  onUpdateLanguages,
  onDeleteChannel,
}) => {
  const [inputValue, setInputValue] = useState('');
  const [inputError, setInputError] = useState<string | null>(null);
  const [isResolving, setIsResolving] = useState(false);
  const previewOpener = useRef<HTMLElement | null>(null);
  const [resolvedChannel, setResolvedChannel] = useState<ChannelResolveResponse | null>(null);
  const [isAdding, setIsAdding] = useState(false);
  const [addError, setAddError] = useState<string | null>(null);
  const [languageDrafts,setLanguageDrafts]=useState<Record<string,string>>({});
  const [languageMessages,setLanguageMessages]=useState<Record<string,string>>({});
  const [savingLanguage,setSavingLanguage]=useState<string|null>(null);
  const saveLanguages=async(c:ChannelItem)=>{
    const languages=[...new Set((languageDrafts[c.channel_id] ?? c.preferred_languages.join(', ')).split(',').map(value=>value.trim()).filter(Boolean))];
    if(!languages.length || languages.some(value=>! /^[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8})*$/.test(value))){
      setLanguageMessages(previous=>({...previous,[c.channel_id]:'Enter language codes such as en, es, or en-US.'}));return;
    }
    setSavingLanguage(c.channel_id);
    try{
      const ok=await onUpdateLanguages?.(c.channel_id,languages);
      setLanguageMessages(previous=>({...previous,[c.channel_id]:ok?'Saved. Applies to the next channel run.':'Could not save languages. Retry.'}));
    }catch(error:any){setLanguageMessages(previous=>({...previous,[c.channel_id]:error?.message || 'Could not save languages. Retry.'}));}
    finally{setSavingLanguage(null);}
  };


  // Soft removal modal state
  const [channelToRemove, setChannelToRemove] = useState<ChannelItem | null>(null);
  const [isRemoving, setIsRemoving] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [togglingChannel, setTogglingChannel] = useState<string | null>(null);

  // Video status and the error ledger are loaded from existing read-only Core
  // endpoints. Neither writes to the DB, and neither is tied to the 5s channel
  // poll - a full per-channel video list is fetched once per channel identity.
  const channelsRef = useRef(channels);
  channelsRef.current = channels;
  const channelKey = channels.map(c => c.channel_id).join('|');
  const [videoInfo, setVideoInfo] = useState<Record<string, ChannelVideoInfo>>({});
  const [youtubeErrors, setYoutubeErrors] = useState<ErrorLog[]>([]);
  const [youtubeErrorTotal, setYoutubeErrorTotal] = useState(0);
  const [youtubeErrorHasMore, setYoutubeErrorHasMore] = useState(false);
  const [errorsLoading, setErrorsLoading] = useState(false);
  const [errorsError, setErrorsError] = useState<string | null>(null);
  const mountedRef = useRef(true);
  const videoSeqRef = useRef<Record<string, number>>({});
  const errorsSeqRef = useRef(0);
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      errorsSeqRef.current++;
    };
  }, []);

  const loadVideos = async (channelId: string) => {
    const seq = (videoSeqRef.current[channelId] = (videoSeqRef.current[channelId] || 0) + 1);
    try {
      const res = await api.getChannelVideos(channelId, 500);
      if (!mountedRef.current || videoSeqRef.current[channelId] !== seq) return;
      if (res.ok && res.data) {
        const d = res.data;
        setVideoInfo(prev => ({ ...prev, [channelId]: { items: d.items || [], total: d.total, stored_count: d.stored_count, pending_count: d.pending_count, attention_count: d.attention_count } }));
      } else {
        setVideoInfo(prev => ({ ...prev, [channelId]: { items: [], total: 0, error: res.error?.message || 'Video status unavailable.' } }));
      }
    } catch (error: any) {
      if (!mountedRef.current || videoSeqRef.current[channelId] !== seq) return;
      setVideoInfo(prev => ({ ...prev, [channelId]: { items: [], total: 0, error: error?.message || 'Video status unavailable.' } }));
    }
  };

  useEffect(() => {
    let cancelled = false;
    const ids = channelsRef.current.map(c => c.channel_id).filter(id => !videoInfo[id]);
    // These reads decode transcript artifacts and are slow under load; two at
    // a time keeps Core responsive while counts appear progressively.
    const load = async () => {
      for (let i = 0; i < ids.length; i += 2) {
        if (cancelled) return;
        await Promise.all(ids.slice(i, i + 2).map(async id => {
          const seq = (videoSeqRef.current[id] = (videoSeqRef.current[id] || 0) + 1);
          try {
            const res = await api.getChannelVideos(id, 500);
            if (cancelled || !mountedRef.current || videoSeqRef.current[id] !== seq) return;
            if (res.ok && res.data) {
              const d = res.data;
              setVideoInfo(prev => ({ ...prev, [id]: { items: d.items || [], total: d.total, stored_count: d.stored_count, pending_count: d.pending_count, attention_count: d.attention_count } }));
            } else {
              setVideoInfo(prev => ({ ...prev, [id]: { items: [], total: 0, error: res.error?.message || 'Video status unavailable.' } }));
            }
          } catch {
            if (!cancelled && mountedRef.current && videoSeqRef.current[id] === seq) {
              setVideoInfo(prev => ({ ...prev, [id]: { items: [], total: 0, error: 'Video status unavailable.' } }));
            }
          }
        }));
      }
    };
    void load();
    return () => { cancelled = true; };
    // Keyed on channel identity only: the 5s poll must not re-fetch every list.
  }, [api, channelKey]);

  const loadErrors = async () => {
    const seq = ++errorsSeqRef.current;
    setErrorsLoading(true);
    try {
      const res = await api.getYoutubeErrors(100);
      if (!mountedRef.current || seq !== errorsSeqRef.current) return;
      if (res.ok && res.data) {
        setYoutubeErrors(res.data.items || []);
        setYoutubeErrorTotal(res.data.total);
        setYoutubeErrorHasMore(res.data.has_more);
        setErrorsError(null);
      } else {
        setYoutubeErrors([]);
        setYoutubeErrorTotal(0);
        setYoutubeErrorHasMore(false);
        setErrorsError(res.error?.message || 'Could not read YouTube errors.');
      }
    } catch (error: any) {
      if (!mountedRef.current || seq !== errorsSeqRef.current) return;
      setErrorsError(error?.message || 'Could not read YouTube errors.');
    } finally {
      if (mountedRef.current && seq === errorsSeqRef.current) setErrorsLoading(false);
    }
  };

  useEffect(() => { void loadErrors(); }, [api]);

  const removalRef = useDialogFocus(!!channelToRemove, isRemoving, () => setChannelToRemove(null));
  const handleToggle = async (channel: ChannelItem) => {
    setActionError(null);
    setTogglingChannel(channel.channel_id);
    try { await onToggleChannel(channel.channel_id, !channel.enabled); }
    catch (error: any) { setActionError(error?.message || 'Could not change channel tracking. Retry.'); }
    finally { setTogglingChannel(null); }
  };

  const handleAddClick = async () => {
    setInputError(null);
    const validation = validateChannelInput(inputValue, channels);

    if (!validation.isValid) {
      setInputError(validation.error || 'Invalid input');
      return;
    }

    // Resolving disables and blurs the input/button before the preview mounts.
    previewOpener.current = document.activeElement as HTMLElement | null;
    setIsResolving(true);
    try {
      const res = await onResolveChannel(validation.normalizedInput!);
      if (res) {
        setAddError(null);
        setResolvedChannel(res);
      } else {
        setInputError('Could not resolve channel. Check the handle or connection.');
      }
    } catch (err: any) {
      setInputError(err?.message || 'Failed to resolve channel');
    } finally {
      setIsResolving(false);
    }
  };

  const handleConfirmAdd = async () => {
    if (!resolvedChannel) return;
    setIsAdding(true);
    setAddError(null);
    try {
      const ok = await onAddChannel(resolvedChannel.channel_id, {
        name: resolvedChannel.title,
        handle: resolvedChannel.handle || undefined,
        rss_url: resolvedChannel.rss_url,
      });
      if (ok) {
        setResolvedChannel(null);
        setInputValue('');
      } else {
        setAddError('Failed to save channel to database. Retry when Core is available.');
      }
    } catch (error: any) {
      setAddError(error?.message || 'Could not add this channel. Retry when Core is available.');
    } finally {
      setIsAdding(false);
    }
  };

  const handleConfirmRemove = async () => {
    if (!channelToRemove) return;
    setIsRemoving(true);
    setActionError(null);
    try {
      await onDeleteChannel(channelToRemove.channel_id);
      setChannelToRemove(null);
    } catch (error: any) {
      setActionError(error?.message || 'Could not stop tracking this channel. Retry.');
    } finally {
      setIsRemoving(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {/* Add Channel Input Section */}
      <div className="ti-card" style={{ gap: '8px' }}>
        <label
          htmlFor="channel-input"
          style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}
        >
          Add YouTube Channel
        </label>

        <div style={{ display: 'flex', gap: '8px' }}>
          <input
            id="channel-input"
            type="text"
            className="form-input"
            placeholder="Channel @handle or HTTPS URL"
            value={inputValue}
            maxLength={2048}
            onChange={(e) => {
              setInputValue(e.target.value);
              if (inputError) setInputError(null);
            }}
            onKeyDown={(e) => {
              if (e.key === 'Enter') handleAddClick();
            }}
            disabled={isResolving}
            aria-describedby={inputError ? 'channel-input-error' : undefined}
          />

          <button
            type="button"
            className="btn btn-primary"
            style={{ minWidth: '72px' }}
            onClick={handleAddClick}
            disabled={isResolving || !inputValue.trim()}
          >
            {isResolving ? (
              <RefreshCw size={14} className="spin" />
            ) : (
              <>
                <Plus size={14} />
                <span>Add</span>
              </>
            )}
          </button>
        </div>

        {inputError && (
          <div
            id="channel-input-error"
            role="alert"
            style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', color: '#F87171' }}
          >
            <AlertCircle size={13} />
            <span>{inputError}</span>
          </div>
        )}
      </div>

      {actionError && <div role="alert">{actionError}</div>}

      {loadError && <div role="alert">
        {loadError} {channels.length > 0 ? 'Showing last loaded channels.' : 'The tracked channel list is unavailable.'}
        {onRetryLoad && <button type="button" className="btn btn-secondary" disabled={isLoading} onClick={onRetryLoad}>Retry channel list</button>}
      </div>}

      {/* Channels List */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0 4px' }}>
          <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)' }}>
            TRACKED CHANNELS ({loadError && channels.length === 0 ? 'Unavailable' : channels.length})
          </span>
        </div>

        {channels.length === 0 ? (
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
              <span role="status">
                <span style={{ display: 'block', marginBottom: '10px' }}>Waking Core…</span>
                {[0, 1, 2].map((i) => (
                  <span key={i} style={{ display: 'block', height: '44px', borderRadius: '6px', backgroundColor: 'var(--bg-surface-elevated)', opacity: 0.55, marginBottom: '8px' }} />
                ))}
              </span>
            ) : loadError ? 'Retry to load your tracked channels.' : 'Add the channels you learn from.'}
          </div>
        ) : (
          channels.map((c) => (
            <div
              key={c.channel_id}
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
              <div style={{ display: 'flex', flexDirection: 'column', gap: '2px', overflow: 'hidden', flex: 1 }}>
                <span
                  style={{
                    fontSize: '13px',
                    fontWeight: 600,
                    color: 'var(--text-primary)',
                    whiteSpace: 'nowrap',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                  }}
                  title={c.title || c.name || c.channel_id}
                >
                  {c.title || c.name || c.channel_id}
                </span>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '11px', color: 'var(--text-muted)' }}>
                  <span style={{ fontFamily: 'var(--font-mono)' }}>
                    {c.handle || `@${c.channel_id.slice(0, 10)}`}
                  </span>
                  <span>•</span>
                  <span>Checked: {formatFriendlyDate(c.last_checked_at)}</span>
                </div>
                {(() => {
                  const info = videoInfo[c.channel_id];
                  const summary = summarizeVideos(info);
                  const failing = (info?.items || []).filter(v => !['complete', 'pending', 'fetching'].includes(v.transcript_status));
                  const stale = (info?.items || []).filter(v => v.transcript_status === 'pending' && (v.transcript_error || v.retry_after));
                  return (
                    <>
                      {!info && (
                        <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>
                          Loading video counts…
                        </div>
                      )}
                      {summary && (
                        <div style={{ display: 'flex', gap: '10px', fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px', flexWrap: 'wrap' }}>
                          <span>Stored: {summary.stored} of {summary.total}</span>
                          <span>Not yet stored: {summary.pending}</span>
                          {summary.attention > 0 && <span style={{ color: '#F87171' }}>Needs attention: {summary.attention}</span>}
                          <button type="button" className="btn btn-secondary" style={{ padding: '0 6px', fontSize: '10px' }}
                            aria-label={`Refresh video status for ${c.title || c.name || c.channel_id}`}
                            onClick={() => { void loadVideos(c.channel_id); }}>
                            Refresh
                          </button>
                        </div>
                      )}
                      {info?.error && (
                        <div role="alert" style={{ fontSize: '11px', color: '#F87171', marginTop: '4px' }}>
                          {info.error}
                          <button type="button" className="btn btn-secondary" style={{ marginLeft: '6px', fontSize: '10px' }}
                            onClick={() => { void loadVideos(c.channel_id); }}>Retry</button>
                        </div>
                      )}
                      {c.last_error && (
                        <div role="alert" title={c.last_error}
                          style={{ fontSize: '11px', color: '#F87171', marginTop: '4px', overflowWrap: 'anywhere' }}>
                          <AlertCircle size={11} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
                          Channel: {c.last_error.length > 160 ? `${c.last_error.slice(0, 160)}…` : c.last_error}
                        </div>
                      )}
                      {failing.length > 0 && (
                        <details style={{ marginTop: '4px' }}>
                          <summary style={{ fontSize: '11px', color: '#F87171', cursor: 'pointer' }}>
                            {failing.length} video transcript error(s)
                          </summary>
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginTop: '4px' }}>
                            {failing.map(v => (
                              <div key={v.video_id} style={{ fontSize: '11px', color: 'var(--text-primary)', overflowWrap: 'anywhere' }}>
                                <strong>{v.title || v.video_id}</strong> — {transcriptStatusLabel(v.transcript_status)}
                                {v.retry_after && (
                                  <div style={{ color: 'var(--text-muted)' }}>
                                    {formatRetryAfterLabel(v.retry_after)}
                                  </div>
                                )}
                                {v.transcript_error && <div style={{ color: '#F87171' }}>{v.transcript_error}</div>}
                                {(v.transcripts || []).map((track, i) => track.completion_error && (
                                  <div key={i} style={{ color: '#F87171' }}>
                                    Track {track.language || '?'}: {track.completion_error}
                                  </div>
                                ))}
                              </div>
                            ))}
                          </div>
                        </details>
                      )}
                      {stale.length > 0 && (
                        <details style={{ marginTop: '4px' }}>
                          <summary style={{ fontSize: '11px', color: 'var(--text-muted)', cursor: 'pointer' }}>
                            {stale.length} pending video(s) with a last-attempt error
                          </summary>
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginTop: '4px' }}>
                            {stale.map(v => (
                              <div key={v.video_id} style={{ fontSize: '11px', color: 'var(--text-muted)', overflowWrap: 'anywhere' }}>
                                <strong>{v.title || v.video_id}</strong>
                                {v.transcript_error && <> — Last attempt: {v.transcript_error}</>}
                                {v.retry_after && <div>{formatRetryAfterLabel(v.retry_after)}</div>}
                              </div>
                            ))}
                          </div>
                        </details>
                      )}
                    </>
                  );
                })()}
                {onUpdateLanguages && <div style={{display:'flex',gap:'6px',flexWrap:'wrap',marginTop:'6px'}}>
                  <input aria-label={`Preferred languages for ${c.title || c.name || c.channel_id}`} className="form-input" style={{maxWidth:'180px'}}
                    value={languageDrafts[c.channel_id] ?? c.preferred_languages.join(', ')}
                    onChange={event=>setLanguageDrafts(previous=>({...previous,[c.channel_id]:event.target.value}))}/>
                  <button type="button" className="btn btn-secondary" aria-label={`Save languages for ${c.title || c.name || c.channel_id}`} disabled={savingLanguage!==null} onClick={()=>saveLanguages(c)}>
                    {savingLanguage===c.channel_id?'Saving...':'Save languages'}
                  </button>
                  {languageMessages[c.channel_id] && <span role="status" style={{width:'100%',fontSize:'11px'}}>{languageMessages[c.channel_id]}</span>}
                </div>}
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                {/* Channel Status Chip */}
                <span
                  className={`status-badge ${['error','partial','failed','needs_user'].includes(c.status || '') ? 'error' : c.enabled ? (c.status || 'idle') : 'paused'}`}
                  style={{ fontSize: '10px', padding: '1px 6px', textTransform: 'capitalize' }}
                >
                  {c.status || (c.enabled ? 'Active' : 'Paused')}
                </span>

                {/* Enabled Toggle Switch */}
                <label
                  style={{ display: 'flex', alignItems: 'center', cursor: 'pointer' }}
                  title={c.enabled ? 'Enabled' : 'Paused'}
                >
                  <input
                    type="checkbox"
                    checked={c.enabled}
                    disabled={togglingChannel !== null || isRemoving}
                    onChange={() => { void handleToggle(c); }}
                    style={{ width: '16px', height: '16px', cursor: 'pointer', accentColor: 'var(--accent)' }}
                    aria-label={`Toggle tracking for ${c.title || c.name || c.channel_id}`}
                  />
                </label>

                {/* Soft Remove Overflow Action */}
                <button
                  type="button"
                  className="icon-btn"
                  style={{ color: '#9CA3AF' }}
                  onClick={() => { setActionError(null); setChannelToRemove(c); }}
                  aria-label={`Remove ${c.title || c.name || c.channel_id}`}
                  title="Stop tracking channel"
                >
                  <Trash2 size={15} />
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      {/* YouTube transcript errors: the recorded ledger (past) plus whatever
          the pipeline records next (future). One generic surface - no error-code
          special cases, so every future error becomes visible automatically. */}
      <div className="ti-card" style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h3 style={{ fontSize: '13px', fontWeight: 600 }}>YouTube transcript errors</h3>
          <button type="button" className="btn btn-secondary" disabled={errorsLoading} onClick={() => { void loadErrors(); }}>
            {errorsLoading ? 'Refreshing…' : 'Refresh'}
          </button>
        </div>
        <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
          {youtubeErrorTotal} recorded{youtubeErrorHasMore ? '+ showing most recent' : ''}
          {youtubeErrors.length > 0 && ` · ${youtubeErrors.filter(e => !e.resolved).length} unresolved shown`}
        </div>
        {errorsError && <div role="alert" style={{ fontSize: '12px', color: '#F87171' }}>{errorsError}</div>}
        {youtubeErrors.length === 0 && !errorsLoading && !errorsError && (
          <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>No YouTube transcript errors recorded.</div>
        )}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          {youtubeErrors.map((err, i) => (
            <div key={`${err.code || 'ERR'}-${i}`} role="alert"
              style={{ border: '1px solid var(--border-subtle)', borderRadius: '6px', padding: '7px 9px', fontSize: '12px', overflowWrap: 'anywhere' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: '#F87171', fontWeight: 600 }}>
                <span>{err.code || 'ERROR'}</span>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 400 }}>
                  {formatFriendlyDate(err.last_seen_at || err.first_seen_at || err.timestamp)}
                </span>
              </div>
              <div style={{ color: 'var(--text-primary)' }}>{err.message}</div>
              {err.action && <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Action: {err.action}</div>}
              {err.item_url && <a href={err.item_url} target="_blank" rel="noreferrer" style={{ fontSize: '11px' }}>Open item</a>}
            </div>
          ))}
        </div>
      </div>

      {/* Resolved Channel Preview Modal */}
      {resolvedChannel && (
        <ChannelAddModal
          channel={resolvedChannel}
          isAdding={isAdding}
          error={addError}
          returnFocus={previewOpener.current}
          onConfirm={handleConfirmAdd}
          onCancel={() => setResolvedChannel(null)}
        />
      )}

      {/* Soft Removal Confirmation Modal */}
      {channelToRemove && (
        <div
          ref={removalRef}
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="removal-modal-title"
        >
          <div className="modal-content" style={{ maxWidth: '380px' }}>
            <div className="modal-header">
              <h3 id="removal-modal-title" style={{ fontSize: '15px', fontWeight: 600 }}>
                Stop Tracking Channel
              </h3>
            </div>

            <div className="modal-body">
              <p style={{ fontSize: '13px', color: 'var(--text-primary)' }}>
                Stop tracking <strong>{channelToRemove.title}</strong>? Saved videos and transcripts will remain searchable.
              </p>
            </div>

            {actionError && <div role="alert" style={{padding: '0 16px'}}>{actionError}</div>}
            <div className="modal-footer">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setChannelToRemove(null)}
                disabled={isRemoving}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn btn-danger"
                onClick={handleConfirmRemove}
                disabled={isRemoving}
              >
                {isRemoving ? 'Removing...' : 'Stop Tracking'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
