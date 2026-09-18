#!/usr/bin/env python3
import time
import json
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    send_command("eval", {"js": "window.location.href = 'https://x.com/i/timeline'"}, session="default")
    time.sleep(4)
    
    js = """
    (() => {
        const headings = Array.from(document.querySelectorAll('h2, [role="heading"]')).map(h => h.innerText.trim());
        const tweets = Array.from(document.querySelectorAll('article[data-testid="tweet"]')).map(t => {
            const author = t.querySelector('[data-testid="User-Name"]')?.innerText?.replace(/\\n/g, ' ') || '';
            const text = t.querySelector('[data-testid="tweetText"]')?.innerText?.replace(/\\n/g, ' ') || '';
            return { author, text: text.slice(0, 80) };
        });
        return {
            url: window.location.href,
            headings: headings,
            tweetCount: tweets.length,
            tweets: tweets
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print(json.dumps(res.get("data", {}).get("result"), indent=2))

if __name__ == "__main__":
    main()
