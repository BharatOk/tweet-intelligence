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

print("1. Ensuring on /notifications...")
eval_code("window.location.href = 'https://x.com/notifications'")

# Poll for notification card up to 6 seconds
print("2. Polling for notification card...")
poll_card = """(() => {
    const card = document.querySelector('article[data-testid="notification"]');
    if (!card) return null;
    const txt = card.innerText || '';
    if (txt.toLowerCase().includes('new post') || txt.toLowerCase().includes('others')) {
        return { text: txt.slice(0, 80) };
    }
    return { text: txt.slice(0, 80), notNewPost: true };
})()"""

found_card = None
for _ in range(12):
    time.sleep(0.5)
    res = eval_code(poll_card)
    if res:
        found_card = res
        break

print("Found card:", found_card)

# Click notification card using human pointer/mouse events
click_card = """(() => {
    const card = document.querySelector('article[data-testid="notification"]');
    if (!card) return 'No card';
    const rect = card.getBoundingClientRect();
    const x = rect.left + rect.width / 2;
    const y = rect.top + rect.height / 2;
    const opts = { bubbles: true, cancelable: true, view: window, clientX: x, clientY: y };
    card.dispatchEvent(new PointerEvent('pointerdown', opts));
    card.dispatchEvent(new MouseEvent('mousedown', opts));
    card.dispatchEvent(new PointerEvent('pointerup', opts));
    card.dispatchEvent(new MouseEvent('mouseup', opts));
    card.click();
    return 'Clicked card!';
})()"""
print("3. Clicking card:", eval_code(click_card))

# Wait for /i/timeline
for _ in range(10):
    time.sleep(0.4)
    u = eval_code("window.location.pathname")
    if "/i/timeline" in str(u):
        break

url_timeline = eval_code("window.location.href")
headings_timeline = eval_code("Array.from(document.querySelectorAll('h2')).map(h=>h.innerText)")
print("4. At timeline -> URL:", url_timeline, "| Headings:", headings_timeline)

# Click first tweet link or show thread
click_thread = """(() => {
    const link = document.querySelector('article[data-testid="tweet"] a[href*="/status/"]');
    if (!link) return 'No tweet link';
    const href = link.getAttribute('href');
    link.click();
    return 'Clicked: ' + href;
})()"""
print("5. Clicking tweet:", eval_code(click_thread))

# Wait for status page
for _ in range(10):
    time.sleep(0.4)
    u = eval_code("window.location.pathname")
    if "/status/" in str(u):
        break

url_status = eval_code("window.location.href")
print("6. At status page -> URL:", url_status)

# Now execute history.back()
print("7. Executing window.history.back()...")
eval_code("window.history.back()")

# Wait for timeline return
for _ in range(10):
    time.sleep(0.4)
    u = eval_code("window.location.pathname")
    if "/i/timeline" in str(u):
        break

url_return = eval_code("window.location.href")
headings_return = eval_code("Array.from(document.querySelectorAll('h2')).map(h=>h.innerText)")
print("8. After history.back() -> URL:", url_return, "| Headings:", headings_return)
