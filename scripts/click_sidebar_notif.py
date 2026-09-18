#!/usr/bin/env python3
import time
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    js = """
    (() => {
        const notifLink = document.querySelector('a[href="/notifications"]');
        if (notifLink) {
            notifLink.click();
            return { clicked: true, href: notifLink.getAttribute('href') };
        }
        return { error: "notifLink not found" };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print("Click notifications result:", res)
    time.sleep(3)
    
    check_js = """
    (() => {
        const articles = document.querySelectorAll('article').length;
        const bodyText = document.body.innerText.slice(0, 300);
        return {
            url: window.location.href,
            articles: articles,
            bodyText: bodyText
        };
    })()
    """
    check = send_command("eval", {"js": check_js}, session="default")
    print("Notifications page state:", check)

if __name__ == "__main__":
    main()
