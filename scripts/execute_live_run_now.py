import time
import json
import urllib.request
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

def eval_js_async(tab_idx: int, js_code: str, timeout_sec: float = 8.0):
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

def main():
    print("==================================================================")
    print("TRIGGERING LIVE EXTENSION AUTOMATION RUN NOW")
    print("==================================================================")

    tabs = get_tabs()
    popup_tab = next((idx for idx, url in tabs if "popup.html" in url), None)
    if popup_tab is None:
        print("Opening popup tab...")
        send_command("tab", {"tab_command": "new", "url": "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/popup.html"}, session="default")
        time.sleep(2)
        tabs = get_tabs()
        popup_tab = next(idx for idx, url in tabs if "popup.html" in url)

    print(f"Popup Tab index: {popup_tab}")
    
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
    res = eval_js_async(popup_tab, trigger_js)
    print("RUN_NOW response:", json.dumps(res, indent=2))

    # Monitor DuckDB for batches
    print("\nMonitoring Backend & DuckDB for Ingested Batches...")
    x_tab = next((idx for idx, url in tabs if "x.com" in url), None)
    
    for i in range(30):
        time.sleep(2)
        try:
            req = urllib.request.Request("http://127.0.0.1:3010/v1/diagnostics")
            with urllib.request.urlopen(req) as resp:
                diag = json.loads(resp.read().decode("utf-8"))
            tables = diag.get("data", {}).get("duckdb_tables", {})
            active_runs = diag.get("data", {}).get("active_runs", [])
            tweet_count = tables.get("tweets", 0)
            thread_count = tables.get("threads", 0)
            print(f"  [{(i+1)*2}s] DuckDB: tweets={tweet_count}, threads={thread_count}, tables={tables}")
            
            if tweet_count > 0 or thread_count > 0:
                print(f"\n[SUCCESS] Extension automation successfully ingested {tweet_count} tweets, {thread_count} threads!")
                break
        except Exception as e:
            print(f"  [{(i+1)*2}s] Check error: {e}")

    # Inspect current state of X tab
    if x_tab is not None:
        send_command("tab", {"tab_command": "switch", "tab": x_tab}, session="default")
        time.sleep(1)
        js_x = """
        (() => ({
            url: window.location.href,
            title: document.title,
            headings: Array.from(document.querySelectorAll('h2[role="heading"], div[role="heading"]')).map(h => h.innerText),
            tweetsCount: document.querySelectorAll('article[data-testid="tweet"]').length
        }))()
        """
        x_state = send_command("eval", {"js": js_x}, session="default")
        print("\nFinal X Tab State:", json.dumps(x_state.get("data", {}).get("result"), indent=2))

if __name__ == "__main__":
    main()
