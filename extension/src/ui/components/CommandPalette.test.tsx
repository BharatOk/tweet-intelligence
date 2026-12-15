// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, expect, it, vi } from 'vitest';
import { defaultApiClient } from '../../api';
import { CommandPalette } from './CommandPalette';

let container: HTMLDivElement;
let root: ReturnType<typeof createRoot>;
afterEach(() => { if (root) act(() => root.unmount()); root = undefined as any; container?.remove(); vi.restoreAllMocks(); });

async function mount(onNavigate = vi.fn()) {
  container = document.createElement('div');
  document.body.append(container);
  root = createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  vi.spyOn(defaultApiClient, 'getWatchlist').mockResolvedValue({ ok: true, data: { handles: ['alice', 'bob'], total: 2 } } as any);
  await act(async () => root.render(<CommandPalette onNavigate={onNavigate} />));
  return onNavigate;
}

it('wave33: Ctrl+K opens, filtering narrows actions, Enter navigates', async () => {
  const onNavigate = await mount();
  await act(async () => window.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', ctrlKey: true, bubbles: true, cancelable: true })));
  expect(container.querySelector('[aria-label="Command palette"]')).toBeTruthy();
  const input = container.querySelector<HTMLInputElement>('[aria-label="Command search"]')!;
  await act(async () => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!.call(input, 'settings');
    input.dispatchEvent(new Event('input', { bubbles: true }));
  });
  await act(async () => input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true })));
  expect(onNavigate).toHaveBeenCalledWith('settings');
  expect(container.querySelector('[aria-label="Command palette"]')).toBeNull();
});

it('wave33: expert filter action dispatches library-author event', async () => {
  await mount();
  const seen: string[] = [];
  const handler = (e: Event) => seen.push((e as CustomEvent<string>).detail);
  window.addEventListener('ti:library-author', handler);
  try {
    await act(async () => window.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', ctrlKey: true, bubbles: true, cancelable: true })));
    const input = container.querySelector<HTMLInputElement>('[aria-label="Command search"]')!;
    await act(async () => {
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!.call(input, '@alice');
      input.dispatchEvent(new Event('input', { bubbles: true }));
    });
    const btn = [...container.querySelectorAll('button')].find((b) => b.textContent?.includes('@alice'))!;
    expect(btn).toBeTruthy();
    await act(async () => btn.click());
    expect(seen).toEqual(['alice']);
    expect(sessionStorage.getItem('ti_library_author')).toBe('alice');
  } finally {
    window.removeEventListener('ti:library-author', handler);
  }
});
