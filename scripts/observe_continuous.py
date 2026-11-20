import json
import subprocess
import time
import urllib.request

CORE_API_URL = "http://127.0.0.1:3010"

def query_db():
    try:
        req = urllib.request.Request(f"{CORE_API_URL}/v1/diagnostics")
        with urllib.request.urlopen(req, timeout=3) as r:
            data = json.loads(r.read().decode("utf-8"))
            return data.get("data", {}).get("duckdb_tables", {})
    except Exception as e:
        return {"error": str(e)}

def eval_tab24():
    # Ensure switched to tab 24
    subprocess.run(['C:/Python314/python.exe', '-m', 'browser_use.skill_cli', '--session', 'default', 'tab', 'switch', '24'], capture_output=True)
    code = """(() => {
        const url = window.location.href;
        const pathname = window.location.pathname;
        const scrollY = Math.round(window.scrollY);
        const headings = Array.from(document.querySelectorAll('h2[role="heading"], h2')).map(h => (h.innerText || '').trim()).filter(Boolean);
        const hasPosts = headings.some(h => h.toLowerCase() === 'posts' || h.toLowerCase().includes('posts'));
        const tweetCount = document.querySelectorAll('article[data-testid="tweet"]').length;
        const backBtn = Boolean(document.querySelector('[data-testid="app-bar-back"]'));
        const tweetLinks = Array.from(document.querySelectorAll('article[data-testid="tweet"] a[href*="/status/"]'));
        const tweetIds = tweetLinks.map(a => {
            const m = a.getAttribute('href')?.match(/\\/status\\/(\\d+)/);
            return m ? m[1] : null;
        }).filter(Boolean);

        return JSON.stringify({
            url: url,
            pathname: pathname,
            scrollY: scrollY,
            hasPosts: hasPosts,
            headings: headings.slice(0, 3),
            tweetCount: tweetCount,
            firstTweet: tweetIds[0] || null,
            lastTweet: tweetIds[tweetIds.length - 1] || null,
            hasBackBtn: backBtn
        });
    })()"""
    cmd = ['C:/Python314/python.exe', '-m', 'browser_use.skill_cli', '--session', 'default', '--json', 'eval', code]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        d = json.loads(res.stdout)
        return json.loads(d.get("data", {}).get("result", "{}"))
    except Exception:
        return {"raw": res.stdout}

print("Starting continuous live observation on Tab 24 (45s)...", flush=True)
initial_db = query_db()
print(f"Initial DB: {initial_db}", flush=True)

observations = []
for i in range(15):
    t0 = time.time()
    state = eval_tab24()
    db = query_db()
    ts = time.strftime("%H:%M:%S")
    path = state.get("pathname", "")
    posts = state.get("hasPosts", False)
    scy = state.get("scrollY", 0)
    tw_cnt = state.get("tweetCount", 0)
    first_tw = state.get("firstTweet")
    last_tw = state.get("lastTweet")
    bb = state.get("hasBackBtn", False)
    h = state.get("headings", [])

    entry = {
        "time": ts,
        "step": i + 1,
        "path": path,
        "hasPosts": posts,
        "scrollY": scy,
        "tweetCount": tw_cnt,
        "firstTweet": first_tw,
        "lastTweet": last_tw,
        "hasBackBtn": bb,
        "headings": h,
        "db": db
    }
    observations.append(entry)
    print(f"[{ts} Step {i+1:02d}] Path: {path} | Posts: {posts} | ScrollY: {scy}px | Tweets: {tw_cnt} ({first_tw}..{last_tw}) | BackBtn: {bb} | DB Tweets: {db.get('tweets')}", flush=True)

    elapsed = time.time() - t0
    if elapsed < 3.0:
        time.sleep(3.0 - elapsed)

with open("data/live_tab24_continuous_evidence.json", "w", encoding="utf-8") as f:
    json.dump({"observations": observations}, f, indent=2)

print("\nContinuous observation complete. Evidence saved.", flush=True)
