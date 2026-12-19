// @vitest-environment jsdom
import React, {act} from 'react';
import {createRoot, Root} from 'react-dom/client';
import {afterEach, beforeEach, expect, it, vi, type MockInstance} from 'vitest';
import {ChannelsTab} from './ChannelsTab';
import {defaultApiClient} from '../../api';

type ChannelRecord = React.ComponentProps<typeof ChannelsTab>['channels'][number];
type ChannelVideoRecord = NonNullable<Awaited<ReturnType<typeof defaultApiClient.getChannelVideos>>['data']>['items'][number];
type ErrorRecord = NonNullable<Awaited<ReturnType<typeof defaultApiClient.getYoutubeErrors>>['data']>['items'][number];

type ChannelVideosSpy = MockInstance<typeof defaultApiClient.getChannelVideos>;
type YoutubeErrorsSpy = MockInstance<typeof defaultApiClient.getYoutubeErrors>;
let getChannelVideosSpy: ChannelVideosSpy;
let getYoutubeErrorsSpy: YoutubeErrorsSpy;
const setActEnv = () => {
  (globalThis as typeof globalThis & {IS_REACT_ACT_ENVIRONMENT?: boolean}).IS_REACT_ACT_ENVIRONMENT = true;
};
const makeChannel = (overrides: Partial<ChannelRecord> & {channel_id: string; name?: string}): ChannelRecord => {
  const {channel_id, ...rest} = overrides;
  return {
    channel_id,
    handle: rest.handle ?? null,
    rss_url: rest.rss_url ?? '',
    enabled: rest.enabled ?? true,
    preferred_languages: rest.preferred_languages ?? ['en'],
    last_checked_at: rest.last_checked_at ?? null,
    status: rest.status ?? 'idle',
    title: rest.title ?? rest.name ?? 'Test channel',
    ...rest,
  };
};

beforeEach(()=>{
  getChannelVideosSpy = vi.spyOn(defaultApiClient,'getChannelVideos').mockResolvedValue({ok:true,data:{channel_id:'UC_test',items:[],total:0,limit:100,offset:0}});
  getYoutubeErrorsSpy = vi.spyOn(defaultApiClient,'getYoutubeErrors').mockResolvedValue({ok:true,data:{items:[],total:0,has_more:false,source:'youtube'}});
});
let root: Root;
let container: HTMLDivElement;
async function render(save: ReturnType<typeof vi.fn>, toggle=vi.fn(), remove=vi.fn(), add=vi.fn()) {
  container=document.createElement('div');document.body.append(container);
  root=createRoot(container);setActEnv();
  await act(async()=>root.render(<ChannelsTab
    channels={[makeChannel({channel_id:'UC_test',title:'Test channel',name:'Test channel',preferred_languages:['en'],enabled:true})]}
    isLoading={false} onResolveChannel={vi.fn().mockResolvedValue({channel_id:'UC_new',title:'New channel',canonical_url:'https://www.youtube.com/channel/UC_new'})} onAddChannel={add}
    onToggleChannel={toggle} onDeleteChannel={remove} onUpdateLanguages={save}/>));
}
async function saveDraft(value:string) {
  const input=container.querySelector<HTMLInputElement>('[aria-label="Preferred languages for Test channel"]')!;
  await act(async()=>{
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value')!.set!.call(input,value);
    input.dispatchEvent(new Event('input',{bubbles:true}));
  });
  await act(async()=>container.querySelector<HTMLButtonElement>('[aria-label="Save languages for Test channel"]')!.click());
  return input;
}
afterEach(()=>{if(root)act(()=>root.unmount());container?.remove();vi.restoreAllMocks();});

