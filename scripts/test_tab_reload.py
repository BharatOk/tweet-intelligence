from browser_use.skill_cli.main import send_command
import json
import time

send_command('tab', {'tab_command': 'switch', 'tab': 27}, session='default')
send_command('eval', {'js': 'window.location.reload()'}, session='default')
print("Reload triggered on Tab 27. Waiting 4 seconds for page settlement...")
time.sleep(4)

# Check Tab 27 URL and status
js = """(() => {
    return {
        url: window.location.href,
        title: document.title,
        headingCount: document.querySelectorAll('h2, [role="heading"]').length,
        tweetCount: document.querySelectorAll('article[data-testid="tweet"]').length
    };
})()"""
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res, indent=2))
