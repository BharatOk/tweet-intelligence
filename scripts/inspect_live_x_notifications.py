#!/usr/bin/env python3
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
        print("No X tab found!")
        return

    print(f"Found X tab at index {x_tab}. Switching and inspecting...")
    send_command("tab", {"tab_command": "switch", "tab": x_tab}, session="default")
    time.sleep(2)

    js = """
    (() => {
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

        const firstCell = allCells[0];
        return {
            url: window.location.href,
            title: document.title,
            bodyPreview: document.body ? document.body.innerText.slice(0, 400).replace(/\\n/g, ' ') : null,
            totalCells: allCells.length,
            firstCellText: firstCell ? firstCell.innerText.slice(0, 200).replace(/\\n/g, ' ') : null,
            firstCellLinks: firstCell ? Array.from(firstCell.querySelectorAll('a[href]')).map(a => ({ href: a.getAttribute('href'), text: a.innerText })) : [],
            matchedCount: matchedCells.length,
            matches: matchedCells.slice(0, 10)
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print(json.dumps(res.get("data", {}).get("result"), indent=2))

if __name__ == "__main__":
    main()
