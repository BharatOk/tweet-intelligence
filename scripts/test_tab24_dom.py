import json
import subprocess

code = """(() => {
    const notifs = Array.from(document.querySelectorAll('article[data-testid="notification"], div[data-testid="cellInnerDiv"]'));
    return JSON.stringify(notifs.map(n => ({
        tag: n.tagName,
        testId: n.getAttribute('data-testid'),
        text: (n.innerText || '').slice(0, 100),
        hasNewPost: (n.innerText || '').toLowerCase().includes('new post')
    })));
})()"""

cmd = ['C:/Python314/python.exe', '-m', 'browser_use.skill_cli', '--session', 'default', '--json', 'eval', code]
res = subprocess.run(cmd, capture_output=True, text=True)
print("STDOUT:", res.stdout)
