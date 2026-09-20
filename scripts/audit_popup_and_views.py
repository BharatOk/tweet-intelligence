import time
import json
from pathlib import Path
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

def switch_and_eval(tab_idx: int, js: str):
    send_command("tab", {"tab_command": "switch", "tab": tab_idx}, session="default")
    time.sleep(0.5)
    res = send_command("eval", {"js": js}, session="default")
    return res.get("data", {}).get("result")

def test_popup():
    print("=== Testing Extension Popup (TC-POPUP-01, TC-POPUP-02) ===")
    popup_url = "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/popup.html"
    send_command("tab", {"tab_command": "new", "url": popup_url}, session="default")
    time.sleep(2)
    tabs = get_tabs()
    popup_tab = next(idx for idx, url in tabs if "popup.html" in url)
    print(f"Popup Tab index: {popup_tab}")

    # Give React component time to mount and query background/core
    time.sleep(2)

    inspect_js = """(() => {
        const bodyText = document.body.innerText;
        const allButtons = Array.from(document.querySelectorAll('button')).map(b => b.innerText.trim());
        const itemsCapturedMatch = bodyText.match(/Items captured:\s*([^\n]+)/i);
        const lastCompleteMatch = bodyText.match(/Last complete:\s*([^\n]+)/i);
        const nextDueMatch = bodyText.match(/Next due:\s*([^\n]+)/i);
        const newSavedMatch = bodyText.match(/([\\d,]+)\\s*\\n\\s*New saved/i);
        
        return {
            title: document.title,
            bodyText: bodyText,
            itemsCaptured: itemsCapturedMatch ? itemsCapturedMatch[1].trim() : null,
            lastComplete: lastCompleteMatch ? lastCompleteMatch[1].trim() : null,
            nextDue: nextDueMatch ? nextDueMatch[1].trim() : null,
            newSaved: newSavedMatch ? newSavedMatch[1].trim() : null,
            buttons: allButtons,
            hasChannelsTab: allButtons.some(b => b.toLowerCase().includes('channels')) || bodyText.toLowerCase().includes('channels')
        };
    })()"""

    data = switch_and_eval(popup_tab, inspect_js)
    print("Popup Overview State:", json.dumps(data, indent=2))

    # Click Channels tab if present
    print("\n--- Clicking Channels tab in popup ---")
    click_channels_js = """(() => {
        const buttons = Array.from(document.querySelectorAll('button'));
        const chanBtn = buttons.find(b => b.innerText.toLowerCase().includes('channels'));
        if (chanBtn) {
            chanBtn.click();
            return { clicked: true, text: chanBtn.innerText };
        }
        return { clicked: false, buttons: buttons.map(b => b.innerText) };
    })()"""
    chan_click_res = switch_and_eval(popup_tab, click_channels_js)
    print("Channels Tab Click:", json.dumps(chan_click_res, indent=2))
    time.sleep(1.5)

    inspect_channels_js = """(() => {
        return {
            bodyText: document.body.innerText,
            channelsListed: Array.from(document.querySelectorAll('li, tr, .channel-item, [class*=\"channel\"]')).map(el => el.innerText.trim()).filter(Boolean)
        };
    })()"""
    chan_state = switch_and_eval(popup_tab, inspect_channels_js)
    print("Popup Channels State:", json.dumps(chan_state, indent=2))

    return {
        "overview": data,
        "channels_click": chan_click_res,
        "channels_state": chan_state
    }

if __name__ == "__main__":
    test_popup()
