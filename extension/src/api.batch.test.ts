import { afterEach, expect, it, vi } from 'vitest';
import { ApiClient } from './api';
import { webcrypto } from 'node:crypto';

afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });
function delayedFetch(delay: number) {
  vi.stubGlobal('fetch', vi.fn((_url, options) => new Promise((resolve, reject) => {
    const timer = setTimeout(() => resolve({json:async()=>({ok:true,data:{accepted:2}})}), delay);
    options.signal.addEventListener('abort', () => { clearTimeout(timer); reject(new DOMException('Aborted', 'AbortError')); });
  })));
}
it('waits for a measured long-article commit rather than queuing it at eight seconds', async () => {
  vi.useFakeTimers(); delayedFetch(12800);
  const pending = new ApiClient().postBatches({run_id:'article',records:[{},{}]});
  await vi.advanceTimersByTimeAsync(13000);
  expect(await pending).toEqual({ok:true,data:{accepted:2}});
});
it('still bounds a stuck ingestion request at thirty seconds', async () => {
  vi.useFakeTimers(); delayedFetch(60000);
  const pending = new ApiClient().postBatches({run_id:'article',records:[{}]});
  await vi.advanceTimersByTimeAsync(30000);
  expect(await pending).toMatchObject({ok:false,error:{code:'TIMEOUT',message:expect.stringContaining('30000ms')}});
});
it('keeps ordinary health checks bounded at eight seconds', async () => {
  vi.useFakeTimers(); delayedFetch(12800);
  const pending = new ApiClient().getHealth();
  await vi.advanceTimersByTimeAsync(8000);
  expect(await pending).toMatchObject({ok:false,error:{code:'TIMEOUT',message:expect.stringContaining('8000ms')}});
});

it('stages complete Unicode envelopes below the HTTP limit and preserves the final receipt', async () => {
  vi.stubGlobal('crypto', webcrypto);
  const calls: any[] = [];
  vi.stubGlobal('fetch', vi.fn(async (_url, options) => {
    expect(new TextEncoder().encode(options.body).length).toBeLessThanOrEqual(131072);
    const chunk = JSON.parse(options.body); calls.push(chunk);
    return {json: async () => ({ok:true,data:chunk.final ? {accepted:1,saved:1,run_id:'large'} : {staged:true}})};
  }));
  const record = {kind:'article', article_id:'retained', text:'भारत 🚀 '.repeat(20000), title:'Original'};
  expect(await new ApiClient().postBatches({run_id:'large',records:[record]}))
    .toEqual({ok:true,data:{accepted:1,saved:1,run_id:'large'}});
  const bytes=Buffer.concat(calls.map(chunk=>Buffer.from(chunk.bytes_b64,'base64')));
  expect(JSON.parse(bytes.toString('utf8'))).toEqual({run_id:'large',records:[record]});
  expect(calls.map(chunk=>chunk.ordinal)).toEqual(calls.map((_,i)=>i));
  expect(calls.slice(0,-1).every(chunk=>!chunk.final)).toBe(true);
  expect(calls.at(-1).final_sha256).toHaveLength(64);
});

it('stops upload on rejection so the worker retains the original outbox batch', async () => {
  vi.stubGlobal('crypto', webcrypto);
  const failure={ok:false,error:{code:'OFFLINE',message:'interrupted'}};
  const fetcher=vi.fn(async()=>({json:async()=>failure})); vi.stubGlobal('fetch',fetcher);
  expect(await new ApiClient().postBatches({run_id:'large',records:[{text:'x'.repeat(200000)}]})).toEqual(failure);
  expect(fetcher).toHaveBeenCalledTimes(1);
});
