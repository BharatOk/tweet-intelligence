import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { handleMessage, runScheduledXCheck, sendXCollectionMessageWithRecovery, drainPendingXMisses, drainPendingXCaptureErrors, shouldPollStatusOnAlarm, X_PENDING_CAPTURE_ERRORS_KEY } from './worker';
import { defaultApiClient } from './api';
import { defaultOutbox } from './outbox';
import { X_PENDING_CAPTURE_MISSES_KEY } from './messages';

describe('X content-script dispatch recovery', () => {
  it.each([undefined, null, {}, {ok:'false'}, {ok:false}])('rejects a missing or malformed collection response without a duplicate dispatch (%j)', async response => {
    const api = {tabs:{sendMessage:vi.fn().mockResolvedValue(response)},scripting:{executeScript:vi.fn()}};
    await expect(sendXCollectionMessageWithRecovery(api,42,{type:'START_X_COLLECTION'})).rejects.toThrow('X_DISPATCH_RESPONSE_MALFORMED');
    expect(api.tabs.sendMessage).toHaveBeenCalledOnce();
    expect(api.scripting.executeScript).not.toHaveBeenCalled();
  });
  it('identifies malformed recovery responses at retry_send', async () => {
    const api = {tabs:{sendMessage:vi.fn().mockRejectedValueOnce(new Error('Receiving end does not exist.')).mockResolvedValueOnce(undefined)},scripting:{executeScript:vi.fn().mockResolvedValue([])}};
    await expect(sendXCollectionMessageWithRecovery(api,42,{type:'START_X_COLLECTION'})).rejects.toThrow('retry_send (X_DISPATCH_RESPONSE_MALFORMED)');
    expect(api.tabs.sendMessage).toHaveBeenCalledTimes(2);
  });

  it('reports when the receiver is still missing after content-script injection', async () => {
    const missingReceiver = new Error('Could not establish connection to https://x.com/home?token=secret. Receiving end does not exist.');
    const api = {
      tabs: { sendMessage: vi.fn().mockRejectedValue(missingReceiver) },
      scripting: { executeScript: vi.fn().mockResolvedValue([]) },
    };

    let errorMessage = '';
    try {
      await sendXCollectionMessageWithRecovery(api, 42, { type: 'START_X_COLLECTION' });
    } catch (error: any) {
      errorMessage = error.message;
    }
    expect(errorMessage).toBe('X collection dispatch failed at retry_send (X_DISPATCH_RETRY_SEND_FAILED).');
    expect(errorMessage).not.toContain('secret');
    expect(api.scripting.executeScript).toHaveBeenCalledWith({ target: { tabId: 42 }, files: ['content_x.js'] });
    expect(api.tabs.sendMessage).toHaveBeenCalledTimes(2);
  });

  it('reports an injection failure separately from retry delivery', async () => {
    const api = {
      tabs: { sendMessage: vi.fn().mockRejectedValue(new Error('Receiving end does not exist.')) },
      scripting: { executeScript: vi.fn().mockRejectedValue(new Error('Injection failed at https://x.com/home?token=secret.')) },
    };

    let errorMessage = '';
    try {
      await sendXCollectionMessageWithRecovery(api, 42, { type: 'START_X_COLLECTION' });
    } catch (error: any) {
      errorMessage = error.message;
    }
    expect(errorMessage).toBe('X collection dispatch failed at inject_content_script (X_DISPATCH_INJECTION_FAILED).');
    expect(errorMessage).not.toContain('secret');
    expect(api.tabs.sendMessage).toHaveBeenCalledTimes(1);
  });

  it('does not retain query values from browser dispatch exceptions', async () => {
    const api = {
      tabs: { sendMessage: vi.fn().mockRejectedValue(new Error('Could not establish connection at https://x.com/home?token=secret.')) },
      scripting: { executeScript: vi.fn().mockResolvedValue([]) },
    };

    let errorMessage = '';
    try {
      await sendXCollectionMessageWithRecovery(api, 42, { type: 'START_X_COLLECTION' });
    } catch (error: any) {
      errorMessage = error.message;
    }
    expect(errorMessage).toBe('X collection dispatch failed at initial_send (X_DISPATCH_INITIAL_SEND_FAILED).');
    expect(errorMessage).not.toContain('secret');
  });
});

