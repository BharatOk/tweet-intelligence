// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot, Root } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { defaultApiClient } from '../api';
import { defaultOutbox } from '../outbox';
import { FullApp } from './app';
import { PopupApp } from './popup';

let root: Root;
let container: HTMLDivElement;
const deferred = () => { let resolve!: (value:any) => void; const promise = new Promise<any>(done => { resolve = done; }); return { promise, resolve }; };
const snapshot = (status = 'running') => ({ok:true,data:{active_run:{run_id:'owned',status},sources:{x:{status,items_count:0,errors:[]}},counters:{}}});
const button = (name:string) => Array.from(container.querySelectorAll('button')).find(b => b.textContent?.trim() === name)!;
async function channels() { await act(async () => (container.querySelector('button[aria-label="Channels"]') || Array.from(container.querySelectorAll('button[role="tab"]')).find(b=>b.textContent?.trim().startsWith('Channels'))!).dispatchEvent(new MouseEvent('click',{bubbles:true}))); }
async function mount(Component: React.FC) { container=document.createElement('div');document.body.append(container);root=createRoot(container);await act(async()=>root.render(<Component/>)); }
beforeEach(()=>{
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;window.location.hash='#/overview';
  vi.spyOn(defaultApiClient,'getStatus').mockResolvedValue(snapshot() as any);
  vi.spyOn(defaultApiClient,'getChannels').mockResolvedValue({ok:true,data:{channels:[],total:0}});
  vi.spyOn(defaultOutbox,'count').mockResolvedValue(0);
  vi.stubGlobal('chrome',{runtime:{sendMessage:vi.fn(async()=>({ok:true,data:{run_id:'owned',status:'paused'}}))}});
});
afterEach(()=>{if(root)act(()=>root.unmount());container?.remove();vi.restoreAllMocks();vi.unstubAllGlobals();vi.useRealTimers();});
for (const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const) describe(name,()=>{
  it('shows channels beyond the first server page and their complete count',async()=>{
    const all=Array.from({length:251},(_,i)=>({channel_id:`UC_${i}`,title:`Archive channel ${i+1}`,name:`Archive channel ${i+1}`,preferred_languages:['en'],enabled:true}));
    vi.mocked(defaultApiClient.getChannels).mockImplementation(async(limit=50,offset=0)=>({ok:true,data:{channels:all.slice(offset,offset+limit),total:Math.min(limit,all.length-offset)}} as any));
    await mount(Component);await channels();
    expect(container.textContent).toContain('Archive channel 251');
    expect(container.textContent).toContain('TRACKED CHANNELS (251)');
  });
  it('retains its complete list when a later refresh page fails',async()=>{
    const all=Array.from({length:51},(_,i)=>({channel_id:`UC_${i}`,title:`Stored channel ${i+1}`,name:`Stored channel ${i+1}`,preferred_languages:['en'],enabled:true}));
    vi.mocked(defaultApiClient.getChannels).mockImplementation(async(limit=50,offset=0)=>({ok:true,data:{channels:all.slice(offset,offset+limit),total:Math.min(limit,all.length-offset)}} as any));
    await mount(Component);await channels();expect(container.textContent).toContain('Stored channel 51');
    vi.spyOn(defaultApiClient,'updateChannel').mockResolvedValue({ok:true} as any);
    vi.mocked(defaultApiClient.getChannels).mockImplementation(async(_limit=50,offset=0)=>offset===0
      ? {ok:true,data:{channels:all.slice(0,50).map(c=>({...c,title:'Unverified partial refresh'})),total:51}}
      : {ok:false,error:{code:'READ_FAILED',message:'Second page unavailable'}} as any);
    await act(async()=>container.querySelector<HTMLInputElement>('input[type="checkbox"]')!.click());
    expect(container.textContent).toContain('Second page unavailable');
    expect(container.textContent).toContain('Showing last loaded channels.');
    expect(container.textContent).toContain('Stored channel 51');
    expect(container.textContent).not.toContain('Unverified partial refresh');
  });
  it('renders slow successful status reads despite the shorter polling interval',async()=>{
    vi.useFakeTimers();
    vi.mocked(defaultApiClient.getStatus).mockImplementation(()=>new Promise(resolve=>setTimeout(()=>resolve(snapshot() as any),6000)));
    await mount(Component);
    await act(async()=>vi.advanceTimersByTimeAsync(12000));
    expect(button('Pause')).toBeDefined();
  });
  it('does not let a pre-Pause response overwrite the acknowledged run state',async()=>{
    await mount(Component);const older=deferred();
    vi.mocked(defaultApiClient.getStatus).mockImplementationOnce(()=>older.promise).mockResolvedValue(snapshot('paused') as any);
    await act(async()=>window.dispatchEvent(new Event('focus')));
    await act(async()=>button('Pause').click());expect(button('Resume')).toBeDefined();
    await act(async()=>older.resolve(snapshot('running')));
    expect(button('Resume')).toBeDefined();expect(button('Pause')).toBeUndefined();
  });
  it('does not mark a new successful connection offline when an older read fails',async()=>{
    await mount(Component);const older=deferred();
    vi.mocked(defaultApiClient.getStatus).mockImplementationOnce(()=>older.promise).mockResolvedValue(snapshot() as any);
    await act(async()=>window.dispatchEvent(new Event('focus')));
    await act(async()=>window.dispatchEvent(new Event('focus')));
    await act(async()=>older.resolve({ok:false,error:{message:'Old timeout'}}));
    expect(button('Pause')).toBeDefined();expect(button('Retry connection')).toBeUndefined();
  });
  it('shows an initial channel read failure and retries without claiming an empty archive',async()=>{
    vi.mocked(defaultApiClient.getChannels).mockResolvedValue({ok:false,error:{code:'READ_FAILED',message:'Channel storage temporarily busy'}});
    await mount(Component);await channels();
    expect(container.textContent).toContain('Channel storage temporarily busy');
    expect(container.textContent).not.toContain('Add the channels you learn from.');
    vi.mocked(defaultApiClient.getChannels).mockResolvedValue({ok:true,data:{channels:[],total:0}});
    await act(async()=>button('Retry channel list').click());
    expect(container.textContent).not.toContain('Channel storage temporarily busy');
    expect(container.textContent).toContain('Add the channels you learn from.');
  });
  it('retains known channels while a refresh fails, then clears the warning on retry',async()=>{
    const channel={channel_id:'UC_known',title:'Known channel',name:'Known channel',preferred_languages:['en'],enabled:true};
    vi.mocked(defaultApiClient.getChannels).mockResolvedValue({ok:true,data:{channels:[channel],total:1}} as any);
    await mount(Component);await channels();
    // A rejected mutation must remain an action error; a successful mutation
    // followed by a failed read is specifically a list-refresh failure.
    vi.spyOn(defaultApiClient,'updateChannel').mockResolvedValue({ok:true} as any);
    vi.mocked(defaultApiClient.getChannels).mockRejectedValue(new Error('Channel read unavailable'));
    await act(async()=>container.querySelector<HTMLInputElement>('input[type="checkbox"]')!.click());
    expect(container.textContent).toContain(channel.title);
    expect(container.textContent).toContain('Channel read unavailable');
    expect(container.textContent).toContain('Showing last loaded channels.');
    vi.mocked(defaultApiClient.getChannels).mockResolvedValue({ok:true,data:{channels:[{...channel,enabled:false}],total:1}} as any);
    await act(async()=>button('Retry channel list').click());
    expect(container.textContent).not.toContain('Channel read unavailable');
    expect(container.querySelector<HTMLInputElement>('input[type="checkbox"]')!.checked).toBe(false);
  });
  it('does not let an older outbox count hide newly queued source',async()=>{
    const older=deferred();vi.mocked(defaultOutbox.count).mockImplementationOnce(()=>older.promise).mockResolvedValue(1);
    await mount(Component);
    await act(async()=>window.dispatchEvent(new Event('focus')));
    expect(button('Retry queued batches')).toBeDefined();
    await act(async()=>older.resolve(0));
    expect(button('Retry queued batches')).toBeDefined();
  });
  it('retains a newly acknowledged channel when an older channel request completes',async()=>{
    const older=deferred();let saved=false;
    const channel={channel_id:'UC_new',title:'New archive channel',name:'New archive channel',preferred_languages:['en'],enabled:true};
    vi.mocked(defaultApiClient.getChannels).mockImplementation(()=>saved?Promise.resolve({ok:true,data:{channels:[channel],total:1}} as any):older.promise);
    vi.spyOn(defaultApiClient,'resolveChannel').mockResolvedValue({ok:true,data:{channel_id:'UC_new',title:channel.title,canonical_url:'https://www.youtube.com/channel/UC_new'}} as any);
    vi.spyOn(defaultApiClient,'addChannel').mockImplementation(async()=>{saved=true;return {ok:true} as any;});
    await mount(Component);await channels();
    const input=container.querySelector<HTMLInputElement>('#channel-input')!;
    await act(async()=>{Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value')!.set!.call(input,'@new_channel');input.dispatchEvent(new Event('input',{bubbles:true}));});
    await act(async()=>button('Add').click());await act(async()=>button('Confirm Add').click());
    expect(container.textContent).toContain(channel.title);
    await act(async()=>older.resolve({ok:true,data:{channels:[],total:0}}));
    expect(container.textContent).toContain(channel.title);
    expect(container.textContent).not.toContain('Add the channels you learn from.');
  });
});

it('does not restart a successful Library search solely because a status snapshot becomes stale',async()=>{
 vi.useFakeTimers();window.location.hash='#/library';
 const waiting=deferred();
 vi.mocked(defaultApiClient.getStatus).mockResolvedValueOnce(snapshot() as any).mockImplementation(()=>waiting.promise);
 const search=vi.spyOn(defaultApiClient,'search').mockResolvedValue({ok:true,data:{items:[],total:0}} as any);
 // OverviewTab's ingest-series load also calls search (kind=video) after
 // getXCheckpoints; mock it resolved so that call lands during mount, not
 // during the fake-timer advance below (Wave 32 retry backoff otherwise
 // delays the real-fetch failure + continuation into the assertion window).
 vi.spyOn(defaultApiClient,'getXCheckpoints').mockResolvedValue({ok:true,data:{checkpoints:[],total:0}} as any);
 await mount(FullApp);const initial=search.mock.calls.length;
 await act(async()=>vi.advanceTimersByTimeAsync(20000));
 // Wave 37-38: sidebar 'Core Stale' pill removed; topbar pill reads 'Stale'.
 expect(container.textContent).toContain('Stale');
 expect(search).toHaveBeenCalledTimes(initial);
 await act(async()=>waiting.resolve(snapshot() as any));
 expect(container.textContent).toContain('Connected');expect(search).toHaveBeenCalledTimes(initial);
});
