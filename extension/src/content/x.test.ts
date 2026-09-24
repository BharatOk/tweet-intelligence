// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ACCOUNT_MOUNT_TIMEOUT_MS, XContentCoordinator } from './x';

describe('X account preflight DOM mount wait', () => {
  afterEach(() => vi.useRealTimers());

  it('accepts the expected account when its marker mounts after navigation', async () => {
    vi.useFakeTimers();
    const doc = document.implementation.createHTMLDocument('X');
    const resultPromise = new XContentCoordinator().runPreflight(doc);
    setTimeout(() => {
      doc.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>';
    }, 1_000);

    await vi.advanceTimersByTimeAsync(1_000);
    await expect(resultPromise).resolves.toMatchObject({ ok: true, status: 'READY', currentHandle: '@OverTimeBharat' });
  });

  it('retains the login error after the finite mount deadline', async () => {
    vi.useFakeTimers();
    const doc = document.implementation.createHTMLDocument('X');
    const resultPromise = new XContentCoordinator().runPreflight(doc);

    await vi.advanceTimersByTimeAsync(ACCOUNT_MOUNT_TIMEOUT_MS);
    await expect(resultPromise).resolves.toMatchObject({
      ok: false,
      status: 'NOT_LOGGED_IN',
      error: 'No active X account detected. Please log in.',
    });
  });

  it('rejects a visible wrong account immediately', async () => {
    vi.useFakeTimers();
    const doc = document.implementation.createHTMLDocument('X');
    doc.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OtherAccount</button>';

    await expect(new XContentCoordinator().runPreflight(doc)).resolves.toMatchObject({
      ok: false,
      status: 'WRONG_ACCOUNT',
      currentHandle: '@OtherAccount',
    });
    expect(vi.getTimerCount()).toBe(0);
  });
});
