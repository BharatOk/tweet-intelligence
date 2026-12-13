// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ACCOUNT_MOUNT_TIMEOUT_MS, X_MISS_REPORT_TIMEOUT_MS, X_DETAIL_REQUEST_TIMEOUT_MS, X_BATCH_ACK_TIMEOUT_MS, CONTENT_SCRIPT_GENERATION, X_RELOAD_RECOVERY_MAX_ATTEMPTS, X_SOURCE_UNAVAILABLE_ACTION, extractXDetailRecord, formatDetailFailureForRun, initializeContentScript, reportXCaptureMiss, sendBatchToWorker, XContentCoordinator, detectChallengeOrRateLimit, findNewPostNotificationLink, findXReloadRetryControl, pageReloadError, collectTimelineTweets } from './x';
import { setXCollectionPaused, waitForXNetwork, xNetworkStalled, consumeXNetworkStall, bindXNetwork, xOnlineNow, X_PAUSE_RECOVERY_TIMEOUT_MS } from './network';
import { X_PENDING_CAPTURE_MISSES_KEY, X_PENDING_FINAL_RESULTS_KEY } from '../messages';

describe('X notification entry settlement',()=>{
  const originalUrl=window.location.href;
  afterEach(()=>{vi.useRealTimers();vi.unstubAllGlobals();window.history.replaceState({},'',originalUrl);});
  it('waits for a new-post card that mounts after the former two-second cutoff',async()=>{
    vi.useFakeTimers();
    window.history.replaceState({},'','/notifications');
    document.body.innerHTML='<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Notifications</h2>';
    vi.stubGlobal('chrome',{runtime:{sendMessage:(message:any,cb:any)=>message.type==='X_NETWORK_STATE' ? Promise.resolve({ok:true}) : cb(message.type==='EXTRACT_X_DETAIL'
      ? {ok:true,data:{record:{kind:'tweet',tweet_id:'101',content_state:'complete',clean_text:'Canonical full text'}}}
      : {ok:true,data:{saved:1}})}});
    setTimeout(()=>{
      document.body.insertAdjacentHTML('beforeend','<div data-testid="cellInnerDiv"><article>New post notifications for Author and 2 others</article></div>');
      document.querySelector('article')!.addEventListener('click',()=>{
        window.history.replaceState({},'','/i/timeline');
        document.body.innerHTML='<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Full post</div></article>';
      });
    },3000);
    const pending=new XContentCoordinator().executeTimelineScrape(document,{runId:'delayed-notifications',maxPostsPerRun:1});
    await vi.advanceTimersByTimeAsync(8500);
    await expect(pending).resolves.toMatchObject({ok:true,totalSaved:1,totalTimelineItems:1});
  });
  it('waits for slow notification hydration and destination without using Home',async()=>{
    vi.useFakeTimers();
    window.history.replaceState({},'','/notifications');
    document.body.innerHTML='<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Notifications</h2>';
    vi.stubGlobal('chrome',{runtime:{sendMessage:(message:any,cb:any)=>message.type==='X_NETWORK_STATE' ? Promise.resolve({ok:true}) : cb(message.type==='EXTRACT_X_DETAIL'
      ? {ok:true,data:{record:{kind:'tweet',tweet_id:'101',content_state:'complete',clean_text:'Canonical full text'}}}
      : {ok:true,data:{saved:1}})}});
    setTimeout(()=>{
      document.body.insertAdjacentHTML('beforeend','<div data-testid="cellInnerDiv"><article>New post notifications for Author and 2 others</article></div>');
      document.querySelector('article')!.addEventListener('click',()=>{
        window.history.replaceState({},'','/i/timeline');
        setTimeout(()=>{
          document.body.innerHTML='<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Full post</div></article>';
        },3000);
      });
    },10_000);
    const pending=new XContentCoordinator().executeTimelineScrape(document,{runId:'slow-notifications',maxPostsPerRun:1});
    await vi.advanceTimersByTimeAsync(18_000);
    await expect(pending).resolves.toMatchObject({ok:true,totalSaved:1,totalTimelineItems:1});
    expect(window.location.pathname).toBe('/i/timeline');
  });
  it('does not select an unrelated notification or a loading cell as the Posts source',()=>{
    document.body.innerHTML='<div data-testid="cellInnerDiv"><article>Someone liked your post</article></div><div data-testid="cellInnerDiv"><div role="progressbar"></div></div>';
    expect(findNewPostNotificationLink(document)).toBeNull();
  });
});

describe('content-script detail failure formatting', () => {
  it('preserves the bounded detail code and diagnostic context', () => {
    expect(formatDetailFailureForRun({
      message: 'Temporary X detail dispatch failed during retry_send.',
      code: 'DETAIL_MESSAGE_FAILED',
      technical_context: '{"stage":"retry_send"}',
    })).toBe('Temporary X detail dispatch failed during retry_send. [detail_code=DETAIL_MESSAGE_FAILED; detail_context={"stage":"retry_send"}]');
  });
});

describe('X content-script receiver recovery after extension reload', () => {
  it('reuses the page coordinator and attaches a fresh START_X_COLLECTION listener', async () => {
    const page = window as any;
    const priorCoordinator = page.__tweetIntelligenceX;
    const priorListener = page.__tweetIntelligenceXMessageListener;
    const priorGeneration = page.__tweetIntelligenceXVersion;
    const priorChrome = (globalThis as any).chrome;
    const staleCoordinator = {
      executeTimelineScrape: vi.fn().mockResolvedValue({ ok: true, totalSaved: 1, totalFailed: 0 }),
      clearRun: vi.fn(),
      stopRun: vi.fn(),
    };
    const activeListeners: Array<(message: any, sender: any, sendResponse: (response: any) => void) => void> = [];
    const onMessage = {
      addListener: vi.fn((listener) => activeListeners.push(listener)),
      removeListener: vi.fn((listener) => {
        const index = activeListeners.indexOf(listener);
        if (index >= 0) activeListeners.splice(index, 1);
      }),
    };
    Object.defineProperty(page, '__tweetIntelligenceX', { configurable: true, writable: true, value: staleCoordinator });
    Object.defineProperty(page, '__tweetIntelligenceXMessageListener', { configurable: true, writable: true, value: vi.fn() });
    Object.defineProperty(page, '__tweetIntelligenceXVersion', { configurable: true, writable: true, value: CONTENT_SCRIPT_GENERATION });
    vi.stubGlobal('chrome', { runtime: { id: 'test-extension-id', onMessage } });

    try {
      expect(activeListeners).toHaveLength(0); // The prior extension runtime listener is gone after reload.
      expect(initializeContentScript()).toBe(staleCoordinator);
      expect(onMessage.removeListener).toHaveBeenCalledWith(priorListener === undefined ? expect.anything() : priorListener);
      expect(activeListeners).toHaveLength(1);
      initializeContentScript();
      expect(activeListeners).toHaveLength(1); // Reinjection in the same runtime replaces, rather than duplicates, the listener.

      const response = vi.fn();
      const resume={seenTweetIds:['101'],afterTweetId:'101',capturedCount:1,savedCount:1};
      activeListeners[0]({ type: 'START_X_COLLECTION', payload: { run_id: 'run_after_reload',resume } }, { id: 'test-extension-id' }, response);
      await vi.waitFor(() => expect(response).toHaveBeenCalledWith({ ok: true, totalSaved: 1, totalFailed: 0 }));
      expect(staleCoordinator.executeTimelineScrape).toHaveBeenCalledWith(document, expect.objectContaining({ runId: 'run_after_reload',resume }));
    } finally {
      if (priorCoordinator === undefined) delete page.__tweetIntelligenceX;
      else page.__tweetIntelligenceX = priorCoordinator;
      if (priorListener === undefined) delete page.__tweetIntelligenceXMessageListener;
      else page.__tweetIntelligenceXMessageListener = priorListener;
      if (priorGeneration === undefined) delete page.__tweetIntelligenceXVersion;
      else page.__tweetIntelligenceXVersion = priorGeneration;
      vi.unstubAllGlobals();
      if (priorChrome !== undefined) vi.stubGlobal('chrome', priorChrome);
    }
  });

  it('registers a receiver even when stale-listener removal throws after reload', async () => {
    const page = window as any;
    const priorCoordinator = page.__tweetIntelligenceX;
    const priorListener = page.__tweetIntelligenceXMessageListener;
    const priorGeneration = page.__tweetIntelligenceXVersion;
    const priorChrome = (globalThis as any).chrome;
    const staleCoordinator = {
      executeTimelineScrape: vi.fn().mockResolvedValue({ ok: true, totalSaved: 0, totalFailed: 0 }),
      clearRun: vi.fn(),
      stopRun: vi.fn(),
    };
    const activeListeners: Array<(message: any, sender: any, sendResponse: (response: any) => void) => void> = [];
    const onMessage = {
      addListener: vi.fn((listener) => activeListeners.push(listener)),
      removeListener: vi.fn(() => { throw new Error('Stale runtime listener cannot be removed.'); }),
    };
    Object.defineProperty(page, '__tweetIntelligenceX', { configurable: true, writable: true, value: staleCoordinator });
    Object.defineProperty(page, '__tweetIntelligenceXMessageListener', { configurable: true, writable: true, value: vi.fn() });
    Object.defineProperty(page, '__tweetIntelligenceXVersion', { configurable: true, writable: true, value: CONTENT_SCRIPT_GENERATION });
    vi.stubGlobal('chrome', { runtime: { id: 'test-extension-id', onMessage } });

    try {
      expect(initializeContentScript()).toBe(staleCoordinator);
      expect(activeListeners).toHaveLength(1);
      const response = vi.fn();
      activeListeners[0]({ type: 'START_X_COLLECTION', payload: { run_id: 'run_stale_listener' } }, { id: 'test-extension-id' }, response);
      await vi.waitFor(() => expect(response).toHaveBeenCalledWith({ ok: true, totalSaved: 0, totalFailed: 0 }));
    } finally {
      if (priorCoordinator === undefined) delete page.__tweetIntelligenceX;
      else page.__tweetIntelligenceX = priorCoordinator;
      if (priorListener === undefined) delete page.__tweetIntelligenceXMessageListener;
      else page.__tweetIntelligenceXMessageListener = priorListener;
      if (priorGeneration === undefined) delete page.__tweetIntelligenceXVersion;
      else page.__tweetIntelligenceXVersion = priorGeneration;
      vi.unstubAllGlobals();
      if (priorChrome !== undefined) vi.stubGlobal('chrome', priorChrome);
    }
  });

  it('reuses the same coordinator on a same-generation re-injection without leaking listeners', () => {
    const page = window as any;
    const priorCoordinator = page.__tweetIntelligenceX;
    const priorListener = page.__tweetIntelligenceXMessageListener;
    const priorGeneration = page.__tweetIntelligenceXVersion;
    const priorChrome = (globalThis as any).chrome;
    const coordinator = {
      executeTimelineScrape: vi.fn().mockResolvedValue({ ok: true }),
      clearRun: vi.fn(),
      stopRun: vi.fn(),
      dispose: vi.fn(),
    };
    const activeListeners: Array<(message: any, sender: any, sendResponse: (response: any) => void) => void> = [];
    const onMessage = {
      addListener: vi.fn((listener) => activeListeners.push(listener)),
      removeListener: vi.fn((listener) => {
        const index = activeListeners.indexOf(listener);
        if (index >= 0) activeListeners.splice(index, 1);
      }),
    };
    Object.defineProperty(page, '__tweetIntelligenceX', { configurable: true, writable: true, value: coordinator });
    Object.defineProperty(page, '__tweetIntelligenceXMessageListener', { configurable: true, writable: true, value: vi.fn() });
    Object.defineProperty(page, '__tweetIntelligenceXVersion', { configurable: true, writable: true, value: CONTENT_SCRIPT_GENERATION });
    vi.stubGlobal('chrome', { runtime: { id: 'test-extension-id', onMessage } });

    try {
      expect(initializeContentScript()).toBe(coordinator);
      expect(initializeContentScript()).toBe(coordinator);
      expect(coordinator.dispose).not.toHaveBeenCalled();
      expect(onMessage.addListener).toHaveBeenCalledTimes(2);
      expect(activeListeners).toHaveLength(1); // replace, never duplicate, the receiver.
      expect(page.__tweetIntelligenceXVersion).toBe(CONTENT_SCRIPT_GENERATION);
    } finally {
      if (priorCoordinator === undefined) delete page.__tweetIntelligenceX;
      else page.__tweetIntelligenceX = priorCoordinator;
      if (priorListener === undefined) delete page.__tweetIntelligenceXMessageListener;
      else page.__tweetIntelligenceXMessageListener = priorListener;
      if (priorGeneration === undefined) delete page.__tweetIntelligenceXVersion;
      else page.__tweetIntelligenceXVersion = priorGeneration;
      vi.unstubAllGlobals();
      if (priorChrome !== undefined) vi.stubGlobal('chrome', priorChrome);
    }
  });

  it('replaces a stale-generation coordinator and executes the current 150s detail-timeout path', async () => {
    vi.useFakeTimers();
    const page = window as any;
    const priorCoordinator = page.__tweetIntelligenceX;
    const priorListener = page.__tweetIntelligenceXMessageListener;
    const priorGeneration = page.__tweetIntelligenceXVersion;
    const priorChrome = (globalThis as any).chrome;
    const staleCoordinator = {
      // The old build wedged forever on a detail read: no timeout, no miss.
      executeTimelineScrape: vi.fn().mockResolvedValue({ ok: false, error: 'stale closure never times out' }),
      clearRun: vi.fn(),
      stopRun: vi.fn(),
      dispose: vi.fn(),
    };
    const activeListeners: Array<(message: any, sender: any, sendResponse: (response: any) => void) => void> = [];
    const onMessage = {
      addListener: vi.fn((listener) => activeListeners.push(listener)),
      removeListener: vi.fn(),
    };
    const misses: any[] = [];
    const send = vi.fn((message: any, cb: any) => {
      if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ ok: true });
      if (message.type === 'EXTRACT_X_DETAIL') {
        if (message.payload.tweet_id === '101') return; // worker never replies: old closure wedged here
        cb({ ok: true, data: { record: { kind: 'tweet', tweet_id: message.payload.tweet_id, raw_text: 'full', clean_text: 'full', content_state: 'complete' } } });
      } else if (message.type === 'X_CAPTURE_MISS') {
        misses.push(message.payload);
        setTimeout(() => setXCollectionPaused(document, false), 0); // observer resumes after the fix
        cb({ ok: true });
      } else if (typeof cb === 'function') cb({ ok: true, data: { saved: 1 } });
    });
    Object.defineProperty(page, '__tweetIntelligenceX', { configurable: true, writable: true, value: staleCoordinator });
    Object.defineProperty(page, '__tweetIntelligenceXMessageListener', { configurable: true, writable: true, value: vi.fn() });
    Object.defineProperty(page, '__tweetIntelligenceXVersion', { configurable: true, writable: true, value: 'old-build-generation' });
    vi.stubGlobal('chrome', { runtime: { id: 'test-extension-id', onMessage, sendMessage: send } });
    document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>
      <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">First card</div><button type="button">Show more</button></article>
      <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/102"></a><div data-testid="tweetText">Next card</div><button type="button">Show more</button></article>`;

    try {
      const fresh = initializeContentScript();
      expect(fresh).toBeInstanceOf(XContentCoordinator);
      expect(fresh).not.toBe(staleCoordinator);
      expect(staleCoordinator.dispose).toHaveBeenCalledOnce();
      expect(page.__tweetIntelligenceXVersion).toBe(CONTENT_SCRIPT_GENERATION);
      expect(activeListeners).toHaveLength(1);

      const response = vi.fn();
      activeListeners[0]({ type: 'START_X_COLLECTION', payload: { run_id: 'stale-gen-run', build_mode: true, max_posts_per_run: 2 } }, { id: 'test-extension-id' }, response);
      await vi.advanceTimersByTimeAsync(X_DETAIL_REQUEST_TIMEOUT_MS + 2000);
      await vi.waitFor(() => expect(response).toHaveBeenCalled());
      // The fresh coordinator ran THIS build's requestXDetailRecord: the hung
      // detail read settled at 150 online seconds and emitted a paused miss.
      expect(misses).toHaveLength(1);
      expect(misses[0]).toMatchObject({ run_id: 'stale-gen-run', code: 'X_CAPTURE_WEIRD_ISSUE', item_id: '101', pause: true });
      expect(String(misses[0].message)).toContain('X_DETAIL_REQUEST_TIMEOUT');
      expect(send.mock.calls.filter(([m]: any) => m.type === 'EXTRACT_X_DETAIL').map(([m]: any) => m.payload.tweet_id)).toEqual(['101', '102']);
    } finally {
      setXCollectionPaused(document, false);
      if (priorCoordinator === undefined) delete page.__tweetIntelligenceX;
      else page.__tweetIntelligenceX = priorCoordinator;
      if (priorListener === undefined) delete page.__tweetIntelligenceXMessageListener;
      else page.__tweetIntelligenceXMessageListener = priorListener;
      if (priorGeneration === undefined) delete page.__tweetIntelligenceXVersion;
      else page.__tweetIntelligenceXVersion = priorGeneration;
      vi.useRealTimers();
      vi.unstubAllGlobals();
      if (priorChrome !== undefined) vi.stubGlobal('chrome', priorChrome);
    }
  });
});

