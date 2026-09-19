import json
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 27}, session="default")
    js = """
    (() => {
        return {
            url: window.location.href,
            title: document.title,
            hasCoordinator: typeof window.__tweetIntelligenceX !== 'undefined',
            chromeRuntime: typeof chrome !== 'undefined' && !!chrome.runtime,
            notifsCount: document.querySelectorAll('article[data-testid="notification"]').length,
            firstNotifText: document.querySelector('article[data-testid="notification"]')?.innerText?.slice(0, 100)?.replace(/\\n/g, ' ')
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print(json.dumps(res.get("data", {}).get("result"), indent=2))

if __name__ == "__main__":
    main()
