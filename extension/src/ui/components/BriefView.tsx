/**
 * BriefView component - the morning paper.
 *
 * The product, in Bharat's words: "the morning-newspaper pass over my niche
 * without me scrolling anything." One card per morning: what arrived, what it
 * says, and a citation on every claim that expands to its source.
 *
 * Backend contract: GET /v1/brief?hours=&write=
 * The plain edition always exists. The written edition is optional: if the model
 * is unavailable the brief downgrades and says so, it never shows an empty page.
 */

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Newspaper, ExternalLink, RefreshCw, AlertTriangle, ChevronRight, ChevronDown } from 'lucide-react';
import { ApiClient, BriefData, BriefItem, BriefSections } from '../../api';

interface BriefViewProps {
  api: ApiClient;
  coreConnected?: boolean;
}

const WINDOWS: Array<{ hours: number; label: string }> = [
  { hours: 24, label: 'Last 24 hours' },
  { hours: 72, label: 'Last 3 days' },
  { hours: 168, label: 'Last 7 days' },
];

const PLAIN_SECTIONS: Array<{ key: keyof BriefSections; title: string }> = [
  { key: 'articles', title: 'LONG-FORM' },
  { key: 'posts', title: 'WHAT EXPERTS ARE SAYING' },
  { key: 'quick', title: 'IN BRIEF' },
  { key: 'threads', title: 'THREADS' },
  { key: 'videos', title: 'NEW VIDEOS' },
];

const KIND_LABEL: Record<string, string> = {
  tweet: 'Post',
  article: 'Article',
  thread: 'Thread',
  youtube: 'Video',
};

const kindOf = (ref: string) => KIND_LABEL[ref.split(':')[0]] || 'Source';
const emptySections: BriefSections = { articles: [], posts: [], quick: [], threads: [], videos: [] };

