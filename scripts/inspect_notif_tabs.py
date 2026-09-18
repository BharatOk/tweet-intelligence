#!/usr/bin/env python3
import json
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    js = """
    (() => {
        const links = Array.from(document.querySelectorAll('a[role="tab"], [role="tablist"] a, nav a')).map(a => ({
            text: a.innerText.trim(),
            href: a.getAttribute('href'),
            selected: a.getAttribute('aria-selected')
        }));
        return {
            url: window.location.href,
            links: links
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print(json.dumps(res.get("data", {}).get("result"), indent=2))

if __name__ == "__main__":
    main()
