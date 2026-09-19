from browser_use.skill_cli.main import send_command
import json

send_command('tab', {'tab_command': 'switch', 'tab': 27}, session='default')
js = """(() => {
    const headings = Array.from(document.querySelectorAll('h2, [role="heading"]')).map(h => h.innerText);
    const tweets = document.querySelectorAll('article[data-testid="tweet"]');
    return {
        url: window.location.href,
        headings: headings,
        tweetCount: tweets.length,
        firstTweet: tweets.length > 0 ? tweets[0].innerText.slice(0, 200) : null
    };
})()"""
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res, indent=2))
