import { afterEach, expect, it, vi } from 'vitest';
import { ApiClient } from './api';
afterEach(()=>vi.unstubAllGlobals());
it('lets Core apply saved channel defaults instead of forcing English',async()=>{
 const fetch=vi.fn(async(_url:any,_options:any)=>({json:async()=>({ok:true,data:{channel_id:'UC_new'}})}));vi.stubGlobal('fetch',fetch);
 await new ApiClient().addChannel({channel_id:'UC_new'});
 expect(JSON.parse(fetch.mock.calls[0][1].body)).not.toHaveProperty('preferred_languages');
});
it('preserves an explicitly selected channel language',async()=>{
 const fetch=vi.fn(async(_url:any,_options:any)=>({json:async()=>({ok:true,data:{channel_id:'UC_new'}})}));vi.stubGlobal('fetch',fetch);
 await new ApiClient().addChannel({channel_id:'UC_new',preferred_languages:['es']});
 expect(JSON.parse(fetch.mock.calls[0][1].body).preferred_languages).toEqual(['es']);
});
