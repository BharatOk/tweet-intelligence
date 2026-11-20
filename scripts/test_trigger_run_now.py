import json
import subprocess
import time

def run_js(tab_idx, code):
    # switch tab
    subprocess.run(['C:/Python314/python.exe', '-m', 'browser_use.skill_cli', '--session', 'default', 'tab', 'switch', str(tab_idx)], capture_output=True)
    time.sleep(0.3)
    cmd = ['C:/Python314/python.exe', '-m', 'browser_use.skill_cli', '--session', 'default', '--json', 'eval', code]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        data = json.loads(res.stdout)
        return data.get('data', {}).get('result')
    except Exception as e:
        return f"ERR: {e} | STDOUT: {res.stdout}"

# In Tab 25: ensure hash is empty, click Run now
prep_code = """(() => {
    if (window.location.hash) {
        window.location.hash = '';
    }
    const btns = Array.from(document.querySelectorAll('button'));
    const runBtn = btns.find(b => (b.innerText || '').trim().toLowerCase() === 'run now');
    if (runBtn) {
        runBtn.click();
        return 'Clicked Run now successfully!';
    }
    return 'Run now button not found. Buttons: ' + btns.map(b => b.innerText).join(', ');
})()"""

print("Triggering Run now on Tab 25...")
res25 = run_js(25, prep_code)
print("Tab 25 Result:", res25)

# Switch to Tab 24 and check state after 1.5s
time.sleep(1.5)
check_code = """(() => {
    return JSON.stringify({
        url: window.location.href,
        hasCoordinator: Boolean(window.__tweetIntelligenceX),
        headings: Array.from(document.querySelectorAll('h2')).map(h => h.innerText)
    });
})()"""

res24 = run_js(24, check_code)
print("Tab 24 State:", res24)
