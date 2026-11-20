from browser_use.skill_cli.main import send_command
import json

send_command('tab', {'tab_command': 'switch', 'tab': 25}, session='default')
js = '''
(() => {
    const url = window.location.href;
    const pathname = window.location.pathname;
    const headings = Array.from(document.querySelectorAll('h2')).map(h => h.innerText);
    const backBtn = document.querySelector('[data-testid="app-bar-back"]');
    const tweets = Array.from(document.querySelectorAll('article[data-testid="tweet"]')).map(tw => {
        const link = tw.querySelector('a[href*="/status/"]');
        const match = link?.getAttribute('href')?.match(/\\/status\\/(\\d+)/);
        const handle = tw.querySelector('[data-testid="User-Name"]')?.innerText?.replace(/\\n/g, ' ');
        return { tweet_id: match ? match[1] : null, handle: handle };
    });
    return {
        url: url,
        pathname: pathname,
        headings: headings,
        has_back_btn: Boolean(backBtn),
        tweets: tweets
    };
})()
'''
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res.get('data', {}).get('result'), indent=2))
