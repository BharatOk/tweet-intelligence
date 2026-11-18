import {afterEach,expect,it,vi} from 'vitest';
import {handleMessage} from './worker';
import {defaultApiClient} from './api';
afterEach(()=>{vi.restoreAllMocks();vi.unstubAllGlobals();});
function setup(previous:any={}) {
 const set=vi.fn();vi.stubGlobal('chrome',{runtime:{id:'extension'},storage:{local:{get:vi.fn(async()=>previous),set}}});
 const put=vi.spyOn(defaultApiClient,'putSettings').mockResolvedValue({ok:true,data:{} as any});
 return {set,put};
}
// Real content-script senders always carry frameId; content_x.js is injected
// into the top frame only (manifest.json has no all_frames), so 0 is the truth.
const topFrame=(url='https://x.com/home')=>({id:'extension',frameId:0,tab:{id:1,url}});
it('persists only the actual handle from an authenticated X tab',async()=>{
 const {set,put}=setup();
 expect(await handleMessage({type:'X_ACCOUNT_STATE',payload:{handle:'@Actual'}},topFrame())).toMatchObject({ok:true});
 expect(put).toHaveBeenCalledWith({x:{detected_account:'@Actual'}});expect(set).toHaveBeenCalledWith({x_account_state:{reported_handle:'@Actual'}});
});
it('rejects foreign senders, subframes and non-X pages without changing settings',async()=>{
 const {put}=setup();
 for(const sender of [
   {id:'foreign',frameId:0,tab:{url:'https://x.com/home'}},
   {id:'extension',frameId:3,tab:{url:'https://x.com/home'}},
   topFrame('https://example.org'),
 ])
  expect(await handleMessage({type:'X_ACCOUNT_STATE',payload:{handle:'@Actual'}},sender)).toMatchObject({ok:false,error:{code:'UNTRUSTED_ACCOUNT_STATE'}});
 expect(put).not.toHaveBeenCalled();
});
it('coalesces unchanged identity and never caches rejected persistence',async()=>{
 const {put,set}=setup({x_account_state:{reported_handle:'@Actual'}});
 expect(await handleMessage({type:'X_ACCOUNT_STATE',payload:{handle:'@Actual'}},topFrame())).toMatchObject({ok:true,data:{coalesced:true}});expect(put).not.toHaveBeenCalled();
 put.mockResolvedValue({ok:false,error:{code:'OFFLINE',message:'Core offline'}});
 expect(await handleMessage({type:'X_ACCOUNT_STATE',payload:{handle:null}},topFrame())).toMatchObject({ok:false});expect(set).not.toHaveBeenCalled();
});
