from browser_use.skill_cli.main import send_command
import json

send_command('tab', {'tab_command': 'switch', 'tab': 25}, session='default')
js = '''
(() => {
    const tweets = Array.from(document.querySelectorAll('article[data-testid="tweet"]'));
    return tweets.map(tw => {
        const link = tw.querySelector('a[href*="/status/"]');
        const match = link?.getAttribute('href')?.match(/\\/status\\/(\\d+)/);
        const handleEl = tw.querySelector('[data-testid="User-Name"]');
        const textEl = tw.querySelector('[data-testid="tweetText"]');
        const showMore = tw.querySelector('[data-testid="tweet-text-show-more-link"], button[aria-label*="Show more"]');
        const threadBtn = Array.from(tw.querySelectorAll('a, button, [role="button"], span')).find(el => {
            const t = (el.textContent || '').trim().toLowerCase();
            return t === 'show this thread' || t === 'show thread' || t.includes('show this thread');
        });
        const articleCard = tw.querySelector('[data-testid="card.layoutLarge.detail"], a[href*="/article/"], a[href*="/i/article/"]');

        return {
            tweet_id: match ? match[1] : null,
            handle: handleEl ? handleEl.innerText.replace(/\\n/g, ' ') : null,
            text_preview: textEl ? textEl.innerText.slice(0, 100) : '',
            has_show_more: Boolean(showMore),
            has_thread_btn: Boolean(threadBtn),
            has_article: Boolean(articleCard)
        };
    });
})()
'''
res = send_command('eval', {'js': js}, session='default')
tweets = res.get('data', {}).get('result', [])
print(f"Total tweets visible in DOM: {len(tweets)}")
for t in tweets:
    print(json.dumps(t, indent=2))
