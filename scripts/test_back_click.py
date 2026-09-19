from browser_use.skill_cli.main import send_command
import json
import time

send_command('tab', {'tab_command': 'switch', 'tab': 29}, session='default')

js = """(() => {
    const btn = document.querySelector('[data-testid="app-bar-back"]') || document.querySelector('button[aria-label="Back"]');
    if (!btn) return { error: "No back button found" };
    btn.click();
    return { clicked: true };
})()"""
res = send_command('eval', {'js': js}, session='default')
print("Click result:", json.dumps(res, indent=2))
time.sleep(2)
res_url = send_command('eval', {'js': 'window.location.href'}, session='default')
print("URL after click:", json.dumps(res_url, indent=2))
