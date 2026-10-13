// @vitest-environment jsdom
import React, {act} from 'react';
import {createRoot, Root} from 'react-dom/client';
import {afterEach, expect, it} from 'vitest';
import {DocumentDetailModal} from './DocumentDetailModal';

let root: Root; let container: HTMLDivElement;
const item = (language = 'en', count = 401) => ({
  id:'video1', kind:'video', title:'Complete source', source_url:'https://www.youtube.com/watch?v=video1',
  content_state:'complete', content_text:'Complete parent retained', transcript_language:language,
  transcript_is_generated:false,
  cues:Array.from({length:count}, (_, index) => ({id:String(index), text:`${language} source cue ${index}`, start_seconds:index * 2})),
} as any);
async function render(source = item()) {
  if (!root) {
    container = document.createElement('div'); document.body.append(container);
    root = createRoot(container); (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  }
  await act(async () => root.render(<DocumentDetailModal item={source} onClose={() => {}}/>));
}
const links = () => [...container.querySelectorAll<HTMLAnchorElement>('a[href*="&t="]')];
const button = (label: string) => container.querySelector<HTMLButtonElement>(`[aria-label="${label}"]`)!;
afterEach(() => {if (root) act(() => root.unmount()); root = undefined as any; container?.remove();});

it('bounds rendered cues while preserving every cue and timestamp through the final page', async () => {
  const source = item(); await render(source);
  expect(links()).toHaveLength(200);
  expect(button('Previous transcript page').disabled).toBe(true);
  const visited = links().map(link => link.parentElement!.textContent);
  await act(async () => button('Next transcript page').click());
  expect(links()).toHaveLength(200);
  expect(container.textContent).toContain('201–400 of 401 cues');
  visited.push(...links().map(link => link.parentElement!.textContent));
  await act(async () => button('Next transcript page').click());
  expect(links()).toHaveLength(1);
  expect(links()[0].href).toBe('https://www.youtube.com/watch?v=video1&t=800s');
  expect(button('Next transcript page').disabled).toBe(true);
  visited.push(...links().map(link => link.parentElement!.textContent));
  source.cues.forEach((cue: any, index: number) => expect(visited[index]).toContain(cue.text));
  expect(source.cues).toHaveLength(401);
  await act(async () => button('Previous transcript page').click());
  expect(container.textContent).toContain('201–400 of 401 cues');
});

it('resets pagination when another track of the same video is opened', async () => {
  await render();
  await act(async () => button('Next transcript page').click());
  await render(item('es'));
  expect(container.textContent).toContain('1–200 of 401 cues');
  expect(links()[0].parentElement!.textContent).toContain('es source cue 0');
  expect(button('Previous transcript page').disabled).toBe(true);
});

it('keeps short and empty transcripts usable without unnecessary paging controls', async () => {
  await render(item('en', 12)); expect(links()).toHaveLength(12);
  expect(button('Next transcript page')).toBeNull();
  await render(item('en', 0));
  expect(container.textContent).toContain('Complete parent retained');
  expect(button('Next transcript page')).toBeNull();
});

it('renders canonical X heading and blockquote block types with their intended styles', async () => {
  const blocks = ['h1','h2','h3','header','blockquote','quote','p'].map((type,index)=>({id:String(index),block_type:type,content:`block ${type}`}));
  await render({id:'article',kind:'article',content_state:'complete',source_url:'https://x.com/i/article/123',article_blocks:blocks} as any);
  for(const block of blocks){
    const node=[...container.querySelectorAll('div')].find(e=>e.textContent===block.content)!;
    expect(node.style.fontWeight).toBe(['h1','h2','h3','header'].includes(block.block_type)?'700':'400');
    if(['blockquote','quote'].includes(block.block_type))expect(node.style.paddingLeft).toBe('10px');
  }
});
