import { retrySource } from './retry-source';
import { readAllChannels } from './channel-list';
import { defaultOutbox } from '../outbox';
/**
 * Full-screen tab app entry point for Tweet Intelligence (app.html).
 * Features responsive navigation (sidebar / icon rail / top nav),
 * routes (#/brief, #/overview, #/channels, #/library, #/settings, #/diagnostics),
 * and is wrapped in ErrorBoundary.
 */

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { createRoot } from 'react-dom/client';
import {
  LayoutDashboard,
  Tv,
  BookOpen,
  Settings as SettingsIcon,
  Activity,
  ExternalLink,
  EyeOff,
  Newspaper,
} from 'lucide-react';
import { defaultApiClient, SystemStatusData, ChannelItem, ChannelResolveResponse } from '../api';
import { computeConnectionState, ConnectionState } from './state';
import { ErrorBoundary } from './ErrorBoundary';
import { BriefView } from './components/BriefView';
import { OverviewTab } from './components/OverviewTab';
import { ChannelsTab } from './components/ChannelsTab';
import { LibraryView } from './components/LibraryView';
import { RejectedView } from './components/RejectedView';
import { SettingsView } from './components/SettingsView';
import { DiagnosticsView } from './components/DiagnosticsView';
import './styles.css';

const LATEST_MANUAL_RUNS_STORAGE_KEY = 'latest_manual_source_runs';

type AppRoute = 'brief' | 'overview' | 'channels' | 'library' | 'rejected' | 'settings' | 'diagnostics';

