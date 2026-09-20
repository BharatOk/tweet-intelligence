import time
import json
import urllib.request
from datetime import datetime
from browser_use.skill_cli.main import send_command

def get_tabs():
    res = send_command("tab", {"tab_command": "list"}, session="default")
    lines = res.get("data", {}).get("_raw_text", "").splitlines()
    tabs = []
    for l in lines:
        parts = l.strip().split(None, 1)
        if len(parts) == 2 and parts[0].isdigit():
            tabs.append((int(parts[0]), parts[1]))
    return tabs

def eval_js_async(tab_idx: int, js_code: str, timeout_sec: float = 12.0):
    send_command("tab", {"tab_command": "switch", "tab": tab_idx}, session="default")
    time.sleep(0.5)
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

def get_diagnostics():
    try:
        req = urllib.request.Request("http://127.0.0.1:3010/v1/diagnostics")
        with urllib.request.urlopen(req, timeout=3.0) as d_resp:
            diag = json.loads(d_resp.read().decode("utf-8"))
        return diag.get("data", {}).get("duckdb_tables", {})
    except Exception as e:
        return {"error": str(e)}

def main():
    print("==================================================================")
    print(f"[{datetime.now().isoformat()}] LIVE X TIMELINE & BACK-BUTTON AUTOMATION TEST")
    print("==================================================================")

    init_db = get_diagnostics()
    print(f"Initial DuckDB State: {init_db}")

    tabs = get_tabs()
    x_tab = next((idx for idx, url in tabs if "x.com" in url or "twitter.com" in url), None)
    popup_tab = next((idx for idx, url in tabs if url.startswith("chrome-extension://") and "popup.html" in url), None)

    if popup_tab is None:
        print("Opening popup tab with valid chrome-extension:// URI...")
        send_command("tab", {"tab_command": "new", "url": "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/popup.html"}, session="default")
        time.sleep(2)
        tabs = get_tabs()
        popup_tab = next((idx for idx, url in tabs if url.startswith("chrome-extension://") and "popup.html" in url), None)

    print(f"Target X Tab: {x_tab}, Extension Popup Tab: {popup_tab}")
    assert popup_tab is not None, "Extension popup tab could not be found or opened"
    assert x_tab is not None, "X tab could not be found"

    # Ensure X tab is active and on notifications
    send_command("tab", {"tab_command": "switch", "tab": x_tab}, session="default")
    time.sleep(0.5)

    # Trigger RUN_NOW from popup
    trigger_js = """
    async () => {
        return new Promise((resolve) => {
            const btn = document.querySelector('button');
            if (btn && btn.innerText.toLowerCase().includes('run now')) {
                btn.click();
            }
            chrome.runtime.sendMessage({ type: 'RUN_NOW', payload: { source: 'all' } }, (resp) => {
                const lastError = chrome.runtime.lastError ? chrome.runtime.lastError.message : null;
                resolve({ response: resp, lastError: lastError });
            });
        });
    }
    """
    print("\nTriggering RUN_NOW from popup tab...")
    res = eval_js_async(popup_tab, trigger_js)
    print("RUN_NOW response:", json.dumps(res, indent=2))

    # Switch back to X tab to observe traversal
    print("\nSwitching to X tab and monitoring progression...")
    send_command("tab", {"tab_command": "switch", "tab": x_tab}, session="default")

    js_inspect = """
    (() => ({
        url: window.location.href,
        pathname: window.location.pathname,
        headings: Array.from(document.querySelectorAll('h2[role="heading"], div[role="heading"]')).map(h => h.innerText.trim()).filter(Boolean),
        tweetsCount: document.querySelectorAll('article[data-testid="tweet"]').length,
        hasBackButton: !!(document.querySelector('[data-testid="app-bar-back"]') || document.querySelector('button[aria-label="Back"]') || document.querySelector('button[data-testid="TopNavBar-back"]')),
        topTweetText: (() => {
            const first = document.querySelector('article[data-testid="tweet"] [data-testid="tweetText"]');
            return first ? first.innerText.slice(0, 60).replace(/\\n/g, ' ') : null;
        })()
    }))()
    """

    start_time = time.time()
    back_button_observed = False
    timeline_returned = False

    # Monitor for up to 60 seconds
    for i in range(35):
        time.sleep(1.5)
        elapsed = time.time() - start_time
        tab_state = send_command("eval", {"js": js_inspect}, session="default").get("data", {}).get("result", {})
        
        diag_counts = get_diagnostics()
        pathname = tab_state.get('pathname', '')
        has_back = tab_state.get('hasBackButton', False)
        tweets_count = tab_state.get('tweetsCount', 0)
        headings = tab_state.get('headings', [])
        top_text = tab_state.get('topTweetText')

        if "/status/" in pathname and has_back:
            back_button_observed = True
        if back_button_observed and "/i/timeline" in pathname:
            timeline_returned = True

        print(f"[{elapsed:5.1f}s] Path: {pathname:<22} | Tweets: {tweets_count:2d} | HasBack: {str(has_back):<5} | Headings: {headings[:2]} | DB: {diag_counts}")
        if top_text:
            print(f"         Top Tweet: {top_text}...")

    final_db = get_diagnostics()
    print("\n==================================================================")
    print("TEST SUMMARY")
    print(f"Initial DB: {init_db}")
    print(f"Final DB:   {final_db}")
    print(f"Back button observed on /status/: {back_button_observed}")
    print(f"Returned back to /i/timeline:     {timeline_returned}")
    print("==================================================================")

if __name__ == "__main__":
    main()
