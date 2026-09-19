from browser_use.skill_cli.main import send_command
import json
import time

send_command('tab', {'tab_command': 'switch', 'tab': 27}, session='default')

js = """(() => {
    const notifs = document.querySelectorAll('article[data-testid="notification"]');
    if (notifs.length === 0) return { error: "No notifications" };
    const first = notifs[0];
    
    // Find text span "New post notifications for"
    const span = Array.from(first.querySelectorAll('span')).find(s => s.innerText && s.innerText.trim() === 'New post notifications for');
    const target = span || first;
    
    const rect = target.getBoundingClientRect();
    
    // Dispatch pointerdown, mousedown, pointerup, mouseup, click
    const opts = { bubbles: true, cancelable: true, view: window, clientX: rect.x + 5, clientY: rect.y + 5 };
    target.dispatchEvent(new PointerEvent('pointerdown', opts));
    target.dispatchEvent(new MouseEvent('mousedown', opts));
    target.dispatchEvent(new PointerEvent('pointerup', opts));
    target.dispatchEvent(new MouseEvent('mouseup', opts));
    target.dispatchEvent(new MouseEvent('click', opts));
    
    return {
        target: target.tagName,
        rect: { x: rect.x, y: rect.y, width: rect.width, height: rect.height }
    };
})()"""
res = send_command('eval', {'js': js}, session='default')
print("Dispatch result:", json.dumps(res, indent=2))
time.sleep(2)
url_res = send_command('eval', {'js': 'window.location.href'}, session='default')
print("URL after 2s:", json.dumps(url_res, indent=2))
