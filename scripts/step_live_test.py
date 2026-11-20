import json
import time
import urllib.request
from browser_use.skill_cli.main import send_command

CORE_URL = "http://127.0.0.1:3010"
EXTENSION_ID = "jfifbdkieikenoclifikagoibdekehpf"

def get_diag():
    try:
        req = urllib.request.Request(f"{CORE_URL}/v1/diagnostics")
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8")).get("data", {})
    except Exception as e:
        return {"error": str(e)}

print("=== [1] BASELINE DUCKDB AUDIT ===")
diag0 = get_diag()
print("Initial tables:", diag0.get("duckdb_tables", {}))
init_tweets = diag0.get("duckdb_tables", {}).get("tweets", 0)

print("\n=== [2] SETUP X TAB ON NOTIFICATIONS ===")
send_command("tab", {"tab_command": "switch", "tab": 25}, session="default")
send_command("eval", {"js": "window.location.href = 'https://x.com/notifications'"}, session="default")
time.sleep(4.0)

curr_url = send_command("eval", {"js": "window.location.href"}, session="default").get("data", {}).get("result")
print(f"Tab 25 URL: {curr_url}")

print("\n=== [3] TRIGGER EXTENSION COLLECTION ===")
send_command("tab", {"tab_command": "switch", "tab": 26}, session="default")
trigger_js = """
(() => {
    return new Promise((resolve) => {
        chrome.runtime.sendMessage({ type: 'RUN_NOW', payload: { source: 'x' } }, (res) => {
            resolve({ res: res, err: chrome.runtime.lastError?.message });
        });
    });
})()
"""
eval_call = f"(async () => {{ window.__r = await ({trigger_js}); }})()"
send_command("eval", {"js": eval_call}, session="default")
time.sleep(1.0)
trig_res = send_command("eval", {"js": "JSON.stringify(window.__r)"}, session="default").get("data", {}).get("result")
print(f"Trigger response: {trig_res}")

print("\n=== [4] SWITCH TO TAB 25 AND OBSERVE AUTOMATION (30 SECONDS) ===")
send_command("tab", {"tab_command": "switch", "tab": 25}, session="default")

for sec in range(1, 31):
    time.sleep(1.0)
    if sec % 3 == 0:
        info_js = """
        (() => {
            const path = window.location.pathname;
            const scrollY = Math.round(window.scrollY);
            const headings = Array.from(document.querySelectorAll('h2')).map(h => (h.innerText || '').trim()).filter(Boolean);
            const tweetEls = document.querySelectorAll('article[data-testid="tweet"]');
            const links = Array.from(document.querySelectorAll('a[href*="/status/"]')).map(a => a.getAttribute('href'));
            return {
                path: path,
                scrollY: scrollY,
                headings: headings.slice(0, 3),
                tweetCount: tweetEls.length,
                linksCount: links.length
            };
        })()
        """
        st = send_command("eval", {"js": info_js}, session="default").get("data", {}).get("result", {})
        print(f"[{sec}s] Route: {st.get('path')} | Heading: {st.get('headings')} | ScrollY: {st.get('scrollY')}px | Tweets: {st.get('tweetCount')}")

print("\n=== [5] POST-RUN DUCKDB AUDIT ===")
diag1 = get_diag()
final_tables = diag1.get("duckdb_tables", {})
print("Final tables:", final_tables)
final_tweets = final_tables.get("tweets", init_tweets)
print(f"Tweets Delta: +{final_tweets - init_tweets} ({init_tweets} -> {final_tweets})")
