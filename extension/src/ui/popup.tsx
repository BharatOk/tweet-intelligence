/**
 * Popup entry point for Tweet Intelligence (420px x 600px).
 *
 * Navigation and composition only - the controller lives in `shell.ts` and is
 * shared with the full app, so the two entry points cannot disagree about
 * Core's state, the error shape, or the polling guards.
 */

import React, { useState, useEffect, useRef } from 'react';
import { createRoot } from 'react-dom/client';
import { defaultApiClient, ChannelResolveResponse } from '../api';
import { useShellController } from './shell';
import { initTheme } from './theme';
import { ErrorBoundary } from './ErrorBoundary';
import { Header } from './components/Header';
import { StatusStrip } from './components/StatusStrip';
import { OverviewTab } from './components/OverviewTab';
import { ChannelsTab } from './components/ChannelsTab';
import './styles.css';

export const PopupApp: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'overview' | 'channels'>('overview');
  const overviewTabRef = useRef<HTMLButtonElement>(null);
  const channelsTabRef = useRef<HTMLButtonElement>(null);
  const shell = useShellController({ channelPollMs: null });
  useEffect(() => { initTheme(); }, []);
  const { fetchStatus, fetchChannels } = shell;

  const lastSnapshotAgeMs = shell.lastSnapshotTime ? shell.now - shell.lastSnapshotTime : undefined;

  const handleViewProgress = () => {
    if (typeof chrome !== 'undefined' && chrome.tabs?.create) {
      chrome.tabs.create({ url: chrome.runtime.getURL('app.html#/diagnostics') });
    } else if (typeof window !== 'undefined') {
      window.location.hash = '#/diagnostics';
    }
  };

  const handleResolveChannel = async (input: string): Promise<ChannelResolveResponse | null> => {
    const res = await defaultApiClient.resolveChannel(input);
    return res.ok && res.data ? res.data : null;
  };

  const handleAddChannel = async (
    channelId: string,
    metadata?: { name?: string; handle?: string; rss_url?: string }
  ): Promise<boolean> => {
    const res = await defaultApiClient.addChannel({ channel_id: channelId, ...metadata });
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

  const handleDeleteChannel = async (channelId: string) => {
    const response = await defaultApiClient.deleteChannel(channelId);
    if (!response.ok) throw new Error(response.error?.message || 'Could not stop tracking this channel.');
    await fetchChannels();
  };

  return (
    <div className="popup-root">
      <Header connectionState={shell.connectionState} lastSnapshotAgeMs={lastSnapshotAgeMs} />

      <nav
        className="ti-tabs"
        role="tablist"
        aria-label="Main Navigation"
        onKeyDown={(e) => {
          if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
            e.preventDefault();
            const next = activeTab === 'overview' ? 'channels' : 'overview';
            setActiveTab(next);
            (next === 'overview' ? overviewTabRef : channelsTabRef).current?.focus();
          } else if (e.key === 'Home') {
            e.preventDefault();
            setActiveTab('overview');
            overviewTabRef.current?.focus();
          } else if (e.key === 'End') {
            e.preventDefault();
            setActiveTab('channels');
            channelsTabRef.current?.focus();
          }
        }}
      >
        <button
          ref={overviewTabRef}
          type="button"
          role="tab"
          tabIndex={activeTab === 'overview' ? 0 : -1}
          aria-selected={activeTab === 'overview'}
          className={`ti-tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          Overview
        </button>

        <button
          ref={channelsTabRef}
          type="button"
          role="tab"
          tabIndex={activeTab === 'channels' ? 0 : -1}
          aria-selected={activeTab === 'channels'}
          className={`ti-tab-btn ${activeTab === 'channels' ? 'active' : ''}`}
          onClick={() => setActiveTab('channels')}
        >
          Channels {shell.channels.length > 0 ? `(${shell.channels.length})` : ''}
        </button>
      </nav>

      <main className="popup-body" role="tabpanel">
        {activeTab === 'overview' ? (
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
            onRetryConnection={fetchStatus}
            onRetrySourceError={shell.handleRetrySourceError}
            retryingSources={shell.retryingSources}
            onViewProgress={handleViewProgress}
          />
        ) : (
          <ChannelsTab
            channels={shell.channels}
            isLoading={shell.isLoadingChannels}
            loadError={shell.channelLoadError}
            onRetryLoad={fetchChannels}
            onResolveChannel={handleResolveChannel}
            onAddChannel={handleAddChannel}
            onToggleChannel={handleToggleChannel}
            onDeleteChannel={handleDeleteChannel}
          />
        )}
      </main>

      <StatusStrip
        connectionState={shell.connectionState}
        lastRefreshedAt={shell.lastSnapshotTime ? new Date(shell.lastSnapshotTime).toISOString() : null}
      />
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
        <PopupApp />
      </ErrorBoundary>
    </React.StrictMode>
  );
}
