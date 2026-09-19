import json
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 28}, session="default")
    js = """
    (() => ({
        url: window.location.href,
        headings: Array.from(document.querySelectorAll('h2[role="heading"], div[role="heading"]')).map(h => h.innerText),
        tweets: document.querySelectorAll('article[data-testid="tweet"]').length,
        articles: document.querySelectorAll('article').length,
        firstTweetText: document.querySelector('article[data-testid="tweet"]')?.innerText?.slice(0, 150)
    }))()
    """
    res = send_command("eval", {"js": js}, session="default")
    print(json.dumps(res.get("data", {}).get("result"), indent=2))

if __name__ == "__main__":
    main()
