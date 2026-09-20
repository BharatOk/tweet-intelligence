import time
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

def main():
    print("=== TC-POPUP-01 & TC-POPUP-02 AUDIT ===")
    # Switch to tab 28 (which is popup.html)
    send_command("tab", {"tab_command": "switch", "tab": 28}, session="default")
    time.sleep(1)

    # Inspect the overview tab of popup
    overview_js = """(() => {
        const bodyText = document.body.innerText;
        return {
            url: window.location.href,
            title: document.title,
            bodyText: bodyText,
            buttons: Array.from(document.querySelectorAll("button")).map(b => b.innerText.trim() || b.getAttribute("aria-label")),
            tabs: Array.from(document.querySelectorAll("[role='tab']")).map(t => ({
                text: t.innerText.trim(),
                selected: t.getAttribute("aria-selected")
            }))
        };
    })()"""
    overview_res = send_command("eval", {"js": overview_js}, session="default")
    overview_data = overview_res.get("data", {}).get("result", {})
    print("Popup Body Text:\n" + "-"*40)
    print(overview_data.get("bodyText"))
    print("-" * 40)
    print("Tabs:", overview_data.get("tabs"))
    print("Buttons:", overview_data.get("buttons"))

    # Test Channels tab click in Popup (TC-POPUP-02)
    print("\n--- Clicking Channels tab in popup ---")
    click_tab_js = """(() => {
        const tabs = Array.from(document.querySelectorAll("[role='tab']"));
        const chanTab = tabs.find(t => t.innerText.toLowerCase().includes("channels"));
        if (chanTab) {
            chanTab.click();
            return { clicked: true, text: chanTab.innerText };
        }
        return { clicked: false, availableTabs: tabs.map(t => t.innerText) };
    })()"""
    click_res = send_command("eval", {"js": click_tab_js}, session="default")
    print("Tab Click Result:", click_res.get("data", {}).get("result"))

    time.sleep(1.5)
    channels_js = """(() => {
        const bodyText = document.body.innerText;
        const channelElements = Array.from(document.querySelectorAll("li, tr, .channel-item, [class*='channel']"))
            .map(el => el.innerText.trim())
            .filter(Boolean);
        return {
            bodyText: bodyText,
            channelElements: channelElements.slice(0, 10),
            hasAddBtn: Array.from(document.querySelectorAll("button")).some(b => b.innerText.toLowerCase().includes("add") || b.getAttribute("aria-label") === "Add Channel")
        };
    })()"""
    chan_res = send_command("eval", {"js": channels_js}, session="default")
    chan_data = chan_res.get("data", {}).get("result", {})
    print("\nChannels View Body Text:\n" + "-"*40)
    print(chan_data.get("bodyText"))
    print("-" * 40)
    print("Channel Elements Found:", chan_data.get("channelElements"))
    print("Has Add Button:", chan_data.get("hasAddBtn"))

    # Switch back to Overview tab
    click_overview_js = """(() => {
        const tabs = Array.from(document.querySelectorAll("[role='tab']"));
        const ovTab = tabs.find(t => t.innerText.toLowerCase().includes("overview"));
        if (ovTab) {
            ovTab.click();
            return true;
        }
        return false;
    })()"""
    send_command("eval", {"js": click_overview_js}, session="default")

    results = {
        "overview": overview_data,
        "channels": chan_data
    }
    with open("popup_audit_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("\nWrote popup_audit_results.json")

if __name__ == "__main__":
    main()
