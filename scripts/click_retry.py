#!/usr/bin/env python3
import time
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    js = """
    (() => {
        const btn = Array.from(document.querySelectorAll('button, [role="button"]')).find(b => b.innerText.includes('Retry'));
        if (btn) {
            btn.click();
            return "clicked retry";
        }
        return "no retry button found";
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print("Retry result:", res)
    time.sleep(3)
    check = send_command("eval", {"js": "document.body.innerText.slice(0, 300)"}, session="default")
    print("New text:", check)

if __name__ == "__main__":
    main()
