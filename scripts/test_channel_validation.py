import sys
import json
import time
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

# 1. Test Video URL rejection
val_video_js = """(() => {
    const input = document.querySelector('#channel-input');
    if (!input) return { error: 'input not found' };
    const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    nativeSetter.call(input, 'https://www.youtube.com/watch?v=RrESvSRNpeo');
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
    
    const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add'));
    if (addBtn) addBtn.click();
    
    const errorEl = document.querySelector('#channel-input-error');
    const res = {
        inputValue: input.value,
        hasError: !!errorEl,
        errorMessage: errorEl ? errorEl.innerText.trim() : null
    };

    // Clean up input
    nativeSetter.call(input, '');
    input.dispatchEvent(new Event('input', { bubbles: true }));
    return res;
})()"""
val_video_res = send_command('eval', {'js': val_video_js}, session='default').get('data', {}).get('result')
print("Video URL Validation Result:\n", json.dumps(val_video_res, indent=2))

# 2. Test Duplicate handle rejection
val_dup_js = """(() => {
    const input = document.querySelector('#channel-input');
    if (!input) return { error: 'input not found' };
    const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    nativeSetter.call(input, '@hubermanlab');
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
    
    const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add'));
    if (addBtn) addBtn.click();
    
    const errorEl = document.querySelector('#channel-input-error');
    const res = {
        inputValue: input.value,
        hasError: !!errorEl,
        errorMessage: errorEl ? errorEl.innerText.trim() : null
    };

    // Clean up input
    nativeSetter.call(input, '');
    input.dispatchEvent(new Event('input', { bubbles: true }));
    return res;
})()"""
val_dup_res = send_command('eval', {'js': val_dup_js}, session='default').get('data', {}).get('result')
print("Duplicate Channel Validation Result:\n", json.dumps(val_dup_res, indent=2))
