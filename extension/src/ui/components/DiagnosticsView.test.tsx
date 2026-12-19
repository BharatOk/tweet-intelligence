// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { expect, it, vi } from 'vitest';
import { DiagnosticsView, mergeDiagnosticRunRows } from './DiagnosticsView';
vi.mock('../../outbox', () => ({ defaultOutbox: { count: vi.fn(async () => 0) } }));
import { defaultOutbox } from '../../outbox';

it('refreshes offline metrics when the parent Core connection recovers',async()=>{
  let online=false;
  const api={getStatus:async()=>online?{ok:true,data:{db:{status:'connected'}}}:{ok:false},getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[]}})} as any;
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
  const api={getDiagnostics,getStatus:async()=>({ok:true,data:{}}),getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),
    getRun:async(run_id:string)=>({ok:true,data:{run_id,status:run_id==='new_add'?'failed':'success',counts:{transcripts_failed:run_id==='new_add'?1:0}}})} as any;
  const container=document.createElement('div');const root=createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
  try{
    await act(async()=>root.render(<DiagnosticsView api={api} runs={{youtube:{run_id:'old_success',status:'success'}}}/>));
    expect(container.textContent).toContain('new_add');
    expect(container.textContent).toContain('Status: failed');
    expect(container.textContent).not.toContain('old_success');
    await act(async()=>{await new Promise(resolve=>setTimeout(resolve,2100));});
    // Wave 38: idle diagnostics (no active runs) backs off to 15s instead of hammering every 2s.
    expect(getDiagnostics.mock.calls.length).toBe(1);
  }finally{act(()=>root.unmount());}
});

it('filters the error log by source and shows an honest recorded count', async () => {
  const getErrorLog = vi.fn(async (source?: 'x'|'youtube') => ({
    ok: true, data: { items: source === 'youtube'
      ? [{ code: 'CAPTIONS_DISABLED', message: 'youtube failure', source: 'youtube', resolved: false }]
      : [{ code: 'X_CAPTURE_FAILED', message: 'x failure', source: 'x', resolved: false }],
      total: source === 'youtube' ? 1693 : 278, has_more: true, source },
  }));
  const api = { getStatus: async () => ({ ok: true, data: {} }),
    getErrorLog, getDiagnostics: async () => ({ ok: true, data: { active_runs: [] } }) } as any;
  const container = document.createElement('div'); const root = createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  try {
    await act(async () => root.render(<DiagnosticsView api={api} runs={{}} coreConnected={true} />));
    expect(container.querySelector('[aria-label="Filter error logs by source"]')).not.toBeNull();
    expect(container.textContent).toContain('278 recorded');   // 'all' initially -> 278
    expect(container.textContent).toContain('x failure');
    const youtube = [...container.querySelectorAll('button')].find(b => b.textContent === 'YouTube')!;
    await act(async () => youtube.dispatchEvent(new MouseEvent('click', { bubbles: true })));
    expect(getErrorLog).toHaveBeenCalledWith('youtube');
    expect(container.textContent).toContain('1693 recorded');
    expect(container.textContent).toContain('youtube failure');
    expect(container.textContent).toContain('showing most recent');
  } finally { act(() => root.unmount()); }
});

it('keeps Stop available for an active paused run', () => {
  expect(mergeDiagnosticRunRows([{run_id:'held',source:'x',status:'paused'}] as any,{})).toEqual([{run_id:'held',source:'x',active:true}]);
  expect(mergeDiagnosticRunRows([],{x:{run_id:'old',status:'interrupted'}})[0].active).toBe(false);
});

it('wave38: fetches tracked receipts concurrently with Promise.all and caches terminal runs', async () => {
  const getRun = vi.fn(async (run_id: string) => ({ ok: true, data: { run_id, status: 'interrupted', counts: {} } }));
  const api = {
    getStatus: async () => ({ ok: true, data: {} }),
    getErrorLog: async () => ({ ok: true, data: { items: [], total: 0, has_more: false, source: 'all' } }),
    getDiagnostics: async () => ({ ok: true, data: { active_runs: [] } }),
    getRun,
  } as any;
  const container = document.createElement('div');
  const root = createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  try {
    await act(async () => {
      root.render(<DiagnosticsView api={api} runs={{ x: { run_id: 'x' }, youtube: { run_id: 'youtube' } }} />);
    });
    expect(getRun).toHaveBeenCalledTimes(2);
    const checkBtn = [...container.querySelectorAll('button')].find(b => b.textContent?.includes('Check Status'))!;
    await act(async () => checkBtn.click());
    // Terminal runs are cached and not re-fetched on subsequent refreshes.
    expect(getRun).toHaveBeenCalledTimes(2);
  } finally { act(() => root.unmount()); }
});

