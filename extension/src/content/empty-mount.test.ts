// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest';
import { XContentCoordinator } from './x';
afterEach(() => vi.useRealTimers());
it('reports an empty X shell as mount failure rather than asserting logout', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '';
  const result = new XContentCoordinator().runPreflight(document);
  await vi.advanceTimersByTimeAsync(8000);
  expect((await result).error).toContain('X page did not mount;');
});
