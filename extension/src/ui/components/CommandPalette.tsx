/**
 * CommandPalette (Wave 33): keyboard-first jump/search palette.
 * Opens with Ctrl/Cmd+K, or '/' when not typing in an input. Actions:
 * navigate routes, filter Library by any watched expert, Has Media library,
 * and quick-open Settings/Errors. Mounted once at the app root; it owns its
 * own global keydown listener and renders nothing while closed.
 */
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { defaultApiClient } from '../../api';

interface PaletteAction {
  id: string;
  label: string;
  hint: string;
  run: () => void;
}

const ROUTES: Array<{ route: string; label: string }> = [
  { route: 'overview', label: 'Go to Overview' },
  { route: 'library', label: 'Go to Library' },
  { route: 'channels', label: 'Go to Channels' },
  { route: 'rejected', label: 'Go to Rejected' },
  { route: 'settings', label: 'Open Settings' },
  { route: 'diagnostics', label: 'Go to Diagnostics' },
  { route: 'errors', label: 'Open Errors' },
];

function isTypingTarget(t: EventTarget | null): boolean {
  if (!(t instanceof HTMLElement)) return false;
  const tag = t.tagName;
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || t.isContentEditable;
}

export const CommandPalette: React.FC<{ onNavigate?: (route: string) => void }> = ({ onNavigate }) => {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [activeIdx, setActiveIdx] = useState(0);
  const [experts, setExperts] = useState<string[]>([]);
  const inputRef = useRef<HTMLInputElement>(null);

  const navigate = useCallback((route: string) => {
    if (onNavigate) onNavigate(route);
    else window.location.hash = `#/${route}`;
  }, [onNavigate]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && (e.key === 'k' || e.key === 'K')) {
        e.preventDefault();
        setOpen((v) => !v);
        return;
      }
      if (e.key === '/' && !open && !isTypingTarget(e.target)) {
        e.preventDefault();
        setOpen(true);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open]);

  useEffect(() => {
    if (!open) return;
    setQuery('');
    setActiveIdx(0);
    const t = setTimeout(() => inputRef.current?.focus(), 0);
    let cancelled = false;
    defaultApiClient.getWatchlist().then((res) => {
      if (!cancelled && res.ok && res.data) setExperts(res.data.handles || []);
    }).catch(() => {});
    return () => { cancelled = true; clearTimeout(t); };
  }, [open]);

  const actions = useMemo<PaletteAction[]>(() => {
    const list: PaletteAction[] = ROUTES.map((r) => ({
      id: `route:${r.route}`,
      label: r.label,
      hint: `#/${r.route}`,
      run: () => navigate(r.route),
    }));
    list.push({
      id: 'library:has-media',
      label: 'Library: Has Media only',
      hint: 'visuals & screenshots',
      run: () => {
        try { sessionStorage.setItem('ti_library_has_media', '1'); } catch { /* ignore */ }
        navigate('library');
        window.dispatchEvent(new Event('ti:library-has-media'));
      },
    });
    for (const h of experts) {
      const handle = String(h).replace(/^@/, '');
      list.push({
        id: `expert:${handle}`,
        label: `Filter Library by @${handle}`,
        hint: 'watched expert',
        run: () => {
          try { sessionStorage.setItem('ti_library_author', handle); } catch { /* ignore */ }
          navigate('library');
          window.dispatchEvent(new CustomEvent('ti:library-author', { detail: handle }));
        },
      });
    }
    const q = query.trim().toLowerCase().replace(/^@/, '');
    if (!q) return list;
    return list.filter((a) => `${a.label} ${a.hint}`.toLowerCase().includes(q));
  }, [experts, query, navigate]);

  useEffect(() => { setActiveIdx(0); }, [query]);

  if (!open) return null;

  const choose = (action: PaletteAction) => {
    setOpen(false);
    action.run();
  };

  const onInputKey = (e: React.KeyboardEvent) => {
    if (e.key === 'Escape') { setOpen(false); return; }
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setActiveIdx((i) => Math.min(i + 1, Math.max(0, actions.length - 1)));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActiveIdx((i) => Math.max(i - 1, 0));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      const a = actions[activeIdx];
      if (a) choose(a);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Command palette"
      style={{ position: 'fixed', inset: 0, backgroundColor: 'rgba(0,0,0,0.55)', zIndex: 1000, display: 'flex', justifyContent: 'center', alignItems: 'flex-start', paddingTop: '12vh' }}
      onClick={() => setOpen(false)}
    >
      <div
        className="ti-card"
        style={{ width: 'min(560px, 92vw)', padding: '10px', display: 'flex', flexDirection: 'column', gap: '8px' }}
        onClick={(e) => e.stopPropagation()}
      >
        <input
          ref={inputRef}
          aria-label="Command search"
          placeholder="Jump to a view, filter by expert, Has Media…  (Ctrl+K)"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={onInputKey}
          style={{ width: '100%', minHeight: '40px', padding: '8px 12px', fontSize: '14px' }}
        />
        <div role="listbox" aria-label="Commands" style={{ maxHeight: '320px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '2px' }}>
          {actions.length === 0 && (
            <div style={{ padding: '10px 12px', color: 'var(--text-muted)', fontSize: '13px' }}>No matching commands.</div>
          )}
          {actions.map((a, i) => (
            <button
              key={a.id}
              type="button"
              role="option"
              aria-selected={i === activeIdx}
              onClick={() => choose(a)}
              onMouseEnter={() => setActiveIdx(i)}
              style={{
                display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px',
                textAlign: 'left', minHeight: '36px', padding: '6px 10px', borderRadius: '6px',
                border: '1px solid transparent', cursor: 'pointer', fontSize: '13px',
                backgroundColor: i === activeIdx ? 'var(--bg-surface-elevated)' : 'transparent',
                color: 'var(--text-primary)',
              }}
            >
              <span>{a.label}</span>
              <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>{a.hint}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
