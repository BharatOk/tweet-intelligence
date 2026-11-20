import sys
import json
import time
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

def main():
    tabs_res = send_command('tab', {'tab_command': 'list'}, session='default')
    lines = tabs_res['data']['_raw_text'].splitlines()
    app_tab = next(int(l.split()[0]) for l in lines[1:] if 'app.html' in l)

    print('Switching to App Tab:', app_tab)
    send_command('tab', {'tab_command': 'switch', 'tab': app_tab}, session='default')
    time.sleep(0.5)

    send_command('eval', {'js': 'window.location.hash = "#/library"; window.location.reload();'}, session='default')
    time.sleep(3.0)

    lib_js = """(() => {
        const text = document.body.innerText;
        const cards = Array.from(document.querySelectorAll('.ti-card'))
            .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
        const countMatch = text.match(/(\\d+)\\s+items/i);
        return {
            totalItemsLabel: countMatch ? countMatch[1] : null,
            renderedCardCount: cards.length,
            firstCardSnippet: cards[0] ? cards[0].innerText.slice(0, 150) : null,
            bodySnippet: text.slice(0, 300)
        };
    })()"""

    res = send_command('eval', {'js': lib_js}, session='default')
    print('Library View Result:\n', json.dumps(res.get('data', {}).get('result'), indent=2))

if __name__ == '__main__':
    main()
