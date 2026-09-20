import time
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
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

def switch_and_eval(tab_idx: int, js: str):
    send_command("tab", {"tab_command": "switch", "tab": tab_idx}, session="default")
    time.sleep(0.3)
    res = send_command("eval", {"js": js}, session="default")
    return res.get("data", {}).get("result")

def run_app_view_audit():
    print("=== STARTING FULL APP VIEW AUDIT (TC-APP-01 to TC-APP-05) ===")
    tabs = get_tabs()
    app_tab = next((idx for idx, url in tabs if "app.html" in url), None)
    if app_tab is None:
        print("Creating app.html tab...")
        send_command("tab", {"tab_command": "new", "url": "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/app.html#/overview"}, session="default")
        time.sleep(2)
        tabs = get_tabs()
        app_tab = next(idx for idx, url in tabs if "app.html" in url)

    print(f"App Tab Index: {app_tab}")
    results = {}

    # -------------------------------------------------------------
    # TC-APP-01: Overview (app.html#/overview)
    # -------------------------------------------------------------
    print("\n--- Testing TC-APP-01: Overview View ---")
    switch_and_eval(app_tab, "window.location.hash = '#/overview'")
    time.sleep(2)
    overview_js = """(() => {
        const text = document.body.innerText;
        const sourceCards = Array.from(document.querySelectorAll('.source-card, .ti-card'))
            .map(c => c.innerText.trim())
            .filter(t => t.includes('Items captured:') || t.includes('X (Twitter)') || t.includes('YouTube Channels'));
        
        const counters = {
            newSaved: text.match(/([\\d,]+)\\s*\\n\\s*New saved/i)?.[1] || null,
            attentionNeeded: text.match(/([\\d,]+)\\s*\\n\\s*Need attention/i)?.[1] || null,
            pending: text.match(/([\\d,]+)\\s*\\n\\s*Pending/i)?.[1] || null
        };

        const nextDueMatch = text.match(/Next due:\\s*([^\\n]+)/i);

        return {
            hash: window.location.hash,
            counters: counters,
            nextDue: nextDueMatch ? nextDueMatch[1].trim() : null,
            sourceCardsSnippet: sourceCards,
            hasXSource: text.includes('X (Twitter)'),
            hasYoutubeSource: text.includes('YouTube Channels'),
            fullTextSnippet: text.slice(0, 400)
        };
    })()"""
    results["TC-APP-01"] = switch_and_eval(app_tab, overview_js)
    print("TC-APP-01 Overview Result:")
    print(json.dumps(results["TC-APP-01"], indent=2))

    # -------------------------------------------------------------
    # TC-APP-02: Library View (app.html#/library)
    # -------------------------------------------------------------
    print("\n--- Testing TC-APP-02: Library View ---")
    switch_and_eval(app_tab, "window.location.hash = '#/library'")
    time.sleep(2.5)

    library_js = """(() => {
        const text = document.body.innerText;
        // Find all document cards in library
        const cards = Array.from(document.querySelectorAll('.ti-card'))
            .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
        
        const cardDetails = cards.map(c => {
            const lines = c.innerText.split('\\n').map(l => l.trim()).filter(Boolean);
            const snippetP = c.querySelector('p')?.innerText || '';
            const badge = c.querySelector('.status-badge')?.innerText || '';
            return {
                title: lines[0] || '',
                snippet: snippetP,
                snippetLength: snippetP.length,
                badge: badge
            };
        });

        const filterBtns = Array.from(document.querySelectorAll('button'))
            .map(b => b.innerText.trim())
            .filter(t => ['All', 'Tweet', 'Thread', 'Article', 'Video'].includes(t));

        const countMatch = text.match(/(\\d+)\\s+items/i);

        return {
            hash: window.location.hash,
            totalItemsLabel: countMatch ? countMatch[1] : null,
            renderedCardCount: cards.length,
            cardDetailsSample: cardDetails.slice(0, 5),
            allCardsValidSnippet: cardDetails.every(c => c.snippetLength > 0 && c.snippetLength <= 153),
            badgesFound: Array.from(new Set(cardDetails.map(c => c.badge))),
            filterButtons: filterBtns,
            hasSearchInput: !!document.querySelector('input[placeholder*="Search" i]')
        };
    })()"""
    results["TC-APP-02_initial"] = switch_and_eval(app_tab, library_js)
    print("TC-APP-02 Initial Library Result:")
    print(json.dumps(results["TC-APP-02_initial"], indent=2))

    # Test each filter button in Library: 'Tweet', 'Article', 'Video', 'All'
    filter_tests = {}
    for kind in ['Tweet', 'Article', 'Video', 'All']:
        click_filter_js = f"""(() => {{
            const btns = Array.from(document.querySelectorAll('button'));
            const btn = btns.find(b => b.innerText.trim() === '{kind}');
            if (btn) {{
                btn.click();
                return true;
            }}
            return false;
        }})()"""
        switch_and_eval(app_tab, click_filter_js)
        time.sleep(1.2)
        count_js = """(() => {
            const cards = Array.from(document.querySelectorAll('.ti-card'))
                .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
            const text = document.body.innerText;
            const countMatch = text.match(/(\\d+)\\s+items/i);
            return {
                kind: '""" + kind + """',
                renderedCards: cards.length,
                labelCount: countMatch ? countMatch[1] : null
            };
        })()"""
        filter_tests[kind] = switch_and_eval(app_tab, count_js)
        print(f"Filter [{kind}] => Rendered: {filter_tests[kind].get('renderedCards')}, Label: {filter_tests[kind].get('labelCount')}")

    results["TC-APP-02_filters"] = filter_tests

    # Test Search Input in Library
    print("\n--- Testing Search Input in Library ---")
    search_query = "cold"
    search_test_js = f"""(() => {{
        const input = document.querySelector('input[placeholder*="Search" i]');
        if (input) {{
            const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            nativeInputValueSetter.call(input, '{search_query}');
            input.dispatchEvent(new Event('input', {{ bubbles: true }}));
            input.dispatchEvent(new Event('change', {{ bubbles: true }}));
            const form = input.closest('form');
            if (form) {{
                form.dispatchEvent(new Event('submit', {{ bubbles: true, cancelable: true }}));
            }}
            return true;
        }}
        return false;
    }})()"""
    switch_and_eval(app_tab, search_test_js)
    time.sleep(2)
    search_eval_js = """(() => {
        const cards = Array.from(document.querySelectorAll('.ti-card'))
            .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
        const text = document.body.innerText;
        const countMatch = text.match(/(\\d+)\\s+items/i);
        return {
            query: 'cold',
            renderedCards: cards.length,
            labelCount: countMatch ? countMatch[1] : null,
            snippets: cards.slice(0, 3).map(c => c.innerText.slice(0, 100))
        };
    })()"""
    results["TC-APP-02_search"] = switch_and_eval(app_tab, search_eval_js)
    print("Search 'cold' Result:", json.dumps(results["TC-APP-02_search"], indent=2))

    # Reset search query
    reset_search_js = """(() => {
        const input = document.querySelector('input[placeholder*="Search" i]');
        if (input) {
            const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            nativeInputValueSetter.call(input, '');
            input.dispatchEvent(new Event('input', { bubbles: true }));
            input.dispatchEvent(new Event('change', { bubbles: true }));
            const form = input.closest('form');
            if (form) form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
        }
    })()"""
    switch_and_eval(app_tab, reset_search_js)
    time.sleep(1)

    # -------------------------------------------------------------
    # TC-APP-03: Channels View (app.html#/channels)
    # -------------------------------------------------------------
    print("\n--- Testing TC-APP-03: Channels View ---")
    switch_and_eval(app_tab, "window.location.hash = '#/channels'")
    time.sleep(2)
    channels_js = """(() => {
        const text = document.body.innerText;
        const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add Channel') || b.innerText.includes('Add'));
        const channelCards = Array.from(document.querySelectorAll('.channel-item, .ti-card, tr, li'))
            .map(c => c.innerText.trim())
            .filter(t => t.includes('@hubermanlab') || t.includes('Andrew Huberman') || t.includes('TRACKED CHANNELS'));
        
        return {
            hash: window.location.hash,
            hasHeader: text.includes('Tracked Channels') || text.includes('Channels'),
            hasAddButton: !!addBtn,
            hasHuberman: text.includes('@hubermanlab') || text.includes('Andrew Huberman'),
            snippet: text.slice(0, 400)
        };
    })()"""
    results["TC-APP-03"] = switch_and_eval(app_tab, channels_js)
    print("TC-APP-03 Channels Result:")
    print(json.dumps(results["TC-APP-03"], indent=2))

    # -------------------------------------------------------------
    # TC-APP-04: Settings View (app.html#/settings)
    # -------------------------------------------------------------
    print("\n--- Testing TC-APP-04: Settings View ---")
    switch_and_eval(app_tab, "window.location.hash = '#/settings'")
    time.sleep(2)

    # Read current settings on disk
    settings_file = Path("data/settings.json")
    original_settings = json.loads(settings_file.read_text(encoding="utf-8"))
    original_min = original_settings.get("schedule", {}).get("local_minute", 0)
    target_min = 45 if original_min != 45 else 15
    print(f"Original local_minute: {original_min}, updating to {target_min} in UI...")

    update_settings_js = f"""(() => {{
        // Find minute input (it has min 0 max 59)
        const inputs = Array.from(document.querySelectorAll('input'));
        const minInput = inputs.find(i => i.type === 'number' && i.max === '59') || inputs[1];
        if (!minInput) return {{ error: 'Minute input not found' }};
        
        // Native input setter to trigger React onChange
        const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        nativeInputValueSetter.call(minInput, '{target_min}');
        minInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
        minInput.dispatchEvent(new Event('change', {{ bubbles: true }}));

        // Find Save Settings button
        const btns = Array.from(document.querySelectorAll('button'));
        const saveBtn = btns.find(b => b.innerText.includes('Save Settings'));
        if (saveBtn) {{
            saveBtn.click();
            return {{ clicked: true, newMinute: '{target_min}' }};
        }}
        return {{ error: 'Save button not found' }};
    }})()"""
    save_res = switch_and_eval(app_tab, update_settings_js)
    print("Settings Update Click:", save_res)
    time.sleep(2)

    # Verify persistence in data/settings.json
    updated_settings = json.loads(settings_file.read_text(encoding="utf-8"))
    persisted_min = updated_settings.get("schedule", {}).get("local_minute")
    print(f"Persisted local_minute in data/settings.json: {persisted_min} (matches target: {persisted_min == target_min})")

    # Revert settings back to clean baseline
    revert_settings_js = f"""(() => {{
        const inputs = Array.from(document.querySelectorAll('input'));
        const minInput = inputs.find(i => i.type === 'number' && i.max === '59') || inputs[1];
        if (minInput) {{
            const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            nativeInputValueSetter.call(minInput, '{original_min}');
            minInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
            minInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
            const saveBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Save Settings'));
            if (saveBtn) saveBtn.click();
        }}
    }})()"""
    switch_and_eval(app_tab, revert_settings_js)
    time.sleep(1.5)

    reverted_settings = json.loads(settings_file.read_text(encoding="utf-8"))
    print(f"Reverted local_minute on disk: {reverted_settings.get('schedule', {}).get('local_minute')}")

    results["TC-APP-04"] = {
        "save_action": save_res,
        "persisted_minute_matched": (persisted_min == target_min),
        "target_minute": target_min,
        "persisted_value": persisted_min,
        "cleanly_reverted": (reverted_settings.get("schedule", {}).get("local_minute") == original_min)
    }

    # -------------------------------------------------------------
    # TC-APP-05: Diagnostics View (app.html#/diagnostics)
    # -------------------------------------------------------------
    print("\n--- Testing TC-APP-05: Diagnostics View ---")
    switch_and_eval(app_tab, "window.location.hash = '#/diagnostics'")
    time.sleep(2)

    diag_js = """(() => {
        const text = document.body.innerText;
        const exportBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Export'));
        const duckdbConnected = text.includes('DuckDB Storage') && (text.toLowerCase().includes('connected') || text.toLowerCase().includes('ready'));
        const coreConnected = text.includes('Core API') && text.includes('Connected');
        
        return {
            hash: window.location.hash,
            duckdbStatusSection: duckdbConnected,
            coreConnected: coreConnected,
            hasExportButton: !!exportBtn,
            exportBtnText: exportBtn ? exportBtn.innerText : null,
            textSnippet: text.slice(0, 400)
        };
    })()"""
    diag_data = switch_and_eval(app_tab, diag_js)
    print("Diagnostics Data:", json.dumps(diag_data, indent=2))

    # Click Export diagnostics
    print("Clicking 'Export diagnostics'...")
    click_export_js = """(() => {
        const exportBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Export'));
        if (exportBtn) {
            exportBtn.click();
            return true;
        }
        return false;
    })()"""
    export_click_res = switch_and_eval(app_tab, click_export_js)
    time.sleep(2)

    post_export_js = """(() => {
        const text = document.body.innerText;
        return {
            exportMessageSeen: text.includes('downloaded successfully') || text.includes('Export'),
            bodySnippet: text.slice(0, 500)
        };
    })()"""
    post_export = switch_and_eval(app_tab, post_export_js)
    print("Post Export Feedback:", post_export)

    results["TC-APP-05"] = {
        "diagnostics": diag_data,
        "export_click": export_click_res,
        "post_export": post_export
    }

    # Save full audit results
    with open("app_views_audit_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("\nWrote all results to app_views_audit_results.json")

if __name__ == "__main__":
    run_app_view_audit()
