import sys
import json
import time
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

# App tab is already active
js = """(() => {
    const text = document.body.innerText;
    const headerMatch = text.match(/TRACKED CHANNELS \\((\\d+)\\)/i);
    
    const cards = Array.from(document.querySelectorAll('.ti-card'))
        .filter(c => c.innerText.includes('Checked:'));

    const channels = cards.map(c => {
        const lines = c.innerText.split('\\n').map(l => l.trim()).filter(Boolean);
        const title = c.querySelector('span[title]')?.innerText || lines[0] || '';
        const handle = c.querySelector('span[style*="font-mono"]')?.innerText || lines[1] || '';
        const isChecked = !!c.querySelector('input[type="checkbox"]:checked');
        const statusBadge = c.querySelector('.status-badge')?.innerText || '';
        const hasDeleteBtn = !!c.querySelector('button[title*="Stop tracking" i]');
        return { title, handle, isChecked, statusBadge, hasDeleteBtn, rawLines: lines };
    });

    return {
        headerCount: headerMatch ? parseInt(headerMatch[1], 10) : null,
        renderedCount: channels.length,
        channels: channels
    };
})()"""
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res.get('data', {}).get('result'), indent=2))
