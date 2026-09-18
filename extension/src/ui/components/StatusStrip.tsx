/**
 * Bottom 40px status strip.
 * Displays connection status, last-refreshed time, and "Open library" action.
 */

import React from 'react';
import { ConnectionState } from '../state';

interface StatusStripProps {
  connectionState: ConnectionState;
  lastRefreshedAt: string | null;
  onOpenLibrary?: () => void;
}

export const StatusStrip: React.FC<StatusStripProps> = ({
  connectionState,
  lastRefreshedAt,
  onOpenLibrary,
}) => {
  const handleOpenLibrary = () => {
    if (onOpenLibrary) {
      onOpenLibrary();
      return;
    }
    if (typeof chrome !== 'undefined' && chrome.tabs?.create) {
      chrome.tabs.create({ url: chrome.runtime.getURL('app.html#/library') });
    } else if (typeof window !== 'undefined') {
      window.location.hash = '#/library';
    }
  };

  const formattedTime = lastRefreshedAt
    ? new Date(lastRefreshedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
    : 'Never';

  return (
    <footer className="ti-status-strip" role="contentinfo">
      <div>
        <span>{connectionState === 'connected' ? 'Core active' : 'Offline'}</span>
        <span style={{ margin: '0 6px', opacity: 0.4 }}>•</span>
        <span>Refreshed: {formattedTime}</span>
      </div>

      <button
        type="button"
        className="strip-btn"
        onClick={handleOpenLibrary}
        aria-label="Open full library"
      >
        Open library →
      </button>
    </footer>
  );
};
