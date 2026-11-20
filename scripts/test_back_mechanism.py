from browser_use.skill_cli.main import send_command
import time

send_command('tab', {'tab_command': 'switch', 'tab': 25}, session='default')
print("Testing dispatchEvent on app-bar-back...")
js_dispatch = '''
(() => {
    const btn = document.querySelector('[data-testid="app-bar-back"]');
    if (!btn) return { found: false };
    btn.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window }));
    return { found: true };
})()
'''
res = send_command('eval', {'js': js_dispatch}, session='default')
print("Dispatch result:", res)
time.sleep(2.0)
url1 = send_command('eval', {'js': 'window.location.href'}, session='default').get('data', {}).get('result')
print("URL after dispatchEvent:", url1)

if "/status/" in url1:
    print("dispatchEvent did NOT navigate! Now testing btn.click()...")
    js_click = '''
    (() => {
        const btn = document.querySelector('[data-testid="app-bar-back"]');
        if (!btn) return { found: false };
        btn.click();
        return { clicked: true };
    })()
    '''
    res2 = send_command('eval', {'js': js_click}, session='default')
    print("Click result:", res2)
    time.sleep(2.0)
    url2 = send_command('eval', {'js': 'window.location.href'}, session='default').get('data', {}).get('result')
    print("URL after btn.click():", url2)