describe('temporary X detail message sender validation', () => {
  it('accepts an authenticated service-worker message with no sender tab when the receiving status ID matches', async () => {
    const page = window as any;
    const priorCoordinator = page.__tweetIntelligenceX;
    const priorListener = page.__tweetIntelligenceXMessageListener;
    const priorChrome = (globalThis as any).chrome;
    const priorUrl = window.location.href;
    const listeners: Array<(message: any, sender: any, sendResponse: (response: any) => void) => boolean | void> = [];
    const onMessage = {
      addListener: vi.fn((listener) => listeners.push(listener)),
      removeListener: vi.fn(),
    };
    Object.defineProperty(page, '__tweetIntelligenceX', { configurable: true, writable: true, value: undefined });
    Object.defineProperty(page, '__tweetIntelligenceXMessageListener', { configurable: true, writable: true, value: undefined });
    vi.stubGlobal('chrome', { runtime: { id: 'test-extension-id', onMessage } });
    window.history.pushState({}, '', '/OverTimeBharat/status/101');
    document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>
      <article data-testid="tweet"><div data-testid="User-Name">Bharat @OverTimeBharat</div><a href="/OverTimeBharat/status/101"></a><div data-testid="tweetText">Complete detail text</div><time datetime="2026-09-24T00:00:00Z"></time></article>`;

    try {
      initializeContentScript();
      const response = vi.fn();
      const keepChannelOpen = listeners[0]({
        type: 'EXTRACT_X_DETAIL',
        payload: { run_id: 'run-detail', tweet_id: '101', expect_thread: false },
      }, {
        id: 'test-extension-id',
        url: 'chrome-extension://test-extension-id/worker.js',
        // `tab` is intentionally absent: the sender is the extension service worker.
      }, response);

      expect(keepChannelOpen).toBe(true);
      await vi.waitFor(() => expect(response).toHaveBeenCalledWith({
        ok: true,
        data: { record: expect.objectContaining({ tweet_id: '101', raw_text: 'Complete detail text' }) },
      }), { timeout: 5_000 });
    } finally {
      window.history.replaceState({}, '', priorUrl);
      if (priorCoordinator === undefined) delete page.__tweetIntelligenceX;
      else page.__tweetIntelligenceX = priorCoordinator;
      if (priorListener === undefined) delete page.__tweetIntelligenceXMessageListener;
      else page.__tweetIntelligenceXMessageListener = priorListener;
      vi.unstubAllGlobals();
      if (priorChrome !== undefined) vi.stubGlobal('chrome', priorChrome);
    }
  });

  it('rejects a foreign extension sender even when the status URL matches', () => {
    const priorChrome = (globalThis as any).chrome;
    const page = window as any;
    const priorCoordinator = page.__tweetIntelligenceX;
    const priorListener = page.__tweetIntelligenceXMessageListener;
    const priorUrl = window.location.href;
    const listeners: Array<(message: any, sender: any, sendResponse: (response: any) => void) => boolean | void> = [];
    const onMessage = { addListener: vi.fn((listener) => listeners.push(listener)), removeListener: vi.fn() };
    Object.defineProperty(page, '__tweetIntelligenceX', { configurable: true, writable: true, value: undefined });
    Object.defineProperty(page, '__tweetIntelligenceXMessageListener', { configurable: true, writable: true, value: undefined });
    vi.stubGlobal('chrome', { runtime: { id: 'test-extension-id', onMessage } });
    window.history.pushState({}, '', '/OverTimeBharat/status/101');

    try {
      initializeContentScript();
      const response = vi.fn();
      const keepChannelOpen = listeners[0]({
        type: 'EXTRACT_X_DETAIL',
        payload: { run_id: 'run-detail', tweet_id: '101', expect_thread: false },
      }, { id: 'foreign-extension-id', url: 'chrome-extension://foreign-extension-id/worker.js' }, response);

      expect(keepChannelOpen).toBe(false);
      expect(response).toHaveBeenCalledWith(expect.objectContaining({
        ok: false,
        error: expect.objectContaining({ code: 'DETAIL_SENDER_URL_MISMATCH' }),
      }));
    } finally {
      window.history.replaceState({}, '', priorUrl);
      if (priorCoordinator === undefined) delete page.__tweetIntelligenceX;
      else page.__tweetIntelligenceX = priorCoordinator;
      if (priorListener === undefined) delete page.__tweetIntelligenceXMessageListener;
      else page.__tweetIntelligenceXMessageListener = priorListener;
      vi.unstubAllGlobals();
      if (priorChrome !== undefined) vi.stubGlobal('chrome', priorChrome);
    }
  });

  it('returns an explicit safe error when detail extraction rejects', async () => {
    const page = window as any;
    const priorCoordinator = page.__tweetIntelligenceX;
    const priorListener = page.__tweetIntelligenceXMessageListener;
    const priorChrome = (globalThis as any).chrome;
    const priorUrl = window.location.href;
    const listeners: Array<(message: any, sender: any, sendResponse: (response: any) => void) => boolean | void> = [];
    const onMessage = { addListener: vi.fn((listener) => listeners.push(listener)), removeListener: vi.fn() };
    Object.defineProperty(page, '__tweetIntelligenceX', { configurable: true, writable: true, value: undefined });
    Object.defineProperty(page, '__tweetIntelligenceXMessageListener', { configurable: true, writable: true, value: undefined });
    vi.stubGlobal('chrome', { runtime: { id: 'test-extension-id', onMessage } });
    window.history.pushState({}, '', '/OverTimeBharat/status/101');
    const querySelector = vi.spyOn(document, 'querySelector').mockImplementation(() => {
      throw new TypeError('Tweet text: confidential-post body; access_token=private-secret-value');
    });

    try {
      initializeContentScript();
      const response = vi.fn();
      const keepChannelOpen = listeners[0]({
        type: 'EXTRACT_X_DETAIL',
        payload: { run_id: 'run-detail-rejected', tweet_id: '101', expect_thread: true },
      }, { id: 'test-extension-id', url: 'chrome-extension://test-extension-id/worker.js' }, response);

      expect(keepChannelOpen).toBe(true);
      await vi.waitFor(() => expect(response).toHaveBeenCalledWith(expect.objectContaining({
        ok: false,
        error: expect.objectContaining({
          code: 'DETAIL_EXTRACTION_EXCEPTION',
          technical_context: expect.stringContaining('content_detail_extraction'),
        }),
      })));
      const detailError = response.mock.calls[0][0].error;
      expect(detailError.technical_context).toContain('TypeError');
      expect(detailError.technical_context).not.toContain('confidential-post');
      expect(detailError.technical_context).not.toContain('private-secret-value');
    } finally {
      querySelector.mockRestore();
      window.history.replaceState({}, '', priorUrl);
      if (priorCoordinator === undefined) delete page.__tweetIntelligenceX;
      else page.__tweetIntelligenceX = priorCoordinator;
      if (priorListener === undefined) delete page.__tweetIntelligenceXMessageListener;
      else page.__tweetIntelligenceXMessageListener = priorListener;
      vi.unstubAllGlobals();
      if (priorChrome !== undefined) vi.stubGlobal('chrome', priorChrome);
    }
  });
});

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

  it('waits for an observed cold-load identity that mounts after eighteen seconds',async()=>{
    vi.useFakeTimers();const doc=document.implementation.createHTMLDocument('X');
    const pending=new XContentCoordinator().runPreflight(doc);
    setTimeout(()=>{doc.body.innerHTML='<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>';},18_000);
    await vi.advanceTimersByTimeAsync(19_000);
    await expect(pending).resolves.toMatchObject({ok:true,status:'READY',currentHandle:'@OverTimeBharat'});
  });
  it('does not assert logout from an empty shell after the finite mount deadline', async () => {
    vi.useFakeTimers();
    const doc = document.implementation.createHTMLDocument('X');
    const resultPromise = new XContentCoordinator().runPreflight(doc);

    await vi.advanceTimersByTimeAsync(ACCOUNT_MOUNT_TIMEOUT_MS);
    await expect(resultPromise).resolves.toMatchObject({
      ok: false,
      status: 'NOT_LOGGED_IN',
      error: 'X page did not mount; its empty page cannot establish account state.',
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

  it('selects the exact requested tweet when an earlier status ID shares its numeric prefix', async () => {
    vi.useFakeTimers();
    const doc = document;
    doc.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>
      <article data-testid="tweet"><div data-testid="User-Name">Bharat @OverTimeBharat</div><a href="/OverTimeBharat/status/1010"></a><div data-testid="tweetText">Wrong prefix-collision tweet</div></article>
      <article data-testid="tweet"><div data-testid="User-Name">Bharat @OverTimeBharat</div><a href="/OverTimeBharat/status/101"></a><div data-testid="tweetText">Requested tweet 101</div></article>`;

    const resultPromise = extractXDetailRecord(doc, { tweetId: '101', expectThread: false });
    await vi.advanceTimersByTimeAsync(5_000);

    await expect(resultPromise).resolves.toMatchObject({
      record: { tweet_id: '101', raw_text: 'Requested tweet 101' },
    });
  });

  it('retains a stable thread as partial without a verified source end', async () => {
    vi.useFakeTimers();
    const doc = document;
    doc.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>
      <article data-testid="tweet"><div data-testid="User-Name">Bharat @OverTimeBharat</div><a href="/OverTimeBharat/status/101"></a><div data-testid="tweetText">First post</div><time datetime="2026-09-24T00:00:00Z"></time></article>
      <article data-testid="tweet"><div data-testid="User-Name">Bharat @OverTimeBharat</div><a href="/OverTimeBharat/status/102"></a><div data-testid="tweetText">Second post</div><time datetime="2026-09-24T00:01:00Z"></time></article>`;
    Object.defineProperty(doc.defaultView, 'scrollBy', { value: vi.fn(), configurable: true });

    const resultPromise = extractXDetailRecord(doc, { tweetId: '101', expectThread: true });
    await vi.advanceTimersByTimeAsync(26_000);
    await expect(resultPromise).resolves.toMatchObject({
      record: { thread_id: '101', tweet_ids: ['101','102'], coverage_state: 'partial', coverage: {source_end_observed:false} },
    });
  });

  it('keeps scrolling while a visible progressbar remains and reports delayed content as incomplete', async () => {
    vi.useFakeTimers();
    const doc = document;
    doc.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>
      <article data-testid="tweet"><div data-testid="User-Name">Bharat @OverTimeBharat</div><a href="/OverTimeBharat/status/101"></a><div data-testid="tweetText">First post</div></article>
      <div id="loading" role="progressbar"></div>`;
    const spinner = doc.getElementById('loading')!;
    vi.spyOn(spinner, 'getClientRects').mockReturnValue([{ } as DOMRect] as unknown as DOMRectList);
    const scrollBy = vi.fn();
    Object.defineProperty(doc.defaultView, 'scrollBy', { value: scrollBy, configurable: true });
    setTimeout(() => {
      doc.body.insertAdjacentHTML('beforeend', '<article data-testid="tweet"><div data-testid="User-Name">Bharat @OverTimeBharat</div><a href="/OverTimeBharat/status/102"></a><div data-testid="tweetText">Delayed continuation</div></article>');
    }, 2_000);

    const resultPromise = extractXDetailRecord(doc, { tweetId: '101', expectThread: true });
    await vi.advanceTimersByTimeAsync(26_000);
    await expect(resultPromise).resolves.toMatchObject({
      record: {coverage_state:'partial', tweet_ids:['101','102'], coverage:{source_end_observed:false}},
    });
    expect(scrollBy).toHaveBeenCalled();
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

describe('X configured account and exact capture cap', () => {
  afterEach(() => vi.unstubAllGlobals());
  const mockCapture = () => vi.stubGlobal('chrome', { runtime: { sendMessage: (message: any, callback: any) => {
    if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ok:true});
    if (message.type === 'EXTRACT_X_DETAIL') callback({ ok: true, data: { record: { kind: 'tweet', tweet_id: message.payload.tweet_id, clean_text: 'Canonical full text', content_state: 'complete' } } });
    else callback({ ok: true, data: { saved: message.payload.records.length } });
  } } });
  it('captures the final allowed post without treating the cap as a saved checkpoint', async () => {
    const doc = document;
    doc.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>
      <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">First full post</div></article>
      <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/102"></a><div data-testid="tweetText">Second full post</div></article>`;
    mockCapture();
    const result = await new XContentCoordinator().executeTimelineScrape(doc, { runId: 'cap', maxPostsPerRun: 1 });
    expect(result).toMatchObject({ ok: true, totalSaved: 1, hitOverlap: false, totalTimelineItems: 1 });
  });

  it('uses the saved account passed by the worker instead of the default handle', async () => {
    const doc = document;
    doc.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@ConfiguredAccount</button><h2 role="heading">Posts</h2>
      <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Full post</div></article>
      <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/102"></a><div data-testid="tweetText">Second full post</div></article>`;
    mockCapture();
    const result = await new XContentCoordinator().executeTimelineScrape(doc, { runId: 'configured', maxPostsPerRun: 2, expectedAccount: '@ConfiguredAccount' });
    expect(result).toMatchObject({ ok: true, totalSaved: 2, totalTimelineItems: 2 });
  });
});


describe('X own-profile identity fallback', () => {
  it('uses the own-profile href while the switcher text is not mounted', async () => {
    const doc = document.implementation.createHTMLDocument('X');
    doc.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button"></button><a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat">Profile</a>';
    await expect(new XContentCoordinator().runPreflight(doc)).resolves.toMatchObject({ok:true,currentHandle:'@OverTimeBharat'});
    doc.querySelector('a')!.setAttribute('href','/OtherAccount');
    await expect(new XContentCoordinator().runPreflight(doc)).resolves.toMatchObject({ok:false,status:'WRONG_ACCOUNT'});
  });
  it('resolves identity from ARIA-only navigation when both testids change', async () => {
    const doc = document.implementation.createHTMLDocument('X');
    doc.body.innerHTML = '<button aria-label="Account menu"></button><a aria-label="Profile" href="/OverTimeBharat"></a>';
    await expect(new XContentCoordinator().runPreflight(doc)).resolves.toMatchObject({ok:true,currentHandle:'@OverTimeBharat'});
  });
  it('accepts an absolute canonical profile URL', async () => {
    const doc = document.implementation.createHTMLDocument('X');
    doc.body.innerHTML = '<button aria-label="Account menu"></button><a aria-label="Profile" href="https://x.com/OverTimeBharat"></a>';
    await expect(new XContentCoordinator().runPreflight(doc)).resolves.toMatchObject({ok:true,currentHandle:'@OverTimeBharat'});
  });
});

describe('X progressive delivery and pending records', () => {
  it('refuses delivery when the account changes while canonical detail is being read',async()=>{
    document.body.innerHTML=`<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>
      <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Root</div><button type="button">Show more</button></article>`;
    const send=vi.fn((message,callback)=>{
      if(message.type==='X_NETWORK_STATE')return Promise.resolve({ok:true});
      if(message.type==='EXTRACT_X_DETAIL'){
        document.querySelector('[data-testid="SideNav_AccountSwitcher_Button"]')!.textContent='@OtherAccount';
        callback({ok:true,data:{record:{kind:'tweet',tweet_id:'101',raw_text:'Full verified source',clean_text:'Full verified source',content_state:'complete'}}});
      }else callback({ok:true,data:{saved:1}});
    });
    vi.stubGlobal('chrome',{runtime:{sendMessage:send}});
    const result=await new XContentCoordinator().executeTimelineScrape(document,{runId:'changed-during-detail',maxPostsPerRun:1});
    expect(result).toMatchObject({ok:false,totalSaved:0,totalFailed:1,error:expect.stringContaining('Different X account')});
    expect(send.mock.calls.filter(([m])=>m.type==='X_BATCH')).toHaveLength(0);
    expect(send.mock.calls.filter(([m])=>m.type==='X_CAPTURE_ERROR')).toHaveLength(1);
  });

  afterEach(() => vi.unstubAllGlobals());
  it.each(['Unexpanded Show more', 'Unexpanded Show this thread', 'Article body missing', 'Detail page did not mount'])('halts after %s without opening the next card', async (failure) => {
    document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>
      <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">First card</div><button type="button">Show more</button></article>
      <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/102"></a><div data-testid="tweetText">Next card</div><button type="button">Show more</button></article>`;
    const send = vi.fn((message, callback) => message.type === 'X_NETWORK_STATE' ? Promise.resolve({ok:true}) : message.type === 'EXTRACT_X_DETAIL'
      ? callback({ ok: false, error: { code: 'DETAIL_EXTRACTION_FAILED', message: failure } })
      : callback({ ok: true }));
    vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
    const result = await new XContentCoordinator().executeTimelineScrape(document, { runId: 'first-failure', maxPostsPerRun: 220 });
    expect(result).toMatchObject({ ok: false, totalFailed: 1, totalTimelineItems: 1, totalSaved: 0, error: expect.stringContaining(failure) });
    expect(send.mock.calls.filter(([m]) => m.type === 'EXTRACT_X_DETAIL').map(([m]) => m.payload.tweet_id)).toEqual(['101']);
    expect(send.mock.calls.filter(([m]) => m.type === 'X_CAPTURE_ERROR')).toHaveLength(1);
    expect(send.mock.calls.filter(([m]) => m.type === 'X_BATCH')).toHaveLength(0);
  });
  it('reports a partial thread immediately and retains the later queue cause', async () => {
    document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Root</div><button type="button">Show more</button></article>`;
    const reports: any[] = [];
    const send = vi.fn((message, callback) => {
      if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ok:true});
      if (message.type === 'EXTRACT_X_DETAIL') callback({ ok: true, data: { record: { kind: 'thread', thread_id: '101', members: [], coverage_state: 'partial', coverage: { reason: 'No verified source end' } } } });
      else if (message.type === 'X_CAPTURE_ERROR') { reports.push(message.payload); callback({ ok: true }); }
      else {
        expect(reports).toHaveLength(1); // Persist the capture defect before attempting its batch.
        callback({ ok: false, data: { queued: true }, error: { message: 'Core timed out after 8000ms' } });
      }
    });
    vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
    const result = await new XContentCoordinator().executeTimelineScrape(document, { runId: 'two-errors', maxPostsPerRun: 1 });
    expect(result).toMatchObject({ ok: false, totalFailed: 1, totalQueued: 1 });
    expect(reports.map(report => report.message)).toEqual([expect.stringContaining('partial coverage'), 'Core timed out after 8000ms']);
    expect(reports[0]).toMatchObject({ run_id: 'two-errors', item_id: '101', code: 'X_CAPTURE_FAILED' });
  });
  it('flushes one captured item at a time and halts on durable uncommitted content', async () => {
    const doc = document;
    doc.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>
      <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">First full post</div></article>
      <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/102"></a><div data-testid="tweetText">Second full post</div></article>`;
    const send = vi.fn((message, callback) => {
      if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ok:true});
      if (message.type === 'EXTRACT_X_DETAIL') callback({ ok: true, data: { record: { kind: 'tweet', tweet_id: message.payload.tweet_id, clean_text: 'Canonical full text', content_state: 'complete' } } });
      else if (message.type === 'X_CAPTURE_ERROR') callback({ ok: true });
      else callback({ ok: false, data: { queued: true }, error: { message: 'Stored locally pending Core' } });
    });
    vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
    const result = await new XContentCoordinator().executeTimelineScrape(doc, { runId: 'pending', maxPostsPerRun: 2 });
    expect(result).toMatchObject({ ok: false, totalSaved: 0, totalFailed: 0, totalQueued: 1 });
    const batches = send.mock.calls.filter(call => call[0].type === 'X_BATCH');
    expect(batches).toHaveLength(1);
    expect(batches[0][0].payload.records.map((x: any) => x.tweet_id)).toEqual(['101']);
  });
});

