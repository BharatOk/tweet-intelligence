import sys
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

tabs = send_command('tab', {'tab_command': 'list'}, session='default')
lines = tabs['data']['_raw_text'].splitlines()
popup_tab = next(int(l.split()[0]) for l in lines[1:] if 'popup.html' in l)

print(f"Switching to Popup Tab {popup_tab}")
send_command('tab', {'tab_command': 'switch', 'tab': popup_tab}, session='default')
res = send_command('eval', {'js': "window.open('app.html#/channels');"}, session='default')
print("Open result:", res)