describe('X run background focus integration', () => {
  let api: any;
  let detachListener: (source: any) => void;
  let finish: any;
  beforeEach(() => {
    api = {
      windows: { getLastFocused:vi.fn().mockResolvedValue({id:900,type:'normal'}), create: vi.fn().mockResolvedValue({ id: 900, tabs: [{ id: 42, url: 'https://x.com/notifications' }] }), remove: vi.fn().mockResolvedValue(undefined) },
      tabs: {
        create:vi.fn(async()=>({id:42,windowId:900,url:'https://x.com/notifications'})),
        query: vi.fn().mockResolvedValue([{ id: 42, url: 'https://x.com/i/timeline', active: false }]),
        get: vi.fn(async (id: number) => ({ id, windowId: 900, status: 'complete', url: 'https://x.com/i/timeline', active: false })),
        update: vi.fn(), remove: vi.fn().mockResolvedValue(undefined),
        sendMessage: vi.fn(async (_id, message) => message.type === 'START_X_COLLECTION'
          ? { ok: true, totalSaved: 1, totalTimelineItems: 1 }
          : { ok: true, data: { stopped: true } }),
        onUpdated: { addListener: vi.fn(), removeListener: vi.fn() },
        onRemoved: { addListener: vi.fn(), removeListener: vi.fn() },
      },
      debugger: {
        attach: vi.fn().mockResolvedValue(undefined), sendCommand: vi.fn().mockResolvedValue(undefined),
        detach: vi.fn().mockResolvedValue(undefined),
        onDetach: { addListener: vi.fn(fn => { detachListener = fn; }), removeListener: vi.fn() },
      },
      storage: { local: { get: vi.fn().mockResolvedValue({}), set: vi.fn().mockResolvedValue(undefined), remove: vi.fn().mockResolvedValue(undefined) } },
    };
    vi.stubGlobal('chrome', api);
    vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({ ok: true, data: { run_id: 'focus-run', status: 'running' } } as any);
    vi.spyOn(defaultApiClient, 'getXCheckpoints').mockResolvedValue({ok:true,data:{checkpoints:[],total:0}});
    vi.spyOn(defaultApiClient, 'getXCapturedIds').mockResolvedValue({ok:true,data:{ids:[],total:0}});
    vi.spyOn(defaultApiClient, 'getSettings').mockResolvedValue({ ok: true, data: { x: { expected_account: '@OverTimeBharat', max_posts_per_run: 220 } } } as any);
    vi.spyOn(defaultApiClient,'reportXCaptureError').mockResolvedValue({ok:true,data:{}});
    finish = vi.spyOn(defaultApiClient, 'finishXRun').mockResolvedValue({ ok: true, data: {status: 'success'} } as any);
  });
  afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); });

  const unownedSenders = [
    ['foreign extension', {id:'foreign',frameId:0,url:'https://x.com/i/timeline',tab:{id:42,windowId:900,url:'https://x.com/i/timeline'}}],
    ['unowned tab', {id:'extension',frameId:0,url:'https://x.com/i/timeline',tab:{id:999,windowId:900,url:'https://x.com/i/timeline'}}],
    ['child frame', {id:'extension',frameId:1,url:'https://x.com/i/timeline',tab:{id:42,windowId:900,url:'https://x.com/i/timeline'}}],
    ['wrong window', {id:'extension',frameId:0,url:'https://x.com/i/timeline',tab:{id:42,windowId:901,url:'https://x.com/i/timeline'}}],
    ['foreign origin', {id:'extension',frameId:0,url:'https://example.org/',tab:{id:42,windowId:900,url:'https://example.org/'}}],
    ['missing sender', {}],
  ] as const;
  it.each(unownedSenders.flatMap(([label,sender])=>['X_BATCH','X_CAPTURE_ERROR','EXTRACT_X_DETAIL'].map(type=>[label,type,sender] as const)))
    ('binds runtime capture requests before side effects (%s %s)', async (_label,type,sender)=>{
      let complete:(value:any)=>void=()=>{};
      api.runtime={id:'extension'};
      api.tabs.sendMessage.mockImplementation(async(_id:number,message:any)=>message.type==='START_X_COLLECTION'
        ?new Promise(resolve=>{complete=resolve;}):{ok:true,data:{stopped:true}});
      const add=vi.spyOn(defaultOutbox,'add').mockResolvedValue('must-not-queue');
      vi.spyOn(defaultOutbox,'remove').mockResolvedValue();
      const post=vi.spyOn(defaultApiClient,'postBatches').mockResolvedValue({ok:true,data:{accepted:1,saved:1}});
      const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
      await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
      try{
        const result=await handleMessage({type:type as any,payload:{run_id:'focus-run',root_ids:['101'],
          records:[{kind:'tweet',tweet_id:'101',raw_text:'Complete source'}],code:'X_CAPTURE_FAILED',message:'Foreign error',
          tweet_id:'101',status_url:'https://x.com/a/status/101'}},sender);
        expect(result).toMatchObject({ok:false,error:{code:'UNTRUSTED_X_SOURCE'}});
        expect(add).not.toHaveBeenCalled();expect(post).not.toHaveBeenCalled();
        expect(defaultApiClient.reportXCaptureError).not.toHaveBeenCalled();
        expect(api.tabs.create).toHaveBeenCalledTimes(1);
      }finally{complete({ok:true,totalSaved:0,totalTimelineItems:0});await run;}
    });

  it('accepts owned runtime extraction/recursive quotes/error and checkpoints the acknowledged root',async()=>{
    let complete:(value:any)=>void=()=>{};
    let detailUrl='https://x.com/a/status/101';
    const values:Record<string,any>={};
    api.runtime={id:'extension'};
    api.storage.local.get.mockImplementation(async(keys:any)=>Object.fromEntries((Array.isArray(keys)?keys:[keys]).map(key=>[key,values[key]])));
    api.storage.local.set.mockImplementation(async(value:any)=>{Object.assign(values,value);});
    api.tabs.create.mockImplementation(async(options:any)=>{
      if(options.url==='https://x.com/notifications')return {id:42,windowId:900};
      detailUrl=options.url;return {id:91,windowId:900};
    });
    api.tabs.get.mockImplementation(async(id:number)=>({id,windowId:900,status:'complete',url:id===42?'https://x.com/i/timeline':detailUrl}));
    api.tabs.sendMessage.mockImplementation(async(_id:number,message:any)=>{
      if(message.type==='START_X_COLLECTION')return new Promise(resolve=>{complete=resolve;});
      if(message.type==='NAVIGATE_X_DETAIL'){detailUrl=message.payload.status_url;return {ok:true};}
      if(message.type==='EXTRACT_X_DETAIL')return {ok:true,data:{record:{kind:'tweet',tweet_id:message.payload.tweet_id,
        content_state:'complete',clean_text:'Full source '+message.payload.tweet_id,
        ...(message.payload.tweet_id==='101'?{quote_tweet_id:'201',quoted_detail:{tweet_id:'201',status_url:'https://x.com/q/status/201',expect_thread:false}}:{})}}};
      return {ok:true,data:{stopped:true}};
    });
    const add=vi.spyOn(defaultOutbox,'add').mockResolvedValue('runtime-root');
    const remove=vi.spyOn(defaultOutbox,'remove').mockResolvedValue();
    vi.spyOn(defaultApiClient,'postBatches').mockResolvedValue({ok:true,data:{accepted:2,saved:2}});
    const sender={id:'extension',frameId:0,url:'https://x.com/i/timeline',tab:{id:42,windowId:900,url:'https://x.com/i/timeline'}};
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    try{
      const detail=await handleMessage({type:'EXTRACT_X_DETAIL',payload:{run_id:'focus-run',tweet_id:'101',status_url:'https://x.com/a/status/101'}},sender);
      expect(detail).toMatchObject({ok:true,data:{record:{tweet_id:'101',related_records:[{tweet_id:'201',clean_text:'Full source 201'}]}}});
      expect(await handleMessage({type:'X_CAPTURE_ERROR',payload:{run_id:'focus-run',code:'SOURCE_WARNING',message:'Retained warning'}},
        {...sender,url:detailUrl,tab:{id:91,windowId:900,url:detailUrl}})).toMatchObject({ok:true});
      expect(await handleMessage({type:'X_BATCH',payload:{run_id:'focus-run',records:[detail.data.record,...detail.data.record.related_records]}},sender)).toMatchObject({ok:true});
      expect(add).toHaveBeenCalledWith(expect.objectContaining({root_ids:['101']}));
      expect(values['x_resume_focus-run']).toMatchObject({captured_root_ids:['101'],seen_tweet_ids:['101','201'],saved_count:2,acknowledged_batch_ids:['runtime-root']});
      expect(remove).toHaveBeenCalledWith('runtime-root');
    }finally{complete({ok:true,totalSaved:2,totalTimelineItems:1});await run;}
  });

  it.each(['wrong','signed-out','unavailable','same'])('checks current X identity before releasing Resume (%s)',async state=>{
    api.tabs.sendMessage.mockImplementation(async (_id:number,message:any)=>{
      if(message.type==='START_X_COLLECTION')return new Promise(()=>{});
      if(message.type==='GET_X_ACCOUNT'){
        if(state==='unavailable')throw new Error('Account receiver unavailable');
        return {ok:true,data:state==='signed-out'?{loggedIn:false}:{loggedIn:true,handle:state==='wrong'?'@OtherAccount':'@OverTimeBharat'}};
      }
      return {ok:true,data:{paused:message.payload?.paused,stopped:true}};
    });
    vi.spyOn(defaultApiClient,'pauseRun').mockResolvedValue({ok:true,data:{status:'paused'}} as any);
    const resume=vi.spyOn(defaultApiClient,'resumeRun').mockResolvedValue({ok:true,data:{status:'running'}} as any);
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted'}} as any);
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    try{
      expect(await handleMessage({type:'PAUSE_RUN',payload:{run_id:'focus-run'}})).toMatchObject({ok:true});
      const response=await handleMessage({type:'RESUME_RUN',payload:{run_id:'focus-run'}});
      if(state==='same')expect(response).toMatchObject({ok:true});
      else{
        expect(response.ok).toBe(false);expect(resume).not.toHaveBeenCalled();
        expect(api.tabs.sendMessage.mock.calls.some(([,m]:any)=>m.type==='SET_X_COLLECTION_PAUSED'&&m.payload.paused===false)).toBe(false);
      }
    }finally{await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});await run;}
  });

  it.each(['resume','stop'])('retains an unqueued capture after IndexedDB quota failure until %s',async action=>{
    const stored:Record<string,any>={};
    api.storage.local.get.mockImplementation(async(keys:any)=>Object.fromEntries((Array.isArray(keys)?keys:[keys]).map(k=>[k,stored[k]])));
    api.storage.local.set.mockImplementation(async(value:any)=>{Object.assign(stored,value);});
    api.tabs.sendMessage.mockImplementation(async (_id:number,message:any)=>message.type==='START_X_COLLECTION'
      ? new Promise(()=>{}) : message.type==='GET_X_ACCOUNT' ? {ok:true,data:{loggedIn:true,handle:'@OverTimeBharat'}} : {ok:true,data:{paused:message.payload?.paused,stopped:true}});
    vi.spyOn(defaultApiClient,'pauseRun').mockResolvedValue({ok:true,data:{run_id:'focus-run',status:'paused'}} as any);
    vi.spyOn(defaultApiClient,'resumeRun').mockResolvedValue({ok:true,data:{run_id:'focus-run',status:'running'}} as any);
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted',stop_reason:'user_cancelled'}} as any);
    const add=vi.spyOn(defaultOutbox,'add').mockRejectedValueOnce(new DOMException('Origin quota exceeded','QuotaExceededError')).mockResolvedValue('quota-retry');
    const remove=vi.spyOn(defaultOutbox,'remove').mockResolvedValue();
    const post=vi.spyOn(defaultApiClient,'postBatches').mockResolvedValue({ok:true,data:{accepted:1,saved:0,updated:1}});
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    const records=[{kind:'tweet',tweet_id:'101',raw_text:'complete retained source'}];
    const delivery=handleMessage({type:'X_BATCH',payload:{run_id:'focus-run',root_ids:['101'],records}});
    // Attach immediately so the pre-fix rejection is reported by this assertion.
    const result=delivery.then(value=>value,error=>({ok:false,error:{code:'UNHANDLED',message:error.message}}));
    try{
      await vi.waitFor(()=>expect(defaultApiClient.pauseRun).toHaveBeenCalledWith('focus-run'));
      expect(post).not.toHaveBeenCalled();expect(remove).not.toHaveBeenCalled();expect(finish).not.toHaveBeenCalled();
      if(action==='resume'){
        await handleMessage({type:'RESUME_RUN',payload:{run_id:'focus-run'}});
        expect(await result).toMatchObject({ok:true,data:{updated:1}});
        expect(add).toHaveBeenCalledTimes(2);
        expect(add.mock.calls[0][0]).toEqual(add.mock.calls[1][0]);
        expect(post).toHaveBeenCalledExactlyOnceWith({run_id:'focus-run',records});
        expect(remove).toHaveBeenCalledWith('quota-retry');
      }else{
        await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});
        expect(await result).toMatchObject({ok:false,error:{code:'RUN_CANCELLED'}});
        expect(await result).not.toHaveProperty('data.queued',true);
        expect(add).toHaveBeenCalledOnce();expect(post).not.toHaveBeenCalled();
      }
    }finally{await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});await run;}
  });

  it.each(['resume','stop'])('holds the same queued delivery on low disk until %s',async action=>{
    const stored:Record<string,any>={};
    api.storage.local.get.mockImplementation(async(keys:any)=>Object.fromEntries((Array.isArray(keys)?keys:[keys]).map(k=>[k,stored[k]])));
    api.storage.local.set.mockImplementation(async(value:any)=>{Object.assign(stored,value);});
    api.tabs.sendMessage.mockImplementation(async (_id:number,message:any)=>message.type==='START_X_COLLECTION'
      ? new Promise(()=>{}) : message.type==='GET_X_ACCOUNT' ? {ok:true,data:{loggedIn:true,handle:'@OverTimeBharat'}} : {ok:true,data:{paused:message.payload?.paused,stopped:true}});
    vi.spyOn(defaultApiClient,'pauseRun').mockResolvedValue({ok:true,data:{run_id:'focus-run',status:'paused'}} as any);
    vi.spyOn(defaultApiClient,'resumeRun').mockResolvedValue({ok:true,data:{run_id:'focus-run',status:'running'}} as any);
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted',stop_reason:'user_cancelled'}} as any);
    vi.spyOn(defaultOutbox,'add').mockResolvedValue('held-disk');
    vi.spyOn(defaultOutbox,'markRejected').mockResolvedValue();
    const remove=vi.spyOn(defaultOutbox,'remove').mockResolvedValue();
    const post=vi.spyOn(defaultApiClient,'postBatches')
      .mockResolvedValueOnce({ok:false,error:{code:'LOW_DISK_SPACE',message:'Free at least 1 GiB',retryable:true}})
      .mockResolvedValue({ok:true,data:{accepted:1,saved:0,updated:1}});
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    const delivery=handleMessage({type:'X_BATCH',payload:{run_id:'focus-run',root_ids:['101'],records:[{kind:'tweet',tweet_id:'101'}]}});
    try{
      await vi.waitFor(()=>expect(defaultApiClient.pauseRun).toHaveBeenCalledWith('focus-run'));
      expect(remove).not.toHaveBeenCalled();expect(post).toHaveBeenCalledOnce();
      expect(finish).not.toHaveBeenCalled();
      if(action==='resume'){
        await handleMessage({type:'RESUME_RUN',payload:{run_id:'focus-run'}});
        expect(await delivery).toMatchObject({ok:true,data:{updated:1}});
        expect(defaultOutbox.add).toHaveBeenCalledOnce();expect(remove).toHaveBeenCalledWith('held-disk');
        expect(post).toHaveBeenCalledTimes(2);
      }else{
        await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});
        expect(await delivery).toMatchObject({ok:false,data:{queued:true}});
        expect(remove).not.toHaveBeenCalled();expect(post).toHaveBeenCalledOnce();
      }
    }finally{await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});await run;}
  });

  it.each([true,false])('keeps network-report failures only while the collector is active (terminal=%s)', async terminal => {
    let complete:(value:any)=>void=()=>{};
    let reportDone:(value:any)=>void=()=>{};
    api.tabs.sendMessage.mockImplementation(async (_id:number,message:any)=>message.type==='START_X_COLLECTION'
      ? new Promise(resolve=>{complete=resolve;}) : {ok:true,data:{stopped:true}});
    const report=vi.spyOn(defaultApiClient,'reportXNetwork').mockImplementation(()=>new Promise(resolve=>{reportDone=resolve;}));
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    api.runtime={id:'owned-extension'};
    await handleMessage({type:'X_NETWORK_STATE',payload:{run_id:'focus-run',offline:false}},{id:'owned-extension',frameId:0,url:'https://x.com/i/timeline',tab:{id:42,windowId:900,url:'https://x.com/i/timeline'}});
    await vi.waitFor(()=>expect(report).toHaveBeenCalled());
    if(terminal){complete({ok:true,totalSaved:1,totalTimelineItems:1});await run;}
    reportDone({ok:false,error:{code:'INVALID_RUN_STATE',message:'Network state requires a running X collector.'}});
    await new Promise(resolve=>setTimeout(resolve,10));
    const errors=api.storage.local.set.mock.calls.filter(([v]:any)=>v.emergency_error?.message?.includes('Could not persist network waiting'));
    expect(errors.length).toBe(terminal?0:1);
    if(!terminal){complete({ok:true,totalSaved:1,totalTimelineItems:1});await run;}
  });
  it.each(['interactive','loading','child-only'])('uses main-document readiness while X subresources remain loading (%s)', async state => {
    let onUpdate:(id:number,info:any)=>void=()=>{};
    api.tabs.get.mockImplementation(async(id:number)=>({id,windowId:900,status:'loading',url:'https://x.com/notifications'}));
    api.tabs.onUpdated.addListener=vi.fn(fn=>{onUpdate=fn;});
    api.tabs.onRemoved={addListener:vi.fn(),removeListener:vi.fn()};
    api.scripting={executeScript:vi.fn().mockResolvedValue([{frameId:state==='child-only'?1:0,result:state==='loading'?'loading':'interactive'}])};
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    try {
      await vi.waitFor(()=>expect(api.scripting.executeScript).toHaveBeenCalled());
      if(state!=='interactive'){
        expect(api.tabs.sendMessage.mock.calls.some(([,m]:any)=>m.type==='START_X_COLLECTION')).toBe(false);
        onUpdate(42,{status:'complete'});
      }
      await expect(run).resolves.toMatchObject({ok:true});
    } finally {onUpdate(42,{status:'complete'});await run;}
    expect(api.tabs.onUpdated.removeListener).toHaveBeenCalled();
    expect(api.tabs.onRemoved.removeListener).toHaveBeenCalled();
  });
  it('reports a Core partial receipt instead of declaring completed capture successful', async () => {
    finish.mockResolvedValue({ok:true,data:{status:'partial',stop_reason:'Full source saved, but semantic indexing is unavailable for this item.'}});
    const result=await handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    expect(result).toMatchObject({ok:false,error:{code:'X_PROCESSING_INCOMPLETE'},data:{status:'partial'}});
    expect(api.windows.remove).not.toHaveBeenCalled();
    expect(api.tabs.remove).toHaveBeenCalledWith(42);
  });
  it('marks a productive run partial when a few items fail instead of failing the whole run', async () => {
    // OF-175's product consequence: a run that saved 71 items and lost one was
    // reported as a failed run, so the failure erased the success.
    let complete: (value: any) => void = () => {};
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => message.type === 'START_X_COLLECTION'
      ? new Promise(resolve => { complete = resolve; }) : { ok: true, data: { stopped: true } });
    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    complete({ ok: true, totalSaved: 71, totalFailed: 1, totalTimelineItems: 72, error: 'Thread 2121349111941337196 member 2122017591590076915 could not be verified.' });
    const result = await run;
    expect(finish).toHaveBeenCalledWith('focus-run', expect.objectContaining({
      status: 'partial',
      counts: expect.objectContaining({ saved: 71, failed: 1, timeline_items_examined: 72 }),
      error: expect.stringContaining('could not be verified'),
    }));
    expect(result).toMatchObject({ ok: false, data: { status: 'partial' }, error: { code: 'X_CAPTURE_PARTIAL' } });
  });
  it('dispatches stored checkpoint IDs rather than bypassing production stopping',async()=>{
    vi.mocked(defaultApiClient.getXCapturedIds).mockResolvedValue({ok:true,data:{ids:['101'],total:1}} as any);
    vi.mocked(defaultApiClient.getXCheckpoints).mockResolvedValue({ok:true,data:{checkpoints:['101'],total:1}});
    await handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION',payload:expect.objectContaining({knownCheckpointIds:['101']})}));
  });
  it('fails checkpoint lookup explicitly before opening collection windows',async()=>{
    vi.mocked(defaultApiClient.getXCapturedIds).mockResolvedValue({ok:false,error:{code:'CORE_UNAVAILABLE',message:'Captured ID lookup unavailable'}} as any);
    vi.mocked(defaultApiClient.getXCheckpoints).mockResolvedValue({ok:false,error:{code:'CORE_UNAVAILABLE',message:'Checkpoint lookup unavailable'}});
    const result=await handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    expect(result).toMatchObject({ok:false,error:{message:'Captured ID lookup unavailable'}});
    expect(api.windows.create).not.toHaveBeenCalled();
  });
  it('holds a loading preflight before content dispatch without requiring a not-yet-mounted receiver',async()=>{
    let onUpdate:(id:number,info:any)=>void=()=>{};
    api.tabs.get.mockImplementation(async(id:number)=>({id,windowId:900,status:'loading',url:'https://x.com/notifications'}));
    api.tabs.onUpdated.addListener=vi.fn(fn=>{onUpdate=fn;});
    api.tabs.onRemoved={addListener:vi.fn(),removeListener:vi.fn()};
    api.scripting={executeScript:vi.fn().mockResolvedValue([{frameId:0,result:'loading'}])};
    api.tabs.sendMessage.mockRejectedValue(new Error('Receiving end does not exist.'));
    vi.spyOn(defaultApiClient,'pauseRun').mockResolvedValue({ok:true,data:{run_id:'focus-run',status:'paused'}} as any);
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{run_id:'focus-run',source:'x',status:'interrupted',stop_reason:'user_cancelled'}} as any);
    const work=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    try {
      await vi.waitFor(()=>expect(api.scripting.executeScript).toHaveBeenCalled());
      expect(await handleMessage({type:'PAUSE_RUN',payload:{run_id:'focus-run'}})).toMatchObject({ok:true,data:{collector_pause_acknowledged:true}});
      onUpdate(42,{status:'complete'});await new Promise(resolve=>setTimeout(resolve,50));
      expect(api.tabs.sendMessage.mock.calls.some(([,m]:any)=>m.type==='START_X_COLLECTION')).toBe(false);
    }finally{await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});onUpdate(42,{status:'complete'});await work;}
  });
  it('pauses the live collector, holds the next detail and resumes the same run', async () => {
    let complete: (value:any)=>void=()=>{};
    let missingPauseListener = true;
    api.scripting={executeScript:vi.fn().mockResolvedValue([])};
    api.tabs.sendMessage.mockImplementation(async (_id:number,message:any)=>{
      if(message.type==='START_X_COLLECTION')return new Promise(resolve=>{complete=resolve;});
      if(message.type==='SET_X_COLLECTION_PAUSED') {
        if(missingPauseListener){missingPauseListener=false;throw new Error('Could not establish connection. Receiving end does not exist.');}
        return {ok:true,data:{paused:message.payload.paused}};
      }
      return {ok:true,data:{stopped:true}};
    });
    vi.spyOn(defaultApiClient,'pauseRun').mockResolvedValue({ok:true,data:{run_id:'focus-run',status:'paused'}} as any);
    vi.spyOn(defaultApiClient,'resumeRun').mockResolvedValue({ok:true,data:{run_id:'focus-run',status:'running'}} as any);
    vi.spyOn(defaultApiClient,'reportXNetwork').mockResolvedValue({ok:true} as any);
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{id:91,windowId:900});
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    expect(await handleMessage({type:'PAUSE_RUN',payload:{run_id:'focus-run'}})).toMatchObject({ok:true,data:{collector_pause_acknowledged:true}});
    expect(api.scripting.executeScript).toHaveBeenCalledWith({target:{tabId:42},files:['content_x.js']});
    const detail=handleMessage({type:'EXTRACT_X_DETAIL',payload:{run_id:'focus-run',tweet_id:'101',status_url:'https://x.com/a/status/101'}});
    await new Promise(resolve=>setTimeout(resolve,200));
    expect(api.tabs.create.mock.calls.filter(([o]:any)=>o.url!=='https://x.com/notifications')).toHaveLength(0);
    expect(api.windows.remove).not.toHaveBeenCalled();
    expect(api.tabs.remove).not.toHaveBeenCalled();
    api.tabs.get.mockImplementation(async(id:number)=>({id,windowId:900,status:'complete',url:'https://x.com/a/status/101'}));
    api.tabs.sendMessage.mockImplementation(async (_id:number,message:any)=>message.type==='GET_X_ACCOUNT' ? {ok:true,data:{loggedIn:true,handle:'@OverTimeBharat'}} : message.type==='EXTRACT_X_DETAIL'
      ? {ok:true,data:{record:{kind:'tweet',tweet_id:'101',content_state:'complete',clean_text:'Full'}}}
      : message.type==='SET_X_COLLECTION_PAUSED'? {ok:true,data:{paused:message.payload.paused}} : {ok:true});
    expect(await handleMessage({type:'RESUME_RUN',payload:{run_id:'focus-run'}})).toMatchObject({ok:true,data:{collector_pause_acknowledged:true}});
    expect((await detail).ok).toBe(true);
    complete({ok:true,totalSaved:1,totalTimelineItems:1});await run;
    expect(defaultApiClient.startRun).toHaveBeenCalledTimes(1);
  });
  it('rejects Resume without a live collector instead of reviving an old run',async()=>{
    vi.spyOn(defaultApiClient,'getRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted'}} as any);
    const resume=vi.spyOn(defaultApiClient,'resumeRun');
    expect(await handleMessage({type:'RESUME_RUN',payload:{run_id:'old-run'}})).toMatchObject({ok:false,error:{code:'COLLECTOR_UNAVAILABLE'}});
    expect(resume).not.toHaveBeenCalled();
  });
  it('preserves a failed run lookup instead of claiming the collector is unavailable',async()=>{
    const failure={ok:false,error:{code:'CORE_UNAVAILABLE',message:'Core is unavailable',retryable:false}};
    vi.spyOn(defaultApiClient,'getRun').mockResolvedValue(failure as any);
    expect(await handleMessage({type:'RESUME_RUN',payload:{run_id:'held-run'}})).toEqual(failure);
  });
  it('waits through an explicitly retryable busy receipt before evaluating resume state',async()=>{
    const lookup=vi.spyOn(defaultApiClient,'getRun').mockResolvedValueOnce({ok:false,error:{code:'STORAGE_BUSY',message:'Busy',retryable:true}} as any)
      .mockResolvedValue({ok:true,data:{source:'x',status:'interrupted'}} as any);
    expect(await handleMessage({type:'RESUME_RUN',payload:{run_id:'busy-run'}})).toMatchObject({ok:false,error:{code:'COLLECTOR_UNAVAILABLE'}});
    expect(lookup).toHaveBeenCalledTimes(2);
  });
  it('OF-184: a Run now coalesced into a self-paused X run reports needs_explicit_resume and captures nothing',async()=>{
    vi.spyOn(defaultApiClient,'startRun').mockResolvedValue({ok:true,data:{run_id:'focus-run',status:'paused',coalesced:true}} as any);
    vi.spyOn(defaultApiClient,'getRun').mockResolvedValue({ok:true,data:{source:'x',status:'paused',counts:{saved:2}}} as any);
    api.storage.local.get.mockResolvedValue({}); // no stored checkpoint: Core's paused row is the authority
    const first=await handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    expect(first).toMatchObject({ok:true,data:{run_id:'focus-run',status:'paused',coalesced:true,needs_explicit_resume:true}});
    expect(api.tabs.sendMessage).not.toHaveBeenCalled(); // no collector was started inside the paused run
    // A second Run now in the same worker generation still coalesces, but must
    // not silently pretend a fresh run started (the live-collector branch).
    const second=await handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    expect(second).toMatchObject({ok:true,data:{run_id:'focus-run',status:'paused',coalesced:true,needs_explicit_resume:true}});
    expect(api.tabs.sendMessage).not.toHaveBeenCalled();
    await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});
  });
  it('recovers a paused orphan from its committed checkpoint under the same run ID',async()=>{
    vi.spyOn(defaultApiClient,'getRun').mockResolvedValue({ok:true,data:{source:'x',status:'paused',counts:{saved:2}}} as any);
    const resume=vi.spyOn(defaultApiClient,'resumeRun').mockResolvedValue({ok:true,data:{run_id:'resume-run',status:'running'}} as any);
    const checkpoint={run_id:'resume-run',captured_root_ids:['101','102'],seen_tweet_ids:['101','102'],after_tweet_id:'102'};
    api.storage.local.get.mockImplementation(async(keys:string[])=>keys.includes('x_resume_resume-run')?{'x_resume_resume-run':checkpoint}:{});
    api.tabs.sendMessage.mockImplementation(async(_id:number,m:any)=>m.type==='START_X_COLLECTION'?{ok:true,totalSaved:3,totalTimelineItems:3}:{ok:true});
    const result=await handleMessage({type:'RESUME_RUN',payload:{run_id:'resume-run'}});
    expect(result).toMatchObject({ok:true,data:{run_id:'resume-run'}});
    expect(resume).toHaveBeenCalledWith('resume-run');
    expect(api.storage.local.set).toHaveBeenCalledWith({'x_focus_cancelled_resume-run':false});
    expect(defaultApiClient.startRun).not.toHaveBeenCalled();
    expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION',payload:expect.objectContaining({run_id:'resume-run',resume:{seenTweetIds:['101','102'],afterTweetId:'102',capturedCount:2,savedCount:2}})}));
  });
  it('does not resume a paused orphan whose checkpoint lacks its committed anchor',async()=>{
    vi.spyOn(defaultApiClient,'getRun').mockResolvedValue({ok:true,data:{source:'x',status:'paused'}} as any);
    const resume=vi.spyOn(defaultApiClient,'resumeRun');
    api.storage.local.get.mockResolvedValue({'x_resume_broken':{run_id:'broken',captured_root_ids:['101'],seen_tweet_ids:['101'],after_tweet_id:'999'}});
    expect(await handleMessage({type:'RESUME_RUN',payload:{run_id:'broken'}})).toMatchObject({ok:false,error:{code:'COLLECTOR_UNAVAILABLE'}});
    expect(resume).not.toHaveBeenCalled();
  });
  it.each([true,false])('reuses only a same-run marked document after extension session reset (owned=%s)',async owned=>{
    vi.spyOn(defaultApiClient,'getRun').mockResolvedValue({ok:true,data:{source:'x',status:'paused',counts:{saved:2}}} as any);
    vi.spyOn(defaultApiClient,'resumeRun').mockResolvedValue({ok:true,data:{run_id:'marker-run',status:'running'}} as any);
    api.storage.session={get:vi.fn().mockResolvedValue({x_browser_session_id:'new'})};
    const cp={run_id:'marker-run',captured_root_ids:['101'],seen_tweet_ids:['101'],after_tweet_id:'101',browser_session_id:'old',tab_id:77,window_id:900};
    api.storage.local.get.mockImplementation(async(keys:string[])=>keys.includes('x_resume_marker-run')?{'x_resume_marker-run':cp}:{});
    api.scripting={executeScript:vi.fn().mockResolvedValue([{frameId:0,result:owned?'marker-run':'foreign'}])};
    expect(await handleMessage({type:'RESUME_RUN',payload:{run_id:'marker-run'}})).toMatchObject({ok:true});
    expect(api.tabs.create.mock.calls.filter(([o]:any)=>o.url==='https://x.com/notifications')).toHaveLength(owned?0:1);
    expect(api.windows.create).not.toHaveBeenCalled();expect(api.windows.remove).not.toHaveBeenCalled();
    if(!owned)expect(api.tabs.remove).not.toHaveBeenCalledWith(77);
  });
  it('stops the retained content collector before recovery detaches its rendering owner',async()=>{
    vi.spyOn(defaultApiClient,'getRun').mockResolvedValue({ok:true,data:{source:'x',status:'paused',counts:{saved:1}}} as any);
    vi.spyOn(defaultApiClient,'resumeRun').mockResolvedValue({ok:true,data:{run_id:'handoff-run',status:'running'}} as any);
    const cp={run_id:'handoff-run',captured_root_ids:['101'],seen_tweet_ids:['101'],after_tweet_id:'101',tab_id:77,window_id:900};
    api.storage.local.get.mockImplementation(async(keys:string[])=>keys.includes('x_resume_handoff-run')?{'x_resume_handoff-run':cp}:{});
    let oldCollectorStopped=false;
    api.tabs.sendMessage.mockImplementation(async(id:number,m:any)=>{
      if(id===77&&m.type==='STOP_X_COLLECTION')oldCollectorStopped=true;
      return m.type==='START_X_COLLECTION'?{ok:true,totalSaved:1,totalTimelineItems:1}:{ok:true,data:{stopped:true}};
    });
    let stoppedAtFirstDetach:boolean|undefined;
    api.debugger.detach.mockImplementation(async()=>{stoppedAtFirstDetach??=oldCollectorStopped;});
    expect(await handleMessage({type:'RESUME_RUN',payload:{run_id:'handoff-run'}})).toMatchObject({ok:true});
    expect(stoppedAtFirstDetach).toBe(true);
    expect(defaultApiClient.startRun).not.toHaveBeenCalled();
    expect(api.tabs.sendMessage).toHaveBeenCalledWith(77,expect.objectContaining({type:'START_X_COLLECTION',payload:expect.objectContaining({resume:expect.objectContaining({seenTweetIds:['101'],capturedCount:1,savedCount:1})})}));
  });
  it.each([true,false])('continues handoff only when the old receiver is absent, not when it rejects Stop (absent=%s)',async absent=>{
    vi.spyOn(defaultApiClient,'getRun').mockResolvedValue({ok:true,data:{source:'x',status:'paused',counts:{saved:1}}} as any);
    vi.spyOn(defaultApiClient,'resumeRun').mockResolvedValue({ok:true,data:{run_id:'guard-run',status:'running'}} as any);
    const cp={run_id:'guard-run',captured_root_ids:['101'],seen_tweet_ids:['101'],after_tweet_id:'101',tab_id:77,window_id:900};
    api.storage.local.get.mockImplementation(async(keys:string[])=>keys.includes('x_resume_guard-run')?{'x_resume_guard-run':cp}:{});
    api.tabs.sendMessage.mockImplementation(async(id:number,m:any)=>{
      if(id===77&&m.type==='STOP_X_COLLECTION'){
        if(absent)throw new Error('Could not establish connection. Receiving end does not exist.');
        return {ok:false};
      }
      return {ok:true,totalSaved:1,totalTimelineItems:1};
    });
    expect((await handleMessage({type:'RESUME_RUN',payload:{run_id:'guard-run'}})).ok).toBe(absent);
    if(!absent){expect(api.debugger.attach).not.toHaveBeenCalled();expect(api.tabs.update).not.toHaveBeenCalled();}
  });
  it('completes a scheduled X run via xApiCollector even when getLastFocused rejects and tabs are untouched', async () => {
    api.windows.getLastFocused.mockRejectedValue(new Error('No last-focused window'));
    delete api.tabs;
    api.cookies = {
      get: vi.fn(async ({ name }: { name: string }) =>
        name === 'ct0' ? { value: 'csrf' } : name === 'twid' ? { value: 'u=1259132411302088704' } : null,
      ),
    };
    const store: Record<string, any> = { x_preflight_retry_count: 0 };
    api.storage.local.get.mockImplementation(async (keys: any) => {
      if (typeof keys === 'string') return { [keys]: store[keys] };
      if (Array.isArray(keys)) return Object.fromEntries(keys.map((k: string) => [k, store[k]]));
      return { ...store };
    });
    api.storage.local.set.mockImplementation(async (values: any) => {
      Object.assign(store, values);
    });
    vi.spyOn(defaultApiClient, 'getHealth').mockResolvedValue({ ok: true, data: { ready: true } } as any);
    vi.spyOn(defaultApiClient, 'getStatus').mockResolvedValue({
      ok: true,
      data: {
        core_available: true,
        storage_state: 'ok',
        disk_space: { ingestion_paused: false, status: 'ok' },
        schedule: { next_due_time: new Date(Date.now() - 60_000).toISOString() },
        accounts: { is_matched: true, expected_x_handle: '@OverTimeBharat' },
      },
    } as any);
    vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({ ok: true, data: { run_id: 'sched-api-run', status: 'running' } } as any);
    vi.spyOn(defaultApiClient, 'postXWatchlist').mockResolvedValue({ ok: true, data: { added: 0 } } as any);
    vi.spyOn(defaultApiClient, 'putSettings').mockResolvedValue({ ok: true, data: {} } as any);
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: any) => {
      const url = typeof input === 'string' ? input : input?.url || '';
      if (url.includes('device_follow.json')) {
        return new Response(
          JSON.stringify({
            globalObjects: {
              tweets: {
                '9991': { id_str: '9991', full_text: 'scheduled api tweet', user_id_str: '9001', created_at: 'Mon Nov 23 19:14:05 +0000 2026' },
              },
              users: {
                '1259132411302088704': { id_str: '1259132411302088704', screen_name: 'OverTimeBharat', name: 'Bharat' },
                '9001': { id_str: '9001', screen_name: 'alice', name: 'Alice' },
              },
            },
            timeline: { instructions: [{ addEntries: { entries: [{ entryId: 'tweet-9991' }] } }] },
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      return new Response('{}', { status: 404 });
    });
    vi.spyOn(defaultOutbox, 'add').mockResolvedValue('sched-batch-1');
    vi.spyOn(defaultOutbox, 'remove').mockResolvedValue(undefined);
    vi.spyOn(defaultApiClient, 'postBatches').mockResolvedValue({
      ok: true,
      data: { accepted: 1, saved: 1 },
    } as any);

    await runScheduledXCheck();

    expect(api.windows.getLastFocused).not.toHaveBeenCalled();
    expect(api.windows.create).not.toHaveBeenCalled();
    expect(api.debugger.attach).not.toHaveBeenCalled();
    expect(finish).toHaveBeenCalledWith(
      'sched-api-run',
      expect.objectContaining({ status: 'completed', counts: expect.objectContaining({ saved: 1 }) }),
    );
  });
  it('opens a scheduled fallback window even when getRun is busy after xApiCollector declines', async () => {
    api.windows.getLastFocused.mockRejectedValue(new Error('No last-focused window'));
    api.windows.create.mockResolvedValue({ id: 902, type: 'normal', focused: true, tabs: [{ id: 44, windowId: 902, url: 'https://x.com/notifications' }] });
    api.storage.local.get.mockResolvedValue({});
    vi.spyOn(defaultApiClient, 'getHealth').mockResolvedValue({ ok: true, data: { ready: true } } as any);
    vi.spyOn(defaultApiClient, 'getStatus').mockResolvedValue({
      ok: true,
      data: {
        core_available: true,
        storage_state: 'ok',
        disk_space: { ingestion_paused: false, status: 'ok' },
        schedule: { next_due_time: new Date(Date.now() - 60_000).toISOString() },
        accounts: { is_matched: true, expected_x_handle: '@OverTimeBharat' },
      },
    } as any);
    vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({ ok: true, data: { run_id: 'sched-fallback-run', status: 'running' } } as any);
    vi.spyOn(defaultApiClient, 'getRun').mockResolvedValue({ ok: false, error: { code: 'STORAGE_BUSY', message: 'busy' } } as any);

    await runScheduledXCheck();

    expect(api.windows.create).toHaveBeenCalledWith(expect.objectContaining({ type: 'normal', focused: true }));
    expect(finish).toHaveBeenCalledWith('sched-fallback-run', expect.objectContaining({ status: 'completed' }));
  });
  it('fails explicitly if no existing browser window is available',async()=>{
    api.windows.getLastFocused.mockRejectedValue(new Error('No current browser window'));
    expect(await handleMessage({type:'RUN_NOW',payload:{source:'x'}})).toMatchObject({ok:false,error:{message:'No current browser window'}});
    expect(api.windows.create).not.toHaveBeenCalled();expect(api.tabs.create).not.toHaveBeenCalled();
  });
  it('creates a normal window for a scheduled run when no window is open and reuses its tab',async()=>{
    api.windows.getLastFocused.mockRejectedValue(new Error('No current browser window'));
    api.windows.create.mockResolvedValue({ id: 901, type: 'normal', focused: true, tabs: [{ id: 43, windowId: 901, url: 'https://x.com/notifications' }] });
    vi.spyOn(defaultApiClient, 'getRun').mockResolvedValue({ ok: true, data: { source: 'x', status: 'running', trigger: 'scheduled' } } as any);
    handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.storage.local.set).toHaveBeenCalledWith(expect.objectContaining({ 'x_resume_focus-run': expect.objectContaining({ window_id: 901 }) })));
    expect(api.windows.create).toHaveBeenCalledWith(expect.objectContaining({ type: 'normal', focused: true }));
    expect(api.tabs.create).not.toHaveBeenCalled();
  });
  it.each(['failed','partial','interrupted'])('links explicit %s-run Retry to its committed cursor without replaying roots or recounting earlier saves',async(status)=>{
    const cp={run_id:'old',captured_root_ids:['101','102'],seen_tweet_ids:['101','102'],after_tweet_id:'102',saved_count:2};
    api.storage.local.get.mockImplementation(async(keys:any)=>keys=== 'latest_manual_source_runs'?{latest_manual_source_runs:{x:{run_id:'old'}}}:Array.isArray(keys)&&keys.includes('x_resume_old')?{x_resume_old:cp,x_owned_run_old:true}:{});
    vi.spyOn(defaultApiClient,'getRun').mockResolvedValueOnce({ok:false,error:{code:'STORAGE_BUSY',message:'Busy',retryable:true}} as any)
      .mockResolvedValue({ok:true,data:{source:'x',status,counts:{saved:2}}} as any);
    api.tabs.sendMessage.mockImplementation(async(_id:number,m:any)=>m.type==='START_X_COLLECTION'?{ok:true,totalSaved:1,totalTimelineItems:3}:{ok:true});
    expect(await handleMessage({type:'RUN_NOW',payload:{source:'x',retry:true}})).toMatchObject({ok:true});
    expect(defaultApiClient.startRun).toHaveBeenCalledWith('x','manual');
    expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION',payload:expect.objectContaining({run_id:'focus-run',resume:{seenTweetIds:['101','102'],afterTweetId:'102',capturedCount:2,savedCount:0}})}));
    expect(finish).toHaveBeenCalledWith('focus-run',expect.objectContaining({counts:expect.objectContaining({saved:1,timeline_items_examined:1})}));
    expect(api.storage.local.set).toHaveBeenCalledWith({'x_resume_focus-run':expect.objectContaining({continued_from_run_id:'old',prior_root_count:2,acknowledged_batch_ids:[]})});
    expect(defaultApiClient.getRun).toHaveBeenCalledWith('old');
    expect(cp).toEqual({run_id:'old',captured_root_ids:['101','102'],seen_tweet_ids:['101','102'],after_tweet_id:'102',saved_count:2});
    expect(api.storage.local.set.mock.calls.some(([value]:any)=>Object.hasOwn(value,'x_resume_old'))).toBe(false);
  });
  it('retries the recorded failed run even when it was scheduled, not the latest manual run',async()=>{
    const cp={run_id:'failed-sched',captured_root_ids:['101','102','103'],seen_tweet_ids:['101','102','103'],after_tweet_id:'103',saved_count:3};
    api.storage.local.get.mockImplementation(async(keys:any)=>{
      if(keys==='last_failed_x_run')return{last_failed_x_run:{run_id:'failed-sched',failed_at:1}};
      if(keys==='latest_manual_source_runs')return{latest_manual_source_runs:{x:{run_id:'old-manual'}}};
      if(Array.isArray(keys)&&keys.includes('x_resume_failed-sched'))return{'x_resume_failed-sched':cp,'x_owned_run_failed-sched':true};
      if(Array.isArray(keys)&&keys.includes('x_resume_old-manual'))return{'x_resume_old-manual':{run_id:'old-manual',captured_root_ids:['201'],seen_tweet_ids:['201'],after_tweet_id:'201',saved_count:1},'x_owned_run_old-manual':true};
      return {};
    });
    vi.spyOn(defaultApiClient,'getRun').mockResolvedValue({ok:true,data:{source:'x',status:'failed',counts:{saved:3},errors:[{code:'X_CAPTURE_FAILED',item_id:'103'}]}} as any);
    api.tabs.sendMessage.mockImplementation(async(_id:number,m:any)=>m.type==='START_X_COLLECTION'?{ok:true,totalSaved:1,totalTimelineItems:3}:{ok:true});
    expect(await handleMessage({type:'RUN_NOW',payload:{source:'x',retry:true}})).toMatchObject({ok:true});
    expect(defaultApiClient.startRun).toHaveBeenCalledWith('x','manual');
    expect(defaultApiClient.getRun).toHaveBeenCalledWith('failed-sched');
    expect(defaultApiClient.getRun).not.toHaveBeenCalledWith('old-manual');
    expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION',payload:expect.objectContaining({run_id:'focus-run',resume:{seenTweetIds:['101','102'],afterTweetId:'102',capturedCount:2,savedCount:0}})}));
    expect(api.storage.local.set).toHaveBeenCalledWith({'x_resume_focus-run':expect.objectContaining({continued_from_run_id:'failed-sched',prior_root_count:2,acknowledged_batch_ids:[]})});
  });
  it('falls back to the latest manual run when the recorded failed run has no retryable checkpoint',async()=>{
    api.storage.local.get.mockImplementation(async(keys:any)=>keys==='last_failed_x_run'?{last_failed_x_run:{run_id:'lost-sched',failed_at:1}}
      :keys==='latest_manual_source_runs'?{latest_manual_source_runs:{x:{run_id:'old'}}}
      :Array.isArray(keys)&&keys.includes('x_resume_old')?{x_resume_old:{run_id:'old',captured_root_ids:['101'],seen_tweet_ids:['101'],after_tweet_id:'101',saved_count:1},x_owned_run_old:true}:{});
    vi.spyOn(defaultApiClient,'getRun').mockResolvedValue({ok:true,data:{source:'x',status:'failed',counts:{saved:1}}} as any);
    api.tabs.sendMessage.mockImplementation(async(_id:number,m:any)=>m.type==='START_X_COLLECTION'?{ok:true,totalSaved:1,totalTimelineItems:2}:{ok:true});
    expect(await handleMessage({type:'RUN_NOW',payload:{source:'x',retry:true}})).toMatchObject({ok:true});
    expect(defaultApiClient.getRun).toHaveBeenCalledWith('old');
    expect(defaultApiClient.getRun).not.toHaveBeenCalledWith('lost-sched');
    expect(api.storage.local.set).toHaveBeenCalledWith({'x_resume_focus-run':expect.objectContaining({continued_from_run_id:'old'})});
  });
  it('replaces a vanished checkpoint tab without replaying the committed prefix',async()=>{
    vi.spyOn(defaultApiClient,'getRun').mockResolvedValue({ok:true,data:{source:'x',status:'paused',counts:{saved:2}}} as any);
    vi.spyOn(defaultApiClient,'resumeRun').mockResolvedValue({ok:true,data:{run_id:'restarted-run',status:'running'}} as any);
    const checkpoint={run_id:'restarted-run',captured_root_ids:['101','102'],seen_tweet_ids:['101','102','103'],after_tweet_id:'102',tab_id:777,window_id:888};
    api.storage.local.get.mockImplementation(async(keys:string[])=>keys.includes('x_resume_restarted-run')?{'x_resume_restarted-run':checkpoint}:{});
    const get=api.tabs.get.getMockImplementation();
    api.tabs.get.mockImplementation(async(id:number)=>{if(id===777)throw new Error('No tab with id: 777.');return get(id);});
    expect(await handleMessage({type:'RESUME_RUN',payload:{run_id:'restarted-run'}})).toMatchObject({ok:true});
    expect(api.windows.create).not.toHaveBeenCalled();
    expect(api.tabs.create.mock.calls.filter(([o]:any)=>o.url==='https://x.com/notifications')).toHaveLength(1);
    expect(defaultApiClient.startRun).not.toHaveBeenCalled();
    expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION',payload:expect.objectContaining({resume:{seenTweetIds:['101','102','103'],afterTweetId:'102',capturedCount:2,savedCount:2}})}));
  });
  it('accepts offline state only from its owned content tab and persists reconnection in order', async () => {
    api.runtime = { id: 'extension-id' };
    let complete: (result: any) => void = () => {};
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => message.type === 'START_X_COLLECTION'
      ? new Promise(resolve => { complete = resolve; }) : { ok: true, data: { stopped: true } });
    const report = vi.spyOn(defaultApiClient, 'reportXNetwork').mockResolvedValue({ ok: true } as any);
    const pending = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    const message: any = { type: 'X_NETWORK_STATE', payload: { run_id: 'focus-run', offline: true } };
    const sender = { id: 'extension-id', frameId: 0, url: 'https://x.com/i/timeline', tab: { id: 42, windowId: 900, url: 'https://x.com/i/timeline' } };
    expect((await handleMessage(message, { ...sender, tab: { ...sender.tab, id: 999 } })).ok).toBe(false);
    expect((await handleMessage(message, { ...sender, id: 'other-extension' })).ok).toBe(false);
    expect((await handleMessage(message, sender)).ok).toBe(true);
    expect((await handleMessage({ ...message, payload: { run_id: 'focus-run', offline: false } }, sender)).ok).toBe(true);
    await vi.waitFor(() => expect(report).toHaveBeenCalledTimes(2));
    expect(report.mock.calls.map(call => call[1])).toEqual([true, false]);
    complete({ ok: true, totalSaved: 1, totalTimelineItems: 1 });
    await pending;
    expect((await handleMessage(message, sender)).ok).toBe(false);
  });
  it('preserves an actual offline Stop acknowledgment in the outstanding Run now callback', async () => {
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => message.type === 'START_X_COLLECTION'
      ? new Promise(() => {}) : { ok: true, data: { stopped: true } });
    vi.spyOn(defaultApiClient, 'cancelRun').mockResolvedValue({ ok: true, data: { source: 'x', status: 'interrupted', stop_reason: 'user_cancelled' } } as any);
    const pending = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    const stop = await handleMessage({ type: 'CANCEL_RUN', payload: { run_id: 'focus-run' } });
    expect(stop.data.collector_stop_acknowledged).toBe(true);
    expect((await pending).data.collector_stop_acknowledged).toBe(true);
  });
  it('uses the existing window, leaves working tabs alone and closes only its own tab', async () => {
    const result = await handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    expect(result).toMatchObject({ ok: true, data: { counts: { timeline_items_examined: 1 } } });
    expect(api.tabs.update).not.toHaveBeenCalled();
    expect(api.tabs.query).not.toHaveBeenCalled();
    expect(api.windows.create).not.toHaveBeenCalled();
    expect(api.tabs.create).toHaveBeenCalledWith({url:'https://x.com/notifications',windowId:900,active:false});
    expect(api.windows.remove).not.toHaveBeenCalled();
    expect(api.tabs.remove).toHaveBeenCalledWith(42);
    expect(api.debugger.attach).toHaveBeenCalledWith({ tabId: 42 }, '1.3');
    expect(api.debugger.detach).toHaveBeenCalledWith({ tabId: 42 });
  });
  it.each(['recovered','repeated','foreign','window','cancelled'])('recovers a lost asynchronous detail channel once within its owned post (%s)', async scenario => {
    const closed=new Error('A listener indicated an asynchronous response by returning true, but the message channel closed before a response was received');
    let detailCalls=0;
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{id:91,windowId:900});
    api.scripting={executeScript:vi.fn().mockResolvedValue([])};
    api.tabs.get.mockImplementation(async(id:number)=>({id,status:'complete',windowId:scenario==='window'&&id===91&&detailCalls?-1:900,
      url:id===91?(scenario==='foreign'&&detailCalls?'https://x.com/a/status/999':'https://x.com/a/status/101'):'https://x.com/i/timeline'}));
    api.tabs.sendMessage.mockImplementation(async(_id:number,message:any)=>{
      if(message.type==='START_X_COLLECTION')return new Promise(()=>{});
      if(message.type!=='EXTRACT_X_DETAIL')return {ok:true,data:{stopped:true}};
      detailCalls++;
      if(scenario==='cancelled')await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});
      if(detailCalls===1||scenario==='repeated')throw closed;
      return {ok:true,data:{record:{kind:'tweet',tweet_id:'101',content_state:'complete',clean_text:'Full body'}}};
    });
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted',stop_reason:'user_cancelled'}} as any);
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    try {
      const result=await handleMessage({type:'EXTRACT_X_DETAIL',payload:{run_id:'focus-run',tweet_id:'101',status_url:'https://x.com/a/status/101'}});
      if(scenario==='recovered')expect(result).toMatchObject({ok:true,data:{record:{tweet_id:'101',content_state:'complete'}}});
      else expect(result).toMatchObject({ok:false,error:{code:scenario==='cancelled'?'RUN_CANCELLED':'DETAIL_MESSAGE_FAILED'}});
      expect(detailCalls).toBe(['foreign','window','cancelled'].includes(scenario)?1:2);
      expect(api.scripting.executeScript).toHaveBeenCalledTimes(['foreign','window','cancelled'].includes(scenario)?0:1);
      if(scenario==='repeated')expect(result.error?.technical_context).toContain('retry_send');
      if(scenario==='foreign')expect(result.error?.technical_context).toContain('requested post');
    } finally {await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});await run;}
  });
  it.each(['loading','complete'])('waits for the replacement document rather than dispatching into the old ready page after reload (stale status=%s)', async staleStatus => {
    vi.useFakeTimers();
    let reloading=false, replacement=false, receiverReady=false, detailCalls=0;
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{id:91,windowId:900});
    api.tabs.get.mockImplementation(async(id:number)=>({id,windowId:900,status:id===91&&reloading?staleStatus:'complete',url:id===91?'https://x.com/a/status/101':'https://x.com/i/timeline'}));
    api.tabs.onRemoved={addListener:vi.fn(),removeListener:vi.fn()};
    api.tabs.reload=vi.fn(async()=>{reloading=true;});
    api.scripting={executeScript:vi.fn(async(options:any)=>{
      if(options.files){receiverReady=replacement;return [];}
      return [{frameId:0,documentId:replacement?'new-document':'old-document',result:'interactive'}];
    })};
    api.tabs.sendMessage.mockImplementation(async(_id:number,message:any)=>{
      if(message.type==='START_X_COLLECTION')return new Promise(()=>{});
      if(message.type!=='EXTRACT_X_DETAIL')return {ok:true,data:{stopped:true}};
      if(++detailCalls===1)return {ok:false,error:{code:'X_THREAD_LOADING_STALLED',message:'Source stalled'}};
      if(!replacement)throw Error('A listener indicated an asynchronous response by returning true, but the message channel closed before a response was received');
      if(!receiverReady)throw Error('Could not establish connection. Receiving end does not exist.');
      return {ok:true,data:{record:{kind:'tweet',tweet_id:'101',content_state:'complete',clean_text:'Full body'}}};
    });
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted'}} as any);
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.advanceTimersByTimeAsync(0);
    const pending=handleMessage({type:'EXTRACT_X_DETAIL',payload:{run_id:'focus-run',tweet_id:'101',status_url:'https://x.com/a/status/101'}});
    try {
      await vi.advanceTimersByTimeAsync(1000);
      expect(detailCalls).toBe(1);
      replacement=true;
      await vi.advanceTimersByTimeAsync(500);
      await expect(pending).resolves.toMatchObject({ok:true,data:{record:{tweet_id:'101',clean_text:'Full body'}}});
      expect(detailCalls).toBe(2);
    } finally {
      await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});await run;
      vi.useRealTimers();
    }
  });
  it.each([['X_PAGE_NOT_MOUNTED', true], ['X_PAGE_NOT_MOUNTED', false], ['X_THREAD_LOADING_STALLED', true], ['X_THREAD_LOADING_STALLED', false]])('reloads a stalled owned detail page once without masking repeated failure (code=%s recovered=%s)', async (code, recovered) => {
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{ id: 91, windowId: 900 });
    let reloaded = false;
    api.tabs.reload = vi.fn(async()=>{reloaded=true;});
    api.scripting={executeScript:vi.fn(async()=>[{frameId:0,documentId:reloaded?'replacement-document':'original-document',result:'interactive'}])};
    api.tabs.get.mockImplementation(async (id: number) => ({ id, status: 'complete', url: id === 91 ? 'https://x.com/a/status/101' : 'https://x.com/i/timeline' }));
    let detailCalls = 0;
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => {
      if (message.type === 'START_X_COLLECTION') return new Promise(() => {});
      if (message.type !== 'EXTRACT_X_DETAIL') return { ok: true, data: { stopped: true } };
      if (++detailCalls === 1 || !recovered) return { ok: false, error: { code, message: 'X source loading failed;' } };
      return { ok: true, data: { record: { kind: 'tweet', tweet_id: '101', content_state: 'complete', clean_text: 'Full body' } } };
    });
    vi.spyOn(defaultApiClient, 'cancelRun').mockResolvedValue({ ok: true, data: { source: 'x', status: 'interrupted' } } as any);
    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    try {
      const result = await handleMessage({ type: 'EXTRACT_X_DETAIL', payload: { run_id: 'focus-run', tweet_id: '101', status_url: 'https://x.com/a/status/101' } });
      expect(result.ok).toBe(recovered);
      expect(detailCalls).toBe(2);
      expect(api.tabs.reload).toHaveBeenCalledExactlyOnceWith(91);
      expect(api.tabs.remove).not.toHaveBeenCalledWith(91);
    } finally { await handleMessage({ type: 'CANCEL_RUN', payload: { run_id: 'focus-run' } }); await run; }
  });
  it.each(['https://x.com/a/status/999', 'https://x.com/a/status/101/extra', 'https://example.com/a/status/101'])('rejects a mismatched canonical detail URL before any page is opened: %s', async statusUrl => {
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:undefined);
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => message.type === 'START_X_COLLECTION'
      ? new Promise(() => {}) : { ok: true, data: { stopped: true } });
    vi.spyOn(defaultApiClient, 'cancelRun').mockResolvedValue({ ok: true, data: { source: 'x', status: 'interrupted' } } as any);
    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    try {
      expect(await handleMessage({ type: 'EXTRACT_X_DETAIL', payload: { run_id: 'focus-run', tweet_id: '101', status_url: statusUrl } })).toMatchObject({ ok: false, error: { code: 'INVALID_DETAIL_URL' } });
      expect(api.tabs.create.mock.calls.filter(([o]:any)=>o.url!=='https://x.com/notifications')).toHaveLength(0);
    } finally { await handleMessage({ type: 'CANCEL_RUN', payload: { run_id: 'focus-run' } }); await run; }
  });
  it('reuses one detail document, rejects failed navigation, and releases it on Stop', async () => {
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{ id: 91, windowId: 900 });
    let navigationFails = false;
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => {
      if (message.type === 'START_X_COLLECTION') return new Promise(() => {});
      if (message.type === 'NAVIGATE_X_DETAIL') return navigationFails
        ? { ok: false, error: { message: 'Requested post did not mount' } } : { ok: true };
      if (message.type === 'EXTRACT_X_DETAIL') return { ok: true, data: { record: {
        kind: 'tweet', tweet_id: message.payload.tweet_id, content_state: 'complete', clean_text: 'Full body',
      } } };
      return { ok: true, data: { stopped: true } };
    });
    vi.spyOn(defaultApiClient, 'cancelRun').mockResolvedValue({ ok: true, data: { source: 'x', status: 'interrupted' } } as any);
    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    try {
      for (const id of ['101', '102']) {
        expect((await handleMessage({ type: 'EXTRACT_X_DETAIL', payload: { run_id: 'focus-run', tweet_id: id, status_url: `https://x.com/a/status/${id}` } })).ok).toBe(true);
      }
      expect(api.tabs.create.mock.calls.filter(([o]:any)=>o.url!=='https://x.com/notifications')).toHaveLength(1);
      expect(api.tabs.remove).not.toHaveBeenCalledWith(91);
      expect(api.debugger.attach.mock.calls.filter(([target]: any) => target.tabId === 91)).toHaveLength(1);
      navigationFails = true;
      const failed = await handleMessage({ type: 'EXTRACT_X_DETAIL', payload: { run_id: 'focus-run', tweet_id: '103', status_url: 'https://x.com/a/status/103' } });
      expect(failed).toMatchObject({ ok: false, error: { technical_context: expect.stringContaining('navigate_detail') } });
      expect(api.tabs.sendMessage.mock.calls.some(([, m]: any) => m.type === 'EXTRACT_X_DETAIL' && m.payload.tweet_id === '103')).toBe(false);
    } finally { await handleMessage({ type: 'CANCEL_RUN', payload: { run_id: 'focus-run' } }); await run; }
    expect(api.tabs.remove).toHaveBeenCalledWith(91);
    expect(api.debugger.detach).toHaveBeenCalledWith({ tabId: 91 });
  });
  it('retains an observed X429 cooldown across subsequent run requests without opening another source page', async () => {
    let until = 0;
    api.storage.local.get.mockImplementation(async () => ({ xRateLimitedUntil: until }));
    api.storage.local.set.mockImplementation(async (value: any) => { if (value.xRateLimitedUntil) until = value.xRateLimitedUntil; });
    api.tabs.sendMessage.mockResolvedValue({ ok: false, error: 'RATE_LIMITED: X account request returned HTTP 429; collection stopped.' });
    const first = await handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    expect(first.ok).toBe(false);
    expect(until).toBeGreaterThan(Date.now());
    const second = await handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    expect(second).toMatchObject({ ok: false, error: { message: expect.stringContaining('rate-limit cooldown') } });
    expect(api.windows.create).not.toHaveBeenCalled();
    expect(api.tabs.create.mock.calls.filter(([o]:any)=>o.url==='https://x.com/notifications')).toHaveLength(1);
    expect(finish).toHaveBeenCalledTimes(2);
    vi.spyOn(Date, 'now').mockReturnValue(until + 1);
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) =>
      message.type === 'START_X_COLLECTION' ? { ok: true, totalSaved: 1, totalTimelineItems: 1 } : { ok: true });
    const expired = await handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    expect(expired.ok).toBe(true);
    expect(api.windows.create).not.toHaveBeenCalled();
    expect(api.tabs.create.mock.calls.filter(([o]:any)=>o.url==='https://x.com/notifications')).toHaveLength(2);

  });

  it('rejects and removes a detail tab placed in a working window before dispatch', async () => {
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{ id: 91, windowId: 901 });
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => message.type === 'START_X_COLLECTION'
      ? new Promise(() => {}) : { ok: true, data: { stopped: true } });
    vi.spyOn(defaultApiClient, 'cancelRun').mockResolvedValue({ ok: true, data: { source: 'x', status: 'interrupted', stop_reason: 'user_cancelled' } } as any);
    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    const result = await handleMessage({ type: 'EXTRACT_X_DETAIL', payload: {
      run_id: 'focus-run', tweet_id: '101', status_url: 'https://x.com/example/status/101',
    } });
    expect(result).toMatchObject({ ok: false, error: { message: expect.stringContaining('verify_collection_window') } });
    expect(api.tabs.create).toHaveBeenCalledWith({ url: 'https://x.com/example/status/101', active: false, windowId: 900 });
    expect(api.debugger.attach).not.toHaveBeenCalledWith({ tabId: 91 }, '1.3');
    expect(api.tabs.sendMessage).not.toHaveBeenCalledWith(91, expect.anything());
    expect(api.tabs.remove).toHaveBeenCalledWith(91);
    await handleMessage({ type: 'CANCEL_RUN', payload: { run_id: 'focus-run' } });
    await run;
  });
  it.each(['running','paused'])('retains manual Stop intent after rejected cancellation so %s recovery cannot restart capture',async(status)=>{
    const values:Record<string,any>={};
    api.storage.local.get.mockImplementation(async(keys:any)=>Object.fromEntries((Array.isArray(keys)?keys:[keys]).map(k=>[k,values[k]])));
    api.storage.local.set.mockImplementation(async(v:any)=>{Object.assign(values,v);});
    api.tabs.sendMessage.mockImplementation(async(_id:number,m:any)=>m.type==='START_X_COLLECTION'?new Promise(()=>{}):{ok:true,data:{stopped:true}});
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:false,error:{code:'HTTP_ERROR',message:'Core unavailable'}} as any);
    const work=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    const stopped=await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});await work;
    expect(stopped).toMatchObject({ok:false,data:{collector_stop_acknowledged:true,backend_cancelled:false}});
    expect(values['x_focus_cancelled_focus-run']).toBe(true);
    const recovered={getStatus:vi.fn().mockResolvedValue({ok:true,data:{active_runs:[{run_id:'focus-run',source:'x',status}]}}),cancelRun:vi.fn().mockResolvedValue({ok:true})};
    const resume=vi.fn();await (await import('./worker')).recoverInterruptedXCollectors(recovered,resume as any);
    expect(recovered.cancelRun).toHaveBeenCalledWith('focus-run');expect(resume).not.toHaveBeenCalled();
  });
  it.each(['owned','rejected','foreign-session','foreign-window','foreign-url','not-owned','missing-tab'])('cleans only verified cancelled orphan tabs (%s)',async scenario=>{
    const checkpoint={run_id:'orphan',captured_root_ids:[],seen_tweet_ids:[],after_tweet_id:'',saved_count:0,window_id:900,tab_id:42,detail_tab_id:91,browser_session_id:'live-session'};
    const values:Record<string,any>={x_resume_orphan:checkpoint,x_owned_run_orphan:scenario!=='not-owned',x_focus_cancelled_orphan:true};
    api.storage.local.get.mockImplementation(async(keys:any)=>Object.fromEntries((Array.isArray(keys)?keys:[keys]).map(k=>[k,values[k]])));
    api.storage.session={get:vi.fn().mockResolvedValue({x_browser_session_id:scenario==='foreign-session'?'other-session':'live-session'})};
    api.tabs.get.mockImplementation(async(id:number)=>{
      if(scenario==='missing-tab')throw Error('No tab with id: '+id);
      return {id,windowId:scenario==='foreign-window'?901:900,url:scenario==='foreign-url'?'https://example.com/':'https://x.com/notifications'};
    });
    const recovered={getStatus:vi.fn().mockResolvedValue({ok:true,data:{active_runs:[{run_id:'orphan',source:'x',status:'paused'}]}}),cancelRun:vi.fn().mockResolvedValue(scenario==='rejected'?{ok:false,error:{message:'Unavailable'}}:{ok:true,data:{source:'x',status:'interrupted',stop_reason:'user_cancelled'}})};
    const resume=vi.fn();await (await import('./worker')).recoverInterruptedXCollectors(recovered,resume as any);
    expect(resume).not.toHaveBeenCalled();
    expect(api.tabs.remove.mock.calls.map(([id]:any)=>id)).toEqual(scenario==='owned'?[42,91]:[]);
  });
  it('does not abort capture when optional activity storage rejects a write',async()=>{
    api.storage.local.set.mockImplementation(async(value:any)=>{if(value.x_live_activity)throw new Error('Activity storage unavailable');});
    expect((await handleMessage({type:'RUN_NOW',payload:{source:'x'}})).ok).toBe(true);
    expect(finish).toHaveBeenCalledWith('focus-run',expect.objectContaining({status:'completed',counts:expect.objectContaining({saved:1})}));
  });
  it('publishes run-bound activity before counts exist and while a canonical post is being read', async () => {
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{id:91,windowId:900});
    api.tabs.get.mockImplementation(async(id:number)=>({id,windowId:900,status:'complete',url:id===91?'https://x.com/a/status/101':'https://x.com/i/timeline'}));
    api.tabs.sendMessage.mockImplementation(async(_id:number,m:any)=>m.type==='START_X_COLLECTION'?new Promise(()=>{}):m.type==='EXTRACT_X_DETAIL'?{ok:true,data:{record:{kind:'tweet',tweet_id:'101',content_state:'complete',clean_text:'Full post'}}}:{ok:true,data:{stopped:true}});
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted'}} as any);
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    try {
      expect(api.storage.local.set).toHaveBeenCalledWith({x_live_activity:expect.objectContaining({run_id:'focus-run',stage:'Reading followed posts'})});
      expect((await handleMessage({type:'EXTRACT_X_DETAIL',payload:{run_id:'focus-run',tweet_id:'101',status_url:'https://x.com/a/status/101',expect_thread:false}})).ok).toBe(true);
      expect(api.storage.local.set).toHaveBeenCalledWith({x_live_activity:expect.objectContaining({run_id:'focus-run',item_id:'101',stage:'Reading post'})});
    } finally {await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});await run;}
  });
  it('persists its owned detail tab before attaching so interrupted recovery can close it', async () => {
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{id:91,windowId:900});
    api.tabs.get.mockImplementation(async(id:number)=>({id,windowId:900,status:'complete',url:id===91?'https://x.com/a/status/101':'https://x.com/i/timeline'}));
    api.tabs.sendMessage.mockImplementation(async(_id:number,message:any)=>message.type==='START_X_COLLECTION'?new Promise(()=>{}):message.type==='EXTRACT_X_DETAIL'?{ok:true,data:{record:{kind:'tweet',tweet_id:'101',content_state:'complete',clean_text:'Full body'}}}:{ok:true,data:{stopped:true}});
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted'}} as any);
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    let persistedAtAttach=false;
    api.debugger.attach.mockImplementation(async({tabId}:any)=>{
      if(tabId===91)persistedAtAttach=api.storage.local.set.mock.calls.some(([v]:any)=>v['x_resume_focus-run']?.detail_tab_id===91 && v['x_resume_focus-run'].tab_id===42 && v['x_resume_focus-run'].window_id===900);
    });
    try {
      expect(await handleMessage({type:'EXTRACT_X_DETAIL',payload:{run_id:'focus-run',tweet_id:'101',status_url:'https://x.com/a/status/101',expect_thread:false}})).toMatchObject({ok:true});
      expect(persistedAtAttach).toBe(true);
    } finally {await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});await run;}
  });
  it.each([true,false])('uses one recovery for a blank page detected during reusable navigation (recovered=%s)', async recovered => {
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{id:91,windowId:900});
    let reloaded=false;
    api.tabs.reload=vi.fn(async()=>{reloaded=true;});
    api.scripting={executeScript:vi.fn(async()=>[{frameId:0,documentId:reloaded?'replacement-document':'original-document',result:'interactive'}])};
    let current='101';
    api.tabs.get.mockImplementation(async (id:number)=>({id,windowId:900,status:'complete',url:id===91?'https://x.com/a/status/'+current:'https://x.com/i/timeline'}));
    api.tabs.sendMessage.mockImplementation(async (_id:number,message:any)=>{
      if(message.type==='START_X_COLLECTION')return new Promise(()=>{});
      if(message.type==='NAVIGATE_X_DETAIL') {current='102';return {ok:false,error:{code:'X_PAGE_NOT_MOUNTED',message:'Requested route stayed blank'}};}
      if(message.type!=='EXTRACT_X_DETAIL')return {ok:true,data:{stopped:true}};
      if(message.payload.tweet_id==='102'&&!recovered)return {ok:false,error:{code:'X_PAGE_NOT_MOUNTED',message:'Still blank after reload'}};
      return {ok:true,data:{record:{kind:'tweet',tweet_id:message.payload.tweet_id,content_state:'complete',clean_text:'Full body'}}};
    });
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted'}} as any);
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    try {
      expect((await handleMessage({type:'EXTRACT_X_DETAIL',payload:{run_id:'focus-run',tweet_id:'101',status_url:'https://x.com/a/status/101',expect_thread:false}})).ok).toBe(true);
      const result=await handleMessage({type:'EXTRACT_X_DETAIL',payload:{run_id:'focus-run',tweet_id:'102',status_url:'https://x.com/a/status/102',expect_thread:false}});
      expect(api.tabs.reload).toHaveBeenCalledTimes(1);
      expect(result.ok).toBe(recovered);
      if(!recovered)expect(result.error?.code).toBe('X_PAGE_NOT_MOUNTED');
    } finally {await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});await run;}
  });
  it('preserves quoted-thread intent while verifying an authored thread root', async () => {
    let nextId = 91;
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{id:nextId++,windowId:900});
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => {
      if (message.type === 'START_X_COLLECTION') return new Promise(() => {});
      if (message.type !== 'EXTRACT_X_DETAIL') return { ok: true, data: { stopped: true } };
      const { tweet_id: id, expect_thread: thread } = message.payload;
      if (thread) return { ok: true, data: { record: { kind: 'thread', thread_id: id, root_tweet_id: id,
        author_handle: id === '101' ? '@parent' : '@quote',
        members: [id, id === '101' ? '102' : '202'].map(tweet_id => ({ tweet_id, url: 'https://x.com/a/status/' + tweet_id })),
        coverage: { source_end_observed: true } } } };
      if (id === '101') {
        expect(message.payload.expect_quoted_thread).toBe(true);
        return { ok: true, data: { record: { kind: 'tweet', tweet_id: id, author_handle: '@parent', content_state: 'complete', clean_text: 'Parent',
          quote_tweet_id: '201', quoted_detail: { tweet_id: '201', status_url: 'https://x.com/q/status/201', expect_thread: true } } } };
      }
      return { ok: true, data: { record: { kind: 'tweet', tweet_id: id, author_handle: id === '102' ? '@parent' : '@quote', content_state: 'complete', clean_text: 'Full member' } } };
    });
    vi.spyOn(defaultApiClient, 'cancelRun').mockResolvedValue({ ok: true, data: { source: 'x', status: 'interrupted', stop_reason: 'user_cancelled' } } as any);
    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    try {
      const result = await handleMessage({ type: 'EXTRACT_X_DETAIL', payload: { run_id: 'focus-run', tweet_id: '101', status_url: 'https://x.com/a/status/101', expect_thread: true, expect_quoted_thread: true } });
      expect(result.ok).toBe(true);
      expect(result.data.record.members[0].quote_tweet_id).toBe('201');
      expect(result.data.record.members[0].related_records.map((r: any) => r.kind)).toEqual(['thread', 'tweet', 'tweet']);
      expect(result.data.record.members[0].related_records[0].coverage_state).toBe('complete');
      expect(result.data.record.coverage_state).toBe('complete');
    } finally {
      await handleMessage({ type: 'CANCEL_RUN', payload: { run_id: 'focus-run' } });
      await run;
    }
  });
  it.each([true, false])('verifies an ordinary quoted post and preserves its nested records (complete=%s)', async complete => {
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{id:91,windowId:900});
    api.tabs.sendMessage.mockImplementation(async (_id:number,message:any) => {
      if (message.type === 'START_X_COLLECTION') return new Promise(()=>{});
      if (message.type !== 'EXTRACT_X_DETAIL') return {ok:true,data:{stopped:true}};
      if (message.payload.tweet_id === '101') return {ok:true,data:{record:{kind:'tweet',tweet_id:'101',content_state:'complete',raw_text:'',clean_text:'',quote_tweet_id:'201',quoted_detail:{tweet_id:'201',status_url:'https://x.com/q/status/201',expect_thread:false}}}};
      expect(message.payload.expect_thread).toBe(false);
      return {ok:true,data:{record:{kind:'tweet',tweet_id:'201',content_state:complete?'complete':'partial',clean_text:'Full quote',article:{article_id:'201',content_state:'complete'},related_records:[{kind:'tweet',tweet_id:'301'}]}}};
    });
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted'}} as any);
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    try {
      const result=await handleMessage({type:'EXTRACT_X_DETAIL',payload:{run_id:'focus-run',tweet_id:'101',status_url:'https://x.com/a/status/101',expect_thread:false}});
      if(complete) {
        expect(result.data.record.clean_text).toBe('');
        expect(result.data.record.related_records.map((r:any)=>r.kind)).toEqual(['tweet','article','tweet']);
        expect(result.data.record.related_records[0]).toMatchObject({tweet_id:'201',clean_text:'Full quote'});
        expect(result.data.record.quoted_detail).toBeUndefined();
      } else expect(result).toMatchObject({ok:false,error:{code:'QUOTED_POST_INCOMPLETE'}});
    } finally {await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});await run;}
  });
  it.each([true,false])('requires an identity-matched verified nested thread (valid=%s)', async(valid)=>{
    let currentUrl='https://x.com/a/status/101';
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{id:91,windowId:900});
    api.tabs.get.mockImplementation(async(id:number)=>({id,windowId:900,status:'complete',url:currentUrl}));
    api.tabs.sendMessage.mockImplementation(async(_id:number,message:any)=>{
      if(message.type==='START_X_COLLECTION')return new Promise(()=>{});
      if(message.type==='NAVIGATE_X_DETAIL'){currentUrl=message.payload.status_url;return {ok:true};}
      if(message.type!=='EXTRACT_X_DETAIL')return {ok:true,data:{stopped:true}};
      if(message.payload.tweet_id==='101')return {ok:true,data:{record:{kind:'tweet',tweet_id:'101',content_state:'complete',quote_tweet_id:'201',quoted_detail:{tweet_id:'201',status_url:'https://x.com/a/status/201',expect_thread:true}}}};
      return {ok:true,data:{record:{kind:'tweet',tweet_id:'201',content_state:'complete',quote_tweet_id:'301',related_records:[{kind:'thread',thread_id:'301',tweet_ids:valid?['301','302']:['999'],coverage_state:'complete',coverage:{member_detail_verified:true}}]}}};
    });
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted'}} as any);
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    try {
      const result=await handleMessage({type:'EXTRACT_X_DETAIL',payload:{run_id:'focus-run',tweet_id:'101',status_url:'https://x.com/a/status/101'}});
      expect(result.ok).toBe(valid);
      if(valid)expect(result.data.record.related_records.map((r:any)=>r.kind)).toEqual(['tweet','thread']);
      else expect(result.error?.code).toBe('QUOTED_THREAD_INCOMPLETE');
    } finally {await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});await run;}
  });
  it.each([true,false])('verifies quoted thread members before returning its parent (member complete=%s)', async (memberComplete) => {
    let nextId=91;
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{id:nextId++,windowId:900});
    api.tabs.sendMessage.mockImplementation(async (_id:number,message:any) => {
      if(message.type==='START_X_COLLECTION') return new Promise(()=>{});
      if(message.type!=='EXTRACT_X_DETAIL') return {ok:true,data:{stopped:true}};
      const id=message.payload.tweet_id;
      if(id==='101') {
        expect(message.payload.expect_article).toBe(true);
        expect(message.payload.expect_quoted_thread).toBe(true);
        return {ok:true,data:{record:{kind:'tweet',tweet_id:'101',quote_tweet_id:'201',
          quoted_detail:{tweet_id:'201',status_url:'https://x.com/a/status/201',expect_thread:true}}}};
      }
      if(message.payload.expect_thread) return {ok:true,data:{record:{kind:'thread',thread_id:'201',root_tweet_id:'201',author_handle:'@a',
        members:['201','202'].map(tweet_id=>({tweet_id,url:'https://x.com/a/status/'+tweet_id})),coverage:{source_end_observed:true}}}};
      return {ok:true,data:{record:{kind:'tweet',tweet_id:id,author_handle:'@a',content_state:memberComplete?'complete':'partial',clean_text:'Full member'}}};
    });
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted',stop_reason:'user_cancelled'}} as any);
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    const result=await handleMessage({type:'EXTRACT_X_DETAIL',payload:{run_id:'focus-run',tweet_id:'101',status_url:'https://x.com/a/status/101',expect_article:true,expect_quoted_thread:true}});
    if(memberComplete) {
      expect(result.data.record.related_records.map((r:any)=>r.kind)).toEqual(['thread','tweet','tweet']);
      expect(result.data.record.related_records[0].coverage.member_detail_verified).toBe(true);
      expect(result.data.record.related_records.slice(1).map((r:any)=>r.is_thread_root)).toEqual([true,false]);
      expect(result.data.record.quoted_detail).toBeUndefined();
    } else {
      expect(result).toMatchObject({ok:false,error:{code:'QUOTED_THREAD_INCOMPLETE',message:expect.stringContaining('201')}});
      expect(api.tabs.sendMessage.mock.calls.some(([,message]:any)=>message.type==='EXTRACT_X_DETAIL'&&message.payload.tweet_id==='202')).toBe(false);
    }
    await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});
    await run;
  });
  it.each([
    ['child error', {ok:false,error:{code:'ARTICLE_INCOMPLETE',message:'Article body never settled'}}, 'ARTICLE_INCOMPLETE: Article body never settled'],
    ['partial body', {ok:true,data:{record:{kind:'tweet',tweet_id:'201',author_handle:'@a',content_state:'partial'}}}, 'content_state=partial'],
    ['wrong identity', {ok:true,data:{record:{kind:'tweet',tweet_id:'999',author_handle:'@a',content_state:'complete'}}}, 'DETAIL_RESPONSE_MALFORMED'],
    ['wrong author', {ok:true,data:{record:{kind:'tweet',tweet_id:'201',author_handle:'@other',content_state:'complete'}}}, 'author @other'],
  ])('stops thread verification at its first failed member and retains the cause (%s)', async (_case, failedMember, cause) => {
    let nextId=91;
    api.tabs.create=vi.fn(async(options:any)=>options.url==='https://x.com/notifications'?{id:42,windowId:900}:{id:nextId++,windowId:900});
    api.tabs.sendMessage.mockImplementation(async (_id:number,message:any)=>{
      if(message.type==='START_X_COLLECTION') return new Promise(()=>{});
      if(message.type!=='EXTRACT_X_DETAIL') return {ok:true,data:{stopped:true}};
      if(message.payload.expect_thread) return {ok:true,data:{record:{kind:'thread',thread_id:'201',root_tweet_id:'201',author_handle:'@a',
        members:['201','202'].map(tweet_id=>({tweet_id,url:'https://x.com/a/status/'+tweet_id})),coverage:{source_end_observed:true}}}};
      return failedMember;
    });
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted',stop_reason:'user_cancelled'}} as any);
    const run=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    try {
      const result=await handleMessage({type:'EXTRACT_X_DETAIL',payload:{run_id:'focus-run',tweet_id:'201',status_url:'https://x.com/a/status/201',expect_thread:true}});
      expect(result).toMatchObject({ok:false,error:{code:'THREAD_MEMBER_INCOMPLETE',message:expect.stringContaining('Thread 201 member 201')}});
      expect(result.error?.message).toContain(cause);
      expect(api.tabs.sendMessage.mock.calls.some(([,message]:any)=>message.type==='EXTRACT_X_DETAIL'&&message.payload.tweet_id==='202')).toBe(false);
      expect(api.tabs.create.mock.calls.filter(([o]:any)=>o.url!=='https://x.com/notifications')).toHaveLength(1);
      expect(api.tabs.sendMessage).toHaveBeenCalledWith(91, expect.objectContaining({ type: 'NAVIGATE_X_DETAIL' }));
      expect(api.tabs.remove).not.toHaveBeenCalledWith(91);
    } finally {
      await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});
      await run;
    }
  });
  it('persists a failed run promptly when background rendering detaches mid-collection', async () => {
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => {
      if (message.type !== 'START_X_COLLECTION') return { ok: true, data: { stopped: true } };
      detachListener({ tabId: 42 });
      return new Promise(() => {});
    });
    const result = await handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    expect(result).toMatchObject({ ok: false, error: { code: 'X_COLLECTION_FAILED', message: expect.stringContaining('disconnected') } });
    expect(finish).toHaveBeenCalledWith('focus-run', expect.objectContaining({ status: 'failed' }));
    expect(api.storage.local.set).toHaveBeenCalledWith({'last_failed_x_run':expect.objectContaining({run_id:'focus-run'})});
    expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, { type: 'STOP_X_COLLECTION', payload: { run_id: 'focus-run' } });
    expect(api.windows.remove).not.toHaveBeenCalled();
    expect(api.tabs.remove).toHaveBeenCalledWith(42);
  });

  it('releases rendering on Stop even if the original collection response never returns', async () => {
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => message.type === 'START_X_COLLECTION'
      ? new Promise(() => {}) : { ok: true, data: { stopped: true } });
    vi.spyOn(defaultApiClient, 'cancelRun').mockResolvedValue({ ok: true, data: { source: 'x', status: 'interrupted', stop_reason: 'user_cancelled' } } as any);
    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    await handleMessage({ type: 'CANCEL_RUN', payload: { run_id: 'focus-run' } });
    await expect(run).resolves.toMatchObject({ ok: true, data: { cancelled: true } });
    expect(api.debugger.detach).toHaveBeenCalledWith({ tabId: 42 });
    expect(finish).not.toHaveBeenCalled();
    expect(api.windows.remove).not.toHaveBeenCalled();
    expect(api.tabs.remove).toHaveBeenCalledWith(42);
  });
  it('coalesces duplicate Run now calls without replacing collector ownership', async () => {
    let completeOriginal: (value:any)=>void = ()=>{};
    let starts=0;
    api.tabs.sendMessage.mockImplementation(async (_id:number,message:any)=>{
      if(message.type!=='START_X_COLLECTION') return {ok:true,data:{stopped:true}};
      if(++starts===1) return new Promise(resolve=>{completeOriginal=resolve;});
      return {ok:true,totalSaved:1,totalTimelineItems:1};
    });
    vi.spyOn(defaultApiClient,'cancelRun').mockResolvedValue({ok:true,data:{source:'x',status:'interrupted',stop_reason:'user_cancelled'}} as any);
    const original=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
    await vi.waitFor(()=>expect(api.tabs.sendMessage).toHaveBeenCalledWith(42,expect.objectContaining({type:'START_X_COLLECTION'})));
    let duplicate: Promise<any> | undefined;
    try {
      duplicate=handleMessage({type:'RUN_NOW',payload:{source:'x'}});
      await expect(duplicate).resolves.toMatchObject({ok:true,data:{run_id:'focus-run',status:'running',coalesced:true}});
      expect(api.windows.create).not.toHaveBeenCalled();
      expect(api.tabs.create.mock.calls.filter(([o]:any)=>o.url==='https://x.com/notifications')).toHaveLength(1);
      expect(api.tabs.sendMessage.mock.calls.filter(([,message]:any)=>message.type==='START_X_COLLECTION')).toHaveLength(1);
    } finally {
      await handleMessage({type:'CANCEL_RUN',payload:{run_id:'focus-run'}});
      completeOriginal({ok:true,totalSaved:0,totalTimelineItems:0});
      await original;
      await duplicate;
    }
    expect(api.windows.remove).not.toHaveBeenCalled();
    expect(api.tabs.remove).toHaveBeenCalledWith(42);
    expect(finish).not.toHaveBeenCalled();
  });
  it('persists capture errors during collection and caches an unacknowledged report', async () => {
    let complete: (value: any) => void = () => {};
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => message.type === 'START_X_COLLECTION'
      ? new Promise(resolve => { complete = resolve; }) : { ok: true });
    const report = vi.spyOn(defaultApiClient, 'reportXCaptureError')
      .mockResolvedValueOnce({ ok: true })
      .mockResolvedValue({ ok: false, error: { code: 'OFFLINE', message: 'Core unavailable' } });
    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    const payload = { run_id: 'focus-run', code: 'X_CAPTURE_FAILED', message: 'Thread source end not verified', item_id: '101' };
    expect(await handleMessage({ type: 'X_CAPTURE_ERROR', payload })).toMatchObject({ ok: true });
    expect(finish).not.toHaveBeenCalled();
    expect(report).toHaveBeenCalledWith('focus-run', { code: payload.code, message: payload.message, item_id: '101' });
    expect(await handleMessage({ type: 'X_CAPTURE_ERROR', payload })).toMatchObject({ ok: false });
    expect(report).toHaveBeenCalledTimes(4); // 1 acknowledged + 3 attempts before fallback
    expect(api.storage.local.set).toHaveBeenCalledWith(expect.objectContaining({ [X_PENDING_CAPTURE_ERRORS_KEY]: expect.arrayContaining([
      expect.objectContaining({ payload: expect.objectContaining({ run_id: 'focus-run', code: payload.code }) }),
    ]) }));
    expect(api.storage.local.set).toHaveBeenCalledWith(expect.objectContaining({ emergency_error: expect.objectContaining({ message: expect.stringContaining('Core did not persist') }) }));
    complete({ ok: false, totalFailed: 1, error: payload.message });
    await run;
    expect(await handleMessage({ type: 'X_CAPTURE_ERROR', payload })).toMatchObject({ ok: false, error: { code: 'RUN_CANCELLED' } });
  });

  it('retries a transient Core failure for X_CAPTURE_ERROR before falling back (A2/D-103)', async () => {
    let complete: (value: any) => void = () => {};
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => message.type === 'START_X_COLLECTION'
      ? new Promise(resolve => { complete = resolve; }) : { ok: true });
    const report = vi.spyOn(defaultApiClient, 'reportXCaptureError')
      .mockResolvedValueOnce({ ok: false, error: { code: 'TIMEOUT', message: 'transient' } } as any)
      .mockResolvedValueOnce({ ok: true, data: { recorded: true, duplicate: false } } as any);
    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    const payload = { run_id: 'focus-run', code: 'X_CAPTURE_FAILED', message: 'Thread source end not verified', item_id: '101' };
    expect(await handleMessage({ type: 'X_CAPTURE_ERROR', payload })).toMatchObject({ ok: true });
    expect(report).toHaveBeenCalledTimes(2);
    expect(api.storage.local.set).not.toHaveBeenCalledWith(expect.objectContaining({ [X_PENDING_CAPTURE_ERRORS_KEY]: expect.anything() }));
    expect(api.storage.local.set).not.toHaveBeenCalledWith(expect.objectContaining({ emergency_error: expect.objectContaining({ message: expect.stringContaining('Core did not persist this capture error') }) }));
    complete({ ok: true, totalSaved: 1, totalTimelineItems: 1 });
    await run;
  });

  it('retains a capture error when the worker restart left no live collector (A2/D-104)', async () => {
    const payload = { run_id: 'gone-run', code: 'X_CAPTURE_FAILED', message: 'observer error after restart', item_id: '101' };
    expect(await handleMessage({ type: 'X_CAPTURE_ERROR', payload })).toMatchObject({ ok: false, error: { code: 'RUN_CANCELLED' } });
    expect(defaultApiClient.reportXCaptureError).not.toHaveBeenCalled();
    expect(api.storage.local.set).toHaveBeenCalledWith(expect.objectContaining({ [X_PENDING_CAPTURE_ERRORS_KEY]: [
      expect.objectContaining({ payload: expect.objectContaining({ run_id: 'gone-run', code: payload.code, message: payload.message }) }),
    ] }));
  });

  it('retries a transient Core failure so every miss is still persisted (D-101)', async () => {
    let complete: (value: any) => void = () => {};
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => message.type === 'START_X_COLLECTION'
      ? new Promise(resolve => { complete = resolve; }) : { ok: true });
    const report = vi.spyOn(defaultApiClient, 'reportXCaptureError')
      .mockResolvedValueOnce({ ok: false, error: { code: 'TIMEOUT', message: 'transient' } } as any)
      .mockResolvedValueOnce({ ok: false, error: { code: 'TIMEOUT', message: 'transient' } } as any)
      .mockResolvedValueOnce({ ok: true, data: { recorded: true, duplicate: false } } as any);
    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    const payload = { run_id: 'focus-run', code: 'X_SHOW_THREAD_MISSED', message: 'thread expansion missed', item_id: '101', scroll_y: 215787, pause: false };
    expect(await handleMessage({ type: 'X_CAPTURE_MISS', payload })).toMatchObject({ ok: true });
    expect(report).toHaveBeenCalledTimes(3);
    expect(report).toHaveBeenLastCalledWith('focus-run', { code: 'X_SHOW_THREAD_MISSED', message: 'thread expansion missed', item_id: '101', url: undefined, scroll_y: 215787 });
    complete({ ok: false, totalFailed: 1, error: payload.message });
    await run;
  });

  it('caches an emergency error only after miss persistence retries are exhausted (D-101)', async () => {
    let complete: (value: any) => void = () => {};
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => message.type === 'START_X_COLLECTION'
      ? new Promise(resolve => { complete = resolve; }) : { ok: true });
    const report = vi.spyOn(defaultApiClient, 'reportXCaptureError').mockResolvedValue({ ok: false, error: { code: 'OFFLINE', message: 'Core down' } } as any);
    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    const payload = { run_id: 'focus-run', code: 'X_ARTICLE_EXPANSION_MISSED', message: 'article expansion missed', item_id: '101', pause: false };
    expect(await handleMessage({ type: 'X_CAPTURE_MISS', payload })).toMatchObject({ ok: false });
    expect(report).toHaveBeenCalledTimes(3);
    expect(api.storage.local.set).toHaveBeenCalledWith(expect.objectContaining({ emergency_error: expect.objectContaining({ message: expect.stringContaining('capture miss') }) }));
    complete({ ok: false, totalFailed: 1, error: payload.message });
    await run;
  });

  it('pauses the live collector on a miss without stopping the run (D-101)', async () => {
    let complete: (value: any) => void = () => {};
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => {
      if (message.type === 'START_X_COLLECTION') return new Promise(resolve => { complete = resolve; });
      if (message.type === 'SET_X_COLLECTION_PAUSED') return { ok: true, data: { paused: message.payload.paused } };
      if (message.type === 'GET_X_ACCOUNT') return { ok: true, data: { loggedIn: true, handle: '@OverTimeBharat' } };
      return { ok: true };
    });
    const pauseRun = vi.spyOn(defaultApiClient, 'pauseRun').mockResolvedValue({ ok: true, data: { run_id: 'focus-run', status: 'paused' } } as any);
    vi.spyOn(defaultApiClient, 'resumeRun').mockResolvedValue({ ok: true, data: { run_id: 'focus-run', status: 'running' } } as any);
    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.waitFor(() => expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' })));
    const payload = { run_id: 'focus-run', code: 'X_CAPTURE_WEIRD_ISSUE', message: 'weird miss', item_id: '101', scroll_y: 999, pause: true };
    expect(await handleMessage({ type: 'X_CAPTURE_MISS', payload })).toMatchObject({ ok: true });
    expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'SET_X_COLLECTION_PAUSED', payload: { run_id: 'focus-run', paused: true } }));
    expect(pauseRun).toHaveBeenCalledWith('focus-run');
    // Resume the same run; the collector continues instead of being torn down.
    expect(await handleMessage({ type: 'RESUME_RUN', payload: { run_id: 'focus-run' } })).toMatchObject({ ok: true, data: { collector_pause_acknowledged: true } });
    complete({ ok: true, totalSaved: 1, totalTimelineItems: 1 });
    await run;
  });

  it('RESUME_RUN gives the live collector a fresh 30-minute online budget after a long pause (regression)', async () => {
    vi.useFakeTimers();
    api.tabs.sendMessage.mockImplementation(async (_id: number, message: any) => {
      if (message.type === 'START_X_COLLECTION') return new Promise(() => {});
      if (message.type === 'SET_X_COLLECTION_PAUSED') return { ok: true, data: { paused: message.payload?.paused } };
      if (message.type === 'GET_X_ACCOUNT') return { ok: true, data: { loggedIn: true, handle: '@OverTimeBharat' } };
      return { ok: true, data: { stopped: true } };
    });
    vi.spyOn(defaultApiClient, 'pauseRun').mockResolvedValue({ ok: true, data: { run_id: 'focus-run', status: 'paused' } } as any);
    const resumeRun = vi.spyOn(defaultApiClient, 'resumeRun').mockResolvedValue({ ok: true, data: { run_id: 'focus-run', status: 'running' } } as any);
    vi.spyOn(defaultApiClient, 'cancelRun').mockResolvedValue({ ok: true, data: { source: 'x', status: 'interrupted' } } as any);
    vi.spyOn(defaultApiClient, 'reportXNetwork').mockResolvedValue({ ok: true, data: {} } as any);
    finish.mockClear();

    const run = handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });
    await vi.advanceTimersByTimeAsync(0);
    expect(api.tabs.sendMessage).toHaveBeenCalledWith(42, expect.objectContaining({ type: 'START_X_COLLECTION' }));

    // Burn 28 of the 30 online minutes, then hold the run paused for 45 minutes.
    // Paused time must never be charged to the budget.
    await vi.advanceTimersByTimeAsync(28 * 60_000);
    expect((await handleMessage({ type: 'PAUSE_RUN', payload: { run_id: 'focus-run' } })).ok).toBe(true);
    await vi.advanceTimersByTimeAsync(45 * 60_000);
    expect(finish).not.toHaveBeenCalled();

    // Resume: a fresh 30-minute online budget discards the 28 pre-pause minutes.
    expect((await handleMessage({ type: 'RESUME_RUN', payload: { run_id: 'focus-run' } })).ok).toBe(true);
    expect(resumeRun).toHaveBeenCalledWith('focus-run');
    await vi.advanceTimersByTimeAsync(29 * 60_000);
    expect(finish).not.toHaveBeenCalled(); // would have timed out at +2min without the reset

    // A genuinely stuck collector still fails after a full budget of real online work.
    await vi.advanceTimersByTimeAsync(2 * 60_000);
    await expect(run).resolves.toMatchObject({ ok: false, error: { message: expect.stringContaining('30 online minutes') } });
    expect(finish).toHaveBeenCalledWith('focus-run', expect.objectContaining({ status: 'failed' }));
    vi.useRealTimers();
  });
});

