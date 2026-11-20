import sys
import json
import time
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

# 1. Video URL Validation
print("--- 1. Testing Video URL Rejection ---")
set_video_js = """(() => {
    const input = document.querySelector('#channel-input');
    const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    nativeSetter.call(input, 'https://www.youtube.com/watch?v=RrESvSRNpeo');
    input.dispatchEvent(new Event('input', { bubbles: true }));
    const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add'));
    if (addBtn) addBtn.click();
    return { clicked: true };
})()"""
send_command('eval', {'js': set_video_js}, session='default')
time.sleep(0.5)

read_video_err_js = """(() => {
    const errorEl = document.querySelector('#channel-input-error');
    const input = document.querySelector('#channel-input');
    return {
        inputValue: input?.value,
        hasError: !!errorEl,
        errorMessage: errorEl ? errorEl.innerText.trim() : null
    };
})()"""
video_err_res = send_command('eval', {'js': read_video_err_js}, session='default').get('data', {}).get('result')
print("Video URL Validation Result:\n", json.dumps(video_err_res, indent=2))

# 2. Duplicate Channel Validation
print("\n--- 2. Testing Duplicate Channel Rejection ---")
set_dup_js = """(() => {
    const input = document.querySelector('#channel-input');
    const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    nativeSetter.call(input, '@hubermanlab');
    input.dispatchEvent(new Event('input', { bubbles: true }));
    const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add'));
    if (addBtn) addBtn.click();
    return { clicked: true };
})()"""
send_command('eval', {'js': set_dup_js}, session='default')
time.sleep(0.5)

read_dup_err_js = """(() => {
    const errorEl = document.querySelector('#channel-input-error');
    const input = document.querySelector('#channel-input');
    const res = {
        inputValue: input?.value,
        hasError: !!errorEl,
        errorMessage: errorEl ? errorEl.innerText.trim() : null
    };
    // Clean up input
    const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    nativeSetter.call(input, '');
    input.dispatchEvent(new Event('input', { bubbles: true }));
    return res;
})()"""
dup_err_res = send_command('eval', {'js': read_dup_err_js}, session='default').get('data', {}).get('result')
print("Duplicate Channel Validation Result:\n", json.dumps(dup_err_res, indent=2))
