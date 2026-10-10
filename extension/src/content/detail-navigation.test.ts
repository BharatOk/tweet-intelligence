// @vitest-environment jsdom
import { JSDOM } from 'jsdom';
import { afterEach, expect, it, vi } from 'vitest';
import { navigateXDetail } from './x';
afterEach(() => vi.useRealTimers());
function page() {
  const dom = new JSDOM('<body></body>', { url: 'https://x.com/a/status/101' });
  dom.window.scrollTo = vi.fn();
  return dom;
}
function card(id: string) {
  return `<article data-testid="tweet"><div data-testid="User-Name">A @a</div><a href="/a/status/${id}"><time datetime="2026-10-09T00:00:00Z"></time></a><div data-testid="tweetText">Full ${id}</div></article>`;
}
it('routes within one document and requires the requested rendered card, not only a changed URL', async () => {
  vi.useFakeTimers();
  const dom = page();
  dom.window.document.body.innerHTML = card('101');
  let events = 0;
  dom.window.addEventListener('popstate', () => { events++; setTimeout(() => { dom.window.document.body.innerHTML = card('102'); }, 500); });
  const pending = navigateXDetail(dom.window.document, 'https://x.com/a/status/102', '102');
  await vi.advanceTimersByTimeAsync(500);
  await pending;
  expect(events).toBe(1);
  expect(dom.window.location.pathname).toBe('/a/status/102');
  expect(dom.window.scrollTo).toHaveBeenCalledWith({ top: 0, behavior: 'instant' });
  dom.window.close();
});
it('fails explicitly when SPA route changes but the requested post never mounts', async () => {
  vi.useFakeTimers();
  const dom = page();
  dom.window.document.body.innerHTML = card('101');
  const check = expect(navigateXDetail(dom.window.document, 'https://x.com/a/status/102', '102')).rejects.toThrow('did not mount requested post 102');
  await vi.advanceTimersByTimeAsync(8000);
  await check;
  dom.window.close();
});
it.each(['https://example.com/a/status/102', 'https://twitter.com/a/status/102', 'https://x.com/a/status/999', 'https://x.com/a/status/102/extra'])('rejects unsafe or mismatched routes: %s', async url => {
  const dom = page();
  await expect(navigateXDetail(dom.window.document, url, '102')).rejects.toThrow('invalid origin or post identity');
  expect(dom.window.location.pathname).toBe('/a/status/101');
  dom.window.close();
});
it('rechecks the same canonical post at the top without unnecessary navigation', async () => {
  const dom = page();
  dom.window.document.body.innerHTML = card('101');
  const listener = vi.fn();
  dom.window.addEventListener('popstate', listener);
  await navigateXDetail(dom.window.document, 'https://x.com/a/status/101', '101');
  expect(listener).not.toHaveBeenCalled();
  expect(dom.window.scrollTo).toHaveBeenCalled();
  dom.window.close();
});

it('accepts the requested mounted post while unrelated page content is still loading', async () => {
  vi.useFakeTimers();
  const dom = page();
  dom.window.addEventListener('popstate', () => {
    dom.window.document.body.innerHTML = card('102') + '<div role="progressbar" aria-label="Loading other content"></div>';
    const spinner = dom.window.document.querySelector('[role="progressbar"]')!;
    vi.spyOn(spinner, 'getClientRects').mockReturnValue([{ width: 30, height: 30 }] as any);
  });
  let result = 'pending';
  const pending = navigateXDetail(dom.window.document, 'https://x.com/a/status/102', '102')
    .then(() => { result = 'accepted'; }, () => { result = 'failed'; });
  await vi.advanceTimersByTimeAsync(8000);
  await pending;
  expect(result).toBe('accepted');
  dom.window.close();
});

it('carries the native post-route state and a distinct history key through popstate', async () => {
  const dom = page();
  const states: any[] = [];
  dom.window.addEventListener('popstate', event => {
    states.push(event.state);
    dom.window.document.body.innerHTML = card(dom.window.location.pathname.split('/').pop()!);
  });
  await navigateXDetail(dom.window.document, 'https://x.com/a/status/102', '102');
  await navigateXDetail(dom.window.document, 'https://x.com/a/status/103', '103');
  expect(states[0]).toMatchObject({ key: expect.any(String), state: { contextTweetId: '102', fromApp: true, previousPath: '/a/status/101' } });
  expect(states[1]).toMatchObject({ key: expect.any(String), state: { contextTweetId: '103', fromApp: true, previousPath: '/a/status/102' } });
  expect(states[0].key).not.toBe(states[1].key);
  dom.window.close();
});

it('classifies only a blank requested route as recoverable, not stale foreign cards', async () => {
  vi.useFakeTimers();
  for(const blank of [true,false]) {
    const dom=page();dom.window.document.body.innerHTML=blank?'':card('101');
    const error=navigateXDetail(dom.window.document,'https://x.com/a/status/102','102').catch(e=>e);
    await vi.advanceTimersByTimeAsync(8000);
    expect((await error).code).toBe(blank?'X_PAGE_NOT_MOUNTED':'DETAIL_NAVIGATION_FAILED');
    dom.window.close();
  }
});
