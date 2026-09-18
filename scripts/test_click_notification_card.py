#!/usr/bin/env python3
import time
import json
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 25}, session="default")
    time.sleep(1)

    js = """
    (() => {
        const notif = document.querySelector('article[data-testid="notification"]');
        if (!notif) return { error: "No notification article found" };
        
        // Check if there are clickable elements or click the article
        const text = notif.innerText;
        
        // Dispatch synthetic click with bubbles
        const clickEvent = new MouseEvent('click', {
            bubbles: true,
            cancelable: true,
            view: window
        });
        notif.dispatchEvent(clickEvent);
        
        return {
            clicked: true,
            text: text.slice(0, 100),
            urlImmediately: window.location.href
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print("Click result:", json.dumps(res.get("data", {}).get("result"), indent=2))
    
    time.sleep(4)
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
