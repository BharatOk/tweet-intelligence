from browser_use.skill_cli.main import send_command
import time
import json

tabs_res = send_command("tab", {"tab_command": "list"}, session="default")
lines = tabs_res.get("data", {}).get("_raw_text", "").splitlines()
app_tab = None
for l in lines:
    parts = l.strip().split(None, 1)
    if len(parts) == 2 and parts[0].isdigit() and "app.html" in parts[1]:
        app_tab = int(parts[0])
        break

print(f"App tab is {app_tab}")
send_command("tab", {"tab_command": "switch", "tab": app_tab}, session="default")
send_command("eval", {"js": "window.location.hash = '#/library'; window.location.reload();"}, session="default")
time.sleep(3)

js = """(() => {
    return JSON.stringify({
        url: window.location.href,
        text: document.body.innerText,
        html: document.querySelector('.popup-body, main, #root')?.innerHTML?.slice(0, 1500)
    });
})()"""

res = send_command("eval", {"js": js}, session="default")
raw = res.get("data", {}).get("result")
if raw:
    parsed = json.loads(raw)
    print("URL:", parsed.get("url"))
    print("TEXT:\n", parsed.get("text", "").encode("ascii", errors="replace").decode("ascii"))
else:
    print("Raw eval res:", res)
