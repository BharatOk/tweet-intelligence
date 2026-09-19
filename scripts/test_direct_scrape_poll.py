from browser_use.skill_cli.main import send_command
import json
import time

send_command('tab', {'tab_command': 'switch', 'tab': 27}, session='default')

eval_code = """
(async () => {
    try {
        const coord = window.__tweetIntelligenceX;
        if (!coord) {
            window.__evalResult = { error: "window.__tweetIntelligenceX missing" };
            return;
        }
        window.__evalResult = { running: true };
        const res = await coord.executeTimelineScrape(document, { runId: "test_run_manual_1" });
        window.__evalResult = { done: true, result: res };
    } catch (err) {
        window.__evalResult = { error: err.message, stack: err.stack };
    }
})()
"""
send_command('eval', {'js': eval_code}, session='default')

for i in range(15):
    time.sleep(2)
    res = send_command('eval', {'js': 'JSON.stringify(window.__evalResult)'}, session='default')
    val = res.get("data", {}).get("result")
    print(f"[{i*2}s] Poll:", val)
    if val and "done" in val:
        break
