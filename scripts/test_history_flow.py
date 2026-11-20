import json
import subprocess
import time

def eval_code(code):
    cmd = ['C:/Python314/python.exe', '-m', 'browser_use.skill_cli', '--session', 'default', '--json', 'eval', code]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return json.loads(res.stdout).get("data", {}).get("result")
    except Exception:
        return res.stdout

# 1. Navigate to notifications
print("1. Navigating to /notifications...")
eval_code("window.location.href = 'https://x.com/notifications'")
time.sleep(3.5)

# 2. Click notification card using dispatchHumanClick logic
print("2. Clicking notification card...")
click_card = """(() => {
    const card = document.querySelector('article[data-testid="notification"]');
    if (!card) return 'No card found';
    
    const rect = card.getBoundingClientRect();
    const x = rect.left + rect.width / 2;
    const y = rect.top + rect.height / 2;
    const opts = { bubbles: true, cancelable: true, view: window, clientX: x, clientY: y };
    
    card.dispatchEvent(new PointerEvent('pointerdown', opts));
    card.dispatchEvent(new MouseEvent('mousedown', opts));
    card.dispatchEvent(new PointerEvent('pointerup', opts));
    card.dispatchEvent(new MouseEvent('mouseup', opts));
    card.click();
    return 'Clicked notification card!';
})()"""
res = eval_code(click_card)
print("Card click:", res)
time.sleep(2.5)

# 3. Check where it navigated
url1 = eval_code("window.location.href")
headings = eval_code("Array.from(document.querySelectorAll('h2')).map(h=>h.innerText)")
print("After card click -> URL:", url1, "| Headings:", headings)

# 4. Find first thread link or tweet link
find_thread = """(() => {
    const threadBtn = Array.from(document.querySelectorAll('a, button')).find(el => (el.textContent || '').trim().toLowerCase() === 'show this thread');
    if (threadBtn) {
        threadBtn.click();
        return 'Clicked show this thread!';
    }
    const tweetLink = document.querySelector('article[data-testid="tweet"] a[href*="/status/"]');
    if (tweetLink) {
        tweetLink.click();
        return 'Clicked tweet link: ' + tweetLink.getAttribute('href');
    }
    return 'No thread/tweet link found';
})()"""
res2 = eval_code(find_thread)
print("Thread click:", res2)
time.sleep(2.5)

# 5. Check URL in thread
url2 = eval_code("window.location.href")
print("In thread -> URL:", url2)

# 6. Now test how to return to /i/timeline
# Let's test history.back() vs backBtn.click()
print("Testing back navigation...")
test_back = """(() => {
    const backBtn = document.querySelector('[data-testid="app-bar-back"]');
    const historyLen = window.history.length;
    // Let's try history.back()
    window.history.back();
    return { hadBackBtn: Boolean(backBtn), historyLen: historyLen };
})()"""
res3 = eval_code(test_back)
print("Back action:", res3)
time.sleep(2.5)

# 7. Check URL after back
url3 = eval_code("window.location.href")
headings3 = eval_code("Array.from(document.querySelectorAll('h2')).map(h=>h.innerText)")
print("After back -> URL:", url3, "| Headings:", headings3)
