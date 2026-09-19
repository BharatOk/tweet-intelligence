from browser_use.skill_cli.main import send_command
import json
import time

time.sleep(2)
send_command('tab', {'tab_command': 'switch', 'tab': 29}, session='default')

js = """(() => {
    const backBtn1 = document.querySelector('[data-testid="app-bar-back"]');
    const backBtn2 = document.querySelector('button[aria-label="Back"]');
    const allButtons = Array.from(document.querySelectorAll('button')).map(b => ({
        testid: b.getAttribute('data-testid'),
        aria: b.getAttribute('aria-label'),
        text: b.innerText
    })).filter(b => b.testid?.includes('back') || b.aria?.toLowerCase().includes('back'));
    
    return {
        url: window.location.href,
        hasBackBtn1: !!backBtn1,
        hasBackBtn2: !!backBtn2,
        matchingButtons: allButtons
    };
})()"""
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res, indent=2))
