import { afterEach, expect, it, vi } from 'vitest';
import { withTimeout } from './worker';
afterEach(() => vi.useRealTimers());

it('worker extraction survives 60 offline seconds and still enforces its online deadline', async () => {
  vi.useFakeTimers();
  let paused = false;
  let settled = false;
  const pending = withTimeout(new Promise(() => {}), 40_000, 'online deadline', () => paused)
    .catch(error => { settled = true; return error; });
  await vi.advanceTimersByTimeAsync(1000);
  paused = true;
  await vi.advanceTimersByTimeAsync(60_000);
  expect(settled).toBe(false);
  paused = false;
  await vi.advanceTimersByTimeAsync(40_000);
  expect(((await pending) as Error).message).toBe('online deadline');
});

it('worker Stop interrupts a paused request within 200ms', async () => {
  vi.useFakeTimers();
  let cancelled = false;
  const pending = withTimeout(new Promise(() => {}), 40_000, 'deadline', () => true, () => cancelled)
    .catch(error => error);
  await vi.advanceTimersByTimeAsync(60_000);
  cancelled = true;
  await vi.advanceTimersByTimeAsync(200);
  expect(((await pending) as Error).message).toBe('X collection stopped while waiting.');
});
