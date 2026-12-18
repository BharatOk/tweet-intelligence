// @vitest-environment jsdom
// Wave 94 (D-130): the dashboard runs standalone at http://127.0.0.1:3011/ where
// `chrome` is undefined. Every OnboardingWizard action must work or degrade
// cleanly - never throw `ReferenceError: chrome is not defined`.
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { OnboardingWizard } from './OnboardingWizard';

const apiStub: any = {
  getHealth: vi.fn(async () => ({ ok: true, data: { ready: true, status: 'ok' } })),
  getSettings: vi.fn(async () => ({ ok: true, data: { schedule: { x_time: '09:00', youtube_time: '09:30', time_zone: 'UTC' } } })),
  putSettings: vi.fn(async () => ({ ok: true, data: {} })),
  getChannels: vi.fn(async () => ({ ok: true, data: { items: [] } })),
};

function clickByText(container: HTMLElement, label: string) {
  const btn = Array.from(container.querySelectorAll('button')).find(b => (b.textContent || '').includes(label));
  expect(btn, `button ${label}`).toBeTruthy();
  return btn as HTMLButtonElement;
}

beforeEach(() => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  vi.stubGlobal('chrome', undefined);
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

it('renders and clicks through setup actions with chrome undefined and zero errors', async () => {
  const opened: string[] = [];
  vi.spyOn(window, 'open').mockImplementation(((url: string) => { opened.push(String(url)); return null; }) as any);
  const onClose = vi.fn();
  const container = document.createElement('div');
  document.body.append(container);
  const root = createRoot(container);
  try {
    await act(async () => { root.render(<OnboardingWizard api={apiStub} onClose={onClose} />); });
    // Step 0 -> 1
    await act(async () => { clickByText(container, 'Next').click(); });
    // Check Core over HTTP works standalone.
    await act(async () => { clickByText(container, 'Check Core').click(); });
    expect(apiStub.getHealth).toHaveBeenCalled();
    // Start backend in standalone falls back to HTTP check instead of chrome.runtime.
    await act(async () => { clickByText(container, 'Start backend').click(); });
    // Step 1 -> 2
    await act(async () => { clickByText(container, 'Next').click(); });
    // Open X uses window.open when chrome.tabs is missing.
    await act(async () => { clickByText(container, 'Open X for setup').click(); });
    expect(opened).toContain('https://x.com/home');
    // Account check degrades to a clear message, not a crash.
    await act(async () => { clickByText(container, 'Check signed-in X account').click(); });
    expect(container.textContent).toContain('browser extension');
    // No ReferenceError surfaced as an uncaught error: the UI is still interactive.
    expect(clickByText(container, 'Back')).toBeTruthy();
  } finally {
    await act(async () => root.unmount());
    container.remove();
  }
});
