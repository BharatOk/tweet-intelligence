import time
import json
from browser_use.skill_cli.main import send_command

EXTENSION_ID = "abcckjflghfoiodbijgppbkfbojalidk"  # pinned by manifest key; jfif... is the historical id and gives a false "not installed"

def list_tabs():
    res = send_command("tab", {"tab_command": "list"}, session="default")
    raw = res.get("data", {}).get("_raw_text", "")
    tabs = []
    for line in raw.splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and parts[0].isdigit():
            tabs.append((int(parts[0]), parts[1]))
    return tabs

tabs = list_tabs()
# Close existing popup tabs
for idx, url in tabs:
    if EXTENSION_ID in url:
        print(f"Closing stale popup tab {idx}...")
        send_command("tab", {"tab_command": "close", "tab": idx}, session="default")
        time.sleep(0.5)

# Open fresh popup tab
print("Opening fresh popup tab...")
send_command("tab", {"tab_command": "new", "url": f"chrome-extension://{EXTENSION_ID}/popup.html"}, session="default")
time.sleep(2.0)

tabs = list_tabs()
popup_tab = next((idx for idx, url in tabs if EXTENSION_ID in url), None)
print(f"Fresh popup tab at index {popup_tab}")
assert popup_tab is not None, "Failed to open popup tab"

send_command("tab", {"tab_command": "switch", "tab": popup_tab}, session="default")
time.sleep(0.5)

trigger_js = '''
(() => {
    return new Promise((resolve) => {
        if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) {
            resolve({ ok: false, error: 'chrome.runtime.sendMessage missing' });
            return;
        }
        chrome.runtime.sendMessage({ type: 'RUN_NOW', payload: { source: 'all' } }, (resp) => {
            const err = chrome.runtime.lastError ? chrome.runtime.lastError.message : null;
            resolve({ ok: true, response: resp, lastError: err });
        });
    });
})()
'''

res = send_command("eval", {"js": f"(async () => {{ window.__runRes = await ({trigger_js}); }})()"}, session="default")
time.sleep(1.0)
out = send_command("eval", {"js": "JSON.stringify(window.__runRes)"}, session="default")
print("Trigger result:", out.get("data", {}).get("result"))
