// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { expect, it, vi } from 'vitest';
import { DiagnosticsView, mergeDiagnosticRunRows } from './DiagnosticsView';
vi.mock('../../outbox', () => ({ defaultOutbox: { count: async () => 0 } }));

it('refreshes offline metrics when the parent Core connection recovers',async()=>{
  let online=false;
  const api={getStatus:async()=>online?{ok:true,data:{db:{status:'connected'}}}:{ok:false},getErrors:async()=>({ok:true,data:{items:[]}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[]}})} as any;
  const container=document.createElement('div');const root=createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
  try{
    await act(async()=>root.render(<DiagnosticsView {...{coreConnected:false} as any} api={api} runs={{}}/>));
    expect(container.textContent).toContain('Offline');online=true;
    await act(async()=>root.render(<DiagnosticsView {...{coreConnected:true} as any} api={api} runs={{}}/>));
    expect(container.textContent).not.toContain('Offline');
    expect(container.textContent).toContain('connected');
  }finally{act(()=>root.unmount());}
});

it('shows the latest completed Add-channel attempt instead of stale tracked success and keeps polling', async () => {
  const getDiagnostics=vi.fn(async()=>({ok:true,data:{active_runs:[],latest_runs:[{run_id:'new_add',source:'youtube',status:'failed'}]}}));
  const api={getDiagnostics,getStatus:async()=>({ok:true,data:{}}),getErrors:async()=>({ok:true,data:{items:[]}}),
    getRun:async(run_id:string)=>({ok:true,data:{run_id,status:run_id==='new_add'?'failed':'success',counts:{transcripts_failed:run_id==='new_add'?1:0}}})} as any;
  const container=document.createElement('div');const root=createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
  try{
    await act(async()=>root.render(<DiagnosticsView api={api} runs={{youtube:{run_id:'old_success',status:'success'}}}/>));
    expect(container.textContent).toContain('new_add');
    expect(container.textContent).toContain('Status: failed');
    expect(container.textContent).not.toContain('old_success');
    await act(async()=>{await new Promise(resolve=>setTimeout(resolve,2100));});
    expect(getDiagnostics.mock.calls.length).toBeGreaterThan(1);
  }finally{act(()=>root.unmount());}
});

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

it('uses real diagnostic metrics and does not report stale connected storage offline',async()=>{
 let online=true;
 const api={getStatus:async()=>online?{ok:true,data:{db:{status:'connected'}}}:{ok:false},getErrors:async()=>({ok:true,data:{items:[]}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[],disk_space:{free_bytes:1073741824,target_dir:'actual-data'},backup:{last_verified_at:'2026-10-11T00:00:00Z'}}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}} coreConnected={true}/>));
  expect(container.textContent).toContain('1.00 GB');expect(container.textContent).toContain('actual-data');expect(container.textContent).not.toContain('No verification recorded');
  online=false;await act(async()=>root.render(<DiagnosticsView api={api} runs={{}} coreConnected={false}/>));
  expect(container.textContent).toContain('Unavailable');expect(container.textContent).not.toContain('connected');
 }finally{act(()=>root.unmount());}
});

it('keeps indexing failures visible and permits recovery without recollecting source',async()=>{
 const retryMissingEmbeddings=vi.fn().mockResolvedValueOnce({ok:true,data:{total_backfilled:0,errors:['Tweet 101: model unavailable']}})
   .mockResolvedValueOnce({ok:true,data:{total_backfilled:1,errors:[]}});
 const onCoreReady=vi.fn(async()=>{});
 const api={retryMissingEmbeddings,getStatus:async()=>({ok:true,data:{}}),getErrors:async()=>({ok:true,data:{items:[]}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[]}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}} onCoreReady={onCoreReady}/>));
  const button=[...container.querySelectorAll('button')].find(b=>b.textContent==='Retry missing embeddings')!;
  await act(async()=>button.click());expect(container.textContent).toContain('Still unavailable: Tweet 101: model unavailable');
  await act(async()=>button.click());expect(container.textContent).toContain('Indexed 1 saved items. No indexing failures reported.');
  expect(onCoreReady).toHaveBeenCalledTimes(2);
 }finally{act(()=>root.unmount());}
});

it('labels repaired historical errors as resolved without rewriting the partial run',async()=>{
 const api={getStatus:async()=>({ok:true,data:{}}),getErrors:async()=>({ok:true,data:{items:[]}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[],latest_runs:[{run_id:'repaired',source:'x',status:'partial'}]}}),getRun:async()=>({ok:true,data:{status:'partial',errors:[{message:'Semantic indexing unavailable',resolved:true}]}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}}/>));
  expect(container.textContent).toContain('Status: partial');expect(container.textContent).toContain('Resolved: Semantic indexing unavailable');
 }finally{act(()=>root.unmount());}
});


it('shows standalone maintenance failures even without a run error', async () => {
 const api={getStatus:async()=>({ok:true,data:{}}),getErrors:async()=>({ok:true,data:{items:[]}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[],recent_errors:{from_errors_log:['[DAILY_BACKUP_FAILED] disk full | action: Free disk space']}}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}}/>));
  expect(container.textContent).toContain('[DAILY_BACKUP_FAILED] disk full');
  expect(container.textContent).toContain('Free disk space');
 }finally{act(()=>root.unmount());}
});

