// @vitest-environment jsdom
import React,{act} from 'react';
import {createRoot} from 'react-dom/client';
import {it,expect,vi} from 'vitest';
import {SourceCard} from './SourceCard';
it('shows the persisted cooldown and rejects clicks before it expires',async()=>{
 const container=document.createElement('div');const root=createRoot(container);const retry=vi.fn();(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 const data={status:'partial',items_count:134,last_attempted_at:null,last_completed_at:null,coverage_until:null,errors:[{code:'BLOCKED',message:'Source blocked',retryable:true,retry_after:new Date(Date.now()+60000).toISOString()}]} as any;
 try{
  await act(async()=>root.render(<SourceCard sourceName="youtube" title="YouTube Channels" data={data} onRetryError={retry}/>));
  const button=container.querySelector('button')!;expect(button.disabled).toBe(true);expect(container.textContent).toContain('Retry available after');expect(container.textContent).toContain('Coverage: Unknown');
  await act(async()=>button.click());expect(retry).not.toHaveBeenCalled();
  data.errors[0].retry_after=new Date(Date.now()-1000).toISOString();
  await act(async()=>root.render(<SourceCard sourceName="youtube" title="YouTube Channels" data={data} onRetryError={retry}/>));
  expect(button.disabled).toBe(false);await act(async()=>button.click());expect(retry).toHaveBeenCalledWith('youtube',undefined,'BLOCKED');
 }finally{act(()=>root.unmount());}
});

it('wave32: shows the real Go last_complete_at instead of Never',async()=>{
 const container=document.createElement('div');const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 const data={status:'idle',items_count:5899,errors:[],last_attempt_at:'2026-12-15T00:41:50Z',last_complete_at:'2026-12-15T00:03:59Z',coverage_until:null} as any;
 try{
  await act(async()=>root.render(<SourceCard sourceName="x" title="X" data={data}/>));
  expect(container.textContent).toContain('Last complete:');
  expect(container.textContent).not.toContain('Never');
  expect(container.textContent).toContain('2026');
 }finally{act(()=>root.unmount());}
});

it('passes indexing error identity to the recovery handler',async()=>{
 const container=document.createElement('div');const root=createRoot(container);const retry=vi.fn();(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 const data={status:'partial',items_count:1,last_attempted_at:null,last_completed_at:null,coverage_until:null,errors:[{code:'EMBEDDING_FAILED',message:'Saved source needs indexing',item_url:'https://x.com/a/status/123',retryable:true}]} as any;
 try{
  await act(async()=>root.render(<SourceCard sourceName="x" title="X" data={data} onRetryError={retry}/>));
  await act(async()=>container.querySelector('button')!.click());expect(retry).toHaveBeenCalledWith('x','https://x.com/a/status/123','EMBEDDING_FAILED');
 }finally{act(()=>root.unmount());}
});

it.each(['MANUAL_RUN_FAILED','SCHEDULED_X_RUN_FAILED'])('offers explicit X retry after %s while keeping permanent unrelated errors non-retryable',async(code)=>{
 const container=document.createElement('div');const root=createRoot(container);const retry=vi.fn();(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 const data={status:'error',items_count:1,errors:[{code,message:'Listener unavailable',retryable:false},{code:'PERMANENT_REJECTION',message:'Retained for review',retryable:false}]} as any;
 try{
  await act(async()=>root.render(<SourceCard sourceName="x" title="X" data={data} onRetryError={retry}/>));
  expect(container.querySelectorAll('button')).toHaveLength(1);
  await act(async()=>container.querySelector('button')!.click());expect(retry).toHaveBeenCalledWith('x',undefined,code);
 }finally{act(()=>root.unmount());}
});
