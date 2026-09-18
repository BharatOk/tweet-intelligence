/**
 * React Error Boundary for Tweet Intelligence UI.
 * Catches unhandled rendering exceptions, renders "Interface error. Open diagnostics",
 * generates a downloadable error report, and persists an emergency report in chrome.storage.local.
 */

import React, { Component, ErrorInfo, ReactNode } from 'react';

interface Props {
  children: ReactNode;
  fallbackTitle?: string;
  onOpenDiagnostics?: () => void;
}

interface State {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = {
      hasError: false,
      error: null,
      errorInfo: null,
    };
  }

  static getDerivedStateFromError(error: Error): Partial<State> {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    this.setState({ errorInfo });

    const emergencyPayload = {
      message: error.message || 'Unknown React UI exception',
      stack: error.stack,
      componentStack: errorInfo.componentStack,
      source: 'ui',
      timestamp: new Date().toISOString(),
      userAgent: typeof navigator !== 'undefined' ? navigator.userAgent : 'unknown',
    };

    // Store in chrome.storage.local independently
    if (typeof chrome !== 'undefined' && chrome.storage?.local) {
      chrome.storage.local
        .set({ emergency_error: emergencyPayload })
        .catch(() => {});
    }
  }

  downloadErrorReport = () => {
    const { error, errorInfo } = this.state;
    const report = {
      title: 'Tweet Intelligence Interface Crash Report',
      timestamp: new Date().toISOString(),
      error: {
        name: error?.name,
        message: error?.message,
        stack: error?.stack,
      },
      componentStack: errorInfo?.componentStack,
      url: typeof window !== 'undefined' ? window.location.href : '',
      userAgent: typeof navigator !== 'undefined' ? navigator.userAgent : '',
    };

    const blob = new Blob([JSON.stringify(report, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `tweet-intelligence-error-${Date.now()}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  handleOpenDiagnostics = () => {
    if (this.props.onOpenDiagnostics) {
      this.props.onOpenDiagnostics();
      return;
    }

    if (typeof chrome !== 'undefined' && chrome.tabs?.create) {
      const appUrl = chrome.runtime.getURL('app.html#/diagnostics');
      chrome.tabs.create({ url: appUrl });
    } else if (typeof window !== 'undefined') {
      window.location.hash = '#/diagnostics';
      window.location.reload();
    }
  };

  render() {
    if (this.state.hasError) {
      return (
        <div className="error-fallback-container" role="alert" aria-live="assertive">
          <div className="error-fallback-box">
            <h2 style={{ fontSize: '16px', fontWeight: 600, color: '#F87171' }}>
              Interface error. Open diagnostics
            </h2>
            <p style={{ fontSize: '13px', color: '#D1D5DB' }}>
              A UI rendering error occurred. The background service is still secure.
            </p>
            {this.state.error?.message && (
              <div
                style={{
                  backgroundColor: '#0B0F19',
                  padding: '8px 10px',
                  borderRadius: '4px',
                  fontFamily: 'Cascadia Mono, Consolas, monospace',
                  fontSize: '11px',
                  color: '#EF4444',
                  textAlign: 'left',
                  overflowX: 'auto',
                  maxHeight: '120px',
                }}
              >
                {this.state.error.message}
              </div>
            )}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '8px' }}>
              <button
                type="button"
                className="btn btn-primary"
                onClick={this.handleOpenDiagnostics}
              >
                Open diagnostics
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={this.downloadErrorReport}
              >
                Download error report
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                style={{ opacity: 0.8 }}
                onClick={() => window.location.reload()}
              >
                Reload interface
              </button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