async function renderWith(channel:ChannelRecord, videos:Partial<ChannelVideoRecord>[]=[], errors:Partial<ErrorRecord>[]=[]) {
  getChannelVideosSpy.mockResolvedValue({ok:true,data:{channel_id:channel.channel_id,items:videos as ChannelVideoRecord[],total:videos.length,limit:100,offset:0}});
  getYoutubeErrorsSpy.mockResolvedValue({ok:true,data:{items:errors as ErrorRecord[],total:errors.length,has_more:false,source:'youtube'}});
  container=document.createElement('div');document.body.append(container);
  root=createRoot(container);setActEnv();
  await act(async()=>root.render(<ChannelsTab
    channels={[channel]}
    isLoading={false} onResolveChannel={vi.fn()} onAddChannel={vi.fn()}
    onToggleChannel={vi.fn()} onDeleteChannel={vi.fn()}/>));
}

it('derives stored / not-yet-stored / needs-attention counts from transcript status',async()=>{
  await renderWith(
    makeChannel({channel_id:'UC_test',title:'Test channel',name:'Test channel',preferred_languages:['en'],enabled:true}),
    [
      {video_id:'v1',title:'One',transcript_status:'complete',transcript_error:null},
      {video_id:'v2',title:'Two',transcript_status:'pending',transcript_error:null},
      {video_id:'v3',title:'Three',transcript_status:'captions_disabled',transcript_error:'no captions'},
      {video_id:'v4',title:'Four',transcript_status:'failed',transcript_error:'boom'},
    ]);
  expect(container.textContent).toContain('Stored: 1 of 4');
  expect(container.textContent).toContain('Not yet stored: 1');
  expect(container.textContent).toContain('Needs attention: 2');
  expect(container.textContent).toContain('2 video transcript error(s)');
  expect(container.textContent).toContain('no captions');
  expect(container.textContent).toContain('Captions disabled'); // generic label from status
});

it('labels a stale transcript_error on a pending video as last attempt, not a current failure',async()=>{
  await renderWith(
    makeChannel({channel_id:'UC_test',title:'Test channel',name:'Test channel',preferred_languages:['en'],enabled:true}),
    [{video_id:'v1',title:'One',transcript_status:'pending',transcript_error:'stale network error'}]);
  expect(container.textContent).toContain('Stored: 0 of 1');
  expect(container.textContent).not.toContain('video transcript error(s)'); // not counted as failing
  expect(container.textContent).toContain('last-attempt error');
  expect(container.textContent).toContain('Last attempt: stale network error');
});

it('renders current channel last_error and generic ledger errors with no code special-casing',async()=>{
  await renderWith(
    makeChannel({channel_id:'UC_test',title:'Test channel',name:'Test channel',preferred_languages:['en'],enabled:true,
      last_error:'Video type is unverified'}),
    [],
    [{code:'A_BRAND_NEW_FUTURE_CODE',message:'future failure text',source:'youtube',resolved:false,last_seen_at:'2026-11-20T00:00:00Z'}]);
  expect(container.textContent).toContain('Channel: Video type is unverified');
  expect(container.textContent).toContain('A_BRAND_NEW_FUTURE_CODE');
  expect(container.textContent).toContain('future failure text');
  expect(container.querySelectorAll('[role="alert"]').length).toBeGreaterThan(0);
});
it('saves ordered language codes and confirms persistence only after acceptance',async()=>{
  const save=vi.fn().mockResolvedValue(true);await render(save);
  await saveDraft('es, en, es');
  expect(save).toHaveBeenCalledWith('UC_test',['es','en']);
  expect(container.textContent).toContain('Saved. Applies to the next channel run.');
});
it('rejects empty or human language names before sending a request',async()=>{
  const save=vi.fn();await render(save);
  for(const value of ['', 'English']) {
    await saveDraft(value);
    expect(container.textContent).toContain('Enter language codes');
  }
  expect(save).not.toHaveBeenCalled();
});
it('preserves the draft and reports a rejected save without a success message',async()=>{
  const save=vi.fn().mockRejectedValue(new Error('Core unavailable'));await render(save);
  const input=await saveDraft('es, en');
  expect(input.value).toBe('es, en');
  expect(container.textContent).toContain('Core unavailable');
  expect(container.textContent).not.toContain('Saved.');
  expect(container.querySelector<HTMLButtonElement>('[aria-label="Save languages for Test channel"]')!.disabled).toBe(false);
});