it('refreshes shared connection and tracked receipts immediately after a verified start', async () => {
  let online = false;
  const onCoreReady = vi.fn(async () => {});
  const api = {
    getStatus: async () => online ? { ok: true, data: {} } : { ok: false },
    getErrorLog: async () => ({ ok: true, data: { items: [], total: 0, has_more: false, source: 'all' } }),
    wakeBackend: async () => { online = true; return true; },
    getHealth: async () => ({ ok: online }),
    getDiagnostics: async () => ({ ok: true, data: { active_runs: [] } }),
    getRun: vi.fn(async () => online ? { ok: true, data: { run_id: 'tracked', status: 'interrupted', counts: {} } } : { ok: false, error: { message: 'offline' } }),
  } as any;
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
 const api={getStatus:async()=>online?{ok:true,data:{db:{status:'connected'}}}:{ok:false},getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[],disk_space:{free_bytes:1073741824,target_dir:'actual-data'},backup:{last_verified_at:'2026-10-11T00:00:00Z'}}})} as any;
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
 const api={retryMissingEmbeddings,getStatus:async()=>({ok:true,data:{}}),getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[]}})} as any;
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
 const api={getStatus:async()=>({ok:true,data:{}}),getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[],latest_runs:[{run_id:'repaired',source:'x',status:'partial'}]}}),getRun:async()=>({ok:true,data:{status:'partial',errors:[{message:'Semantic indexing unavailable',resolved:true}]}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}}/>));
  expect(container.textContent).toContain('Status: partial');expect(container.textContent).toContain('Resolved: Semantic indexing unavailable');
 }finally{act(()=>root.unmount());}
});


it('shows standalone maintenance failures even without a run error', async () => {
 const api={getStatus:async()=>({ok:true,data:{}}),getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[],recent_errors:{from_errors_log:['[DAILY_BACKUP_FAILED] disk full | action: Free disk space']}}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}}/>));
  expect(container.textContent).toContain('[DAILY_BACKUP_FAILED] disk full');
  expect(container.textContent).toContain('Free disk space');
 }finally{act(()=>root.unmount());}
});

it('shows changing local activity before item counts and never mixes another run into the row',async()=>{
 const activity={run_id:'live',stage:'Reading post',item_id:'101',updated_at:'2026-10-15T01:00:00Z'};
 localStorage.setItem('x_live_activity',JSON.stringify(activity));
 const api={getStatus:async()=>({ok:true,data:{}}),getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[{run_id:'live',source:'x',status:'running'}]}}),getRun:async()=>({ok:true,data:{run_id:'live',status:'running',counts:{}}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}}/>));
  expect(container.textContent).toContain('Activity: Reading post');expect(container.textContent).toContain('Post: 101');expect(container.textContent).toContain('No item counts recorded yet.');
  await act(async()=>{localStorage.setItem('x_live_activity',JSON.stringify({...activity,stage:'Committing capture'}));window.dispatchEvent(new StorageEvent('storage',{key:'x_live_activity'}));});
  expect(container.textContent).toContain('Activity: Committing capture');
  await act(async()=>{localStorage.setItem('x_live_activity',JSON.stringify({...activity,run_id:'other',stage:'Another profile run'}));window.dispatchEvent(new StorageEvent('storage',{key:'x_live_activity'}));});
  expect(container.textContent).not.toContain('Another profile run');expect(container.textContent).not.toContain('Post: 101');
 }finally{act(()=>root.unmount());localStorage.removeItem('x_live_activity');}
});

it('retains Stop after a transient Diagnostics failure while showing unavailable receipts honestly',async()=>{
 let failed=false;
 const api={getStatus:async()=>({ok:true,data:{}}),getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>failed?{ok:false,error:{message:'Diagnostics temporarily busy'}}:{ok:true,data:{active_runs:[{run_id:'owned',source:'x',status:'running'}]}},getRun:async()=>failed?{ok:false,error:{message:'Receipt temporarily busy'}}:{ok:true,data:{run_id:'owned',source:'x',status:'running',counts:{saved:1}}}} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{x:{run_id:'owned',status:'running'}}}/>));
  expect(container.textContent).toContain('Stop this run');failed=true;
  await act(async()=>{await new Promise(resolve=>setTimeout(resolve,2150));});
  expect(container.textContent).toContain('Status: unavailable');expect(container.textContent).toContain('Stop this run');
 }finally{act(()=>root.unmount());}
});

