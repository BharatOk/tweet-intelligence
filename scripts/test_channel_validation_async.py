import sys
import json
import time
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

# Test Video URL rejection with async wait
val_video_async_js = """(() => {
    return new Promise(resolve => {
        const input = document.querySelector('#channel-input');
        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        nativeSetter.call(input, 'https://www.youtube.com/watch?v=RrESvSRNpeo');
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.dispatchEvent(new Event('change', { bubbles: true }));
        
        setTimeout(() => {
            const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add'));
            if (addBtn) addBtn.click();
            
            setTimeout(() => {
                const errorEl = document.querySelector('#channel-input-error');
                resolve({
                    inputValue: input.value,
                    hasError: !!errorEl,
                    errorMessage: errorEl ? errorEl.innerText.trim() : null
                });
            }, 300);
        }, 100);
    });
})()"""
val_video_res = send_command('eval', {'js': val_video_async_js}, session='default').get('data', {}).get('result')
print("Async Video URL Validation Result:\n", json.dumps(val_video_res, indent=2))

# Test Duplicate rejection with async wait
val_dup_async_js = """(() => {
    return new Promise(resolve => {
        const input = document.querySelector('#channel-input');
        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        nativeSetter.call(input, '@hubermanlab');
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.dispatchEvent(new Event('change', { bubbles: true }));
        
        setTimeout(() => {
            const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add'));
            if (addBtn) addBtn.click();
            
            setTimeout(() => {
                const errorEl = document.querySelector('#channel-input-error');
                const res = {
                    inputValue: input.value,
                    hasError: !!errorEl,
                    errorMessage: errorEl ? errorEl.innerText.trim() : null
                };
                nativeSetter.call(input, '');
                input.dispatchEvent(new Event('input', { bubbles: true }));
                resolve(res);
            }, 300);
        }, 100);
    });
})()"""
val_dup_res = send_command('eval', {'js': val_dup_async_js}, session='default').get('data', {}).get('result')
print("Async Duplicate Channel Validation Result:\n", json.dumps(val_dup_res, indent=2))
