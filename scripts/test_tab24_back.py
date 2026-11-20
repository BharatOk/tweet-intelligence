import json
import subprocess

code = """(() => {
    const backBtn = document.querySelector('[data-testid="app-bar-back"]');
    if (!backBtn) return { error: 'No backBtn found' };
    
    // Check rect
    const rect = backBtn.getBoundingClientRect();
    
    // Try click
    backBtn.click();
    
    return {
        tag: backBtn.tagName,
        ariaLabel: backBtn.getAttribute('aria-label'),
        rect: { x: rect.x, y: rect.y, w: rect.width, h: rect.height },
        clicked: true
    };
})()"""

cmd = ['C:/Python314/python.exe', '-m', 'browser_use.skill_cli', '--session', 'default', '--json', 'eval', code]
res = subprocess.run(cmd, capture_output=True, text=True)
print("RESULT:", res.stdout)
