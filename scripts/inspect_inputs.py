import sys
import json
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

js = """(() => {
    const inputs = Array.from(document.querySelectorAll('input'));
    return {
        url: window.location.href,
        inputs: inputs.map(i => ({ id: i.id, placeholder: i.placeholder, value: i.value, type: i.type }))
    };
})()"""
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res.get('data', {}).get('result'), indent=2))
