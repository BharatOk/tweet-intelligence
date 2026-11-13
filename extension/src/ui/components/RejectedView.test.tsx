// @vitest-environment jsdom
import React, {act} from 'react';
import {createRoot, Root} from 'react-dom/client';
import {afterEach, expect, it, vi} from 'vitest';
import {RejectedView} from './RejectedView';

let root: Root; let container: HTMLDivElement;
const post = (id: string, verdict = 'ad') => ({
  tweet_id: id, url: `https://x.com/seller/status/${id}`, author_handle: '@seller', author_name: 'Seller',
  posted_at: '2026-11-01T10:00:00Z', verdict, reason: 'pure advertisement with no actionable info', text: 'Buy now, 50% off today only',
} as any);
function apiMock(list: any, restore: any = vi.fn().mockResolvedValue({ok: true, data: {restored: true}})) {
  return {getRejectedPosts: list, restoreRejectedPost: restore} as any;
}
async function render(list: any, restore?: any) {
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container); (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  await act(async () => root.render(<RejectedView api={apiMock(list, restore)} coreConnected={true}/>));
}
const restoreButton = (id: string) => container.querySelector<HTMLButtonElement>(`[aria-label="Restore post ${id}"]`)!;
const filterButton = (label: string) => container.querySelector<HTMLButtonElement>(`[aria-label="Filter ${label}"]`)!;
afterEach(() => {if (root) act(() => root.unmount()); container?.remove();});

it('lists rejected posts with verdict, reason and text', async () => {
  const list = vi.fn().mockResolvedValue({ok: true, data: {total: 1, items: [post('1')]}});
  await render(list);
  expect(list).toHaveBeenCalledWith('all', 50, 0);
  expect(container.textContent).toContain('Seller');
  expect(container.textContent).toContain('pure advertisement with no actionable info');
  expect(container.textContent).toContain('Buy now, 50% off today only');
});

it('applies the verdict filter to the request and empties cleanly', async () => {
  const list = vi.fn()
    .mockResolvedValueOnce({ok: true, data: {total: 1, items: [post('1')]}})
    .mockResolvedValueOnce({ok: true, data: {total: 0, items: []}});
  await render(list);
  await act(async () => filterButton('Ads').click());
  expect(list).toHaveBeenLastCalledWith('ad', 50, 0);
  expect(container.textContent).toContain('No rejected posts for this filter yet.');
});

it('restores a post, reports success and refreshes the list', async () => {
  const list = vi.fn()
    .mockResolvedValueOnce({ok: true, data: {total: 1, items: [post('1')]}})
    .mockResolvedValueOnce({ok: true, data: {total: 0, items: []}});
  const restore = vi.fn().mockResolvedValue({ok: true, data: {restored: true}});
  await render(list, restore);
  await act(async () => restoreButton('1').click());
  expect(restore).toHaveBeenCalledWith('1');
  expect(container.textContent).toContain('Post is visible to agents again.');
  expect(container.textContent).toContain('No rejected posts for this filter yet.');
  expect(restoreButton('1')).toBeNull();
});

it('keeps the post and reports a rejected restore without success', async () => {
  const list = vi.fn().mockResolvedValue({ok: true, data: {total: 1, items: [post('1')]}});
  const restore = vi.fn().mockResolvedValue({ok: false, error: {code: 'NOT_REJECTED', message: 'Core rejected the restore.'}});
  await render(list, restore);
  await act(async () => restoreButton('1').click());
  expect(restore).toHaveBeenCalledWith('1');
  expect(container.textContent).toContain('Core rejected the restore.');
  expect(container.textContent).not.toContain('Post is visible to agents again.');
  expect(restoreButton('1').disabled).toBe(false);
  expect(container.textContent).toContain('Buy now, 50% off today only');
});

it('shows the offline hint without a retry row while Core is down', async () => {
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container); (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const list = vi.fn();
  await act(async () => root.render(<RejectedView api={apiMock(list)} coreConnected={false}/>));
  expect(list).not.toHaveBeenCalled();
  expect(container.textContent).toContain('Core is offline');
});
