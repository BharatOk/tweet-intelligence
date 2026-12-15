/**
 * LibraryView component for browsing and searching captured content.
 * Supports filters (all, tweet, thread, article, video), 150-char snippets,
 * and opens DocumentDetailModal.
 */

import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Search, Filter, MessageSquare, FileText, Video } from 'lucide-react';
import { StoredItem, ApiClient, SearchParams } from '../../api';
import { truncateSnippet, formatFriendlyDate } from '../state';
import { DocumentDetailModal } from './DocumentDetailModal';
import { CopyRefButton } from './CopyRefButton';

interface LibraryViewProps {
  api: ApiClient;
  coreConnected?: boolean;
  onCoreReady?: () => void;
}

// Wave 32: captured text may carry HTML entities (&amp; &#39; &quot; …) from
// X payloads; decode single-pass (no double-decoding) before card rendering.
const HTML_ENTITIES: Record<string, string> = {
  '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'", '&apos;': "'", '&#x27;': "'", '&#x2F;': '/',
};
const decodeHtmlEntities = (text: string) =>
  text.replace(/&(?:amp|lt|gt|quot|#39|apos|#x27|#x2F);/g, (m) => HTML_ENTITIES[m] ?? m);

export const LibraryView: React.FC<LibraryViewProps> = ({ api, coreConnected = true, onCoreReady }) => {
  const [query, setQuery] = useState('');
  const [author, setAuthor] = useState('');
  const [days, setDays] = useState('');
  const [captureStatus, setCaptureStatus] = useState<SearchParams['capture_status'] | ''>('');
  const [appliedFilters, setAppliedFilters] = useState<SearchParams>({query:''});
  const [filterError, setFilterError] = useState<string | null>(null);
  const [authorCandidates, setAuthorCandidates] = useState<string[]>([]);
  const [selectedKind, setSelectedKind] = useState<'all' | 'tweet' | 'thread' | 'article' | 'video'>('all');
  const [hasMedia, setHasMedia] = useState(false);
  const [pinnedOnly, setPinnedOnly] = useState(false);
  const [lightbox, setLightbox] = useState<{ src: string; ref: string; author: string; vision?: string; ocr?: string } | null>(null);
  const [pinnedRefs, setPinnedRefs] = useState<Set<string>>(new Set());

  useEffect(() => {
    if (typeof api.getPins !== 'function') return;
    let active = true;
    api.getPins(undefined, 200).then((res) => {
      if (!active || !res.ok || !res.data?.pins) return;
      setPinnedRefs(new Set(res.data.pins.map((p) => p.ref)));
    }).catch(() => {});
    return () => { active = false; };
  }, []);

  const togglePin = async (e: React.MouseEvent, item: StoredItem) => {
    e.stopPropagation();
    const ref = `${item.kind === 'video' ? 'youtube' : item.kind}:${item.id}`;
    const wasPinned = pinnedRefs.has(ref);
    setPinnedRefs((prev) => {
      const next = new Set(prev);
      if (wasPinned) next.delete(ref);
      else next.add(ref);
      return next;
    });
    try {
      if (wasPinned && typeof api.unpinItem === 'function') {
        await api.unpinItem(ref);
      } else if (!wasPinned && typeof api.pinItem === 'function') {
        await api.pinItem(ref, '', 'playbook');
      }
    } catch {
      // Revert optimistic toggle on error
      setPinnedRefs((prev) => {
        const next = new Set(prev);
        if (wasPinned) next.add(ref);
        else next.delete(ref);
        return next;
      });
    }
  };
  const [results, setResults] = useState<StoredItem[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const [selectedItem, setSelectedItem] = useState<StoredItem | null>(null);
  const [pageOffset, setPageOffset] = useState(0);
  const [degraded, setDegraded] = useState(false);
  const latestRequestId = useRef(0);
  const latestDetailRequestId = useRef(0);

  const closeItem = useCallback(() => { latestDetailRequestId.current++; setSelectedItem(null); }, []);

  // Wave 33 command palette handoff: sessionStorage keys + custom events.
  useEffect(() => {
    const applyAuthor = (h: string) => {
      if (!h) return;
      setAuthor(h);
      setAppliedFilters((prev) => ({ ...prev, author: h }));
      setPageOffset(0);
    };
    const applyHasMedia = () => {
      setHasMedia(true);
      setAppliedFilters((prev) => ({ ...prev, has_media: true }));
      setPageOffset(0);
    };
    try {
      const a = sessionStorage.getItem('ti_library_author');
      if (a) { sessionStorage.removeItem('ti_library_author'); applyAuthor(a); }
      if (sessionStorage.getItem('ti_library_has_media') === '1') {
        sessionStorage.removeItem('ti_library_has_media');
        applyHasMedia();
      }
    } catch { /* storage unavailable */ }
    const onAuthor = (e: Event) => applyAuthor((e as CustomEvent<string>).detail || '');
    const onMedia = () => applyHasMedia();
    window.addEventListener('ti:library-author', onAuthor);
    window.addEventListener('ti:library-has-media', onMedia);
    return () => {
      window.removeEventListener('ti:library-author', onAuthor);
      window.removeEventListener('ti:library-has-media', onMedia);
    };
  }, []);

  const openItem = async (item: StoredItem) => {
    const detailRequestId = ++latestDetailRequestId.current;
    if (item.kind !== 'thread') {
      try {
        const response = item.kind === 'video'
          ? await api.getTranscript(item.id, item.transcript_language, item.transcript_is_generated, false)
          : item.kind === 'article' ? await api.getArticle(item.id) : await api.getTweet(item.id);
        if (detailRequestId !== latestDetailRequestId.current) return;
        if (!response.ok || !response.data) {
          setErrorCode(response.error?.code || 'DOCUMENT_DETAIL_FAILED'); return;
        }
        const detail: any = Array.isArray(response.data) ? response.data[0] : response.data;
        if (!detail) throw new Error('Missing stored parent');
        const array = (value: any): any[] => {
          const parsed = typeof value === 'string' ? JSON.parse(value) : value;
          return Array.isArray(parsed) ? parsed : [];
        };
        setSelectedItem({...item,
          content_text: detail.raw_text || detail.clean_text || detail.text || '',
          source_url: detail.url || item.source_url,
          collected_at: detail.collected_at || detail.fetched_at || item.collected_at,
          content_state: detail.content_state || item.content_state,
          media: detail.media || item.media,
          transcript_language: detail.language,
          transcript_is_generated: detail.is_generated,
          article_blocks: array(detail.blocks).map((block, index) => ({id: block.id || String(index), block_type: block.block_type || block.type, content: block.content ?? block.text ?? ''})),
          cues: array(detail.cues).map((cue, index) => ({id: `${item.id}:${index}`, text: cue.text,
            start_seconds: cue.start_ms !== undefined ? cue.start_ms / 1000 : cue.start,
            duration_seconds: cue.end_ms !== undefined ? (cue.end_ms - cue.start_ms) / 1000 : cue.duration})),
        });
      } catch {
        if (detailRequestId === latestDetailRequestId.current) setErrorCode('DOCUMENT_DETAIL_FAILED');
      }
      return;
    }
    const response = await api.getThread(item.id);
    if (detailRequestId !== latestDetailRequestId.current) return;
    if (!response.ok || !response.data) {
      setErrorCode(response.error?.code || 'THREAD_DETAIL_FAILED');
      return;
    }
    const detail = response.data as any;
    let members = detail.members;
    if (typeof members === 'string') {
      try { members = JSON.parse(members); } catch { members = []; }
    }
    const detailNodes = Array.isArray(members) ? members.map((member: any, index: number) => ({
      id: String(member.tweet_id || member.id || `${item.id}:${index}`),
      ordinal: Number.isInteger(member.ordinal) ? member.ordinal : index,
      parent_id: member.parent_tweet_id || member.parent_id,
      author_handle: String(member.author_handle || item.author_handle || 'unknown').replace(/^@/, ''),
      text: member.raw_text || member.text || member.clean_text || '',
    })).filter((node: any) => node.text) : [];
    const nodes = detailNodes.length > 0 ? detailNodes : item.thread_nodes || [];
    const coverageState = detail.coverage_state || item.thread_coverage_state || 'unknown';
    setSelectedItem({
      ...item,
      id: detail.thread_id || item.id,
      kind: 'thread',
      thread_nodes: nodes,
      thread_coverage_state: coverageState,
      content_state: coverageState === 'complete' ? 'complete' : 'partial',
    });
  };

  const fetchResults = async (offset = pageOffset) => {
    const requestId = ++latestRequestId.current;
    setIsLoading(true);
    setErrorCode(null);
    setAuthorCandidates([]);
    let stage: 'request' | 'mapping' = 'request';
    try {
      const res = await api.search({
        ...appliedFilters,
        kind: selectedKind,
        limit: 50,
        offset,
      });

      if (requestId !== latestRequestId.current) return;

      if (res.ok && res.data) {
        stage = 'mapping';
        const rawItems = (res.data as any).results || (res.data as any).items || [];
        const normalized: StoredItem[] = rawItems.map((item: any) => ({
          id: item.id || item.canonical_id || item.tweet_id || item.video_id || item.article_id || `doc_${Math.random()}`,
          canonical_id: item.canonical_id || item.id,
          kind: (item.kind === 'youtube' ? 'video' : (item.kind || 'tweet')) as any,
          author: item.author || item.author_handle || item.author_name || 'unknown',
          author_id: item.author_id,
          author_handle: item.author_handle || item.author,
          author_name: item.author_name || item.name || item.author,
          title: item.title || '',
          content_text: item.content_text || item.clean_text || item.raw_text || item.text || '',
          clean_text: item.clean_text || item.content_text || item.text || '',
          raw_text: item.raw_text || item.content_text || item.clean_text || '',
          url: item.url || '',
          source_url: item.url || '',
          published_at: item.published_at || item.date || item.collected_at,
          collected_at: item.collected_at || item.published_at || item.date,
          content_state: item.content_state || item.capture_status || 'complete',
          thread_nodes: item.thread_nodes,
          thread_coverage_state: item.coverage_state || 'unknown',
          has_unread_media: Boolean(item.has_unread_media || item.unread_media),
          transcript_language: item.language,
          transcript_is_generated: item.is_generated,
          media: item.media,
        }));
        setResults(normalized);
        setTotalCount(res.data.total ?? normalized.length);
        setDegraded(Boolean(res.data.degraded));
        if (!coreConnected) onCoreReady?.();
      } else {
        setResults([]);
        setTotalCount(0);
        const code = res.error?.code;
        setErrorCode(code && /^[A-Z0-9_]{1,64}$/.test(code) ? code : 'SEARCH_FAILED');
        if (code === 'AMBIGUOUS_AUTHOR') {
          const candidates = res.error?.details?.candidates;
          setAuthorCandidates(Array.isArray(candidates) ? candidates.filter((value: unknown): value is string => typeof value === 'string') : []);
        }
      }
    } catch {
      if (requestId !== latestRequestId.current) return;
      setResults([]);
      setTotalCount(0);
      setErrorCode(stage === 'request' ? 'LIBRARY_REQUEST_FAILED' : 'LIBRARY_RESPONSE_INVALID');
    } finally {
      if (requestId === latestRequestId.current) setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchResults();
  }, [selectedKind, coreConnected, pageOffset, appliedFilters]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (days && (!/^\d+$/.test(days) || Number(days) < 1 || Number(days) > 36500)) {
      setFilterError('Enter a whole number of days from 1 to 36500, or leave it empty for all dates.');
      return;
    }
    setFilterError(null);
    setPageOffset(0);
    setAppliedFilters({query:query.trim(),author:author.trim() || undefined,
      days:days ? Number(days) : undefined,capture_status:captureStatus || undefined});
  };

  const getKindIcon = (kind: string) => {
    switch (kind) {
      case 'video':
        return <Video size={14} />;
      case 'article':
        return <FileText size={14} />;
      case 'thread':
      case 'tweet':
      default:
        return <MessageSquare size={14} />;
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      {/* Top Search & Filter Bar */}
      <form onSubmit={handleSearchSubmit} style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
        <div style={{ position: 'relative', flex: 1 }}>
          <input
            type="text"
            className="form-input"
            aria-label="Search saved items"
            placeholder="Search saved tweets, threads, articles, and transcripts..."
            value={query}
            maxLength={1000}
            onChange={(e) => setQuery(e.target.value)}
            style={{ paddingLeft: '34px' }}
          />
          <Search
            size={16}
            style={{
              position: 'absolute',
              left: '10px',
              top: '50%',
              transform: 'translateY(-50%)',
              color: 'var(--text-muted)',
            }}
          />
        </div>

        <button type="submit" className="btn btn-primary" disabled={isLoading}>
          Search
        </button>
        <div style={{width:'100%',display:'grid',gridTemplateColumns:'repeat(auto-fit, minmax(180px, 1fr))',gap:'8px'}}>
          <label>Author
            <input className="form-input" aria-label="Author handle, name, or alias" placeholder="Any author" maxLength={200}
              value={author} onChange={event=>setAuthor(event.target.value)}/>
          </label>
          <label>Published in last (days)
            <input className="form-input" aria-label="Published within the last days" type="number" min={1} max={36500} step={1} placeholder="All dates"
              value={days} onChange={event=>setDays(event.target.value)}/>
          </label>
          <label>Capture status
            <select className="form-input" aria-label="Capture status" value={captureStatus}
              onChange={event=>setCaptureStatus(event.target.value as typeof captureStatus)}>
              <option value="">Any status</option>
              {(['complete','partial','preview','unavailable','failed'] as const).map(status=><option key={status} value={status}>{status}</option>)}
            </select>
          </label>
        </div>
        {filterError && <div role="alert">{filterError}</div>}
      </form>

      {/* Filter Chips */}
      <div style={{ display: 'flex', gap: '8px', alignItems: 'center', overflowX: 'auto', paddingBottom: '4px' }}>
        <Filter size={14} style={{ color: 'var(--text-muted)' }} />
        {(['all', 'tweet', 'thread', 'article', 'video'] as const).map((kind) => (
          <button
            key={kind}
            type="button"
            disabled={isLoading}
            className={`btn ${selectedKind === kind ? 'btn-primary' : 'btn-secondary'}`}
            style={{ minHeight: '30px', padding: '4px 12px', fontSize: '12px', textTransform: 'capitalize' }}
            onClick={() => { setSelectedKind(kind); setPageOffset(0); }}
          >
            {kind}
          </button>
        ))}

        <button
          type="button"
          disabled={isLoading}
          aria-pressed={hasMedia}
          className={`btn ${hasMedia ? 'btn-primary' : 'btn-secondary'}`}
          style={{ minHeight: '30px', padding: '4px 12px', fontSize: '12px' }}
          onClick={() => {
            const next = !hasMedia;
            setHasMedia(next);
            setPageOffset(0);
            setAppliedFilters((prev) => ({ ...prev, has_media: next ? true : undefined }));
          }}
        >
          Has Media
        </button>

        <button
          type="button"
          disabled={isLoading}
          aria-pressed={pinnedOnly}
          className={`btn ${pinnedOnly ? 'btn-primary' : 'btn-secondary'}`}
          style={{ minHeight: '30px', padding: '4px 12px', fontSize: '12px' }}
          onClick={() => setPinnedOnly((v) => !v)}
        >
          ★ Pinned{pinnedRefs.size > 0 ? ` (${pinnedRefs.size})` : ''}
        </button>

        <span style={{ marginLeft: 'auto', fontSize: '12px', color: 'var(--text-muted)' }}>
          {totalCount} items
        </span>
      </div>

      {degraded && <div role="status">Semantic model unavailable. Showing keyword-only results.</div>}

      {/* Cards List */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
        {isLoading ? (
          <div className="ti-card" style={{ textAlign: 'center', padding: '32px 16px', color: 'var(--text-muted)' }} role="status">
            {results.length === 0 && totalCount === 0 ? (<>
              <div style={{ marginBottom: '12px' }}>Waking Core…</div>
              {[0, 1, 2].map((i) => (
                <div key={i} style={{ height: '54px', borderRadius: '6px', backgroundColor: 'var(--bg-surface-elevated)', opacity: 0.55, marginBottom: '8px' }} />
              ))}
            </>) : 'Loading library items...'}
          </div>
        ) : errorCode ? (
          <div className="ti-card" role="alert" style={{ textAlign: 'center', padding: '32px 16px', color: 'var(--text-muted)' }}>
            {authorCandidates.length > 0
              ? `More than one author matches. Enter a specific handle: ${authorCandidates.join(', ')}.`
              : `Could not load library items (${errorCode}). Try Search again.`}
          </div>
        ) : results.length === 0 ? (
          <div className="ti-card" style={{ textAlign: 'center', padding: '32px 16px', color: 'var(--text-muted)' }}>
            No matching documents found.
          </div>
        ) : (
          (pinnedOnly ? results.filter((it) => pinnedRefs.has(`${it.kind === 'video' ? 'youtube' : it.kind}:${it.id}`)) : results).map((item) => (
            <div
              key={`${item.kind}:${item.id}`}
              className="ti-card"
              style={{ cursor: 'pointer', transition: 'background 120ms ease' }}
              onClick={() => { void openItem(item); }}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  void openItem(item);
                }
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <span style={{ color: 'var(--accent-light)' }}>{getKindIcon(item.kind)}</span>
                  <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>
                    {item.title || item.author_name || item.author_handle || (item as any).author || item.id}
                  </span>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    aria-label={pinnedRefs.has(`${item.kind === 'video' ? 'youtube' : item.kind}:${item.id}`) ? 'Unpin playbook' : 'Pin playbook'}
                    aria-pressed={pinnedRefs.has(`${item.kind === 'video' ? 'youtube' : item.kind}:${item.id}`)}
                    style={{ minHeight: '22px', padding: '1px 7px', fontSize: '11px' }}
                    onClick={(e) => { void togglePin(e, item); }}
                  >
                    {pinnedRefs.has(`${item.kind === 'video' ? 'youtube' : item.kind}:${item.id}`) ? '★ Pinned' : '☆ Pin'}
                  </button>
                  <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                    {formatFriendlyDate(item.published_at || item.collected_at)}
                  </span>
                </div>
              </div>

              {/* 150-char Snippet */}
              <p style={{ fontSize: '13px', color: '#D1D5DB', lineHeight: '1.5' }}>
                {truncateSnippet(decodeHtmlEntities(item.content_text || (item as any).clean_text || (item as any).text || ''), 150) ||
                  (item.kind === 'thread' ? 'No member text was captured. Recapture required.' : 'No text was captured.')}
              </p>

              {/* Inline media thumbnails (Wave 33) */}
              {item.media && item.media.length > 0 && (
                <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', marginTop: '6px' }}>
                  {item.media.slice(0, 3).map((m, idx) => {
                    const src = m.serve_url ? `${api.baseUrl || 'http://127.0.0.1:3010'}${m.serve_url}` : (m.media_url || m.remote_url || '');
                    return src ? (
                      <img
                        key={m.media_index ?? idx}
                        src={src}
                        alt={m.vision_summary ? 'Vision-analyzed attachment' : ''}
                        loading="lazy"
                        title="Click to inspect full image & Vision LLM analysis"
                        onClick={(e) => {
                          e.stopPropagation();
                          setLightbox({
                            src,
                            ref: `${item.kind === 'video' ? 'youtube' : item.kind}:${item.id}`,
                            author: item.author_name || item.author_handle || (item as any).author || 'unknown',
                            vision: m.vision_summary,
                            ocr: m.ocr_text,
                          });
                        }}
                        style={{ height: '64px', maxWidth: '96px', objectFit: 'cover', borderRadius: '6px', border: '1px solid var(--border-subtle)', cursor: 'zoom-in' }}
                      />
                    ) : null;
                  })}
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11px', color: 'var(--text-muted)' }}>
                <span className={`status-badge ${item.content_state === 'complete' ? 'idle' : 'partial'}`}>
                  {item.content_state}
                </span>

                {item.has_unread_media && (
                  <span style={{ color: '#FCD34D' }}>Unread media</span>
                )}
                {(item.media || []).some((m) => m.vision_summary) && (
                  <span style={{ color: '#FCD34D' }}>Vision</span>
                )}
                {(item.media || []).some((m) => m.ocr_text) && (
                  <span style={{ color: '#FCD34D' }}>Text</span>
                )}

                <CopyRefButton item={item} style={{ marginLeft: 'auto' }} />
                <span style={{ color: 'var(--accent-light)', fontWeight: 500 }}>View full →</span>
              </div>
            </div>
          ))
        )}
      </div>

      <div style={{display: 'flex', gap: '8px', alignItems: 'center'}}>
        <button type="button" className="btn btn-secondary" aria-label="Previous page" disabled={isLoading || pageOffset === 0} onClick={() => setPageOffset(Math.max(0, pageOffset - 50))}>Previous</button>
        <span>{results.length ? `${pageOffset + 1}–${pageOffset + results.length} of ${totalCount}` : `0 of ${totalCount}`}</span>
        <button type="button" className="btn btn-secondary" aria-label="Next page" disabled={isLoading || !results.length || pageOffset + results.length >= totalCount} onClick={() => setPageOffset(pageOffset + 50)}>Next</button>
      </div>

      {lightbox && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Image and Vision LLM preview"
          onClick={() => setLightbox(null)}
          onKeyDown={(e) => { if (e.key === 'Escape') setLightbox(null); }}
          style={{
            position: 'fixed', inset: 0, zIndex: 1200, background: 'rgba(10,12,18,0.82)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px',
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              maxWidth: '880px', width: '100%', maxHeight: '88vh', overflowY: 'auto',
              background: 'var(--bg-surface)', border: '1px solid var(--border-subtle)',
              borderRadius: '12px', padding: '16px', display: 'flex', flexDirection: 'column', gap: '12px',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>
                {lightbox.author} · <code>{lightbox.ref}</code>
              </span>
              <button type="button" className="btn btn-secondary" onClick={() => setLightbox(null)}>Close</button>
            </div>
            <img src={lightbox.src} alt="" style={{ maxWidth: '100%', maxHeight: '56vh', objectFit: 'contain', borderRadius: '8px', background: '#0b0e14' }} />
            {(lightbox.vision || lightbox.ocr) && (
              <div style={{ fontSize: '12px', color: '#E5E7EB', lineHeight: 1.5, padding: '10px 12px', borderRadius: '8px', background: 'var(--bg-surface-elevated)' }}>
                <div style={{ fontWeight: 600, color: '#FCD34D', marginBottom: '4px' }}>Vision LLM Analysis</div>
                {lightbox.vision && <div style={{ marginBottom: lightbox.ocr ? '6px' : 0 }}>{lightbox.vision}</div>}
                {lightbox.ocr && <div style={{ color: '#9CA3AF' }}>Extracted text: {lightbox.ocr}</div>}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Detail Modal */}
      {selectedItem && (
        <DocumentDetailModal
          item={selectedItem}
          api={api}
          onClose={closeItem}
        />
      )}
    </div>
  );
};
