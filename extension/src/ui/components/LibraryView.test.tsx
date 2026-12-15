// @vitest-environment jsdom
import React, {act} from 'react';
import {createRoot, Root} from 'react-dom/client';
import {afterEach, expect, it, vi} from 'vitest';
import {LibraryView} from './LibraryView';

let root: Root; let container: HTMLDivElement;
async function render(api: any) {
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container); (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  await act(async () => root.render(<LibraryView api={api}/>));
}
afterEach(() => {if (root) act(() => root.unmount()); container?.remove();});

it('applies author/date/status criteria before paging and keeps unsubmitted drafts separate', async () => {
  const search=vi.fn(async (_params:any) => ({ok:true,data:{total:101,items:Array.from({length:50},(_,i)=>({id:String(i),kind:'tweet',clean_text:'Source'}))}}));
  await render({search});
  const setValue=async(label:string,value:string)=>{
    const field=container.querySelector<HTMLInputElement|HTMLSelectElement>(`[aria-label="${label}"]`)!;
    await act(async()=>{Object.getOwnPropertyDescriptor(field.tagName==='SELECT'?HTMLSelectElement.prototype:HTMLInputElement.prototype,'value')!.set!.call(field,value);field.dispatchEvent(new Event(field.tagName==='SELECT'?'change':'input',{bubbles:true}));});
  };
  await setValue('Author handle, name, or alias','@sama');
  await setValue('Published within the last days','7');
  await setValue('Capture status','partial');
  await act(async()=>container.querySelector('form')!.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true})));
  expect(search.mock.calls.at(-1)![0]).toMatchObject({author:'@sama',days:7,capture_status:'partial',offset:0});
  await setValue('Author handle, name, or alias','unsent draft');
  await act(async()=>container.querySelector<HTMLButtonElement>('[aria-label="Next page"]')!.click());
  expect(search.mock.calls.at(-1)![0]).toMatchObject({author:'@sama',days:7,capture_status:'partial',offset:50});
});

it('shows author ambiguity candidates rather than an empty-library claim', async () => {
  await render({search:async()=>({ok:false,error:{code:'AMBIGUOUS_AUTHOR',details:{candidates:['alex_ai','alex_ais']}}})});
  expect(container.textContent).toContain('alex_ai');expect(container.textContent).toContain('alex_ais');
  expect(container.textContent).not.toContain('No matching documents found.');
});

it('rejects fractional date windows without issuing a broader search', async () => {
  const search=vi.fn(async (_params:any)=>({ok:true,data:{total:0,items:[]}}));
  await render({search});
  const field=container.querySelector<HTMLInputElement>('[aria-label="Published within the last days"]')!;
  await act(async()=>{Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value')!.set!.call(field,'1.5');field.dispatchEvent(new Event('input',{bubbles:true}));});
  await act(async()=>container.querySelector('form')!.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true})));
  expect(search).toHaveBeenCalledTimes(1);
  expect(container.textContent).toContain('Enter a whole number of days');
});

it('requests fresh owner status when Library succeeds while connection state is offline', async () => {
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container); (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const onCoreReady = vi.fn();
  const api = {search: vi.fn(async () => ({ok:true, data:{total:0, items:[]}}))};
  await act(async () => root.render(<LibraryView api={api as any} coreConnected={false} onCoreReady={onCoreReady}/>));
  expect(onCoreReady).toHaveBeenCalledTimes(1);
  api.search.mockResolvedValueOnce({ok:false, error:{code:'SEARCH_ERROR'}} as any);
  await act(async () => container.querySelector('form')!.dispatchEvent(new Event('submit', {bubbles:true, cancelable:true})));
  expect(onCoreReady).toHaveBeenCalledTimes(1);
});

it('loads the exact stored transcript track and exposes real timestamp links', async () => {
  const api = {search: vi.fn(async () => ({ok:true, data:{total:1, items:[{id:'video1',kind:'youtube',title:'Video title',clean_text:'Search excerpt',url:'https://www.youtube.com/watch?v=video1',language:'en',is_generated:false}]}})),
    getTranscript: vi.fn(async () => ({ok:true,data:{text:'Full source parent',language:'en',is_generated:false,content_state:'complete',cues:[{text:'First source cue',start_ms:1200,end_ms:2300},{text:'Final source cue',start_ms:6100,end_ms:8200}]}}))};
  await render(api);
  await act(async () => container.querySelector<HTMLElement>('[role=button]')!.click());
  expect(api.getTranscript).toHaveBeenCalledWith('video1','en',false,false);
  const modal = container.querySelector('[role=dialog]')!;
  expect(modal.textContent).toContain('TRANSCRIPT CUES (2)');
  expect(modal.textContent).toContain('Final source cue');
  expect(modal.textContent).toContain('Transcript: en · Manual');
  expect([...modal.querySelectorAll('a')].map(a=>a.href)).toContain('https://www.youtube.com/watch?v=video1&t=6s');
});

