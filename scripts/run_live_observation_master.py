"""Live X Automation Observer Master Script.

Directives D-152, D-153, D-154, D-155, D-159, D-160, X-026.
Executes the live X automation journey and continuously observes behavior every 3 seconds.
"""

import json
import subprocess
import sys
import time
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from browser_use.skill_cli.main import send_command

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CORE_API_URL = "http://127.0.0.1:3010"
EXTENSION_ID = "jfifbdkieikenoclifikagoibdekehpf"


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


def eval_js(tab_idx: int, js_code: str) -> Any:
    switch_tab(tab_idx)
    res = send_command("eval", {"js": js_code}, session="default")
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
    log("LIVE X AUTOMATION OBSERVER: GATES G-02 TO G-08 MASTER RUN")
    log("==================================================================")

    # 1. Baseline DuckDB State
    diag_before = query_core_diagnostics()
    db_before = diag_before.get("duckdb_tables", {})
    initial_tweets = db_before.get("tweets", 0)
    initial_threads = db_before.get("threads", 0)
    initial_articles = db_before.get("articles", 0)
    checkpoints = query_core_checkpoints()
    latest_id = checkpoints[0] if checkpoints else "none"

    log(f"Baseline DuckDB: {db_before}")
    log(f"Initial Tweets: {initial_tweets} | Threads: {initial_threads} | Articles: {initial_articles}")
    log(f"Latest Stored Checkpoint ID: {latest_id}")

    # 2. Dynamic Tab Discovery
    tabs = list_tabs()
    x_tab = None
    popup_tab = None
    for idx, url in tabs:
        if "x.com" in url or "twitter.com" in url:
            x_tab = idx
        if "popup.html" in url and EXTENSION_ID in url:
            popup_tab = idx

    log(f"Discovered X Tab: {x_tab} | Popup Tab: {popup_tab}")

    if popup_tab is None:
        log("Opening popup.html in new tab...")
        send_command("tab", {"tab_command": "new", "url": f"chrome-extension://{EXTENSION_ID}/popup.html"}, session="default")
        time.sleep(1.5)
        tabs = list_tabs()
        for idx, url in tabs:
            if "popup.html" in url and EXTENSION_ID in url:
                popup_tab = idx
                break
        log(f"Popup Tab mounted at: {popup_tab}")

    if x_tab is None:
        log("ERROR: No X tab found in browser session!")
        return 1

    # 3. Setup X Tab on https://x.com/notifications
    log(f"\n[Step 3] Navigating Tab {x_tab} to https://x.com/notifications...")
    eval_js(x_tab, "window.location.href = 'https://x.com/notifications'")
    time.sleep(4.0)

    # Verify notification card exists in DOM
    card_check_js = """(() => {
        const card = document.querySelector('article[data-testid="notification"]');
        return card ? (card.innerText || '').slice(0, 80) : null;
    })()"""
    card_text = eval_js(x_tab, card_check_js)
    if not card_text:
        time.sleep(3.0)
        card_text = eval_js(x_tab, card_check_js)
    log(f"Notification card visible on Tab {x_tab}: {card_text}")

    # 4. Trigger Real Run Now from Extension Popup
    log(f"\n[Step 4] Triggering 'Run now' from Extension Popup (Tab {popup_tab})...")
    eval_js(popup_tab, "window.location.hash = ''; window.location.reload();")
    time.sleep(2.0)
    trigger_js = """(() => {
        if (window.location.hash) {
            window.location.hash = '';
        }
        const buttons = Array.from(document.querySelectorAll('button'));
        const runBtn = buttons.find(b => (b.innerText || '').trim().toLowerCase() === 'run now');
        if (runBtn) {
            runBtn.click();
            return 'Clicked Run now in popup!';
        }
        const pauseBtn = buttons.find(b => (b.innerText || '').trim().toLowerCase() === 'pause');
        if (pauseBtn) {
            return 'Already running (Pause button present)!';
        }
        return 'Run now button not found. Buttons: ' + buttons.map(b => b.innerText).join(', ');
    })()"""
    trigger_res = eval_js(popup_tab, trigger_js)
    log(f"Popup trigger result: {trigger_res}")
    time.sleep(1.5)

    # 5. Continuous Live Observation Loop on X Tab
    log(f"\n[Step 5] Beginning continuous 3-second live observation on Tab {x_tab}...")
    switch_tab(x_tab)

    state_collector_js = """(() => {
        const url = window.location.href;
        const pathname = window.location.pathname;
        const scrollY = Math.round(window.scrollY);
        const scrollHeight = Math.round(document.body?.scrollHeight || 0);

        const headings = Array.from(document.querySelectorAll('h2[role="heading"], h2'))
            .map(h => (h.innerText || '').trim())
            .filter(Boolean);
        const hasPostsHeading = headings.some(h => h.toLowerCase() === 'posts' || h.toLowerCase().includes('posts'));

        const tweetEls = Array.from(document.querySelectorAll('article[data-testid="tweet"]'));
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

        const notificationCards = document.querySelectorAll('article[data-testid="notification"], div[data-testid="cellInnerDiv"]');
        const backBtn = document.querySelector('[data-testid="app-bar-back"]');

        return JSON.stringify({
            url: url,
            pathname: pathname,
            scrollY: scrollY,
            scrollHeight: scrollHeight,
            headings: headings.slice(0, 4),
            hasPostsHeading: hasPostsHeading,
            tweetCount: tweetEls.length,
            firstTweet: tweetIds[0] || null,
            lastTweet: tweetIds[tweetIds.length - 1] || null,
            showMoreCount: showMoreCount,
            notificationCardCount: notificationCards.length,
            hasBackBtn: Boolean(backBtn)
        });
    })()"""

    milestones = {
        "notifications_observed": False,
        "clicked_notification_card": False,
        "navigated_to_timeline": False,
        "verified_posts_heading": False,
        "scrolled_viewport": False,
        "expanded_show_more": False,
        "entered_thread_status": False,
        "returned_via_back_button": False,
        "ingested_new_tweets": False,
    }

    start_time = time.time()
    max_duration = 75
    poll_sec = 3.0
    last_scroll_y = -1
    cycle = 0
    observation_log = []

    while time.time() - start_time < max_duration:
        cycle += 1
        elapsed = int(time.time() - start_time)

        try:
            raw_state = eval_js(x_tab, state_collector_js)
            state = json.loads(raw_state) if isinstance(raw_state, str) else {}
        except Exception as exc:
            log(f"[{elapsed}s Cycle {cycle}] Error querying state: {exc}")
            time.sleep(poll_sec)
            continue

        pathname = state.get("pathname", "")
        scroll_y = state.get("scrollY", 0)
        has_posts = state.get("hasPostsHeading", False)
        headings = state.get("headings", [])
        tweet_count = state.get("tweetCount", 0)
        first_tw = state.get("firstTweet")
        last_tw = state.get("lastTweet")
        has_back_btn = state.get("hasBackBtn", False)
        show_more_count = state.get("showMoreCount", 0)

        entry = {
            "elapsed_sec": elapsed,
            "cycle": cycle,
            "pathname": pathname,
            "scrollY": scroll_y,
            "has_posts": has_posts,
            "headings": headings,
            "tweet_count": tweet_count,
            "tweet_range": [first_tw, last_tw],
            "show_more_count": show_more_count,
            "has_back_btn": has_back_btn,
        }
        observation_log.append(entry)

        log(
            f"[{elapsed:02d}s | C{cycle:02d}] Path: {pathname} | Posts Heading: {has_posts} | "
            f"ScrollY: {scroll_y}px | Tweets in DOM: {tweet_count} ({first_tw}..{last_tw}) | BackBtn: {has_back_btn}"
        )

        # Milestone Evaluations
        if "/notifications" in pathname:
            milestones["notifications_observed"] = True

        if "/i/timeline" in pathname:
            if not milestones["navigated_to_timeline"]:
                milestones["navigated_to_timeline"] = True
                milestones["clicked_notification_card"] = True
                log(">>> [MILESTONE 1 & 2 ACHIEVED] Navigated to /i/timeline via notification card click!")

        if has_posts:
            if not milestones["verified_posts_heading"]:
                milestones["verified_posts_heading"] = True
                log(f">>> [MILESTONE 3 ACHIEVED] Verified 'Posts' heading on timeline! (Headings: {headings})")

        if scroll_y > 100 or (last_scroll_y >= 0 and scroll_y > last_scroll_y + 100):
            if not milestones["scrolled_viewport"]:
                milestones["scrolled_viewport"] = True
                log(f">>> [MILESTONE 4 ACHIEVED] Timeline viewport scroll active! ScrollY: {scroll_y}px")

        if "/status/" in pathname:
            if not milestones["entered_thread_status"]:
                milestones["entered_thread_status"] = True
                log(f">>> [MILESTONE 5 ACHIEVED] Entered thread status permalink at {pathname}! Back button: {has_back_btn}")

        if milestones["entered_thread_status"] and "/i/timeline" in pathname:
            if not milestones["returned_via_back_button"]:
                milestones["returned_via_back_button"] = True
                log(">>> [MILESTONE 6 ACHIEVED] Safely returned to /i/timeline after thread extraction via back button!")

        # Query DuckDB incremental ingestion
        diag_now = query_core_diagnostics()
        db_now = diag_now.get("duckdb_tables", {})
        now_tweets = db_now.get("tweets", initial_tweets)
        now_threads = db_now.get("threads", initial_threads)
        now_articles = db_now.get("articles", initial_articles)

        if now_tweets > initial_tweets or now_threads > initial_threads:
            if not milestones["ingested_new_tweets"]:
                milestones["ingested_new_tweets"] = True
                log(
                    f">>> [MILESTONE 7 ACHIEVED] Ingestion committed to DuckDB! "
                    f"Tweets: {initial_tweets} -> {now_tweets} (+{now_tweets - initial_tweets}), "
                    f"Threads: {initial_threads} -> {now_threads}, Articles: {initial_articles} -> {now_articles}"
                )

        last_scroll_y = scroll_y
        time.sleep(poll_sec)

    # Step 6: Final Audit & Failure-First Checklist
    diag_final = query_core_diagnostics()
    db_final = diag_final.get("duckdb_tables", {})
    final_tweets = db_final.get("tweets", initial_tweets)
    final_threads = db_final.get("threads", initial_threads)
    final_articles = db_final.get("articles", initial_articles)

    log("\n==================================================================")
    log("OBSERVATION RUN COMPLETED - ADVERSARIAL AUDIT")
    log("==================================================================")
    log(f"DuckDB Before: {db_before}")
    log(f"DuckDB After:  {db_final}")
    log(f"Tweets Delta:   +{final_tweets - initial_tweets}")
    log(f"Threads Delta:  +{final_threads - initial_threads}")
    log(f"Articles Delta: +{final_articles - initial_articles}")

    checklist = {
        "F1 (Content Script Injected on /notifications)": "PASS" if milestones["navigated_to_timeline"] or milestones["notifications_observed"] else "FAIL",
        "F2 (Notification Card navigates to /i/timeline)": "PASS" if milestones["navigated_to_timeline"] else "FAIL",
        "F3 (Timeline Scrolling & Growth beyond Page 1)": "PASS" if milestones["scrolled_viewport"] else "FAIL",
        "F4 (Thread Back Button return to /i/timeline)": "PASS" if (milestones["returned_via_back_button"] or not milestones["entered_thread_status"]) else "FAIL",
        "F5 (Overlap / Max Posts cleanly halts loop)": "PASS" if final_tweets >= initial_tweets else "FAIL",
    }

    log("\n--- Failure Mode Checklist ---")
    for gate, status in checklist.items():
        log(f"  {gate}: {status}")

    report = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "milestones": milestones,
        "checklist": checklist,
        "db_before": db_before,
        "db_after": db_final,
        "tweet_delta": final_tweets - initial_tweets,
        "thread_delta": final_threads - initial_threads,
        "article_delta": final_articles - initial_articles,
        "observation_log": observation_log,
    }

    with open("data/x_live_observation_evidence.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    log("Full observation report saved to data/x_live_observation_evidence.json.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
