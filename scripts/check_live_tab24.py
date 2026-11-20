import json
import subprocess

code = """(() => {
    const url = window.location.href;
    const pathname = window.location.pathname;
    const scrollY = Math.round(window.scrollY);
    const headings = Array.from(document.querySelectorAll('h2[role="heading"], h2')).map(h => (h.innerText || '').trim()).filter(Boolean);
    const tweets = document.querySelectorAll('article[data-testid="tweet"]').length;
    const backBtn = Boolean(document.querySelector('[data-testid="app-bar-back"]'));
    return JSON.stringify({
        url: url,
        pathname: pathname,
        scrollY: scrollY,
        headings: headings,
        tweets: tweets,
        backBtn: backBtn
    });
})()"""

cmd = ['C:/Python314/python.exe', '-m', 'browser_use.skill_cli', '--session', 'default', '--json', 'eval', code]
res = subprocess.run(cmd, capture_output=True, text=True)
try:
    data = json.loads(res.stdout)
    print("LIVE TAB 24:", data.get('data', {}).get('result'))
except Exception as e:
    print("RAW:", res.stdout)
