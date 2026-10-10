// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest';
import { extractXDetailRecord } from './x';

afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); });
const post = (id: string, body: string) => `<article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/${id}"><time datetime="2026-10-09T00:00:00Z"></time></a><div data-testid="tweetText">${body}</div></article>`;

it('ends the conversation before same-author recommendations with an unavailable quote', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>' +
    post('101', 'Root') + post('102', 'Authored continuation') +
    '<h2 role="heading">Discover\nmore</h2>' + post('103', 'Unrelated recommendation') +
    '<div>This post is unavailable.</div>';
  vi.spyOn(document.documentElement, 'scrollHeight', 'get').mockReturnValue(10000);
  vi.spyOn(window, 'scrollBy').mockImplementation(() => {});
  const result = extractXDetailRecord(document, { tweetId: '101', expectThread: true });
  await vi.advanceTimersByTimeAsync(30000);
  expect((await result).record).toMatchObject({ tweet_ids: ['101', '102'], coverage: { source_end_observed: true, unresolved_continuation: false } });
});

it('keeps an unavailable conversation gap partial before the recommendation boundary', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>' +
    post('101', 'Root') + '<div>This post is unavailable.</div>' + post('102', 'Authored continuation') +
    '<h2>Discover more</h2>' + post('103', 'Recommendation');
  vi.spyOn(window, 'scrollBy').mockImplementation(() => {});
  const result = extractXDetailRecord(document, { tweetId: '101', expectThread: true });
  await vi.advanceTimersByTimeAsync(30000);
  expect((await result).record).toMatchObject({ tweet_ids: ['101', '102'], coverage: { source_end_observed: false, unresolved_continuation: true } });
});

it('removes a previously observed recommendation when the conversation heading mounts late', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>' +
    post('101', 'Root') + post('102', 'Authored continuation') + post('103', 'Unrelated recommendation');
  vi.spyOn(document.documentElement, 'scrollHeight', 'get').mockReturnValue(10000);
  vi.spyOn(window, 'scrollBy').mockImplementation(() => {});
  setTimeout(() => {
    const heading = document.createElement('h2');
    heading.textContent = 'Discover more';
    document.querySelectorAll('article')[2].before(heading);
  }, 1500);
  const result = extractXDetailRecord(document, { tweetId: '101', expectThread: true });
  await vi.advanceTimersByTimeAsync(30000);
  expect((await result).record).toMatchObject({ tweet_ids: ['101', '102'], coverage: { source_end_observed: true } });
});
