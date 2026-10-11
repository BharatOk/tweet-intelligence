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
  expect(button.disabled).toBe(false);await act(async()=>button.click());expect(retry).toHaveBeenCalledWith('youtube',undefined);
 }finally{act(()=>root.unmount());}
});
