/**
 * Full-screen tab app entry point for Tweet Intelligence (app.html).
 *
 * This file is navigation and composition only. Everything the two entry
 * points used to duplicate - status and channel polling, the re-entrancy
 * guards, the stale-response counters, the run controls, the error path - now
 * lives in `shell.ts`, and every view receives the same `coreReady` gate.
 */

import React, { useState, useEffect, useCallback } from 'react';
import { createRoot } from 'react-dom/client';
import {
  LayoutDashboard,
  Tv,
  Briefcase,
  BookOpen,
  Settings as SettingsIcon,
  Activity,
  EyeOff,
  AlertTriangle,
  Menu,
  Play,
  Layers,
  ExternalLink,
} from 'lucide-react';
import { defaultApiClient, ChannelResolveResponse } from '../api';
import { useShellController } from './shell';
import { initTheme } from './theme';
import { ThemeToggle } from './components/ThemeToggle';
import { ErrorBoundary } from './ErrorBoundary';
import { OverviewTab } from './components/OverviewTab';
import { ChannelsTab } from './components/ChannelsTab';
import { LinkedInTab } from './components/LinkedInTab';
import { LibraryView } from './components/LibraryView';
import { RejectedView } from './components/RejectedView';
import { SettingsView } from './components/SettingsView';
import { DiagnosticsView } from './components/DiagnosticsView';
import { ErrorsView } from './components/ErrorsView';
import { CommandPalette } from './components/CommandPalette';
import './styles.css';

const LATEST_MANUAL_RUNS_STORAGE_KEY = 'latest_manual_source_runs';

type AppRoute = 'overview' | 'channels' | 'linkedin' | 'library' | 'rejected' | 'settings' | 'diagnostics' | 'errors';

const ROUTES: AppRoute[] = ['overview', 'channels', 'linkedin', 'library', 'rejected', 'settings', 'diagnostics', 'errors'];

const NAV_ITEMS: Array<{ route: AppRoute; label: string; icon: React.ReactNode }> = [
  { route: 'overview', label: 'Overview', icon: <LayoutDashboard size={18} /> },
  { route: 'channels', label: 'Channels', icon: <Tv size={18} /> },
  { route: 'linkedin', label: 'LinkedIn', icon: <Briefcase size={18} /> },
  { route: 'library', label: 'Library', icon: <BookOpen size={18} /> },
  { route: 'rejected', label: 'Rejected', icon: <EyeOff size={18} /> },
  { route: 'settings', label: 'Settings', icon: <SettingsIcon size={18} /> },
  { route: 'diagnostics', label: 'Diagnostics', icon: <Activity size={18} /> },
  { route: 'errors', label: 'Errors', icon: <AlertTriangle size={18} /> },
];