it('keeps Stop visible after a failed Core cancellation and drops it once the run is interrupted',async()=>{
 let interrupted=false;
 const cancelRun=vi.fn(async()=>({ok:false,error:{message:'Core unavailable'}}));
 const row=()=>({run_id:'held',source:'x',status:interrupted?'interrupted':'paused',stop_reason:interrupted?'user_cancelled':null});
 const api={getStatus:async()=>({ok:true,data:{}}),getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:interrupted?[]:[row()],latest_runs:[row()]}}),getRun:async()=>({ok:true,data:row()}),cancelRun} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{x:{run_id:'held',status:'paused'}}}/>));
  const stop=[...container.querySelectorAll('button')].find(b=>b.textContent==='Stop this run')!;
  await act(async()=>stop.click());
  expect(cancelRun).toHaveBeenCalledWith('held');
  expect(container.textContent).toContain('Core unavailable');
  expect(container.textContent).toContain('Stop this run');
  interrupted=true;await act(async()=>{await new Promise(resolve=>setTimeout(resolve,2150));});
  expect(container.textContent).toContain('Status: interrupted');
  expect(container.textContent).not.toContain('Stop this run');
 }finally{act(()=>root.unmount());}
});

it('shows initial and changing browser emergency errors while Core is healthy',async()=>{
 const remove=vi.spyOn(window,'removeEventListener');
 localStorage.setItem('emergency_error',JSON.stringify({source:'worker',timestamp:'2026-10-15T20:00:00Z',message:'Active network report failed'}));
 const api={getStatus:async()=>({ok:true,data:{}}),getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[]}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}}/>));
  expect(container.textContent).toContain('Active network report failed');
  await act(async()=>{localStorage.setItem('emergency_error',JSON.stringify({source:'worker',timestamp:'2026-10-15T20:01:00Z',message:'New local failure'}));window.dispatchEvent(new StorageEvent('storage',{key:'emergency_error'}));});
  expect(container.textContent).toContain('New local failure');expect(container.textContent).not.toContain('Active network report failed');
  await act(async()=>{localStorage.removeItem('emergency_error');window.dispatchEvent(new StorageEvent('storage',{key:'emergency_error'}));});
  expect(container.textContent).not.toContain('New local failure');
 }finally{act(()=>root.unmount());expect(remove).toHaveBeenCalledWith('storage',expect.any(Function));remove.mockRestore();localStorage.removeItem('emergency_error');}
});

it('separates a local outbox failure from successful status and error reads',async()=>{
 vi.mocked(defaultOutbox.count).mockRejectedValueOnce(new Error('IndexedDB unavailable'));
 const api={getStatus:async()=>({ok:true,data:{db:{status:'connected'}}}),getErrorLog:async()=>({ok:true,data:{items:[{code:'PRESERVED_ERROR',message:'Known acquisition failure'}],total:1,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[]}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}}/>));
  expect(container.textContent).toContain('Connected');expect(container.textContent).toContain('Known acquisition failure');
  const queue=[...container.querySelectorAll('.ti-card')].find(e=>e.textContent?.includes('IndexedDB Outbox Queue'))!;
  expect(queue.textContent).toContain('Unavailable');expect(queue.textContent).not.toContain('No queued batches');
  expect(container.textContent).not.toContain('Start backend');
 }finally{act(()=>root.unmount());}
});
it('shows successful server reads while a local queue read is still pending',async()=>{
 let complete!:(count:number)=>void;vi.mocked(defaultOutbox.count).mockImplementationOnce(()=>new Promise(resolve=>{complete=resolve;}));
 const api={getStatus:async()=>({ok:true,data:{db:{status:'connected'}}}),getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[]}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}}/>));
  expect(container.textContent).toContain('Connected');expect(container.textContent).not.toContain('No queued batches');
  expect([...container.querySelectorAll('button')].find(b=>b.textContent==='Check Status')!.disabled).toBe(false);
 }finally{await act(async()=>complete(0));act(()=>root.unmount());}
});
it('does not disguise an error-log read failure as an empty error log or lost connection',async()=>{
 let fail=true;const api={getStatus:async()=>({ok:true,data:{}}),getErrorLog:async()=>{if(fail)throw new Error('Error read unavailable');return {ok:true,data:{items:[],total:0,has_more:false,source:'all'}};},getDiagnostics:async()=>({ok:true,data:{active_runs:[]}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}}/>));
  expect(container.textContent).toContain('Connected');expect(container.textContent).toContain('Recent run errors unavailable');expect(container.textContent).not.toContain('No recent run errors.');
  fail=false;await act(async()=>[...container.querySelectorAll('button')].find(b=>b.textContent==='Check Status')!.click());
  expect(container.textContent).toContain('No recent run errors.');expect(container.textContent).not.toContain('Recent run errors unavailable');
 }finally{act(()=>root.unmount());}
});

