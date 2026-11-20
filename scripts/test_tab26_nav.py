import sys
import json
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

tabs = send_command('tab', {'tab_command': 'list'}, session='default')
lines = tabs['data']['_raw_text'].splitlines()
app_tab = next(int(l.split()[0]) for l in lines[1:] if 'app.html' in l)
print(f"App Tab is {app_tab}")

send_command('tab', {'tab_command': 'switch', 'tab': app_tab}, session='default')
js = """(() => {
    const btns = Array.from(document.querySelectorAll('.app-nav-item'));
    return {
        url: window.location.href,
        navButtons: btns.map(b => b.innerText.trim()),
        bodyTextSnippet: document.body.innerText.slice(0, 300)
    };
})()"""
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res.get('data', {}).get('result'), indent=2))