describe('X canonical text and source guard distinction', () => {
  afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });
  it('does not treat error phrases inside a captured post as a source challenge', () => {
    document.body.innerHTML = '<article data-testid="tweet"><div data-testid="tweetText">The server said Try again later and suspicious activity.</div></article>';
    expect(detectChallengeOrRateLimit(document).detected).toBe(false);
    document.body.insertAdjacentHTML('beforeend','<div role="alert">Rate limit exceeded</div>');
    expect(detectChallengeOrRateLimit(document).type).toBe('RATE_LIMITED');
  });
  it('retains natural ellipsis on a settled canonical page but refuses a source-truncated marker', async () => {
    vi.useFakeTimers();
    document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">A thought trails off…</div></article>`;
    let pending = extractXDetailRecord(document, { tweetId:'101', expectThread:false });
    await vi.advanceTimersByTimeAsync(5000);
    await expect(pending).resolves.toMatchObject({ record:{ raw_text:'A thought trails off…', content_state:'complete', detail_checked_at:expect.any(String) } });
    document.querySelector('article')!.setAttribute('data-truncated','true');
    pending = extractXDetailRecord(document, { tweetId:'101', expectThread:false });
    await vi.advanceTimersByTimeAsync(5000);
    await expect(pending).resolves.toMatchObject({ error:expect.stringContaining('truncated') });
  });
});

describe('X rendering evidence', () => {
  afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); });
  it('waits for the first rendered viewport before extracting a newly loaded detail', async () => {
    vi.useFakeTimers();
    let height=0;
    vi.spyOn(window,'innerHeight','get').mockImplementation(()=>height);
    document.body.innerHTML='<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Complete mounted post</div></article>';
    const pending=extractXDetailRecord(document,{tweetId:'101',expectThread:false});
    await vi.advanceTimersByTimeAsync(500);
    height=650;
    await vi.advanceTimersByTimeAsync(3000);
    expect((await pending).record.raw_text).toBe('Complete mounted post');
  });
  it('rejects a hidden thread page instead of treating its root-only bottom as source end', async () => {
    vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('hidden');
    const result = await extractXDetailRecord(document, {tweetId:'101', expectThread:true});
    expect(result.record).toBeUndefined();
    expect(result.error).toContain('native background rendering did not provide a visible page and rendered viewport');
  });
  it('rejects a visible zero-height canonical page instead of marking its text complete', async () => {
    vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('visible');
    vi.spyOn(window, 'innerHeight', 'get').mockReturnValue(0);
    const result = await extractXDetailRecord(document, {tweetId:'101', expectThread:false});
    expect(result.record).toBeUndefined();
    expect(result.error).toContain('native background rendering did not provide a visible page and rendered viewport');
  });
});

describe('Canonical text versus quoted video playback', () => {
  afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); });
  it('settles canonical text while a quoted video is still buffering', async () => {
    vi.useFakeTimers();
    document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Complete canonical parent text</div><div data-testid="videoComponent"><div role="progressbar"></div></div></article>`;
    const spinner = document.querySelector('[role="progressbar"]')!;
    vi.spyOn(spinner, 'getClientRects').mockReturnValue([{width:60,height:60}] as any);
    let settled: any;
    void extractXDetailRecord(document, {tweetId:'101',expectThread:false}).then(result => { settled = result; });
    await vi.advanceTimersByTimeAsync(3000);
    expect(settled).toMatchObject({record:{tweet_id:'101',content_state:'complete'}});
  });
  it('does not mark a canonical page complete when its source loader never settles', async () => {
    vi.useFakeTimers();
    document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Present root text</div></article><div role="progressbar"></div>`;
    vi.spyOn(document.querySelector('[role="progressbar"]')!, 'getClientRects').mockReturnValue([{width:26,height:26}] as any);
    const result = extractXDetailRecord(document, {tweetId:'101',expectThread:false});
    await vi.advanceTimersByTimeAsync(18000);
    await expect(result).resolves.toMatchObject({error:expect.stringContaining('did not settle')});
  });

});


