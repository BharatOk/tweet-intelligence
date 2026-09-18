#!/usr/bin/env python3
import time
import json
from browser_use.skill_cli.main import send_command

def main():
    print("Switching to Tab 20...")
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    time.sleep(1)
    send_command("eval", {"js": "window.location.reload()"}, session="default")
    time.sleep(5)

    js = """
    (() => {
        const text = document.body ? document.body.innerText.slice(0, 1000) : null;
        const allCells = Array.from(document.querySelectorAll('[data-testid="cellInnerDiv"], article, div[data-testid="notification"]'));
        const matchedCells = [];
        for (const el of allCells) {
            const t = el.innerText || '';
            if (t.toLowerCase().includes('new post') || t.toLowerCase().includes('notification') || t.includes('others')) {
                matchedCells.push({
                    tag: el.tagName,
                    testid: el.getAttribute('data-testid'),
                    text: t.slice(0, 150).replace(/\\n/g, ' '),
                    links: Array.from(el.querySelectorAll('a[href]')).map(a => ({
                        href: a.getAttribute('href'),
                        text: a.innerText.replace(/\\n/g, ' ')
                    }))
                });
            }
        }
        return {
            url: window.location.href,
            title: document.title,
            bodyPreview: text ? text.slice(0, 400).replace(/\\n/g, ' ') : null,
            totalCells: allCells.length,
            matchedCount: matchedCells.length,
            matches: matchedCells.slice(0, 10)
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print("Notification Inspection Result:")
    print(json.dumps(res.get("data", {}).get("result"), indent=2))

if __name__ == "__main__":
    main()
