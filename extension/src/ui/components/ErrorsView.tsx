import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';
import { ApiClient, ErrorLog } from '../../api';
import { formatFriendlyDate } from '../state';

interface ErrorsViewProps {
  api: ApiClient;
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

export const ErrorsView: React.FC<ErrorsViewProps> = ({ api }) => {
  const [allErrors, setAllErrors] = useState<ErrorLog[]>([]);
  const [apiHistorical, setApiHistorical] = useState<number | null>(null);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [facet, setFacet] = useState<FacetFilter>('all');
  const [sourceFilter, setSourceFilter] = useState<string>('all');
  // Wave 32: default to Actionable only (!resolved && !stale, matching
  // Overview's actionable_unresolved); historical/resolved rows are one click away.
  const [showHistorical, setShowHistorical] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      // Load broadly so facet/source options stay stable; filter client-side for display.
      const res = await api.getErrorLog(undefined, 200, 30, { unresolvedOnly: false, includeStale: showHistorical });
      if (!res.ok || !res.data) {
        setAllErrors([]);
        setHasMore(false);
        setLoadError(res.error?.message || 'Could not read errors.');
        return;
      }
      setAllErrors(res.data.items || []);
      setApiHistorical(typeof res.data.total_historical === 'number' ? res.data.total_historical : null);
      setHasMore(!!res.data.has_more);
    } catch (err: any) {
      setAllErrors([]);
      setHasMore(false);
      setLoadError(err?.message || 'Could not read errors.');
    } finally {
      setLoading(false);
    }
  }, [api, showHistorical]);

  useEffect(() => { void load(); }, [load]);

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
  // True DB historical count when no facet/source filter cuts the set
  // (the loaded page is capped; the API total is not).
  const historicalLabelCount = facet === 'all' && sourceFilter === 'all' && apiHistorical != null
    ? apiHistorical
    : historicalCount;

  const errors = useMemo(() => {
    if (showHistorical) return facetSourceFiltered;
    return facetSourceFiltered.filter((err) => !err.resolved && !err.stale);
  }, [facetSourceFiltered, showHistorical]);

  const total = allErrors.length;
  void total; // retained for future breakdowns; header now uses actionable/historical counts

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

      <div className="ti-card" style={{ gap: '10px' }}>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
          <label style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
            Facet
            <select
              aria-label="Filter errors by facet"
              value={facet}
              onChange={(e) => setFacet(e.target.value)}
              style={{ marginLeft: '6px' }}
            >
              {facets.map(f => <option key={f} value={f}>{f === 'all' ? 'All facets' : f}</option>)}
            </select>
          </label>
          <label style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
            Source
            <select
              aria-label="Filter errors by source"
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
              style={{ marginLeft: '6px' }}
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
            {showHistorical ? 'Hide historical / stale' : `Show historical / stale (${historicalLabelCount})`}
          </button>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            {showHistorical
              ? `${errors.length} shown (incl. historical)${hasMore ? ' · more available' : ''}`
              : `${errors.length} actionable shown · ${historicalLabelCount} historical hidden`}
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
              return (
                <div
                  key={`${err.run_id || 'run'}-${err.code || 'err'}-${err.item_id || err.item_url || idx}-${idx}`}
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
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: '8px', flexWrap: 'wrap' }}>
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
                    <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>
                      last: {last ? formatFriendlyDate(last) : 'unknown'}
                    </span>
                  </div>
                  <div style={{ color: 'var(--text-primary)' }}>{err.message || 'Unknown error'}</div>
                  <div style={{ color: 'var(--text-secondary)', fontSize: '11px', display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
                    <span>first: {first ? formatFriendlyDate(first) : 'unknown'}</span>
                    <span>last: {last ? formatFriendlyDate(last) : 'unknown'}</span>
                    {err.run_id && <span>run: {String(err.run_id)}</span>}
                    {(err.item_id || err.item_url) && <span>item: {String(err.item_id || err.item_url)}</span>}
                  </div>
                  {err.action && <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Action: {String(err.action)}</div>}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
