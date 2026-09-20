import json
from browser_use.skill_cli.main import send_command

def main():
    send_command('tab', {'tab_command': 'switch', 'tab': 24}, session='default')
    js = """
    (() => {
        try {
            const articles = document.querySelectorAll('article');
            const data = [];
            for (let i = 0; i < articles.length; i++) {
                const el = articles[i];
                const links = el.querySelectorAll('a');
                let statusUrl = null;
                for (let j = 0; j < links.length; j++) {
                    const h = links[j].getAttribute('href') || '';
                    if (h.includes('/status/')) {
                        statusUrl = h;
                        break;
                    }
                }
                const textEl = el.querySelector('[data-testid="tweetText"]');
                data.push({
                    index: i,
                    statusUrl: statusUrl,
                    text: textEl ? textEl.innerText.slice(0, 80) : ''
                });
            }
            return JSON.stringify(data);
        } catch (e) {
            return JSON.stringify({ error: e.message, stack: e.stack });
        }
    })()
    """
    res = send_command('eval', {'js': js}, session='default')
    print("Result:", res)

if __name__ == '__main__':
    main()
