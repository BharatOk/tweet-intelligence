/**
 * Top 52px Header for Tweet Intelligence popup and app view.
 * Features TI badge logo, title, connection status pill, and settings gear.
 */

import React from 'react';
import { Settings } from 'lucide-react';
import { ConnectionState } from '../state';
import { ThemeToggle } from './ThemeToggle';

interface HeaderProps {
  connectionState: ConnectionState;
  lastSnapshotAgeMs?: number;
  onOpenSettings?: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  connectionState,
  lastSnapshotAgeMs,
  onOpenSettings,
}) => {
  const getPillLabel = () => {
    switch (connectionState) {
      case 'connected':
        return 'Connected';
      case 'stale':
        return 'Stale (>15s)';
      case 'offline':
      default:
        return 'Offline';
    }
  };

  const handleSettingsClick = () => {
    if (onOpenSettings) {
      onOpenSettings();
      return;
    }
    if (typeof chrome !== 'undefined' && chrome.tabs?.create) {
      chrome.tabs.create({ url: chrome.runtime.getURL('app.html#/settings') });
    } else if (typeof window !== 'undefined') {
      window.location.hash = '#/settings';
    }
  };

  return (
    <header className="ti-header" role="banner">
      <div className="ti-header-left">
        <div className="ti-badge" aria-label="Tweet Intelligence Logo">
          TI
        </div>
        <h1 className="ti-title">Tweet Intelligence</h1>
      </div>

      <div className="ti-header-right">
        <ThemeToggle compact />
        <div
          className="connection-pill"
          role="status"
          aria-live="polite"
          title={
            lastSnapshotAgeMs !== undefined
              ? `Status refreshed ${Math.round(lastSnapshotAgeMs / 1000)}s ago`
              : 'Connection to local core'
          }
        >
          <span className={`connection-dot ${connectionState}`} />
          <span>{getPillLabel()}</span>
        </div>

        <button
          type="button"
          className="icon-btn"
          aria-label="Settings"
          title="Open Settings"
          onClick={handleSettingsClick}
        >
          <Settings size={18} strokeWidth={1.75} />
        </button>
      </div>
    </header>
  );
};
