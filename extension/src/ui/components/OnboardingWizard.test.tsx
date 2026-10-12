// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { expect, it, vi } from 'vitest';
import { OnboardingWizard } from './OnboardingWizard';

it('blocks Finish after a storage failure and does not mark extraction verified', async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const send = vi.fn(async (message: any) => message.type === 'GET_SETUP_ACCOUNT'
    ? { ok: true, data: { handle: '@ActualUser' } }
    : { ok: false, error: { message: 'Storage write failed' } });
  const persist = vi.fn();
  (globalThis as any).chrome = { runtime: { sendMessage: send }, storage: { local: { set: persist } } };
  const api = { getHealth: vi.fn(async () => ({ ok: true, data: { ready: true } })),
    getSettings: vi.fn(async () => ({ ok: true, data: {} })),
    putSettings: vi.fn(async () => ({ ok: true })) } as any;
  const container = document.createElement('div'); document.body.append(container);
  const root = createRoot(container);
  const click = async (name: string) => { await act(async () => {
    const button = [...container.querySelectorAll('button')].find(item => item.textContent === name)!;
    button.click();
  }); };
  try {
    await act(async () => root.render(<OnboardingWizard api={api} onClose={vi.fn()} />));
    await click('Next');
    expect([...container.querySelectorAll('button')].find(item => item.textContent === 'Next')?.disabled).toBe(true);
    await click('Check Core'); await click('Next'); await click('Check signed-in X account');
    await act(async () => container.querySelector<HTMLInputElement>('input[type="checkbox"]')!.click());
    await click('Next'); await click('Continue without adding channels');
    await click('Save and verify setup');
    expect(container.textContent).toContain('Storage write failed');
    expect([...container.querySelectorAll('button')].find(item => item.textContent === 'Finish setup')?.disabled).toBe(true);
    expect(persist).not.toHaveBeenCalled();
    expect(container.textContent).toContain('First collection not yet verified');
    send.mockImplementation(async (message: any) => message.type === 'GET_SETUP_ACCOUNT'
      ? { ok: true, data: { handle: '@ActualUser' } }
      : { ok: true, data: { core_ready: true, database_write_read: true, test_row_removed: true, worker_loopback: true, handle: '@ActualUser' } });
    await click('Save and verify setup');
    send.mockImplementation(async (message: any) => message.type === 'RUN_NOW' ? new Promise(() => {})
      : message.type === 'GET_SETUP_ACCOUNT' ? { ok: true, data: { handle: '@ActualUser' } }
      : { ok: true, data: { core_ready: true, database_write_read: true, test_row_removed: true, worker_loopback: true, handle: '@ActualUser' } });
    await click('Run first X collection');
    expect([...container.querySelectorAll('button')].find(item => item.textContent === 'Exit setup')?.disabled).toBe(false);
    expect(api.putSettings.mock.calls.at(-1)[0].accounts).toEqual({ expected_x_handle: '@ActualUser' });
    await click('Finish setup');
    expect(persist).toHaveBeenCalledOnce();
  } finally { await act(async () => root.unmount()); container.remove(); }
});