it('rejects an older offline result after a newer connection check succeeds',async()=>{
 let oldDone!:(value:any)=>void;
 const getStatus=vi.fn().mockImplementationOnce(()=>new Promise(resolve=>{oldDone=resolve;})).mockResolvedValue({ok:true,data:{db:{status:'connected'}}});
 const api={getStatus,getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[]}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}} coreConnected={false}/>));
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}} coreConnected={true}/>));
  expect(container.textContent).toContain('Connected');
  await act(async()=>oldDone({ok:false}));
  expect(container.textContent).toContain('Connected');expect(container.textContent).not.toContain('Start backend');
 }finally{act(()=>root.unmount());}
});
it('exports unknown local queue truthfully and clears only its recovered error',async()=>{
 vi.mocked(defaultOutbox.count).mockRejectedValueOnce(new Error('IndexedDB unavailable'));
 let report:any;
 const OriginalURL=URL;
 vi.stubGlobal('URL',class extends OriginalURL{static createObjectURL=vi.fn(()=> 'blob:diagnostics');static revokeObjectURL=vi.fn();});
 vi.stubGlobal('Blob',class{constructor(parts:any[]){report=JSON.parse(parts[0]);}});
 const click=vi.spyOn(HTMLAnchorElement.prototype,'click').mockImplementation(()=>{});
 const api={getStatus:async()=>({ok:true,data:{}}),getErrorLog:async()=>({ok:false,error:{message:'Error reader unavailable'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[]}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{}}/>));
  const button=(text:string)=>[...container.querySelectorAll('button')].find(b=>b.textContent===text)!;
  await act(async()=>button('Export diagnostics').click());
  expect(report).toMatchObject({core_online:true,outbox_pending_count:null,outbox_read_error:'Local queued-delivery count unavailable.',recent_errors_read_error:'Error reader unavailable'});
  vi.mocked(defaultOutbox.count).mockResolvedValueOnce(3);
  await act(async()=>button('Check Status').click());
  await act(async()=>button('Export diagnostics').click());
  expect(report).toMatchObject({core_online:true,outbox_pending_count:3,outbox_read_error:null,recent_errors_read_error:'Error reader unavailable'});
 }finally{act(()=>root.unmount());click.mockRestore();vi.unstubAllGlobals();}
});

it.each(['running', 'paused'])('does not resurrect a superseded tracked %s run after an authoritative response', async (status) => {
 const getRun=vi.fn(async(run_id:string)=>({ok:true,data:{run_id,status:'failed',counts:{transcripts_failed:1}}}));
 const api={getStatus:async()=>({ok:true,data:{}}),getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[],latest_runs:[{run_id:'new_attempt',source:'youtube',status:'failed'}]}}),getRun} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{youtube:{run_id:'old_tracked',status}}}/>));
  expect(container.textContent).toContain('new_attempt');
  expect(container.textContent).not.toContain('old_tracked');
  expect(container.textContent).not.toContain('Stop this run');
  expect(getRun).not.toHaveBeenCalledWith('old_tracked');
 }finally{act(()=>root.unmount());}
});

it('preserves a genuinely active older hold alongside a newer source receipt', async()=>{
 const held={run_id:'real_hold',source:'youtube',status:'paused'};
 const api={getStatus:async()=>({ok:true,data:{}}),getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>({ok:true,data:{active_runs:[held],latest_runs:[{run_id:'new_attempt',source:'youtube',status:'failed'}]}}),getRun:async(run_id:string)=>({ok:true,data:run_id==='real_hold'?held:{run_id,status:'failed'}})} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{youtube:{run_id:'real_hold',status:'paused'}}}/>));
  expect(container.textContent).toContain('real_hold');expect(container.textContent).toContain('new_attempt');
  expect(container.textContent).toContain('Status: paused');expect(container.textContent).toContain('Stop this run');
 }finally{act(()=>root.unmount());}
});