describe('Timeline traversal beyond repeated virtualized cards', () => {
  afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); vi.unstubAllGlobals(); vi.unstubAllEnvs(); });
  const setup = () => {
    vi.useFakeTimers();
    document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">A very tall card</div></article>`;
    vi.stubGlobal('chrome', { runtime: { sendMessage: (m:any, cb:any) => m.type==='X_NETWORK_STATE' ? Promise.resolve({ok:true}) : cb(m.type === 'EXTRACT_X_DETAIL' ? {ok:true,data:{record:{kind:'tweet',tweet_id:m.payload.tweet_id,content_state:'complete'}}} : m.type === 'X_CAPTURE_ERROR' ? {ok:true} : {ok:true,data:{saved:m.payload.records.length}}) } });
  };
  it('reaches a new post after more than four seen-card viewports above the bottom', async () => {
    setup();
    let y=0, scrolls=0;
    vi.spyOn(window,'scrollY','get').mockImplementation(()=>y);
    vi.spyOn(document.documentElement,'scrollHeight','get').mockReturnValue(50000);
    vi.spyOn(window,'scrollBy').mockImplementation(()=>{
      y+=800;
      if (++scrolls===6) document.body.insertAdjacentHTML('beforeend',`<article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/102"></a><div data-testid="tweetText">Next post below tall card</div></article>`);
    });
    const result=new XContentCoordinator().executeTimelineScrape(document,{runId:'tall-card',maxPostsPerRun:2});
    await vi.advanceTimersByTimeAsync(20000);
    await expect(result).resolves.toMatchObject({ok:true,totalTimelineItems:2,totalSaved:2});
  });
  it('D-072a: stuck scroll above bottom is not a hard failure when genuinely-new items were saved', async () => {
    setup();
    vi.spyOn(window,'scrollY','get').mockReturnValue(1000);
    vi.spyOn(document.documentElement,'scrollHeight','get').mockReturnValue(50000);
    vi.spyOn(window,'scrollBy').mockImplementation(()=>{});
    const result=new XContentCoordinator().executeTimelineScrape(document,{runId:'stalled-scroll',maxPostsPerRun:2});
    await vi.advanceTimersByTimeAsync(100000);
    const resolved=await result;
    expect(resolved.totalSaved).toBeGreaterThan(0);
    expect(resolved.error).toBeUndefined();
  });
  it('finishes below the configured cap only after repeated stable bottom observations', async () => {
    setup();
    vi.spyOn(window,'scrollY','get').mockReturnValue(1000);
    vi.spyOn(window,'innerHeight','get').mockReturnValue(800);
    vi.spyOn(document.documentElement,'scrollHeight','get').mockReturnValue(1800);
    const scroll=vi.spyOn(window,'scrollBy').mockImplementation(()=>{});
    const pending=new XContentCoordinator().executeTimelineScrape(document,{runId:'verified-bottom',maxPostsPerRun:2});
    await vi.advanceTimersByTimeAsync(8000);
    await expect(pending).resolves.toMatchObject({ok:true,totalSaved:1,totalTimelineItems:1,hitOverlap:false});
    expect(scroll.mock.calls.length).toBeGreaterThanOrEqual(4);
  });
  it('waits for the first timeline card to hydrate before extracting', async () => {
    setup();
    const card=document.querySelector('article')!;
    card.remove();
    const scroll=vi.spyOn(window,'scrollBy').mockImplementation(()=>{});
    setTimeout(()=>document.body.append(card),500);
    const pending=new XContentCoordinator().executeTimelineScrape(document,{runId:'mounted-card',maxPostsPerRun:1});
    await vi.advanceTimersByTimeAsync(1000);
    await expect(pending).resolves.toMatchObject({ok:true,totalSaved:1,totalTimelineItems:1});
    expect(scroll).not.toHaveBeenCalled();
  });
  it('does not treat an unmounted empty viewport as a verified source end', async () => {
    setup();
    document.querySelector('article')!.remove();
    vi.spyOn(window,'scrollY','get').mockReturnValue(1000);
    vi.spyOn(window,'innerHeight','get').mockReturnValue(800);
    vi.spyOn(document.documentElement,'scrollHeight','get').mockReturnValue(1800);
    vi.spyOn(window,'scrollBy').mockImplementation(()=>{});
    const pending=new XContentCoordinator().executeTimelineScrape(document,{runId:'empty-bottom',maxPostsPerRun:2});
    await vi.advanceTimersByTimeAsync(100000);
    await expect(pending).resolves.toMatchObject({ok:false,totalSaved:0,totalTimelineItems:0,error:expect.stringContaining('mounted no tweet cards')});
  });
});


describe('Late thread bottom settlement', () => {
  it('reaches replies below a tall article without spending the traversal budget inside its body',async()=>{
    vi.useFakeTimers();
    document.body.innerHTML=`<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Article root</div><div data-testid="article-body">Long article body</div></article><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/102"></a><div data-testid="tweetText">Continuation</div></article>`;
    const height=50*Math.min(650,window.innerHeight*.8)+window.innerHeight;let y=0;
    vi.spyOn(window,'scrollY','get').mockImplementation(()=>y);
    vi.spyOn(document.documentElement,'scrollHeight','get').mockReturnValue(height);
    vi.spyOn(document.querySelector('article')!,'getBoundingClientRect').mockImplementation(()=>({top:-y,bottom:height-window.innerHeight-y,height:height-window.innerHeight} as DOMRect));
    vi.spyOn(window,'scrollBy').mockImplementation((options:any)=>{y=Math.min(height-window.innerHeight,y+options.top);});
    const result=extractXDetailRecord(document,{tweetId:'101',expectThread:true});
    await vi.advanceTimersByTimeAsync(29000);
    await expect(result).resolves.toMatchObject({record:{tweet_ids:['101','102'],coverage:{source_end_observed:true,bottom_checks:3}}});
  });

  afterEach(()=>{vi.useRealTimers();vi.restoreAllMocks();});
  it('finishes the remaining bottom checks when bottom is reached on the final traversal pass',async()=>{
    vi.useFakeTimers();
    document.body.innerHTML=`<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Root</div></article><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/102"></a><div data-testid="tweetText">Continuation</div></article>`;
    const step=Math.min(650,window.innerHeight*.8),height=25*step+window.innerHeight;
    let y=0;
    vi.spyOn(window,'scrollY','get').mockImplementation(()=>y);
    vi.spyOn(document.documentElement,'scrollHeight','get').mockReturnValue(height);
    vi.spyOn(window,'scrollBy').mockImplementation(()=>{y=Math.min(height-window.innerHeight,y+step);});
    const result=extractXDetailRecord(document,{tweetId:'101',expectThread:true});
    await vi.advanceTimersByTimeAsync(29000);
    await expect(result).resolves.toMatchObject({record:{coverage_state:'partial',coverage:{source_end_observed:true,bottom_checks:3,member_detail_verified:false}}});
  });
});

it('settles canonical parent text independently of image buffering and unrelated reply loading', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"><time datetime="2026-10-10T00:00:00Z"></time></a><div data-testid="tweetText">Complete canonical parent text</div><div data-testid="tweetPhoto"><div role="progressbar"></div></div></article><div data-testid="inline_reply_offscreen" role="progressbar"></div>';
  for (const spinner of document.querySelectorAll('[role="progressbar"]')) vi.spyOn(spinner, 'getClientRects').mockReturnValue([{ width: 30, height: 30 }] as any);
  try {
    const result = extractXDetailRecord(document, { tweetId: '101', expectThread: false });
    await vi.advanceTimersByTimeAsync(20000);
    expect((await result).record?.raw_text).toBe('Complete canonical parent text');
  } finally { vi.useRealTimers(); vi.restoreAllMocks(); }
});

it('settles a canonical parent while a separate reply cell continues loading', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><div data-testid="primaryColumn"><div data-testid="cellInnerDiv"><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"><time datetime="2026-10-10T00:00:00Z"></time></a><div data-testid="tweetText">Complete canonical parent text</div></article></div><div data-testid="cellInnerDiv"><div role="progressbar"></div></div></div>';
  vi.spyOn(document.querySelector('[role="progressbar"]')!, 'getClientRects').mockReturnValue([{ width: 30, height: 30 }] as any);
  try {
    const result = extractXDetailRecord(document, { tweetId: '101', expectThread: false });
    await vi.advanceTimersByTimeAsync(20000);
    expect((await result).record?.raw_text).toBe('Complete canonical parent text');
  } finally { vi.useRealTimers(); vi.restoreAllMocks(); }
});

it('reports a stalled thread loader explicitly instead of accepting a one-post prefix', async () => {
  vi.useFakeTimers();
  vi.spyOn(window, 'scrollBy').mockImplementation(() => {});
  document.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"><time datetime="2026-10-10T00:00:00Z"></time></a><div data-testid="tweetText">Thread root</div></article><div role="progressbar"></div>';
  vi.spyOn(document.querySelector('[role="progressbar"]')!, 'getClientRects').mockReturnValue([{ width: 30, height: 30 }] as any);
  try {
    const result = extractXDetailRecord(document, { tweetId: '101', expectThread: true });
    await vi.advanceTimersByTimeAsync(30000);
    expect((await result).error).toMatch(/^X thread loading stalled;/);
    expect((await result).record).toBeUndefined();
  } finally { vi.useRealTimers(); vi.restoreAllMocks(); }
});

describe('D-103: no silent skips', () => {
  it('surfaces an unbindable timeline card as a miss, with its status href', async () => {
    document.body.innerHTML = `<article data-testid="tweet"><div data-testid="User-Name">A @a</div><a href="/a/status/404"><time></time></a><div data-testid="tweetText">Bindable</div></article><article data-testid="tweet"><div data-testid="tweetText">Unbindable card</div></article>`;
    const seen: any[] = [];
    const result = await collectTimelineTweets(document, [], 200, miss => seen.push(miss));
    expect(result.records).toHaveLength(1);
    expect(result.misses).toEqual([{ code: 'X_CAPTURE_WEIRD_ISSUE',
      message: 'A timeline card could not be bound to a canonical post; markup may have changed.' }]);
    expect(seen).toEqual(result.misses);
  });
  it('records no misses for a fully bindable timeline', async () => {
    document.body.innerHTML = `<article data-testid="tweet"><div data-testid="User-Name">A @a</div><a href="/a/status/101"><time></time></a><div data-testid="tweetText">Complete</div></article>`;
    const seen: any[] = [];
    const result = await collectTimelineTweets(document, [], 200, miss => seen.push(miss));
    expect(result.misses).toEqual([]);
    expect(seen).toEqual([]);
  });
});

describe('Authored chain end before a third-party reply tree', () => {
  function post(id: string, handle: string) {
    return `<article data-testid="tweet"><div data-testid="User-Name">${handle} @${handle}</div><a href="/${handle}/status/${id}"><time datetime="2026-10-10T00:00:00Z"></time></a><div data-testid="tweetText">Full ${id}</div></article>`;
  }
  it.each([false, true])('settles the authored end independently of a long third-party tree (late member=%s)', async late => {
    vi.useFakeTimers();
    document.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>' + post('101','a') + post('102','a') + post('201','other') + '<div role="progressbar"></div>';
    const context = document.querySelectorAll('article')[2];
    vi.spyOn(context, 'getBoundingClientRect').mockReturnValue({top:600,bottom:750} as any);
    vi.spyOn(document.querySelector('[role="progressbar"]')!, 'getClientRects').mockReturnValue([{width:30,height:30}] as any);
    vi.spyOn(document.documentElement, 'scrollHeight', 'get').mockReturnValue(50000);
    vi.spyOn(window, 'scrollBy').mockImplementation(() => {});
    if (late) setTimeout(() => context.insertAdjacentHTML('beforebegin', post('103','a')), 1000);
    try {
      const pending = extractXDetailRecord(document, {tweetId:'101',expectThread:true});
      await vi.advanceTimersByTimeAsync(30000);
      expect((await pending).record).toMatchObject({tweet_ids:late?['101','102','103']:['101','102'],coverage:{source_end_observed:true,context_boundary_tweet_id:'201'}});
      expect(window.scrollBy).not.toHaveBeenCalled();
    } finally {vi.useRealTimers();vi.restoreAllMocks();}
  });
  it.each(['loading', 'continuation'])('does not exhaust an authored chain with unresolved %s before the context boundary', async blocker => {
    vi.useFakeTimers();
    document.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>' + post('101','a') + post('102','a') + (blocker === 'loading' ? '<div role="progressbar"></div>' : '<button>Show more replies</button>') + post('201','other');
    vi.spyOn(document.querySelectorAll('article')[2], 'getBoundingClientRect').mockReturnValue({top:600,bottom:750} as any);
    if (blocker === 'loading') vi.spyOn(document.querySelector('[role="progressbar"]')!, 'getClientRects').mockReturnValue([{width:30,height:30}] as any);
    vi.spyOn(window, 'scrollBy').mockImplementation(() => {});
    try {
      const pending = extractXDetailRecord(document, {tweetId:'101',expectThread:true});
      await vi.advanceTimersByTimeAsync(30000);
      expect((await pending).record).toMatchObject({tweet_ids:['101','102'],coverage:{source_end_observed:false}});
    } finally {vi.useRealTimers();vi.restoreAllMocks();}
  });
  it('keeps an unbindable thread card in coverage so the partial miss is actionable', async () => {
    vi.useFakeTimers();
    document.body.innerHTML = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button>' + post('101','a') + '<article data-testid="tweet"><div data-testid="tweetText">Unbindable card markup</div></article>' + post('102','a');
    vi.spyOn(window,'scrollBy').mockImplementation(() => {});
    try {
      const pending = extractXDetailRecord(document, {tweetId:'101',expectThread:true});
      await vi.advanceTimersByTimeAsync(30000);
      const record = (await pending).record;
      expect(record.coverage).toMatchObject({parsed_every_card:false,unparsed_cards:[{text:'Unbindable card markup'}]});
    } finally {vi.useRealTimers();vi.restoreAllMocks();}
  });

});

