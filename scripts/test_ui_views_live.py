import time
import json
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

def eval_js(tab_idx: int, js: str):
    send_command("tab", {"tab_command": "switch", "tab": tab_idx}, session="default")
    time.sleep(0.5)
    res = send_command("eval", {"js": js}, session="default")
    return res.get("data", {}).get("result")

def run_tests():
    results = {}
    print("--- 1. Testing Popup View (TC-POPUP-01, TC-POPUP-02) ---")
    send_command("tab", {"tab_command": "new", "url": "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/popup.html"}, session="default")
    time.sleep(2)
    tabs = get_tabs()
    popup_tab = next(idx for idx, url in tabs if "popup.html" in url)

    # Wait for React to mount and fetch status
    time.sleep(2)
    popup_js = """(() => {
        const bodyText = document.body.innerText;
        const itemsCapturedMatch = bodyText.match(/Items captured:\s*([\d,]+)/);
        const lastCompleteMatch = bodyText.match(/Last complete:\s*([^\n]+)/);
        const nextDueMatch = bodyText.match(/Next due:\s*([^\n]+)/);
        const newSavedMatch = bodyText.match(/([\d,]+)\s*\n\s*New saved/);
        
        return {
            title: document.title,
            bodySnippet: bodyText.slice(0, 300),
            itemsCaptured: itemsCapturedMatch ? itemsCapturedMatch[1] : null,
            lastComplete: lastCompleteMatch ? lastCompleteMatch[1] : null,
            nextDue: nextDueMatch ? nextDueMatch[1] : null,
            newSaved: newSavedMatch ? newSavedMatch[1] : null,
            hasRunNowBtn: bodyText.toLowerCase().includes('run now'),
            hasChannelsTab: bodyText.includes('Channels')
        };
    })()"""
    popup_data = eval_js(popup_tab, popup_js)
    results["TC-POPUP-01"] = popup_data
    print("Popup Evaluation:", json.dumps(popup_data, indent=2))

    print("\n--- 2. Testing Full App Views (TC-APP-01 through TC-APP-05) ---")
    send_command("tab", {"tab_command": "new", "url": "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/app.html#/overview"}, session="default")
    time.sleep(2)
    tabs = get_tabs()
    app_tab = next(idx for idx, url in tabs if "app.html" in url)

    # TC-APP-01: Overview
    time.sleep(2)
    app_overview_js = """(() => {
        const text = document.body.innerText;
        return {
            hash: window.location.hash,
            hasOverviewHeader: text.includes('Overview') || text.includes('Ready') || text.includes('System status'),
            nextDue: text.match(/Next due:\s*([^\n]+)/)?.[1] || null,
            sourcesRendered: text.includes('X (Twitter)') && text.includes('YouTube Channels'),
            newSaved: text.match(/([\d,]+)\s*\n\s*New saved/)?.[1] || null
        };
    })()"""
    results["TC-APP-01"] = eval_js(app_tab, app_overview_js)
    print("App Overview:", json.dumps(results["TC-APP-01"], indent=2))

    # TC-APP-03: Library View
    eval_js(app_tab, "window.location.hash = '#/library'")
    time.sleep(2)
    library_js = """(() => {
        const text = document.body.innerText;
        const cards = Array.from(document.querySelectorAll('.ti-card, [role=\"region\"], .library-item, article'));
        const paragraphs = Array.from(document.querySelectorAll('p')).map(p => p.innerText.trim()).filter(Boolean);
        return {
            hash: window.location.hash,
            totalTextLength: text.length,
            hasTabs: text.includes('All') && text.includes('Tweets') && text.includes('YouTube'),
            hasSearchInput: !!document.querySelector('input[placeholder*=\"Search\" i], input[type=\"search\"]'),
            snippetsCount: paragraphs.length,
            sampleSnippets: paragraphs.slice(0, 4)
        };
    })()"""
    results["TC-APP-03"] = eval_js(app_tab, library_js)
    print("Library View:", json.dumps(results["TC-APP-03"], indent=2))

    # TC-APP-02: Channels View
    eval_js(app_tab, "window.location.hash = '#/channels'")
    time.sleep(2)
    channels_js = """(() => {
        const text = document.body.innerText;
        return {
            hash: window.location.hash,
            hasChannelHeader: text.includes('Channel') || text.includes('Tracked'),
            hasAddInput: !!document.querySelector('input'),
            channelListings: text.includes('@hubermanlab') || text.includes('Huberman')
        };
    })()"""
    results["TC-APP-02"] = eval_js(app_tab, channels_js)
    print("Channels View:", json.dumps(results["TC-APP-02"], indent=2))

    # TC-APP-04: Settings View
    eval_js(app_tab, "window.location.hash = '#/settings'")
    time.sleep(2)
    settings_js = """(() => {
        const text = document.body.innerText;
        const inputs = Array.from(document.querySelectorAll('input')).map(i => ({ name: i.name, val: i.value }));
        return {
            hash: window.location.hash,
            hasSettingsHeader: text.includes('Settings'),
            inputsFound: inputs
        };
    })()"""
    results["TC-APP-04"] = eval_js(app_tab, settings_js)
    print("Settings View:", json.dumps(results["TC-APP-04"], indent=2))

    # TC-APP-05: Diagnostics View
    eval_js(app_tab, "window.location.hash = '#/diagnostics'")
    time.sleep(2)
    diag_js = """(() => {
        const text = document.body.innerText;
        return {
            hash: window.location.hash,
            hasDiagnosticsHeader: text.includes('Diagnostics'),
            duckdbStatus: text.includes('connected') || text.includes('DuckDB'),
            hasExportBtn: text.includes('Export')
        };
    })()"""
    results["TC-APP-05"] = eval_js(app_tab, diag_js)
    print("Diagnostics View:", json.dumps(results["TC-APP-05"], indent=2))

    with open("ui_live_test_results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("\nAll UI test results written to ui_live_test_results.json")

if __name__ == "__main__":
    run_tests()
