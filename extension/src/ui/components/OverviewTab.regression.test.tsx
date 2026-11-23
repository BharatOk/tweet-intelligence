// @vitest-environment jsdom
// Regression guard for the from-scratch UI rewrite: the "Last complete" metric
// and the polite live region on the system status sentence were dropped and
// silently survived 718 passing tests. This test makes that impossible again.
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { it, expect, vi } from 'vitest';
import { OverviewTab } from './OverviewTab';

const noop = () => {};

it('renders Last complete metric and polite live status sentence', async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const container = document.createElement('div');
  const root = createRoot(container);
  const status: any = {
    sources: {
      x: { status: 'ok', items_count: 10, last_attempted_at: '2026-11-20T10:00:00Z', last_completed_at: '2026-11-21T10:00:00Z', coverage_until: null, errors: [] },
      youtube: { status: 'ok', items_count: 5, last_attempted_at: null, last_completed_at: null, coverage_until: null, errors: [] },
    },
    schedule: { next_due_time: '2026-11-23T10:00:00Z' },
  };
  try {
    await act(async () => {
      root.render(
        <OverviewTab
          status={status}
          isOffline={false}
          onRunNow={noop}
          onPauseRun={noop}
          onResumeRun={noop}
          onRetryConnection={noop}
          onRetrySourceError={noop}
        />
      );
    });
    expect(container.textContent).toContain('Last complete');
    const live = container.querySelector('[role="status"][aria-live="polite"][aria-atomic="true"]');
    expect(live, 'system status sentence must be a polite live region').not.toBeNull();
  } finally {
    await act(async () => root.unmount());
  }
});
