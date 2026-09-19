from browser_use.skill_cli.main import send_command
import json
import time

send_command('tab', {'tab_command': 'switch', 'tab': 27}, session='default')

js = """(async () => {
    try {
        const coord = window.__tweetIntelligenceX;
        if (!coord) return { error: "window.__tweetIntelligenceX missing" };
        
        // Let's run executeTimelineScrape
        const res = await coord.executeTimelineScrape(document, { runId: "test_run_manual_1" });
        return { success: true, result: res };
    } catch (err) {
        return { error: err.message, stack: err.stack };
    }
})()"""
res = send_command('eval', {'js': js}, session='default')
print("Execution result:", json.dumps(res, indent=2))