export const FullApp: React.FC = () => {
  const [currentRoute, setCurrentRoute] = useState<AppRoute>('brief');
  const [status, setStatus] = useState<SystemStatusData | null>(null);
  const [isOffline, setIsOffline] = useState(false);
  const [lastSnapshotTime, setLastSnapshotTime] = useState<number | null>(null);
  const [now, setNow] = useState<number>(Date.now());
  const [channels, setChannels] = useState<ChannelItem[]>([]);
  const [isLoadingChannels, setIsLoadingChannels] = useState(true);
  const [channelLoadError, setChannelLoadError] = useState<string | null>(null);
  const statusRequest = useRef(0);
  const channelRequest = useRef(0);
  const statusReading = useRef(false);
  const channelsReading = useRef(false);
  useEffect(() => () => { statusRequest.current++; channelRequest.current++; }, []);
  const deliveryRetryError = useRef(false);
  const retryingSourcesRef = useRef(new Set<string>());
  const [retryingSources, setRetryingSources] = useState<string[]>([]);
  const acknowledgedControl = useRef<{runId: string; status: "running" | "paused"} | null>(null);
  const [latestRuns, setLatestRuns] = useState<Record<string, { run_id: string; status?: string }>>({});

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

  // Parse hash route
  useEffect(() => {
    const handleHashChange = () => {
      const hash = window.location.hash.replace(/^#\/?/, '').toLowerCase();
      if (['brief', 'overview', 'channels', 'library', 'rejected', 'settings', 'diagnostics'].includes(hash)) {
        setCurrentRoute(hash as AppRoute);
      } else {
        // The app opens on the paper, not on the run dashboard: the brief is the
        // product, and it is what replaces the morning scroll.
        setCurrentRoute('brief');
      }
    };

    handleHashChange();
    window.addEventListener('hashchange', handleHashChange);
    return () => window.removeEventListener('hashchange', handleHashChange);
  }, []);

  const navigateTo = (route: AppRoute) => {
    window.location.hash = `#/${route}`;
    setCurrentRoute(route);
    if (route === 'overview') void fetchStatus();
  };

  const fetchStatus = useCallback(async () => {
    const request = ++statusRequest.current;
    statusReading.current = true;
    try {
      const res = await defaultApiClient.getStatus();
      if (request !== statusRequest.current) return;
      if (res.ok && res.data) {
        const acknowledged = acknowledgedControl.current;
        // Busy snapshots retain old counts; they must not undo a newer control ACK.
        if (res.data.storage_busy && acknowledged && res.data.active_run?.run_id === acknowledged.runId) {
          setStatus({...res.data, active_run: {...res.data.active_run, status: acknowledged.status}});
        } else {
          acknowledgedControl.current = null;
          setStatus(res.data);
        }
        const xErrors = res.data.sources?.x?.errors;
        if (deliveryRetryError.current && Array.isArray(xErrors) && !xErrors.some(e => ['DB_COMMIT_FAILED', 'X_BATCH_QUEUED'].includes(e.code)) && await defaultOutbox.count().catch(() => null) === 0 && request === statusRequest.current) {
          deliveryRetryError.current = false;
          setRunError(null);
        }
        if (request === statusRequest.current) {
          setIsOffline(false);
          setLastSnapshotTime(Date.now());
        }
      } else {
        setIsOffline(true);
      }
    } catch {
      if (request === statusRequest.current) setIsOffline(true);
    } finally {
      if (request === statusRequest.current) statusReading.current = false;
    }
  }, []);

  const fetchChannels = useCallback(async () => {
    const request = ++channelRequest.current;
    channelsReading.current = true;
    setIsLoadingChannels(true);
    try {
      const list = await readAllChannels(defaultApiClient);
      if (request !== channelRequest.current) return;
      setChannels(list);
      setChannelLoadError(null);
    } catch (error: any) {
      if (request === channelRequest.current) setChannelLoadError(error?.message || 'Could not load tracked channels.');
    } finally {
      if (request === channelRequest.current) {
        channelsReading.current = false;
        setIsLoadingChannels(false);
      }
    }
  }, []);

  useEffect(() => {
    fetchStatus();
    fetchChannels();

    const refreshOnReturn = () => { if (!document.hidden) void fetchStatus(); };
    document.addEventListener('visibilitychange', refreshOnReturn);
    window.addEventListener('focus', refreshOnReturn);

    const interval = setInterval(() => { if (!statusReading.current) void fetchStatus(); }, 5000);
    const clock = setInterval(() => setNow(Date.now()), 1000);

    return () => {
      document.removeEventListener('visibilitychange', refreshOnReturn);
      window.removeEventListener('focus', refreshOnReturn);
      clearInterval(interval);
      clearInterval(clock);
    };
  }, [fetchStatus, fetchChannels]);

  useEffect(() => {
    if (currentRoute !== 'channels') return;

    fetchChannels();
    const interval = setInterval(() => { if (!channelsReading.current) void fetchChannels(); }, 5000);
    return () => clearInterval(interval);
  }, [currentRoute, fetchChannels]);

  const connectionState: ConnectionState = computeConnectionState(
    isOffline,
    lastSnapshotTime,
    now
  );

  // Overview Actions
  const [isStartingRun, setIsStartingRun] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);

  const handleRunNow = async () => {
    setIsStartingRun(true);
    deliveryRetryError.current = false;
    setRunError(null);
    try {
      if (typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
        const response = await new Promise<any>((resolve) => {
          chrome.runtime.sendMessage({ type: 'RUN_NOW', payload: { source: 'all' } }, (result: any) => {
            const runtimeError = chrome.runtime.lastError;
            resolve(runtimeError
              ? { ok: false, error: { message: runtimeError.message || 'The extension worker did not respond.' } }
              : result);
          });
        });
        if (!response?.ok) {
          setRunError(response?.error?.message || 'The extension worker did not confirm that both source runs started.');
        }
      } else {
        setRunError('The extension worker is unavailable. Reload the extension in Brave and try again.');
      }
      await fetchStatus();
    } catch (error: any) {
      setRunError(error?.message || 'Could not start X and YouTube collection.');
    } finally {
      setIsStartingRun(false);
    }
  };

  const handleRunControl = async (type: 'PAUSE_RUN' | 'RESUME_RUN') => {
    const runId = status?.active_run?.run_id;
    if (!runId) return;
    deliveryRetryError.current = false;
    setRunError(null);
    try {
      if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) {
        throw new Error('The extension worker is unavailable. Reload the extension and try again.');
      }
      const response = await chrome.runtime.sendMessage({ type, payload: { run_id: runId } });
      if (!response?.ok) throw new Error(response?.error?.message || 'The collector did not acknowledge this action.');
      if (response.data?.run_id === runId && ['running', 'paused'].includes(response.data.status)) {
        acknowledgedControl.current = {runId, status: response.data.status};
        setStatus(previous => previous?.active_run?.run_id === runId
          ? {...previous, active_run: {...previous.active_run, status: response.data.status}} : previous);
      }
      await fetchStatus();
    } catch (error: any) {
      setRunError(error?.message || 'Could not change the run state.');
    }
  };
  const handlePauseRun = () => handleRunControl('PAUSE_RUN');
  const handleResumeRun = () => handleRunControl('RESUME_RUN');

  const handleRetrySourceError = async (source: string, itemUrl?: string, errorCode?: string) => {
    if (retryingSourcesRef.current.has(source)) return;
    retryingSourcesRef.current.add(source);
    setRetryingSources([...retryingSourcesRef.current]);
    deliveryRetryError.current = false;
    setRunError(null);
    try {
      const response = await retrySource(defaultApiClient, source, itemUrl, errorCode);
      if (response.ok && response.data?.errors?.length) throw new Error(response.data.errors.join('; '));
      if (!response.ok) throw new Error(response.error?.message || 'Could not retry this source.');
      await fetchStatus();
    } catch (error: any) {
      deliveryRetryError.current = ['DB_COMMIT_FAILED', 'X_BATCH_QUEUED'].includes(errorCode || '');
      setRunError(error?.message || 'Could not retry this source.');
    } finally {
      retryingSourcesRef.current.delete(source);
      setRetryingSources([...retryingSourcesRef.current]);
    }
  };

  // Channels Actions
  const handleResolveChannel = async (input: string): Promise<ChannelResolveResponse | null> => {
    const res = await defaultApiClient.resolveChannel(input);
    if (res.ok && res.data) return res.data;
    return null;
  };

  const handleAddChannel = async (
    channelId: string,
    metadata?: { name?: string; handle?: string; rss_url?: string }
  ): Promise<boolean> => {
    const res = await defaultApiClient.addChannel({
      channel_id: channelId,
      ...metadata,
    });
    if (res.ok) {
      await fetchChannels();
      return true;
    }
    throw new Error(res.error?.message || 'Could not add this channel.');
  };

  const handleToggleChannel = async (channelId: string, enabled: boolean) => {
    const response = await defaultApiClient.updateChannel(channelId, { enabled });
    if (!response.ok) throw new Error(response.error?.message || 'Could not change channel tracking.');
    await fetchChannels();
  };

  const handleUpdateLanguages=async(channelId:string,languages:string[])=>{
    const response=await defaultApiClient.updateChannel(channelId,{preferred_languages:languages});
    if(!response.ok) throw new Error(response.error?.message || 'Could not save languages.');
    await fetchChannels();return true;
  };

  const handleDeleteChannel = async (channelId: string) => {
    const response = await defaultApiClient.deleteChannel(channelId);
    if (!response.ok) throw new Error(response.error?.message || 'Could not stop tracking this channel.');
    await fetchChannels();
  };

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className="app-sidebar" role="navigation" aria-label="Main Navigation">
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', padding: '12px 10px', marginBottom: '8px' }}>
          <div className="ti-badge">TI</div>
          <span style={{ fontSize: '15px', fontWeight: 700, letterSpacing: '0.3px', color: 'var(--text-primary)' }}>
            Tweet Intelligence
          </span>
        </div>

        {/* Connection status indicator */}
        <div style={{ padding: '0 10px 14px 10px' }}>
          <div className="connection-pill" role="status" aria-live="polite" aria-atomic="true" style={{ width: '100%', justifyContent: 'center' }}>
            <span className={`connection-dot ${connectionState}`} />
            <span>{connectionState === 'connected' ? 'Core Connected' : connectionState === 'stale' ? 'Core Stale' : 'Core Offline'}</span>
          </div>
        </div>

        {/* Nav Items */}
        <button
          type="button"
          className={`app-nav-item ${currentRoute === 'brief' ? 'active' : ''}`}
          aria-label="Brief" title="Brief"
          onClick={() => navigateTo('brief')}
          style={{ background: 'transparent', border: 'none', width: '100%', cursor: 'pointer', textAlign: 'left' }}
        >
          <Newspaper size={18} />
          <span>Brief</span>
        </button>

        <button
          type="button"
          className={`app-nav-item ${currentRoute === 'overview' ? 'active' : ''}`}
          aria-label="Overview" title="Overview"
          onClick={() => navigateTo('overview')}
          style={{ background: 'transparent', border: 'none', width: '100%', cursor: 'pointer', textAlign: 'left' }}
        >
          <LayoutDashboard size={18} />
          <span>Overview</span>
        </button>

        <button
          type="button"
          className={`app-nav-item ${currentRoute === 'channels' ? 'active' : ''}`}
          aria-label="Channels" title="Channels"
          onClick={() => navigateTo('channels')}
          style={{ background: 'transparent', border: 'none', width: '100%', cursor: 'pointer', textAlign: 'left' }}
        >
          <Tv size={18} />
          <span>Channels</span>
        </button>

        <button
          type="button"
          className={`app-nav-item ${currentRoute === 'library' ? 'active' : ''}`}
          aria-label="Library" title="Library"
          onClick={() => navigateTo('library')}
          style={{ background: 'transparent', border: 'none', width: '100%', cursor: 'pointer', textAlign: 'left' }}
        >
          <BookOpen size={18} />
          <span>Library</span>
        </button>

        <button
          type="button"
          className={`app-nav-item ${currentRoute === 'rejected' ? 'active' : ''}`}
          aria-label="Rejected" title="Rejected"
          onClick={() => navigateTo('rejected')}
          style={{ background: 'transparent', border: 'none', width: '100%', cursor: 'pointer', textAlign: 'left' }}
        >
          <EyeOff size={18} />
          <span>Rejected</span>
        </button>

        <button
          type="button"
          className={`app-nav-item ${currentRoute === 'settings' ? 'active' : ''}`}
          aria-label="Settings" title="Settings"
          onClick={() => navigateTo('settings')}
          style={{ background: 'transparent', border: 'none', width: '100%', cursor: 'pointer', textAlign: 'left' }}
        >
          <SettingsIcon size={18} />
          <span>Settings</span>
        </button>

        <button
          type="button"
          className={`app-nav-item ${currentRoute === 'diagnostics' ? 'active' : ''}`}
          aria-label="Diagnostics" title="Diagnostics"
          onClick={() => navigateTo('diagnostics')}
          style={{ background: 'transparent', border: 'none', width: '100%', cursor: 'pointer', textAlign: 'left' }}
        >
          <Activity size={18} />
          <span>Diagnostics</span>
        </button>
      </aside>

      {/* Main Content Area */}
      <main className="app-main" role="main">
        {currentRoute === 'brief' && (
          <BriefView api={defaultApiClient} coreConnected={connectionState === 'connected'} />
        )}

        {currentRoute === 'overview' && (
          <OverviewTab
            status={status}
            isOffline={isOffline}
            isStartingRun={isStartingRun}
            runError={runError}
            onRunNow={handleRunNow}
            onPauseRun={handlePauseRun}
            onResumeRun={handleResumeRun}
            onRetryConnection={fetchStatus}
            onRetrySourceError={handleRetrySourceError}
            retryingSources={retryingSources}
            onViewProgress={() => navigateTo('diagnostics')}
          />
        )}

        {currentRoute === 'channels' && (
          <ChannelsTab
            channels={channels}
            isLoading={isLoadingChannels}
            loadError={channelLoadError}
            onRetryLoad={fetchChannels}
            onResolveChannel={handleResolveChannel}
            onAddChannel={handleAddChannel}
            onToggleChannel={handleToggleChannel}
            onUpdateLanguages={handleUpdateLanguages}
            onDeleteChannel={handleDeleteChannel}
          />
        )}

        {currentRoute === 'library' && (
          <LibraryView api={defaultApiClient} coreConnected={connectionState !== 'offline'} onCoreReady={fetchStatus} />
        )}

        {currentRoute === 'rejected' && (
          <RejectedView api={defaultApiClient} coreConnected={connectionState === 'connected'} />
        )}

        {currentRoute === 'settings' && (
          <SettingsView api={defaultApiClient} coreConnected={connectionState === 'connected'} onSaved={fetchStatus} />
        )}

        {currentRoute === 'diagnostics' && (
          <DiagnosticsView api={defaultApiClient} runs={latestRuns} onCoreReady={fetchStatus} coreConnected={connectionState === 'connected'} />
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
