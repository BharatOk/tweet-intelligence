// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { expect, it, vi } from 'vitest';
import { OnboardingWizard } from './OnboardingWizard';

it('blocks Finish after a storage failure and does not mark extraction verified', async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const persist = vi.fn();
  (globalThis as any).chrome = { runtime: { sendMessage: vi.fn() }, storage: { local: { set: persist } } };
  const putSettings = vi.fn(async () => ({ ok: false, error: { message: 'Storage write failed' } }));
  const api = { getHealth: vi.fn(async () => ({ ok: true, data: { ready: true } })),
    getSettings: vi.fn(async () => ({ ok: true, data: {} })),
    putSettings } as any;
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
    await click('Check Core'); await click('Next'); await click('Confirm cloud X sync');
    await click('Next'); await click('Continue without adding channels');
    await click('Save and verify');
    expect(container.textContent).toContain('Storage write failed');
    expect([...container.querySelectorAll('button')].find(item => item.textContent === 'Finish setup')?.disabled).toBe(true);
    expect(persist).not.toHaveBeenCalled();
    putSettings.mockImplementation(async () => ({ ok: true }) as any);
    await click('Save and verify');
    await click('Run first collection');
    expect([...container.querySelectorAll('button')].find(item => item.textContent === 'Close setup')?.disabled).toBe(false);
    expect((putSettings.mock.calls.at(-1) as any[])[0].accounts).toBeUndefined();
    await click('Finish setup');
    expect(persist).toHaveBeenCalledOnce();
  } finally { await act(async () => root.unmount()); container.remove(); }
});

it('counts tracked channels beyond the first server page',async()=>{
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
  vi.stubGlobal('chrome',{runtime:{sendMessage:vi.fn(async()=>({ok:true,data:{handle:'@ActualUser'}}))}});
  const all=Array.from({length:251},(_,i)=>({channel_id:`UC_${i}`}));
  const api={getHealth:async()=>({ok:true,data:{ready:true}}),getSettings:async()=>({ok:true,data:{}}),
    getChannels:vi.fn(async(limit=50,offset=0)=>({ok:true,data:{channels:all.slice(offset,offset+limit),total:Math.min(limit,all.length-offset)}}))} as any;
  const container=document.createElement('div');document.body.append(container);const root=createRoot(container);
  const click=async(name:string)=>{await act(async()=>[...container.querySelectorAll('button')].find(b=>b.textContent===name)!.click());};
  try{
    await act(async()=>root.render(<OnboardingWizard api={api} onClose={vi.fn()}/>));
    await click('Next');await click('Check Core');await click('Next');await click('Confirm cloud X sync');
    await click('Next');await click('Check added channels');
    expect(container.textContent).toContain('251 YouTube channel(s) configured.');
  }finally{act(()=>root.unmount());container.remove();vi.unstubAllGlobals();}
});
