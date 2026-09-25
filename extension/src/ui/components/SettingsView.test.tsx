// @vitest-environment jsdom
import React from 'react';
import { act } from 'react';
import { createRoot, Root } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { SettingsView } from './SettingsView';

describe('SettingsView background policy', () => {
  let root: Root | undefined;
  let container: HTMLDivElement | undefined;

  afterEach(() => {
    if (root) act(() => root?.unmount());
    root = undefined;
    container?.remove();
    container = undefined;
  });

  it('loads and saves visible_on_demand without changing the persisted policy', async () => {
    const settings = {
      schedule: { automatic_enabled: true, local_hour: 7, local_minute: 0, timezone: 'America/New_York' },
      x: { expected_account: '@OverTimeBharat', background_policy: 'visible_on_demand', max_posts_per_run: 200 },
      accounts: { expected_x_handle: '@OverTimeBharat', background_policy: 'visible_on_demand', max_posts_per_run: 200 },
      youtube: { default_languages: ['en'], include_shorts: true, include_live: true, max_videos_per_channel: 50 },
      channels: { auto_discovery_days: 7, preferred_languages: ['en'], include_shorts: true, include_live: true, max_videos_per_channel: 50 },
      storage: { data_dir: 'data', max_backups: 7 },
      max_posts_per_run: 200,
      max_videos_per_channel: 50,
    };
    const putSettings = vi.fn(async (payload: any) => ({ ok: true, data: { ...settings, ...payload } }));
    const api = {
      getSettings: vi.fn(async () => ({ ok: true, data: settings })),
      putSettings,
    } as any;

    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    await act(async () => root?.render(<SettingsView api={api} />));

    const policySelect = container.querySelector('select');
    expect(policySelect?.value).toBe('visible_on_demand');
    expect(policySelect?.selectedOptions[0]?.textContent).toBe('Visible on demand');

    await act(async () => {
      container?.querySelector<HTMLButtonElement>('button[type="submit"]')?.dispatchEvent(
        new MouseEvent('click', { bubbles: true }),
      );
    });

    expect(putSettings).toHaveBeenCalledOnce();
    expect(putSettings.mock.calls[0][0].accounts.background_policy).toBe('visible_on_demand');
  });
});
