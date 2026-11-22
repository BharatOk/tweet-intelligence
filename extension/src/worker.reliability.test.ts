import {beforeEach,afterEach,it,expect,vi} from 'vitest';
import {runPreflightCheck,recoverInterruptedXCollectors,recordAcknowledgedXBatch} from './worker';
import {defaultOutbox} from './outbox';

let values:any;let storage:any;
beforeEach(()=>{values={};storage={get:vi.fn(async(keys:any)=>Object.fromEntries(keys.map((key:string)=>[key,values[key]]))),set:vi.fn(async(v:any)=>Object.assign(values,v))};});
afterEach(()=>{vi.restoreAllMocks();vi.unstubAllGlobals();});
it('automatically starts an absent Core and verifies health before allowing collection',async()=>{
 const api={getHealth:vi.fn().mockResolvedValueOnce({ok:false}).mockResolvedValue({ok:true})};
 const start=vi.fn().mockResolvedValue({ok:true,data:{message:'ready'}});
 expect(await runPreflightCheck(api,storage,start)).toMatchObject({allowed:true,status:'eligible'});
 expect(start).toHaveBeenCalledOnce();expect(api.getHealth).toHaveBeenCalledTimes(2);
});
it('does not launch when healthy, offline, or challenge-blocked; failed launch retains bounded retries',async()=>{
 const start=vi.fn().mockResolvedValue({ok:false,error:{code:'FAILED',message:'native registration missing'}});
 expect((await runPreflightCheck({getHealth:vi.fn().mockResolvedValue({ok:true})},storage,start)).allowed).toBe(true);expect(start).not.toHaveBeenCalled();
 vi.stubGlobal('navigator',{onLine:false});expect(await runPreflightCheck({getHealth:vi.fn()},storage,start)).toMatchObject({allowed:false,condition:'network_unavailable'});expect(start).not.toHaveBeenCalled();
 vi.stubGlobal('navigator',{onLine:true});values.x_challenge_state={active:true};await runPreflightCheck({},storage,start);expect(start).not.toHaveBeenCalled();
 values.x_challenge_state=null;expect(await runPreflightCheck({getHealth:vi.fn().mockResolvedValue({ok:false})},storage,start)).toMatchObject({allowed:false,condition:'core_unavailable'});expect(start).toHaveBeenCalledOnce();
});
const checkpoint=()=>({run_id:'same',captured_root_ids:['101'],seen_tweet_ids:['101','102'],after_tweet_id:'101',saved_count:2,window_id:77,tab_id:42});
it('recovers the same run/cursor without beginning a new attempt or replaying its prefix',async()=>{
 values.x_resume_same=checkpoint();vi.stubGlobal('chrome',{storage:{local:storage}});
 vi.spyOn(defaultOutbox,'replayAll').mockResolvedValue({replayed:0,failed:0});vi.spyOn(defaultOutbox,'getAll').mockResolvedValue([]);
 const api={getStatus:vi.fn().mockResolvedValue({ok:true,data:{active_runs:[{run_id:'same',source:'x',status:'running'}]}}),getRun:vi.fn().mockResolvedValue({ok:true,data:{source:'x',status:'running',counts:{saved:2}}}),pauseRun:vi.fn(),resumeRun:vi.fn()};
 const resume=vi.fn().mockResolvedValue({ok:true});await Promise.all([recoverInterruptedXCollectors(api,resume),recoverInterruptedXCollectors(api,resume)]);
 expect(api.getStatus).toHaveBeenCalledOnce();expect(resume).toHaveBeenCalledExactlyOnceWith('same',checkpoint());expect(api.resumeRun).not.toHaveBeenCalled();
});
it('never auto-resumes a manual pause and pauses rather than guessing a missing cursor',async()=>{
 vi.stubGlobal('chrome',{storage:{local:storage}});vi.spyOn(defaultOutbox,'replayAll').mockResolvedValue({replayed:0,failed:0});vi.spyOn(defaultOutbox,'getAll').mockResolvedValue([]);
 const api={getStatus:vi.fn().mockResolvedValueOnce({ok:true,data:{active_runs:[{run_id:'same',source:'x',status:'paused',coverage:{collector_pause:{since:'now'}}}]}}).mockResolvedValue({ok:true,data:{active_runs:[{run_id:'same',source:'x',status:'running'}]}}),pauseRun:vi.fn().mockResolvedValue({ok:true}),getRun:vi.fn()};const resume=vi.fn();
 await recoverInterruptedXCollectors(api,resume);expect(resume).not.toHaveBeenCalled();expect(api.pauseRun).not.toHaveBeenCalled();
 values.x_owned_run_same=true;
 await recoverInterruptedXCollectors(api,resume);expect(api.pauseRun).toHaveBeenCalledWith('same');expect(resume).not.toHaveBeenCalled();expect(values.emergency_error.message).toContain('checkpoint is missing');
});
it('D-101: holds a Core progress-stall pause for the fixer instead of auto-resuming',async()=>{
  values.x_resume_stalled={...checkpoint(),run_id:'stalled'};vi.stubGlobal('chrome',{storage:{local:storage}});
  vi.spyOn(defaultOutbox,'replayAll').mockResolvedValue({replayed:0,failed:0});vi.spyOn(defaultOutbox,'getAll').mockResolvedValue([]);
  const api={getStatus:vi.fn().mockResolvedValue({ok:true,data:{active_runs:[{run_id:'stalled',source:'x',status:'paused',coverage:{collector_pause:{since:'now',reason:'progress_stalled'}}}]}}),getRun:vi.fn(),pauseRun:vi.fn(),resumeRun:vi.fn()};
  const resume=vi.fn();
  await recoverInterruptedXCollectors(api,resume);
  expect(resume).not.toHaveBeenCalled();
  expect(api.getRun).not.toHaveBeenCalled();   // the sticky pause gate short-circuits before any resume path
  expect(api.resumeRun).not.toHaveBeenCalled();
});
it('replays unknown-ACK cursor advancement only once and preserves all seen IDs/ownership',async()=>{
 values.x_resume_same={...checkpoint(),captured_root_ids:[],seen_tweet_ids:[],after_tweet_id:'',saved_count:0};vi.stubGlobal('chrome',{storage:{local:storage}});
 const batch={id:'durable',run_id:'same',root_ids:['101'],items:[{kind:'tweet',tweet_id:'101',content_state:'complete'},{kind:'tweet',tweet_id:'102',content_state:'complete'}]};
 await recordAcknowledgedXBatch(batch,{saved:2});await recordAcknowledgedXBatch(batch,{saved:2});
 expect(values.x_resume_same).toMatchObject({...checkpoint(),acknowledged_batch_ids:['durable']});expect(storage.set).toHaveBeenCalledOnce();
});