export const BriefView: React.FC<BriefViewProps> = ({ api, coreConnected = true }) => {
  const [hours, setHours] = useState(24);
  const [brief, setBrief] = useState<BriefData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [openRef, setOpenRef] = useState<string | null>(null);
  const requestSeq = useRef(0);
  useEffect(() => () => { requestSeq.current++; }, []);

  const load = useCallback(async (windowHours: number) => {
    const request = ++requestSeq.current;
    setIsLoading(true);
    setLoadError(null);
    try {
      const res = await api.getBrief(windowHours, true);
      if (request !== requestSeq.current) return;
      if (res.ok && res.data) {
        setBrief(res.data);
        setOpenRef(null);
      } else {
        setLoadError(res.error?.message || 'Could not assemble the brief.');
      }
    } catch (err: any) {
      if (request === requestSeq.current) setLoadError(err?.message || 'Could not reach Core.');
    } finally {
      if (request === requestSeq.current) setIsLoading(false);
    }
  }, [api]);

  useEffect(() => {
    if (!coreConnected) {
      setLoadError('Core is offline. The brief will load when it reconnects.');
      setBrief(null);
      return;
    }
    void load(hours);
  }, [coreConnected, hours, load]);

  const sources: Record<string, BriefItem> = {};
  for (const { key } of PLAIN_SECTIONS) {
    for (const item of brief?.sections?.[key] || []) sources[item.ref] = item;
  }

  const generated = brief?.generated_at ? new Date(brief.generated_at) : null;
  const generatedLabel = generated && !Number.isNaN(generated.getTime())
    ? generated.toLocaleString() : 'just now';
  const totalItems = Object.values(brief?.counts || {})
    .reduce((sum: number, count) => sum + (typeof count === 'number' ? count : 0), 0);

  const sourceCard = (ref: string) => {
    const item = sources[ref];
    if (!item) return null;
    const who = item.author || item.channel || 'Unknown author';
    const body = item.excerpt || item.summary || item.title || '';
    return (
      <div
        key={`src-${ref}`}
        role="region"
        aria-label={`Source ${ref}`}
        className="ti-card"
        style={{ display: 'flex', flexDirection: 'column', gap: '4px', padding: '10px 12px', marginTop: '6px' }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: '8px', flexWrap: 'wrap', alignItems: 'baseline' }}>
          <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-primary)' }}>{who}</span>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            {item.date}{item.state && item.state !== 'complete' ? ` - ${item.state}` : ''}
            {typeof item.members === 'number' ? ` - ${item.members} posts` : ''}
          </span>
        </div>
        {body && (
          <div style={{ fontSize: '12px', color: 'var(--text-secondary)', whiteSpace: 'pre-wrap' }}>{body}</div>
        )}
        {item.url && (
          <a
            href={item.url}
            target="_blank"
            rel="noreferrer"
            style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', color: 'var(--accent-light)', fontSize: '12px', textDecoration: 'none' }}
          >
            <span>Open source</span>
            <ExternalLink size={12} />
          </a>
        )}
      </div>
    );
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Newspaper size={18} style={{ color: 'var(--accent-light)' }} />
          <h2 style={{ fontSize: '18px', fontWeight: 600 }}>The Brief</h2>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <label htmlFor="brief-window" style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Window</label>
          <select
            id="brief-window"
            aria-label="Brief window"
            className="btn btn-secondary"
            value={hours}
            onChange={(event) => setHours(Number(event.target.value))}
            style={{ padding: '6px 8px' }}
          >
            {WINDOWS.map(window => (
              <option key={window.hours} value={window.hours}>{window.label}</option>
            ))}
          </select>
          <button
            type="button"
            className="btn btn-secondary"
            aria-label="Refresh the brief"
            disabled={isLoading || !coreConnected}
            onClick={() => void load(hours)}
          >
            <RefreshCw size={13} />
            <span>{isLoading ? 'Assembling…' : 'Refresh'}</span>
          </button>
        </div>
      </div>

      <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
        What arrived in the window, in one pass - so this replaces the morning scroll.
        Every claim carries a source you can open.
      </p>

      {loadError && (
        <div className="ti-card" role="alert">
          <p>{loadError}</p>
          {coreConnected && (
            <button type="button" className="btn btn-secondary" onClick={() => void load(hours)}>Retry</button>
          )}
        </div>
      )}

      {isLoading && !brief && !loadError && (
        <div className="ti-card" style={{ textAlign: 'center', color: 'var(--text-muted)' }}>Assembling the brief...</div>
      )}

      {brief && (
        <>
          <div className="ti-card" style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: '10px', flexWrap: 'wrap', alignItems: 'baseline' }}>
              <span style={{ fontSize: '11px', letterSpacing: '0.6px', color: 'var(--text-muted)' }}>
                {brief.mode === 'llm' ? 'WRITTEN EDITION' : 'PLAIN EDITION'} - LAST {brief.hours}H
              </span>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>assembled {generatedLabel}</span>
            </div>

            {brief.mode !== 'llm' && brief.llm_error && (
              <div style={{ display: 'flex', alignItems: 'flex-start', gap: '6px', fontSize: '12px', color: 'var(--text-secondary)' }}>
                <AlertTriangle size={14} style={{ color: '#F59E0B', flexShrink: 0, marginTop: '2px' }} />
                <span>Plain edition: the writing model did not answer ({brief.llm_error}). Everything below is stored material, nothing is summarised.</span>
              </div>
            )}

            {brief.edition ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {brief.edition.headline && (
                  <h3 style={{ fontSize: '17px', fontWeight: 700, lineHeight: 1.35 }}>{brief.edition.headline}</h3>
                )}
                {brief.edition.sections.map((section, index) => (
                  <div key={`${section.title}-${index}`} style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    <h4 style={{ fontSize: '11px', letterSpacing: '0.6px', color: 'var(--accent-light)' }}>{section.title.toUpperCase()}</h4>
                    {section.items.map((item, itemIndex) => (
                      <div key={`${section.title}-${itemIndex}`} style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                        <p style={{ fontSize: '13px', color: 'var(--text-primary)', lineHeight: 1.5, whiteSpace: 'pre-wrap' }}>{item.text}</p>
                        <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                          {item.refs.map(ref => (
                            <button
                              key={ref}
                              type="button"
                              className="btn btn-secondary"
                              aria-label={`Show ${ref}`}
                              aria-expanded={openRef === ref}
                              onClick={() => setOpenRef(openRef === ref ? null : ref)}
                              style={{ fontSize: '11px', padding: '2px 8px', display: 'inline-flex', alignItems: 'center', gap: '4px' }}
                            >
                              {openRef === ref ? <ChevronDown size={11} /> : <ChevronRight size={11} />}
                              <span>{kindOf(ref)}</span>
                            </button>
                          ))}
                        </div>
                        {openRef && item.refs.includes(openRef) && sourceCard(openRef)}
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {PLAIN_SECTIONS.map(({ key, title }) => {
                  const items = brief.sections?.[key] || [];
                  if (!items.length) return null;
                  return (
                    <div key={key} style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      <h4 style={{ fontSize: '11px', letterSpacing: '0.6px', color: 'var(--accent-light)' }}>{title}</h4>
                      {items.map(item => (
                        <div key={item.ref} style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', gap: '10px', flexWrap: 'wrap', alignItems: 'baseline' }}>
                            <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>
                              {item.author || item.channel || 'Unknown author'}
                              {item.title ? ` - ${item.title}` : ''}
                            </span>
                            <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                              {item.date}{item.state && item.state !== 'complete' ? ` - ${item.state}` : ''}
                              {typeof item.members === 'number' ? ` - ${item.members} posts` : ''}
                            </span>
                          </div>
                          {(item.summary || item.excerpt) && (
                            <p style={{ fontSize: '12px', color: 'var(--text-secondary)', whiteSpace: 'pre-wrap', lineHeight: 1.5 }}>
                              {item.excerpt || item.summary}
                            </p>
                          )}
                          {key === 'threads' && item.payoff && (
                            <p style={{ fontSize: '12px', color: 'var(--text-primary)', lineHeight: 1.5 }}>
                              <span style={{ color: 'var(--text-muted)' }}>lands on: </span>{item.payoff}
                            </p>
                          )}
                          {item.url && (
                            <a
                              href={item.url}
                              target="_blank"
                              rel="noreferrer"
                              style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', color: 'var(--accent-light)', fontSize: '11px', textDecoration: 'none' }}
                            >
                              <span>Open source</span>
                              <ExternalLink size={11} />
                            </a>
                          )}
                        </div>
                      ))}
                    </div>
                  );
                })}
                {!brief.counts || Object.values(brief.counts).every(count => count === 0) ? (
                  <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
                    Nothing arrived in this window yet. Widen the window or run a collection.
                  </p>
                ) : null}
              </div>
            )}
          </div>

          {brief.gaps && brief.gaps.length > 0 && (
            <details className="ti-card" style={{ padding: '8px 12px' }}>
              <summary style={{ cursor: 'pointer', fontSize: '12px', color: 'var(--text-muted)' }}>
                {brief.gaps.length} {brief.gaps.length === 1 ? 'item' : 'items'} stored but not complete
              </summary>
              {brief.gaps.map(gap => (
                <p key={gap} style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '6px' }}>{gap}</p>
              ))}
            </details>
          )}

          <p style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            {totalItems} {totalItems === 1 ? 'item' : 'items'} from your sources, assembled {generatedLabel}.
          </p>
        </>
      )}
    </div>
  );
};

export default BriefView;