describe('X durable delivery acknowledgment', () => {
  afterEach(() => vi.restoreAllMocks());
  it('persists before sending and deletes only a Core-acknowledged batch', async () => {
    const add = vi.spyOn(defaultOutbox, 'add').mockResolvedValue('durable');
    const remove = vi.spyOn(defaultOutbox, 'remove').mockResolvedValue();
    const post = vi.spyOn(defaultApiClient, 'postBatches').mockImplementation(async () => {
      expect(add).toHaveBeenCalled();
      expect(remove).not.toHaveBeenCalled();
      return { ok: true, data: { accepted: 1, saved: 0, updated: 1 } };
    });
    const result = await handleMessage({ type: 'X_BATCH', payload: { run_id: 'run', records: [{ kind: 'tweet', tweet_id: '101' }] } });
    expect(result).toMatchObject({ ok: true, data: { saved: 0, updated: 1 } });
    expect(post).toHaveBeenCalledOnce();
    expect(remove).toHaveBeenCalledWith('durable');
  });
  it('owns the durable batch before it becomes visible and defers replay until its initial ACK', async () => {
    let release!: (value:any)=>void;
    const pending=new Promise<any>(resolve=>{release=resolve;});
    const post=vi.spyOn(defaultApiClient,'postBatches').mockReturnValue(pending);
    const delivery=handleMessage({type:'X_BATCH',payload:{run_id:'owned',records:[{kind:'tweet',tweet_id:'101'}]}});
    try {
      await vi.waitFor(()=>expect(post).toHaveBeenCalledOnce());
      const batch=(await defaultOutbox.getAll()).find(b=>b.run_id==='owned')!;
      expect(batch).toBeDefined();
      expect(await defaultOutbox.replayBatch(batch.id,defaultApiClient,true)).toEqual({success:false,deferred:true});
      expect(post).toHaveBeenCalledOnce();
      release({ok:true,data:{saved:1}});
      expect(await delivery).toMatchObject({ok:true});
      expect((await defaultOutbox.getAll()).some(b=>b.id===batch.id)).toBe(false);
    } finally {release({ok:true,data:{saved:1}});await delivery;}
  });
  it('retains an unacknowledged batch and never calls it saved', async () => {
    vi.spyOn(defaultOutbox, 'add').mockResolvedValue('pending');
    const remove = vi.spyOn(defaultOutbox, 'remove').mockResolvedValue();
    vi.spyOn(defaultApiClient, 'postBatches').mockResolvedValue({ ok: false, error: { code: 'TIMEOUT', message: 'Timed out', retryable: true } });
    const result = await handleMessage({ type: 'X_BATCH', payload: { run_id: 'run', records: [{ kind: 'tweet', tweet_id: '101' }] } });
    expect(result).toMatchObject({ ok: false, data: { queued: true, count: 1 }, error: { code: 'X_BATCH_QUEUED' } });
    expect(remove).not.toHaveBeenCalled();
  });
});

