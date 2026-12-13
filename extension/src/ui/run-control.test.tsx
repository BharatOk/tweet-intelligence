// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
const mocks=vi.hoisted(()=>({status:{} as any,pause:vi.fn(),resume:vi.fn(),outboxCount:0}));
vi.mock('../api',()=>({defaultApiClient:{
  getStatus:async()=>({ok:true,data:mocks.status}),getChannels:async()=>({ok:true,data:[]}),
  pauseRun:mocks.pause,resumeRun:mocks.resume,
}}));
vi.mock('../outbox',()=>({defaultOutbox:{count:async()=>mocks.outboxCount}}));
import { FullApp } from './app';
import { PopupApp } from './popup';
import { SourceCard } from './components/SourceCard';
afterEach(()=>vi.unstubAllGlobals());
// These suites exercise the run controls, which live on Overview; the app
// itself now opens there too (D-059 removed the brief landing route).
beforeEach(()=>{window.location.hash='#/overview';});
for(const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const){
 it(`${name} retries retained deliveries even when source errors have cleared`,async()=>{
  mocks.outboxCount=1;mocks.status={sources:{x:{status:'idle',items_count:1,errors:[]}},counters:{}};
  vi.spyOn(document,'hidden','get').mockReturnValue(false);
  const sendMessage=vi.fn().mockResolvedValueOnce({ok:true,data:{replayed:0,failed:1}}).mockResolvedValue({ok:true,data:{replayed:1,failed:0}});
  vi.stubGlobal('chrome',{runtime:{sendMessage}});(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
  const container=document.createElement('div');const root=createRoot(container);
  try{
   await act(async()=>root.render(<Component/>));
   const button=[...container.querySelectorAll('button')].find(b=>b.textContent?.trim()==='Retry queued batches');
   expect(button).toBeDefined();
   await act(async()=>button!.dispatchEvent(new MouseEvent('click',{bubbles:true})));
   expect(sendMessage).toHaveBeenLastCalledWith({type:'REPLAY_OUTBOX'});
   expect(container.textContent).toContain('1 queued batches remain unacknowledged');
   mocks.outboxCount=0;
   await act(async()=>button!.dispatchEvent(new MouseEvent('click',{bubbles:true})));
   await act(async()=>document.dispatchEvent(new Event('visibilitychange')));
   expect(container.textContent).not.toContain('remain unacknowledged');
   expect([...container.querySelectorAll('button')].some(b=>b.textContent?.trim()==='Retry queued batches')).toBe(false);
   expect(sendMessage.mock.calls.every(([message])=>message.type==='REPLAY_OUTBOX')).toBe(true);
  }finally{act(()=>root.unmount());vi.restoreAllMocks();mocks.outboxCount=0;}
 });
}
for(const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const){
  for(const [state,label,type] of [['running','Pause','PAUSE_RUN'],['paused','Resume','RESUME_RUN']] as const){
    it(`${name} ${label} controls the actual collector through the worker`,async()=>{
      mocks.status={active_run:{run_id:'retained',status:state},sources:{x:{status:state,items_count:0,errors:[]}},counters:{},accounts:{is_matched:true}};
      mocks.pause.mockReset();mocks.resume.mockReset();
      const sendMessage=vi.fn(async()=>({ok:true,data:{collector_pause_acknowledged:true}}));
      vi.stubGlobal('chrome',{runtime:{sendMessage}});
      (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
      const container=document.createElement('div');const root=createRoot(container);
      try{
        await act(async()=>root.render(<Component/>));
        const button=[...container.querySelectorAll('button')].find(b=>b.textContent?.trim()===label);
        expect(button).toBeDefined();
        await act(async()=>button!.dispatchEvent(new MouseEvent('click',{bubbles:true})));
        expect(sendMessage).toHaveBeenCalledWith({type,payload:{run_id:'retained'}});
        expect(mocks.pause).not.toHaveBeenCalled();expect(mocks.resume).not.toHaveBeenCalled();
      }finally{act(()=>root.unmount());}
    });
  }
}

for(const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const){
 it(`${name} shows real queued batches and retries storage through the worker`,async()=>{
  mocks.outboxCount=1;
  mocks.status={sources:{x:{status:'partial',items_count:1,errors:[{code:'DB_COMMIT_FAILED',message:'Source queued',retryable:true}]}},counters:{pending:0}};
  const sendMessage=vi.fn().mockResolvedValueOnce({ok:true,data:{replayed:0,failed:1}}).mockResolvedValue({ok:true,data:{replayed:1,failed:0}});
  vi.stubGlobal('chrome',{runtime:{sendMessage}});(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
  const container=document.createElement('div');const root=createRoot(container);
  try{
   await act(async()=>root.render(<Component/>));
   const counter=[...container.querySelectorAll('.counter-box')].find(e=>e.textContent?.includes('Queued batches'))!;
   expect(counter.textContent).toContain('1');
   const retry=container.querySelector('button[aria-label="Retry X (Twitter) error"]')!;
   await act(async()=>retry.dispatchEvent(new MouseEvent('click',{bubbles:true})));
   expect(sendMessage).toHaveBeenCalledWith({type:'REPLAY_OUTBOX'});
   expect(container.textContent).toContain('1 queued batches remain unacknowledged');
   await act(async()=>retry.dispatchEvent(new MouseEvent('click',{bubbles:true})));
   expect(container.textContent).not.toContain('remain unacknowledged');
  }finally{act(()=>root.unmount());mocks.outboxCount=0;}
 });
}

for(const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const){
 it(`${name} clears a failed delivery banner after another view recovers the queue`,async()=>{
  vi.useFakeTimers();mocks.outboxCount=1;
  mocks.status={sources:{x:{status:'partial',items_count:1,errors:[{code:'DB_COMMIT_FAILED',message:'Source queued',retryable:true}]}},counters:{}};
  vi.stubGlobal('chrome',{runtime:{sendMessage:vi.fn(async()=>({ok:true,data:{failed:1}}))}});
  const container=document.createElement('div');const root=createRoot(container);
  try{
   await act(async()=>root.render(<Component/>));
   await act(async()=>container.querySelector('button[aria-label="Retry X (Twitter) error"]')!.dispatchEvent(new MouseEvent('click',{bubbles:true})));
   expect(container.textContent).toContain('remain unacknowledged');
   await act(async()=>vi.advanceTimersByTime(5000));
   expect(container.textContent).toContain('remain unacknowledged');
   mocks.status={sources:{x:{status:'partial',items_count:1,errors:[]}},counters:{}};
   await act(async()=>vi.advanceTimersByTime(5000));
   expect(container.textContent).toContain('remain unacknowledged');
   mocks.outboxCount=0;
   await act(async()=>vi.advanceTimersByTime(5000));
   expect(container.textContent).not.toContain('remain unacknowledged');
  }finally{act(()=>root.unmount());vi.useRealTimers();mocks.outboxCount=0;}
 });
}

for(const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const){
 it(`${name} refreshes status and outbox on return without waiting for a throttled timer`,async()=>{
  mocks.outboxCount=0;mocks.status={sources:{x:{status:'partial',items_count:1,errors:[]}},counters:{}};
  vi.stubGlobal('chrome',{runtime:{sendMessage:vi.fn()}});
  vi.spyOn(document,'hidden','get').mockReturnValue(false);
  const container=document.createElement('div');const root=createRoot(container);
  try{
   await act(async()=>root.render(<Component/>));
   mocks.outboxCount=1;mocks.status={sources:{x:{status:'partial',items_count:1,errors:[{code:'X_BATCH_QUEUED',message:'Fresh pending delivery',retryable:true}]}},counters:{}};
   await act(async()=>document.dispatchEvent(new Event('visibilitychange')));
   expect(container.textContent).toContain('Fresh pending delivery');
   const counter=[...container.querySelectorAll('.counter-box')].find(e=>e.textContent?.includes('Queued batches'))!;
   expect(counter.textContent).toContain('1');
  }finally{act(()=>root.unmount());vi.restoreAllMocks();mocks.outboxCount=0;}
 });
}

for(const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const){
 it(`${name} retains acknowledged Resume while storage supplies an older paused snapshot`,async()=>{
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
  vi.spyOn(document,'hidden','get').mockReturnValue(false);
  mocks.status={active_run:{run_id:'retained',status:'paused'},sources:{x:{status:'paused',items_count:0,errors:[]}},counters:{}};
  mocks.outboxCount=0;
  vi.stubGlobal('chrome',{runtime:{sendMessage:vi.fn(async()=>{mocks.status={...mocks.status,storage_busy:true};return {ok:true,data:{run_id:'retained',status:'running',collector_pause_acknowledged:true}};})}});
  const container=document.createElement('div');const root=createRoot(container);
  try{
   await act(async()=>root.render(<Component/>));
   const resume=[...container.querySelectorAll('button')].find(b=>b.textContent?.trim()==='Resume')!;
   await act(async()=>resume.dispatchEvent(new MouseEvent('click',{bubbles:true})));
   expect([...container.querySelectorAll('button')].some(b=>b.textContent?.trim()==='Pause')).toBe(true);
   expect(container.textContent).toContain('Storage is busy');
   mocks.status={...mocks.status,storage_busy:false,active_run:null,sources:{x:{status:'idle',items_count:0,errors:[]}}};
   await act(async()=>window.dispatchEvent(new Event('focus')));
   expect([...container.querySelectorAll('button')].some(b=>b.textContent?.trim()==='Run now')).toBe(true);
  }finally{act(()=>root.unmount());vi.restoreAllMocks();}
 });
}

for(const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const){
 it(`${name} exposes the archive disk warning and recovery threshold`,async()=>{
  mocks.outboxCount=0;
  mocks.status={disk_space:{status:'low_disk_space',ingestion_paused:true,message:'Ingestion paused: free at least 1 GiB, then retry retained source.'},sources:{x:{status:'idle',items_count:0,errors:[]}},counters:{}};
  vi.stubGlobal('chrome',{runtime:{sendMessage:vi.fn()}});
  const container=document.createElement('div');const root=createRoot(container);
  try{
   await act(async()=>root.render(<Component/>));
   expect([...container.querySelectorAll('[role="alert"]')].some(e=>e.textContent?.includes('free at least 1 GiB'))).toBe(true);
  }finally{act(()=>root.unmount());}
 });
}

it('app navigation to Overview refreshes externally paused run without a polling timer',async()=>{
 vi.useFakeTimers();mocks.outboxCount=0;
 mocks.status={active_run:{run_id:'held',status:'running'},sources:{x:{status:'running',items_count:0,errors:[]}},counters:{}};
 vi.stubGlobal('chrome',{runtime:{sendMessage:vi.fn()}});
 const container=document.createElement('div');const root=createRoot(container);
 try{
  await act(async()=>root.render(<FullApp/>));
  await act(async()=>container.querySelector('button[aria-label="Channels"]')!.dispatchEvent(new MouseEvent('click',{bubbles:true})));
  mocks.status={...mocks.status,active_run:{run_id:'held',status:'paused'},sources:{x:{status:'paused',items_count:0,errors:[]}}};
  await act(async()=>container.querySelector('button[aria-label="Overview"]')!.dispatchEvent(new MouseEvent('click',{bubbles:true})));
  expect([...container.querySelectorAll('button')].some(b=>b.textContent?.trim()==='Resume')).toBe(true);
 }finally{act(()=>root.unmount());vi.useRealTimers();}
});

for(const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const){
 it(`${name} retries a scheduled X failure without resuming held YouTube`,async()=>{
  mocks.outboxCount=0;
  mocks.status={active_run:{run_id:'youtube-held',source:'youtube',status:'paused'},
   sources:{x:{status:'error',items_count:7,errors:[{code:'SCHEDULED_X_RUN_FAILED',message:'Previous scheduled attempt failed',retryable:false}]},
    youtube:{status:'paused',items_count:42,errors:[]}},counters:{}};
  mocks.pause.mockReset();mocks.resume.mockReset();
  const sendMessage=vi.fn(async()=>({ok:true,data:{run_id:'x-retry',status:'running'}}));
  vi.stubGlobal('chrome',{runtime:{sendMessage}});
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
  const container=document.createElement('div');const root=createRoot(container);
  try{
   await act(async()=>root.render(<Component/>));
   const retry=container.querySelector('button[aria-label="Retry X (Twitter) error"]');
   expect(retry).not.toBeNull();
   await act(async()=>retry!.dispatchEvent(new MouseEvent('click',{bubbles:true})));
   expect(sendMessage).toHaveBeenCalledTimes(1);
   expect(sendMessage).toHaveBeenCalledWith({type:'RUN_NOW',payload:{source:'x',retry:true}});
   expect(mocks.resume).not.toHaveBeenCalled();expect(mocks.pause).not.toHaveBeenCalled();
   expect(mocks.status.active_run).toEqual({run_id:'youtube-held',source:'youtube',status:'paused'});
   expect([...container.querySelectorAll('button')].some(b=>b.textContent?.trim()==='Resume')).toBe(true);
  }finally{act(()=>root.unmount());vi.unstubAllGlobals();}
 });
}

for(const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const){
 it(`${name} continues partial X after queued errors resolve without starting YouTube or resuming another run`,async()=>{
  mocks.outboxCount=0;
  mocks.status={active_run:{run_id:'youtube-held',source:'youtube',status:'paused'},
   sources:{x:{status:'partial',items_count:7,errors:[]},youtube:{status:'paused',items_count:42,errors:[]}},counters:{}};
  mocks.pause.mockReset();mocks.resume.mockReset();
  let resolve!:(value:any)=>void;
  const send=vi.fn(()=>new Promise(r=>{resolve=r;}));
  vi.stubGlobal('chrome',{runtime:{sendMessage:send}});
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
  const container=document.createElement('div');const root=createRoot(container);
  try{
   await act(async()=>root.render(<Component/>));
   const retry=container.querySelector<HTMLButtonElement>('button[aria-label="Retry X (Twitter) collection"]');
   expect(retry).not.toBeNull();
   await act(async()=>{retry!.click();retry!.click();});
   expect(send).toHaveBeenCalledExactlyOnceWith({type:'RUN_NOW',payload:{source:'x',retry:true}});
   expect(retry!.disabled).toBe(true);
   expect(mocks.resume).not.toHaveBeenCalled();expect(mocks.pause).not.toHaveBeenCalled();
   expect(mocks.status.active_run.run_id).toBe('youtube-held');
   await act(async()=>resolve({ok:true,data:{run_id:'linked-x'}}));
  }finally{act(()=>root.unmount());vi.unstubAllGlobals();}
 });
}

it.each(['idle','running','paused','needs_user'] as const)('does not offer collection Retry for X %s',async status=>{
 const container=document.createElement('div');const root=createRoot(container);const retry=vi.fn();
 try{
  await act(async()=>root.render(<SourceCard sourceName="x" title="X" data={{status,items_count:7,errors:[],last_attempted_at:null,last_completed_at:null,coverage_until:null}} onRetryError={retry}/>));
  expect(container.querySelector('button[aria-label="Retry X collection"]')).toBeNull();
  expect(retry).not.toHaveBeenCalled();
 }finally{act(()=>root.unmount());}
});

// OF-184: a Run now that coalesces into a self-paused X run must not be a
// silent no-op - the user gets a visible Resume path bound to the paused run.
for(const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const){
 it(`${name} surfaces a working Resume path when Run now coalesces into a self-paused X run`,async()=>{
  mocks.outboxCount=0;
  mocks.status={active_run:null,sources:{x:{status:'idle',items_count:0,errors:[]},youtube:{status:'idle',items_count:0,errors:[]}},counters:{},accounts:{is_matched:true}};
  const sendMessage=vi.fn((message:any,cb?:any)=>{
   const result=message.type==='RUN_NOW'
    ? {ok:true,data:{sources:{youtube:{run_id:'yt-run',status:'running'},x:{run_id:'paused-x-run',status:'paused',coalesced:true,needs_explicit_resume:true}}}}
    : {ok:true,data:{run_id:'paused-x-run',status:'running',collector_pause_acknowledged:true}};
   if(typeof cb==='function')cb(result);
   return Promise.resolve(result);
  });
  vi.stubGlobal('chrome',{runtime:{sendMessage}});
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
  const container=document.createElement('div');const root=createRoot(container);
  try{
   await act(async()=>root.render(<Component/>));
   const runNow=[...container.querySelectorAll('button')].find(b=>b.textContent?.trim()==='Run now')!;
   expect(runNow).toBeDefined();
   await act(async()=>runNow.dispatchEvent(new MouseEvent('click',{bubbles:true})));
   expect(sendMessage).toHaveBeenCalledWith({type:'RUN_NOW',payload:{source:'all'}},expect.any(Function));
   expect(container.textContent).toContain('paused');
   const resumeX=container.querySelector('button[aria-label="Resume paused X collection"]');
   expect(resumeX).not.toBeNull();
   await act(async()=>resumeX!.dispatchEvent(new MouseEvent('click',{bubbles:true})));
   expect(sendMessage).toHaveBeenCalledWith({type:'RESUME_RUN',payload:{run_id:'paused-x-run'}});
  }finally{act(()=>root.unmount());vi.unstubAllGlobals();}
 });
}
