import { afterEach, expect, it, vi } from 'vitest';
import { ApiClient } from './api';

afterEach(()=>{vi.useRealTimers();vi.unstubAllGlobals();});
it('keeps a valid slow backup pending until its actual completion',async()=>{
 vi.useFakeTimers();let finish:(value:any)=>void=()=>{};let signal:AbortSignal;
 vi.stubGlobal('fetch',vi.fn((_url,options)=>new Promise((resolve,reject)=>{
  finish=resolve;signal=options.signal;signal.addEventListener('abort',()=>reject(new DOMException('aborted','AbortError')));
 })));
 let settled=false;const request=new ApiClient().createBackup().then(value=>{settled=true;return value;});
 await vi.advanceTimersByTimeAsync(9000);
 expect(signal!.aborted).toBe(false);expect(settled).toBe(false);
 finish({json:async()=>({ok:true,data:{backup_file:'verified.duckdb'}})});
 expect(await request).toEqual({ok:true,data:{backup_file:'verified.duckdb'}});
});
it('retains the ordinary health deadline',async()=>{
 vi.useFakeTimers();vi.stubGlobal('fetch',vi.fn((_url,options)=>new Promise((_resolve,reject)=>{
  options.signal.addEventListener('abort',()=>reject(new DOMException('aborted','AbortError')));
 })));
 const request=new ApiClient().getHealth();await vi.advanceTimersByTimeAsync(8001);
 expect((await request).error?.code).toBe('TIMEOUT');
});
it('reports a real backup connection failure',async()=>{
 vi.stubGlobal('fetch',vi.fn().mockRejectedValue(new TypeError('Connection closed')));
 const result=await new ApiClient().createBackup();expect(result.ok).toBe(false);expect(result.error?.code).toBe('OFFLINE');
});
