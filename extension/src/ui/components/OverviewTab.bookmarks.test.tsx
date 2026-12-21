// @vitest-environment jsdom
// Wave 92A: Overview surfaces the X Bookmarks count and the
// BOOKMARKS_AUTH_EXPIRED warning banner from /v1/status.
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { it, expect } from 'vitest';
import { OverviewTab } from './OverviewTab';

const noop = () => {};

function baseStatus(extra: Record<string, unknown>) {
  return {
    sources: {
      x: { status: 'idle', items_count: 10, errors: [] },
      youtube: { status: 'idle', items_count: 5, errors: [] },
    },
    counters: { new_saved: 15, need_attention: 0, pending: 0 },
    schedule: { next_due_time: null, time_zone: 'UTC' },
    ...extra,
  };
}

async function renderStatus(status: any) {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const container = document.createElement('div');
  const root = createRoot(container);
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
  return { container, root };
}

it('displays the X Bookmarks count from status', async () => {
  const { container, root } = await renderStatus(baseStatus({ bookmarks_count: 20, bookmarks_status: 'ok', bookmarks_auth_expired: false }));
  try {
    const counter = container.querySelector('[data-testid="bookmarks-counter"]');
    expect(counter).not.toBeNull();
    expect(counter!.textContent).toContain('20');
    expect(counter!.textContent).toContain('X Bookmarks');
    expect(container.querySelector('[data-testid="bookmarks-auth-expired-banner"]')).toBeNull();
  } finally {
    await act(async () => root.unmount());
  }
});

it('shows the BOOKMARKS_AUTH_EXPIRED banner when bookmarks_auth_expired is true', async () => {
  const { container, root } = await renderStatus(baseStatus({ bookmarks_count: 0, bookmarks_status: 'BOOKMARKS_AUTH_EXPIRED', bookmarks_auth_expired: true }));
  try {
    const banner = container.querySelector('[data-testid="bookmarks-auth-expired-banner"]');
    expect(banner).not.toBeNull();
    expect(banner!.textContent).toContain('BOOKMARKS_AUTH_EXPIRED');
    expect(banner!.textContent).toContain('X_AUTH_TOKEN');
    expect(banner!.textContent).toContain('X_CT0');
    expect(banner!.getAttribute('role')).toBe('alert');
  } finally {
    await act(async () => root.unmount());
  }
});

it('shows the BOOKMARKS_AUTH_EXPIRED banner on 401/403 expired status with re-auth guidance', async () => {
  for (const statusCode of ['http_401', 'http_403']) {
    const { container, root } = await renderStatus(
      baseStatus({ bookmarks_count: 24, bookmarks_status: statusCode, bookmarks_auth_expired: true })
    );
    try {
      const banner = container.querySelector('[data-testid="bookmarks-auth-expired-banner"]');
      expect(banner).not.toBeNull();
      expect(banner!.textContent).toContain('BOOKMARKS_AUTH_EXPIRED');
      expect(banner!.textContent).toMatch(/Refresh X_AUTH_TOKEN \/ X_CT0/i);
    } finally {
      await act(async () => root.unmount());
    }
  }
});

it('does NOT trigger BOOKMARKS_AUTH_EXPIRED on HTTP 404 or healthy 200', async () => {
  for (const status of [
    baseStatus({ bookmarks_count: 24, bookmarks_status: 'http_404', bookmarks_auth_expired: false }),
    baseStatus({ bookmarks_count: 24, bookmarks_status: 'ok', bookmarks_auth_expired: false }),
  ]) {
    const { container, root } = await renderStatus(status);
    try {
      expect(container.querySelector('[data-testid="bookmarks-auth-expired-banner"]')).toBeNull();
    } finally {
      await act(async () => root.unmount());
    }
  }
});

it('clears the BOOKMARKS_AUTH_EXPIRED banner cleanly on 200 recovery', async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const container = document.createElement('div');
  const root = createRoot(container);
  try {
    await act(async () => {
      root.render(
        <OverviewTab
          status={baseStatus({ bookmarks_count: 24, bookmarks_status: 'BOOKMARKS_AUTH_EXPIRED', bookmarks_auth_expired: true }) as any}
          isOffline={false}
          onRunNow={noop}
          onPauseRun={noop}
          onResumeRun={noop}
          onRetryConnection={noop}
          onRetrySourceError={noop}
        />
      );
    });
    expect(container.querySelector('[data-testid="bookmarks-auth-expired-banner"]')).not.toBeNull();

    await act(async () => {
      root.render(
        <OverviewTab
          status={baseStatus({ bookmarks_count: 25, bookmarks_status: 'ok', bookmarks_auth_expired: false }) as any}
          isOffline={false}
          onRunNow={noop}
          onPauseRun={noop}
          onResumeRun={noop}
          onRetryConnection={noop}
          onRetrySourceError={noop}
        />
      );
    });
    expect(container.querySelector('[data-testid="bookmarks-auth-expired-banner"]')).toBeNull();
    expect(container.querySelector('[data-testid="bookmarks-counter"]')!.textContent).toContain('25');
  } finally {
    await act(async () => root.unmount());
  }
});
