// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { expect, it, vi } from 'vitest';
import { DiagnosticsView, mergeDiagnosticRunRows } from './DiagnosticsView';
vi.mock('../../outbox', () => ({ defaultOutbox: { count: async () => 0 } }));

it('keeps Stop available for an active paused run', () => {
  expect(mergeDiagnosticRunRows([{run_id:'held',source:'x',status:'paused'}] as any,{})).toEqual([{run_id:'held',source:'x',active:true}]);
  expect(mergeDiagnosticRunRows([],{x:{run_id:'old',status:'interrupted'}})[0].active).toBe(false);
});

it('serializes tracked receipt reads against the single storage owner', async () => {
  let pending = 0;
  let maximum = 0;
  const api = {
    getStatus: async () => ({ ok: true, data: {} }),
    getErrors: async () => ({ ok: true, data: { items: [] } }),
    getDiagnostics: async () => ({ ok: true, data: { active_runs: [] } }),
    getRun: async (run_id: string) => {
      maximum = Math.max(maximum, ++pending);
      await new Promise(resolve => setTimeout(resolve, 0));
      pending--;
      return { ok: true, data: { run_id, status: 'interrupted', counts: {} } };
    },
  } as any;
  const root = createRoot(document.createElement('div'));
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  try {
    await act(async () => {
      root.render(<DiagnosticsView api={api} runs={{ x: { run_id: 'x' }, youtube: { run_id: 'youtube' } }} />);
    });
    await act(async () => { await new Promise(resolve => setTimeout(resolve, 20)); });
    expect(maximum).toBe(1);
  } finally { act(() => root.unmount()); }
});

it('refreshes shared connection and tracked receipts immediately after a verified start', async () => {
  let online = false;
  const onCoreReady = vi.fn(async () => {});
  const api = {
    getStatus: async () => online ? { ok: true, data: {} } : { ok: false },
    getErrors: async () => ({ ok: true, data: { items: [] } }),
    getHealth: async () => ({ ok: online }),
    getDiagnostics: async () => ({ ok: true, data: { active_runs: [] } }),
    getRun: vi.fn(async () => online ? { ok: true, data: { run_id: 'tracked', status: 'interrupted', counts: {} } } : { ok: false, error: { message: 'offline' } }),
  } as any;
  vi.stubGlobal('chrome', { runtime: { sendMessage: (_: any, done: any) => { online = true; done({ ok: true }); } } });
  const container = document.createElement('div');
  const root = createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  try {
    await act(async () => root.render(<DiagnosticsView api={api} runs={{ x: { run_id: 'tracked' } }} onCoreReady={onCoreReady} />));
    expect(container.textContent).toContain('Status: unavailable');
    const start = [...container.querySelectorAll('button')].find(button => button.textContent?.includes('Start backend'));
    expect(start).toBeDefined();
    await act(async () => start!.dispatchEvent(new MouseEvent('click', { bubbles: true })));
    expect(onCoreReady).toHaveBeenCalledOnce();
    expect(container.textContent).toContain('Status: interrupted');
    expect(container.textContent).not.toContain('Status: unavailable');
  } finally {
    act(() => root.unmount());
    vi.unstubAllGlobals();
  }
});
