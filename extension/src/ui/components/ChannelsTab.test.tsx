// @vitest-environment jsdom
import React, {act} from 'react';
import {createRoot, Root} from 'react-dom/client';
import {afterEach, expect, it, vi} from 'vitest';
import {ChannelsTab} from './ChannelsTab';

let root: Root;
let container: HTMLDivElement;
async function render(save: ReturnType<typeof vi.fn>) {
  container=document.createElement('div');document.body.append(container);
  root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
  await act(async()=>root.render(<ChannelsTab
    channels={[{channel_id:'UC_test',title:'Test channel',name:'Test channel',preferred_languages:['en'],enabled:true} as any]}
    isLoading={false} onResolveChannel={vi.fn()} onAddChannel={vi.fn()}
    onToggleChannel={vi.fn()} onDeleteChannel={vi.fn()} onUpdateLanguages={save}/>));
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
afterEach(()=>{if(root)act(()=>root.unmount());container?.remove();});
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
