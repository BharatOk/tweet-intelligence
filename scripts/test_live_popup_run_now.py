#!/usr/bin/env python3
"""
Test the extension's live "Run Now" trigger from popup.html in Brave Profile 5.
Verifies:
1. Tab 20 is on https://x.com/notifications
2. Popup tab (Tab 26) triggers "Run now" button
3. Visual state shows "Starting run..."
4. Content script executes traversal: clicks new post notification -> loads /i/timeline -> extracts -> batches to Core
5. Core server receives batches and persists authentic tweets into DuckDB
"""

import time
import json
import urllib.request
from browser_use.skill_cli.main import send_command

def main():
    print("==================================================================")
    print("TESTING LIVE EXTENSION AUTOMATION: POPUP 'RUN NOW' TRIGGER")
    print("==================================================================")

    # 1. Ensure Tab 20 is on notifications
    print("\n[Step 1] Ensuring Tab 20 is on https://x.com/notifications...")
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    send_command("eval", {"js": "window.location.href = 'https://x.com/notifications'"}, session="default")
    time.sleep(3)
    
    url_20 = send_command("eval", {"js": "window.location.href"}, session="default").get("data", {}).get("result")
    print(f"Tab 20 URL: {url_20}")

    # 2. Switch to Tab 26 (popup.html)
    print("\n[Step 2] Switching to Tab 26 (Extension Popup)...")
    send_command("tab", {"tab_command": "switch", "tab": 26}, session="default")
    send_command("eval", {"js": "window.location.reload()"}, session="default")
    time.sleep(2)

    popup_url = send_command("eval", {"js": "window.location.href"}, session="default").get("data", {}).get("result")
    print(f"Popup Tab URL: {popup_url}")

    # 3. Check Popup DOM state before clicking
    inspect_popup_js = """
    (() => {
        const btn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.toLowerCase().includes('run now') || b.innerText.toLowerCase().includes('starting'));
        const pills = Array.from(document.querySelectorAll('span, div')).map(e => e.innerText.trim()).filter(t => t.includes('Ready') || t.includes('Running') || t.includes('OverTimeBharat'));
        return {
            buttonFound: !!btn,
            buttonText: btn ? btn.innerText.trim() : null,
            buttonDisabled: btn ? btn.disabled : null,
            statusPills: pills
        };
    })()
    """
    pre_state = send_command("eval", {"js": inspect_popup_js}, session="default").get("data", {}).get("result")
    print("Popup Pre-click State:", json.dumps(pre_state, indent=2))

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

    # 5. Check visual progress feedback immediately after click
    time.sleep(0.5)
    post_state = send_command("eval", {"js": inspect_popup_js}, session="default").get("data", {}).get("result")
    print("Popup Visual Feedback State:", json.dumps(post_state, indent=2))

    # 6. Wait for content script traversal and batch ingestion
    print("\n[Step 4] Monitoring Core Server & DuckDB for Ingested Timeline Batches...")
    for i in range(15):
        time.sleep(2)
        try:
            req = urllib.request.Request("http://127.0.0.1:3010/v1/diagnostics")
            with urllib.request.urlopen(req) as resp:
                diag = json.loads(resp.read().decode("utf-8"))
            tables = diag.get("data", {}).get("duckdb_tables", {})
            active_runs = diag.get("data", {}).get("active_runs", [])
            print(f"  [{i*2}s] DuckDB Tables: {tables} | Active Runs: {len(active_runs)}")
            if tables.get("tweets", 0) > 0:
                print(f"\n[PASS] Extension automation successfully ingested {tables.get('tweets')} tweets into DuckDB!")
                break
        except Exception as e:
            print(f"  [{i*2}s] Polling error: {e}")

    # 7. Verify Tab 20 state after automation
    print("\n[Step 5] Checking Tab 20 Final State...")
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    time.sleep(1)
    final_20_url = send_command("eval", {"js": "window.location.href"}, session="default").get("data", {}).get("result")
    final_20_title = send_command("eval", {"js": "document.title"}, session="default").get("data", {}).get("result")
    print(f"Tab 20 Final URL: {final_20_url}")
    print(f"Tab 20 Final Title: {final_20_title}")

if __name__ == "__main__":
    main()
