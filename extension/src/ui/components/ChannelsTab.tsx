/**
 * Channels tab for managing YouTube channels.
 * Features inline handle/URL input with validation, preview modal,
 * channel rows with toggle, status, last-checked date, and soft removal confirmation.
 */

import React, { useRef, useState } from 'react';
import { Plus, Trash2, AlertCircle, RefreshCw } from 'lucide-react';
import { ChannelItem, ChannelResolveResponse } from '../../api';
import { validateChannelInput, formatFriendlyDate } from '../state';
import { ChannelAddModal } from './ChannelAddModal';
import { useDialogFocus } from './useDialogFocus';

interface ChannelsTabProps {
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
            {isLoading ? 'Loading channels...' : loadError ? 'Retry to load your tracked channels.' : 'Add the channels you learn from.'}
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
                {onUpdateLanguages && <div style={{display:'flex',gap:'6px',flexWrap:'wrap',marginTop:'6px'}}>
                  <input aria-label={`Preferred languages for ${c.title || c.name}`} className="form-input" style={{maxWidth:'180px'}}
                    value={languageDrafts[c.channel_id] ?? c.preferred_languages.join(', ')}
                    onChange={event=>setLanguageDrafts(previous=>({...previous,[c.channel_id]:event.target.value}))}/>
                  <button type="button" className="btn btn-secondary" aria-label={`Save languages for ${c.title || c.name}`} disabled={savingLanguage!==null} onClick={()=>saveLanguages(c)}>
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
                    aria-label={`Toggle tracking for ${c.title}`}
                  />
                </label>

                {/* Soft Remove Overflow Action */}
                <button
                  type="button"
                  className="icon-btn"
                  style={{ color: '#9CA3AF' }}
                  onClick={() => { setActionError(null); setChannelToRemove(c); }}
                  aria-label={`Remove ${c.title}`}
                  title="Stop tracking channel"
                >
                  <Trash2 size={15} />
                </button>
              </div>
            </div>
          ))
        )}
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
