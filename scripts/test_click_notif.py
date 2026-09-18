#!/usr/bin/env python3
import time
from browser_use.skill_cli.main import send_command

def main():
    js = """
    (() => {
        const notif = document.querySelector('article[data-testid="notification"]');
        if (!notif) return { error: "No notification found" };
        notif.click();
        return { clicked: true, text: notif.innerText.slice(0, 50) };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print("Clicked result:", res)
    time.sleep(3)
    check_url = send_command("eval", {"js": "window.location.href"}, session="default")
    check_title = send_command("eval", {"js": "document.title"}, session="default")
    print("New URL:", check_url)
    print("New Title:", check_title)

if __name__ == "__main__":
    main()
