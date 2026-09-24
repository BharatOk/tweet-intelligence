// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ACCOUNT_MOUNT_TIMEOUT_MS, extractXDetailRecord, XContentCoordinator } from './x';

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

describe('temporary X detail extraction', () => {
  afterEach(() => vi.useRealTimers());

  it('returns a settled same-author thread with both mounted posts', async () => {
    vi.useFakeTimers();
    const doc = document;
    doc.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>
      <article data-testid="tweet"><div data-testid="User-Name">Bharat @OverTimeBharat</div><a href="/OverTimeBharat/status/101"></a><div data-testid="tweetText">First post</div><time datetime="2026-09-24T00:00:00Z"></time></article>
      <article data-testid="tweet"><div data-testid="User-Name">Bharat @OverTimeBharat</div><a href="/OverTimeBharat/status/102"></a><div data-testid="tweetText">Second post</div><time datetime="2026-09-24T00:01:00Z"></time></article>`;
    Object.defineProperty(doc.defaultView, 'scrollBy', { value: vi.fn(), configurable: true });

    const resultPromise = extractXDetailRecord(doc, { tweetId: '101', expectThread: true });
    await vi.advanceTimersByTimeAsync(4_000);
    await expect(resultPromise).resolves.toMatchObject({
      record: { kind: 'thread', total_nodes: 2, content_text: 'First post\n\nSecond post' },
    });
  });

  it('fails explicitly when the requested root tweet is not mounted', async () => {
    vi.useFakeTimers();
    const doc = document;
    doc.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><a href="/user/status/102"></a><div data-testid="tweetText">Other post</div></article>';

    const resultPromise = extractXDetailRecord(doc, { tweetId: '101', expectThread: false });
    await vi.advanceTimersByTimeAsync(18_000);
    await expect(resultPromise).resolves.toMatchObject({ error: 'X detail page did not mount tweet 101.' });
  });
});
