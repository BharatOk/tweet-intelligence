// @vitest-environment jsdom
// Wave 94/96 (D-130): standalone localhost UI (chrome undefined) completes the full
// OnboardingWizard end-to-end without extension dead-ends or ReferenceErrors.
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

it('completes full setup end-to-end with chrome undefined and zero errors', async () => {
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
    await act(async () => { clickByText(container, 'Check Core').click(); });
    expect(apiStub.getHealth).toHaveBeenCalled();
    // Step 1 -> 2
    await act(async () => { clickByText(container, 'Next').click(); });
    await act(async () => { clickByText(container, 'Open X for setup').click(); });
    expect(opened).toContain('https://x.com/home');
    // Step 2 -> 3 (cloud X confirmed in standalone mode, no extension dead-end)
    await act(async () => { clickByText(container, 'Next').click(); });
    // Step 3 -> 4
    await act(async () => { clickByText(container, 'Continue without adding channels').click(); });
    // Step 4: Save and verify -> Finish setup succeeds
    await act(async () => { clickByText(container, 'Save and verify').click(); });
    expect(container.textContent).toContain('Setup verified.');
    await act(async () => { clickByText(container, 'Run first collection').click(); });
    expect(container.textContent).toContain('Local X collection is retired');
    await act(async () => { clickByText(container, 'Finish setup').click(); });
    expect(onClose).toHaveBeenCalled();
  } finally {
    await act(async () => root.unmount());
    container.remove();
  }
});
