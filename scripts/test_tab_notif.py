import time
import json
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 28}, session="default")
    time.sleep(0.5)
    send_command("eval", {"js": "window.location.href = 'https://x.com/notifications'"}, session="default")
    time.sleep(5)

    js = """
    (() => {
        return {
            url: window.location.href,
            title: document.title,
            textPreview: document.body ? document.body.innerText.slice(0, 500).replace(/\\n/g, ' ') : ''
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
