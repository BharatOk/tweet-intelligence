/**
 * LibraryView component for browsing and searching captured content.
 * Supports filters (all, tweet, thread, article, video), 150-char snippets,
 * and opens DocumentDetailModal.
 */

import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Search, Filter, MessageSquare, FileText, Video } from 'lucide-react';
import { StoredItem, ApiClient, SearchParams } from '../../api';
import { truncateSnippet, formatFriendlyDate, decodeHtmlEntities } from '../state';
import { DocumentDetailModal } from './DocumentDetailModal';
import { CopyRefButton, refHandleForItem } from './CopyRefButton';
import { useDialogFocus } from './useDialogFocus';

interface LibraryViewProps {
  api: ApiClient;
  coreConnected?: boolean;
  onCoreReady?: () => void;
}

type LibraryKind = 'all' | 'tweet' | 'thread' | 'article' | 'video';
const VALID_KINDS: LibraryKind[] = ['all', 'tweet', 'thread', 'article', 'video'];

function parsePinToStoredItem(pin: {
  ref: string;
  kind: string;
  title: string;
  author: string;
  note: string;
  tag: string;
  pinned_at: string;
  pinned_ts: number;
}): StoredItem {
  const colonIdx = pin.ref.indexOf(':');
  const rawKind = colonIdx >= 0 ? pin.ref.slice(0, colonIdx) : pin.kind;
  const id = colonIdx >= 0 ? pin.ref.slice(colonIdx + 1) : pin.ref;
  const kind: StoredItem['kind'] =
    rawKind === 'youtube' || rawKind === 'video'
      ? 'video'
      : rawKind === 'article'
        ? 'article'
        : rawKind === 'thread'
          ? 'thread'
          : 'tweet';
  return {
    id,
    kind,
    author_handle: pin.author || '',
    author_name: pin.author || '',
    title: pin.title || '',
    content_text: pin.note || pin.title || pin.ref,
    source_url: '',
    published_at: pin.pinned_at,
    collected_at: pin.pinned_at,
    content_state: 'complete',
  };
}

