from browser_use.skill_cli.main import send_command
import json
import time

send_command('tab', {'tab_command': 'switch', 'tab': 25}, session='default')
js_click = '''
(() => {
    const card = document.querySelector('article[data-testid="notification"]');
    if (!card) return { found: false };
    
    // Dispatch click
    card.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window }));
    return { found: true, text: card.innerText.slice(0, 80) };
})()
'''
res = send_command('eval', {'js': js_click}, session='default')
print("Click dispatched:", res.get('data', {}).get('result'))
time.sleep(2.0)
url = send_command('eval', {'js': 'window.location.href'}, session='default')
print("Current URL after click:", url.get('data', {}).get('result'))
heading = send_command('eval', {'js': 'Array.from(document.querySelectorAll("h2")).map(h => h.innerText)'}, session='default')
print("Headings after click:", heading.get('data', {}).get('result'))
