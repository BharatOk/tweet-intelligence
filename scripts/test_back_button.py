from browser_use.skill_cli.main import send_command
import json
import time

send_command('tab', {'tab_command': 'switch', 'tab': 25}, session='default')
js_back = '''
(() => {
    const backBtn = document.querySelector('[data-testid="app-bar-back"]');
    if (backBtn) {
        backBtn.click();
        return { clicked: true, method: 'app-bar-back' };
    }
    window.history.back();
    return { clicked: true, method: 'history.back' };
})()
'''
res = send_command('eval', {'js': js_back}, session='default')
print("Back clicked:", res.get('data', {}).get('result'))
time.sleep(2.0)
url = send_command('eval', {'js': 'window.location.href'}, session='default')
print("Current URL after back button:", url.get('data', {}).get('result'))
heading = send_command('eval', {'js': 'Array.from(document.querySelectorAll("h2")).map(h => h.innerText)'}, session='default')
print("Headings after back button:", heading.get('data', {}).get('result'))
