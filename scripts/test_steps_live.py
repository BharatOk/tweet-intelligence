import sys
import time
import json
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

def run_all_tests():
    popup_url = "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/popup.html"
    app_url = "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/app.html#/overview"

    tabs = get_tabs()
    popup_tab = next((idx for idx, url in tabs if "popup.html" in url), None)
    if popup_tab is None:
        print("Opening popup.html tab...")
        send_command("tab", {"tab_command": "new", "url": popup_url}, session="default")
        time.sleep(2.0)
        tabs = get_tabs()
        popup_tab = next(idx for idx, url in tabs if "popup.html" in url)

    app_tab = next((idx for idx, url in tabs if "app.html" in url), None)
    if app_tab is None:
        print("Opening app.html tab...")
        send_command("tab", {"tab_command": "new", "url": app_url}, session="default")
        time.sleep(2.0)
        tabs = get_tabs()
        app_tab = next(idx for idx, url in tabs if "app.html" in url)

    print(f"Discovered Popup Tab: {popup_tab}, App Tab: {app_tab}")

    all_evidence = {}

    # =========================================================
    # STEP 1: POPUP AUDIT (G-09)
    # =========================================================
    print("\n" + "="*50)
    print("STEP 1: AUDITING POPUP UI (GATE G-09)")
    print("="*50)
    switch_and_eval(popup_tab, "window.location.reload()")
    time.sleep(2.5)

    popup_text = switch_and_eval(popup_tab, "document.body.innerText")
    print("Popup Overview Text:\n" + "-"*40)
    print(popup_text)
    print("-" * 40)

    # Click Channels Tab in Popup
    switch_and_eval(popup_tab, "Array.from(document.querySelectorAll('[role=\"tab\"]')).find(t => t.innerText.toLowerCase().includes('channels'))?.click()")
    time.sleep(1.5)
    popup_channels_text = switch_and_eval(popup_tab, "document.body.innerText")
    print("\nPopup Channels Tab Text:\n" + "-"*40)
    print(popup_channels_text)
    print("-" * 40)

    # Switch back to Overview
    switch_and_eval(popup_tab, "Array.from(document.querySelectorAll('[role=\"tab\"]')).find(t => t.innerText.toLowerCase().includes('overview'))?.click()")
    time.sleep(0.5)

    all_evidence["G-09_popup"] = {
        "overview_text": popup_text,
        "channels_text": popup_channels_text
    }

    # =========================================================
    # STEP 2: FULL APP LIBRARY VIEW (G-10 / D-143)
    # =========================================================
    print("\n" + "="*50)
    print("STEP 2: AUDITING LIBRARY VIEW (GATE G-10 / D-143)")
    print("="*50)
    switch_and_eval(app_tab, "window.location.hash = '#/library'; window.location.reload()")
    time.sleep(3.0)

    lib_init_js = """(() => {
        const text = document.body.innerText;
        const cards = Array.from(document.querySelectorAll('.ti-card'))
            .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
        
        const countMatch = text.match(/(\\d+)\\s+items/i);
        const cardDetails = cards.map(c => {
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
            totalItemsLabel: countMatch ? countMatch[1] : null,
            renderedCardCount: cards.length,
            cardSamples: cardDetails.slice(0, 4),
            allSnippetsUnder155: cardDetails.every(c => c.snippetLength > 0 && c.snippetLength <= 155),
            badges: Array.from(new Set(cardDetails.map(c => c.badge)))
        };
    })()"""
    lib_init = switch_and_eval(app_tab, lib_init_js)
    print("Library Initial Cards Render:")
    print(json.dumps(lib_init, indent=2))

    # Test Filters: Tweet, Article, Video, All
    filter_counts = {}
    for f_name in ['Tweet', 'Article', 'Video', 'All']:
        click_f_js = f"""(() => {{
            const btns = Array.from(document.querySelectorAll('button'));
            const b = btns.find(x => x.innerText.trim().toLowerCase() === '{f_name.lower()}');
            if (b) {{ b.click(); return true; }}
            return false;
        }})()"""
        switch_and_eval(app_tab, click_f_js)
        time.sleep(1.5)
        count_js = """(() => {
            const cards = Array.from(document.querySelectorAll('.ti-card'))
                .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
            const text = document.body.innerText;
            const countMatch = text.match(/(\\d+)\\s+items/i);
            return {
                rendered: cards.length,
                label: countMatch ? countMatch[1] : null
            };
        })()"""
        fc = switch_and_eval(app_tab, count_js)
        filter_counts[f_name] = fc
        print(f"Filter [{f_name}]: Rendered = {fc.get('rendered')}, Label = {fc.get('label')}")

    # Test Search Input
    print("\nTesting Search Input with keyword 'cold'...")
    search_run_js = """(() => {
        const input = document.querySelector('input[placeholder*="Search" i]');
        if (!input) return false;
        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        nativeSetter.call(input, 'cold');
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.dispatchEvent(new Event('change', { bubbles: true }));
        const form = input.closest('form');
        if (form) form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
        return true;
    })()"""
    switch_and_eval(app_tab, search_run_js)
    time.sleep(2.0)

    search_eval_js = """(() => {
        const cards = Array.from(document.querySelectorAll('.ti-card'))
            .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
        const text = document.body.innerText;
        const countMatch = text.match(/(\\d+)\\s+items/i);
        const samples = cards.slice(0, 3).map(c => ({
            title: c.querySelector('span')?.innerText || '',
            snippet: c.querySelector('p')?.innerText || ''
        }));
        return {
            rendered: cards.length,
            label: countMatch ? countMatch[1] : null,
            samples: samples
        };
    })()"""
    search_res = switch_and_eval(app_tab, search_eval_js)
    print("Search 'cold' Result:", json.dumps(search_res, indent=2))

    # Test DocumentDetailModal click
    print("\nClicking card to open DocumentDetailModal...")
    click_card_js = """(() => {
        const card = document.querySelector('.ti-card[role="button"], .ti-card[tabindex="0"]');
        if (card) { card.click(); return true; }
        return false;
    })()"""
    switch_and_eval(app_tab, click_card_js)
    time.sleep(1.5)

    modal_eval_js = """(() => {
        const modal = document.querySelector('[role="dialog"], .modal, .detail-modal, [class*="modal"]');
        const text = modal ? modal.innerText : document.body.innerText;
        const closeBtn = document.querySelector('button[aria-label="Close"], button.close, [class*="close"]');
        const result = {
            hasModal: !!modal || text.includes('Source URL') || text.includes('Collected:'),
            textSnippet: text.slice(0, 350)
        };
        if (closeBtn) closeBtn.click();
        return result;
    })()"""
    modal_res = switch_and_eval(app_tab, modal_eval_js)
    print("DocumentDetailModal Content:\n", json.dumps(modal_res, indent=2))

    # Reset search
    switch_and_eval(app_tab, """(() => {
        const input = document.querySelector('input[placeholder*="Search" i]');
        if (input) {
            const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            nativeSetter.call(input, '');
            input.dispatchEvent(new Event('input', { bubbles: true }));
            const form = input.closest('form');
            if (form) form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
        }
    })()""")
    time.sleep(1.0)

    all_evidence["G-10_library"] = {
        "initial": lib_init,
        "filters": filter_counts,
        "search": search_res,
        "modal": modal_res
    }

    # =========================================================
    # STEP 3: CHANNELS & AUTO-SYNC (G-11 / D-144)
    # =========================================================
    print("\n" + "="*50)
    print("STEP 3: AUDITING CHANNELS TAB & AUTO-SYNC (GATE G-11 / D-144)")
    print("="*50)
    switch_and_eval(app_tab, "window.location.hash = '#/channels'; window.location.reload()")
    time.sleep(2.5)

    channels_ui_text = switch_and_eval(app_tab, "document.body.innerText")
    print("Channels View Full Text:\n" + "-"*40)
    print(channels_ui_text)
    print("-" * 40)

    # Cross-verify with backend /v1/channels
    req_chans = urllib.request.Request("http://127.0.0.1:3010/v1/channels")
    with urllib.request.urlopen(req_chans, timeout=5) as r:
        backend_channels = json.loads(r.read().decode("utf-8")).get("data", [])
    print(f"\nBackend Channels Ingested: {len(backend_channels)}")
    for ch in backend_channels:
        print(f"  Channel: {ch.get('name')} ({ch.get('handle')}) | ID: {ch.get('channel_id')} | Status: {ch.get('status')} | Last success: {ch.get('last_full_success_at')}")

    all_evidence["G-11_channels"] = {
        "ui_text": channels_ui_text,
        "backend_channels": backend_channels
    }

    # =========================================================
    # STEP 4: SETTINGS VIEW PERSISTENCE & NEW INPUTS (G-08, G-12, G-15)
    # =========================================================
    print("\n" + "="*50)
    print("STEP 4: AUDITING SETTINGS VIEW & PERSISTENCE (G-08, G-12, G-15)")
    print("="*50)
    switch_and_eval(app_tab, "window.location.hash = '#/settings'; window.location.reload()")
    time.sleep(2.5)

    settings_inspect_js = """(() => {
        const text = document.body.innerText;
        const inputs = Array.from(document.querySelectorAll('input'));
        
        const maxPostsInput = inputs.find(i => (i.closest('div')?.querySelector('label')?.innerText || '').includes('Max Posts Per Run'));
        const maxVideosInput = inputs.find(i => (i.closest('div')?.querySelector('label')?.innerText || '').includes('Max Videos Per Channel Sync'));

        return {
            hasMaxPostsField: !!maxPostsInput,
            maxPostsValue: maxPostsInput ? maxPostsInput.value : null,
            hasMaxVideosField: !!maxVideosInput,
            maxVideosValue: maxVideosInput ? maxVideosInput.value : null,
            labels: Array.from(document.querySelectorAll('label')).map(l => l.innerText.trim())
        };
    })()"""
    settings_inspect = switch_and_eval(app_tab, settings_inspect_js)
    print("Settings Initial State:")
    print(json.dumps(settings_inspect, indent=2))

    # Update settings to new values in UI
    target_posts = 280
    target_videos = 65
    print(f"\nUpdating via UI: Max Posts -> {target_posts}, Max Videos -> {target_videos}...")

    update_settings_js = f"""(() => {{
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
    save_act = switch_and_eval(app_tab, update_settings_js)
    print("Save Action Result:", save_act)
    time.sleep(2.0)

    # Read data/settings.json directly
    settings_json_path = Path("data/settings.json")
    saved_settings = json.loads(settings_json_path.read_text(encoding="utf-8"))
    print(f"\ndata/settings.json verification on disk:")
    print(f"  max_posts_per_run: {saved_settings.get('max_posts_per_run')}")
    print(f"  max_videos_per_channel: {saved_settings.get('max_videos_per_channel')}")

    # Reload Settings tab to verify reload persistence in UI
    print("Reloading Settings tab to verify UI persistence after reload...")
    switch_and_eval(app_tab, "window.location.reload()")
    time.sleep(2.5)

    settings_after_reload = switch_and_eval(app_tab, settings_inspect_js)
    print("Settings State After Reload:")
    print(json.dumps(settings_after_reload, indent=2))

    all_evidence["G-15_settings"] = {
        "initial": settings_inspect,
        "disk_saved": saved_settings,
        "after_reload": settings_after_reload
    }

    # =========================================================
    # STEP 5: DIAGNOSTICS VIEW & EXPORT (G-16)
    # =========================================================
    print("\n" + "="*50)
    print("STEP 5: AUDITING DIAGNOSTICS & EXPORT (GATE G-16)")
    print("="*50)
    switch_and_eval(app_tab, "window.location.hash = '#/diagnostics'; window.location.reload()")
    time.sleep(2.5)

    diag_text = switch_and_eval(app_tab, "document.body.innerText")
    print("Diagnostics Page Text:\n" + "-"*40)
    print(diag_text)
    print("-" * 40)

    print("\nClicking 'Export diagnostics' button...")
    click_export_js = """(() => {
        const btn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Export'));
        if (btn) {
            btn.click();
            return { clicked: true, text: btn.innerText };
        }
        return { clicked: false };
    })()"""
    export_click = switch_and_eval(app_tab, click_export_js)
    print("Export Click Result:", export_click)
    time.sleep(2.0)

    diag_post_text = switch_and_eval(app_tab, "document.body.innerText")

    all_evidence["G-16_diagnostics"] = {
        "diag_text": diag_text,
        "export_click": export_click,
        "post_text_snippet": diag_post_text[:300]
    }

    # Write out final JSON report
    with open("live_extension_audit_final.json", "w", encoding="utf-8") as f:
        json.dump(all_evidence, f, indent=2)
    print("\n" + "="*50)
    print("ALL AUDITS COMPLETED SUCCESSFULLY! Report saved to live_extension_audit_final.json")
    print("="*50)

if __name__ == "__main__":
    run_all_tests()
