// @vitest-environment jsdom
import React, {act} from 'react';
import {createRoot} from 'react-dom/client';
import {beforeEach, expect, it, vi} from 'vitest';
const mocks = vi.hoisted(() => ({status: {} as any}));
vi.mock('../api', () => ({defaultApiClient: {
  getStatus: async () => ({ok: true, data: mocks.status}),
  getChannels: async () => ({ok: true, data: []}),
}}));
vi.mock('../outbox', () => ({defaultOutbox: {count: async () => 3}}));
import {FullApp} from './app';
import {PopupApp} from './popup';

// These suites exercise the run controls on Overview, which is now the landing route.
beforeEach(() => {window.location.hash = '#/overview';});

for (const [name, Component] of [['app', FullApp], ['popup', PopupApp]] as const) {
  it(`${name} renders unavailable storage metrics without losing controls or verified local queue`, async () => {
    const source = {status:'running', items_count:null, last_completed_at:null, errors:[]};
    mocks.status = {db:{status:'error'}, active_run:{run_id:'held',status:'running'},
      sources:{x:source,youtube:{...source,status:'idle'}},
      counters:{new_saved:null,need_attention:null}};
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    const sendMessage = vi.fn(async () => ({ok:true,data:{collector_pause_acknowledged:true}}));
    vi.stubGlobal('chrome', {runtime:{sendMessage}});
    const container = document.createElement('div');
    const root = createRoot(container);
    try {
      await act(async () => root.render(<Component/>));
      const counters = [...container.querySelectorAll('.counter-box')];
      for (const label of ['Saved items', 'Need attention']) {
        expect(counters.find(node => node.textContent?.includes(label))?.textContent).toContain('Unavailable');
      }
      expect(counters.find(node => node.textContent?.includes('Queued batches'))?.textContent).toContain('3');
      for (const card of container.querySelectorAll('[aria-label$="collection status"]')) {
        expect(card.textContent).toContain('Stored records: Unavailable');
      }
      const pause = [...container.querySelectorAll('button')].find(node => node.textContent?.trim() === 'Pause');
      expect(pause).toBeDefined();
      await act(async () => pause!.click());
      expect(sendMessage).toHaveBeenCalledWith({type:'PAUSE_RUN',payload:{run_id:'held'}});

      mocks.status = {...mocks.status, db:{status:'connected'},active_run:null,
        sources:{x:{...source,status:'idle',items_count:0},youtube:{...source,status:'idle',items_count:0}},
        counters:{new_saved:0,need_attention:0}};
      await act(async () => window.dispatchEvent(new Event('focus')));
      for (const label of ['Saved items', 'Need attention']) {
        const counter = [...container.querySelectorAll('.counter-box')].find(node => node.textContent?.includes(label));
        expect(counter?.querySelector('.counter-value')?.textContent).toBe('0');
      }
      expect(container.querySelectorAll('[aria-label$="collection status"]')).toHaveLength(2);
      for (const card of container.querySelectorAll('[aria-label$="collection status"]')) {
        expect(card.textContent).toContain('Stored records: 0');
      }
    } finally {
      act(() => root.unmount());
      vi.unstubAllGlobals();
    }
  });
}
