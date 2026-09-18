#!/usr/bin/env python3
import time
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    send_command("eval", {"js": "window.history.forward()"}, session="default")
    time.sleep(3)
    check = send_command("eval", {"js": "({ url: window.location.href, title: document.title, articles: document.querySelectorAll('article').length })"}, session="default")
    print("Forward result:", check)

if __name__ == "__main__":
    main()
