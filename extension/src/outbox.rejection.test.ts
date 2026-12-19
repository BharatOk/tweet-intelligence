import {it,expect,vi} from 'vitest';
import {OutboxQueue} from './outbox';
import {retrySource} from './ui/retry-source';

it('preserves permanent rejection without further automatic posts, but permits manual recovery',async()=>{
 const queue=new OutboxQueue();const payload={run_id:'r',source:'x',items:[{kind:'tweet',tweet_id:'1',raw_text:'full original'}]};
 const id=await queue.add(payload);
 const client={postBatches:vi.fn().mockResolvedValueOnce({ok:false,error:{code:'INVALID_RECORD',message:'invalid identity',retryable:false}}).mockResolvedValue({ok:true,data:{accepted:1}})} as any;
 await queue.replayAll(client);await queue.replayAll(client);await queue.replayAll(client);
 expect(client.postBatches).toHaveBeenCalledOnce();expect(client.postBatches.mock.calls[0][0]).not.toHaveProperty('manual_retry');expect((await queue.getAll())[0]).toMatchObject({id,blocked:true,attempts:1,items:payload.items});
 await queue.replayAll(client,true);expect(client.postBatches).toHaveBeenCalledTimes(2);expect(client.postBatches.mock.calls[1][0]).toMatchObject({manual_retry:true});expect(await queue.count()).toBe(0);
});
it('continues unrelated and transient batches and retains thrown-error attempt evidence',async()=>{
 const queue=new OutboxQueue();await queue.add({run_id:'a',source:'x',items:[{tweet_id:'1'}]});await queue.add({run_id:'b',source:'x',items:[{tweet_id:'2'}]});
 const client={postBatches:vi.fn().mockRejectedValueOnce(new Error('network disconnected')).mockResolvedValueOnce({ok:true}).mockResolvedValue({ok:true})} as any;
 expect(await queue.replayAll(client)).toEqual({replayed:1,failed:1});expect((await queue.getAll())[0]).toMatchObject({attempts:1,last_error:'network disconnected',blocked:false});
 expect(await queue.replayAll(client)).toEqual({replayed:1,failed:0});expect(await queue.count()).toBe(0);
});

it('does not quarantine a generic503 HTTP error mislabeled non-retryable by an older Core',async()=>{
 const queue=new OutboxQueue();await queue.add({run_id:'a',source:'x',items:[{tweet_id:'1'}]});
 const client={postBatches:vi.fn().mockResolvedValueOnce({ok:false,error:{code:'HTTP_ERROR',message:'database initializing',retryable:false}}).mockResolvedValue({ok:true})} as any;
 await queue.replayAll(client);await queue.replayAll(client);expect(client.postBatches).toHaveBeenCalledTimes(2);expect(await queue.count()).toBe(0);
});

it('rejects a clearly insufficient browser quota before opening IndexedDB',async()=>{
 vi.stubGlobal('indexedDB',{open:vi.fn()});
 vi.stubGlobal('navigator',{storage:{estimate:vi.fn().mockResolvedValue({usage:1000,quota:1001})}});
 try{
  const q=new OutboxQueue();
  await expect(q.add({run_id:'r',source:'x',items:[{raw_text:'complete source'}]})).rejects.toMatchObject({name:'QuotaExceededError'});
  expect(indexedDB.open).not.toHaveBeenCalled();
 }finally{vi.unstubAllGlobals();}
});

it.each(['available','unknown','unavailable'])('lets the real transaction decide when the quota estimate is %s',async mode=>{
 const estimate=mode==='unavailable'?vi.fn().mockRejectedValue(new Error('estimate unavailable')):
   vi.fn().mockResolvedValue(mode==='unknown'?{}:{quota:100000,usage:0});
 vi.stubGlobal('navigator',{storage:{estimate}});vi.stubGlobal('indexedDB',{});
 try{
  const tx:any={objectStore:()=>({add:vi.fn(()=>{queueMicrotask(()=>tx.oncomplete());return {};})})};
  const q=new OutboxQueue();vi.spyOn(q as any,'getDB').mockResolvedValue({transaction:()=>tx});
  await expect(q.add({id:'same-source',run_id:'r',source:'x',items:[{raw_text:'full source'}]})).resolves.toBe('same-source');
 }finally{vi.restoreAllMocks();vi.unstubAllGlobals();}
});

