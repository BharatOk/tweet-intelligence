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
});
