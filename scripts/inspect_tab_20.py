#!/usr/bin/env python3
import json
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    js = """
    (() => {
        return {
            url: window.location.href,
            title: document.title,
            articles: document.querySelectorAll('article').length,
            articleTestIds: Array.from(document.querySelectorAll('article')).map(a => a.getAttribute('data-testid')),
            cellInnerDivs: document.querySelectorAll('[data-testid="cellInnerDiv"]').length,
            headings: Array.from(document.querySelectorAll('h2, [role="heading"]')).map(h => h.innerText.trim())
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print(json.dumps(res.get("data", {}).get("result"), indent=2))

if __name__ == "__main__":
    main()
