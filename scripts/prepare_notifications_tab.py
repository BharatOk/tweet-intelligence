import time
import json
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
    tabs = get_tabs()
    x_tab = next((idx for idx, url in tabs if "x.com" in url or "twitter.com" in url), None)
    if x_tab is None:
        print("No X tab found")
        return

    print(f"Switching to X tab {x_tab}...")
    send_command("tab", {"tab_command": "switch", "tab": x_tab}, session="default")
    time.sleep(0.5)
    
    print("Navigating to https://x.com/notifications...")
    send_command("eval", {"js": "window.location.href = 'https://x.com/notifications'"}, session="default")
    
    for i in range(12):
        time.sleep(1)
        js = """
        (() => {
            const notifs = document.querySelectorAll('article[data-testid="notification"]');
            return {
                url: window.location.href,
                readyState: document.readyState,
                notifsCount: notifs.length,
                firstNotifText: notifs[0] ? notifs[0].innerText.slice(0, 100).replace(/\\n/g, ' ') : null
            };
        })()
        """
        res = send_command("eval", {"js": js}, session="default")
        data = res.get("data", {}).get("result", {})
        print(f"  [{i+1}s] {data}")
        if data.get("notifsCount", 0) > 0:
            print("Notification card ready!")
            break

if __name__ == "__main__":
    main()