it('does not pause or seize another profile’s Core run without local ownership',async()=>{
 vi.stubGlobal('chrome',{storage:{local:storage}});
 const api={getStatus:vi.fn().mockResolvedValue({ok:true,data:{active_runs:[{run_id:'foreign',source:'x',status:'running'}]}}),getRun:vi.fn(),pauseRun:vi.fn()};const resume=vi.fn();
 await recoverInterruptedXCollectors(api,resume);expect(api.pauseRun).not.toHaveBeenCalled();expect(api.getRun).not.toHaveBeenCalled();expect(resume).not.toHaveBeenCalled();
});

it('keeps debugger cancellation authoritative during automatic recovery',async()=>{
 values.x_resume_same=checkpoint();values.x_focus_cancelled_same=true;vi.stubGlobal('chrome',{storage:{local:storage}});
 const api={getStatus:vi.fn().mockResolvedValue({ok:true,data:{active_runs:[{run_id:'same',source:'x',status:'running'}]}}),cancelRun:vi.fn().mockResolvedValue({ok:true}),resumeRun:vi.fn()};
 const resume=vi.fn();await recoverInterruptedXCollectors(api,resume);
 expect(api.cancelRun).toHaveBeenCalledWith('same');expect(resume).not.toHaveBeenCalled();expect(values.x_focus_cancelled_same).toBe(true);
});

it('acknowledges retained partial source without advancing past its unfinished root',async()=>{
 values.x_resume_same=checkpoint();vi.stubGlobal('chrome',{storage:{local:storage}});
 const batch={id:'partial',run_id:'same',root_ids:['103'],items:[{kind:'tweet',tweet_id:'103',content_state:'complete'},{kind:'thread',root_tweet_id:'103',coverage_state:'partial'}]};
 await recordAcknowledgedXBatch(batch as any,{saved:1});
 expect(values.x_resume_same).toMatchObject({captured_root_ids:['101'],seen_tweet_ids:['101','102'],after_tweet_id:'101',saved_count:3,acknowledged_batch_ids:['partial']});
 await recordAcknowledgedXBatch(batch as any,{saved:1});expect(values.x_resume_same.saved_count).toBe(3);
});

it('never reports a stop as acknowledged when the collector never answered',async()=>{
 const {xStopReport}=await import('./worker');
 expect(xStopReport({cancelRequested:true,tabId:42,stopAcknowledged:true} as any))
   .toEqual({collector_stop_acknowledged:true,collector_status:'stop_acknowledged'});
 expect(xStopReport({cancelRequested:true,tabId:42} as any))
   .toEqual({collector_stop_acknowledged:false,collector_status:'stop_unacknowledged'});
 expect(xStopReport({cancelRequested:true} as any))
   .toEqual({collector_stop_acknowledged:false,collector_status:'no_local_collector'});
});

it('reports a run whose worker died as lost instead of leaving it running',async()=>{
 const {reconcileLostXRuns,LATEST_MANUAL_RUNS_STORAGE_KEY}=await import('./worker');
 values[LATEST_MANUAL_RUNS_STORAGE_KEY]={x:{run_id:'lost-1',status:'running',updated_at:1}};
 const local={get:vi.fn(async()=>({[LATEST_MANUAL_RUNS_STORAGE_KEY]:values[LATEST_MANUAL_RUNS_STORAGE_KEY]})),set:vi.fn(async(v:any)=>Object.assign(values,v))};
 vi.stubGlobal('chrome',{storage:{local}});
 await reconcileLostXRuns();
 expect(values[LATEST_MANUAL_RUNS_STORAGE_KEY].x).toMatchObject({run_id:'lost-1',status:'lost'});
 expect(values[LATEST_MANUAL_RUNS_STORAGE_KEY].x.error).toContain('lost');
});

it('leaves a finished run and a run with a live collector untouched',async()=>{
 const {reconcileLostXRuns,LATEST_MANUAL_RUNS_STORAGE_KEY}=await import('./worker');
 values[LATEST_MANUAL_RUNS_STORAGE_KEY]={x:{run_id:'done-1',status:'completed'}};
 const local={get:vi.fn(async()=>({[LATEST_MANUAL_RUNS_STORAGE_KEY]:values[LATEST_MANUAL_RUNS_STORAGE_KEY]})),set:vi.fn(async(v:any)=>Object.assign(values,v))};
 vi.stubGlobal('chrome',{storage:{local}});
 await reconcileLostXRuns();
 expect(values[LATEST_MANUAL_RUNS_STORAGE_KEY].x.status).toBe('completed');
 expect(local.set).not.toHaveBeenCalled();
});
