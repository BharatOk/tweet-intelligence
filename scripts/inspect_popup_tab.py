from browser_use.skill_cli.main import send_command
import time
import json

print("Switching to tab 29 (popup.html)...")
send_command("tab", {"tab_command": "switch", "tab": 29}, session="default")
send_command("eval", {"js": "window.location.reload()"}, session="default")
time.sleep(3)

js = """(() => {
    const text = document.body.innerText;
    return JSON.stringify({
        url: window.location.href,
        text: text
    });
})()"""

res = send_command("eval", {"js": js}, session="default")
raw = res.get("data", {}).get("result")
if raw:
    parsed = json.loads(raw)
    txt = parsed.get("text", "")
    print("POPUP TEXT:\n", txt.encode("ascii", errors="replace").decode("ascii"))
else:
    print("Raw eval res:", res)
