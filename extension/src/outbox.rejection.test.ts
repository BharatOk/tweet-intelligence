import {it,expect,vi} from 'vitest';
import {OutboxQueue} from './outbox';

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
