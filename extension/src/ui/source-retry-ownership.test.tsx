// @vitest-environment jsdom
import React, {act} from 'react';
import {createRoot} from 'react-dom/client';
import {afterEach, expect, it, vi} from 'vitest';
const mocks=vi.hoisted(()=>({status:{} as any,retryError:vi.fn(),outboxCount:1}));
vi.mock('../api',()=>({defaultApiClient:{getStatus:async()=>({ok:true,data:mocks.status}),
 getChannels:async()=>({ok:true,data:[]}),retryError:mocks.retryError}}));
vi.mock('../outbox',()=>({defaultOutbox:{count:async()=>mocks.outboxCount}}));
import {FullApp} from './app';
import {PopupApp} from './popup';
afterEach(()=>{vi.unstubAllGlobals();vi.restoreAllMocks();});
for(const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const){
 for(const source of ['x','youtube'] as const){
  it(`${name} keeps one ${source} Retry pending, blocks same-frame duplicates and permits a new attempt after failure`,async()=>{
   (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;window.location.hash='#/overview';
   mocks.status={sources:{x:{status:'partial',items_count:1,errors:[{code:'X_BATCH_QUEUED',message:'Retained',retryable:true}]},
    youtube:{status:'partial',items_count:1,errors:[{code:'FETCH_FAILED',message:'Fetch failed',retryable:true}]}},counters:{}};
   let resolve!:(value:any)=>void;
   const pending=new Promise(r=>{resolve=r;});
   const dispatch=vi.fn().mockReturnValueOnce(pending).mockResolvedValue({ok:true,data:{failed:0}});
   mocks.retryError.mockReset();mocks.retryError.mockImplementation(dispatch);
   vi.stubGlobal('chrome',{runtime:{sendMessage:dispatch}});
   const container=document.createElement('div');const root=createRoot(container);
   try{
    await act(async()=>root.render(<Component/>));
    const title=source==='x'?'X (Twitter)':'YouTube Channels';
    const button=container.querySelector<HTMLButtonElement>(`button[aria-label="Retry ${title} error"]`)!;
    await act(async()=>{button.dispatchEvent(new MouseEvent('click',{bubbles:true}));button.dispatchEvent(new MouseEvent('click',{bubbles:true}));});
    expect(dispatch).toHaveBeenCalledTimes(1);expect(button.disabled).toBe(true);
    const other=container.querySelector<HTMLButtonElement>(`button[aria-label="Retry ${source==='x'?'YouTube Channels':'X (Twitter)'} error"]`)!;
    expect(other.disabled).toBe(false);
    const queued=[...container.querySelectorAll('button')].find(b=>b.textContent?.trim()==='Retry queued batches')!;
    expect(queued.disabled).toBe(source==='x');
    await act(async()=>resolve({ok:false,error:{message:'Retry rejected; source retained'}}));
    expect(container.textContent).toContain('Retry rejected; source retained');expect(button.disabled).toBe(false);
    await act(async()=>button.click());
    expect(dispatch).toHaveBeenCalledTimes(2);expect(container.textContent).not.toContain('Retry rejected; source retained');
    if(source==='x')expect(dispatch).toHaveBeenLastCalledWith({type:'REPLAY_OUTBOX'});
    else expect(dispatch).toHaveBeenLastCalledWith('youtube',undefined);
   }finally{act(()=>root.unmount());}
  });
 }
 it(`${name} retains pending ownership when Overview unmounts and releases a thrown worker failure`,async()=>{
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;window.location.hash='#/overview';
  mocks.status={sources:{x:{status:'partial',items_count:1,errors:[{code:'X_BATCH_QUEUED',message:'Retained',retryable:true}]}},counters:{}};
  let reject!:(reason:any)=>void;const send=vi.fn(()=>new Promise((_r,j)=>{reject=j;}));
  vi.stubGlobal('chrome',{runtime:{sendMessage:send}});
  const container=document.createElement('div');const root=createRoot(container);
  try{
   await act(async()=>root.render(<Component/>));
   await act(async()=>container.querySelector<HTMLButtonElement>('button[aria-label="Retry X (Twitter) error"]')!.click());
   const nav=(label:string)=>[...container.querySelectorAll('button')].find(b=>b.getAttribute('aria-label')===label || b.textContent?.trim()===label)!;
   await act(async()=>nav('Channels').click());await act(async()=>nav('Overview').click());
   const retry=container.querySelector<HTMLButtonElement>('button[aria-label="Retry X (Twitter) error"]')!;
   expect(retry.disabled).toBe(true);await act(async()=>retry.click());expect(send).toHaveBeenCalledTimes(1);
   await act(async()=>reject(new Error('Worker disconnected; source retained')));
   expect(retry.disabled).toBe(false);expect(container.textContent).toContain('Worker disconnected; source retained');
  }finally{act(()=>root.unmount());window.location.hash='';}
 });
}
