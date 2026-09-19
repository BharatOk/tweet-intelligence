from browser_use.skill_cli.main import send_command
import json
import time

send_command('tab', {'tab_command': 'switch', 'tab': 27}, session='default')

js = """(() => {
    const yBefore = window.scrollY || document.documentElement.scrollTop;
    window.scrollBy(0, 800);
    const yAfter = window.scrollY || document.documentElement.scrollTop;
    
    // Check if scrollingElement or primaryColumn scrolls
    const primary = document.querySelector('[data-testid="primaryColumn"]');
    const primaryScrollTop = primary ? primary.scrollTop : null;
    
    return {
        url: window.location.href,
        yBefore: yBefore,
        yAfter: yAfter,
        scrollingElementTop: document.scrollingElement ? document.scrollingElement.scrollTop : null,
        primaryScrollTop: primaryScrollTop
    };
})()"""
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res, indent=2))
