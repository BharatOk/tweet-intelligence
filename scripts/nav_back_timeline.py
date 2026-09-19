from browser_use.skill_cli.main import send_command
import json
import time

send_command('tab', {'tab_command': 'switch', 'tab': 27}, session='default')
send_command('eval', {'js': 'window.history.back()'}, session='default')
time.sleep(2)

js = """(() => {
    return {
        url: window.location.href,
        headings: Array.from(document.querySelectorAll('h2, [role="heading"]')).map(h => h.innerText),
        tweetCount: document.querySelectorAll('article[data-testid="tweet"]').length
    };
})()"""
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res, indent=2))
