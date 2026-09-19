from browser_use.skill_cli.main import send_command
import json
import time

send_command('tab', {'tab_command': 'switch', 'tab': 27}, session='default')
js = """(() => {
    const notifs = document.querySelectorAll('article[data-testid="notification"]');
    if (notifs.length === 0) return { error: "No notifications" };
    const first = notifs[0];
    
    // Check all clickable links or elements inside first
    const anchors = Array.from(first.querySelectorAll('a')).map(a => ({ href: a.href, text: a.innerText }));
    
    return {
        firstText: first.innerText,
        anchors: anchors,
        tagName: first.tagName
    };
})()"""
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res, indent=2))
