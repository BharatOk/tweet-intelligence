import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';
import { ApiClient, ErrorLog, SystemStatusData } from '../../api';
import { formatFriendlyDate } from '../state';

interface ErrorsViewProps {
  api: ApiClient;
  status?: SystemStatusData | null;
}

type FacetFilter = 'all' | string;

function errorFacet(err: ErrorLog): string {
  const explicit = String(err.facet || '').trim();
  if (explicit) return explicit;
  const source = String(err.source || '').trim();
  if (source.startsWith('system:')) return source.split(':')[1] || 'system';
  return source || 'unknown';
}

function errorTimestamp(err: ErrorLog): string {
  return err.last_seen_at || err.timestamp || err.first_seen_at || '';
}

export const ErrorsView: React.FC<ErrorsViewProps> = ({ api, status: statusProp }) => {
  const [fetchedStatus, setFetchedStatus] = useState<SystemStatusData | null>(null);
  const status = statusProp !== undefined ? statusProp : fetchedStatus;
  const [allErrors, setAllErrors] = useState<ErrorLog[]>([]);
  const [apiHistorical, setApiHistorical] = useState<number | null>(null);
  const [filteredHistorical, setFilteredHistorical] = useState<{ count: number; hasMore: boolean } | null>(null);
  const [hasMore, setHasMore] = useState(false);
  const loadSeqRef = useRef(0);
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [facet, setFacet] = useState<FacetFilter>('all');
  const [sourceFilter, setSourceFilter] = useState<string>('all');
  // Wave 32: default to Actionable only (!resolved && !stale, matching
  // Overview's actionable_unresolved); historical/resolved rows are one click away.
  const [showHistorical, setShowHistorical] = useState(false);
  const [retryingKey, setRetryingKey] = useState<string | null>(null);
  const [retryFeedback, setRetryFeedback] = useState<Record<string, { ok: boolean; message: string }>>({});

  const isFiltered = facet !== 'all' || sourceFilter !== 'all';

  const load = useCallback(async () => {
    const seq = ++loadSeqRef.current;
    setLoading(true);
    setLoadError(null);
    try {
      // Load broadly so facet/source options stay stable; filter client-side for display.
      // Wave 46: when a facet/source filter is active and showHistorical is false, include
      // stale/historical rows in the fetch so historicalCount for the active filter is accurate
      // rather than collapsing to a misleading 0.
      const res = await api.getErrorLog(
        isFiltered && sourceFilter !== 'all' ? sourceFilter : undefined,
        200,
        isFiltered ? 5 : 10,
        {
          facet: isFiltered && facet !== 'all' ? facet : undefined,
          unresolvedOnly: false,
          includeStale: showHistorical || isFiltered,
        },
      );
      if (seq !== loadSeqRef.current) return;
      if (!res.ok || !res.data) {
        setAllErrors([]);
        setFilteredHistorical(null);
        setHasMore(false);
        setLoadError(res.error?.message || 'Could not read errors.');
        return;
      }
      setAllErrors(res.data.items || []);
      setApiHistorical(typeof res.data.total_historical === 'number' ? res.data.total_historical : null);
      setHasMore(!!res.data.has_more);

      // If the broad 200-row page was capped while a facet/source filter is active, run a
      // targeted scan for that filter so its historical badge count stays accurate.
      if (isFiltered && res.data.has_more) {
        const targeted = await api.getErrorLog(
          sourceFilter === 'all' ? undefined : sourceFilter,
          200,
          30,
          {
            facet: facet === 'all' ? undefined : facet,
            unresolvedOnly: false,
            includeStale: true,
          },
        );
        if (seq !== loadSeqRef.current) return;
        if (targeted.ok && targeted.data) {
          const histCount = (targeted.data.items || []).filter((e) => e.resolved || e.stale).length;
          setFilteredHistorical({ count: histCount, hasMore: !!targeted.data.has_more });
        } else {
          setFilteredHistorical(null);
        }
      } else {
        setFilteredHistorical(null);
      }
    } catch (err: any) {
      if (seq !== loadSeqRef.current) return;
      setAllErrors([]);
      setFilteredHistorical(null);
      setHasMore(false);
      setLoadError(err?.message || 'Could not read errors.');
    } finally {
      if (seq === loadSeqRef.current) setLoading(false);
    }
  }, [api, showHistorical, isFiltered, facet, sourceFilter]);

  useEffect(() => { void load(); }, [load]);

  useEffect(() => {
    if (statusProp !== undefined || typeof api.getStatus !== 'function') return;
    let active = true;
    void api.getStatus()
      .then((res) => { if (active && res?.ok && res.data) setFetchedStatus(res.data); })
      .catch(() => {});
    return () => { active = false; };
  }, [api, statusProp]);

  const handleRetryRow = async (rowKey: string, err: ErrorLog) => {
    if (!err.source || retryingKey) return;
    setRetryingKey(rowKey);
    setRetryFeedback((prev) => {
      const next = { ...prev };
      delete next[rowKey];
      return next;
    });
    try {
      const res = await api.retryError(String(err.source), err.item_url);
      if (res.ok) {
        setRetryFeedback((prev) => ({ ...prev, [rowKey]: { ok: true, message: 'Retry queued.' } }));
        await load();
      } else {
        setRetryFeedback((prev) => ({
          ...prev,
          [rowKey]: { ok: false, message: res.error?.message || 'Retry failed.' },
        }));
      }
    } catch (e: any) {
      setRetryFeedback((prev) => ({
        ...prev,
        [rowKey]: { ok: false, message: e?.message || 'Could not reach Core.' },
      }));
    } finally {
      setRetryingKey(null);
    }
  };

  const facets = useMemo(() => {
    const set = new Set<string>();
    for (const err of allErrors) set.add(errorFacet(err));
    return ['all', ...Array.from(set).sort((a, b) => a.localeCompare(b))];
  }, [allErrors]);

  const sources = useMemo(() => {
    const set = new Set<string>();
    for (const err of allErrors) {
      const s = String(err.source || '').trim();
      if (s) set.add(s);
    }
    return ['all', ...Array.from(set).sort((a, b) => a.localeCompare(b))];
  }, [allErrors]);

  const facetSourceFiltered = useMemo(() => {
    return allErrors.filter((err) => {
      if (facet !== 'all' && errorFacet(err).toLowerCase() !== facet.toLowerCase()) return false;
      if (sourceFilter !== 'all' && String(err.source || '') !== sourceFilter) return false;
      return true;
    });
  }, [allErrors, facet, sourceFilter]);

  const historicalCount = useMemo(
    () => facetSourceFiltered.filter((e) => e.resolved || e.stale).length,
    [facetSourceFiltered],
  );
  // True DB historical count when no facet/source filter cuts the set;
  // when filtered, prefer the targeted scan count if the broad page was capped.
  const historicalLabelCount = !isFiltered && apiHistorical != null
    ? apiHistorical
    : (filteredHistorical ? filteredHistorical.count : historicalCount);
  const historicalBadge = isFiltered && filteredHistorical?.hasMore
    ? `${historicalLabelCount}+`
    : String(historicalLabelCount);

  const errors = useMemo(() => {
    if (showHistorical) return facetSourceFiltered;
    return facetSourceFiltered.filter((err) => !err.resolved && !err.stale);
  }, [facetSourceFiltered, showHistorical]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <AlertTriangle size={20} style={{ color: 'var(--status-error)' }} />
          <h2 style={{ fontSize: '18px', fontWeight: 600 }}>Errors</h2>
        </div>
        <button type="button" className="btn btn-secondary" onClick={() => void load()} disabled={loading}>
          <RefreshCw size={14} className={loading ? 'spin' : ''} />
          <span>Refresh</span>
        </button>
      </div>

      {(status?.counters?.llm_needs_attention ?? 0) > 0 && (
        <div
          role="status"
          className="ti-card"
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '12px',
            flexWrap: 'wrap',
            fontSize: '12px',
            backgroundColor: 'rgba(56, 189, 248, 0.08)',
            borderColor: 'rgba(56, 189, 248, 0.45)',
            color: 'var(--text-primary)',
          }}
        >
          <span>
            {status!.counters.llm_needs_attention} AI understanding {status!.counters.llm_needs_attention === 1 ? 'item needs' : 'items need'} attention — open{' '}
            <a href="#/settings" style={{ color: 'var(--accent-light)', fontWeight: 600, textDecoration: 'underline' }}>
              Settings → AI Understanding
            </a>{' '}
            to requeue.
          </span>
        </div>
      )}

      <div className="ti-card" style={{ gap: '10px' }}>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
          <label style={{ fontSize: '12px', color: 'var(--text-muted)', display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
            Facet
            <select
              className="form-input"
              aria-label="Filter errors by facet"
              value={facet}
              onChange={(e) => setFacet(e.target.value)}
              style={{ width: 'auto', minHeight: '30px', padding: '4px 8px' }}
            >
              {facets.map(f => <option key={f} value={f}>{f === 'all' ? 'All facets' : f}</option>)}
            </select>
          </label>
          <label style={{ fontSize: '12px', color: 'var(--text-muted)', display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
            Source
            <select
              className="form-input"
              aria-label="Filter errors by source"
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
              style={{ width: 'auto', minHeight: '30px', padding: '4px 8px' }}
            >
              {sources.map(s => <option key={s} value={s}>{s === 'all' ? 'All sources' : s}</option>)}
            </select>
          </label>
          <button
            type="button"
            className="btn btn-secondary"
            aria-pressed={showHistorical}
            onClick={() => setShowHistorical((v) => !v)}
          >
            {showHistorical ? 'Hide historical / stale' : `Show historical / stale (${historicalBadge})`}
          </button>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            {showHistorical
              ? `${errors.length} shown (incl. historical)${hasMore ? ' · more available' : ''}`
              : `${errors.length} actionable shown · ${historicalBadge} historical hidden`}
          </span>
        </div>
        <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
          Actionable errors (unresolved, not stale) shown by default across X, YouTube, LLM, storage, scheduler, MCP, Core, and UI. Historical, resolved, and stale rows stay hidden until you ask.
        </div>
      </div>

      {loadError && <div role="alert" className="ti-card" style={{ color: 'var(--status-error)' }}>{loadError}</div>}

      <div className="ti-card" style={{ gap: '10px' }}>
        {errors.length === 0 ? (
          <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
            {loading ? 'Loading errors…' : 'No matching errors.'}
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {errors.map((err, idx) => {
              const f = errorFacet(err);
              const occurrences = Math.max(1, Number(err.occurrences || 1));
              const first = err.first_seen_at || err.timestamp;
              const last = errorTimestamp(err);
              const rowKey = `${err.run_id || 'run'}-${err.code || 'err'}-${err.item_id || err.item_url || err.first_seen_at || idx}`;
              const canRetry = Boolean(!err.resolved && !err.stale && err.retryable && err.source && typeof api.retryError === 'function');
              const feedback = retryFeedback[rowKey];
              return (
                <div
                  key={rowKey}
                  style={{
                    backgroundColor: 'var(--bg-surface-elevated)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: '6px',
                    padding: '10px 12px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '4px',
                    fontSize: '12px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
                    <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
                      {err.resolved ? (
                        <span style={{ fontWeight: 700, color: 'var(--text-muted)' }}>Resolved</span>
                      ) : err.stale ? (
                        <span
                          title="Unresolved, but not on an active or latest run — no live activity"
                          style={{ fontWeight: 600, color: '#FCD34D', backgroundColor: 'rgba(245, 158, 11, 0.1)', border: '1px solid #F59E0B', borderRadius: '4px', padding: '1px 6px' }}
                        >
                          <span aria-hidden="true">⏳ </span>Stale — no live activity
                        </span>
                      ) : (
                        <span style={{ fontWeight: 700, color: '#F87171' }}>Unresolved</span>
                      )}
                      <span style={{ fontFamily: 'var(--font-mono)' }}>{err.code || 'ERROR'}</span>
                      <span style={{ color: 'var(--text-secondary)' }}>facet: {f}</span>
                      {err.source && <span style={{ color: 'var(--text-muted)' }}>source: {String(err.source)}</span>}
                      <span style={{ color: 'var(--text-muted)' }}>occurrences: {occurrences}</span>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>
                        last: {last ? formatFriendlyDate(last) : 'unknown'}
                      </span>
                      {canRetry && (
                        <button
                          type="button"
                          className="btn btn-secondary"
                          style={{ minHeight: '24px', padding: '2px 8px', fontSize: '11px' }}
                          disabled={retryingKey !== null}
                          onClick={() => { void handleRetryRow(rowKey, err); }}
                        >
                          {retryingKey === rowKey ? 'Retrying…' : 'Retry'}
                        </button>
                      )}
                    </div>
                  </div>
                  <div style={{ color: 'var(--text-primary)' }}>{err.message || 'Unknown error'}</div>
                  <div style={{ color: 'var(--text-secondary)', fontSize: '11px', display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
                    <span>first: {first ? formatFriendlyDate(first) : 'unknown'}</span>
                    {err.run_id && <span>run: {String(err.run_id)}</span>}
                    {err.item_url ? (
                      <span>
                        item:{' '}
                        <a
                          href={err.item_url}
                          target="_blank"
                          rel="noreferrer"
                          style={{ color: 'var(--accent-light)', textDecoration: 'none' }}
                        >
                          {err.item_id || err.item_url}
                        </a>
                      </span>
                    ) : err.item_id ? (
                      <span>item: {String(err.item_id)}</span>
                    ) : null}
                  </div>
                  {err.action && <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Action: {String(err.action)}</div>}
                  {feedback && (
                    <div role="status" style={{ fontSize: '11px', color: feedback.ok ? '#6EE7B7' : '#FCA5A5' }}>
                      {feedback.message}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
