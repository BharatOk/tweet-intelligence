#!/usr/bin/env python3
"""
Test sending START_X_COLLECTION directly from popup tab to the active x.com tab
and print the response or error returned by content_x.js!
"""
import time
import json
from browser_use.skill_cli.main import send_command

def eval_js_async(tab_idx: int, js_code: str, timeout_sec: float = 12.0):
    send_command("tab", {"tab_command": "switch", "tab": tab_idx}, session="default")
    time.sleep(0.5)
    send_command("eval", {"js": "delete window.__evalResult;"}, session="default")
    wrapper = f"""
    (async () => {{
        try {{
            window.__evalResult = await ({js_code})();
        }} catch (err) {{
            window.__evalResult = {{ __error: err.message, __stack: err.stack }};
        }}
    }})()
    """
    send_command("eval", {"js": wrapper}, session="default")
    start = time.time()
    while time.time() - start < timeout_sec:
        res = send_command("eval", {"js": "JSON.stringify(window.__evalResult)"}, session="default")
        raw = res.get("data", {}).get("result")
        if raw and raw != "undefined":
            return json.loads(raw)
        time.sleep(0.25)
    raise TimeoutError(f"Timed out waiting for JS result on tab {tab_idx}")

def main():
    # 1. Find popup tab
    res = send_command("tab", {"tab_command": "list"}, session="default")
    lines = res.get("data", {}).get("_raw_text", "").splitlines()
    popup_tab = None
    for l in lines:
        parts = l.strip().split(None, 1)
        if len(parts) == 2 and "popup.html" in parts[1]:
            popup_tab = int(parts[0])
            break

    print(f"Popup tab index: {popup_tab}")
    
    js = """
    async () => {
        const tabs = await chrome.tabs.query({});
        const xTabs = tabs.filter(t => t.url && (t.url.includes('x.com') || t.url.includes('twitter.com')));
        if (xTabs.length === 0) return { error: "No x.com tabs found", allTabs: tabs.map(t => ({ id: t.id, url: t.url })) };

        const results = [];
        for (const xt of xTabs) {
            const resp = await new Promise(resolve => {
                chrome.tabs.sendMessage(xt.id, {
                    type: 'START_X_COLLECTION',
                    payload: { run_id: 'test_run_probe_' + Date.now() }
                }, (response) => {
                    const err = chrome.runtime.lastError ? chrome.runtime.lastError.message : null;
                    resolve({ tabId: xt.id, url: xt.url, response, lastError: err });
                });
            });
            results.push(resp);
        }
        return results;
    }
    """
    out = eval_js_async(popup_tab, js, timeout_sec=15.0)
    print("Direct message results:", json.dumps(out, indent=2))

if __name__ == "__main__":
    main()
