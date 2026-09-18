#!/usr/bin/env python3
import time
import json
from browser_use.skill_cli.main import send_command

def main():
    print("Switching to Tab 20...")
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    time.sleep(1)

    js = """
    (() => {
        const btns = Array.from(document.querySelectorAll('button, div[role="button"], span')).filter(e => e.innerText && e.innerText.trim() === 'Retry');
        if (btns.length > 0) {
            btns[0].click();
            return { clickedRetry: true, text: btns[0].innerText };
        }
        return { clickedRetry: false };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print("Click retry result:", json.dumps(res, indent=2))
    
    time.sleep(3)
    check_js = """
    (() => ({
        url: window.location.href,
        textSnippet: document.body ? document.body.innerText.slice(0, 500).replace(/\\n/g, ' ') : null
    }))()
    """
    res2 = send_command("eval", {"js": check_js}, session="default")
    print("Post-retry snippet:", json.dumps(res2, indent=2))

if __name__ == "__main__":
    main()