describe('X runtime delivery after worker suspension',()=>{
  afterEach(()=>{vi.restoreAllMocks();vi.unstubAllGlobals();});
  it.each(['owned','foreign-session','unowned','reused-window','damaged-cursor'])('verifies retained target before storage and preserves a damaged owned cursor (%s)',async scenario=>{
    const checkpoint={run_id:'retained',captured_root_ids:scenario==='damaged-cursor'?['999']:[],seen_tweet_ids:[],
      after_tweet_id:'',saved_count:0,window_id:900,tab_id:42,browser_session_id:'current'};
    const values:Record<string,any>={x_resume_retained:checkpoint,x_owned_run_retained:scenario!=='unowned'};
    vi.stubGlobal('chrome',{runtime:{id:'extension'},
      tabs:{get:vi.fn(async()=>({id:42,windowId:scenario==='reused-window'?901:900,url:'https://x.com/i/timeline'}))},
      storage:{local:{get:vi.fn(async(keys:any)=>Object.fromEntries(keys.map((key:string)=>[key,values[key]]))),
        set:vi.fn(async(value:any)=>{Object.assign(values,value);}),
        remove:vi.fn(async(keys:any)=>{(Array.isArray(keys)?keys:[keys]).forEach((k:string)=>{delete values[k];});})},
        session:{get:vi.fn(async()=>({x_browser_session_id:scenario==='foreign-session'?'other':'current'}))}}});
    const add=vi.spyOn(defaultOutbox,'add').mockResolvedValue('retained-packet');
    const remove=vi.spyOn(defaultOutbox,'remove').mockResolvedValue();
    const reject=vi.spyOn(defaultOutbox,'markRejected').mockResolvedValue();
    const post=vi.spyOn(defaultApiClient,'postBatches').mockResolvedValue({ok:true,data:{accepted:1,saved:1}});
    const sender={id:'extension',frameId:0,url:'https://x.com/i/timeline',tab:{id:42,windowId:900,url:'https://x.com/i/timeline'}};
    const result=await handleMessage({type:'X_BATCH',payload:{run_id:'retained',root_ids:['101'],
      records:[{kind:'tweet',tweet_id:'101',content_state:'complete',raw_text:'Complete retained source'}]}},sender);
    if(scenario==='owned'){
      expect(result).toMatchObject({ok:true});expect(post).toHaveBeenCalledOnce();
      expect(values.x_resume_retained.captured_root_ids).toEqual(['101']);expect(remove).toHaveBeenCalledWith('retained-packet');
    }else if(scenario==='damaged-cursor'){
      expect(result).toMatchObject({ok:false,data:{queued:true},error:{code:'COLLECTOR_CONTEXT_LOST'}});
      expect(add).toHaveBeenCalledOnce();expect(reject).toHaveBeenCalledWith('retained-packet',expect.anything());
      expect(post).not.toHaveBeenCalled();expect(remove).not.toHaveBeenCalled();
    }else{
      expect(result).toMatchObject({ok:false,error:{code:'UNTRUSTED_X_SOURCE'}});
      expect(add).not.toHaveBeenCalled();expect(post).not.toHaveBeenCalled();expect(remove).not.toHaveBeenCalled();
    }
  });

  it('queues a browser-origin capture error when only a retained owned source survives a restart (A2)', async () => {
    const checkpoint={run_id:'stranded',captured_root_ids:[],seen_tweet_ids:[],after_tweet_id:'',saved_count:0,
      window_id:900,tab_id:42,browser_session_id:'current'};
    const values:Record<string,any>={x_resume_stranded:checkpoint,x_owned_run_stranded:true};
    vi.stubGlobal('chrome',{runtime:{id:'extension'},
      tabs:{get:vi.fn(async()=>({id:42,windowId:900,url:'https://x.com/i/timeline'}))},
      storage:{local:{get:vi.fn(async(keys:any)=>Object.fromEntries(keys.map((key:string)=>[key,values[key]]))),
        set:vi.fn(async(value:any)=>{Object.assign(values,value);}),remove:vi.fn()},
        session:{get:vi.fn(async()=>({x_browser_session_id:'current'}))}}});
    const report=vi.spyOn(defaultApiClient,'reportXCaptureError').mockResolvedValue({ok:true,data:{}});
    const sender={id:'extension',frameId:0,url:'https://x.com/i/timeline',tab:{id:42,windowId:900,url:'https://x.com/i/timeline'}};
    const result=await handleMessage({type:'X_CAPTURE_ERROR',payload:{run_id:'stranded',code:'X_CAPTURE_FAILED',
      message:'error after worker restart'}},sender);
    expect(result).toMatchObject({ok:false,error:{code:'RUN_CANCELLED'}});
    expect(report).not.toHaveBeenCalled();
    expect(values[X_PENDING_CAPTURE_ERRORS_KEY]).toEqual([
      expect.objectContaining({payload:expect.objectContaining({run_id:'stranded',message:'error after worker restart'})}),
    ]);
  });
});

