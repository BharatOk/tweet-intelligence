import time
import json
from browser_use.skill_cli.main import send_command

def main():
    print("Switching to tab 27...")
    send_command("tab", {"tab_command": "switch", "tab": 27}, session="default")
    print("Navigating to https://x.com/notifications...")
    send_command("eval", {"js": "window.location.href = 'https://x.com/notifications'"}, session="default")
    
    print("Waiting for notifications to mount...")
    mounted = False
    for i in range(15):
        time.sleep(1)
        js_check = """
        (() => {
            const notifs = document.querySelectorAll('article[data-testid="notification"]');
            return {
                url: window.location.href,
                readyState: document.readyState,
                notifsCount: notifs.length,
                firstText: notifs[0] ? notifs[0].innerText.slice(0, 80).replace(/\\n/g, ' ') : null
            };
        })()
        """
        res = send_command("eval", {"js": js_check}, session="default")
        data = res.get("data", {}).get("result", {})
        print(f"  [{i+1}s] {data}")
        if data.get("notifsCount", 0) > 0:
            mounted = True
            print("Notifications successfully mounted!")
            break
            
    if not mounted:
        print("Failed to mount notifications card.")

if __name__ == "__main__":
    main()