it('fetches the full article parent instead of reusing its search excerpt', async () => {
  const api = {search: vi.fn(async () => ({ok:true,data:{total:1,items:[{id:'article1',kind:'article',clean_text:'Short excerpt'}]}})),
    getArticle: vi.fn(async () => ({ok:true,data:{text:'Complete parent ending',blocks:[{type:'paragraph',text:'Complete parent ending'}],content_state:'complete'}}))};
  await render(api);
  await act(async () => container.querySelector<HTMLElement>('[role=button]')!.click());
  expect(api.getArticle).toHaveBeenCalledWith('article1');
  expect(container.querySelector('[role=dialog]')!.textContent).toContain('Complete parent ending');
});

it('pages beyond the first50 documents and labels degraded keyword retrieval', async () => {
  const search = vi.fn(async ({offset}: any) => ({ok:true,data:{total:101,degraded:true,items:Array.from({length:50},(_,i)=>({id:String(offset+i),kind:'tweet',clean_text:`Source ${offset+i}`}))}}));
  await render({search});
  expect(container.textContent).toContain('Semantic model unavailable');
  expect(container.querySelector<HTMLButtonElement>('[aria-label="Previous page"]')!.disabled).toBe(true);
  await act(async () => container.querySelector<HTMLButtonElement>('[aria-label="Next page"]')!.click());
  expect(search.mock.calls.at(-1)![0].offset).toBe(50);
  expect(container.textContent).toContain('51–100 of 101');
  await act(async () => container.querySelector<HTMLButtonElement>('[aria-label="Previous page"]')!.click());
  expect(search.mock.calls.at(-1)![0].offset).toBe(0);
});

it('wave33: renders inline media thumbnails with Vision/OCR badges and Has Media filter', async () => {
  const search = vi.fn(async (_params: any) => ({ok:true,data:{total:1,items:[{
    id:'t9', kind:'tweet', clean_text:'chart &amp; numbers &#39;growth&#39;', author_handle:'@alice',
    media:[{media_index:0, media_url:'https://pbs.twimg.com/x.jpg', serve_url:'/v1/media/x/t9_0.jpg', vision_summary:'Growth chart', ocr_text:'Revenue'}],
  }]}}));
  await render({search, baseUrl:'http://127.0.0.1:3010'} as any);
  const img = container.querySelector('img');
  expect(img?.getAttribute('src')).toBe('http://127.0.0.1:3010/v1/media/x/t9_0.jpg');
  expect(img?.getAttribute('loading')).toBe('lazy');
  expect(container.textContent).toContain('Vision');
  // Wave 34 (Gemini): OCR badge renamed to 'Text' as media is vision-LLM-only.
  expect(container.textContent).toContain('Text');
  // HTML entities decoded on cards (Wave 32 P2-9)
  expect(container.textContent).toContain("chart & numbers 'growth'");
  expect(container.textContent).not.toContain('&amp;');
  const toggle = [...container.querySelectorAll('button')].find(b => b.textContent?.trim() === 'Has Media')!;
  expect(toggle).toBeTruthy();
  await act(async () => toggle.click());
  expect(search.mock.calls.at(-1)![0]).toMatchObject({has_media:true, offset:0});
});

it('keeps keyboard focus in the document and returns it to the opener', async () => {
  const api = {search: vi.fn(async () => ({ok:true,data:{total:1,items:[{id:'focus1',kind:'tweet',clean_text:'Focus source'}]}})),
    getTweet: vi.fn(async () => ({ok:true,data:{clean_text:'Full focus source',content_state:'complete'}}))};
  await render(api);
  const opener = container.querySelector<HTMLElement>('[role=button]')!; opener.focus();
  await act(async () => opener.click());
  const dialog = container.querySelector<HTMLElement>('[role=dialog]')!;
  const first = dialog.querySelector<HTMLButtonElement>('[aria-label="Close document modal"]')!;
  const buttons = dialog.querySelectorAll<HTMLButtonElement>('button'); const last = buttons[buttons.length-1];
  expect(document.activeElement).toBe(first);
  await act(async () => window.dispatchEvent(new KeyboardEvent('keydown',{key:'Tab',shiftKey:true,cancelable:true})));
  expect(document.activeElement).toBe(last);
  await act(async () => window.dispatchEvent(new KeyboardEvent('keydown',{key:'Tab',cancelable:true})));
  expect(document.activeElement).toBe(first);
  await act(async () => window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',cancelable:true})));
  expect(container.querySelector('[role=dialog]')).toBeNull();
  expect(document.activeElement).toBe(opener);
});