it('shows changing local activity before item counts and never mixes another run into the row',async()=>{
 let listener:(changes:any,area:string)=>void=()=>{};
 const activity={run_id:'live',stage:'Reading post',item_id:'101',updated_at:'2026-10-15T01:00:00Z'};
 vi.stubGlobal('chrome',{storage:{local:{get:async()=>({x_live_activity:activity})},onChanged:{addListener:(fn:any)=>{listener=fn;},removeListener:vi.fn()}}});
 const api={getStatus:async()=>({ok:true,data:{}}),getErrors:async()=>({ok:true,data:{items:[]}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[{run_id:'live',source:'x',status:'running'}]}}),getRun:async()=>({ok:true,data:{run_id:'live',status:'running',counts:{}}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}}/>));
  expect(container.textContent).toContain('Activity: Reading post');expect(container.textContent).toContain('Post: 101');expect(container.textContent).toContain('No item counts recorded yet.');
  await act(async()=>listener({x_live_activity:{newValue:{...activity,stage:'Committing capture'}}},'local'));
  expect(container.textContent).toContain('Activity: Committing capture');
  await act(async()=>listener({x_live_activity:{newValue:{...activity,run_id:'other',stage:'Another profile run'}}},'local'));
  expect(container.textContent).not.toContain('Another profile run');expect(container.textContent).not.toContain('Post: 101');
 }finally{act(()=>root.unmount());vi.unstubAllGlobals();}
});

it('retains Stop after a transient Diagnostics failure while showing unavailable receipts honestly',async()=>{
 let failed=false;
 const api={getStatus:async()=>({ok:true,data:{}}),getErrors:async()=>({ok:true,data:{items:[]}}),getDiagnostics:async()=>failed?{ok:false,error:{message:'Diagnostics temporarily busy'}}:{ok:true,data:{active_runs:[{run_id:'owned',source:'x',status:'running'}]}},getRun:async()=>failed?{ok:false,error:{message:'Receipt temporarily busy'}}:{ok:true,data:{run_id:'owned',source:'x',status:'running',counts:{saved:1}}}} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{x:{run_id:'owned',status:'running'}}}/>));
  expect(container.textContent).toContain('Stop this run');failed=true;
  await act(async()=>{await new Promise(resolve=>setTimeout(resolve,2150));});
  expect(container.textContent).toContain('Status: unavailable');expect(container.textContent).toContain('Stop this run');
 }finally{act(()=>root.unmount());}
});

it('clears reconciled durable Stop feedback only after the actual Core cancellation receipt',async()=>{
 let interrupted=false;
 vi.stubGlobal('chrome',{runtime:{sendMessage:(_:any,done:any)=>done({ok:false,error:{message:'Core unavailable'},data:{collector_stop_acknowledged:true,stop_intent_retained:true}})}});
 const row=()=>({run_id:'held',source:'x',status:interrupted?'interrupted':'paused',stop_reason:interrupted?'user_cancelled':null});
 const api={getStatus:async()=>({ok:true,data:{}}),getErrors:async()=>({ok:true,data:{items:[]}}),getDiagnostics:async()=>({ok:true,data:{active_runs:interrupted?[]:[row()],latest_runs:[row()]}}),getRun:async()=>({ok:true,data:row()})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{x:{run_id:'held',status:'paused'}}}/>));
  const stop=[...container.querySelectorAll('button')].find(b=>b.textContent==='Stop this run')!;
  await act(async()=>stop.click());expect(container.textContent).toContain('Stop is recorded in this browser');
  interrupted=true;await act(async()=>{await new Promise(resolve=>setTimeout(resolve,2150));});
  expect(container.textContent).toContain('Status: interrupted');expect(container.textContent).not.toContain('Stop is recorded in this browser');
 }finally{act(()=>root.unmount());vi.unstubAllGlobals();}
});

it('shows initial and changing browser emergency errors while Core is healthy',async()=>{
 let listener:(changes:any,area:string)=>void=()=>{};
 const remove=vi.fn();
 vi.stubGlobal('chrome',{storage:{local:{get:async()=>({emergency_error:{source:'worker',timestamp:'2026-10-15T20:00:00Z',message:'Active network report failed'}})},onChanged:{addListener:(fn:any)=>{listener=fn;},removeListener:remove}}});
 const api={getStatus:async()=>({ok:true,data:{}}),getErrors:async()=>({ok:true,data:{items:[]}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[]}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}}/>));
  expect(container.textContent).toContain('Active network report failed');
  await act(async()=>listener({emergency_error:{newValue:{source:'worker',timestamp:'2026-10-15T20:01:00Z',message:'New local failure'}}},'local'));
  expect(container.textContent).toContain('New local failure');expect(container.textContent).not.toContain('Active network report failed');
  await act(async()=>listener({emergency_error:{newValue:undefined}},'local'));
  expect(container.textContent).not.toContain('New local failure');
 }finally{act(()=>root.unmount());expect(remove).toHaveBeenCalledOnce();vi.unstubAllGlobals();}
});
