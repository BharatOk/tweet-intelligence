"""Full live observation runner for X collection journey in Brave Profile 5.
"""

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


def main():
    log("==================================================================")
    log("LIVE X AUTOMATION OBSERVER: FULL REAL BRAVE JOURNEY")
    log("==================================================================")

    # 1. Baseline DB state
    diag_before = query_core_diagnostics()
    tables_before = diag_before.get("duckdb_tables", {})
    initial_tweets = tables_before.get("tweets", 0)
    initial_threads = tables_before.get("threads", 0)
    initial_articles = tables_before.get("articles", 0)
    checkpoints = query_core_checkpoints()
    latest_id = checkpoints[0] if checkpoints else "none"

    log(f"Baseline DuckDB: {tables_before}")
    log(f"Initial Tweets: {initial_tweets} | Threads: {initial_threads} | Articles: {initial_articles}")
    log(f"Latest Stored Tweet Checkpoint ID: {latest_id}")

    # 2. Prepare X Tab
    tabs = list_tabs()
    x_tab = next((idx for idx, url in tabs if "x.com" in url or "twitter.com" in url), None)
    if x_tab is None:
        log("Opening https://x.com/notifications in new tab...")
        send_command("tab", {"tab_command": "new", "url": "https://x.com/notifications"}, session="default")
        time.sleep(3.0)
        tabs = list_tabs()
        x_tab = next(idx for idx, url in tabs if "x.com" in url or "twitter.com" in url)
    else:
        log(f"Navigating Tab {x_tab} to https://x.com/notifications...")
        switch_tab(x_tab)
        eval_js(x_tab, "window.location.href = 'https://x.com/notifications'")
        time.sleep(4.0)

    # 3. Prepare fresh popup tab
    tabs = list_tabs()
    popup_tab = next((idx for idx, url in tabs if EXTENSION_ID in url), None)
    if popup_tab is not None:
        log(f"Refreshing extension tab {popup_tab}...")
        switch_tab(popup_tab)
        eval_js(popup_tab, "window.location.reload()")
        time.sleep(1.5)
    else:
        log("Opening extension popup in new tab...")
        send_command("tab", {"tab_command": "new", "url": f"chrome-extension://{EXTENSION_ID}/popup.html"}, session="default")
        time.sleep(2.0)
        tabs = list_tabs()
        popup_tab = next(idx for idx, url in tabs if EXTENSION_ID in url)

    log(f"Popup ready at Tab {popup_tab}. Triggering RUN_NOW...")
    switch_tab(popup_tab)

    trigger_js = """
    (() => {
        return new Promise((resolve) => {
            if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) {
                resolve({ ok: false, error: 'chrome.runtime.sendMessage missing' });
                return;
            }
            chrome.runtime.sendMessage({ type: 'RUN_NOW', payload: { source: 'all' } }, (resp) => {
                const err = chrome.runtime.lastError ? chrome.runtime.lastError.message : null;
                resolve({ ok: true, response: resp, lastError: err });
            });
        });
    })()
    """
    eval_js(popup_tab, f"(async () => {{ window.__runRes = await ({trigger_js}); }})()")
    time.sleep(1.5)
    run_res_str = eval_js(popup_tab, "JSON.stringify(window.__runRes)")
    log(f"RUN_NOW Trigger Response: {run_res_str}")

    # 4. Switch to X Tab and begin live monitoring loop
    switch_tab(x_tab)
    log(f"\n--- Switched to X Tab {x_tab} for Continuous Monitoring (3-5s Cadence) ---")

    journey = {
        "notifications_loaded": False,
        "navigated_to_timeline": False,
        "verified_posts_heading": False,
        "scrolled_viewport": False,
        "expanded_show_more": False,
        "entered_thread_status": False,
        "returned_via_back_button": False,
        "hit_overlap_stop": False,
        "ingested_new_tweets": False,
    }

    start_time = time.time()
    max_duration = 90
    poll_sec = 3.0
    last_scroll_y = -1
    last_tweet_count = 0
    stagnant_sec = 0

    while time.time() - start_time < max_duration:
        elapsed = int(time.time() - start_time)

        # Evaluate tab state
        state_js = """
        (() => {
            const url = window.location.href;
            const pathname = window.location.pathname;
            const scrollY = window.scrollY;
            const scrollHeight = document.body?.scrollHeight || 0;

            const headings = Array.from(document.querySelectorAll('h2[role="heading"], h2')).map(h => (h.innerText || '').trim());
            const hasPosts = headings.some(t => t.toLowerCase() === 'posts' || t.toLowerCase().includes('posts'));

            const tweetEls = Array.from(document.querySelectorAll('article[data-testid="tweet"]'));
            const notifEls = Array.from(document.querySelectorAll('article[data-testid="notification"], [data-testid="cellInnerDiv"]'));

            const tweetIds = [];
            let showMoreCount = 0;
            for (const tw of tweetEls) {
                const link = tw.querySelector('a[href*="/status/"]');
                const m = link?.getAttribute('href')?.match(/\\/status\\/(\\d+)/);
                if (m) tweetIds.push(m[1]);
                if (tw.querySelector('[data-testid="tweet-text-show-more-link"], button[aria-label*="Show more"]')) {
                    showMoreCount++;
                }
            }

            const backBtn = document.querySelector('[data-testid="app-bar-back"]');

            return {
                url: url,
                pathname: pathname,
                scrollY: Math.round(scrollY),
                scrollHeight: Math.round(scrollHeight),
                hasPosts: hasPosts,
                headings: headings.slice(0, 4),
                tweetCount: tweetEls.length,
                notifCount: notifEls.length,
                firstTweet: tweetIds[0] || null,
                lastTweet: tweetIds[tweetIds.length - 1] || null,
                showMoreCount: showMoreCount,
                hasBackBtn: Boolean(backBtn)
            };
        })()
        """
        raw_state = eval_js(x_tab, state_js)
        if isinstance(raw_state, str):
            try:
                state = json.loads(raw_state)
            except Exception:
                state = {}
        elif isinstance(raw_state, dict):
            state = raw_state
        else:
            state = {}

        pathname = state.get("pathname", "")
        scroll_y = state.get("scrollY", 0)
        has_posts = state.get("hasPosts", False)
        headings = state.get("headings", [])
        tweet_count = state.get("tweetCount", 0)
        first_tw = state.get("firstTweet")
        last_tw = state.get("lastTweet")
        has_back_btn = state.get("hasBackBtn", False)

        log(
            f"[{elapsed}s] Route: {pathname} | Posts Heading: {has_posts} | "
            f"ScrollY: {scroll_y}px | Tweets in DOM: {tweet_count} ({first_tw}..{last_tw}) | BackBtn: {has_back_btn}"
        )

        # Milestone checks
        if "/notifications" in pathname:
            journey["notifications_loaded"] = True

        if "/i/timeline" in pathname:
            if not journey["navigated_to_timeline"]:
                journey["navigated_to_timeline"] = True
                log(">>> MILESTONE 1: Navigated to /i/timeline!")

        if has_posts:
            if not journey["verified_posts_heading"]:
                journey["verified_posts_heading"] = True
                log(">>> MILESTONE 2: Verified 'Posts' heading!")

        if scroll_y > 100 or (last_scroll_y >= 0 and scroll_y > last_scroll_y + 50):
            if not journey["scrolled_viewport"]:
                journey["scrolled_viewport"] = True
                log(f">>> MILESTONE 3: Viewport scrolled down to {scroll_y}px!")

        if "/status/" in pathname:
            if not journey["entered_thread_status"]:
                journey["entered_thread_status"] = True
                log(f">>> MILESTONE 4: Entered thread status page at {pathname}!")

        if journey["entered_thread_status"] and "/i/timeline" in pathname:
            if not journey["returned_via_back_button"]:
                journey["returned_via_back_button"] = True
                log(">>> MILESTONE 5: Returned via back button to /i/timeline!")

        # Check DuckDB delta
        diag_now = query_core_diagnostics()
        now_tables = diag_now.get("duckdb_tables", {})
        now_tweets = now_tables.get("tweets", initial_tweets)
        now_threads = now_tables.get("threads", initial_threads)
        now_articles = now_tables.get("articles", initial_articles)

        if now_tweets > initial_tweets or now_threads > initial_threads:
            if not journey["ingested_new_tweets"]:
                journey["ingested_new_tweets"] = True
                log(
                    f">>> MILESTONE 6: Ingestion verified in DuckDB! "
                    f"Tweets: {initial_tweets} -> {now_tweets} (+{now_tweets - initial_tweets}), "
                    f"Threads: {initial_threads} -> {now_threads}, Articles: {initial_articles} -> {now_articles}"
                )

        # Stagnation detection & intervention
        if scroll_y == last_scroll_y and tweet_count == last_tweet_count:
            stagnant_sec += poll_sec
            if stagnant_sec >= 15:
                log(f"WARNING: Stagnant for {stagnant_sec:.0f}s on {pathname}.")
                if "/notifications" in pathname:
                    log("Diagnosing F2 (Stuck on /notifications). Executing notification click directly via DOM...")
                    eval_js(
                        x_tab,
                        """
                        (() => {
                            const card = document.querySelector('article[data-testid="notification"]');
                            if (card) card.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window }));
                        })()
                        """,
                    )
                elif "/status/" in pathname:
                    log("Diagnosing F4 (Stuck on /status/). Clicking Twitter back button [data-testid='app-bar-back']...")
                    eval_js(
                        x_tab,
                        """
                        (() => {
                            const btn = document.querySelector('[data-testid="app-bar-back"]');
                            if (btn) btn.click();
                            else window.history.back();
                        })()
                        """,
                    )
                elif "/i/timeline" in pathname:
                    log("Diagnosing F3 (Timeline scroll). Advancing viewport scrollBy 800px...")
                    eval_js(x_tab, "window.scrollBy({ top: 800, behavior: 'smooth' })")
                stagnant_sec = 0
        else:
            stagnant_sec = 0

        last_scroll_y = scroll_y
        last_tweet_count = tweet_count
        time.sleep(poll_sec)

    # 5. Final audit
    diag_final = query_core_diagnostics()
    final_tables = diag_final.get("duckdb_tables", {})
    final_tweets = final_tables.get("tweets", initial_tweets)
    final_threads = final_tables.get("threads", initial_threads)
    final_articles = final_tables.get("articles", initial_articles)

    log("\n==================================================================")
    log("OBSERVATION RUN COMPLETED")
    log("==================================================================")
    log(f"Final DuckDB Tables: {final_tables}")
    log(f"Tweet Delta: +{final_tweets - initial_tweets} ({initial_tweets} -> {final_tweets})")
    log(f"Thread Delta: +{final_threads - initial_threads} ({initial_threads} -> {final_threads})")
    log(f"Article Delta: +{final_articles - initial_articles} ({initial_articles} -> {final_articles})")
    log(f"Milestones Achieved: {json.dumps(journey, indent=2)}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
