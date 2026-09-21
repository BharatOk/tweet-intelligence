import sys
import json
import time
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

def get_app_tab():
    tabs = send_command('tab', {'tab_command': 'list'}, session='default')
    lines = tabs['data']['_raw_text'].splitlines()
    return next(int(l.split()[0]) for l in lines[1:] if 'app.html' in l)

def get_popup_tab():
    tabs = send_command('tab', {'tab_command': 'list'}, session='default')
    lines = tabs['data']['_raw_text'].splitlines()
    return next(int(l.split()[0]) for l in lines[1:] if 'popup.html' in l)

def eval_in_app(js):
    app_tab = get_app_tab()
    send_command('tab', {'tab_command': 'switch', 'tab': app_tab}, session='default')
    time.sleep(0.2)
    res = send_command('eval', {'js': js}, session='default')
    return res.get('data', {}).get('result')

def eval_in_popup(js):
    pop_tab = get_popup_tab()
    send_command('tab', {'tab_command': 'switch', 'tab': pop_tab}, session='default')
    time.sleep(0.2)
    res = send_command('eval', {'js': js}, session='default')
    return res.get('data', {}).get('result')

def main():
    print("=== RELIABLE AUDIT FOR GATES G-11, G-12, G-15, G-16 ===")
    results = {}

    # ----------------------------------------------------
    # SECTION 1: CHANNELS TAB AUDIT & VALIDATION (G-11)
    # ----------------------------------------------------
    print("\n--- 1. Navigating to Channels Tab ---")
    eval_in_app("""(() => {
        const btn = Array.from(document.querySelectorAll('.app-nav-item')).find(b => b.innerText.includes('Channels'));
        if (btn) btn.click();
        else window.location.hash = '#/channels';
    })()""")
    time.sleep(1.0)

    channels_display = eval_in_app("""(() => {
        const text = document.body.innerText;
        const headerMatch = text.match(/TRACKED CHANNELS \\((\\d+)\\)/i);
        const cards = Array.from(document.querySelectorAll('.ti-card')).filter(c => c.innerText.includes('Checked:'));
        const channels = cards.map(c => {
            const title = c.querySelector('span[title]')?.innerText || '';
            const handle = c.querySelector('span[style*="font-mono"]')?.innerText || '';
            const isChecked = !!c.querySelector('input[type="checkbox"]:checked');
            const statusBadge = c.querySelector('.status-badge')?.innerText || '';
            const hasDeleteBtn = !!c.querySelector('button[title*="Stop tracking" i]');
            return { title, handle, isChecked, statusBadge, hasDeleteBtn };
        });
        return {
            headerCount: headerMatch ? parseInt(headerMatch[1], 10) : null,
            renderedCount: channels.length,
            channels: channels
        };
    })()""")
    print("Channels Display in UI:\n", json.dumps(channels_display, indent=2))
    results['channels_display'] = channels_display

    # Test Validation A: Video link rejection
    print("\nTesting Video URL Rejection...")
    eval_in_app("""(() => {
        const input = document.querySelector('#channel-input');
        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        nativeSetter.call(input, 'https://www.youtube.com/watch?v=RrESvSRNpeo');
        input.dispatchEvent(new Event('input', { bubbles: true }));
        const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add'));
        if (addBtn) addBtn.click();
    })()""")
    time.sleep(0.5)
    video_err = eval_in_app("""(() => {
        const errorEl = document.querySelector('#channel-input-error');
        const input = document.querySelector('#channel-input');
        return {
            hasError: !!errorEl,
            errorMessage: errorEl ? errorEl.innerText.trim() : null
        };
    })()""")
    print("Video Link Validation Result:\n", json.dumps(video_err, indent=2))
    results['validation_video_link'] = video_err

    # Test Validation B: Duplicate handle rejection
    print("\nTesting Duplicate Handle Rejection...")
    eval_in_app("""(() => {
        const input = document.querySelector('#channel-input');
        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        nativeSetter.call(input, '@hubermanlab');
        input.dispatchEvent(new Event('input', { bubbles: true }));
        const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add'));
        if (addBtn) addBtn.click();
    })()""")
    time.sleep(0.5)
    dup_err = eval_in_app("""(() => {
        const errorEl = document.querySelector('#channel-input-error');
        const res = {
            hasError: !!errorEl,
            errorMessage: errorEl ? errorEl.innerText.trim() : null
        };
        // Clean input
        const input = document.querySelector('#channel-input');
        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        nativeSetter.call(input, '');
        input.dispatchEvent(new Event('input', { bubbles: true }));
        return res;
    })()""")
    print("Duplicate Handle Validation Result:\n", json.dumps(dup_err, indent=2))
    results['validation_duplicate_handle'] = dup_err

    # ----------------------------------------------------
    # SECTION 2: SETTINGS VIEW & PERSISTENCE (G-12, G-15)
    # ----------------------------------------------------
    print("\n--- 2. Navigating to Settings Tab ---")
    eval_in_app("""(() => {
        const btn = Array.from(document.querySelectorAll('.app-nav-item')).find(b => b.innerText.includes('Settings'));
        if (btn) btn.click();
        else window.location.hash = '#/settings';
    })()""")
    time.sleep(1.0)

    # Read current input values
    current_settings_ui = eval_in_app("""(() => {
        const labels = Array.from(document.querySelectorAll('label'));
        const postsLabel = labels.find(l => l.innerText.includes('Max Posts Per Run'));
        const videosLabel = labels.find(l => l.innerText.includes('Max Videos Per Channel Sync'));
        const postsInput = postsLabel?.closest('div')?.querySelector('input');
        const videosInput = videosLabel?.closest('div')?.querySelector('input');
        return {
            max_posts_per_run: postsInput ? postsInput.value : null,
            max_videos_per_channel: videosInput ? videosInput.value : null
        };
    })()""")
    print("Settings UI Inputs Before Edit:\n", json.dumps(current_settings_ui, indent=2))

    # Edit max_posts to 220 and max_videos to 45, then click Save
    print("Editing Settings to max_posts=220, max_videos=45 and clicking Save...")
    save_act = eval_in_app("""(() => {
        const labels = Array.from(document.querySelectorAll('label'));
        const postsLabel = labels.find(l => l.innerText.includes('Max Posts Per Run'));
        const videosLabel = labels.find(l => l.innerText.includes('Max Videos Per Channel Sync'));
        const postsInput = postsLabel?.closest('div')?.querySelector('input');
        const videosInput = videosLabel?.closest('div')?.querySelector('input');

        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        if (postsInput) {
            nativeSetter.call(postsInput, '220');
            postsInput.dispatchEvent(new Event('input', { bubbles: true }));
            postsInput.dispatchEvent(new Event('change', { bubbles: true }));
        }
        if (videosInput) {
            nativeSetter.call(videosInput, '45');
            videosInput.dispatchEvent(new Event('input', { bubbles: true }));
            videosInput.dispatchEvent(new Event('change', { bubbles: true }));
        }

        const saveBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Save Settings'));
        if (saveBtn) {
            saveBtn.click();
            return { clicked: true };
        }
        return { clicked: false, error: 'saveBtn not found' };
    })()""")
    print("Save Action:", save_act)
    time.sleep(1.5)

    # Check for confirmation toast
    save_confirm = eval_in_app("""(() => {
        const text = document.body.innerText;
        return {
            hasSuccess: text.includes('Settings saved successfully'),
            hasError: text.includes('Cannot reach Tweet Intelligence core') || text.includes('Failed to save'),
            textSnippet: text.slice(0, 300)
        };
    })()""")
    print("Save Confirmation Message:\n", json.dumps(save_confirm, indent=2))
    results['settings_save_confirm'] = save_confirm

    # Anti-Reversion Check (F5): Reload Tab and verify inputs retain values
    print("Reloading Tab to test persistence against reload (Anti-Reversion F5 check)...")
    eval_in_app("window.location.reload();")
    time.sleep(2.5)

    # Re-navigate to Settings
    eval_in_app("""(() => {
        const btn = Array.from(document.querySelectorAll('.app-nav-item')).find(b => b.innerText.includes('Settings'));
        if (btn) btn.click();
        else window.location.hash = '#/settings';
    })()""")
    time.sleep(1.0)

    reloaded_settings_ui = eval_in_app("""(() => {
        const labels = Array.from(document.querySelectorAll('label'));
        const postsLabel = labels.find(l => l.innerText.includes('Max Posts Per Run'));
        const videosLabel = labels.find(l => l.innerText.includes('Max Videos Per Channel Sync'));
        const postsInput = postsLabel?.closest('div')?.querySelector('input');
        const videosInput = videosLabel?.closest('div')?.querySelector('input');
        return {
            max_posts_per_run: postsInput ? postsInput.value : null,
            max_videos_per_channel: videosInput ? videosInput.value : null
        };
    })()""")
    print("Settings UI Inputs After Reload (Should be 220 and 45):\n", json.dumps(reloaded_settings_ui, indent=2))
    results['reloaded_settings_ui'] = reloaded_settings_ui

    # ----------------------------------------------------
    # SECTION 3: DIAGNOSTICS VIEW & EXPORT (G-16)
    # ----------------------------------------------------
    print("\n--- 3. Navigating to Diagnostics Tab ---")
    eval_in_app("""(() => {
        const btn = Array.from(document.querySelectorAll('.app-nav-item')).find(b => b.innerText.includes('Diagnostics'));
        if (btn) btn.click();
        else window.location.hash = '#/diagnostics';
    })()""")
    time.sleep(1.0)

    diag_metrics = eval_in_app("""(() => {
        const text = document.body.innerText;
        return {
            hasConnectedCore: text.includes('Connected') && text.includes('Core API'),
            hasDuckDb: text.includes('DuckDB Storage') && text.includes('connected'),
            hasOutbox: text.includes('IndexedDB Outbox Queue'),
            hasDiskSpace: text.includes('Free Disk Space')
        };
    })()""")
    print("Diagnostics Metrics in UI:\n", json.dumps(diag_metrics, indent=2))
    results['diagnostics_metrics'] = diag_metrics

    # Click Export Diagnostics
    print("Clicking 'Export diagnostics'...")
    eval_in_app("""(() => {
        const btn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Export diagnostics'));
        if (btn) btn.click();
    })()""")
    time.sleep(1.0)

    export_confirm = eval_in_app("""(() => {
        const text = document.body.innerText;
        return {
            hasDownloadedMsg: text.includes('Diagnostics report downloaded successfully'),
            textSnippet: text.slice(0, 300)
        };
    })()""")
    print("Diagnostics Export Confirmation:\n", json.dumps(export_confirm, indent=2))
    results['diagnostics_export_confirm'] = export_confirm

    with open('reliable_ui_audit_evidence.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    print("\nAll checks completed and persisted to reliable_ui_audit_evidence.json")

if __name__ == '__main__':
    main()
