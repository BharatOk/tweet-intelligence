#!/usr/bin/env python3
import json
import time
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    time.sleep(2)
    
    js = """
    (() => {
        const notifs = Array.from(document.querySelectorAll('article, [data-testid="notification"], [data-testid="cellInnerDiv"]'));
        const timelineLinks = Array.from(document.querySelectorAll('a[href*="/i/timeline"], a[href*="/timeline"]')).map(a => ({
            href: a.getAttribute('href'),
            text: a.innerText.trim(),
            selector: a.tagName
        }));
        const statusLinks = Array.from(document.querySelectorAll('a[href*="/status/"]')).map(a => ({
            href: a.getAttribute('href'),
            text: a.innerText.trim().slice(0, 80)
        }));
        
        const textSnippets = notifs.slice(0, 10).map(n => ({
            tag: n.tagName,
            testid: n.getAttribute('data-testid'),
            text: n.innerText.slice(0, 150).replace(/\\n/g, ' ')
        }));

        return {
            url: window.location.href,
            title: document.title,
            timelineLinksCount: timelineLinks.length,
            timelineLinks: timelineLinks,
            statusLinksCount: statusLinks.length,
            statusLinksSample: statusLinks.slice(0, 10),
            snippets: textSnippets
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
