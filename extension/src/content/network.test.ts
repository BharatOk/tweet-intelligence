// @vitest-environment jsdom
import { JSDOM } from 'jsdom';
import { afterEach, expect, it, vi } from 'vitest';
import { bindXNetwork, sleepXOnline, waitForXNetwork, xOnlineNow, setXCollectionPaused, recoverXNetworkOperation } from './network';
import { navigateXDetail, XContentCoordinator } from './x';

afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });
function page() {
  const dom = new JSDOM('<body></body>', { url: 'https://x.com/a/status/101' });
  dom.window.scrollTo = vi.fn();
  let online = true;
  Object.defineProperty(dom.window.navigator, 'onLine', { get: () => online });
  const setOnline = (value: boolean) => {
    online = value;
    dom.window.dispatchEvent(new dom.window.Event(value ? 'online' : 'offline'));
  };
  return { dom, doc: dom.window.document, setOnline };
}
it('pauses a polling budget through repeated outages longer than the extraction timeout', async () => {
  vi.useFakeTimers();
  const { dom, doc, setOnline } = page();
  bindXNetwork(doc);
  let done = false;
  const start = xOnlineNow(doc);
  const pending = sleepXOnline(doc, 1000).then(() => { done = true; });
  await vi.advanceTimersByTimeAsync(200);
  setOnline(false);
  await vi.advanceTimersByTimeAsync(60_000);
  expect(done).toBe(false);
  expect(xOnlineNow(doc) - start).toBe(200);
  setOnline(true);
  await vi.advanceTimersByTimeAsync(200);
  setOnline(false);
  await vi.advanceTimersByTimeAsync(60_000);
  expect(done).toBe(false);
  setOnline(true);
  await vi.advanceTimersByTimeAsync(800);
  await pending;
  expect(done).toBe(true);
  dom.window.close();
});

it('repeated ten-minute outages overlapping mount failure retain the same operation', async () => {
  vi.useFakeTimers();
  const { dom, doc, setOnline } = page();
  let calls = 0;
  const pending = recoverXNetworkOperation(doc, async () => {
    calls++;
    if (calls <= 2) { setOnline(false); return { error: 'X page did not mount;' }; }
    return { record: { tweet_id: '101' } };
  }, result => Boolean(result.error));
  await vi.advanceTimersByTimeAsync(600_000);
  expect(calls).toBe(1);
  setOnline(true);
  await vi.advanceTimersByTimeAsync(200);
  expect(calls).toBe(2);
  await vi.advanceTimersByTimeAsync(600_000);
  expect(calls).toBe(2);
  setOnline(true);
  await vi.advanceTimersByTimeAsync(200);
  expect(await pending).toEqual({ record: { tweet_id: '101' } });
  expect(calls).toBe(3);
  dom.window.close();
});

it('does not retry an unchanged online mount failure or a challenge', async () => {
  const { dom, doc, setOnline } = page();
  const failed = vi.fn(async () => ({ error: 'X page did not mount;' }));
  expect(await recoverXNetworkOperation(doc, failed, result => Boolean(result.error))).toEqual({ error: 'X page did not mount;' });
  expect(failed).toHaveBeenCalledTimes(1);
  const challenge = vi.fn(async () => { setOnline(false); throw Object.assign(new Error('Challenge required'), { code: 'CHALLENGE_REQUIRED' }); });
  await expect(recoverXNetworkOperation(doc, challenge, () => false)).rejects.toThrow('Challenge required');
  expect(challenge).toHaveBeenCalledTimes(1);
  dom.window.close();
});

