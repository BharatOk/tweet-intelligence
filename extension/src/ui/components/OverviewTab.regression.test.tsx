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

it('wave46: prefers injected api prop for pulse/checkpoints/search/serve_url and skips hidden outbox polls', async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  vi.useFakeTimers();
  const container = document.createElement('div');
  const root = createRoot(container);
  const customApi: any = {
    baseUrl: 'http://127.0.0.1:4099/',
    getSettings: vi.fn(async () => ({ ok: true, data: {} })),
    getDiagnostics: vi.fn(async () => ({ ok: true, data: { active_runs: [], latest_runs: [] } })),
    getLlmStatus: vi.fn(async () => ({ ok: true, data: { enabled: true, configured: true, queue: {} } })),
    getPulse: vi.fn(async () => ({
      ok: true,
      data: {
        days: 7,
        experts: [],
        articles: [],
        visuals: [{ tweet_id: '123', ref: 'T-123', handle: '@alice', summary: 'Chart', serve_url: '/v1/media/123.png' }],
        videos: [],
      },
    })),
    getXCheckpoints: vi.fn(async () => ({ ok: true, data: { checkpoints: [], total: 0 } })),
    search: vi.fn(async () => ({ ok: true, data: { items: [], total: 0 } })),
  };
  const hiddenDesc = Object.getOwnPropertyDescriptor(document, 'hidden');
  Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
  try {
    await act(async () => {
      root.render(
        <OverviewTab
          status={null}
          isOffline={false}
          api={customApi}
          onRunNow={noop}
          onPauseRun={noop}
          onResumeRun={noop}
          onRetryConnection={noop}
          onRetrySourceError={noop}
        />
      );
    });
    expect(customApi.getPulse).toHaveBeenCalledWith(7, 10);
    expect(customApi.getXCheckpoints).toHaveBeenCalledWith(500);
    expect(customApi.search).toHaveBeenCalledTimes(1);
    const img = container.querySelector<HTMLImageElement>('img[src="http://127.0.0.1:4099/v1/media/123.png"]');
    expect(img).not.toBeNull();

    const diagCalls = customApi.getDiagnostics.mock.calls.length;
    const ckptCalls = customApi.getXCheckpoints.mock.calls.length;
    await act(async () => { await vi.advanceTimersByTimeAsync(65000); });
    expect(customApi.getDiagnostics).toHaveBeenCalledTimes(diagCalls);
    expect(customApi.getXCheckpoints).toHaveBeenCalledTimes(ckptCalls);
  } finally {
    if (hiddenDesc) Object.defineProperty(document, 'hidden', hiddenDesc);
    else delete (document as any).hidden;
    await act(async () => root.unmount());
    vi.useRealTimers();
  }
});

it('wave58: surfaces media.failed pill, split pending counts, and errors/LLM attention breakdown', async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const container = document.createElement('div');
  const root = createRoot(container);
  const status: any = {
    sources: {
      x: { status: 'idle', items_count: 10, errors: [] },
      youtube: { status: 'idle', items_count: 5, errors: [] },
    },
    counters: { new_saved: 15, need_attention: 7, errors_need_attention: 2, llm_needs_attention: 5, pending: 0 },
    schedule: { next_due_time: null, time_zone: 'UTC' },
    media: { total: 50, downloaded: 40, processed: 30, pending_download: 10, pending_vision: 6, failed: 4 },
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
    expect(container.textContent).toContain('2 errors · 5 LLM');
    expect(container.textContent).toContain('4 failed');
    expect(container.textContent).toContain('10 pending download');
    expect(container.textContent).toContain('6 pending vision');
  } finally {
    await act(async () => root.unmount());
  }
});
