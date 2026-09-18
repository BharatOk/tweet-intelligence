#!/usr/bin/env python3
"""
Test the extension's live "Run Now" trigger from popup.html in Brave Profile 5.
Dynamically handles tab IDs, reloads the notifications tab to ensure fresh content script,
clicks "Run now", and monitors DuckDB for authentic ingested tweets.
"""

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

def main():
    print("==================================================================")
    print("TESTING LIVE EXTENSION AUTOMATION: POPUP 'RUN NOW' TRIGGER")
    print("==================================================================")

    # 1. Locate x.com tab
    tabs = get_tabs()
    x_tab_idx = None
    for idx, url in tabs:
        if "x.com" in url or "twitter.com" in url:
            x_tab_idx = idx
            break

    if x_tab_idx is None:
        print("Creating x.com/notifications tab...")
        send_command("tab", {"tab_command": "new", "url": "https://x.com/notifications"}, session="default")
        time.sleep(3)
        tabs = get_tabs()
        for idx, url in tabs:
            if "x.com" in url:
                x_tab_idx = idx
                break

    print(f"[Step 1] Found X Tab at index {x_tab_idx}. Reloading to attach fresh content script...")
    send_command("tab", {"tab_command": "switch", "tab": x_tab_idx}, session="default")
    send_command("eval", {"js": "window.location.href = 'https://x.com/notifications'"}, session="default")
    time.sleep(4)

    # 2. Locate or Open popup.html tab
    tabs = get_tabs()
    popup_tab_idx = None
    for idx, url in tabs:
        if "popup.html" in url:
            popup_tab_idx = idx
            break

    if popup_tab_idx is None:
        print("[Step 2] Opening popup.html in a new tab...")
        send_command("tab", {"tab_command": "new", "url": "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/popup.html"}, session="default")
        time.sleep(2)
        tabs = get_tabs()
        for idx, url in tabs:
            if "popup.html" in url:
                popup_tab_idx = idx
                break

    print(f"[Step 2] Popup Tab ready at index {popup_tab_idx}. Switching to popup...")
    send_command("tab", {"tab_command": "switch", "tab": popup_tab_idx}, session="default")
    time.sleep(1)

    # 3. Inspect Popup DOM before clicking
    inspect_popup_js = """
    (() => {
        const btn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.toLowerCase().includes('run now') || b.innerText.toLowerCase().includes('starting'));
        return {
            buttonFound: !!btn,
            buttonText: btn ? btn.innerText.trim() : null,
            buttonDisabled: btn ? btn.disabled : null,
            url: window.location.href
        };
    })()
    """
    pre_state = send_command("eval", {"js": inspect_popup_js}, session="default").get("data", {}).get("result")
    print("Popup Pre-click State:", json.dumps(pre_state, indent=2))

    if not pre_state.get("buttonFound"):
        print("ERROR: Run now button not found in popup.html!")
        return

    # 4. Click "Run now" button
    print("\n[Step 3] Clicking 'Run now' button in Popup UI...")
    click_js = """
    (() => {
        const btn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.toLowerCase().includes('run now'));
        if (!btn) return { error: "Run now button not found" };
        btn.click();
        return { clicked: true, textImmediately: btn.innerText.trim(), disabled: btn.disabled };
    })()
    """
    click_res = send_command("eval", {"js": click_js}, session="default").get("data", {}).get("result")
    print("Click Result:", json.dumps(click_res, indent=2))

    time.sleep(0.5)
    post_state = send_command("eval", {"js": inspect_popup_js}, session="default").get("data", {}).get("result")
    print("Popup Post-click State (Visual Feedback):", json.dumps(post_state, indent=2))

    # 5. Monitor Core Server & DuckDB for Ingested Timeline Batches
    print("\n[Step 4] Monitoring Core Server & DuckDB for Ingested Timeline Batches...")
    success = False
    for i in range(20):
        time.sleep(2)
        try:
            req = urllib.request.Request("http://127.0.0.1:3010/v1/diagnostics")
            with urllib.request.urlopen(req) as resp:
                diag = json.loads(resp.read().decode("utf-8"))
            tables = diag.get("data", {}).get("duckdb_tables", {})
            active_runs = diag.get("data", {}).get("active_runs", [])
            tweet_count = tables.get("tweets", 0)
            print(f"  [{(i+1)*2}s] DuckDB Tables: {tables} | Active Runs: {len(active_runs)}")
            if tweet_count > 0:
                print(f"\n[PASS] Extension automation successfully ingested {tweet_count} tweets into DuckDB!")
                success = True
                break
        except Exception as e:
            print(f"  [{(i+1)*2}s] Polling error: {e}")

    # 6. Verify X Tab Final URL
    print("\n[Step 5] Checking X Tab Final URL...")
    send_command("tab", {"tab_command": "switch", "tab": x_tab_idx}, session="default")
    time.sleep(1)
    final_url = send_command("eval", {"js": "window.location.href"}, session="default").get("data", {}).get("result")
    print(f"X Tab Final URL: {final_url}")

if __name__ == "__main__":
    main()
