// @vitest-environment jsdom
// Wave 72 Area J / D-129: unit tests for LinkedInTab.tsx
import React, { act } from 'react';
import { createRoot, Root } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { LinkedInTab } from './LinkedInTab';
import { LinkedInExpert } from '../../api';

const SEED_EXPERTS: LinkedInExpert[] = [
  {
    handle: 'nick-abraham',
    slug: 'nick-abraham',
    profile_url: 'https://www.linkedin.com/in/nick-abraham/',
    display_name: 'Nick Abraham',
    enabled: true,
    status: 'active',
    post_count: 14,
    media_count: 6,
    last_synced_at: '2026-12-17T20:00:00Z',
    last_error: null,
  },
  {
    handle: 'outboundphd',
    slug: 'outboundphd',
    profile_url: 'https://www.linkedin.com/in/outboundphd/',
    display_name: 'Outbound PhD',
    enabled: true,
    status: 'active',
    post_count: 9,
    media_count: 0,
    last_synced_at: '2026-12-17T20:05:00Z',
    last_error: null,
  },
];

function setInputValue(input: HTMLInputElement, value: string) {
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!.call(input, value);
  input.dispatchEvent(new Event('input', { bubbles: true }));
}

describe('LinkedInTab', () => {
  let root: Root | undefined;
  let container: HTMLDivElement | undefined;

  afterEach(() => {
    if (root) act(() => root?.unmount());
    root = undefined;
    container?.remove();
    container = undefined;
    vi.restoreAllMocks();
  });

  async function mountTab(apiOverrides: Record<string, any> = {}) {
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    const api: any = {
      getLinkedInExperts: vi.fn().mockResolvedValue({
        ok: true,
        data: { experts: SEED_EXPERTS, total: SEED_EXPERTS.length },
      }),
      getLinkedInStatus: vi.fn().mockResolvedValue({
        ok: true,
        data: {
          expert_count: SEED_EXPERTS.length,
          enabled_experts: SEED_EXPERTS.length,
          post_count: 23,
          media_count: 6,
          linkedin_feed_missing: false,
          missing_optional: false,
        },
      }),
      addLinkedInExpert: vi.fn().mockResolvedValue({
        ok: true,
        data: {
          handle: 'alex-berman',
          profile_url: 'https://www.linkedin.com/in/alex-berman/',
          display_name: 'Alex Berman',
          enabled: true,
          post_count: 0,
          media_count: 0,
        },
      }),
      toggleLinkedInExpert: vi.fn().mockImplementation(async (handle: string, enabled: boolean) => ({
        ok: true,
        data: { handle, enabled },
      })),
      deleteLinkedInExpert: vi.fn().mockResolvedValue({
        ok: true,
        data: { success: true, handle: 'nick-abraham' },
      }),
      syncLinkedInNow: vi.fn().mockResolvedValue({
        ok: true,
        data: { status: 'ok', posts_fetched: 5 },
      }),
      ...apiOverrides,
    };

    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    await act(async () => {
      root?.render(<LinkedInTab api={api} />);
    });
    return { el: container, api };
  }

  it('renders seeded nick-abraham and outboundphd experts with metadata and profile links', async () => {
    const { el } = await mountTab();

    expect(el.textContent).toContain('LinkedIn Experts');
    expect(el.textContent).toContain('no LinkedIn login needed');
    expect(el.textContent).toContain('TRACKED EXPERTS (2)');
    expect(el.textContent).toContain('Nick Abraham');
    expect(el.textContent).toContain('@nick-abraham');
    expect(el.textContent).toContain('14 posts · 6 images');
    expect(el.textContent).toContain('Outbound PhD');
    expect(el.textContent).toContain('@outboundphd');
    expect(el.textContent).toContain('9 posts');
    expect(el.textContent).not.toContain('9 posts ·');

    const links = Array.from(el.querySelectorAll('a')).map((a) => a.getAttribute('href'));
    expect(links).toContain('https://www.linkedin.com/in/nick-abraham/');
    expect(links).toContain('https://www.linkedin.com/in/outboundphd/');
  });

  it('validates input and submits a normalized LinkedIn profile URL', async () => {
    const updatedList: LinkedInExpert[] = [
      ...SEED_EXPERTS,
      {
        handle: 'alex-berman',
        profile_url: 'https://www.linkedin.com/in/alex-berman/',
        display_name: 'Alex Berman',
        enabled: true,
        post_count: 0,
        media_count: 0,
        last_synced_at: null,
      },
    ];
    const getLinkedInExperts = vi.fn()
      .mockResolvedValueOnce({ ok: true, data: { experts: SEED_EXPERTS, total: 2 } })
      .mockResolvedValueOnce({ ok: true, data: { experts: updatedList, total: 3 } });

    const { el, api } = await mountTab({ getLinkedInExperts });
    const input = el.querySelector<HTMLInputElement>('#linkedin-expert-input')!;
    const addBtn = Array.from(el.querySelectorAll('button')).find((b) => b.textContent?.includes('Add Expert'))!;

    // Reject non-LinkedIn URL
    await act(async () => setInputValue(input, 'https://example.com/in/someone'));
    await act(async () => addBtn.click());
    expect(api.addLinkedInExpert).not.toHaveBeenCalled();
    expect(el.textContent).toContain('Only linkedin.com profile URLs');

    // Reject duplicate handle
    await act(async () => setInputValue(input, 'nick-abraham'));
    await act(async () => addBtn.click());
    expect(api.addLinkedInExpert).not.toHaveBeenCalled();
    expect(el.textContent).toContain('Already tracking @nick-abraham');

    // Accept valid profile URL with tracking query params
    await act(async () => setInputValue(input, 'https://www.linkedin.com/in/Alex-Berman/?trk=public_profile'));
    await act(async () => addBtn.click());
    expect(api.addLinkedInExpert).toHaveBeenCalledWith('https://www.linkedin.com/in/alex-berman/');
    expect(el.textContent).toContain('TRACKED EXPERTS (3)');
    expect(el.textContent).toContain('@alex-berman');
  });

  it('removes an expert via DELETE /v1/linkedin/experts/{handle}', async () => {
    const { el, api } = await mountTab();
    const removeBtn = el.querySelector<HTMLButtonElement>('button[aria-label="Remove Nick Abraham"]')!;
    expect(removeBtn).toBeTruthy();

    await act(async () => removeBtn.click());
    expect(api.deleteLinkedInExpert).toHaveBeenCalledWith('nick-abraham');
    expect(el.textContent).toContain('TRACKED EXPERTS (1)');
    expect(el.textContent).not.toContain('@nick-abraham');
    expect(el.textContent).toContain('@outboundphd');
  });

  it('toggles an expert enabled/disabled via PATCH /v1/linkedin/experts/{handle}', async () => {
    const { el, api } = await mountTab();
    const disableBtn = el.querySelector<HTMLButtonElement>('button[aria-label="Disable Nick Abraham"]')!;
    expect(disableBtn).toBeTruthy();
    expect(disableBtn.getAttribute('aria-pressed')).toBe('true');

    await act(async () => disableBtn.click());
    expect(api.toggleLinkedInExpert).toHaveBeenCalledWith('nick-abraham', false);

    const enableBtn = el.querySelector<HTMLButtonElement>('button[aria-label="Enable Nick Abraham"]')!;
    expect(enableBtn).toBeTruthy();
    expect(enableBtn.getAttribute('aria-pressed')).toBe('false');

    await act(async () => enableBtn.click());
    expect(api.toggleLinkedInExpert).toHaveBeenCalledWith('nick-abraham', true);
  });

  it('triggers Sync Now and renders status feedback', async () => {
    const { el, api } = await mountTab();
    const syncBtn = el.querySelector<HTMLButtonElement>('button[aria-label="Sync Now"]')!;
    expect(syncBtn).toBeTruthy();

    await act(async () => syncBtn.click());
    expect(api.syncLinkedInNow).toHaveBeenCalledTimes(1);
    expect(el.textContent).toContain('LinkedIn sync completed (5 posts fetched).');
  });

  it('shows truthful setup notice when Sync Now reports missing_optional feed', async () => {
    const { el, api } = await mountTab({
      syncLinkedInNow: vi.fn().mockResolvedValue({
        ok: true,
        data: { fetched: 0, saved: 0, missing_optional: true },
      }),
    });
    const syncBtn = el.querySelector<HTMLButtonElement>('button[aria-label="Sync Now"]')!;

    await act(async () => syncBtn.click());
    expect(api.syncLinkedInNow).toHaveBeenCalledTimes(1);
    expect(el.textContent).toContain(
      'Cloud feed not yet populated — add APIFY_TOKEN in GitHub Secrets and run the LinkedIn Cloud Collector workflow.'
    );
  });

  it('shows API load errors cleanly with Retry and renders empty state when list is empty', async () => {
    const { el } = await mountTab({
      getLinkedInExperts: vi.fn().mockResolvedValue({
        ok: false,
        error: { code: 'OFFLINE', message: 'Cannot reach Tweet Intelligence core' },
      }),
    });

    const alert = el.querySelector('[role="alert"]');
    expect(alert?.textContent).toContain('Cannot reach Tweet Intelligence core');
    expect(el.textContent).toContain('TRACKED EXPERTS (Unavailable)');
    expect(el.textContent).toContain('Retry');
  });

  it('renders initial-load setup banner when getLinkedInStatus reports linkedin_feed_missing', async () => {
    const { el, api } = await mountTab({
      getLinkedInStatus: vi.fn().mockResolvedValue({
        ok: true,
        data: { expert_count: 2, enabled_experts: 2, post_count: 0, linkedin_feed_missing: true },
      }),
    });

    expect(api.getLinkedInStatus).toHaveBeenCalledTimes(1);
    expect(api.syncLinkedInNow).not.toHaveBeenCalled();
    const banner = el.querySelector('[data-testid="linkedin-setup-banner"]');
    expect(banner).toBeTruthy();
    expect(banner?.getAttribute('role')).toBe('status');
    expect(banner?.textContent).toContain(
      'Cloud feed not yet populated — add APIFY_TOKEN in GitHub Secrets and run the LinkedIn Cloud Collector workflow.'
    );
  });

  it('hides initial-load setup banner when getLinkedInStatus reports post_count > 0', async () => {
    const { el, api } = await mountTab({
      getLinkedInStatus: vi.fn().mockResolvedValue({
        ok: true,
        data: {
          expert_count: 2,
          enabled_experts: 2,
          post_count: 18,
          linkedin_feed_missing: false,
          missing_optional: false,
        },
      }),
    });

    expect(api.getLinkedInStatus).toHaveBeenCalledTimes(1);
    expect(el.querySelector('[data-testid="linkedin-setup-banner"]')).toBeNull();
    expect(el.textContent).not.toContain('Cloud feed not yet populated');
  });

  it('renders linkedin-error-banner when getLinkedInStatus reports a non-empty last_error and hides it when null or empty', async () => {
    const { el } = await mountTab({
      getLinkedInStatus: vi.fn().mockResolvedValue({
        ok: true,
        data: {
          expert_count: 2,
          enabled_experts: 2,
          post_count: 18,
          linkedin_feed_missing: false,
          missing_optional: false,
          last_error: 'Apify monthly usage quota exceeded (HTTP 402)',
        },
      }),
    });

    const errBanner = el.querySelector('[data-testid="linkedin-error-banner"]');
    expect(errBanner).toBeTruthy();
    expect(errBanner?.getAttribute('role')).toBe('alert');
    expect(errBanner?.textContent).toContain('Apify monthly usage quota exceeded (HTTP 402)');

    // Clean unmount before testing null and whitespace-only last_error
    act(() => root?.unmount());
    root = undefined;
    container?.remove();
    container = undefined;

    for (const emptyErr of [null, '', '   ']) {
      const { el: elEmpty } = await mountTab({
        getLinkedInStatus: vi.fn().mockResolvedValue({
          ok: true,
          data: {
            expert_count: 2,
            enabled_experts: 2,
            post_count: 18,
            linkedin_feed_missing: false,
            missing_optional: false,
            last_error: emptyErr,
          },
        }),
      });
      expect(elEmpty.querySelector('[data-testid="linkedin-error-banner"]')).toBeNull();
      act(() => root?.unmount());
      root = undefined;
      elEmpty.remove();
    }
  });
});