describe('ordinary quoted post capture', () => {
  afterEach(()=>{vi.useRealTimers();window.history.replaceState({},'', '/');});
  it.each([false,true])('opens the embedded post without borrowing its prose (thread=%s)', async thread => {
    vi.useFakeTimers();
    window.history.replaceState({},'', '/a/status/101');
    document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><div data-testid="User-Name">Author @a</div><a href="/a/status/101"><time></time></a><div role="link"><div data-testid="User-Name">Quote @q</div><div data-testid="tweetText">Clipped quoted prose…</div>${thread?'<span>Show this thread</span>':''}</div></article>`;
    document.querySelector('[role="link"]')!.addEventListener('click',()=>window.history.pushState({},'', '/q/status/201'));
    const pending=extractXDetailRecord(document,{tweetId:'101',expectThread:false});
    await vi.advanceTimersByTimeAsync(5000);
    await expect(pending).resolves.toMatchObject({record:{tweet_id:'101',raw_text:'',clean_text:'',quote_tweet_id:'201',quoted_detail:{tweet_id:'201',expect_thread:thread}}});
  });
});

describe('quoted article without tweetText', () => {
  afterEach(()=>{vi.useRealTimers();window.history.replaceState({},'', '/');});
  it.each([false,true])('opens its article quote and preserves explicit thread intent (%s)', async thread => {
    vi.useFakeTimers();window.history.replaceState({},'', '/a/status/101');
    document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><div data-testid="User-Name">Author @a</div><div data-testid="tweetText">Full course announcement</div><div role="link"><div data-testid="User-Name">Author @a</div><img data-testid="article-cover-image"><div>Article title and preview...</div></div><a href="/a/status/101"><time></time></a></article>`;
    document.querySelector('[role="link"]')!.addEventListener('click',()=>window.history.pushState({},'', '/a/status/201'));
    const pending=extractXDetailRecord(document,{tweetId:'101',expectThread:false,expectArticle:true,expectQuotedThread:thread});
    await vi.advanceTimersByTimeAsync(5000);
    await expect(pending).resolves.toMatchObject({record:{tweet_id:'101',raw_text:'Full course announcement',quote_tweet_id:'201',quoted_detail:{tweet_id:'201',expect_thread:thread,expect_article:true}}});
  });
});

describe('Thread control inside a nested quote',()=>{
  afterEach(()=>{vi.useRealTimers();window.history.replaceState({},'', '/');});
  it('follows the nested quote only after a single authored prefix ends at third-party context',async()=>{
    vi.useFakeTimers();window.history.replaceState({},'', '/b/status/201');
    document.body.innerHTML='<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><article data-testid="tweet"><div data-testid="User-Name">B @b</div><div data-testid="tweetText">Middle quote commentary</div><a href="/b/status/201"><time></time></a><div role="link"><div data-testid="User-Name">C @c</div><div data-testid="tweetText">Nested thread preview</div></div></article><article data-testid="tweet"><div data-testid="User-Name">Guest @guest</div><div data-testid="tweetText">Unrelated reply</div><a href="/guest/status/901"><time></time></a></article>';
    document.querySelector('[role="link"]')!.addEventListener('click',()=>window.history.pushState({},'', '/c/status/301'));
    const pending=extractXDetailRecord(document,{tweetId:'201',expectThread:true});
    await vi.advanceTimersByTimeAsync(12_000);
    await expect(pending).resolves.toMatchObject({record:{kind:'tweet',tweet_id:'201',raw_text:'Middle quote commentary',quote_tweet_id:'301',quoted_detail:{tweet_id:'301',expect_thread:true}}});
  });
});

describe('X refreshed-document checkpoint recovery',()=>{
  afterEach(()=>{vi.useRealTimers();vi.restoreAllMocks();vi.unstubAllGlobals();vi.unstubAllEnvs();});
  const card=(id:string)=>`<article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/${id}"></a><div data-testid="tweetText">Post ${id}</div><button type="button">Show more</button></article>`;
  const setup=()=>{
    const send=vi.fn((m:any,cb:any)=>m.type==='X_NETWORK_STATE'?Promise.resolve({ok:true}):cb(m.type==='EXTRACT_X_DETAIL'?{ok:true,data:{record:{kind:'tweet',tweet_id:m.payload.tweet_id,content_state:'complete',clean_text:'Canonical'}}}:{ok:true,data:{saved:1}}));
    vi.stubGlobal('chrome',{runtime:{sendMessage:send}});return send;
  };
  it('D-072a: skips an already-captured post as a cheap skip (no detail/batch) and continues to genuinely-new posts',async()=>{
    vi.useFakeTimers();
    // Keep the viewport "above bottom" so the loop exits via maxPostsPerRun/queue, not source-end settle.
    Object.defineProperty(window,'scrollY',{configurable:true,get:()=>500});
    Object.defineProperty(window,'innerHeight',{configurable:true,get:()=>800});
    vi.spyOn(document.documentElement,'scrollHeight','get').mockReturnValue(5000);
    vi.spyOn(window,'scrollBy').mockImplementation(()=>{});
    document.body.innerHTML='<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>'+card('101')+card('102');
    const send=setup();
    const pending=new XContentCoordinator().executeTimelineScrape(document,{runId:'overlap',knownCheckpointIds:['101'],maxPostsPerRun:3});
    await vi.advanceTimersByTimeAsync(120000);
    const result=await pending;
    expect(result.hitOverlap).toBe(true);
    expect(result.overlapId).toBe('101');
    // 101 is a cheap skip: no detail/batch for it; 102 is genuinely new.
    const detailIds=send.mock.calls.filter(([m])=>m.type==='EXTRACT_X_DETAIL').map(([m])=>m.payload.tweet_id);
    expect(detailIds).toEqual(['102']);
    expect(send.mock.calls.filter(([m])=>m.type==='X_BATCH').length).toBe(1);
  });
  it('skips the verified prefix, finds the anchor and opens only the next post',async()=>{
    document.body.innerHTML='<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>'+card('101')+card('102')+card('103');
    const send=setup();
    const result=await new XContentCoordinator().executeTimelineScrape(document,{runId:'resume',maxPostsPerRun:3,resume:{seenTweetIds:['101','102'],afterTweetId:'102',capturedCount:2,savedCount:2}});
    expect(send.mock.calls.filter(([m])=>m.type==='EXTRACT_X_DETAIL').map(([m])=>m.payload.tweet_id)).toEqual(['103']);
    expect(result).toMatchObject({ok:true,totalTimelineItems:3,totalSaved:3});
  });
  it('scrolls beyond already verified cards without extracting the prefix',async()=>{
    vi.useFakeTimers();
    vi.stubEnv('NODE_ENV','production');
    vi.spyOn(navigator,'userAgent','get').mockReturnValue('Chrome');
    const header='<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>';
    document.body.innerHTML=header+card('101');
    vi.spyOn(window,'scrollBy').mockImplementation((options:any)=>{
      document.body.innerHTML=header+card('102')+card('103');
    });
    const send=setup();
    const pending=new XContentCoordinator().executeTimelineScrape(document,{runId:'seek',maxPostsPerRun:3,resume:{seenTweetIds:['101','102'],afterTweetId:'102',capturedCount:2,savedCount:2}});
    await vi.advanceTimersByTimeAsync(30_000);
    await expect(pending).resolves.toMatchObject({ok:true,totalTimelineItems:3});
    expect(send.mock.calls.filter(([m])=>m.type==='EXTRACT_X_DETAIL').map(([m])=>m.payload.tweet_id)).toEqual(['103']);
  });
  it('continues after an anchor disappears without extracting any committed post',async()=>{
    vi.useFakeTimers();
    document.body.innerHTML='<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>'+card('101')+card('103');
    vi.spyOn(window,'scrollBy').mockImplementation(()=>{});const send=setup();
    const pending=new XContentCoordinator().executeTimelineScrape(document,{runId:'missing',maxPostsPerRun:3,resume:{seenTweetIds:['101','102'],afterTweetId:'102',capturedCount:2,savedCount:2}});
    await vi.advanceTimersByTimeAsync(30_000);
    await expect(pending).resolves.toMatchObject({ok:true,totalTimelineItems:3,totalSaved:3});
    expect(send.mock.calls.filter(([m])=>m.type==='EXTRACT_X_DETAIL').map(([m])=>m.payload.tweet_id)).toEqual(['103']);
  });
});

describe('Atomic root delivery',()=>{
 afterEach(()=>vi.unstubAllGlobals());
 it('keeps a root and more than25 descendants in one acknowledged delivery',async()=>{
  document.body.innerHTML='<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2><article data-testid="tweet"><div data-testid="User-Name">Author @a</div><a href="/a/status/101"></a><div data-testid="tweetText">Root</div><button type="button">Show more</button></article>';
  const batches:any[]=[];
  const members=Array.from({length:30},(_,i)=>({tweet_id:String(101+i),clean_text:`full member ${i}`,raw_text:`full member ${i}`,content_state:'complete',detail_checked_at:'2026-10-13T00:00:00Z'}));
  vi.stubGlobal('chrome',{runtime:{sendMessage:(m:any,cb:any)=>{
    if(m.type==='X_NETWORK_STATE')return Promise.resolve({ok:true});
    if(m.type==='EXTRACT_X_DETAIL')cb({ok:true,data:{record:{kind:'thread',thread_id:'101',root_tweet_id:'101',members,coverage_state:'complete'}}});
    else if(m.type==='X_BATCH'){batches.push(m.payload);cb({ok:true,data:{saved:m.payload.records.length}});}
    else cb({ok:true});
  }}});
  await new XContentCoordinator().executeTimelineScrape(document,{runId:'atomic',maxPostsPerRun:1});
  expect(batches).toHaveLength(1);expect(batches[0].root_ids).toEqual(['101']);expect(batches[0].records).toHaveLength(31);
  expect(batches[0].records.filter((r:any)=>r.kind==='tweet').map((r:any)=>r.tweet_id)).toEqual(members.map(r=>r.tweet_id));
 });
});

// D-101: every timeline miss class must reach the observer deterministically.
describe('D-101 deterministic miss observer', () => {
 afterEach(() => { setXCollectionPaused(document, false); vi.useRealTimers(); vi.unstubAllGlobals(); });

 it('never blocks the collector when the worker never acknowledges a miss', async () => {
  vi.useFakeTimers();
  const send = vi.fn(); // The reply callback is intentionally never invoked.
  vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
  const pending = reportXCaptureMiss({ run_id: 'silent-worker', code: 'X_CAPTURE_WEIRD_ISSUE', message: 'miss', pause: true });
  await vi.advanceTimersByTimeAsync(X_MISS_REPORT_TIMEOUT_MS + 1);
  await expect(pending).resolves.toMatchObject({ ok: false, error: { code: 'X_MISS_REPORT_TIMEOUT' } });
  expect(send).toHaveBeenCalledOnce();
 });

 it('settles a miss report as a failure when sendMessage throws', async () => {
  vi.stubGlobal('chrome', { runtime: { sendMessage: () => { throw new Error('runtime gone'); } } });
  await expect(reportXCaptureMiss({ run_id: 'gone', code: 'X_SHOW_MORE_MISSED', message: 'miss', pause: true }))
   .resolves.toMatchObject({ ok: false, error: { code: 'X_MISS_REPORT_FAILED' } });
 });

 const cases: Array<[string, string, string]> = [
  ['show this thread', '<a href="/author/status/101"><span>Show this thread</span></a>', 'X_SHOW_THREAD_MISSED'],
  ['article preview', '<a href="/i/article/999">Read article</a>', 'X_ARTICLE_EXPANSION_MISSED'],
  ['unclassified detail failure', '', 'X_CAPTURE_WEIRD_ISSUE'],
 ];
 it.each(cases)('emits a paused, evidence-bearing miss for %s', async (_label, marker, expectedCode) => {
  document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>
   <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">First card</div><button type="button">Show more</button>${marker}</article>
   <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/102"></a><div data-testid="tweetText">Next card</div><button type="button">Show more</button></article>`;
  const misses: any[] = [];
  const send = vi.fn((message: any, cb: any) => {
   if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ ok: true });
   if (message.type === 'EXTRACT_X_DETAIL') {
    if (message.payload.tweet_id === '101') cb({ ok: false, error: { code: 'DETAIL_EXTRACTION_FAILED', message: 'detail failed' } });
    else cb({ ok: true, data: { record: { kind: 'tweet', tweet_id: message.payload.tweet_id, raw_text: 'full', clean_text: 'full', content_state: 'complete' } } });
   } else if (message.type === 'X_CAPTURE_MISS') {
    misses.push(message.payload);
    setTimeout(() => setXCollectionPaused(document, false), 0); // observer resumes after the fix
    cb({ ok: true });
   } else cb({ ok: true, data: { saved: 1 } });
  });
  vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
  const result = await new XContentCoordinator().executeTimelineScrape(document, { runId: 'miss-run', maxPostsPerRun: 2, buildMode: true });
  expect(misses).toHaveLength(1);
  expect(misses[0]).toMatchObject({ run_id: 'miss-run', code: expectedCode, item_id: '101', pause: true, scroll_y: expect.any(Number) });
  // The miss paused rather than stopped: the next committed item was still processed after resume.
  expect(send.mock.calls.filter(([m]: any) => m.type === 'EXTRACT_X_DETAIL').map(([m]: any) => m.payload.tweet_id)).toEqual(['101', '102']);
  // The miss is counted as a failure, but traversal did not halt at it.
  expect(result).toMatchObject({ ok: false, totalTimelineItems: 2, totalFailed: 1, totalSaved: 1 });
 });

 it('treats an unbindable timeline card as an unclassified miss in build mode', async () => {
  document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>
   <article data-testid="tweet"><div>Markup changed; no canonical link</div></article>
   <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/102"></a><div data-testid="tweetText">Next card</div><button type="button">Show more</button></article>`;
  const misses: any[] = [];
  const send = vi.fn((message: any, cb: any) => {
   if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ ok: true });
   if (message.type === 'X_CAPTURE_MISS') {
    misses.push(message.payload);
    setTimeout(() => setXCollectionPaused(document, false), 0);
    cb({ ok: true });
   } else if (message.type === 'EXTRACT_X_DETAIL') cb({ ok: true, data: { record: { kind: 'tweet', tweet_id: message.payload.tweet_id, raw_text: 'full', clean_text: 'full', content_state: 'complete' } } });
   else cb({ ok: true, data: { saved: 1 } });
  });
  vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
  const result = await new XContentCoordinator().executeTimelineScrape(document, { runId: 'unbindable', maxPostsPerRun: 1, buildMode: true });
  expect(misses).toHaveLength(1);
  expect(misses[0]).toMatchObject({ run_id: 'unbindable', code: 'X_CAPTURE_WEIRD_ISSUE', pause: true });
  expect(send.mock.calls.filter(([m]: any) => m.type === 'EXTRACT_X_DETAIL').map(([m]: any) => m.payload.tweet_id)).toEqual(['102']);
  expect(result.totalTimelineItems).toBe(1);
 });

 // D-083: the exact silent-wedge class behind X_COLLECTOR_PROGRESS_STALLED. With
 // no reply from the worker, the old unbounded await froze the whole collector
 // and emitted nothing; Core's 180s watchdog was the only detector.
 it('D-083: a detail read whose worker never replies settles at the online-time budget, emits a paused miss, and does not wedge the collector', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>
   <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">First card</div><button type="button">Show more</button></article>
   <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/102"></a><div data-testid="tweetText">Next card</div><button type="button">Show more</button></article>`;
  const misses: any[] = [];
  const send = vi.fn((message: any, cb: any) => {
   if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ ok: true });
   if (message.type === 'EXTRACT_X_DETAIL') {
    if (message.payload.tweet_id === '101') return; // worker never calls the reply callback
    cb({ ok: true, data: { record: { kind: 'tweet', tweet_id: message.payload.tweet_id, raw_text: 'full', clean_text: 'full', content_state: 'complete' } } });
   } else if (message.type === 'X_CAPTURE_MISS') {
    misses.push(message.payload);
    setTimeout(() => setXCollectionPaused(document, false), 0); // observer resumes after the fix
    cb({ ok: true });
   } else if (typeof cb === 'function') cb({ ok: true, data: { saved: 1 } });
  });
  vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
  const scrape = new XContentCoordinator().executeTimelineScrape(document, { runId: 'hung-detail', maxPostsPerRun: 2, buildMode: true });
  await vi.advanceTimersByTimeAsync(X_DETAIL_REQUEST_TIMEOUT_MS + 1000);
  const result = await scrape;
  expect(misses).toHaveLength(1);
  expect(misses[0]).toMatchObject({ run_id: 'hung-detail', code: 'X_CAPTURE_WEIRD_ISSUE', item_id: '101', pause: true });
  expect(String(misses[0].message)).toContain('X_DETAIL_REQUEST_TIMEOUT');
  // The stuck item did not consume the rest of the run: 102 was still processed.
  expect(send.mock.calls.filter(([m]: any) => m.type === 'EXTRACT_X_DETAIL').map(([m]: any) => m.payload.tweet_id)).toEqual(['101', '102']);
  expect(result).toMatchObject({ ok: false, totalTimelineItems: 2, totalFailed: 1, totalSaved: 1 });
 });
});

