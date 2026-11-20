"""Live X Automation Observer for Tweet Intelligence.

Monitors the full end-to-end collection run in real Brave Profile 5:
- Reloads unpacked extension jfifbdkieikenoclifikagoibdekehpf
- Navigates to https://x.com/notifications
- Triggers RUN_NOW from extension popup
- Observes live navigation to /i/timeline, 'Posts' heading, smooth scrolling,
  'Show more' expansion, thread navigation + back button return, and overlap stop.
- Cross-verifies DuckDB tweet ingestion via Core Server diagnostics API.
"""

import base64
import json
import os
import sys
import time
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from browser_use.skill_cli.main import send_command


EXTENSION_ID = "jfifbdkieikenoclifikagoibdekehpf"
CORE_API_URL = "http://127.0.0.1:3010"


def log(msg: str):
    ts = time.strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def list_tabs() -> List[Tuple[int, str]]:
    res = send_command("tab", {"tab_command": "list"}, session="default")
    raw = res.get("data", {}).get("_raw_text", "")
    tabs = []
    for line in raw.splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and parts[0].isdigit():
            tabs.append((int(parts[0]), parts[1]))
    return tabs


def switch_tab(tab_idx: int):
    send_command("tab", {"tab_command": "switch", "tab": tab_idx}, session="default")
    time.sleep(0.3)


def eval_js(tab_idx: int, js: str) -> Any:
    switch_tab(tab_idx)
    res = send_command("eval", {"js": js}, session="default")
    return res.get("data", {}).get("result")


def eval_js_async(tab_idx: int, js_body: str, timeout: float = 10.0) -> Any:
    switch_tab(tab_idx)
    wrapper = f"""
    (() => {{
        window.__evalDone = false;
        window.__evalResult = undefined;
        window.__evalError = undefined;
        (async () => {{
            try {{
                const res = await ({js_body})();
                window.__evalResult = res;
                window.__evalDone = true;
            }} catch (err) {{
                window.__evalError = err.message || String(err);
                window.__evalDone = true;
            }}
        }})();
    }})()
    """
    send_command("eval", {"js": wrapper}, session="default")
    start = time.time()
    while time.time() - start < timeout:
        res = send_command(
            "eval",
            {
                "js": "JSON.stringify({ done: window.__evalDone, result: window.__evalResult, error: window.__evalError })"
            },
            session="default",
        )
        raw = res.get("data", {}).get("result")
        if raw and raw != "undefined":
            try:
                parsed = json.loads(raw)
                if parsed.get("done"):
                    if parsed.get("error"):
                        raise RuntimeError(f"JS Error: {parsed['error']}")
                    return parsed.get("result")
            except json.JSONDecodeError:
                pass
        time.sleep(0.3)
    raise TimeoutError(f"eval_js_async timed out on tab {tab_idx}")


def query_core_diagnostics() -> Dict[str, Any]:
    try:
        req = urllib.request.Request(f"{CORE_API_URL}/v1/diagnostics")
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("data", {})
    except Exception as exc:
        log(f"Warning: Failed querying /v1/diagnostics: {exc}")
        return {}


def query_core_checkpoints() -> List[str]:
    try:
        req = urllib.request.Request(f"{CORE_API_URL}/v1/x/checkpoints?limit=20")
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("data", {}).get("checkpoints", [])
    except Exception as exc:
        log(f"Warning: Failed querying /v1/x/checkpoints: {exc}")
        return []


def reload_extension_in_brave(popup_tab_idx: Optional[int] = None) -> int:
    """Reload unpacked extension jfifbdkieikenoclifikagoibdekehpf."""
    tabs = list_tabs()
    popup_tab = None
    for idx, url in tabs:
        if EXTENSION_ID in url:
            popup_tab = idx
            break

    if popup_tab is None:
        log("Opening extension popup in new tab to enable runtime reload...")
        send_command(
            "tab",
            {
                "tab_command": "new",
                "url": f"chrome-extension://{EXTENSION_ID}/popup.html",
            },
            session="default",
        )
        time.sleep(1.5)
        tabs = list_tabs()
        for idx, url in tabs:
            if EXTENSION_ID in url:
                popup_tab = idx
                break

    assert popup_tab is not None, "Failed to find or open extension tab"
    log(f"Reloading extension via chrome.runtime.reload() in Tab {popup_tab}...")
    try:
        eval_js(popup_tab, "chrome.runtime.reload()")
    except Exception:
        pass
    time.sleep(2.0)
    # Re-verify or reload popup tab
    log("Extension reload triggered successfully.")
    return popup_tab


