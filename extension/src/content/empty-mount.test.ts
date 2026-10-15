// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest';
import { ACCOUNT_MOUNT_TIMEOUT_MS, XContentCoordinator, extractXDetailRecord } from './x';
afterEach(() => vi.useRealTimers());
it('reports an empty X shell as mount failure rather than asserting logout', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '';
  const result = new XContentCoordinator().runPreflight(document);
  await vi.advanceTimersByTimeAsync(ACCOUNT_MOUNT_TIMEOUT_MS);
  expect((await result).error).toContain('X page did not mount;');
});
it('does not mistake invisible bootstrap text for a mounted X interface', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<noscript>Enable JavaScript</noscript><style>body { color: white; }</style><script>window.__BOOTSTRAP__ = {};</script><div id="react-root"></div>';
  const result = new XContentCoordinator().runPreflight(document);
  await vi.advanceTimersByTimeAsync(ACCOUNT_MOUNT_TIMEOUT_MS);
  expect((await result).error).toContain('X page did not mount;');
});
it('detects the visible X reload screen immediately instead of waiting for missing tweet content', async () => {
  document.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><span>Something went wrong. Try reloading.</span><button>Retry</button>';
  expect((await extractXDetailRecord(document, { tweetId: '101', expectThread: false })).error).toContain('X reports');
});
it('classifies the live Refresh error heading as a mount failure, not logout', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<h2>Something went wrong, but don’t fret — it’s not your fault.</h2><button>Refresh</button>';
  const result = new XContentCoordinator().runPreflight(document);
  await vi.advanceTimersByTimeAsync(ACCOUNT_MOUNT_TIMEOUT_MS);
  expect((await result).error).toContain('X page did not mount;');
});
it.each(['Something went wrong. Try reloading.', 'Looks like you lost your connection. Please check it and try again.'])('does not mistake post prose for the X reload screen: %s', async (text) => {
  document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><span>${text}</span><button>Retry</button></article>`;
  expect((await new XContentCoordinator().runPreflight(document)).ok).toBe(true);
});

it('classifies the live lost-connection Retry screen as a recoverable mount failure', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><main data-testid="primaryColumn"><div>Looks like you lost your connection. Please check it and try again.</div><button>Retry</button></main>';
  const result = extractXDetailRecord(document, { tweetId: '101', expectThread: false });
  await vi.advanceTimersByTimeAsync(30000);
  expect((await result).error).toContain('X page did not mount;');
});

it('reports the account-bootstrap HTTP429 signal without waiting for blank-page reload', async () => {
  document.body.innerHTML = '';
  document.documentElement.setAttribute('data-ti-x-rate-limited', 'true');
  try {
    expect(await new XContentCoordinator().runPreflight(document)).toMatchObject({ ok: false, error: expect.stringContaining('X account request returned HTTP 429') });
  } finally { document.documentElement.removeAttribute('data-ti-x-rate-limited'); }
});