// D-083 systemic variant: X_BATCH acknowledgement was the last unbounded
// content→worker wait. A service-worker restart mid-batch left the reply
// callback unfired and froze the collector until Core's watchdog alone noticed.
describe('D-083 X batch acknowledgement deadline', () => {
 afterEach(() => { setXCollectionPaused(document, false); vi.useRealTimers(); vi.unstubAllGlobals(); });

 it('settles at the online-time deadline with X_BATCH_ACK_TIMEOUT when the worker never replies', async () => {
  vi.useFakeTimers();
  const send = vi.fn((message: any, cb: any) => {
   if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ ok: true });
   if (message.type === 'X_BATCH') return; // worker never calls the reply callback
   if (typeof cb === 'function') cb({ ok: true });
  });
  vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
  const pending = sendBatchToWorker('hung-batch-unit', [{ tweet_id: '101' }], ['101'], document);
  await vi.advanceTimersByTimeAsync(X_BATCH_ACK_TIMEOUT_MS + 1000);
  await expect(pending).resolves.toMatchObject({ ok: false, error: { code: 'X_BATCH_ACK_TIMEOUT' } });
  expect(send.mock.calls.filter(([m]: any) => m.type === 'X_BATCH')).toHaveLength(1);
 });

 it('emits a paused D-101 miss for a never-acknowledged batch and keeps collecting', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>
   <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">First card</div><button type="button">Show more</button></article>
   <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/102"></a><div data-testid="tweetText">Next card</div><button type="button">Show more</button></article>`;
  const misses: any[] = [];
  let batchCalls = 0;
  const send = vi.fn((message: any, cb: any) => {
   if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ ok: true });
   if (message.type === 'EXTRACT_X_DETAIL') cb({ ok: true, data: { record: { kind: 'tweet', tweet_id: message.payload.tweet_id, raw_text: 'full', clean_text: 'full', content_state: 'complete' } } });
   else if (message.type === 'X_BATCH') {
    batchCalls++;
    if (batchCalls === 1) return; // the first batch is never acknowledged
    cb({ ok: true, data: { saved: message.payload.records.length } });
   } else if (message.type === 'X_CAPTURE_MISS') {
    misses.push(message.payload);
    setTimeout(() => setXCollectionPaused(document, false), 0); // observer resumes after the fix
    cb({ ok: true });
   } else if (message.type === 'X_CAPTURE_ERROR') cb({ ok: true });
   else if (typeof cb === 'function') cb({ ok: true });
  });
  vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
  const scrape = new XContentCoordinator().executeTimelineScrape(document, { runId: 'hung-batch', maxPostsPerRun: 2, buildMode: true });
  await vi.advanceTimersByTimeAsync(X_BATCH_ACK_TIMEOUT_MS + 1000);
  const result = await scrape;
  expect(misses).toHaveLength(1);
  expect(misses[0]).toMatchObject({ run_id: 'hung-batch', code: 'X_BATCH_ACK_TIMEOUT', item_id: '101', pause: true, scroll_y: expect.any(Number) });
  expect(String(misses[0].message)).toContain('X_BATCH_ACK_TIMEOUT');
  // The stuck batch did not consume the rest of the run: 102 was still collected and committed.
  expect(send.mock.calls.filter(([m]: any) => m.type === 'EXTRACT_X_DETAIL').map(([m]: any) => m.payload.tweet_id)).toEqual(['101', '102']);
  expect(send.mock.calls.filter(([m]: any) => m.type === 'X_BATCH')).toHaveLength(2);
  expect(result).toMatchObject({ ok: false, totalTimelineItems: 2, totalFailed: 1, totalSaved: 1 });
 });

  it('wall-clock cap breaks a stranded paused batch wait when xOnlineNow is frozen', async () => {
   vi.useFakeTimers();
   bindXNetwork(document);
   setXCollectionPaused(document, true);
   const send = vi.fn((message: any, cb: any) => {
    if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ ok: true });
    if (message.type === 'X_BATCH') return; // worker never replies
    if (typeof cb === 'function') cb({ ok: true });
   });
   vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
   const pending = sendBatchToWorker('stranded-batch', [{ tweet_id: '101' }], ['101'], document);
   await vi.advanceTimersByTimeAsync(X_BATCH_ACK_TIMEOUT_MS + X_PAUSE_RECOVERY_TIMEOUT_MS + 16_000);
   await expect(pending).resolves.toMatchObject({ ok: false, error: { code: 'X_BATCH_ACK_TIMEOUT' } });
  });
});

// ROOT CAUSE: an MV3 restart between the miss report and the unpause left the
// content script paused forever inside an unbounded waitForXNetwork loop.
describe('orphaned pause watchdog (worker restart)', () => {
 afterEach(() => { setXCollectionPaused(document, false); vi.useRealTimers(); vi.unstubAllGlobals(); });

 it('auto-releases a stuck pause on wall-clock time while the online clock stays frozen', async () => {
  vi.useFakeTimers();
  vi.stubGlobal('chrome', { runtime: { sendMessage: vi.fn((m: any) => m.type === 'X_NETWORK_STATE' ? Promise.resolve({ ok: true }) : Promise.resolve({ ok: true })) } });
  bindXNetwork(document);
  const before = xOnlineNow(document);
  setXCollectionPaused(document, true);
  let settled: boolean | undefined;
  const waiting = waitForXNetwork(document).then(value => { settled = value; return value; });
  await vi.advanceTimersByTimeAsync(X_PAUSE_RECOVERY_TIMEOUT_MS - 1000);
  expect(settled).toBeUndefined();
  expect(document.documentElement.getAttribute('data-ti-paused')).toBe('true');
  expect(xNetworkStalled(document)).toBe(false);
  await vi.advanceTimersByTimeAsync(1200);
  expect(await waiting).toBe(false);
  expect(document.documentElement.getAttribute('data-ti-paused')).toBe('false');
  expect(xNetworkStalled(document)).toBe(true);
  // The stall reason is one-shot and reaches the caller that classifies the miss.
  expect(String(consumeXNetworkStall(document))).toContain('without an unpause');
  expect(consumeXNetworkStall(document)).toBeUndefined();
  // xOnlineNow never advanced by the 120s of pause time (no false miss clock).
  expect(xOnlineNow(document) - before).toBeLessThan(1000);
 });

 it('surfaces X_COLLECTOR_PAUSE_STALLED as a fatal Core miss instead of hanging', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>
   <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">First card</div><button type="button">Show more</button></article>`;
  const misses: any[] = [];
  const errors: any[] = [];
  const send = vi.fn((message: any, cb: any) => {
   if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ ok: true });
   if (message.type === 'EXTRACT_X_DETAIL') { cb({ ok: false, error: { code: 'DETAIL_EXTRACTION_FAILED', message: 'detail failed' } }); return; }
   if (message.type === 'X_CAPTURE_MISS') { misses.push(message.payload); return; } // dead worker: no reply, no unpause
   if (message.type === 'X_CAPTURE_ERROR') { errors.push(message.payload); cb({ ok: true }); return; }
   if (typeof cb === 'function') cb({ ok: true, data: { saved: 1 } });
  });
  vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
  const scrape = new XContentCoordinator().executeTimelineScrape(document, { runId: 'orphan-pause', maxPostsPerRun: 2, buildMode: true });
  await vi.advanceTimersByTimeAsync(X_MISS_REPORT_TIMEOUT_MS + X_PAUSE_RECOVERY_TIMEOUT_MS + 5000);
  const result = await scrape;
  expect(misses).toHaveLength(1);
  expect(errors.some(e => e.code === 'X_COLLECTOR_PAUSE_STALLED')).toBe(true);
  expect(result.ok).toBe(false);
  expect(String(result.error)).toContain('paused');
 });

 it('does not false-fire during a genuine offline outage, only during a stranded pause', async () => {
  vi.useFakeTimers();
  vi.stubGlobal('navigator', { onLine: false });
  vi.stubGlobal('chrome', { runtime: { sendMessage: vi.fn(() => Promise.resolve({ ok: true })) } });
  bindXNetwork(document);
  let settled: boolean | undefined;
  const waiting = waitForXNetwork(document).then(value => { settled = value; return value; });
  await vi.advanceTimersByTimeAsync(X_PAUSE_RECOVERY_TIMEOUT_MS + 10_000);
  expect(settled).toBeUndefined();
  expect(xNetworkStalled(document)).toBe(false); // an outage is not a miss
  vi.stubGlobal('navigator', { onLine: true });
  document.defaultView?.dispatchEvent(new Event('online'));
  await vi.advanceTimersByTimeAsync(400);
  expect(await waiting).toBe(true);
  expect(xNetworkStalled(document)).toBe(false);
 });

 it('records a miss whose report died with the worker for the next worker to drain', async () => {
  vi.useFakeTimers();
  const stored: any = {};
  const storage = {
   get: vi.fn(async (keys: any) => Object.fromEntries(keys.map((key: string) => [key, stored[key]]))),
   set: vi.fn(async (values: any) => Object.assign(stored, values)),
  };
  vi.stubGlobal('chrome', { runtime: { sendMessage: vi.fn() }, storage: { local: storage } });
  const pending = reportXCaptureMiss({ run_id: 'restarted-worker', code: 'X_BATCH_ACK_TIMEOUT', message: 'stranded', pause: true });
  await vi.advanceTimersByTimeAsync(X_MISS_REPORT_TIMEOUT_MS + 1);
  await pending;
  expect(stored[X_PENDING_CAPTURE_MISSES_KEY]).toEqual([expect.objectContaining({
   payload: expect.objectContaining({ run_id: 'restarted-worker', code: 'X_BATCH_ACK_TIMEOUT' }),
   reason: 'X_MISS_REPORT_TIMEOUT',
  })]);
 });
});

// Capture-speed optimization: a fully-visible simple tweet is read straight from
// the timeline DOM; the (slow) detail tab is reserved for the cases the timeline
// DOM cannot fully represent.
describe('timeline-direct capture speed path', () => {
 afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });

 const okCapture = (batches?: any[]) => vi.fn((message: any, cb: any) => {
  if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ ok: true });
  if (message.type === 'EXTRACT_X_DETAIL') cb({ ok: true, data: { record: { kind: 'tweet', tweet_id: message.payload.tweet_id, content_state: 'complete' } } });
  else if (message.type === 'X_BATCH') { batches?.push(message.payload); cb({ ok: true, data: { saved: message.payload.records.length } }); }
  else cb({ ok: true });
 });

 it('extracts a complete single tweet from the timeline with no EXTRACT_X_DETAIL message', async () => {
  document.body.innerHTML = `<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>
    <article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/777"><time datetime="2026-11-22T10:00:00.000Z"></time></a><div data-testid="tweetText">A complete standalone post, fully visible on the timeline.</div></article>`;
  const batches: any[] = [];
  const send = okCapture(batches);
  vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
  const result = await new XContentCoordinator().executeTimelineScrape(document, { runId: 'direct-simple', maxPostsPerRun: 1 });
  expect(send.mock.calls.filter(([m]: any) => m.type === 'EXTRACT_X_DETAIL')).toHaveLength(0);
  expect(result).toMatchObject({ ok: true, totalSaved: 1, totalTimelineItems: 1 });
  expect(batches).toHaveLength(1);
  expect(batches[0].records).toHaveLength(1);
  expect(batches[0].records[0]).toMatchObject({
   kind: 'tweet',
   tweet_id: '777',
   content_state: 'complete',
   raw_text: 'A complete standalone post, fully visible on the timeline.',
   detail_checked_at: expect.any(String),
  });
 });

 it('still dispatches EXTRACT_X_DETAIL for truncated, thread, article and quoted-post tweets', async () => {
  const header = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>';
  const card = (id: string, marker: string) => `<article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/${id}"><time datetime="2026-11-22T10:00:00.000Z"></time></a><div data-testid="tweetText">Post ${id}</div>${marker}</article>`;
  document.body.innerHTML = header
   + card('801', '<button type="button">Show more</button>')
   + card('802', '<a href="/author/status/802"><span>Show this thread</span></a>')
   + card('803', '<a href="/i/article/999">Read article</a>')
   + card('804', '<div role="link"><div data-testid="User-Name">Quote @q</div><div data-testid="tweetText">Quoted prose</div></div>');
  const send = okCapture();
  vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
  const result = await new XContentCoordinator().executeTimelineScrape(document, { runId: 'detail-cases', maxPostsPerRun: 4 });
  expect(send.mock.calls.filter(([m]: any) => m.type === 'EXTRACT_X_DETAIL').map(([m]: any) => m.payload.tweet_id)).toEqual(['801', '802', '803', '804']);
  expect(result).toMatchObject({ ok: true, totalSaved: 4, totalTimelineItems: 4 });
 });
});