it('publishes initial online state so a new document clears the owned tab offline marker', () => {
  const { dom, doc } = page();
  const sendMessage = vi.fn().mockResolvedValue({ ok: true });
  vi.stubGlobal('chrome', { runtime: { sendMessage } });
  bindXNetwork(doc, 'run-1');
  expect(sendMessage).toHaveBeenCalledWith({ type: 'X_NETWORK_STATE', payload: { run_id: 'run-1', offline: false } });
  bindXNetwork(doc, 'run-1');
  expect(sendMessage).toHaveBeenCalledTimes(1);
  dom.window.close();
});
it('keeps Stop responsive during an indefinite outage without clicking Retry', async () => {
  vi.useFakeTimers();
  const { dom, doc, setOnline } = page();
  doc.body.innerHTML = '<button>Retry</button>';
  const click = vi.spyOn(doc.querySelector('button')!, 'click');
  bindXNetwork(doc); setOnline(false);
  let cancelled = false;
  const pending = waitForXNetwork(doc, () => cancelled);
  await vi.advanceTimersByTimeAsync(60_000);
  cancelled = true;
  await vi.advanceTimersByTimeAsync(200);
  expect(await pending).toBe(false);
  expect(click).not.toHaveBeenCalled();
  dom.window.close();
});
it('retries the failed source in place once after reconnect, never a post with Retry prose', async () => {
  vi.useFakeTimers();
  const { dom, doc, setOnline } = page();
  doc.body.innerHTML = '<main data-testid="primaryColumn"><article data-testid="tweet"><button>Retry</button></article><button id="source">Retry</button></main>';
  const source = vi.spyOn(doc.querySelector('#source') as HTMLElement, 'click').mockImplementation(() => { doc.querySelector('#source')!.remove(); });
  const post = vi.spyOn(doc.querySelector('article button') as HTMLElement, 'click');
  bindXNetwork(doc); setOnline(false);
  const pending = waitForXNetwork(doc);
  await vi.advanceTimersByTimeAsync(2000);
  expect(source).not.toHaveBeenCalled();
  setOnline(true);
  await vi.advanceTimersByTimeAsync(1000);
  expect(await pending).toBe(true);
  await waitForXNetwork(doc);
  expect(source).toHaveBeenCalledTimes(1);
  expect(post).not.toHaveBeenCalled();
  expect(dom.window.location.pathname).toBe('/a/status/101');
  dom.window.close();
});
it('navigation and account mounting wait for connectivity instead of expiring offline', async () => {
  vi.useFakeTimers();
  const { dom, doc, setOnline } = page();
  bindXNetwork(doc); setOnline(false);
  let done = false;
  const pending = navigateXDetail(doc, 'https://x.com/a/status/102', '102').then(() => { done = true; });
  await vi.advanceTimersByTimeAsync(60_000);
  expect(done).toBe(false);
  expect(dom.window.location.pathname).toBe('/a/status/101');
  dom.window.addEventListener('popstate', () => {
    doc.body.innerHTML = '<nav><a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat">Profile</a></nav><article data-testid="tweet"><div data-testid="User-Name">A @a</div><a href="/a/status/102"><time></time></a><div data-testid="tweetText">Full text</div></article>';
  });
  setOnline(true);
  await vi.advanceTimersByTimeAsync(500);
  await pending;
  expect(done).toBe(true);
  expect((await new XContentCoordinator().runPreflight(doc)).ok).toBe(true);
  dom.window.close();
});

it('pause retains the document, counts overlapping offline time once and resumes the same wait', async () => {
  vi.useFakeTimers();
  const {dom,doc,setOnline}=page();
  const started=xOnlineNow(doc);
  let done=false;
  const pending=sleepXOnline(doc,1000).then(()=>{done=true;});
  await vi.advanceTimersByTimeAsync(200);
  setXCollectionPaused(doc,true);
  // Stay under X_PAUSE_RECOVERY_TIMEOUT_MS (120s): the watchdog auto-unpauses
  // at 120s, which would defeat this test's "overlapping offline time" intent.
  await vi.advanceTimersByTimeAsync(100_000);
  setOnline(false);
  setXCollectionPaused(doc,false);
  await vi.advanceTimersByTimeAsync(600_000);
  expect(done).toBe(false);
  expect(xOnlineNow(doc)-started).toBe(200);
  expect(dom.window.location.pathname).toBe('/a/status/101');
  setOnline(true);
  await vi.advanceTimersByTimeAsync(800);
  await pending;
  expect(done).toBe(true);
  dom.window.close();
});
