/**
 * DocumentDetailModal component.
 * Displays full text, thread hierarchy tree with ordinals/members,
 * article blocks, transcript view with cues & timestamp links opening YouTube at that second,
 * original source link, capture state banner, and unread media notice.
 */

import React, { useEffect, useRef, useState } from 'react';
import { X, ExternalLink, AlertCircle, FileText, Video, MessageSquare, Boxes } from 'lucide-react';
import { StoredItem, ApiClient, VideoTopicBoxesData } from '../../api';
import { AuthorAliasesEditor } from './AuthorAliasesEditor';
import { CopyRefButton, clipboardWrite, refHandleForItem } from './CopyRefButton';
import {
  buildTranscriptTimestampUrl,
  decodeHtmlEntities,
  formatFriendlyDate,
  formatSeconds,
} from '../state';

interface DocumentDetailModalProps {
  item: StoredItem;
  onClose: () => void;
  api?: ApiClient;
  isPinned?: boolean;
  onTogglePin?: (e: React.MouseEvent, item: StoredItem) => void | Promise<void>;
}

export const DocumentDetailModal: React.FC<DocumentDetailModalProps> = ({
  item,
  onClose,
  api,
  isPinned,
  onTogglePin,
}) => {
  const dialogRef = useRef<HTMLDivElement>(null);
  const cueListRef = useRef<HTMLDivElement>(null);
  const [cuePage, setCuePage] = useState(0);
  const cueStart = cuePage * 200;
  // Topic Boxes viewer (AI layer): fetched for videos when the api client is available.
  const [boxes, setBoxes] = useState<VideoTopicBoxesData | null>(null);
  const [boxesState, setBoxesState] = useState<'idle' | 'loading' | 'ready'>('idle');
  const [copiedText, setCopiedText] = useState(false);
  const [localPinned, setLocalPinned] = useState(false);
  const [pinBusy, setPinBusy] = useState(false);
  const [pinError, setPinError] = useState<string | null>(null);
  const itemRef = refHandleForItem(item);
  const effectivePinned = isPinned !== undefined ? isPinned : localPinned;

  useEffect(() => {
    if (isPinned !== undefined || !api || typeof api.getPins !== 'function') return;
    let active = true;
    api.getPins(undefined, 200).then((res) => {
      if (!active || !res.ok || !res.data?.pins) return;
      setLocalPinned(res.data.pins.some((p) => p.ref === itemRef));
    }).catch(() => {});
    return () => { active = false; };
  }, [api, isPinned, itemRef]);

  const handlePinClick = async (e: React.MouseEvent) => {
    e.stopPropagation();
    setPinError(null);
    if (onTogglePin) {
      await onTogglePin(e, item);
      return;
    }
    if (!api || pinBusy) return;
    const wasPinned = localPinned;
    setPinBusy(true);
    setLocalPinned(!wasPinned);
    try {
      const res = wasPinned
        ? (typeof api.unpinItem === 'function' ? await api.unpinItem(itemRef) : null)
        : (typeof api.pinItem === 'function' ? await api.pinItem(itemRef, '', 'playbook') : null);
      if (res && !res.ok) {
        setLocalPinned(wasPinned);
        setPinError(res.error?.message || 'Could not update pin.');
      }
    } catch {
      setLocalPinned(wasPinned);
      setPinError('Could not update pin.');
    } finally {
      setPinBusy(false);
    }
  };

  const handleCopyText = async () => {
    let fullText = '';
    if (item.kind === 'thread' && item.thread_nodes && item.thread_nodes.length > 0) {
      fullText = [...item.thread_nodes]
        .sort((a, b) => a.ordinal - b.ordinal)
        .map((n) => decodeHtmlEntities(n.text))
        .join('\n\n');
    } else if (item.kind === 'article' && item.article_blocks && item.article_blocks.length > 0) {
      fullText = item.article_blocks.map((b) => decodeHtmlEntities(b.content)).join('\n\n');
    } else if (item.kind === 'video' && item.cues && item.cues.length > 0) {
      fullText = item.cues.map((c) => decodeHtmlEntities(c.text)).join(' ');
    } else {
      fullText = decodeHtmlEntities(item.content_text || '');
    }
    const ok = await clipboardWrite(fullText);
    if (ok) {
      setCopiedText(true);
      setTimeout(() => setCopiedText(false), 1500);
    }
  };
  useEffect(() => {
    if (!api || item.kind !== 'video' || typeof api.getVideoTopicBoxes !== 'function') { setBoxesState('idle'); setBoxes(null); return; }
    let mounted = true;
    setBoxesState('loading');
    api.getVideoTopicBoxes(item.id).then(res => {
      if (!mounted) return;
      if (res.ok && res.data) { setBoxes(res.data); setBoxesState('ready'); }
      else { setBoxes(null); setBoxesState('ready'); } // offline/old Core: show nothing rather than an error
    }).catch(() => { if (mounted) { setBoxes(null); setBoxesState('ready'); } });
    return () => { mounted = false; };
  }, [api, item.id]);
  useEffect(() => { setCuePage(0); }, [item.id, item.transcript_language, item.transcript_is_generated, item.cues]);
  useEffect(() => { if (cueListRef.current) cueListRef.current.scrollTop = 0; }, [cuePage]);
  useEffect(() => {
    const previousFocus = document.activeElement as HTMLElement | null;
    dialogRef.current?.querySelector<HTMLButtonElement>('button')?.focus();
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault(); onClose(); return;
      }
      if (e.key !== 'Tab') return;
      const controls = Array.from(dialogRef.current?.querySelectorAll<HTMLElement>(
        'button:not([disabled]), a[href], input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex="0"]'
      ) || []);
      const first = controls[0], last = controls[controls.length - 1];
      if (!first) { e.preventDefault(); return; }
      const outside = !dialogRef.current?.contains(document.activeElement);
      if (outside || (e.shiftKey ? document.activeElement === first : document.activeElement === last)) {
        e.preventDefault(); (e.shiftKey ? last : first).focus();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      if (previousFocus?.isConnected) previousFocus.focus();
    };
  }, [onClose, item.id]);

  const getCaptureStateBadgeClass = (state: string) => {
    switch (state) {
      case 'complete':
        return 'status-badge idle';
      case 'partial':
        return 'status-badge partial';
      case 'preview':
        return 'status-badge running';
      case 'unavailable':
        return 'status-badge paused';
      case 'failed':
      default:
        return 'status-badge error';
    }
  };

  const getKindIcon = (kind: string) => {
    switch (kind) {
      case 'video':
        return <Video size={16} />;
      case 'article':
        return <FileText size={16} />;
      case 'thread':
      case 'tweet':
      default:
        return <MessageSquare size={16} />;
    }
  };

  return (
    <div
      ref={dialogRef}
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="doc-modal-title"
      onClick={onClose}
    >
      <div className="modal-content" style={{ maxWidth: '720px', maxHeight: '90vh' }} onClick={(e) => e.stopPropagation()}>
        {/* Header */}
        <div className="modal-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ color: 'var(--accent-light)' }}>
              {getKindIcon(item.kind)}
            </span>
            <h2 id="doc-modal-title" style={{ fontSize: '15px', fontWeight: 600 }}>
              {item.title ? decodeHtmlEntities(item.title) : `${item.kind.toUpperCase()} - ${item.author_name || item.author_handle || item.id}`}
            </h2>
          </div>

          <button
            type="button"
            className="icon-btn"
            onClick={onClose}
            aria-label="Close document modal"
          >
            <X size={16} />
          </button>
        </div>

        {/* Body */}
        <div className="modal-body">
          {/* Capture State Banner */}
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              backgroundColor: 'var(--bg-surface-elevated)',
              padding: '8px 12px',
              borderRadius: '6px',
              fontSize: '12px',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ color: 'var(--text-muted)' }}>Capture State:</span>
              <span className={getCaptureStateBadgeClass(item.content_state)}>
                {item.content_state}
              </span>
            </div>

            <a
              href={item.source_url}
              target="_blank"
              rel="noreferrer"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
                color: 'var(--accent-light)',
                textDecoration: 'none',
                fontWeight: 500,
              }}
            >
              <span>Original source</span>
              <ExternalLink size={12} />
            </a>
          </div>

          {item.kind === 'thread' && (
            <div style={{ marginTop: '8px', fontSize: '12px', color: 'var(--text-muted)' }}>
              Thread coverage: <strong>{item.thread_coverage_state || 'unknown'}</strong>
            </div>
          )}

          {/* Unread Media Warning — suppressed once any attached image carries Vision LLM analysis (gallery below covers it) */}
          {item.has_unread_media && !(item.media || []).some((m) => m.vision_summary) && (
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                backgroundColor: 'rgba(245, 158, 11, 0.1)',
                border: '1px solid rgba(245, 158, 11, 0.3)',
                padding: '8px 12px',
                borderRadius: '6px',
                fontSize: '12px',
                color: '#FCD34D',
              }}
            >
              <AlertCircle size={15} />
              <span>Unread media notice: Item contains attached media/video without searchable transcript text.</span>
            </div>
          )}

          {/* Author and Date Meta */}
          <div style={{ display: 'flex', gap: '16px', fontSize: '12px', color: 'var(--text-muted)' }}>
            {item.author_name && (
              <span>Author: <strong style={{ color: 'var(--text-primary)' }}>{item.author_name}</strong></span>
            )}
            {item.author_handle && (
              <span style={{ fontFamily: 'var(--font-mono)' }}>@{item.author_handle.replace(/^@/, '')}</span>
            )}
            <span>Collected: {formatFriendlyDate(item.collected_at)}</span>
          </div>

          {api && item.author_id && <AuthorAliasesEditor api={api} authorId={item.author_id}/>}

          {/* Content Views */}
          {item.kind === 'video' && item.transcript_language && <div>Transcript: {item.transcript_language} · {item.transcript_is_generated ? 'Auto-generated' : 'Manual'}</div>}
          {/* Thread Hierarchy Tree */}
          {item.kind === 'thread' && item.thread_nodes && item.thread_nodes.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginTop: '8px' }}>
              <h3 style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)' }}>
                THREAD SEQUENCE ({item.thread_nodes.length} TWEETS)
              </h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', borderLeft: '2px solid var(--border-strong)', paddingLeft: '12px' }}>
                {[...item.thread_nodes]
                  .sort((a: any, b: any) => a.ordinal - b.ordinal)
                  .map((node: any) => (
                    <div
                      key={node.id}
                      style={{
                        backgroundColor: 'var(--bg-app)',
                        border: '1px solid var(--border-subtle)',
                        borderRadius: '6px',
                        padding: '10px 12px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '6px',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: 'var(--text-muted)' }}>
                        <span style={{ fontWeight: 600, color: 'var(--accent-light)' }}>
                          Tweet #{node.ordinal + 1}
                        </span>
                        <span style={{ fontFamily: 'var(--font-mono)' }}>@{node.author_handle}</span>
                      </div>
                      <p style={{ fontSize: '13px', color: 'var(--text-primary)', whiteSpace: 'pre-wrap' }}>
                        {decodeHtmlEntities(node.text)}
                      </p>
                    </div>
                  ))}
              </div>
            </div>
          ) : item.kind === 'article' && item.article_blocks && item.article_blocks.length > 0 ? (
            /* Article Blocks */
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginTop: '8px' }}>
              <h3 style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)' }}>
                ARTICLE CONTENT
              </h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {item.article_blocks.map((block: any) => {
                  const isHeading = ['h1','h2','h3','header'].includes(block.block_type);
                  const isQuote = ['blockquote','quote'].includes(block.block_type);
                  return (
                  <div
                    key={block.id}
                    style={{
                      fontSize: isHeading ? '15px' : '13px',
                      fontWeight: isHeading ? 700 : 400,
                      color: isHeading ? 'var(--text-primary)' : '#D1D5DB',
                      lineHeight: '1.6',
                      borderLeft: isQuote ? '3px solid var(--accent)' : 'none',
                      paddingLeft: isQuote ? '10px' : '0',
                    }}
                  >
                    {decodeHtmlEntities(block.content)}
                  </div>
                  );
                })}
              </div>
            </div>
          ) : item.kind === 'video' && item.cues && item.cues.length > 0 ? (
            /* Transcript Cues with Timestamp Links */
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginTop: '8px' }}>
              <h3 style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)' }}>
                TRANSCRIPT CUES ({item.cues.length})
              </h3>
              <div
                ref={cueListRef}
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '6px',
                  maxHeight: '350px',
                  overflowY: 'auto',
                  paddingRight: '4px',
                }}
              >
                {item.cues.slice(cueStart, cueStart + 200).map((cue: any) => {
                  const ytUrl = buildTranscriptTimestampUrl(item.id, cue.start_seconds);
                  return (
                    <div
                      key={cue.id}
                      style={{
                        display: 'flex',
                        gap: '12px',
                        alignItems: 'baseline',
                        padding: '6px 8px',
                        backgroundColor: 'var(--bg-app)',
                        borderRadius: '4px',
                        fontSize: '13px',
                      }}
                    >
                      <a
                        href={ytUrl}
                        target="_blank"
                        rel="noreferrer"
                        style={{
                          fontFamily: 'var(--font-mono)',
                          fontSize: '12px',
                          color: 'var(--accent-light)',
                          textDecoration: 'none',
                          fontWeight: 600,
                          minWidth: '45px',
                        }}
                        title={`Open YouTube at ${formatSeconds(cue.start_seconds)}`}
                      >
                        {formatSeconds(cue.start_seconds)}
                      </a>
                      <span style={{ color: 'var(--text-primary)' }}>{decodeHtmlEntities(cue.text)}</span>
                    </div>
                  );
                })}
              </div>
              {item.cues.length > 200 && <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
                <button type="button" className="btn btn-secondary" aria-label="Previous transcript page"
                  disabled={cuePage === 0} onClick={() => setCuePage(page => page - 1)}>Previous cues</button>
                <span role="status" aria-live="polite" style={{ fontSize: '12px' }}>
                  {cueStart + 1}–{Math.min(cueStart + 200, item.cues.length)} of {item.cues.length} cues
                </span>
                <button type="button" className="btn btn-secondary" aria-label="Next transcript page"
                  disabled={cueStart + 200 >= item.cues.length} onClick={() => setCuePage(page => page + 1)}>Next cues</button>
              </div>}
            </div>
          ) : (
            /* Plain Full Text View */
            <div
              style={{
                backgroundColor: 'var(--bg-app)',
                padding: '12px 14px',
                borderRadius: '6px',
                fontSize: '13px',
                lineHeight: '1.6',
                color: 'var(--text-primary)',
                whiteSpace: 'pre-wrap',
                maxHeight: '400px',
                overflowY: 'auto',
              }}
            >
              {decodeHtmlEntities(item.content_text)}
            </div>
          )}

          {/* Attached Images & Vision LLM Gallery */}
          {item.media && item.media.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginTop: '12px' }}>
              <h3 style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)', margin: 0 }}>
                ATTACHED IMAGES &amp; VISION ANALYSIS
              </h3>
              {item.media.map((m, idx) => {
                const src = m.serve_url
                  ? `${api?.baseUrl || 'http://127.0.0.1:3010'}${m.serve_url}`
                  : (m.media_url || m.remote_url || '');
                return (
                  <div
                    key={m.media_index ?? idx}
                    style={{
                      backgroundColor: 'var(--bg-app)',
                      border: '1px solid var(--border-subtle)',
                      borderRadius: '6px',
                      padding: '10px 12px',
                      display: 'flex', flexDirection: 'column', gap: '6px',
                    }}
                  >
                    {src && (
                      <a href={src} target="_blank" rel="noreferrer">
                        <img
                          src={src}
                          alt={m.vision_summary || `Attached image ${idx + 1}`}
                          style={{ maxHeight: '320px', objectFit: 'contain', borderRadius: '6px', border: '1px solid var(--border-subtle)', maxWidth: '100%' }}
                        />
                      </a>
                    )}
                    {m.vision_summary && (
                      <div style={{ fontSize: '13px', color: 'var(--text-primary)' }}>
                        <strong>Vision:</strong> {m.vision_summary}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {/* Topic Boxes (AI layer) for videos */}
          {item.kind === 'video' && boxesState === 'loading' && (
            <div style={{ marginTop: '10px', fontSize: '12px', color: 'var(--text-muted)' }}>Loading Topic Boxes…</div>
          )}
          {item.kind === 'video' && boxesState === 'ready' && (
            <div style={{ marginTop: '10px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Boxes size={14} style={{ color: 'var(--accent-light)' }} />
                <h3 style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)' }}>TOPIC BOXES</h3>
              </div>
              {(boxes?.tracks || []).length === 0 || (boxes?.tracks || []).every(track => track.boxes.length === 0) ? (
                <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                  No Topic Boxes yet — they appear after the AI pass completes.
                </div>
              ) : (
                (boxes?.tracks || []).map(track => (
                  <div key={`${track.language}-${track.is_generated}`} style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                      {track.language || 'default'} · {track.is_generated ? 'auto-generated' : 'manual'} · {track.status}
                    </div>
                    {track.boxes.map(box => (
                      <div
                        key={box.id}
                        style={{
                          backgroundColor: 'var(--bg-app)',
                          border: '1px solid var(--border-subtle)',
                          borderRadius: '6px',
                          padding: '8px 10px',
                          display: 'flex', flexDirection: 'column', gap: '4px',
                        }}
                      >
                        <div style={{ fontSize: '13px', color: 'var(--text-primary)' }}>{box.description}</div>
                        <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', display: 'flex', flexWrap: 'wrap', gap: '4px', alignItems: 'center' }}>
                          {box.ranges_ms.map(([start, end], rangeIdx) => {
                            const startSec = Math.floor((start || 0) / 1000);
                            const endSec = Math.floor((end || 0) / 1000);
                            return (
                              <a
                                key={rangeIdx}
                                href={buildTranscriptTimestampUrl(item.id, startSec)}
                                target="_blank"
                                rel="noreferrer"
                                style={{ color: 'var(--accent-light)', textDecoration: 'none' }}
                                title={`Open YouTube at ${formatSeconds(startSec)}`}
                              >
                                [{formatSeconds(startSec)}–{formatSeconds(endSec)}]
                              </a>
                            );
                          })}
                          <span>· ~{box.est_tokens} tokens{box.unclassified ? ' · unclassified' : ''}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                ))
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="modal-footer" style={{ flexWrap: 'wrap', gap: '8px' }}>
          {pinError && (
            <span role="alert" style={{ fontSize: '11px', color: '#FCA5A5', marginRight: 'auto' }}>
              {pinError}
            </span>
          )}
          {(onTogglePin || (api && typeof api.pinItem === 'function')) && (
            <button
              type="button"
              className="btn btn-secondary"
              aria-label={effectivePinned ? 'Unpin playbook' : 'Pin playbook'}
              aria-pressed={effectivePinned}
              disabled={pinBusy}
              onClick={(e) => { void handlePinClick(e); }}
            >
              {effectivePinned ? '★ Pinned' : '☆ Pin'}
            </button>
          )}
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => { void handleCopyText(); }}
          >
            {copiedText ? 'Copied!' : 'Copy text'}
          </button>
          <CopyRefButton item={item} />
          <button
            type="button"
            className="btn btn-secondary"
            onClick={onClose}
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
