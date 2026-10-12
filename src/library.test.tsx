// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { describe, expect, it, vi } from 'vitest';
import { ApiClient } from '../extension/src/api';
import { LibraryView } from '../extension/src/ui/components/LibraryView';

describe('LibraryView search failures', () => {
  it('loads thread detail by thread id and shows its partial coverage', async () => {
    const originalWindow = global.window;
    const originalDocument = global.document;
    const originalActEnvironment = (globalThis as any).IS_REACT_ACT_ENVIRONMENT;
    const dom = new (await import('jsdom')).JSDOM('<!DOCTYPE html><html><body><div id="root"></div></body></html>');
    global.window = dom.window as any;
    global.document = dom.window.document as any;
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    const api = {
      search: vi.fn()
        .mockResolvedValueOnce({ ok: true, data: { items: [], total: 0 } })
        .mockResolvedValueOnce({ ok: true, data: { items: [{ id: 'thread-1', kind: 'thread', url: 'https://x.com/user/status/root-1', date: new Date().toISOString(), author: '@user', capture_status: 'partial', coverage_state: 'partial', clean_text: 'Thread first part', thread_nodes: [{ id: 'root-1', ordinal: 0, author_handle: 'user', text: 'Thread first part' }] }], total: 1 } }),
      getThread: vi.fn().mockResolvedValue({ ok: true, data: { thread_id: 'thread-1', root_tweet_id: 'root-1', coverage_state: 'partial', members: '[]' } }),
    } as unknown as ApiClient;
    const rootElement = dom.window.document.getElementById('root')!;
    const root = createRoot(rootElement);

    try {
      await act(async () => root.render(React.createElement(LibraryView, { api })));
      await act(async () => {
        Array.from(rootElement.querySelectorAll('button')).find((button) => button.textContent === 'thread')!.click();
      });
      expect(api.search).toHaveBeenLastCalledWith({ query: '', kind: 'thread', limit: 50, offset: 0 });
      expect(rootElement.textContent).toContain('1 items');
      await act(async () => {
        rootElement.querySelector('[role="button"].ti-card')!.dispatchEvent(new dom.window.MouseEvent('click', { bubbles: true }));
      });
      expect(api.getThread).toHaveBeenCalledWith('thread-1');
      expect(rootElement.textContent).toContain('Thread coverage: partial');
      expect(rootElement.textContent).toContain('THREAD SEQUENCE (1 TWEETS)');
      expect(rootElement.textContent).toContain('Thread first part');
    } finally {
      await act(async () => root.unmount());
      global.window = originalWindow;
      global.document = originalDocument;
      (globalThis as any).IS_REACT_ACT_ENVIRONMENT = originalActEnvironment;
      dom.window.close();
    }
  });

  it('recovers the current filter after Core reconnects without retrying each connected render', async () => {
    const originalWindow = global.window;
    const originalDocument = global.document;
    const originalActEnvironment = (globalThis as any).IS_REACT_ACT_ENVIRONMENT;
    const dom = new (await import('jsdom')).JSDOM('<!DOCTYPE html><html><body><div id="root"></div></body></html>');
    global.window = dom.window as any;
    global.document = dom.window.document as any;
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    const api = { search: vi.fn()
      .mockResolvedValueOnce({ ok: false, error: { code: 'OFFLINE' } })
      .mockResolvedValueOnce({ ok: false, error: { code: 'OFFLINE' } })
      .mockResolvedValue({ ok: true, data: { items: [{ id: 'recovered', kind: 'thread', content_text: 'Recovered thread' }], total: 1 } })
    } as unknown as ApiClient;
    const rootElement = dom.window.document.getElementById('root')!;
    const root = createRoot(rootElement);
    try {
      await act(async () => root.render(React.createElement(LibraryView, { api, coreConnected: false })));
      await act(async () => Array.from(rootElement.querySelectorAll('button')).find(button => button.textContent === 'thread')!.click());
      expect(rootElement.textContent).toContain('OFFLINE');
      await act(async () => root.render(React.createElement(LibraryView, { api, coreConnected: true })));
      expect(api.search).toHaveBeenLastCalledWith({ query: '', kind: 'thread', limit: 50, offset: 0 });
      expect(rootElement.textContent).toContain('Recovered thread');
      expect(rootElement.textContent).not.toContain('OFFLINE');
      await act(async () => root.render(React.createElement(LibraryView, { api, coreConnected: true })));
      expect(api.search).toHaveBeenCalledTimes(3);
    } finally {
      await act(async () => root.unmount());
      global.window = originalWindow;
      global.document = originalDocument;
      (globalThis as any).IS_REACT_ACT_ENVIRONMENT = originalActEnvironment;
      dom.window.close();
    }
  });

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
