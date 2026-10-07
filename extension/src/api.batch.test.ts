import { afterEach, expect, it, vi } from 'vitest';
import { ApiClient } from './api';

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
