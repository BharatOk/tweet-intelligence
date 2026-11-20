import json
import subprocess
import time
from browser_use.skill_cli.main import send_command

def check():
    send_command('tab', {'tab_command': 'switch', 'tab': 14}, session='default')
    time.sleep(0.5)
    
    code = """(() => {
        const url = window.location.href;
        const pathname = window.location.pathname;
        const scrollY = Math.round(window.scrollY);
        const headings = Array.from(document.querySelectorAll('h2[role="heading"], h2')).map(h => (h.innerText || '').trim()).filter(Boolean);
        const tweetEls = Array.from(document.querySelectorAll('article[data-testid="tweet"]'));
        const tweetIds = [];
        let showMoreCount = 0;
        for (const tw of tweetEls) {
            const link = tw.querySelector('a[href*="/status/"]');
            const m = link ? link.getAttribute('href').match(/\\/status\\/(\\d+)/) : null;
            if (m) tweetIds.push(m[1]);
            if (tw.querySelector('[data-testid="tweet-text-show-more-link"], button[aria-label*="Show more"]')) {
                showMoreCount++;
            }
        }
        const backBtn = Boolean(document.querySelector('[data-testid="app-bar-back"]'));
        return JSON.stringify({
            url: url,
            pathname: pathname,
            scrollY: scrollY,
            headings: headings,
            tweetCount: tweetEls.length,
            tweetIds: tweetIds,
            showMoreCount: showMoreCount,
            backBtn: backBtn
        });
    })()"""
    
    res = send_command('eval', {'js': code}, session='default')
    return res.get('data', {}).get('result')

if __name__ == '__main__':
    data = check()
    print("LIVE TAB 14 STATE:")
    print(data)
