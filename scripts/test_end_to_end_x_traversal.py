import time
import json
import urllib.request
from datetime import datetime
from browser_use.skill_cli.main import send_command

def get_tabs():
    res = send_command("tab", {"tab_command": "list"}, session="default")
    lines = res.get("data", {}).get("_raw_text", "").splitlines()
    tabs = []
    for l in lines:
        parts = l.strip().split(None, 1)
        if len(parts) == 2 and parts[0].isdigit():
            tabs.append((int(parts[0]), parts[1]))
    return tabs

def eval_tab(tab_idx: int, js: str):
    send_command("tab", {"tab_command": "switch", "tab": tab_idx}, session="default")
    res = send_command("eval", {"js": js}, session="default")
    return res.get("data", {}).get("result")

def get_diagnostics():
    try:
        req = urllib.request.Request("http://127.0.0.1:3010/v1/diagnostics")
        with urllib.request.urlopen(req, timeout=3.0) as d_resp:
            diag = json.loads(d_resp.read().decode("utf-8"))
        return diag.get("data", {}).get("duckdb_tables", {})
    except Exception as e:
        return {"error": str(e)}

def main():
    print("=" * 70)
    print(f"[{datetime.now().isoformat()}] FULL AUTONOMOUS X NOTIFICATION-TO-TIMELINE TRAVERSAL TEST")
    print("=" * 70)

    db_before = get_diagnostics()
    print(f"DuckDB Before: {db_before}")

    tabs = get_tabs()
    x_tab = next((idx for idx, url in tabs if "x.com" in url or "twitter.com" in url), None)
    popup_tab = next((idx for idx, url in tabs if url.startswith("chrome-extension://") and "popup.html" in url), None)

    print(f"X Tab: {x_tab}, Popup Tab: {popup_tab}")
    assert x_tab is not None, "X tab not found"
    assert popup_tab is not None, "Popup tab not found"

    # Step 1: Navigate X tab to https://x.com/notifications
    print("\nStep 1: Navigating Tab 24 to https://x.com/notifications...")
    eval_tab(x_tab, "window.location.href = 'https://x.com/notifications'")
    time.sleep(3.0)

    notif_url = eval_tab(x_tab, "window.location.pathname")
    print(f"Tab 24 pathname: {notif_url}")
    assert notif_url == "/notifications", f"Expected /notifications, got {notif_url}"

    # Verify notification card exists
    notif_exists = eval_tab(x_tab, """
    (() => {
        const notifs = Array.from(document.querySelectorAll('[data-testid="cellInnerDiv"]'));
        const link = notifs.find(el => el.innerText.toLowerCase().includes('new post notifications for') || el.querySelector('a[href*="/i/timeline"]'));
        return {
            totalCells: notifs.length,
            foundTimelineLink: !!link,
            sampleText: link ? link.innerText.slice(0, 80).replace(/\\n/g, ' ') : null
        };
    })()
    """)
    print(f"Notification DOM Check: {notif_exists}")

    # Step 2: Trigger RUN_NOW from popup
    print("\nStep 2: Triggering RUN_NOW from Extension Popup...")
    trigger_js = """
    (() => {
        return new Promise((resolve) => {
            chrome.runtime.sendMessage({ type: 'RUN_NOW', payload: { source: 'all' } }, (resp) => {
                resolve(resp);
            });
        });
    })()
    """
    run_res = eval_tab(popup_tab, trigger_js)
    print(f"RUN_NOW triggered: {run_res}")

    # Step 3: Monitor Tab 24 transitioning to /i/timeline
    print("\nStep 3: Monitoring autonomous transition from /notifications to /i/timeline...")
    timeline_reached = False
    posts_verified = False

    for i in range(25):
        time.sleep(1.0)
        # Always explicitly switch to x_tab before polling
        send_command("tab", {"tab_command": "switch", "tab": x_tab}, session="default")
        path = eval_tab(x_tab, "window.location.pathname")
        posts_verified = eval_tab(x_tab, """
        (() => {
            const headings = Array.from(document.querySelectorAll('h2[role="heading"], div[role="heading"], [data-testid="TopNavBar"]'));
            return headings.some(h => {
                const t = (h.innerText || '').trim().toLowerCase();
                return t === 'posts' || t === 'timeline' || t.includes('posts');
            });
        })()
        """)
        tweet_count = eval_tab(x_tab, "document.querySelectorAll('article[data-testid=\"tweet\"]').length")
        print(f"[{i*1.0:4.1f}s] Path: {path:<20} | PostsVerified: {str(posts_verified):<5} | TweetsInDOM: {tweet_count}")
        if path == "/i/timeline":
            timeline_reached = True
        if timeline_reached and posts_verified and tweet_count > 0:
            break

    db_after = get_diagnostics()
    print("\n" + "=" * 70)
    print("TRAVERSAL SUMMARY:")
    print(f"- Started at /notifications:         True")
    print(f"- Autonomous Navigation to Timeline: {timeline_reached}")
    print(f"- Posts Heading Verified on Timeline: {posts_verified}")
    print(f"- DuckDB Before: {db_before}")
    print(f"- DuckDB After:  {db_after}")
    print("=" * 70)

    assert timeline_reached, "Failed to navigate autonomously to /i/timeline"
    assert posts_verified, "Posts heading not verified on /i/timeline"
    print("\nSUCCESS: Complete autonomous notification-to-timeline traversal fully verified!")

if __name__ == "__main__":
    main()
