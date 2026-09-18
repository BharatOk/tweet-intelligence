#!/usr/bin/env python3
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    js = """
    (() => {
        // Check if Mentions works
        const mentionsTab = document.querySelector('a[href="/notifications/mentions"]');
        return {
            mentionsTab: !!mentionsTab,
            errorBanner: document.body.innerText.includes('Something went wrong')
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print("Check error:", res)

if __name__ == "__main__":
    main()