// Durable finalization (7th silent-stall attempt): the result must be written
// to storage BEFORE sendResponse, because an MV3 restart can destroy the reply
// channel and the collectXRun invocation together.
describe('durable final result survives a worker restart', () => {
  const originalUrl = window.location.href;
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
    window.history.replaceState({}, '', originalUrl);
  });

  it('records the finished scrape before replying, and skips cancellations owned by CANCEL_RUN', async () => {
    const page = window as any;
    const priorCoordinator = page.__tweetIntelligenceX;
    const priorListener = page.__tweetIntelligenceXMessageListener;
    const priorGeneration = page.__tweetIntelligenceXVersion;
    const priorChrome = (globalThis as any).chrome;
    const stored: any = {};
    const storage = {
      get: vi.fn(async (keys: any) => Object.fromEntries(keys.map((key: string) => [key, stored[key]]))),
      set: vi.fn(async (values: any) => Object.assign(stored, values)),
    };
    const finalResult = { ok: true, totalSaved: 4, totalFailed: 0, totalQueued: 0, totalTimelineItems: 6 };
    const coordinator = {
      executeTimelineScrape: vi.fn()
        .mockResolvedValueOnce(finalResult)
        .mockResolvedValueOnce({ ...finalResult, cancelled: true, error: 'X collection stopped by user.' }),
      clearRun: vi.fn(),
      stopRun: vi.fn(),
    };
    const listeners: Array<(message: any, sender: any, sendResponse: (r: any) => void) => void> = [];
    const onMessage = { addListener: vi.fn((l) => listeners.push(l)), removeListener: vi.fn() };
    Object.defineProperty(page, '__tweetIntelligenceX', { configurable: true, writable: true, value: coordinator });
    Object.defineProperty(page, '__tweetIntelligenceXMessageListener', { configurable: true, writable: true, value: vi.fn() });
    Object.defineProperty(page, '__tweetIntelligenceXVersion', { configurable: true, writable: true, value: CONTENT_SCRIPT_GENERATION });
    vi.stubGlobal('chrome', { runtime: { id: 'test-extension-id', onMessage }, storage: { local: storage } });

    try {
      initializeContentScript();
      const reply = vi.fn();
      listeners[0]({ type: 'START_X_COLLECTION', payload: { run_id: 'durable-finish' } }, { id: 'test-extension-id' }, reply);
      await vi.waitFor(() => expect(reply).toHaveBeenCalledWith(finalResult));
      // The storage write is issued before the reply callback is invoked.
      expect(storage.set.mock.invocationCallOrder[0]).toBeLessThan(reply.mock.invocationCallOrder[0]);
      expect(stored[X_PENDING_FINAL_RESULTS_KEY]).toEqual([expect.objectContaining({
        run_id: 'durable-finish',
        result: expect.objectContaining({ ok: true, totalSaved: 4, totalTimelineItems: 6 }),
      })]);

      const cancelReply = vi.fn();
      listeners[0]({ type: 'START_X_COLLECTION', payload: { run_id: 'cancelled-run' } }, { id: 'test-extension-id' }, cancelReply);
      await vi.waitFor(() => expect(cancelReply).toHaveBeenCalled());
      expect(stored[X_PENDING_FINAL_RESULTS_KEY]).toHaveLength(1); // cancellation not persisted
      expect(stored[X_PENDING_FINAL_RESULTS_KEY][0].run_id).toBe('durable-finish');
    } finally {
      if (priorCoordinator === undefined) delete page.__tweetIntelligenceX;
      else page.__tweetIntelligenceX = priorCoordinator;
      if (priorListener === undefined) delete page.__tweetIntelligenceXMessageListener;
      else page.__tweetIntelligenceXMessageListener = priorListener;
      if (priorGeneration === undefined) delete page.__tweetIntelligenceXVersion;
      else page.__tweetIntelligenceXVersion = priorGeneration;
      vi.unstubAllGlobals();
      if (priorChrome !== undefined) vi.stubGlobal('chrome', priorChrome);
    }
  });
});

/**
 * §18 X source-selection + §18.6 truthfulness regression suite (was D-097/D-103).
 *
 * ADVERSARIAL SELF-REVIEW (counsel substitute — quota unavailable):
 * - Infinite scroll: the fixed 24-check ceiling is gone in build mode; skipping
 *   is bounded only by maxScrolls (~3224 in build mode) and the 30-min online
 *   budget. The loop-end guard converts a zero-new bound into a classified
 *   failure, so it cannot spin forever nor end as a clean success.
 * - Budget burn: a re-anchored build run re-traverses a growing captured prefix
 *   (cheap skips, no batch), but each pass is bounded and re-saves nothing — the
 *   cost is scroll time only, and uncaptured posts are reached well before the
 *   bound (§14: ~5-8% captured at feed depth).
 * - False success: BOTH skip classes keep sourceEndObserved=false; the guard
 *   uses the saved-count DELTA, so a resumed run with savedCount>0 and zero new
 *   still fails loudly. Genuine exhaustion with a real save still ends cleanly
 *   (test b).
 * - Truthfulness (§18.6): captured membership uses knownCheckpointSet ONLY;
 *   seen-but-uncaptured gets its own classified message and is never labelled
 *   "already-captured backlog" (test e).
 * - Double-save of captured IDs: cheap-skip (D-072a) still filters known IDs
 *   before any extraction/batch; re-anchor changes only the scroll offset, not
 *   the identity set — verified in test d (only the uncaptured ID reaches X_BATCH).
 * - Liveness (076662d) / retry (D-106): X_CHECKPOINT_UPDATE heartbeats,
 *   writeSkipLiveStage and all reload-recovery paths are untouched; their suites
 *   (c, D-106 a/b/c) are kept green. The 1734/1806 seen-adds are deliberately
 *   NOT deferred (§18.6).
 * - Idempotency: region classification is reset on any new card and only read
 *   by the zero-new guard; overwrite-by-key stage writes stay safe to repeat.
 * Confidence 8.5/10 — remaining uncertainty is live-only (feed ranking may not
 * always expose uncaptured posts early enough), not a code-path defect.
 */
describe('D-097: no false source-end inside captured backlog', () => {
  afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });
  const header = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>';
  const card = (id: string) => `<article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/${id}"></a><div data-testid="tweetText">Post ${id}</div></article>`;
  const setup = (extra: any = {}) => {
    const send = vi.fn((m: any, cb: any) => m.type === 'X_NETWORK_STATE' ? Promise.resolve({ ok: true })
      : cb(m.type === 'X_CAPTURE_ERROR' ? { ok: true } : { ok: true, data: { saved: m.payload?.records?.length || 1 } }));
    vi.stubGlobal('chrome', { runtime: { sendMessage: send }, ...extra });
    return send;
  };
  const settleAtBottom = () => {
    vi.spyOn(window, 'scrollY', 'get').mockReturnValue(1000);
    vi.spyOn(window, 'innerHeight', 'get').mockReturnValue(800);
    vi.spyOn(document.documentElement, 'scrollHeight', 'get').mockReturnValue(1800);
    vi.spyOn(window, 'scrollBy').mockImplementation(() => {});
  };

  it('(a) build-mode re-anchor + effort bound: captured-only settled bottom fails loudly at the bound, not at 24 checks', async () => {
    vi.useFakeTimers();
    settleAtBottom();
    document.body.innerHTML = header + card('101');
    const scrollTo = vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    const send = setup();
    const pending = new XContentCoordinator().executeTimelineScrape(document, {
      runId: 'd097-backlog', buildMode: true, knownCheckpointIds: ['101'], maxPostsPerRun: 3,
      resume: { seenTweetIds: [], afterTweetId: '101', capturedCount: 2, savedCount: 0, scrollY: 30000 },
    });
    await vi.advanceTimersByTimeAsync(240000);
    const result = await pending;
    // §18: build mode ignores the stale scroll offset (data-cursor semantics).
    expect(scrollTo).not.toHaveBeenCalledWith(expect.objectContaining({ top: 30000 }));
    expect(result.hitOverlap).toBe(true);
    expect(result.ok).toBe(false);
    expect(result.totalSaved).toBe(0);
    // Failure happens at the effort bound with the captured-backlog classification.
    expect(result.error).toMatch(/already-captured backlog/);
    expect(result.error).toMatch(/effort bound/);
    const errors = send.mock.calls.filter(([m]) => m.type === 'X_CAPTURE_ERROR');
    expect(errors.some(([m]) => m.payload?.code === 'X_CAPTURE_WEIRD_ISSUE')).toBe(true);
    // No detail/batch was sent: every visible card was a cheap skip.
    expect(send.mock.calls.filter(([m]) => m.type === 'X_BATCH').length).toBe(0);
  });

  it('(b) genuine exhaustion with no overlap and a real save still ends cleanly', async () => {
    vi.useFakeTimers();
    settleAtBottom();
    document.body.innerHTML = header + card('101');
    setup();
    const pending = new XContentCoordinator().executeTimelineScrape(document, {
      runId: 'd097-genuine-end', buildMode: true, maxPostsPerRun: 3,
    });
    await vi.advanceTimersByTimeAsync(30000);
    const result = await pending;
    expect(result).toMatchObject({ ok: true, totalSaved: 1, hitOverlap: false });
    expect(result.error).toBeUndefined();
  });

  it('(c) skip-scroll emits an x_live_activity stage update with seen/skipped counts', async () => {
    vi.useFakeTimers();
    // Stay above bottom and stop on the resume cap so the run ends in one pass.
    vi.spyOn(window, 'scrollY', 'get').mockReturnValue(500);
    vi.spyOn(window, 'innerHeight', 'get').mockReturnValue(800);
    vi.spyOn(document.documentElement, 'scrollHeight', 'get').mockReturnValue(5000);
    vi.spyOn(window, 'scrollBy').mockImplementation(() => {});
    document.body.innerHTML = header + card('101');
    const storageSet = vi.fn(async () => {});
    setup({ storage: { local: { set: storageSet } } });
    const pending = new XContentCoordinator().executeTimelineScrape(document, {
      runId: 'd097-liveness', buildMode: true, knownCheckpointIds: ['101'], maxPostsPerRun: 3,
      resume: { seenTweetIds: [], afterTweetId: '101', capturedCount: 3, savedCount: 0 },
    });
    await vi.advanceTimersByTimeAsync(30000);
    await pending;
    expect(storageSet).toHaveBeenCalledWith(expect.objectContaining({
      x_live_activity: expect.objectContaining({
        run_id: 'd097-liveness',
        stage: 'Skipping already-captured posts',
        seen_count: expect.any(Number),
        skipped_count: expect.any(Number),
      }),
    }));
  });

  it('(d) re-anchor reaches an uncaptured post: captured prefix is cheap-skipped, the new post is SAVED', async () => {
    vi.useFakeTimers();
    settleAtBottom();
    // 900/901 are in the captured set; 902 is genuinely uncaptured.
    document.body.innerHTML = header + card('900') + card('901') + card('902');
    const scrollTo = vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    const send = setup();
    const pending = new XContentCoordinator().executeTimelineScrape(document, {
      runId: 'x-reanchor-save', buildMode: true, knownCheckpointIds: ['900', '901'], maxPostsPerRun: 3,
      resume: { seenTweetIds: [], afterTweetId: '900', capturedCount: 2, savedCount: 0, scrollY: 30000 },
    });
    await vi.advanceTimersByTimeAsync(30000);
    const result = await pending;
    expect(scrollTo).not.toHaveBeenCalledWith(expect.objectContaining({ top: 30000 }));
    expect(result).toMatchObject({ ok: true, hitOverlap: true, totalSaved: 1 });
    // Only the uncaptured 902 reaches a batch; the captured prefix is cheap-skipped.
    const batchIds = send.mock.calls.filter(([m]) => m.type === 'X_BATCH')
      .flatMap(([m]) => m.payload.records.map((r: any) => r.tweet_id));
    expect(batchIds).toEqual(['902']);
    expect(send.mock.calls.filter(([m]) => m.type === 'EXTRACT_X_DETAIL').length).toBe(0);
  });

  it('(e) seen-but-uncaptured + zero commits fails with a DISTINCT classified message, never "captured backlog"', async () => {
    vi.useFakeTimers();
    settleAtBottom();
    document.body.innerHTML = header + card('501'); // seen, but NOT in the captured set
    const send = setup();
    const pending = new XContentCoordinator().executeTimelineScrape(document, {
      runId: 'x-seen-uncaptured', buildMode: true, knownCheckpointIds: [], maxPostsPerRun: 3,
      resume: { seenTweetIds: ['501'], afterTweetId: '501', capturedCount: 0, savedCount: 0 },
    });
    await vi.advanceTimersByTimeAsync(240000);
    const result = await pending;
    expect(result.ok).toBe(false);
    expect(result.error).toBeDefined();
    expect(result.error).not.toMatch(/already-captured backlog/i);
    expect(result.error).toMatch(/seen-but-uncaptured/);
    const errors = send.mock.calls.filter(([m]) => m.type === 'X_CAPTURE_ERROR');
    expect(errors.some(([m]) => m.payload?.code === 'X_CAPTURE_WEIRD_ISSUE')).toBe(true);
  });

  it('(f) resumed run with savedCount>0 and zero new commits still FAILS loudly at the bound (delta guard)', async () => {
    vi.useFakeTimers();
    settleAtBottom();
    document.body.innerHTML = header + card('601');
    const send = setup();
    const pending = new XContentCoordinator().executeTimelineScrape(document, {
      runId: 'x-delta-zero', buildMode: true, knownCheckpointIds: ['601'], maxPostsPerRun: 3,
      resume: { seenTweetIds: [], afterTweetId: '601', capturedCount: 2, savedCount: 7 },
    });
    await vi.advanceTimersByTimeAsync(240000);
    const result = await pending;
    expect(result.ok).toBe(false);
    expect(result.totalSaved).toBe(7); // resume seed preserved, not overwritten
    expect(result.error).toMatch(/already-captured backlog/);
    expect(send.mock.calls.some(([m]) => m.type === 'X_CAPTURE_ERROR')).toBe(true);
  });

  it('(g) non-build mode still seeks the resume scroll offset (unchanged)', async () => {
    vi.useFakeTimers();
    settleAtBottom();
    document.body.innerHTML = header + card('701');
    setup();
    const scrollTo = vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    const pending = new XContentCoordinator().executeTimelineScrape(document, {
      runId: 'nonbuild-scroll', knownCheckpointIds: ['701'], maxPostsPerRun: 3,
      resume: { seenTweetIds: [], afterTweetId: '701', capturedCount: 2, savedCount: 0, scrollY: 12345 },
    });
    await vi.advanceTimersByTimeAsync(30000);
    await pending;
    expect(scrollTo).toHaveBeenCalledWith(expect.objectContaining({ top: 12345 }));
  });
});

