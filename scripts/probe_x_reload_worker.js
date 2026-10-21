// Temporary worker instrumentation for one real collector capture; no source or receipt fabrication.
(() => {
  if (globalThis.__reloadProbe) throw Error('Reload probe already installed');
  const state = globalThis.__reloadProbe = { forced: false, before: null, after: null, payload: null, receipt: null };
  const send = chrome.tabs.sendMessage;
  const fetchOriginal = globalThis.fetch;
  globalThis.__reloadProbeRestore = () => {
    chrome.tabs.sendMessage = send;
    globalThis.fetch = fetchOriginal;
    delete globalThis.__reloadProbeRestore;
    delete globalThis.__reloadProbe;
  };
  const snapshot = async tabId => (await chrome.scripting.executeScript({
    target: { tabId }, injectImmediately: true,
    func: () => ({ url: location.href, ready: document.readyState,
      posts: [...document.querySelectorAll('article[data-testid="tweet"]')].map(article => ({
        links: [...article.querySelectorAll('a[href*="/status/"]')].map(a => a.getAttribute('href')),
        ownText: [...article.querySelectorAll('[data-testid="tweetText"]')].filter(text => !text.closest('[role="link"]')).map(text => text.innerText).join('\n'),
      })),
    }),
  })).find(frame => frame.frameId === 0);
  chrome.tabs.sendMessage = async function(tabId, message, ...args) {
    if (message?.type === 'EXTRACT_X_DETAIL' && !state.forced) {
      state.before = await snapshot(tabId);
      state.request = structuredClone(message.payload);
      state.forced = true;
      return { ok: false, error: { code: 'X_THREAD_LOADING_STALLED', message: 'Controlled one-time source-loading failure for reload verification.' } };
    }
    if (message?.type === 'EXTRACT_X_DETAIL' && !state.after) {
      state.after = await snapshot(tabId);
      if (!state.after?.documentId || state.after.documentId === state.before?.documentId)
        throw Error('Reload probe detected redispatch to the old document');
    }
    const result = await send.call(this, tabId, message, ...args);
    if (message?.type === 'EXTRACT_X_DETAIL' && result?.ok)
      (state.sources ||= {})[message.payload.tweet_id] = await snapshot(tabId);
    return result;
  };
  const parts = new Map();
  globalThis.fetch = async function(input, init) {
    const url = new URL(typeof input === 'string' ? input : input.url);
    const local = url.origin === 'http://127.0.0.1:3010';
    let delivery = false;
    if (local && url.pathname === '/v1/x/batches') {
      state.payload = JSON.parse(init.body);
      delivery = true;
    } else if (local && url.pathname === '/v1/x/content-chunks') {
      const chunk = JSON.parse(init.body);
      parts.set(chunk.ordinal, Uint8Array.from(atob(chunk.bytes_b64), c => c.charCodeAt(0)));
      if (chunk.final) {
        const bytes = new Uint8Array([...parts.values()].reduce((sum, part) => sum + part.length, 0));
        let offset = 0;
        for (let ordinal = 0; ordinal <= chunk.ordinal; ordinal++) {
          const part = parts.get(ordinal);
          bytes.set(part, offset); offset += part.length;
        }
        state.payload = JSON.parse(new TextDecoder().decode(bytes));
        delivery = true;
      }
    }
    const response = await fetchOriginal.call(this, input, init);
    if (delivery) state.receipt = await response.clone().json();
    return response;
  };
  return true;
})()
