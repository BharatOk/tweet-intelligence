// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, expect, it, vi } from 'vitest';
import { ErrorsView } from './ErrorsView';

let container: HTMLDivElement;
let root: ReturnType<typeof createRoot>;
afterEach(() => { if (root) act(() => root.unmount()); root = undefined as any; container?.remove(); });

const err = (code: string, resolved: boolean, stale: boolean) => ({
  run_id: 'run1', source: 'x', facet: 'x', code, message: `${code} happened`,
  resolved, stale, occurrences: 1,
  first_seen_at: '2026-12-14T00:00:00Z', last_seen_at: '2026-12-14T01:00:00Z',
} as any);

async function render() {
  container = document.createElement('div');
  document.body.append(container);
  root = createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const api = {
    getErrorLog: vi.fn(async () => ({
      ok: true,
      data: {
        items: [err('ACTIONABLE', false, false), err('STALE_ONE', false, true), err('RESOLVED_ONE', true, false)],
        has_more: false,
      },
    })),
  } as any;
  await act(async () => root.render(<ErrorsView api={api} />));
}

it('wave32: defaults to actionable only and toggles historical/stale with count', async () => {
  await render();
  expect(container.textContent).toContain('ACTIONABLE');
  expect(container.textContent).not.toContain('STALE_ONE');
  expect(container.textContent).not.toContain('RESOLVED_ONE');
  const toggle = [...container.querySelectorAll('button')].find((b) =>
    b.textContent?.includes('Show historical / stale'));
  expect(toggle).toBeTruthy();
  expect(toggle!.textContent).toContain('(2)');
  await act(async () => toggle!.click());
  expect(container.textContent).toContain('STALE_ONE');
  expect(container.textContent).toContain('RESOLVED_ONE');
  expect([...container.querySelectorAll('button')].some((b) => b.textContent?.includes('Hide historical / stale'))).toBe(true);
});

it('wave46: keeps historical badge accurate when showHistorical is false and a facet filter is active', async () => {
  container = document.createElement('div');
  document.body.append(container);
  root = createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;

  const allItems = [
    { ...err('X_LIVE', false, false), source: 'x', facet: 'x' },
    { ...err('X_STALE', false, true), source: 'x', facet: 'x' },
    { ...err('YT_LIVE', false, false), source: 'youtube', facet: 'youtube' },
    { ...err('YT_STALE_1', false, true), source: 'youtube', facet: 'youtube' },
    { ...err('YT_STALE_2', true, false), source: 'youtube', facet: 'youtube' },
  ];
  const getErrorLog = vi.fn(async (_source?: string, _cap?: number, _maxPages?: number, opts?: any) => {
    const items = opts?.includeStale
      ? allItems
      : allItems.filter((item) => !item.resolved && !item.stale);
    return { ok: true, data: { items, has_more: false, total_historical: 3 } };
  });

  await act(async () => root.render(<ErrorsView api={{ getErrorLog } as any} />));
  const toggleBefore = [...container.querySelectorAll('button')].find((b) =>
    b.textContent?.includes('Show historical / stale'))!;
  expect(toggleBefore.textContent).toContain('(3)');

  const facetSelect = container.querySelector<HTMLSelectElement>('select[aria-label="Filter errors by facet"]')!;
  await act(async () => {
    facetSelect.value = 'youtube';
    facetSelect.dispatchEvent(new Event('change', { bubbles: true }));
  });

  const toggleAfter = [...container.querySelectorAll('button')].find((b) =>
    b.textContent?.includes('Show historical / stale'))!;
  expect(toggleAfter.textContent).toContain('(2)');
  expect(container.textContent).toContain('YT_LIVE');
  expect(container.textContent).not.toContain('YT_STALE_1');
});

it('wave58: renders AI understanding info banner linking to settings when llm_needs_attention > 0', async () => {
  container = document.createElement('div');
  document.body.append(container);
  root = createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const api = {
    getErrorLog: vi.fn(async () => ({ ok: true, data: { items: [], has_more: false } })),
  } as any;
  const status = { counters: { need_attention: 4, errors_need_attention: 0, llm_needs_attention: 4, pending: 0 } } as any;
  await act(async () => root.render(<ErrorsView api={api} status={status} />));
  expect(container.textContent).toContain('4 AI understanding items need attention');
  const link = container.querySelector<HTMLAnchorElement>('a[href="#/settings"]');
  expect(link).not.toBeNull();
  expect(link!.textContent).toContain('Settings → AI Understanding');
});
