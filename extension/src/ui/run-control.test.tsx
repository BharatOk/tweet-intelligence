// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, expect, it, vi } from 'vitest';
const mocks=vi.hoisted(()=>({status:{} as any,pause:vi.fn(),resume:vi.fn()}));
vi.mock('../api',()=>({defaultApiClient:{
  getStatus:async()=>({ok:true,data:mocks.status}),getChannels:async()=>({ok:true,data:[]}),
  pauseRun:mocks.pause,resumeRun:mocks.resume,
}}));
vi.mock('../outbox',()=>({defaultOutbox:{count:async()=>0}}));
import { FullApp } from './app';
import { PopupApp } from './popup';
afterEach(()=>vi.unstubAllGlobals());
for(const [name,Component] of [['app',FullApp],['popup',PopupApp]] as const){
  for(const [state,label,type] of [['running','Pause','PAUSE_RUN'],['paused','Resume','RESUME_RUN']] as const){
    it(`${name} ${label} controls the actual collector through the worker`,async()=>{
      mocks.status={active_run:{run_id:'retained',status:state},sources:{x:{status:state,items_count:0,errors:[]}},counters:{},accounts:{is_matched:true}};
      mocks.pause.mockReset();mocks.resume.mockReset();
      const sendMessage=vi.fn(async()=>({ok:true,data:{collector_pause_acknowledged:true}}));
      vi.stubGlobal('chrome',{runtime:{sendMessage}});
      (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
      const container=document.createElement('div');const root=createRoot(container);
      try{
        await act(async()=>root.render(<Component/>));
        const button=[...container.querySelectorAll('button')].find(b=>b.textContent?.trim()===label);
        expect(button).toBeDefined();
        await act(async()=>button!.dispatchEvent(new MouseEvent('click',{bubbles:true})));
        expect(sendMessage).toHaveBeenCalledWith({type,payload:{run_id:'retained'}});
        expect(mocks.pause).not.toHaveBeenCalled();expect(mocks.resume).not.toHaveBeenCalled();
      }finally{act(()=>root.unmount());}
    });
  }
}
