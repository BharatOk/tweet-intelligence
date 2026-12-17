// @vitest-environment jsdom
// OF-183: the saved Account Mismatch Policy must be a real consumer. Capture is
// always blocked on a mismatch; these tests pin the policy -> notice wiring and
// prove the block/disabled-Run-now invariant is independent of the policy value.
import React, { act } from 'react';
import { createRoot, Root } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { accountMismatchNotice, OverviewTab } from './OverviewTab';

const noop = () => {};
const DETECTED = '@WrongAccount';
const EXPECTED = '@OverTimeBharat';

const status: any = {
  service: 'tweet-intelligence',
  version: 'test',
  timestamp: '2026-11-23T00:00:00Z',
  db: { status: 'connected', path: 'test' },
  accounts: { expected_x_handle: EXPECTED, detected_x_handle: DETECTED, is_matched: false },
  active_run: null,
  sources: {
    x: { status: 'idle', last_attempted_at: null, last_completed_at: null, items_count: 0, coverage_until: null, errors: [] },
    youtube: { status: 'idle', last_attempted_at: null, last_completed_at: null, items_count: 0, coverage_until: null, errors: [] },
  },
  counters: { new_saved: null, need_attention: null, pending: 0 },
  schedule: { next_due_time: null, time_zone: 'America/New_York' },
  storage: { data_folder: 'data', backups: 0 },
};

const stubReadOnlyApi = () => ({
  getDiagnostics: vi.fn(async () => ({ ok: false })),
  getLlmStatus: vi.fn(async () => ({ ok: false })),
  getPulse: vi.fn(async () => ({ ok: false })),
  getDailyStats: vi.fn(async () => ({ ok: false })),
});

function apiReturning(policy: string | undefined, viaLegacy = false): any {
  return {
    ...stubReadOnlyApi(),
    getSettings: vi.fn(async () => ({
      ok: true,
      data: viaLegacy
        ? { x: { background_policy: policy } }
        : { accounts: { background_policy: policy } },
    })),
  };
}

describe('accountMismatchNotice (pure policy -> notice mapping)', () => {
  it('gives each saved policy a distinct notice, all naming detected and expected handles', () => {
    const strict = accountMismatchNotice('strict_match', DETECTED, EXPECTED);
    const warn = accountMismatchNotice('warn_only', DETECTED, EXPECTED);
    const onDemand = accountMismatchNotice('visible_on_demand', DETECTED, EXPECTED);

    expect(new Set([strict.text, warn.text, onDemand.text]).size).toBe(3);
    for (const notice of [strict, warn, onDemand]) {
      expect(notice.text).toContain(DETECTED);
      expect(notice.text).toContain(EXPECTED);
      expect(notice.text).toMatch(/blocked/i);
    }
    expect(warn.className).toContain('dash-alert-warn');
    expect(strict.className).toContain('dash-alert-error');
    expect(onDemand.className).toContain('dash-alert-error');
    expect(warn.text).toContain('legacy warn-only policy');
  });

  it('falls back to the strict error notice for missing or unknown policy values', () => {
    const expected = accountMismatchNotice('strict_match', DETECTED, EXPECTED);
    for (const policy of [undefined, null, '', 'something-else']) {
      expect(accountMismatchNotice(policy, DETECTED, EXPECTED)).toEqual(expected);
    }
  });
});

describe('OverviewTab reads the saved policy into the mismatch banner', () => {
  let root: Root | undefined;
  let container: HTMLDivElement | undefined;

  afterEach(() => {
    if (root) act(() => root?.unmount());
    root = undefined;
    container?.remove();
    container = undefined;
  });

  async function render(api: any) {
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    await act(async () => root?.render(
      <OverviewTab
        status={status}
        isOffline={false}
        api={api}
        onRunNow={noop}
        onPauseRun={noop}
        onResumeRun={noop}
        onRetryConnection={noop}
        onRetrySourceError={noop}
      />
    ));
    // Flush resolved getSettings() microtask so policy state commits deterministically under load.
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    return container.querySelector('[role="alert"].dash-alert') as HTMLElement;
  }

  it('shows the amber legacy-warning notice for warn_only and keeps Run now disabled', async () => {
    const banner = await render(apiReturning('warn_only'));
    expect(banner.className).toContain('dash-alert-warn');
    expect(banner.textContent).toContain('legacy warn-only policy');
    expect(banner.textContent).toMatch(/blocked/i);
    const runNow = [...container!.querySelectorAll('button')].find(b => b.textContent?.includes('Run now')) as HTMLButtonElement;
    expect(runNow.disabled).toBe(true);
  });

  it('shows the on-demand wording for visible_on_demand', async () => {
    const banner = await render(apiReturning('visible_on_demand'));
    expect(banner.className).toContain('dash-alert-error');
    expect(banner.textContent).toContain('Open X to review the active account');
    expect(banner.textContent).toMatch(/blocked/i);
  });

  it('shows the strict notice for strict_match', async () => {
    const banner = await render(apiReturning('strict_match'));
    expect(banner.className).toContain('dash-alert-error');
    expect(banner.textContent).toContain('Ingestion is blocked until the account is switched in Settings.');
  });

  it('reads the legacy x.background_policy mirror when accounts is absent', async () => {
    const banner = await render(apiReturning('warn_only', true));
    expect(banner.className).toContain('dash-alert-warn');
    expect(banner.textContent).toContain('legacy warn-only policy');
  });

  it('keeps the strict error notice when settings cannot be read', async () => {
    const api = {
      ...stubReadOnlyApi(),
      getSettings: vi.fn(async () => ({ ok: false, error: { message: 'Core unavailable' } })),
    } as any;
    const banner = await render(api);
    expect(banner.className).toContain('dash-alert-error');
    expect(banner.textContent).toContain('Ingestion is blocked until the account is switched in Settings.');
  });

  it('surfaces WATCHLIST_SYNC_DEGRADED banner when ti_watchlist_sync_status is degraded', async () => {
    const prevChrome = (globalThis as any).chrome;
    (globalThis as any).chrome = {
      storage: {
        local: {
          get: vi.fn(async () => ({
            ti_watchlist_sync_status: {
              ok: false,
              aborted: true,
              reason: 'settings_unavailable',
              diagnosticCode: 'WATCHLIST_SYNC_DEGRADED',
              timestamp: new Date().toISOString(),
            },
          })),
        },
        onChanged: { addListener: vi.fn(), removeListener: vi.fn() },
      },
    };
    try {
      await render(apiReturning('strict_match'));
      const degraded = container!.querySelector('[data-testid="watchlist-sync-degraded-banner"]') as HTMLElement;
      expect(degraded).not.toBeNull();
      expect(degraded.textContent).toContain('WATCHLIST_SYNC_DEGRADED');
      expect(degraded.textContent).toContain('settings_unavailable');
    } finally {
      (globalThis as any).chrome = prevChrome;
    }
  });
});
