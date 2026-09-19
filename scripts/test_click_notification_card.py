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
    time.sleep(1)

    js = """
    (() => {
        const notifs = Array.from(document.querySelectorAll('article[data-testid="notification"]'));
        let target = null;
        for (const n of notifs) {
            const t = (n.innerText || '').toLowerCase();
            if (t.includes('new post') || t.includes('notifications for')) {
                target = n;
                break;
            }
        }
        if (!target) return { error: 'No matching notification found', totalNotifs: notifs.length };
        
        const text = target.innerText;
        const clickEvent = new MouseEvent('click', {
            bubbles: true,
            cancelable: true,
            view: window
        });
        target.dispatchEvent(clickEvent);
        if (typeof target.click === 'function') target.click();
        
        return {
            clicked: true,
            text: text.slice(0, 100).replace(/\\n/g, ' '),
            urlImmediately: window.location.href
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print("Click result:", json.dumps(res.get("data", {}).get("result"), indent=2))
    
    time.sleep(3)
    after_js = """
    (() => ({
        url: window.location.href,
        title: document.title,
        heading: Array.from(document.querySelectorAll('h2, [role="heading"]')).map(h => h.innerText),
        articlesCount: document.querySelectorAll('article').length
    }))()
    """
    after_res = send_command("eval", {"js": after_js}, session="default")
    print("After click state:", json.dumps(after_res.get("data", {}).get("result"), indent=2))

if __name__ == "__main__":
    main()