it('keeps tracking and reports a rejected toggle without unhandled rejection',async()=>{
 const toggle=vi.fn().mockRejectedValue(new Error('Core unavailable'));
 await render(vi.fn(),toggle);
 await act(async()=>container.querySelector<HTMLInputElement>('input[type="checkbox"]')!.click());
 expect(toggle).toHaveBeenCalledWith('UC_test',false);
 expect(container.textContent).toContain('Core unavailable');
 expect(container.querySelector<HTMLInputElement>('input[type="checkbox"]')!.checked).toBe(true);
 expect(container.querySelector<HTMLInputElement>('input[type="checkbox"]')!.disabled).toBe(false);
});
it('keeps removal confirmation open after rejection and allows retry',async()=>{
 const remove=vi.fn().mockRejectedValueOnce(new Error('Storage unavailable')).mockResolvedValueOnce(undefined);
 await render(vi.fn(),vi.fn(),remove);
 await act(async()=>container.querySelector<HTMLButtonElement>('[aria-label="Remove Test channel"]')!.click());
 const confirm=()=>Array.from(container.querySelectorAll('button')).find(b=>b.textContent==='Stop Tracking')!;
 await act(async()=>confirm().click());
 expect(container.querySelector('[role="dialog"]')!.textContent).toContain('Storage unavailable');
 expect(confirm().disabled).toBe(false);
 await act(async()=>confirm().click());
 expect(container.querySelector('[role="dialog"]')).toBeNull();
 expect(remove).toHaveBeenCalledTimes(2);
});

it('shows failed addition inside the retained dialog and permits retry',async()=>{
 const add=vi.fn().mockRejectedValueOnce(new Error('Storage unavailable')).mockResolvedValueOnce(true);
 await render(vi.fn(),vi.fn(),vi.fn(),add);
 const input=container.querySelector<HTMLInputElement>('#channel-input')!;
 await act(async()=>{
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value')!.set!.call(input,'@new_channel');
  input.dispatchEvent(new Event('input',{bubbles:true}));
 });
 await act(async()=>Array.from(container.querySelectorAll('button')).find(b=>b.textContent==='Add')!.click());
 const confirm=()=>Array.from(container.querySelectorAll('button')).find(b=>b.textContent==='Confirm Add')!;
 await act(async()=>confirm().click());
 expect(container.querySelector('[role="dialog"] [role="alert"]')!.textContent).toBe('Storage unavailable');
 expect(confirm().disabled).toBe(false);
 await act(async()=>confirm().click());
 expect(container.querySelector('[role="dialog"]')).toBeNull();
 expect(add).toHaveBeenCalledTimes(2);
});

