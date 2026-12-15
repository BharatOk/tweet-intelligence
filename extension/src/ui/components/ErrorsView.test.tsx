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
