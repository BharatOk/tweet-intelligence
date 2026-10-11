// @vitest-environment jsdom
import React, {act} from 'react';
import {createRoot, Root} from 'react-dom/client';
import {afterEach, expect, it, vi} from 'vitest';
import {ChannelsTab} from './ChannelsTab';

let root: Root;
let container: HTMLDivElement;
async function render(save: ReturnType<typeof vi.fn>, toggle=vi.fn(), remove=vi.fn(), add=vi.fn()) {
  container=document.createElement('div');document.body.append(container);
  root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
  await act(async()=>root.render(<ChannelsTab
    channels={[{channel_id:'UC_test',title:'Test channel',name:'Test channel',preferred_languages:['en'],enabled:true} as any]}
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
