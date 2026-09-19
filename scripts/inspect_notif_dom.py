from browser_use.skill_cli.main import send_command
import json
import time

send_command('tab', {'tab_command': 'switch', 'tab': 27}, session='default')

# Let's inspect the card structure and where the click listener is attached
js = """(() => {
    const notifs = document.querySelectorAll('article[data-testid="notification"]');
    if (notifs.length === 0) return { error: "No notifications" };
    const first = notifs[0];
    
    // Find text span "New post notifications for"
    const spans = Array.from(first.querySelectorAll('span')).filter(s => s.innerText && s.innerText.includes('New post notifications'));
    
    return {
        cardHtml: first.outerHTML.slice(0, 500),
        spans: spans.map(s => ({ text: s.innerText, parentTag: s.parentElement.tagName }))
    };
})()"""
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res, indent=2))
