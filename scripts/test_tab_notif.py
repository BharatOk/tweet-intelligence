import time
import json
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 28}, session="default")
    time.sleep(1)

    js = """
    (() => {
        try {
            const notifs = Array.from(document.querySelectorAll('article[data-testid="notification"]'));
            const tweets = Array.from(document.querySelectorAll('article[data-testid="tweet"]'));
            const headings = Array.from(document.querySelectorAll('h2'));
            return {
                url: window.location.href,
                readyState: document.readyState,
                title: document.title,
                notifCount: notifs.length,
                notifSnippets: notifs.slice(0, 3).map(n => (n.innerText || '').slice(0, 80).replace(/\\n/g, ' ')),
                tweetCount: tweets.length,
                headings: headings.map(h => h.innerText || '')
            };
        } catch (e) {
            return { error: e.message, stack: e.stack };
        }
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
