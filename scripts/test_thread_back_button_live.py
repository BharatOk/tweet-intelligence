import time
import json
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

def main():
    print("=" * 70)
    print(f"[{datetime.now().isoformat()}] TC-X-04 / D-139 LIVE THREAD BACK-BUTTON VERIFICATION")
    print("=" * 70)

    tabs = get_tabs()
    x_tab = next((idx for idx, url in tabs if "x.com" in url or "twitter.com" in url), None)
    popup_tab = next((idx for idx, url in tabs if url.startswith("chrome-extension://") and "popup.html" in url), None)

    print(f"Found X Tab: {x_tab}, Popup Tab: {popup_tab}")
    assert x_tab is not None, "X tab not found"

    # Step 1: Ensure X tab is currently on /i/timeline
    current_url = eval_tab(x_tab, "window.location.href")
    print(f"Step 1 - Current X tab URL: {current_url}")

    if "/status/" not in current_url:
        print("Step 2 - Clicking into tweet permalink to simulate thread opening...")
        click_js = """
        (() => {
            const link = document.querySelector('article a[href*="/status/"]');
            if (link) {
                link.click();
                return link.href;
            }
            return null;
        })()
        """
        clicked_url = eval_tab(x_tab, click_js)
        print(f"Clicked link: {clicked_url}")
        time.sleep(2.0)

    # Step 3: Verify browser is on status permalink
    status_url = eval_tab(x_tab, "window.location.href")
    print(f"Step 3 - Current URL after click: {status_url}")
    assert "/status/" in status_url, f"Expected /status/ in URL, got: {status_url}"

    # Step 4: Verify Twitter Back Button DOM element
    back_btn_check_js = """
    (() => {
        const btn = document.querySelector('[data-testid="app-bar-back"]') ||
                    document.querySelector('button[aria-label="Back"]') ||
                    document.querySelector('button[data-testid="TopNavBar-back"]');
        return {
            exists: !!btn,
            tagName: btn ? btn.tagName : null,
            ariaLabel: btn ? btn.getAttribute('aria-label') : null,
            testid: btn ? btn.getAttribute('data-testid') : null
        };
    })()
    """
    btn_info_raw = eval_tab(x_tab, f"JSON.stringify({back_btn_check_js})")
    btn_info = json.loads(btn_info_raw) if btn_info_raw else {}
    print(f"Step 4 - Twitter Back Button Info: {json.dumps(btn_info, indent=2)}")
    assert btn_info.get("exists") is True, "Twitter back button [data-testid='app-bar-back'] not found on status page"

    # Step 5: Execute Twitter Back Button Navigation
    print("\nStep 5 - Executing back-button click via DOM dispatch...")
    back_click_js = """
    (() => {
        const btn = document.querySelector('[data-testid="app-bar-back"]') ||
                    document.querySelector('button[aria-label="Back"]') ||
                    document.querySelector('button[data-testid="TopNavBar-back"]');
        if (btn) {
            btn.click();
            return { clicked: true, method: 'dom_click' };
        }
        if (window.history && window.history.back) {
            window.history.back();
            return { clicked: true, method: 'history_back' };
        }
        return { clicked: false };
    })()
    """
    click_res = eval_tab(x_tab, f"JSON.stringify({back_click_js})")
    print(f"Back button click result: {click_res}")

    # Step 6: Verify return to /i/timeline and presence of 'Posts' heading
    print("\nStep 6 - Polling for return to /i/timeline...")
    returned = False
    posts_heading = False
    for i in range(15):
        time.sleep(0.4)
        path = eval_tab(x_tab, "window.location.pathname")
        posts_heading = eval_tab(x_tab, """
        (() => {
            const headings = Array.from(document.querySelectorAll('h2[role="heading"], div[role="heading"], [data-testid="TopNavBar"]'));
            return headings.some(h => {
                const t = (h.innerText || '').trim().toLowerCase();
                return t === 'posts' || t === 'timeline' || t.includes('posts');
            });
        })()
        """)
        print(f"[{i*0.4:.1f}s] Path: {path} | PostsHeadingVerified: {posts_heading}")
        if path == "/i/timeline":
            returned = True
        if returned and posts_heading:
            break

    print("\n" + "=" * 70)
    print("VERIFICATION RESULTS:")
    print(f"- Navigated to Tweet Status Permalink: True ({status_url})")
    print(f"- Twitter Back Button Found:            {btn_info.get('exists')} (testid: {btn_info.get('testid')})")
    print(f"- Returned to /i/timeline:              {returned}")
    print(f"- 'Posts' Heading Restored:             {posts_heading}")
    print("=" * 70)

    assert returned, "Failed to return to /i/timeline via back button"
    assert posts_heading, "Posts heading not restored on /i/timeline"
    print("\nTC-X-04 / D-139 FULLY VERIFIED: Twitter Back-Button navigation returns to timeline cleanly without getting stuck!")

if __name__ == "__main__":
    main()