it('does not send the same retained batch concurrently or acknowledge it twice', async () => {
 const queue = new OutboxQueue();
 const id = await queue.add({run_id:'same',source:'x',items:[{tweet_id:'101'}]});
 let release!: (value:any) => void;
 const pending = new Promise(resolve => { release=resolve; });
 const client = {postBatches:vi.fn().mockReturnValue(pending)} as any;
 queue.onCommitted=vi.fn().mockResolvedValue(undefined);
 const first=queue.replayBatch(id,client);
 await vi.waitFor(()=>expect(client.postBatches).toHaveBeenCalledOnce());
 const second=queue.replayBatch(id,client);
 try {
  await Promise.resolve(); await Promise.resolve();
  expect(client.postBatches).toHaveBeenCalledOnce();
 } finally { release({ok:true,data:{saved:1}}); await Promise.all([first,second]); }
 expect(queue.onCommitted).toHaveBeenCalledOnce();
 expect(await queue.count()).toBe(0);
});

it('defers owned batches without blocking unrelated delivery or consuming manual retry', async () => {
 const queue=new OutboxQueue();
 const release=queue.reserveDelivery('initial')!;
 await queue.add({id:'initial',run_id:'held',source:'x',items:[{tweet_id:'101'}]});
 await queue.add({id:'other',run_id:'other',source:'x',items:[{tweet_id:'102'}]});
 const client={postBatches:vi.fn().mockResolvedValue({ok:true,data:{saved:1}})} as any;
 expect(await queue.replayAll(client,true)).toEqual({replayed:1,failed:0,deferred:1});
 expect(client.postBatches).toHaveBeenCalledOnce();
 expect((await queue.getAll())[0]).toMatchObject({id:'initial',attempts:0});
 release();
 await queue.markRejected('initial',{code:'INVALID_RECORD',message:'repair needed',retryable:false});
 expect(await queue.replayAll(client)).toEqual({replayed:0,failed:1});
 expect(client.postBatches).toHaveBeenCalledOnce();
 expect(await queue.replayAll(client,true)).toEqual({replayed:1,failed:0});
 expect(client.postBatches.mock.calls[1][0]).toMatchObject({manual_retry:true});
});

it('retains a committed batch after failed checkpoint persistence and releases it for retry', async () => {
 const queue=new OutboxQueue();const id=await queue.add({run_id:'same',source:'x',items:[{tweet_id:'101'}]});
 const client={postBatches:vi.fn().mockResolvedValue({ok:true,data:{saved:1}})} as any;
 queue.onCommitted=vi.fn().mockRejectedValueOnce(new Error('checkpoint write failed')).mockResolvedValue(undefined);
 expect(await queue.replayBatch(id,client)).toMatchObject({success:false,error:'checkpoint write failed'});
 expect(await queue.count()).toBe(1);
 expect(await queue.replayBatch(id,client)).toEqual({success:true});
 expect(await queue.count()).toBe(0);
});

it('routes a queued batch retry through the Core API and preserves its deferred reply', async()=>{
 const api={retryError:vi.fn().mockResolvedValue({ok:true,data:{replayed:0,failed:0,deferred:1}})};
 expect(await retrySource(api as any,'x',undefined,'X_BATCH_QUEUED')).toEqual({ok:true,data:{replayed:0,failed:0,deferred:1}});
 expect(api.retryError).toHaveBeenCalledWith('x',undefined);
});
