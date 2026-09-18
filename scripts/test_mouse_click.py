#!/usr/bin/env python3
import time
import json
from browser_use.skill_cli.main import send_command

def main():
    # Switch to popup tab (tab 26)
    send_command("tab", {"tab_command": "switch", "tab": 26}, session="default")
    time.sleep(1)

    js = """
    (() => {
        const btn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.toLowerCase().includes('run now'));
        if (!btn) return { error: "Button not found" };

        // Test dispatching proper mouse events
        btn.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true }));
        btn.dispatchEvent(new MouseEvent('mouseup', { bubbles: true, cancelable: true }));
        btn.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window }));

        return {
            dispatched: true,
            innerText: btn.innerText,
            disabled: btn.disabled
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print("Dispatch result:", res)
    time.sleep(1)

    # Check button text after 1s
    check_js = """
    (() => {
        const btn = document.querySelector('button');
        return {
            innerText: btn ? btn.innerText : null,
            disabled: btn ? btn.disabled : null
        };
    })()
    """
    check_res = send_command("eval", {"js": check_js}, session="default")
    print("Button text after 1s:", check_res)

if __name__ == "__main__":
    main()
