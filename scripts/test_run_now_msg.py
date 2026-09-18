#!/usr/bin/env python3
import time
import json
from browser_use.skill_cli.main import send_command

def eval_js(js_code: str, timeout_sec: float = 5.0):
    wrapper = f"""
    (async () => {{
        try {{
            window.__evalResult = await ({js_code})();
        }} catch (err) {{
            window.__evalResult = {{ __error: err.message, __stack: err.stack }};
        }}
    }})()
    """
    send_command("eval", {"js": wrapper}, session="default")
    start = time.time()
    while time.time() - start < timeout_sec:
        res = send_command("eval", {"js": "JSON.stringify(window.__evalResult)"}, session="default")
        raw = res.get("data", {}).get("result")
        if raw and raw != "undefined":
            return json.loads(raw)
        time.sleep(0.2)
    raise TimeoutError("Timed out waiting for JS result")

def main():
    send_command("tab", {"tab_command": "switch", "tab": 26}, session="default")
    time.sleep(1)

    js = """
    async () => {
        return new Promise((resolve) => {
            if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) {
                resolve({ error: "chrome.runtime.sendMessage unavailable" });
                return;
            }
            chrome.runtime.sendMessage({ type: 'RUN_NOW', payload: { source: 'all' } }, (resp) => {
                const lastError = chrome.runtime.lastError ? chrome.runtime.lastError.message : null;
                resolve({
                    response: resp,
                    lastError: lastError
                });
            });
        });
    }
    """
    res = eval_js(js)
    print("RUN_NOW message result:", json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