// A miss stranded by an MV3 restart must reach Core on the worker's next contact.
describe('stranded X miss drain', () => {
 afterEach(() => vi.unstubAllGlobals());

 it('forwards queued misses to Core and keeps only the ones Core did not acknowledge', async () => {
  const stored: any = { [X_PENDING_CAPTURE_MISSES_KEY]: [
   { payload: { run_id: 'r1', code: 'X_BATCH_ACK_TIMEOUT', message: 'first' } },
   { payload: { run_id: 'r2', code: 'X_CAPTURE_WEIRD_ISSUE', message: 'second' } },
  ] };
  const storage = {
   get: vi.fn(async (keys: any) => Object.fromEntries(keys.map((key: string) => [key, stored[key]]))),
   set: vi.fn(async (values: any) => Object.assign(stored, values)),
  };
  vi.stubGlobal('chrome', { storage: { local: storage } });
  const report = vi.fn()
   .mockResolvedValueOnce({ ok: true })
   .mockResolvedValueOnce({ ok: false, error: { message: 'busy' } });
  await drainPendingXMisses({ reportXCaptureError: report });
  expect(report).toHaveBeenCalledTimes(2);
  expect(report).toHaveBeenCalledWith('r1', expect.objectContaining({ code: 'X_BATCH_ACK_TIMEOUT', message: 'first' }));
  expect(stored[X_PENDING_CAPTURE_MISSES_KEY]).toEqual([
   expect.objectContaining({ payload: expect.objectContaining({ run_id: 'r2' }) }),
  ]);
 });

 it('is a no-op when no misses are queued', async () => {
  const storage = { get: vi.fn(async () => ({})), set: vi.fn(async () => {}) };
  vi.stubGlobal('chrome', { storage: { local: storage } });
  const report = vi.fn();
  await drainPendingXMisses({ reportXCaptureError: report });
  expect(report).not.toHaveBeenCalled();
  expect(storage.set).not.toHaveBeenCalled();
 });
});