it('focuses removal Cancel, traps navigation and restores the opener on Escape',async()=>{
 await render(vi.fn());
 const opener=container.querySelector<HTMLButtonElement>('[aria-label="Remove Test channel"]')!;
 opener.focus();await act(async()=>opener.click());
 const dialog=container.querySelector('[role="dialog"]')!;
 const buttons=dialog.querySelectorAll<HTMLButtonElement>('button');
 expect(document.activeElement).toBe(buttons[0]);
 await act(async()=>buttons[0].dispatchEvent(new KeyboardEvent('keydown',{key:'Tab',shiftKey:true,bubbles:true,cancelable:true})));
 expect(document.activeElement).toBe(buttons[1]);
 await act(async()=>buttons[1].dispatchEvent(new KeyboardEvent('keydown',{key:'Tab',bubbles:true,cancelable:true})));
 expect(document.activeElement).toBe(buttons[0]);
 await act(async()=>window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',cancelable:true})));
 expect(container.querySelector('[role="dialog"]')).toBeNull();
 expect(document.activeElement).toBe(opener);
});

it('does not dismiss removal while its request is pending',async()=>{
 let complete!:()=>void;
 const remove=vi.fn(()=>new Promise<void>(resolve=>{complete=resolve;}));
 await render(vi.fn(),vi.fn(),remove);
 await act(async()=>container.querySelector<HTMLButtonElement>('[aria-label="Remove Test channel"]')!.click());
 await act(async()=>Array.from(container.querySelectorAll('button')).find(b=>b.textContent==='Stop Tracking')!.click());
 await act(async()=>window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',cancelable:true})));
 expect(container.querySelector('[role="dialog"]')).not.toBeNull();
 await act(async()=>complete());
 expect(container.querySelector('[role="dialog"]')).toBeNull();
});

it('focuses preview Close and restores channel input after keyboard cancellation',async()=>{
 await render(vi.fn());
 const input=container.querySelector<HTMLInputElement>('#channel-input')!;
 await act(async()=>{
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value')!.set!.call(input,'@new_channel');
  input.dispatchEvent(new Event('input',{bubbles:true}));
 });
 input.focus();
 await act(async()=>input.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true})));
 expect(document.activeElement).toBe(container.querySelector('[aria-label="Close modal"]'));
 await act(async()=>window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',cancelable:true})));
 expect(container.querySelector('[role="dialog"]')).toBeNull();
 expect(document.activeElement).toBe(input);
});

it('wave109: preserves server stored_count, pending_count, attention_count on initial load', async () => {
  getChannelVideosSpy.mockResolvedValue({
    ok: true,
    data: {
      channel_id: 'UC_srv',
      items: [{ video_id: 'v1', title: 'One', transcript_status: 'complete', transcript_error: null } as ChannelVideoRecord],
      total: 42,
      limit: 500,
      offset: 0,
      stored_count: 30,
      pending_count: 7,
      attention_count: 5,
    },
  });
  getYoutubeErrorsSpy.mockResolvedValue({ ok: true, data: { items: [], total: 0, has_more: false, source: 'youtube' } });
  container = document.createElement('div');
  document.body.append(container);
  root = createRoot(container);
  setActEnv();
  await act(async () =>
    root.render(
      <ChannelsTab
        channels={[makeChannel({ channel_id: 'UC_srv', title: 'Server Counts', name: 'Server Counts', preferred_languages: ['en'], enabled: true })]}
        isLoading={false}
        onResolveChannel={vi.fn()}
        onAddChannel={vi.fn()}
        onToggleChannel={vi.fn()}
        onDeleteChannel={vi.fn()}
      />,
    ),
  );
  expect(container.textContent).toContain('Stored: 30 of 42');
  expect(container.textContent).toContain('Not yet stored: 7');
  expect(container.textContent).toContain('Needs attention: 5');

  // Wave 110: manual Refresh (loadVideos) also preserves updated server counts.
  getChannelVideosSpy.mockResolvedValueOnce({
    ok: true,
    data: {
      channel_id: 'UC_srv',
      items: [{ video_id: 'v1', title: 'One', url: 'https://www.youtube.com/watch?v=v1', published_at: null, transcript_status: 'complete', transcript_error: null }],
      total: 45,
      limit: 500,
      offset: 0,
      stored_count: 35,
      pending_count: 6,
      attention_count: 4,
    },
  });
  const refreshBtn = container.querySelector('[aria-label="Refresh video status for Server Counts"]') as HTMLButtonElement | null;
  expect(refreshBtn).not.toBeNull();
  await act(async () => {
    refreshBtn!.click();
  });
  expect(container.textContent).toContain('Stored: 35 of 45');
  expect(container.textContent).toContain('Not yet stored: 6');
  expect(container.textContent).toContain('Needs attention: 4');
});