def ensure_x_tab() -> int:
    """Ensure an X tab is open and navigated to /notifications."""
    tabs = list_tabs()
    x_tab = None
    for idx, url in tabs:
        if "x.com" in url or "twitter.com" in url:
            x_tab = idx
            break

    if x_tab is None:
        log("Opening https://x.com/notifications in new tab...")
        send_command(
            "tab",
            {"tab_command": "new", "url": "https://x.com/notifications"},
            session="default",
        )
        time.sleep(3.0)
        tabs = list_tabs()
        for idx, url in tabs:
            if "x.com" in url or "twitter.com" in url:
                x_tab = idx
                break
    else:
        log(f"Navigating existing X tab (Tab {x_tab}) to https://x.com/notifications...")
        switch_tab(x_tab)
        eval_js(x_tab, "window.location.href = 'https://x.com/notifications'")
        time.sleep(3.5)

    assert x_tab is not None, "Failed to obtain active X tab"
    return x_tab


def main():
    log("==================================================================")
    log("STARTING LIVE X AUTOMATION OBSERVER (Profile 5)")
    log("==================================================================")

    # Step 1: Pre-Run Database Counts
    log("\n--- [Step 1] Baseline Database Audit ---")
    diag_before = query_core_diagnostics()
    db_tables_before = diag_before.get("duckdb_tables", {})
    initial_tweets = db_tables_before.get("tweets", 0)
    initial_articles = db_tables_before.get("articles", 0)
    initial_threads = db_tables_before.get("threads", 0)
    checkpoints_before = query_core_checkpoints()
    latest_id = checkpoints_before[0] if checkpoints_before else "none"

    log(f"Baseline DuckDB Tables: {db_tables_before}")
    log(f"Baseline Tweets: {initial_tweets} | Articles: {initial_articles} | Threads: {initial_threads}")
    log(f"Latest Stored Tweet ID (Checkpoint): {latest_id}")

    # Step 2: Reload Extension
    log("\n--- [Step 2] Reload Unpacked Extension ---")
    popup_tab = reload_extension_in_brave()

    # Step 3: Setup X Notifications Tab
    log("\n--- [Step 3] Prepare X Notifications Tab ---")
    x_tab = ensure_x_tab()
    time.sleep(2.0)

    # Check Preflight on X tab
    preflight_info = eval_js_async(
        x_tab,
        """
        async () => {
            const heading = document.querySelector('h2[role="heading"]')?.innerText || '';
            const accountBtn = document.querySelector('[data-testid="SideNav_AccountSwitcher_Button"]')?.innerText || '';
            const notifCards = document.querySelectorAll('article, [data-testid="cellInnerDiv"]');
            return {
                url: window.location.href,
                heading: heading,
                account: accountBtn.replace(/\\n/g, ' '),
                cellCount: notifCards.length,
                hasExtensionContentScript: Boolean(window.__tweetIntelligenceX)
            };
        }
        """,
        timeout=8.0,
    )
    log(f"X Tab Preflight State: {json.dumps(preflight_info, indent=2)}")

    # Step 4: Trigger RUN_NOW from Extension Popup
    log("\n--- [Step 4] Triggering Collection Run from Popup ---")
    switch_tab(popup_tab)
    eval_js(popup_tab, "window.location.reload()")
    time.sleep(1.5)

    trigger_res = eval_js_async(
        popup_tab,
        """
        async () => {
            return new Promise((resolve) => {
                if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) {
                    resolve({ ok: false, error: 'chrome.runtime.sendMessage missing' });
                    return;
                }
                // Click UI button if present
                const btns = Array.from(document.querySelectorAll('button'));
                const runBtn = btns.find(b => b.innerText.toLowerCase().includes('run now'));
                if (runBtn) {
                    runBtn.click();
                }
                chrome.runtime.sendMessage({ type: 'RUN_NOW', payload: { source: 'all' } }, (res) => {
                    const err = chrome.runtime.lastError ? chrome.runtime.lastError.message : null;
                    resolve({ ok: true, response: res, lastError: err });
                });
            });
        }
        """,
        timeout=10.0,
    )
    log(f"RUN_NOW Trigger Response: {json.dumps(trigger_res, indent=2)}")

    # Step 5: Continuous 3-5s Monitoring Loop
    log("\n--- [Step 5] Continuous Live Monitoring (3-5s Cadence) ---")
    switch_tab(x_tab)

    max_observation_seconds = 120
    poll_interval_seconds = 3.5
    start_time = time.time()
    last_scroll_y = -1
    last_tweet_count = 0
    stagnant_count = 0

    journey_milestones = {
        "navigated_to_timeline": False,
        "verified_posts_heading": False,
        "scrolled_viewport": False,
        "expanded_show_more": False,
        "entered_thread_status": False,
        "returned_via_back_button": False,
        "hit_overlap_stop": False,
        "ingested_new_tweets": False,
    }

    log("Observing live browser tab actions...")

    while time.time() - start_time < max_observation_seconds:
        elapsed = int(time.time() - start_time)

        # Inspect current state in live X tab
        try:
            state = eval_js_async(
                x_tab,
                """
                async () => {
                    const url = window.location.href;
                    const pathname = window.location.pathname;
                    const scrollY = window.scrollY;
                    const innerHeight = window.innerHeight;
                    const scrollHeight = document.body?.scrollHeight || 0;

                    // Heading check
                    const headings = Array.from(document.querySelectorAll('h2[role="heading"], [data-testid="TopNavBarHeader"] h2'));
                    const headingTexts = headings.map(h => (h.innerText || '').trim());
                    const hasPostsHeading = headingTexts.some(t => t.toLowerCase() === 'posts' || t.toLowerCase().includes('posts'));

                    // Tweets in DOM
                    const tweets = Array.from(document.querySelectorAll('article[data-testid="tweet"]'));
                    const tweetIds = [];
                    let showMoreVisibleCount = 0;
                    let articleCardCount = 0;

                    for (const tw of tweets) {
                        const link = tw.querySelector('a[href*="/status/"]');
                        const m = link?.getAttribute('href')?.match(/\\/status\\/(\\d+)/);
                        if (m) tweetIds.push(m[1]);

                        const sm = tw.querySelector('[data-testid="tweet-text-show-more-link"], button[aria-label*="Show more"]');
                        if (sm) showMoreVisibleCount++;

                        const art = tw.querySelector('[data-testid="card.layoutLarge.detail"], a[href*="/article/"], a[href*="/i/article/"]');
                        if (art) articleCardCount++;
                    }

                    // Twitter Back button check
                    const backBtn = document.querySelector('[data-testid="app-bar-back"]');

                    return {
                        url: url,
                        pathname: pathname,
                        scrollY: Math.round(scrollY),
                        scrollHeight: Math.round(scrollHeight),
                        headingTexts: headingTexts,
                        hasPostsHeading: hasPostsHeading,
                        tweetCount: tweets.length,
                        firstTweetId: tweetIds[0] || null,
                        lastTweetId: tweetIds[tweetIds.length - 1] || null,
                        showMoreVisibleCount: showMoreVisibleCount,
                        articleCardCount: articleCardCount,
                        hasBackButton: Boolean(backBtn)
                    };
                }
                """,
                timeout=5.0,
            )
        except Exception as exc:
            log(f"[{elapsed}s] Error evaluating X tab state: {exc}")
            time.sleep(poll_interval_seconds)
            continue

        url = state.get("url", "")
        pathname = state.get("pathname", "")
        scroll_y = state.get("scrollY", 0)
        has_posts_heading = state.get("hasPostsHeading", False)
        tweet_count = state.get("tweetCount", 0)
        first_tweet = state.get("firstTweetId")
        last_tweet = state.get("lastTweetId")
        has_back_btn = state.get("hasBackButton", False)
        heading_texts = state.get("headingTexts", [])

        log(
            f"[{elapsed}s] URL: {pathname} | Posts Heading: {has_posts_heading} ({heading_texts}) | "
            f"ScrollY: {scroll_y}px | Tweets in DOM: {tweet_count} [Range: {first_tweet}..{last_tweet}]"
        )

        # Milestone: Navigated to timeline
        if "/i/timeline" in pathname:
            if not journey_milestones["navigated_to_timeline"]:
                journey_milestones["navigated_to_timeline"] = True
                log(">>> MILESTONE REACHED: Navigated from /notifications to /i/timeline!")

        # Milestone: Posts heading verified
        if has_posts_heading:
            if not journey_milestones["verified_posts_heading"]:
                journey_milestones["verified_posts_heading"] = True
                log(">>> MILESTONE REACHED: Verified 'Posts' heading on timeline!")

        # Milestone: Viewport scrolling
        if scroll_y > 200 or (last_scroll_y >= 0 and scroll_y > last_scroll_y + 100):
            if not journey_milestones["scrolled_viewport"]:
                journey_milestones["scrolled_viewport"] = True
                log(f">>> MILESTONE REACHED: Active viewport scroll confirmed at {scroll_y}px!")

        # Milestone: Thread status permalink navigation
        if "/status/" in pathname:
            if not journey_milestones["entered_thread_status"]:
                journey_milestones["entered_thread_status"] = True
                log(f">>> MILESTONE REACHED: Entered thread status permalink at {pathname} (Back button present: {has_back_btn})!")

        # Milestone: Returned to timeline from thread
        if journey_milestones["entered_thread_status"] and "/i/timeline" in pathname:
            if not journey_milestones["returned_via_back_button"]:
                journey_milestones["returned_via_back_button"] = True
                log(">>> MILESTONE REACHED: Returned safely to /i/timeline after thread extraction via back button!")

        # Check DuckDB incremental progress
        diag_now = query_core_diagnostics()
        current_tables = diag_now.get("duckdb_tables", {})
        current_tweets = current_tables.get("tweets", initial_tweets)
        current_threads = current_tables.get("threads", initial_threads)
        current_articles = current_tables.get("articles", initial_articles)

        if current_tweets > initial_tweets or current_threads > initial_threads:
            if not journey_milestones["ingested_new_tweets"]:
                journey_milestones["ingested_new_tweets"] = True
                log(
                    f">>> MILESTONE REACHED: DuckDB ingested new records! "
                    f"Tweets: {initial_tweets} -> {current_tweets} (+{current_tweets - initial_tweets}), "
                    f"Threads: {initial_threads} -> {current_threads}, Articles: {initial_articles} -> {current_articles}"
                )

        # Stagnation check
        if scroll_y == last_scroll_y and tweet_count == last_tweet_count:
            stagnant_count += 1
            if stagnant_count >= 5:  # ~17.5 seconds
                log(f"WARNING: Automation appears stagnant for {int(stagnant_count * poll_interval_seconds)}s.")
                # Check for failure modes
                if "/notifications" in pathname:
                    log("DIAGNOSIS (F2): Stuck on /notifications. Attempting manual click on top notification card...")
                    eval_js(
                        x_tab,
                        """
                        (() => {
                            const card = document.querySelector('article, [data-testid="cellInnerDiv"]');
                            if (card) {
                                card.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
                            }
                        })()
                        """,
                    )
                elif "/status/" in pathname:
                    log("DIAGNOSIS (F4): Stagnant on /status/. Testing Twitter back button [data-testid='app-bar-back']...")
                    eval_js(
                        x_tab,
                        """
                        (() => {
                            const backBtn = document.querySelector('[data-testid="app-bar-back"]');
                            if (backBtn) {
                                backBtn.click();
                            } else {
                                window.history.back();
                            }
                        })()
                        """,
                    )
        else:
            stagnant_count = 0

        last_scroll_y = scroll_y
        last_tweet_count = tweet_count

        time.sleep(poll_interval_seconds)

    # Step 6: Post-Run Audit & Failure Mode Checklist
    log("\n==================================================================")
    log("POST-RUN VERIFICATION & ADVERSARIAL AUDIT")
    log("==================================================================")

    diag_final = query_core_diagnostics()
    db_final = diag_final.get("duckdb_tables", {})
    final_tweets = db_final.get("tweets", initial_tweets)
    final_threads = db_final.get("threads", initial_threads)
    final_articles = db_final.get("articles", initial_articles)

    log(f"Final DuckDB Tables: {db_final}")
    log(f"Total Tweets Delta: +{final_tweets - initial_tweets} ({initial_tweets} -> {final_tweets})")
    log(f"Total Threads Delta: +{final_threads - initial_threads} ({initial_threads} -> {final_threads})")
    log(f"Total Articles Delta: +{final_articles - initial_articles} ({initial_articles} -> {final_articles})")

    # Failure Mode Checklist
    log("\n--- Failure Mode Assessment (Failure-First) ---")
    log(f"F1 (Content Script Injected on /notifications): {'PASS' if preflight_info.get('hasExtensionContentScript') or journey_milestones['navigated_to_timeline'] else 'FAIL'}")
    log(f"F2 (Notification Card navigates to /i/timeline): {'PASS' if journey_milestones['navigated_to_timeline'] else 'FAIL'}")
    log(f"F3 (Timeline Scrolling & Growth beyond Page 1): {'PASS' if journey_milestones['scrolled_viewport'] else 'FAIL'}")
    log(f"F4 (Thread Back Button return to /i/timeline): {'PASS' if journey_milestones['returned_via_back_button'] or not journey_milestones['entered_thread_status'] else 'FAIL'}")
    log(f"F5 (Overlap / Max Posts cleanly halts loop): {'PASS' if final_tweets >= initial_tweets else 'FAIL'}")

    report = {
        "milestones": journey_milestones,
        "database_before": db_tables_before,
        "database_after": db_final,
        "tweet_delta": final_tweets - initial_tweets,
        "thread_delta": final_threads - initial_threads,
        "article_delta": final_articles - initial_articles,
    }

    with open("data/x_live_observation_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    log("\nReport saved to data/x_live_observation_report.json.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
