from browser_use.skill_cli.main import send_command
import json

send_command('tab', {'tab_command': 'switch', 'tab': 25}, session='default')
js = '''
(() => {
    const cards = Array.from(document.querySelectorAll('article, [data-testid="cellInnerDiv"]'));
    return cards.map(c => ({
        tag: c.tagName,
        testId: c.getAttribute('data-testid'),
        hrefs: Array.from(c.querySelectorAll('a')).map(a => a.getAttribute('href')),
        text: c.innerText.slice(0, 120).replace(/\\n/g, ' ')
    }));
})()
'''
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res.get('data', {}).get('result'), indent=2))
