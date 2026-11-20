import time
from browser_use.skill_cli.main import send_command

EXTENSION_ID = "jfifbdkieikenoclifikagoibdekehpf"

print("1. Reloading extension via popup...")
# Find popup tab
res = send_command("tab", {"tab_command": "list"}, session="default")
raw = res.get("data", {}).get("_raw_text", "")
popup_idx = None
x_idx = None
for line in raw.splitlines():
    parts = line.strip().split(None, 1)
    if len(parts) == 2 and parts[0].isdigit():
        if "popup.html" in parts[1]:
            popup_idx = int(parts[0])
        elif "x.com" in parts[1] or "twitter.com" in parts[1]:
            x_idx = int(parts[0])

if popup_idx is not None:
    send_command("tab", {"tab_command": "switch", "tab": popup_idx}, session="default")
    send_command("eval", {"js": "chrome.runtime.reload()"}, session="default")
    print("Reload triggered.")
    time.sleep(2.0)

print("2. Opening fresh popup tab...")
send_command("tab", {"tab_command": "new", "url": f"chrome-extension://{EXTENSION_ID}/popup.html"}, session="default")
time.sleep(2.0)

# Discover new tabs
res2 = send_command("tab", {"tab_command": "list"}, session="default")
raw2 = res2.get("data", {}).get("_raw_text", "")
print("New tabs:")
for line in raw2.splitlines():
    if any(k in line for k in ["x.com", "popup.html", "chrome-extension"]):
        print(" ", line.strip())
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and parts[0].isdigit():
            if "x.com" in parts[1]:
                x_idx = int(parts[0])

print(f"3. Navigating X Tab {x_idx} to https://x.com/notifications...")
if x_idx is not None:
    send_command("tab", {"tab_command": "switch", "tab": x_idx}, session="default")
    send_command("eval", {"js": "window.location.href = 'https://x.com/notifications'"}, session="default")
    time.sleep(3.0)
    print("X tab ready.")

print("Setup complete.")