/**
 * D-106: bounded retry recovery for X's own "Something went wrong / Retry" page.
 *
 * ADVERSARIAL SELF-REVIEW (counsel substitute): confidence 8.5/10.
 * - Infinite loop: the per-run counter increments once per Retry click and hard
 *   caps at 3; recovery lives in the loop, never in preflight. Fail-closed after
 *   cap. Residual: a doc that oscillates error/healthy on every scroll can spend
 *   all 3 attempts across separate episodes, then classify - intended bound.
 * - Stale doc: control.isConnected is checked before click, doc.isConnected is
 *   checked each poll, and a replaced document is rebound via defaultView.
 *   Residual: a full browser reload destroys the content script entirely; that
 *   case falls to the worker watchdog/resume, not this in-page recovery.
 * - Budget burn: online clock is paused (setXCollectionPaused) across the whole
 *   remount wait; wall-clock Date.now() drives the bound. Asserted via the
 *   data-ti-paused attribute at click time in tests (a)/(b). Residual: the
 *   post-remount preflight uses online time, so a slow mount can still spend
 *   some budget - bounded by ACCOUNT_MOUNT_TIMEOUT_MS and only 3 attempts.
 * - False success: exhausted retries set firstBatchError + totalFailed and send
 *   X_CAPTURE_ERROR code X_SOURCE_UNAVAILABLE; ok can never be true. The
 *   deb3aed backlog ceiling and 076662d heartbeats are untouched; heartbeats are
 *   emitted during recovery so the 90s watchdog cannot misfire.
 */
describe('D-106: bounded reload-error recovery', () => {
  afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

  const header = '<button data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</button><h2 role="heading">Posts</h2>';
  const card = (id: string) => `<article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/${id}"></a><div data-testid="tweetText">Post ${id}</div></article>`;
  const errorPage = '<div data-testid="primaryColumn"><div>Something went wrong</div><button>Retry</button></div>';

  const setupSend = () => {
    const send = vi.fn((m: any, cb?: any) => {
      if (m.type === 'X_NETWORK_STATE') return Promise.resolve({ ok: true });
      const result = m.type === 'EXTRACT_X_DETAIL'
        ? { ok: true, data: { record: { kind: 'tweet', tweet_id: m.payload.tweet_id, content_state: 'complete', clean_text: 'Canonical' } } }
        : { ok: true, data: { saved: 1 } };
      if (typeof cb === 'function') cb(result);
      return Promise.resolve(result);
    });
    vi.stubGlobal('chrome', { runtime: { sendMessage: send } });
    return send;
  };

  it('(a) reload page with a Retry control: clicked, document remounts, collection continues within 3 attempts', async () => {
    vi.useFakeTimers();
    document.body.innerHTML = header + card('101');
    let retryClicks = 0;
    let pausedAtClick: string | null = null;
    vi.spyOn(window, 'scrollBy').mockImplementation(() => {
      document.body.innerHTML = errorPage;
      expect(pageReloadError(document)).toBe('X page did not mount; X reports a reload error.');
      const control = findXReloadRetryControl(document);
      expect(control).toBeTruthy();
      control!.addEventListener('click', () => {
        retryClicks++;
        pausedAtClick = document.documentElement.getAttribute('data-ti-paused');
        // Simulate X remounting its rendered timeline in the same document.
        document.body.innerHTML = header + card('102');
      });
    });
    const send = setupSend();
    const pending = new XContentCoordinator().executeTimelineScrape(document, { runId: 'retry-ok', maxPostsPerRun: 2 });
    await vi.advanceTimersByTimeAsync(120_000);
    const result = await pending;

    expect(retryClicks).toBe(1);
    expect(pausedAtClick).toBe('true'); // online-time budget frozen during the retry wait
    expect(document.documentElement.getAttribute('data-ti-paused')).toBe('false');
    expect(result).toMatchObject({ ok: true, totalSaved: 2, totalTimelineItems: 2 });
    const batchIds = send.mock.calls.filter(([m]: any[]) => m.type === 'X_BATCH')
      .flatMap(([m]: any[]) => m.payload.records.map((r: any) => r.tweet_id));
    expect(batchIds).toEqual(['101', '102']);
    expect(send.mock.calls.some(([m]: any[]) => m.type === 'X_CAPTURE_ERROR')).toBe(false);
  });

  it('(b) 3 identical reload errors: classified X_SOURCE_UNAVAILABLE failure with web-research action, never clean success', async () => {
    vi.useFakeTimers();
    document.body.innerHTML = header + card('101');
    let retryClicks = 0;
    let pausedAtClick: string | null = null;
    vi.spyOn(window, 'scrollBy').mockImplementation(() => {
      document.body.innerHTML = errorPage;
      findXReloadRetryControl(document)!.addEventListener('click', () => {
        retryClicks++;
        pausedAtClick = document.documentElement.getAttribute('data-ti-paused');
        // Retry fails: X keeps showing the identical error page.
      });
    });
    const send = setupSend();
    const pending = new XContentCoordinator().executeTimelineScrape(document, { runId: 'retry-exhaust', maxPostsPerRun: 2 });
    await vi.advanceTimersByTimeAsync(40_000);
    const result = await pending;

    expect(retryClicks).toBe(X_RELOAD_RECOVERY_MAX_ATTEMPTS);
    expect(pausedAtClick).toBe('true');
    expect(document.documentElement.getAttribute('data-ti-paused')).toBe('false');
    expect(result.ok).toBe(false);
    expect(result.totalFailed).toBeGreaterThan(0);
    expect(result.error).toContain('X reports a reload error');
    expect(result.error).toContain('web-research');
    expect(result.error).not.toContain('NOT_LOGGED_IN');
    const errors = send.mock.calls.filter(([m]: any[]) => m.type === 'X_CAPTURE_ERROR');
    expect(errors.length).toBeGreaterThan(0);
    expect(errors[errors.length - 1][0].payload.code).toBe('X_SOURCE_UNAVAILABLE');
    expect(errors[errors.length - 1][0].payload.message).toContain(X_SOURCE_UNAVAILABLE_ACTION);
  });

  it('(c) retry resumes the same run from the captured set: no item-zero, no double count', async () => {
    vi.useFakeTimers();
    document.body.innerHTML = header + card('101'); // already captured
    let retryClicks = 0;
    vi.spyOn(window, 'scrollBy').mockImplementation(() => {
      document.body.innerHTML = errorPage;
      findXReloadRetryControl(document)!.addEventListener('click', () => {
        retryClicks++;
        document.body.innerHTML = header + card('101') + card('102');
      });
    });
    const send = setupSend();
    const pending = new XContentCoordinator().executeTimelineScrape(document, {
      runId: 'retry-resume', maxPostsPerRun: 2, knownCheckpointIds: ['101'],
      resume: { seenTweetIds: ['101'], afterTweetId: '101', capturedCount: 1, savedCount: 1 },
    });
    await vi.advanceTimersByTimeAsync(120_000);
    const result = await pending;

    expect(retryClicks).toBe(1);
    // 101 is already in the captured set: never re-opened, never double-counted.
    const batchIds = send.mock.calls.filter(([m]: any[]) => m.type === 'X_BATCH')
      .flatMap(([m]: any[]) => m.payload.records.map((r: any) => r.tweet_id));
    expect(batchIds).toEqual(['102']);
    expect(result).toMatchObject({ ok: true, totalSaved: 2, totalTimelineItems: 2 });
  });
});

describe('X Tailwind/SSR DOM compatibility', () => {
  const originalUrl = window.location.href;
  afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); window.history.replaceState({}, '', originalUrl); });

  it('ignores sr-only Timeline heading on /notifications, clicks New post span, and extracts role=article post', async () => {
    vi.useFakeTimers();
    window.history.replaceState({}, '', '/notifications');
    document.body.innerHTML = `
      <nav><a href="/OverTimeBharat" aria-label="Profile">Profile</a></nav>
      <main>
        <h1>Notifications</h1>
        <h2 class="sr-only">Timeline</h2>
        <div role="link" tabindex="0">
          <article>
            <a href="/cbwritescopy">Avatar</a>
            <span>New post notifications for Christian and 6 others</span>
          </article>
        </div>
      </main>`;
    const batches: any[] = [];
    vi.stubGlobal('chrome', {
      runtime: {
        sendMessage: (message: any, cb: any) => {
          if (message.type === 'X_NETWORK_STATE') return Promise.resolve({ ok: true });
          if (message.type === 'EXTRACT_X_DETAIL') {
            return cb({
              ok: true,
              data: {
                record: {
                  kind: 'tweet',
                  tweet_id: message.payload.tweet_id,
                  url: message.payload.url,
                  author_handle: '@TaylorAHaren',
                  author_name: 'Taylor Haren',
                  clean_text: 'Outer post prose only',
                  content_state: 'complete',
                },
              },
            });
          }
          if (message.type === 'X_BATCH') { batches.push(message.payload); return cb({ ok: true, data: { saved: 1 } }); }
          return cb({ ok: true, data: {} });
        },
      },
    });
    const span = Array.from(document.querySelectorAll('span')).find(s => s.textContent?.includes('New post notifications'))!;
    expect(findNewPostNotificationLink(document)).toBe(span);
    span.addEventListener('click', () => {
      window.history.replaceState({}, '', '/notifications/device_follow');
      document.body.innerHTML = `
        <nav><a href="/OverTimeBharat" aria-label="Profile">Profile</a></nav>
        <main>
          <h2>Posts</h2>
          <ul><li>
            <div role="article" aria-labelledby="c1-author c1-text" data-href="/TaylorAHaren/status/2131942969251082694">
              <a aria-hidden="true" href="/TaylorAHaren/status/2131942969251082694"></a>
              <article role="none">
                <div id="c1-author"><a href="/TaylorAHaren">Taylor Haren</a><span>@TaylorAHaren</span></div>
                <a id="c1-time" href="/TaylorAHaren/status/2131942969251082694">5h</a><script>window.__xClientTextFormatters?.run("c1-time","formatRelativePastTimestamp",{"timestamp":1797129788000});</script>
                <span id="c1-text">Outer post prose only</span>
                <div id="c1-attachments">
                  <div data-slot="embedded-tweet-frame" role="link" data-href="/gtm_engineer/status/2131530215335604328">
                    <a href="/gtm_engineer/status/2131530215335604328"></a>
                    <article>
                      <div id="q1-author"><a href="/gtm_engineer">Alex Lindahl</a><span>@gtm_engineer</span></div>
                      <span id="q1-text">Quoted post prose</span>
                      <button type="button">Show more</button>
                    </article>
                  </div>
                </div>
                <div id="c1-counts" role="group">
                  <button data-engagement-action="like" aria-label="2 Likes. Like" type="button">2</button>
                </div>
              </article>
            </div>
          </li></ul>
        </main>`;
    });

    const pending = new XContentCoordinator().executeTimelineScrape(document, {
      runId: 'tailwind-dom', maxPostsPerRun: 1,
    });
    await vi.advanceTimersByTimeAsync(2000);
    await expect(pending).resolves.toMatchObject({ ok: true, totalSaved: 1, totalTimelineItems: 1 });
    expect(window.location.pathname).toBe('/notifications/device_follow');
    const direct = await collectTimelineTweets(document);
    expect(direct.records).toHaveLength(1);
    expect(direct.records[0]).toMatchObject({
      tweet_id: '2131942969251082694',
      author_handle: '@TaylorAHaren',
      clean_text: 'Outer post prose only',
      quote_id: '2131530215335604328',
      timestamp: new Date(1797129788000).toISOString(),
      likes: 2,
      content_state: 'complete',
    });
    expect(batches).toHaveLength(1);
  });
});