export const LibraryView: React.FC<LibraryViewProps> = ({ api, coreConnected = true, onCoreReady }) => {
  const [query, setQuery] = useState('');
  const [author, setAuthor] = useState('');
  const [days, setDays] = useState('');
  const [captureStatus, setCaptureStatus] = useState<SearchParams['capture_status'] | ''>('');
  const [appliedFilters, setAppliedFilters] = useState<SearchParams>({ query: '' });
  const [filterError, setFilterError] = useState<string | null>(null);
  const [authorCandidates, setAuthorCandidates] = useState<string[]>([]);
  const [watchedExperts, setWatchedExperts] = useState<string[]>([]);
  const [selectedKind, setSelectedKind] = useState<LibraryKind>('all');
  const [hasMedia, setHasMedia] = useState(false);
  const [pinnedOnly, setPinnedOnly] = useState(false);
  const [lightbox, setLightbox] = useState<{ src: string; ref: string; author: string; vision?: string; item: StoredItem } | null>(null);
  const [pinnedRefs, setPinnedRefs] = useState<Set<string>>(new Set());
  const [pinError, setPinError] = useState<string | null>(null);

  const lightboxRef = useDialogFocus(Boolean(lightbox), false, () => setLightbox(null));

  useEffect(() => {
    if (typeof api.getPins !== 'function') return;
    let active = true;
    api.getPins(undefined, 200).then((res) => {
      if (!active || !res.ok || !res.data?.pins) return;
      setPinnedRefs(new Set(res.data.pins.map((p) => p.ref)));
    }).catch(() => {});
    return () => { active = false; };
  }, [api]);

  useEffect(() => {
    if (typeof api.getWatchlist !== 'function') return;
    let active = true;
    api.getWatchlist().then((res) => {
      if (!active || !res.ok || !res.data?.handles) return;
      setWatchedExperts(res.data.handles.map((h) => String(h).replace(/^@/, '')));
    }).catch(() => {});
    return () => { active = false; };
  }, [api]);

  const [results, setResults] = useState<StoredItem[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const [selectedItem, setSelectedItem] = useState<StoredItem | null>(null);
  const [pageOffset, setPageOffset] = useState(0);
  const [degraded, setDegraded] = useState(false);
  const latestRequestId = useRef(0);
  const latestDetailRequestId = useRef(0);
  useEffect(() => () => {
    latestRequestId.current++;
    latestDetailRequestId.current++;
  }, []);

  const togglePin = async (e: React.MouseEvent, item: StoredItem) => {
    e.stopPropagation();
    setPinError(null);
    const ref = refHandleForItem(item);
    const wasPinned = pinnedRefs.has(ref);
    setPinnedRefs((prev) => {
      const next = new Set(prev);
      if (wasPinned) next.delete(ref);
      else next.add(ref);
      return next;
    });
    const prevResults = results;
    const prevTotal = totalCount;
    if (wasPinned && pinnedOnly) {
      setResults((curr) => curr.filter((it) => refHandleForItem(it) !== ref));
      setTotalCount((c) => Math.max(0, c - 1));
    }
    try {
      let res: { ok: boolean; error?: { message?: string } } | null = null;
      if (wasPinned && typeof api.unpinItem === 'function') {
        res = await api.unpinItem(ref);
      } else if (!wasPinned && typeof api.pinItem === 'function') {
        res = await api.pinItem(ref, '', 'playbook');
      }
      if (res && !res.ok) {
        throw new Error(res.error?.message || (wasPinned ? 'Could not unpin item.' : 'Could not pin item.'));
      }
    } catch (err: any) {
      // Revert optimistic toggle on error
      setPinnedRefs((prev) => {
        const next = new Set(prev);
        if (wasPinned) next.add(ref);
        else next.delete(ref);
        return next;
      });
      if (wasPinned && pinnedOnly) {
        setResults(prevResults);
        setTotalCount(prevTotal);
      }
      setPinError(err?.message || (wasPinned ? 'Could not unpin item. Try again.' : 'Could not pin item. Try again.'));
    }
  };

  const closeItem = useCallback(() => { latestDetailRequestId.current++; setSelectedItem(null); }, []);

  // Wave 33/38 command palette handoff: sessionStorage keys + custom events.
  useEffect(() => {
    const applyAuthor = (h: string) => {
      if (!h) return;
      setAuthor(h);
      setPinnedOnly(false);
      setAppliedFilters((prev) => ({ ...prev, author: h }));
      setPageOffset(0);
    };
    const applyHasMedia = () => {
      setHasMedia(true);
      setPinnedOnly(false);
      setAppliedFilters((prev) => ({ ...prev, has_media: true }));
      setPageOffset(0);
    };
    const applyKind = (k: string) => {
      if (!VALID_KINDS.includes(k as LibraryKind)) return;
      setSelectedKind(k as LibraryKind);
      setPinnedOnly(false);
      setPageOffset(0);
    };
    const applyPinned = () => {
      try { sessionStorage.removeItem('ti_library_pinned'); } catch { /* ignore */ }
      setPinnedOnly(true);
      setPageOffset(0);
    };
    try {
      const a = sessionStorage.getItem('ti_library_author');
      if (a) { sessionStorage.removeItem('ti_library_author'); applyAuthor(a); }
      if (sessionStorage.getItem('ti_library_has_media') === '1') {
        sessionStorage.removeItem('ti_library_has_media');
        applyHasMedia();
      }
      const k = sessionStorage.getItem('ti_library_kind');
      if (k) { sessionStorage.removeItem('ti_library_kind'); applyKind(k); }
      if (sessionStorage.getItem('ti_library_pinned') === '1') applyPinned();
    } catch { /* storage unavailable */ }
    const onAuthor = (e: Event) => applyAuthor((e as CustomEvent<string>).detail || '');
    const onKind = (e: Event) => applyKind((e as CustomEvent<string>).detail || '');
    const onMedia = () => applyHasMedia();
    const onPinned = () => applyPinned();
    window.addEventListener('ti:library-author', onAuthor);
    window.addEventListener('ti:library-kind', onKind);
    window.addEventListener('ti:library-has-media', onMedia);
    window.addEventListener('ti:library-pinned', onPinned);
    return () => {
      window.removeEventListener('ti:library-author', onAuthor);
      window.removeEventListener('ti:library-kind', onKind);
      window.removeEventListener('ti:library-has-media', onMedia);
      window.removeEventListener('ti:library-pinned', onPinned);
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
        setSelectedItem({
          ...item,
          content_text: detail.raw_text || detail.clean_text || detail.text || '',
          source_url: detail.url || item.source_url,
          collected_at: detail.collected_at || detail.fetched_at || item.collected_at,
          content_state: detail.content_state || item.content_state,
          media: detail.media || item.media,
          transcript_language: detail.language,
          transcript_is_generated: detail.is_generated,
          article_blocks: array(detail.blocks).map((block, index) => ({
            id: block.id || String(index),
            block_type: block.block_type || block.type,
            content: block.content ?? block.text ?? '',
          })),
          cues: array(detail.cues).map((cue, index) => ({
            id: `${item.id}:${index}`,
            text: cue.text,
            start_seconds: cue.start_ms !== undefined ? cue.start_ms / 1000 : cue.start,
            duration_seconds: cue.end_ms !== undefined ? (cue.end_ms - cue.start_ms) / 1000 : cue.duration,
          })),
        });
      } catch {
        if (detailRequestId === latestDetailRequestId.current) setErrorCode('DOCUMENT_DETAIL_FAILED');
      }
      return;
    }
    try {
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
    } catch {
      if (detailRequestId === latestDetailRequestId.current) setErrorCode('THREAD_DETAIL_FAILED');
    }
  };

  const fetchResults = async (offset = pageOffset) => {
    const requestId = ++latestRequestId.current;
    setIsLoading(true);
    setErrorCode(null);
    setAuthorCandidates([]);
    let stage: 'request' | 'mapping' = 'request';
    try {
      if (pinnedOnly && typeof api.getPins === 'function') {
        const res = await api.getPins(undefined, 200);
        if (requestId !== latestRequestId.current) return;
        if (res.ok && res.data) {
          stage = 'mapping';
          const rawPins = res.data.pins || [];
          setPinnedRefs(new Set(rawPins.map((p) => p.ref)));
          let mapped = rawPins.map(parsePinToStoredItem);
          if (selectedKind !== 'all') {
            mapped = mapped.filter((it) => it.kind === selectedKind);
          }
          if (appliedFilters.author) {
            const needle = appliedFilters.author.trim().toLowerCase().replace(/^@/, '');
            mapped = mapped.filter((it) =>
              `${it.author_handle || ''} ${it.author_name || ''}`.toLowerCase().includes(needle)
            );
          }
          if (appliedFilters.query) {
            const needle = appliedFilters.query.trim().toLowerCase();
            mapped = mapped.filter((it) =>
              `${it.title || ''} ${it.content_text || ''} ${it.author_handle || ''} ${it.id}`.toLowerCase().includes(needle)
            );
          }
          const pageSlice = mapped.slice(offset, offset + 50);
          setResults(pageSlice);
          setTotalCount(mapped.length);
          setDegraded(false);
          if (!coreConnected) onCoreReady?.();
        } else {
          setResults([]);
          setTotalCount(0);
          const code = res.error?.code;
          setErrorCode(code && /^[A-Z0-9_]{1,64}$/.test(code) ? code : 'PINS_LOAD_FAILED');
        }
        return;
      }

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
        const normalized: StoredItem[] = rawItems.map((item: any): StoredItem => ({
          id: item.id || item.canonical_id || item.tweet_id || item.video_id || item.article_id || `doc_${Math.random()}`,
          kind: (item.kind === 'youtube' ? 'video' : (item.kind || 'tweet')) as StoredItem['kind'],
          author_id: item.author_id,
          author_handle: item.author_handle || item.author,
          author_name: item.author_name || item.name || item.author,
          title: item.title || '',
          content_text: item.content_text || item.clean_text || item.raw_text || item.text || '',
          source_url: item.url || item.source_url || '',
          published_at: item.published_at || item.date || item.collected_at,
          collected_at: item.collected_at || item.published_at || item.date || '',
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
    void fetchResults();
  }, [api, selectedKind, coreConnected, pageOffset, appliedFilters, pinnedOnly]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (days && (!/^\d+$/.test(days) || Number(days) < 1 || Number(days) > 36500)) {
      setFilterError('Enter a whole number of days from 1 to 36500, or leave it empty for all dates.');
      return;
    }
    setFilterError(null);
    setPageOffset(0);
    setAppliedFilters({
      query: query.trim(),
      author: author.trim() || undefined,
      days: days ? Number(days) : undefined,
      capture_status: captureStatus || undefined,
      has_media: hasMedia || undefined,
    });
  };

  const hasActiveFilters = Boolean(
    query.trim() ||
    author.trim() ||
    days ||
    captureStatus ||
    selectedKind !== 'all' ||
    hasMedia ||
    pinnedOnly ||
    appliedFilters.query ||
    appliedFilters.author ||
    appliedFilters.days ||
    appliedFilters.capture_status ||
    appliedFilters.has_media
  );

  const handleClearFilters = () => {
    setQuery('');
    setAuthor('');
    setDays('');
    setCaptureStatus('');
    setSelectedKind('all');
    setHasMedia(false);
    setPinnedOnly(false);
    setFilterError(null);
    setPageOffset(0);
    setAppliedFilters({ query: '' });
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
        {hasActiveFilters && (
          <button type="button" className="btn btn-secondary" disabled={isLoading} onClick={handleClearFilters}>
            Clear filters
          </button>
        )}
        <div style={{ width: '100%', display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '8px' }}>
          <label>Author
            <input
              className="form-input"
              aria-label="Author handle, name, or alias"
              placeholder="Any author"
              maxLength={200}
              list="ti-watched-experts"
              value={author}
              onChange={(event) => setAuthor(event.target.value)}
            />
            {watchedExperts.length > 0 && (
              <datalist id="ti-watched-experts">
                {watchedExperts.map((h) => (
                  <option key={h} value={`@${h}`} />
                ))}
              </datalist>
            )}
          </label>
          <label>Published in last (days)
            <input
              className="form-input"
              aria-label="Published within the last days"
              type="number"
              min={1}
              max={36500}
              step={1}
              placeholder="All dates"
              value={days}
              onChange={(event) => setDays(event.target.value)}
            />
          </label>
          <label>Capture status
            <select
              className="form-input"
              aria-label="Capture status"
              value={captureStatus}
              onChange={(event) => setCaptureStatus(event.target.value as typeof captureStatus)}
            >
              <option value="">Any status</option>
              {(['complete', 'partial', 'preview', 'unavailable', 'failed'] as const).map((status) => (
                <option key={status} value={status}>{status}</option>
              ))}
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
          onClick={() => { setPinnedOnly((v) => !v); setPageOffset(0); }}
        >
          ★ Pinned{pinnedRefs.size > 0 ? ` (${pinnedRefs.size})` : ''}
        </button>

        <span style={{ marginLeft: 'auto', fontSize: '12px', color: 'var(--text-muted)' }}>
          {totalCount} items
        </span>
      </div>

      {degraded && <div role="status">Semantic model unavailable. Showing keyword-only results.</div>}
      {pinError && (
        <div role="alert" className="ti-card" style={{ color: '#FCA5A5', padding: '8px 12px', fontSize: '12px' }}>
          {pinError}
        </div>
      )}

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
            {pinnedOnly
              ? (pinnedRefs.size === 0
                  ? 'No pinned playbooks yet. Click ☆ Pin on any item to save it here.'
                  : 'No matching pinned playbooks found.')
              : 'No matching documents found.'}
          </div>
        ) : (
          results.map((item) => {
            const itemRef = refHandleForItem(item);
            const isPinned = pinnedRefs.has(itemRef);
            const hasVision = (item.media || []).some((m) => m.vision_summary);
            const authorLabel = item.author_name || item.author_handle || item.id;
            return (
              <article
                key={`${item.kind}:${item.id}`}
                className="ti-card"
                style={{ transition: 'background 120ms ease' }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <button
                    type="button"
                    onClick={() => { void openItem(item); }}
                    style={{
                      display: 'flex', alignItems: 'center', gap: '6px', background: 'none', border: 'none',
                      padding: 0, cursor: 'pointer', textAlign: 'left', color: 'var(--text-primary)',
                    }}
                  >
                    <span style={{ color: 'var(--accent-light)' }}>{getKindIcon(item.kind)}</span>
                    <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>
                      {item.title ? decodeHtmlEntities(item.title) : authorLabel}
                    </span>
                  </button>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      aria-label={isPinned ? 'Unpin playbook' : 'Pin playbook'}
                      aria-pressed={isPinned}
                      style={{ minHeight: '22px', padding: '1px 7px', fontSize: '11px' }}
                      onClick={(e) => { void togglePin(e, item); }}
                    >
                      {isPinned ? '★ Pinned' : '☆ Pin'}
                    </button>
                    <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                      {formatFriendlyDate(item.published_at || item.collected_at)}
                    </span>
                  </div>
                </div>

                {/* 150-char Snippet */}
                <p style={{ fontSize: '13px', color: '#D1D5DB', lineHeight: '1.5' }}>
                  {truncateSnippet(decodeHtmlEntities(item.content_text || ''), 150) ||
                    (item.kind === 'thread' ? 'No member text was captured. Recapture required.' : 'No text was captured.')}
                </p>

                {/* Inline media thumbnails (Wave 33) */}
                {item.media && item.media.length > 0 && (
                  <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', marginTop: '6px' }}>
                    {item.media.slice(0, 3).map((m, idx) => {
                      const src = m.serve_url ? `${api.baseUrl || 'http://127.0.0.1:3010'}${m.serve_url}` : (m.media_url || m.remote_url || '');
                      return src ? (
                        <button
                          key={m.media_index ?? idx}
                          type="button"
                          aria-label={m.vision_summary ? 'Inspect vision-analyzed attachment' : `Inspect attachment ${idx + 1}`}
                          title="Click to inspect full image & Vision LLM analysis"
                          onClick={(e) => {
                            e.stopPropagation();
                            setLightbox({
                              src,
                              ref: itemRef,
                              author: item.author_handle || item.author_name || 'unknown',
                              vision: m.vision_summary,
                              item,
                            });
                          }}
                          style={{ padding: 0, border: 'none', background: 'none', cursor: 'zoom-in', borderRadius: '6px', lineHeight: 0 }}
                        >
                          <img
                            src={src}
                            alt={m.vision_summary ? 'Vision-analyzed attachment' : ''}
                            loading="lazy"
                            style={{ height: '64px', maxWidth: '96px', objectFit: 'cover', borderRadius: '6px', border: '1px solid var(--border-subtle)', display: 'block' }}
                          />
                        </button>
                      ) : null;
                    })}
                  </div>
                )}

                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11px', color: 'var(--text-muted)', gap: '8px' }}>
                  <span className={`status-badge ${item.content_state === 'complete' ? 'idle' : 'partial'}`}>
                    {item.content_state}
                  </span>

                  {item.has_unread_media && !hasVision && (
                    <span style={{ color: '#FCD34D' }}>Unread media</span>
                  )}
                  {hasVision && (
                    <span style={{ color: '#FCD34D' }}>Vision</span>
                  )}

                  <CopyRefButton item={item} style={{ marginLeft: 'auto' }} />
                  <button
                    type="button"
                    onClick={() => { void openItem(item); }}
                    style={{
                      background: 'none', border: 'none', padding: 0, cursor: 'pointer',
                      color: 'var(--accent-light)', fontWeight: 500, fontSize: 'inherit',
                    }}
                  >
                    View full →
                  </button>
                </div>
              </article>
            );
          })
        )}
      </div>

      <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
        <button type="button" className="btn btn-secondary" aria-label="Previous page" disabled={isLoading || pageOffset === 0} onClick={() => setPageOffset(Math.max(0, pageOffset - 50))}>Previous</button>
        <span>{results.length ? `${pageOffset + 1}–${pageOffset + results.length} of ${totalCount}` : `0 of ${totalCount}`}</span>
        <button type="button" className="btn btn-secondary" aria-label="Next page" disabled={isLoading || !results.length || pageOffset + results.length >= totalCount} onClick={() => setPageOffset(pageOffset + 50)}>Next</button>
      </div>

      {lightbox && (
        <div
          ref={lightboxRef}
          role="dialog"
          aria-modal="true"
          aria-label="Image and Vision LLM preview"
          onClick={() => setLightbox(null)}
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
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
              <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>
                {lightbox.author} · <code>{lightbox.ref}</code>
              </span>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <CopyRefButton item={lightbox.item} />
                <button
                  type="button"
                  className="btn btn-secondary"
                  style={{ minHeight: '28px', padding: '2px 10px', fontSize: '11px' }}
                  onClick={() => {
                    const target = lightbox.item;
                    setLightbox(null);
                    void openItem(target);
                  }}
                >
                  Open full details
                </button>
                <button type="button" className="btn btn-secondary" onClick={() => setLightbox(null)}>Close</button>
              </div>
            </div>
            <img src={lightbox.src} alt="" style={{ maxWidth: '100%', maxHeight: '56vh', objectFit: 'contain', borderRadius: '8px', background: '#0b0e14' }} />
            {lightbox.vision && (
              <div style={{ fontSize: '12px', color: '#E5E7EB', lineHeight: 1.5, padding: '10px 12px', borderRadius: '8px', background: 'var(--bg-surface-elevated)' }}>
                <div style={{ fontWeight: 600, color: '#FCD34D', marginBottom: '4px' }}>Vision LLM Analysis</div>
                <div>{lightbox.vision}</div>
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
          isPinned={pinnedRefs.has(refHandleForItem(selectedItem))}
          onTogglePin={togglePin}
          onClose={closeItem}
        />
      )}
    </div>
  );
};