export const FullApp: React.FC = () => {
  const [currentRoute, setCurrentRoute] = useState<AppRoute>('overview');
  const [latestRuns, setLatestRuns] = useState<Record<string, { run_id: string; status?: string }>>({});
  const [sidebarOpen, setSidebarOpen] = useState(true);

  useEffect(() => { initTheme(); }, []);

  // Channel polling follows the visible tab; the popup polls always.
  const shell = useShellController({ channelPollMs: currentRoute === 'channels' ? 5000 : null });
  const { fetchStatus, fetchChannels } = shell;

  useEffect(() => {
    if (typeof chrome === 'undefined' || !chrome.storage?.local) return;
    const loadRuns = () => chrome.storage.local.get(LATEST_MANUAL_RUNS_STORAGE_KEY).then((stored: any) => {
      setLatestRuns(stored?.[LATEST_MANUAL_RUNS_STORAGE_KEY] || {});
    }).catch(() => {});
    void loadRuns();
    const listener = (changes: any, area: string) => {
      if (area === 'local' && changes[LATEST_MANUAL_RUNS_STORAGE_KEY]) void loadRuns();
    };
    chrome.storage.onChanged.addListener(listener);
    return () => chrome.storage.onChanged.removeListener(listener);
  }, []);

  // Parse hash route. Unknown and legacy links land on the dashboard: the
  // automated daily brief was rejected as the product (D-059).
  useEffect(() => {
    const handleHashChange = () => {
      const hash = window.location.hash.replace(/^#\/?/, '').toLowerCase();
      setCurrentRoute(ROUTES.includes(hash as AppRoute) ? (hash as AppRoute) : 'overview');
    };
    handleHashChange();
    window.addEventListener('hashchange', handleHashChange);
    return () => window.removeEventListener('hashchange', handleHashChange);
  }, []);

  const navigateTo = useCallback((route: AppRoute) => {
    window.location.hash = `#/${route}`;
    setCurrentRoute(route);
    if (route === 'overview') void fetchStatus();
  }, [fetchStatus]);

  const handlePaletteNavigate = useCallback((route: string) => {
    navigateTo(route as AppRoute);
  }, [navigateTo]);

  const handleRunCollection = useCallback(() => {
    void shell.handleRunNow();
  }, [shell.handleRunNow]);

  const handleViewDiagnostics = useCallback(() => {
    navigateTo('diagnostics');
  }, [navigateTo]);

  const handleResolveChannel = useCallback(async (input: string): Promise<ChannelResolveResponse | null> => {
    const res = await defaultApiClient.resolveChannel(input);
    return res.ok && res.data ? res.data : null;
  }, []);

  const handleAddChannel = useCallback(async (
    channelId: string,
    metadata?: { name?: string; handle?: string; rss_url?: string }
  ): Promise<boolean> => {
    const res = await defaultApiClient.addChannel({ channel_id: channelId, ...metadata });
    if (res.ok) {
      await fetchChannels();
      return true;
    }
    throw new Error(res.error?.message || 'Could not add this channel.');
  }, [fetchChannels]);

  const handleToggleChannel = useCallback(async (channelId: string, enabled: boolean) => {
    const response = await defaultApiClient.updateChannel(channelId, { enabled });
    if (!response.ok) throw new Error(response.error?.message || 'Could not change channel tracking.');
    await fetchChannels();
  }, [fetchChannels]);

  const handleUpdateLanguages = useCallback(async (channelId: string, languages: string[]) => {
    const response = await defaultApiClient.updateChannel(channelId, { preferred_languages: languages });
    if (!response.ok) throw new Error(response.error?.message || 'Could not save languages.');
    await fetchChannels();
    return true;
  }, [fetchChannels]);

  const handleDeleteChannel = useCallback(async (channelId: string) => {
    const response = await defaultApiClient.deleteChannel(channelId);
    if (!response.ok) throw new Error(response.error?.message || 'Could not stop tracking this channel.');
    await fetchChannels();
  }, [fetchChannels]);

  return (
    <div className={`app-container ${sidebarOpen ? '' : 'sidebar-collapsed'}`}>
      <CommandPalette onNavigate={handlePaletteNavigate} onRunCollection={handleRunCollection} />
      <aside className="app-sidebar" role="navigation" aria-label="Main Navigation">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">TI</span>
          <div>
            <div className="brand-name">Tweet Intelligence</div>
            <div className="brand-sub">Collection &amp; library</div>
          </div>
        </div>

        <div className="sidebar-section">Workspace</div>
        {NAV_ITEMS.slice(0, 5).map(item => (
          <button
            key={item.route}
            type="button"
            className={`app-nav-item ${currentRoute === item.route ? 'active' : ''}`}
            aria-label={item.label}
            title={item.label}
            aria-current={currentRoute === item.route ? 'page' : undefined}
            onClick={() => navigateTo(item.route)}
          >
            {item.icon}
            <span>{item.label}</span>
          </button>
        ))}

        <div className="sidebar-section">Quick actions</div>
        <button type="button" className="app-nav-item" aria-label="Run collection" title="Start a collection run" disabled={shell.isStartingRun} onClick={handleRunCollection}>
          <Play size={18} /><span>{shell.isStartingRun ? 'Starting…' : 'Run collection'}</span>
        </button>
        <button type="button" className="app-nav-item" aria-label="Core health" title="Open Core health diagnostics" onClick={() => navigateTo('diagnostics')}>
          <Activity size={18} /><span>Core health</span>
        </button>
        <button type="button" className="app-nav-item" aria-label="LLM settings" title="Open LLM processing settings" onClick={() => navigateTo('settings')}>
          <Layers size={18} /><span>LLM settings</span>
        </button>
        <button type="button" className="app-nav-item" aria-label="Open X" title="Open X account" onClick={() => {
          if (typeof chrome !== 'undefined' && chrome.tabs?.create) chrome.tabs.create({ url: 'https://x.com' });
          else if (typeof window !== 'undefined') window.open('https://x.com', '_blank', 'noopener,noreferrer');
        }}>
          <ExternalLink size={18} /><span>Open X</span>
        </button>

        <div className="sidebar-section">System</div>
        {NAV_ITEMS.slice(5).map(item => (
          <button
            key={item.route}
            type="button"
            className={`app-nav-item ${currentRoute === item.route ? 'active' : ''}`}
            aria-label={item.label}
            title={item.label}
            aria-current={currentRoute === item.route ? 'page' : undefined}
            onClick={() => navigateTo(item.route)}
          >
            {item.icon}
            <span>{item.label}</span>
            {item.route === 'errors' && (() => {
              const errorBadgeCount = shell.status?.counters?.errors_need_attention ?? shell.status?.counters?.need_attention ?? 0;
              return errorBadgeCount > 0 ? (
                <span
                  className="status-badge error"
                  style={{ marginLeft: 'auto', fontSize: '10px', padding: '1px 6px', minWidth: '18px', textAlign: 'center' }}
                >
                  {errorBadgeCount}
                </span>
              ) : null;
            })()}
          </button>
        ))}
      </aside>

      <main className="app-main" role="main">
        <div className="app-topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="hamburger"
              aria-label="Toggle sidebar"
              onClick={() => setSidebarOpen((open) => !open)}
            >
              <Menu size={17} />
            </button>
            <div className="topbar-crumb">Pages / <strong>{NAV_ITEMS.find(item => item.route === currentRoute)?.label}</strong></div>
          </div>
          <div className="topbar-right">
            <button
              type="button"
              className="btn btn-secondary"
              aria-label="Open command palette"
              title="Open command palette (Ctrl+K)"
              style={{ minHeight: '28px', padding: '2px 8px', fontSize: '11px', fontFamily: 'var(--font-mono)' }}
              onClick={() => window.dispatchEvent(new Event('ti:open-command-palette'))}
            >
              Ctrl+K
            </button>
            <ThemeToggle />
            <div className="connection-pill" role="status" aria-live="polite">
              <span className={`connection-dot ${shell.connectionState}`} />
              <span>{shell.connectionState === 'connected' ? 'Connected' : shell.connectionState === 'stale' ? 'Stale' : 'Offline'}</span>
            </div>
            <span className="top-avatar" aria-hidden="true">BH</span>
          </div>
        </div>

        {currentRoute !== 'overview' && shell.actionError && (
          <div
            role="alert"
            aria-live="assertive"
            data-testid="global-action-error"
            className="ti-card"
            style={{
              margin: '0 0 12px',
              padding: '10px 14px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: '12px',
              borderColor: 'var(--status-error, #EF4444)',
            }}
          >
            <span style={{ fontSize: '13px' }}>
              {shell.actionError.message}
              {shell.actionError.action ? ` — ${shell.actionError.action}` : ''}
            </span>
            <div style={{ display: 'flex', gap: '8px', flexShrink: 0 }}>
              {shell.pausedXRunId ? (
                <button type="button" className="btn btn-primary" onClick={() => void shell.handleResumeRun(shell.pausedXRunId!)}>
                  Resume
                </button>
              ) : (
                <button type="button" className="btn btn-secondary" onClick={() => navigateTo('overview')}>
                  Overview
                </button>
              )}
              <button type="button" className="btn btn-secondary" aria-label="Dismiss error" onClick={shell.clearActionError}>
                Dismiss
              </button>
            </div>
          </div>
        )}

        {currentRoute === 'overview' && (
          <OverviewTab
            status={shell.status}
            isOffline={shell.isOffline}
            isStartingRun={shell.isStartingRun}
            runError={shell.actionError?.message ?? null}
            runErrorAction={shell.actionError?.action ?? null}
            onRunNow={shell.handleRunNow}
            onPauseRun={shell.handlePauseRun}
            onResumeRun={shell.handleResumeRun}
            pausedXRunId={shell.pausedXRunId}
            onRetryConnection={shell.fetchStatus}
            onRetrySourceError={shell.handleRetrySourceError}
            retryingSources={shell.retryingSources}
            onViewProgress={handleViewDiagnostics}
          />
        )}

        {currentRoute === 'channels' && (
          <ChannelsTab
            channels={shell.channels}
            isLoading={shell.isLoadingChannels}
            loadError={shell.channelLoadError}
            onRetryLoad={shell.fetchChannels}
            onResolveChannel={handleResolveChannel}
            onAddChannel={handleAddChannel}
            onToggleChannel={handleToggleChannel}
            onUpdateLanguages={handleUpdateLanguages}
            onDeleteChannel={handleDeleteChannel}
          />
        )}

        {currentRoute === 'linkedin' && (
          <LinkedInTab api={defaultApiClient} />
        )}

        {currentRoute === 'library' && (
          <LibraryView api={defaultApiClient} coreConnected={shell.coreReachable} onCoreReady={shell.fetchStatus} />
        )}

        {currentRoute === 'rejected' && (
          <RejectedView api={defaultApiClient} coreConnected={shell.coreReady} />
        )}

        {currentRoute === 'settings' && (
          <SettingsView api={defaultApiClient} coreConnected={shell.coreReady} onSaved={shell.fetchStatus} />
        )}

        {currentRoute === 'diagnostics' && (
          <DiagnosticsView api={defaultApiClient} runs={latestRuns} onCoreReady={shell.fetchStatus} coreConnected={shell.coreReady} />
        )}
        {currentRoute === 'errors' && (
          <ErrorsView api={defaultApiClient} status={shell.status} />
        )}
      </main>
    </div>
  );
};

// Mount root if in browser DOM
const container = document.getElementById('root');
if (container) {
  const root = createRoot(container);
  root.render(
    <React.StrictMode>
      <ErrorBoundary>
        <FullApp />
      </ErrorBoundary>
    </React.StrictMode>
  );
}
