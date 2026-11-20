import time
import json
import sys
import urllib.request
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
    time.sleep(0.4)
    res = send_command("eval", {"js": js}, session="default")
    return res.get("data", {}).get("result")

def get_core_status():
    req = urllib.request.Request("http://127.0.0.1:3010/v1/status")
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8")).get("data", {})

def run_gate_audits():
    print("===============================================================")
    print("STARTING LIVE EXTENSION UI & SETTINGS AUDIT (GATES G-09, G-10, G-11, G-12, G-15, G-16)")
    print("===============================================================")

    # Fetch ground truth status from core
    core_status = get_core_status()
    print("\n--- Core /v1/status Ground Truth ---")
    print(f"DB Status: {core_status.get('db', {}).get('status')}")
    print(f"X Items Count: {core_status.get('sources', {}).get('x', {}).get('items_count')}")
    print(f"YouTube Items Count: {core_status.get('sources', {}).get('youtube', {}).get('items_count')}")
    print(f"New Saved Counter: {core_status.get('counters', {}).get('new_saved')}")
    print(f"Next Due Time: {core_status.get('schedule', {}).get('next_due_time')}")

    results = {
        "core_status": core_status,
        "gates": {}
    }

    # -------------------------------------------------------------
    # 1. AUDIT POPUP UI (G-09)
    # -------------------------------------------------------------
    print("\n---------------------------------------------------------------")
    print("STEP 1: AUDITING POPUP UI IN BRAVE (GATE G-09)")
    print("---------------------------------------------------------------")
    tabs = get_tabs()
    popup_url = "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/popup.html"
    popup_tab = next((idx for idx, url in tabs if "popup.html" in url), None)

    if popup_tab is None:
        print("Opening new popup.html tab...")
        send_command("tab", {"tab_command": "new", "url": popup_url}, session="default")
        time.sleep(2.5)
        tabs = get_tabs()
        popup_tab = next(idx for idx, url in tabs if "popup.html" in url)
    else:
        print(f"Using existing popup.html tab: {popup_tab}")
        switch_and_eval(popup_tab, "window.location.reload()")
        time.sleep(2.5)

    popup_inspect_js = """(() => {
        const text = document.body.innerText;
        
        // Extract source cards
        const sourceCards = Array.from(document.querySelectorAll('.ti-card, [role="region"]'));
        const xCard = sourceCards.find(c => c.innerText.includes('X (Twitter)'));
        const ytCard = sourceCards.find(c => c.innerText.includes('YouTube Channels'));

        const getItemsCount = (card) => {
            if (!card) return null;
            const match = card.innerText.match(/Items captured:\s*([\\d,]+)/i);
            return match ? parseInt(match[1].replace(/,/g, ''), 10) : null;
        };

        const nextDueMatch = text.match(/Next due:\s*([^\\n]+)/i);
        const lastCompleteMatch = text.match(/Last complete:\s*([^\\n]+)/i);
        const newSavedMatch = text.match(/([\\d,]+)\\s*\\n\\s*New saved/i);

        return {
            title: document.title,
            nextDue: nextDueMatch ? nextDueMatch[1].trim() : null,
            lastComplete: lastCompleteMatch ? lastCompleteMatch[1].trim() : null,
            newSaved: newSavedMatch ? parseInt(newSavedMatch[1].replace(/,/g, ''), 10) : null,
            xItemsCaptured: getItemsCount(xCard),
            youtubeItemsCaptured: getItemsCount(ytCard),
            hasRunNowBtn: Array.from(document.querySelectorAll('button')).some(b => b.innerText.includes('Run now')),
            bodySnippet: text.slice(0, 400)
        };
    })()"""

    popup_data = switch_and_eval(popup_tab, popup_inspect_js)
    print("Popup Live Inspection:", json.dumps(popup_data, indent=2))

    # Cross-verify with ground truth
    g09_passed = (
        popup_data.get("xItemsCaptured") == core_status.get("sources", {}).get("x", {}).get("items_count") and
        popup_data.get("youtubeItemsCaptured") == core_status.get("sources", {}).get("youtube", {}).get("items_count") and
        popup_data.get("newSaved") == core_status.get("counters", {}).get("new_saved") and
        popup_data.get("nextDue") and popup_data.get("nextDue") != "Never" and
        popup_data.get("xItemsCaptured", 0) > 0
    )
    results["gates"]["G-09"] = {
        "passed": g09_passed,
        "ui_x_items": popup_data.get("xItemsCaptured"),
        "db_x_items": core_status.get("sources", {}).get("x", {}).get("items_count"),
        "ui_yt_items": popup_data.get("youtubeItemsCaptured"),
        "db_yt_items": core_status.get("sources", {}).get("youtube", {}).get("items_count"),
        "ui_new_saved": popup_data.get("newSaved"),
        "db_new_saved": core_status.get("counters", {}).get("new_saved"),
        "ui_next_due": popup_data.get("nextDue"),
        "ui_last_complete": popup_data.get("lastComplete")
    }
    print(f"GATE G-09 RESULT: {'PASS' if g09_passed else 'FAIL'}")

    # -------------------------------------------------------------
    # 2. AUDIT FULL APP LIBRARY VIEW (G-10 / D-143)
    # -------------------------------------------------------------
    print("\n---------------------------------------------------------------")
    print("STEP 2: AUDITING FULL APP LIBRARY VIEW (GATE G-10 / D-143)")
    print("---------------------------------------------------------------")
    app_url = "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/app.html#/library"
    tabs = get_tabs()
    app_tab = next((idx for idx, url in tabs if "app.html" in url), None)

    if app_tab is None:
        print("Opening new app.html tab...")
        send_command("tab", {"tab_command": "new", "url": app_url}, session="default")
        time.sleep(2.5)
        tabs = get_tabs()
        app_tab = next(idx for idx, url in tabs if "app.html" in url)
    else:
        print(f"Using existing app.html tab: {app_tab}")
        switch_and_eval(app_tab, f"window.location.hash = '#/library'; window.location.reload();")
        time.sleep(2.5)

    library_initial_js = """(() => {
        const text = document.body.innerText;
        const cards = Array.from(document.querySelectorAll('.ti-card'))
            .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));

        const countMatch = text.match(/(\\d+)\\s+items/i);
        const cardSamples = cards.slice(0, 5).map(c => {
            const lines = c.innerText.split('\\n').map(l => l.trim()).filter(Boolean);
            const p = c.querySelector('p')?.innerText || '';
            const badge = c.querySelector('.status-badge')?.innerText || '';
            return {
                title: lines[0] || '',
                snippet: p,
                snippetLength: p.length,
                badge: badge
            };
        });

        return {
            totalItemsLabel: countMatch ? parseInt(countMatch[1], 10) : null,
            renderedCardsCount: cards.length,
            cardSamples: cardSamples,
            allSnippetsUnder155Chars: cardSamples.every(c => c.snippetLength > 0 && c.snippetLength <= 155),
            hasSearchInput: !!document.querySelector('input[placeholder*="Search" i]')
        };
    })()"""

    library_data = switch_and_eval(app_tab, library_initial_js)
    print("Library Initial Render:", json.dumps(library_data, indent=2))

    # Test filtering
    filters_res = {}
    for filter_name in ['Tweet', 'Article', 'Video', 'All']:
        click_js = f"""(() => {{
            const btns = Array.from(document.querySelectorAll('button'));
            const btn = btns.find(b => b.innerText.trim().toLowerCase() === '{filter_name.lower()}');
            if (btn) {{
                btn.click();
                return true;
            }}
            return false;
        }})()"""
        switch_and_eval(app_tab, click_js)
        time.sleep(1.2)

        check_js = f"""(() => {{
            const cards = Array.from(document.querySelectorAll('.ti-card'))
                .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
            const text = document.body.innerText;
            const countMatch = text.match(/(\\d+)\\s+items/i);
            return {{
                filter: '{filter_name}',
                rendered: cards.length,
                total: countMatch ? parseInt(countMatch[1], 10) : null
            }};
        }})()"""
        f_eval = switch_and_eval(app_tab, check_js)
        filters_res[filter_name] = f_eval
        print(f"Filter [{filter_name}]: Rendered = {f_eval.get('rendered')}, Label = {f_eval.get('total')}")

    # Test Search Input
    print("\nTesting Search Input with query 'cold'...")
    search_run_js = """(() => {
        const input = document.querySelector('input[placeholder*="Search" i]');
        if (!input) return false;
        const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        nativeInputValueSetter.call(input, 'cold');
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.dispatchEvent(new Event('change', { bubbles: true }));
        const form = input.closest('form');
        if (form) form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
        return true;
    })()"""
    switch_and_eval(app_tab, search_run_js)
    time.sleep(2)

    search_eval_js = """(() => {
        const cards = Array.from(document.querySelectorAll('.ti-card'))
            .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
        const text = document.body.innerText;
        const countMatch = text.match(/(\\d+)\\s+items/i);
        const snippets = cards.slice(0, 3).map(c => c.querySelector('p')?.innerText || '');
        return {
            rendered: cards.length,
            total: countMatch ? parseInt(countMatch[1], 10) : null,
            snippets: snippets
        };
    })()"""
    search_res = switch_and_eval(app_tab, search_eval_js)
    print("Search 'cold' Result:", json.dumps(search_res, indent=2))

    # Test Detail Modal
    print("\nTesting Card Click -> DocumentDetailModal...")
    click_card_js = """(() => {
        const card = document.querySelector('.ti-card[role="button"], .ti-card[tabindex="0"]');
        if (card) {
            card.click();
            return true;
        }
        return false;
    })()"""
    switch_and_eval(app_tab, click_card_js)
    time.sleep(1.5)

    modal_eval_js = """(() => {
        const modal = document.querySelector('[role="dialog"], .modal, .detail-modal, [class*="modal"]');
        const text = modal ? modal.innerText : document.body.innerText;
        const hasFullContent = text.length > 200;
        const closeBtn = document.querySelector('button[aria-label="Close"], button.close, [class*="close"]');
        if (closeBtn) closeBtn.click();
        return {
            modalFound: !!modal || text.includes('Source URL') || text.includes('Collected:'),
            textLength: text.length,
            snippet: text.slice(0, 300)
        };
    })()"""
    modal_res = switch_and_eval(app_tab, modal_eval_js)
    print("Detail Modal Evaluation:", json.dumps(modal_res, indent=2))

    # Reset search
    switch_and_eval(app_tab, """(() => {
        const input = document.querySelector('input[placeholder*="Search" i]');
        if (input) {
            const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            nativeInputValueSetter.call(input, '');
            input.dispatchEvent(new Event('input', { bubbles: true }));
            const form = input.closest('form');
            if (form) form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
        }
    })()""")
    time.sleep(1)

    g10_passed = (
        library_data.get("renderedCardsCount", 0) > 0 and
        filters_res.get("Tweet", {}).get("rendered", 0) > 0 and
        filters_res.get("Video", {}).get("rendered", 0) > 0 and
        modal_res.get("modalFound") is True
    )
    results["gates"]["G-10"] = {
        "passed": g10_passed,
        "initial_render": library_data,
        "filters": filters_res,
        "search": search_res,
        "modal": modal_res
    }
    print(f"GATE G-10 RESULT: {'PASS' if g10_passed else 'FAIL'}")

    # -------------------------------------------------------------
    # 3. AUDIT CHANNELS & AUTO-SYNC (G-11 / D-144)
    # -------------------------------------------------------------
    print("\n---------------------------------------------------------------")
    print("STEP 3: AUDITING CHANNELS & AUTO-SYNC (GATE G-11 / D-144)")
    print("---------------------------------------------------------------")
    switch_and_eval(app_tab, "window.location.hash = '#/channels'")
    time.sleep(2)

    channels_eval_js = """(() => {
        const text = document.body.innerText;
        const channelItems = Array.from(document.querySelectorAll('.channel-item, .ti-card, tr, li'))
            .map(c => c.innerText.trim())
            .filter(t => t.includes('@') || t.includes('Andrew Huberman') || t.includes('Lex Fridman') || t.includes('Rick Astley'));
        
        return {
            hasHuberman: text.includes('@hubermanlab') || text.includes('Andrew Huberman'),
            hasLex: text.includes('@lexfridman') || text.includes('Lex Fridman'),
            hasRick: text.includes('@RickAstleyYT') || text.includes('Rick Astley'),
            channelCardsFound: channelItems.length,
            channelCards: channelItems.slice(0, 5)
        };
    })()"""
    channels_ui = switch_and_eval(app_tab, channels_eval_js)
    print("Channels UI Status:", json.dumps(channels_ui, indent=2))

    # Query channels via API
    req_chans = urllib.request.Request("http://127.0.0.1:3010/v1/channels")
    with urllib.request.urlopen(req_chans, timeout=5) as r:
        chans_db = json.loads(r.read().decode("utf-8")).get("data", [])

    print(f"Tracked Channels in DuckDB: {len(chans_db)}")
    for c in chans_db:
        print(f"  - {c.get('handle')} ({c.get('name')}) | Status: {c.get('status')} | Last success: {c.get('last_full_success_at')}")

    g11_passed = (
        channels_ui.get("hasHuberman") is True and
        channels_ui.get("hasLex") is True and
        len(chans_db) >= 2
    )
    results["gates"]["G-11"] = {
        "passed": g11_passed,
        "ui": channels_ui,
        "db_channels_count": len(chans_db),
        "db_channels": [{"handle": c.get("handle"), "name": c.get("name"), "status": c.get("status")} for c in chans_db]
    }
    print(f"GATE G-11 RESULT: {'PASS' if g11_passed else 'FAIL'}")

    # -------------------------------------------------------------
    # 4. AUDIT SETTINGS PERSISTENCE & NEW INPUTS (G-08, G-12, G-15)
    # -------------------------------------------------------------
    print("\n---------------------------------------------------------------")
    print("STEP 4: AUDITING SETTINGS UI & PERSISTENCE (G-08, G-12, G-15)")
    print("---------------------------------------------------------------")
    switch_and_eval(app_tab, "window.location.hash = '#/settings'; window.location.reload();")
    time.sleep(2.5)

    settings_inspect_js = """(() => {
        const text = document.body.innerText;
        const inputs = Array.from(document.querySelectorAll('input'));
        
        const maxPostsInput = inputs.find(i => {
            const label = i.closest('div')?.querySelector('label')?.innerText || '';
            return label.includes('Max Posts Per Run');
        });

        const maxVideosInput = inputs.find(i => {
            const label = i.closest('div')?.querySelector('label')?.innerText || '';
            return label.includes('Max Videos Per Channel Sync');
        });

        return {
            hasMaxPostsField: !!maxPostsInput,
            maxPostsVal: maxPostsInput ? maxPostsInput.value : null,
            hasMaxVideosField: !!maxVideosInput,
            maxVideosVal: maxVideosInput ? maxVideosInput.value : null,
            allLabels: Array.from(document.querySelectorAll('label')).map(l => l.innerText.trim())
        };
    })()"""
    settings_ui_initial = switch_and_eval(app_tab, settings_inspect_js)
    print("Settings UI Initial:", json.dumps(settings_ui_initial, indent=2))

    # Update max_posts_per_run to 350 and max_videos_per_channel to 85 via UI
    target_posts = 350
    target_videos = 85
    print(f"\nUpdating via UI: Max Posts -> {target_posts}, Max Videos -> {target_videos}...")

    update_fields_js = f"""(() => {{
        const inputs = Array.from(document.querySelectorAll('input'));
        const maxPostsInput = inputs.find(i => (i.closest('div')?.querySelector('label')?.innerText || '').includes('Max Posts Per Run'));
        const maxVideosInput = inputs.find(i => (i.closest('div')?.querySelector('label')?.innerText || '').includes('Max Videos Per Channel Sync'));

        if (maxPostsInput) {{
            const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            setter.call(maxPostsInput, '{target_posts}');
            maxPostsInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
            maxPostsInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
        }}

        if (maxVideosInput) {{
            const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            setter.call(maxVideosInput, '{target_videos}');
            maxVideosInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
            maxVideosInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
        }}

        const saveBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Save Settings'));
        if (saveBtn) {{
            saveBtn.click();
            return {{ clicked: true }};
        }}
        return {{ clicked: false }};
    }})()"""
    update_res = switch_and_eval(app_tab, update_fields_js)
    print("Settings Save Action:", update_res)
    time.sleep(2)

    # Check persistence on disk immediately
    settings_on_disk = json.loads(Path("data/settings.json").read_text(encoding="utf-8"))
    disk_posts = settings_on_disk.get("max_posts_per_run")
    disk_videos = settings_on_disk.get("max_videos_per_channel")
    print(f"data/settings.json on disk: max_posts_per_run = {disk_posts}, max_videos_per_channel = {disk_videos}")

    # Reload tab to verify UI reload persistence
    print("Reloading Settings tab to verify UI persistence...")
    switch_and_eval(app_tab, "window.location.reload()")
    time.sleep(2.5)

    settings_ui_after_reload = switch_and_eval(app_tab, settings_inspect_js)
    print("Settings UI After Reload:", json.dumps(settings_ui_after_reload, indent=2))

    g15_passed = (
        settings_ui_initial.get("hasMaxPostsField") is True and
        settings_ui_initial.get("hasMaxVideosField") is True and
        disk_posts == target_posts and
        disk_videos == target_videos and
        int(settings_ui_after_reload.get("maxPostsVal", 0)) == target_posts and
        int(settings_ui_after_reload.get("maxVideosVal", 0)) == target_videos
    )
    results["gates"]["G-15"] = {
        "passed": g15_passed,
        "initial": settings_ui_initial,
        "disk": {"max_posts_per_run": disk_posts, "max_videos_per_channel": disk_videos},
        "after_reload": settings_ui_after_reload
    }
    print(f"GATES G-08, G-12, G-15 RESULT: {'PASS' if g15_passed else 'FAIL'}")

    # -------------------------------------------------------------
    # 5. AUDIT DIAGNOSTICS & EXPORT (G-16)
    # -------------------------------------------------------------
    print("\n---------------------------------------------------------------")
    print("STEP 5: AUDITING DIAGNOSTICS & EXPORT (GATE G-16)")
    print("---------------------------------------------------------------")
    switch_and_eval(app_tab, "window.location.hash = '#/diagnostics'; window.location.reload();")
    time.sleep(2.5)

    diag_inspect_js = """(() => {
        const text = document.body.innerText;
        const duckdbCard = text.includes('DuckDB Storage') && (text.toLowerCase().includes('connected') || text.toLowerCase().includes('ready'));
        const coreCard = text.includes('Core API') && text.includes('Connected');
        const exportBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Export'));

        return {
            duckdbConnected: duckdbCard,
            coreConnected: coreCard,
            hasExportBtn: !!exportBtn,
            snippet: text.slice(0, 400)
        };
    })()"""
    diag_ui = switch_and_eval(app_tab, diag_inspect_js)
    print("Diagnostics UI Status:", json.dumps(diag_ui, indent=2))

    print("Clicking 'Export diagnostics' button...")
    click_export_js = """(() => {
        const exportBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Export'));
        if (exportBtn) {
            exportBtn.click();
            return true;
        }
        return false;
    })()"""
    switch_and_eval(app_tab, click_export_js)
    time.sleep(2)

    diag_post_export_js = """(() => {
        const text = document.body.innerText;
        return {
            hasFeedback: text.includes('downloaded successfully') || text.includes('Diagnostics exported') || text.includes('Export diagnostics'),
            snippet: text.slice(0, 300)
        };
    })()"""
    diag_post = switch_and_eval(app_tab, diag_post_export_js)
    print("Diagnostics Post Export:", json.dumps(diag_post, indent=2))

    # Also verify GET /v1/diagnostics directly
    req_diag = urllib.request.Request("http://127.0.0.1:3010/v1/diagnostics")
    with urllib.request.urlopen(req_diag, timeout=5) as r:
        diag_json = json.loads(r.read().decode("utf-8")).get("data", {})

    print(f"Backend Diagnostics JSON: Service={diag_json.get('service')}, DuckDB={diag_json.get('duckdb_status')}, Items Count={diag_json.get('items_count')}")

    g16_passed = (
        diag_ui.get("duckdbConnected") is True and
        diag_ui.get("coreConnected") is True and
        diag_ui.get("hasExportBtn") is True and
        diag_json.get("duckdb_status") == "connected"
    )
    results["gates"]["G-16"] = {
        "passed": g16_passed,
        "ui": diag_ui,
        "post_export": diag_post,
        "backend_diag": {
            "duckdb_status": diag_json.get("duckdb_status"),
            "items_count": diag_json.get("items_count")
        }
    }
    print(f"GATE G-16 RESULT: {'PASS' if g16_passed else 'FAIL'}")

    # Write complete results
    output_file = Path("live_extension_audit_report.json")
    output_file.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n===============================================================")
    print(f"AUDIT COMPLETED. Full report written to {output_file.resolve()}")
    print("===============================================================")

if __name__ == "__main__":
    run_gate_audits()