// A capture error stranded by an MV3 restart must reach Core on the next contact.
describe('stranded X capture error drain (A2/D-104)', () => {
 afterEach(() => vi.unstubAllGlobals());

 it('forwards queued errors to Core and keeps only the ones Core did not acknowledge', async () => {
  const stored: any = { [X_PENDING_CAPTURE_ERRORS_KEY]: [
   { payload: { run_id: 'r1', code: 'X_CAPTURE_FAILED', message: 'first', item_id: '101' } },
   { payload: { run_id: 'r2', code: 'X_CAPTURE_FAILED', message: 'second' } },
  ] };
  const storage = {
   get: vi.fn(async (keys: any) => Object.fromEntries(keys.map((key: string) => [key, stored[key]]))),
   set: vi.fn(async (values: any) => Object.assign(stored, values)),
  };
  vi.stubGlobal('chrome', { storage: { local: storage } });
  const report = vi.fn()
   .mockResolvedValueOnce({ ok: true })
   .mockResolvedValueOnce({ ok: false, error: { message: 'busy' } });
  await drainPendingXCaptureErrors({ reportXCaptureError: report });
  expect(report).toHaveBeenCalledTimes(2);
  expect(report).toHaveBeenCalledWith('r1', expect.objectContaining({ code: 'X_CAPTURE_FAILED', message: 'first' }));
  expect(stored[X_PENDING_CAPTURE_ERRORS_KEY]).toEqual([
   expect.objectContaining({ payload: expect.objectContaining({ run_id: 'r2' }) }),
  ]);
 });

 it('is a no-op when no errors are queued', async () => {
  const storage = { get: vi.fn(async () => ({})), set: vi.fn(async () => {}) };
  vi.stubGlobal('chrome', { storage: { local: storage } });
  const report = vi.fn();
  await drainPendingXCaptureErrors({ reportXCaptureError: report });
  expect(report).not.toHaveBeenCalled();
  expect(storage.set).not.toHaveBeenCalled();
 });
});

describe('shouldPollStatusOnAlarm', () => {
  it('skips idle Core polling inside the 15-minute backoff window and resumes when UI open or expired', async () => {
    const now = 1_700_000_000_000;
    const stored: any = {
      last_status_time: now - 2 * 60 * 1000,
      last_system_status: { active_runs: [] },
    };
    const tabsQuery = vi.fn(async (): Promise<any[]> => []);
    vi.stubGlobal('chrome', {
      storage: {
        local: {
          get: vi.fn(async (keys: any) => Object.fromEntries(keys.map((k: string) => [k, stored[k]]))),
        },
      },
      tabs: { query: tabsQuery },
      runtime: { getURL: (p: string) => `chrome-extension://ext/${p}` },
    });

    expect(await shouldPollStatusOnAlarm(now)).toBe(false);
    expect(await shouldPollStatusOnAlarm(now + 14 * 60 * 1000)).toBe(true);

    tabsQuery.mockResolvedValueOnce([{ id: 1, url: 'chrome-extension://ext/app.html' }]);
    expect(await shouldPollStatusOnAlarm(now)).toBe(true);
  });
});
