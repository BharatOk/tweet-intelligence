import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { describe, expect, it, vi } from 'vitest';
import { ApiClient } from '../extension/src/api';
import { LibraryView } from '../extension/src/ui/components/LibraryView';

describe('LibraryView search failures', () => {
  it('shows a request error instead of the empty-results message when search rejects', async () => {
    const originalWindow = global.window;
    const originalDocument = global.document;
    const originalActEnvironment = (globalThis as any).IS_REACT_ACT_ENVIRONMENT;
    const dom = new (await import('jsdom')).JSDOM('<!DOCTYPE html><html><body><div id="root"></div></body></html>');
    global.window = dom.window as any;
    global.document = dom.window.document as any;
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;

    const api = { search: vi.fn().mockRejectedValue(new Error('private query text')) } as unknown as ApiClient;
    const rootElement = dom.window.document.getElementById('root')!;
    const root = createRoot(rootElement);

    try {
      await act(async () => {
        root.render(React.createElement(LibraryView, { api }));
      });

      expect(rootElement.textContent).toContain('Could not load library items (LIBRARY_REQUEST_FAILED)');
      expect(rootElement.textContent).not.toContain('No matching documents found.');
      expect(rootElement.textContent).not.toContain('private query text');
    } finally {
      await act(async () => root.unmount());
      global.window = originalWindow;
      global.document = originalDocument;
      (globalThis as any).IS_REACT_ACT_ENVIRONMENT = originalActEnvironment;
      dom.window.close();
    }
  });

  it('keeps results and loading state owned by the latest overlapping search', async () => {
    const originalWindow = global.window;
    const originalDocument = global.document;
    const originalActEnvironment = (globalThis as any).IS_REACT_ACT_ENVIRONMENT;
    const dom = new (await import('jsdom')).JSDOM('<!DOCTYPE html><html><body><div id="root"></div></body></html>');
    global.window = dom.window as any;
    global.document = dom.window.document as any;
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;

    const deferred = () => {
      let resolve!: (value: any) => void;
      let reject!: (reason?: unknown) => void;
      const promise = new Promise<any>((res, rej) => {
        resolve = res;
        reject = rej;
      });
      return { promise, resolve, reject };
    };
    const requests = [deferred(), deferred(), deferred(), deferred()];
    const api = {
      search: vi.fn()
        .mockReturnValueOnce(requests[0].promise)
        .mockReturnValueOnce(requests[1].promise)
        .mockReturnValueOnce(requests[2].promise)
        .mockReturnValueOnce(requests[3].promise),
    } as unknown as ApiClient;
    const rootElement = dom.window.document.getElementById('root')!;
    const root = createRoot(rootElement);
    const submit = async () => act(async () => {
      rootElement.querySelector('form')!.dispatchEvent(new dom.window.Event('submit', { bubbles: true, cancelable: true }));
    });
    const response = (id: string) => ({ ok: true, data: { items: [{ id, title: `Result ${id}`, content_text: `Text ${id}` }], total: 1 } });

    try {
      await act(async () => root.render(React.createElement(LibraryView, { api })));
      await submit(); // B starts while initial request A is pending.

      await act(async () => requests[1].resolve(response('B'))); // B completes before A.
      expect(rootElement.textContent).toContain('Result B');
      await act(async () => requests[0].reject(new Error('stale request A failed')));
      expect(rootElement.textContent).toContain('Result B');
      expect(rootElement.textContent).not.toContain('LIBRARY_REQUEST_FAILED');

      await submit(); // C starts.
      await submit(); // D supersedes C and remains pending.
      await act(async () => requests[2].resolve(response('C')));
      expect(rootElement.textContent).toContain('Loading library items...');
      expect(rootElement.textContent).not.toContain('Result C');
      await act(async () => requests[3].resolve(response('D')));
      expect(rootElement.textContent).toContain('Result D');
      expect(rootElement.textContent).not.toContain('Loading library items...');
    } finally {
      await act(async () => root.unmount());
      global.window = originalWindow;
      global.document = originalDocument;
      (globalThis as any).IS_REACT_ACT_ENVIRONMENT = originalActEnvironment;
      dom.window.close();
    }
  });
});