it('does not restore a superseded cached run when the verified owner later becomes unreachable', async()=>{
 let unreachable=false;
 const api={getStatus:async()=>unreachable?{ok:false}:{ok:true,data:{}},getErrorLog:async()=>({ok:true,data:{items:[],total:0,has_more:false,source:'all'}}),getDiagnostics:async()=>unreachable?{ok:false,error:{message:'connection lost'}}:{ok:true,data:{active_runs:[],latest_runs:[{run_id:'latest',source:'youtube',status:'failed'}]}},getRun:async(run_id:string)=>unreachable?{ok:false,error:{message:'connection lost'}}:{ok:true,data:{run_id,status:'failed'}}} as any;
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<DiagnosticsView api={api} runs={{youtube:{run_id:'superseded',status:'running'}}}/>));
  expect(container.textContent).not.toContain('superseded');
  unreachable=true;await act(async()=>{[...container.querySelectorAll('button')].find(b=>b.textContent?.includes('Check Status'))!.click();});
  expect(container.textContent).toContain('connection lost');expect(container.textContent).toContain('latest');
  expect(container.textContent).not.toContain('superseded');expect(container.textContent).not.toContain('Stop this run');
 }finally{act(()=>root.unmount());}
});

it('wave58: routes LLM/Media/Core filters via facet and surfaces media & health badges', async () => {
  const getErrorLog = vi.fn(async () => ({ ok: true, data: { items: [], total: 0, has_more: false } }));
  const api = {
    getStatus: async () => ({ ok: true, data: { db: { status: 'connected', path: 'data/ti.sqlite' } } }),
    getErrorLog,
    getDiagnostics: async () => ({
      ok: true,
      data: {
        active_runs: [],
        embed_ready: false,
        disk_space: { free_bytes: 512 * 1024 * 1024, target_dir: 'data', status: 'low' },
        backup: { last_verified_at: '2026-12-01T00:00:00Z', stale: true, age_hours: 72 },
        media: { total: 100, downloaded: 80, processed: 60, pending_download: 20, pending_vision: 15, failed: 5 },
      },
    }),
  } as any;
  const container = document.createElement('div');
  const root = createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  try {
    await act(async () => root.render(<DiagnosticsView api={api} runs={{}} coreConnected={true} />));
    expect(container.textContent).toContain('X Media & Vision');
    expect(container.textContent).toContain('60 / 100');
    expect(container.textContent).toContain('80 downloaded');
    expect(container.textContent).toContain('20 pending download');
    expect(container.textContent).toContain('15 pending vision');
    expect(container.textContent).toContain('5 failed');
    expect(container.textContent).toContain('Backup stale');
    expect(container.textContent).toContain('Low disk space');
    expect(container.textContent).toContain('Embeddings not ready');

    for (const [label, facet] of [['LLM', 'llm'], ['Media', 'media'], ['Core', 'core']] as const) {
      const btn = [...container.querySelectorAll('button')].find(b => b.textContent === label)!;
      await act(async () => btn.dispatchEvent(new MouseEvent('click', { bubbles: true })));
      expect(getErrorLog).toHaveBeenCalledWith(undefined, 100, 20, { facet });
    }
  } finally {
    act(() => root.unmount());
  }
});

it('wave109: surfaces Disk space warning for warn and Disk space unknown + Unavailable for unknown', async () => {
  for (const [status, badge, expectSize] of [
    ['warn', 'Disk space warning', '2.00 GB'],
    ['unknown', 'Disk space unknown', 'Unavailable'],
  ] as const) {
    const api = {
      getStatus: async () => ({ ok: true, data: { db: { status: 'connected', path: 'data/ti.sqlite' } } }),
      getErrorLog: vi.fn(async () => ({ ok: true, data: { items: [], total: 0, has_more: false } })),
      getDiagnostics: async () => ({
        ok: true,
        data: {
          active_runs: [],
          embed_ready: true,
          disk_space: { free_bytes: status === 'warn' ? 2 * 1024 * 1024 * 1024 : 0, target_dir: 'data', status },
        },
      }),
    } as any;
    const container = document.createElement('div');
    const root = createRoot(container);
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    try {
      await act(async () => root.render(<DiagnosticsView api={api} runs={{}} coreConnected={true} />));
      expect(container.textContent).toContain(badge);
      expect(container.textContent).toContain(expectSize);
      if (status === 'unknown') {
        expect(container.textContent).not.toContain('0 B');
      }
    } finally {
      act(() => root.unmount());
    }
  }
});
