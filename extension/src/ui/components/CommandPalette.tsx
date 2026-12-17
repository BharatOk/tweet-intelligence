/**
 * CommandPalette (Wave 33/38/46): keyboard-first jump/search palette.
 * Opens with Ctrl/Cmd+K, '/' when not typing in an input, or the topbar trigger.
 * Actions: navigate routes, filter Library by kind/expert/Has Media/Pinned,
 * run collection, create backup, and copy MCP prompts.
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
  { route: 'linkedin', label: 'Go to LinkedIn' },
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

export const CommandPalette: React.FC<{
  onNavigate?: (route: string) => void;
  onRunCollection?: () => void;
}> = React.memo(({ onNavigate, onRunCollection }) => {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [activeIdx, setActiveIdx] = useState(0);
  const [experts, setExperts] = useState<string[]>([]);
  const [toast, setToast] = useState<{ kind: 'info' | 'success' | 'error'; message: string } | null>(null);
  const expertsLoadedRef = useRef(false);
  const dialogRef = useRef<HTMLDivElement>(null);
  const openerRef = useRef<HTMLElement | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const optionRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const navViaKeyboardRef = useRef(false);
  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const mountedRef = useRef(true);
  const isBackingUpRef = useRef(false);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    };
  }, []);

  const showToast = useCallback((kind: 'info' | 'success' | 'error', message: string, autoHideMs?: number) => {
    if (!mountedRef.current) return;
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    setToast({ kind, message });
    if (autoHideMs && autoHideMs > 0) {
      toastTimerRef.current = setTimeout(() => {
        if (mountedRef.current) setToast(null);
      }, autoHideMs);
    }
  }, []);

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
      if (e.key === 'Escape' && open) {
        e.preventDefault();
        setOpen(false);
        return;
      }
      if (e.key === '/' && !open && !isTypingTarget(e.target)) {
        e.preventDefault();
        setOpen(true);
      }
    };
    const onTriggerOpen = () => setOpen(true);
    window.addEventListener('keydown', onKey);
    window.addEventListener('ti:open-command-palette', onTriggerOpen);
    return () => {
      window.removeEventListener('keydown', onKey);
      window.removeEventListener('ti:open-command-palette', onTriggerOpen);
    };
  }, [open]);

  useEffect(() => {
    if (!open) return;
    openerRef.current = document.activeElement as HTMLElement | null;
    setQuery('');
    setActiveIdx(0);
    const t = setTimeout(() => inputRef.current?.focus(), 0);
    const restoreFocus = () => {
      clearTimeout(t);
      const opener = openerRef.current;
      openerRef.current = null;
      if (opener?.isConnected) opener.focus();
    };
    if (expertsLoadedRef.current) {
      return restoreFocus;
    }
    let cancelled = false;
    defaultApiClient.getWatchlist().then((res) => {
      if (!cancelled && res.ok && res.data) {
        expertsLoadedRef.current = true;
        setExperts(res.data.handles || []);
      }
    }).catch(() => {});
    return () => { cancelled = true; restoreFocus(); };
  }, [open]);

  useEffect(() => {
    if (!open || !navViaKeyboardRef.current) return;
    navViaKeyboardRef.current = false;
    optionRefs.current[activeIdx]?.scrollIntoView?.({ block: 'nearest' });
  }, [activeIdx, open]);

  const actions = useMemo<PaletteAction[]>(() => {
    const list: PaletteAction[] = ROUTES.map((r) => ({
      id: `route:${r.route}`,
      label: r.label,
      hint: `#/${r.route}`,
      run: () => navigate(r.route),
    }));
    list.push({
      id: 'action:run-collection',
      label: 'Run collection',
      hint: 'start X + YouTube sync',
      run: () => {
        if (onRunCollection) onRunCollection();
        else void defaultApiClient.startRun('all', 'manual').catch(() => {});
      },
    });
    list.push({
      id: 'action:create-backup',
      label: 'Create Backup',
      hint: 'verified database snapshot',
      run: () => {
        if (isBackingUpRef.current) {
          showToast('info', 'Backup already in progress…', 4000);
          navigate('settings');
          return;
        }
        isBackingUpRef.current = true;
        showToast('info', 'Creating verified database backup…');
        void defaultApiClient.createBackup()
          .then((res) => {
            if (!mountedRef.current) return;
            if (res?.ok) {
              const target = res.data?.backup_file || 'data/backups';
              showToast('success', `Backup created successfully at ${target}`, 6000);
            } else {
              const code = res?.error?.code || '';
              const detail = res?.error?.message || 'Unknown error';
              const msg = ['OFFLINE', 'TIMEOUT'].includes(code)
                ? `Could not confirm backup completion: ${detail}. Check Diagnostics for the latest verified backup before retrying.`
                : `Backup failed: ${detail}`;
              showToast('error', msg, 8000);
            }
          })
          .catch((err: any) => {
            if (!mountedRef.current) return;
            const detail = err?.message || 'Could not reach Core';
            showToast(
              'error',
              `Could not confirm backup completion: ${detail}. Check Diagnostics for the latest verified backup before retrying.`,
              8000,
            );
          })
          .finally(() => {
            isBackingUpRef.current = false;
          });
        navigate('settings');
      },
    });
    list.push({
      id: 'library:articles',
      label: 'Library: Articles',
      hint: 'long-form X articles',
      run: () => {
        try { sessionStorage.setItem('ti_library_kind', 'article'); } catch { /* ignore */ }
        navigate('library');
        window.dispatchEvent(new CustomEvent('ti:library-kind', { detail: 'article' }));
      },
    });
    list.push({
      id: 'library:threads',
      label: 'Library: Threads',
      hint: 'multi-tweet threads',
      run: () => {
        try { sessionStorage.setItem('ti_library_kind', 'thread'); } catch { /* ignore */ }
        navigate('library');
        window.dispatchEvent(new CustomEvent('ti:library-kind', { detail: 'thread' }));
      },
    });
    list.push({
      id: 'library:videos',
      label: 'Library: Videos',
      hint: 'YouTube transcripts',
      run: () => {
        try { sessionStorage.setItem('ti_library_kind', 'video'); } catch { /* ignore */ }
        navigate('library');
        window.dispatchEvent(new CustomEvent('ti:library-kind', { detail: 'video' }));
      },
    });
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
    list.push({
      id: 'library:pinned',
      label: 'Library: ★ Pinned Playbooks',
      hint: 'saved GTM playbooks',
      run: () => {
        try { sessionStorage.setItem('ti_library_pinned', '1'); } catch { /* ignore */ }
        navigate('library');
        window.dispatchEvent(new Event('ti:library-pinned'));
      },
    });
    const copyMcpPrompt = (label: string, text: string) => {
      if (!navigator.clipboard?.writeText) {
        showToast('error', `Clipboard unavailable — could not copy ${label}.`, 5000);
        return;
      }
      void navigator.clipboard.writeText(text)
        .then(() => showToast('success', `Copied ${label} prompt to clipboard`, 3000))
        .catch(() => showToast('error', `Could not copy ${label} prompt to clipboard.`, 5000));
    };
    list.push({
      id: 'mcp:diagnose',
      label: 'Copy MCP Prompt: Diagnose Campaign',
      hint: 'campaign_diagnose()',
      run: () => copyMcpPrompt('Diagnose Campaign', 'Use Tweet Intelligence MCP campaign_diagnose(symptom="0.6% cold email reply rate") and pull the top 5 refs with Vision LLM charts.'),
    });
    list.push({
      id: 'mcp:compare',
      label: 'Copy MCP Prompt: Compare Experts',
      hint: 'compare_experts()',
      run: () => copyMcpPrompt('Compare Experts', 'Use Tweet Intelligence MCP compare_experts(topic="Clay waterfall enrichment") and synthesize agreements vs contradictions.'),
    });
    list.push({
      id: 'mcp:radar',
      label: 'Copy MCP Prompt: Weekly GTM Radar',
      hint: 'trending_topics()',
      run: () => copyMcpPrompt('Weekly GTM Radar', 'Use Tweet Intelligence MCP trending_topics(days=7) and highlight the top 3 actionable visual frameworks.'),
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
  }, [experts, query, navigate, onRunCollection, showToast]);

  useEffect(() => { setActiveIdx(0); }, [query]);

  const toastNode = toast ? (
    <div
      role={toast.kind === 'error' ? 'alert' : 'status'}
      aria-live={toast.kind === 'error' ? 'assertive' : 'polite'}
      data-testid="command-palette-toast"
      style={{
        position: 'fixed',
        right: '20px',
        bottom: '20px',
        zIndex: 1100,
        maxWidth: 'min(420px, 90vw)',
        padding: '10px 14px',
        borderRadius: '8px',
        fontSize: '13px',
        display: 'flex',
        alignItems: 'center',
        gap: '10px',
        boxShadow: '0 8px 24px rgba(0, 0, 0, 0.35)',
        backgroundColor: 'var(--bg-surface-elevated, #1e293b)',
        color: toast.kind === 'error' ? '#FCA5A5' : toast.kind === 'success' ? '#6EE7B7' : 'var(--text-primary, #f8fafc)',
        border: `1px solid ${toast.kind === 'error' ? '#EF4444' : toast.kind === 'success' ? '#10B981' : 'var(--border-subtle, #334155)'}`,
      }}
    >
      <span style={{ flex: 1 }}>{toast.message}</span>
      <button
        type="button"
        aria-label="Dismiss notification"
        onClick={() => setToast(null)}
        style={{
          background: 'none',
          border: 'none',
          color: 'inherit',
          cursor: 'pointer',
          fontSize: '14px',
          lineHeight: 1,
          padding: '2px 4px',
        }}
      >
        ×
      </button>
    </div>
  ) : null;

  if (!open) return toastNode;

  const choose = (action: PaletteAction) => {
    setOpen(false);
    action.run();
  };

  const onDialogKey = (e: React.KeyboardEvent) => {
    if (e.key === 'Escape') { e.preventDefault(); setOpen(false); return; }
    if (e.key === 'Tab') {
      const focusables = Array.from(
        dialogRef.current?.querySelectorAll<HTMLElement>('input:not([disabled]), button:not([disabled])') || [],
      );
      if (focusables.length === 0) { e.preventDefault(); return; }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (!dialogRef.current?.contains(document.activeElement) || (e.shiftKey ? document.activeElement === first : document.activeElement === last)) {
        e.preventDefault();
        (e.shiftKey ? last : first).focus();
      }
      return;
    }
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      navViaKeyboardRef.current = true;
      setActiveIdx((i) => Math.min(i + 1, Math.max(0, actions.length - 1)));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      navViaKeyboardRef.current = true;
      setActiveIdx((i) => Math.max(i - 1, 0));
    } else if (e.key === 'Home') {
      if (document.activeElement !== inputRef.current) {
        e.preventDefault();
        navViaKeyboardRef.current = true;
        setActiveIdx(0);
      }
    } else if (e.key === 'End') {
      if (document.activeElement !== inputRef.current) {
        e.preventDefault();
        navViaKeyboardRef.current = true;
        setActiveIdx(Math.max(0, actions.length - 1));
      }
    } else if (e.key === 'Enter') {
      e.preventDefault();
      const a = actions[activeIdx];
      if (a) choose(a);
    }
  };

  const activeOptionId = actions[activeIdx] ? `ti-cmd-opt-${activeIdx}` : undefined;

  return (
    <>
      {toastNode}
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Command palette"
        onKeyDown={onDialogKey}
        style={{ position: 'fixed', inset: 0, backgroundColor: 'rgba(0,0,0,0.55)', zIndex: 1000, display: 'flex', justifyContent: 'center', alignItems: 'flex-start', paddingTop: '12vh' }}
        onClick={() => setOpen(false)}
      >
      <div
        ref={dialogRef}
        className="ti-card"
        style={{ width: 'min(560px, 92vw)', padding: '10px', display: 'flex', flexDirection: 'column', gap: '8px' }}
        onClick={(e) => e.stopPropagation()}
      >
        <input
          ref={inputRef}
          aria-label="Command search"
          aria-controls="ti-command-listbox"
          aria-activedescendant={activeOptionId}
          placeholder="Jump to a view, filter by expert, Articles/Threads/Videos…  (Ctrl+K)"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          style={{ width: '100%', minHeight: '40px', padding: '8px 12px', fontSize: '14px' }}
        />
        <div id="ti-command-listbox" role="listbox" aria-label="Commands" style={{ maxHeight: '320px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '2px' }}>
          {actions.length === 0 && (
            <div style={{ padding: '10px 12px', color: 'var(--text-muted)', fontSize: '13px' }}>No matching commands.</div>
          )}
          {actions.map((a, i) => (
            <button
              key={a.id}
              id={`ti-cmd-opt-${i}`}
              ref={(el) => { optionRefs.current[i] = el; }}
              type="button"
              role="option"
              aria-selected={i === activeIdx}
              onClick={() => choose(a)}
              onFocus={() => setActiveIdx(i)}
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
    </>
  );
});
