#!/usr/bin/env python3
import json
from browser_use.skill_cli.main import send_command

def main():
    js = """
    (() => {
        const notifs = Array.from(document.querySelectorAll('article[data-testid="notification"]'));
        const res = [];
        for (const n of notifs) {
            const links = Array.from(n.querySelectorAll('a[href]')).map(a => ({
                href: a.getAttribute('href'),
                text: a.innerText.trim(),
                aria: a.getAttribute('aria-label')
            }));
            res.push({
                text: n.innerText.slice(0, 100),
                links: links
            });
        }
        return res;
    })()
    """
    out = send_command("eval", {"js": js}, session="default")
    print(json.dumps(out.get("data", {}).get("result"), indent=2))

if __name__ == "__main__":
    main()
