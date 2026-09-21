import sys
import json
import time
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

def main():
    print("Starting Channels, Settings, and Diagnostics Live Audit...")

    # Identify Tab 27
    tabs_res = send_command('tab', {'tab_command': 'list'}, session='default')
    lines = tabs_res['data']['_raw_text'].splitlines()
    app_tab = next(int(l.split()[0]) for l in lines[1:] if 'app.html' in l)
    print(f"Switching to Extension App Tab: {app_tab}")
    send_command('tab', {'tab_command': 'switch', 'tab': app_tab}, session='default')
    time.sleep(0.5)

    evidence = {}

    # ----------------------------------------------------
    # SECTION 1: CHANNELS TAB AUDIT (G-11)
    # ----------------------------------------------------
    print("\n=== Testing Channels Tab (Gate G-11) ===")
    send_command('eval', {'js': "window.location.hash = '#/channels';"}, session='default')
    time.sleep(1.5)

    # 1.1 Read channels displayed in UI
    channels_ui_js = """(() => {
        const text = document.body.innerText;
        const countMatch = text.match(/TRACKED CHANNELS \\((\\d+)\\)/i);
        const count = countMatch ? parseInt(countMatch[1], 10) : null;
        
        const channelCards = Array.from(document.querySelectorAll('.ti-card'))
            .filter(c => c.querySelector('button[title*="Stop tracking" i]') || c.innerText.includes('Checked:'));

        const channels = channelCards.map(c => {
            const title = c.querySelector('span[title]')?.innerText || '';
            const handle = c.querySelector('span[style*="font-mono"]')?.innerText || '';
            const isChecked = !!c.querySelector('input[type="checkbox"]:checked');
            const statusBadge = c.querySelector('.status-badge')?.innerText || '';
            return { title, handle, isChecked, statusBadge };
        });

        return {
            headerCount: count,
            renderedCount: channels.length,
            channels: channels
        };
    })()"""
    channels_ui = send_command('eval', {'js': channels_ui_js}, session='default').get('data', {}).get('result', {})
    print("Channels UI Result:", json.dumps(channels_ui, indent=2))
    evidence['channels_ui'] = channels_ui

    # 1.2 Test Validation: Video URL rejection
    video_reject_js = """(() => {
        const input = document.querySelector('#channel-input');
        if (!input) return { error: 'input not found' };
        
        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        nativeSetter.call(input, 'https://www.youtube.com/watch?v=RrESvSRNpeo');
        input.dispatchEvent(new Event('input', { bubbles: true }));
        
        // Click Add
        const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add'));
        if (addBtn) addBtn.click();
        
        const errorEl = document.querySelector('#channel-input-error');
        return {
            inputValue: input.value,
            hasError: !!errorEl,
            errorMessage: errorEl ? errorEl.innerText : null
        };
    })()"""
    video_reject_res = send_command('eval', {'js': video_reject_js}, session='default').get('data', {}).get('result', {})
    print("Video URL Validation Result:", json.dumps(video_reject_res, indent=2))
    evidence['video_reject_validation'] = video_reject_res

    # 1.3 Test Validation: Duplicate handle rejection
    duplicate_reject_js = """(() => {
        const input = document.querySelector('#channel-input');
        if (!input) return { error: 'input not found' };
        
        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        nativeSetter.call(input, '@hubermanlab');
        input.dispatchEvent(new Event('input', { bubbles: true }));
        
        // Click Add
        const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add'));
        if (addBtn) addBtn.click();
        
        const errorEl = document.querySelector('#channel-input-error');
        
        // Clean up input
        nativeSetter.call(input, '');
        input.dispatchEvent(new Event('input', { bubbles: true }));

        return {
            hasError: !!errorEl,
            errorMessage: errorEl ? errorEl.innerText : null
        };
    })()"""
    duplicate_reject_res = send_command('eval', {'js': duplicate_reject_js}, session='default').get('data', {}).get('result', {})
    print("Duplicate Channel Validation Result:", json.dumps(duplicate_reject_res, indent=2))
    evidence['duplicate_reject_validation'] = duplicate_reject_res

    # ----------------------------------------------------
    # SECTION 2: SETTINGS PERSISTENCE AUDIT (G-12, G-15)
    # ----------------------------------------------------
    print("\n=== Testing Settings View & Persistence (Gate G-12, G-15) ===")
    send_command('eval', {'js': "window.location.hash = '#/settings';"}, session='default')
    time.sleep(1.5)

    # 2.1 Read current settings inputs in UI
    read_settings_js = """(() => {
        const inputs = Array.from(document.querySelectorAll('input, select'));
        const values = {};
        inputs.forEach(inp => {
            const label = inp.closest('div')?.querySelector('label')?.innerText || inp.getAttribute('aria-label') || inp.id;
            values[label] = inp.value;
        });
        return values;
    })()"""
    initial_settings_ui = send_command('eval', {'js': read_settings_js}, session='default').get('data', {}).get('result', {})
    print("Initial Settings UI:", json.dumps(initial_settings_ui, indent=2))
    evidence['initial_settings_ui'] = initial_settings_ui

    # 2.2 Update max_posts_per_run to 275 and max_videos_per_channel to 45, then click Save Settings
    update_settings_js = """(() => {
        const labels = Array.from(document.querySelectorAll('label'));
        const postsLabel = labels.find(l => l.innerText.includes('Max Posts Per Run'));
        const videosLabel = labels.find(l => l.innerText.includes('Max Videos Per Channel Sync'));
        
        const postsInput = postsLabel?.closest('div')?.querySelector('input');
        const videosInput = videosLabel?.closest('div')?.querySelector('input');

        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        
        if (postsInput) {
            nativeSetter.call(postsInput, '275');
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
            return { clicked: true, postsSet: '275', videosSet: '45' };
        }
        return { clicked: false, error: 'save button not found' };
    })()"""
    save_result = send_command('eval', {'js': update_settings_js}, session='default').get('data', {}).get('result', {})
    print("Settings Save Action Result:", json.dumps(save_result, indent=2))
    time.sleep(2.0)

    # 2.3 Verify success toast/message in UI
    check_save_toast_js = """(() => {
        const text = document.body.innerText;
        const hasSuccess = text.includes('Settings saved successfully');
        return { hasSuccess, textSnippet: text.slice(0, 300) };
    })()"""
    save_toast = send_command('eval', {'js': check_save_toast_js}, session='default').get('data', {}).get('result', {})
    print("Save Confirmation Message:", json.dumps(save_toast, indent=2))
    evidence['save_confirmation'] = save_toast

    # 2.4 Reload Tab and verify values persist (F5: settings reverting on reload)
    print("\n--- Reloading Tab to verify persistence (Anti-Reversion F5 check) ---")
    send_command('eval', {'js': "window.location.reload();"}, session='default')
    time.sleep(3.0)

    # Re-read settings inputs after reload
    reloaded_settings_js = """(() => {
        const labels = Array.from(document.querySelectorAll('label'));
        const postsLabel = labels.find(l => l.innerText.includes('Max Posts Per Run'));
        const videosLabel = labels.find(l => l.innerText.includes('Max Videos Per Channel Sync'));
        
        const postsInput = postsLabel?.closest('div')?.querySelector('input');
        const videosInput = videosLabel?.closest('div')?.querySelector('input');

        return {
            max_posts_per_run: postsInput ? postsInput.value : null,
            max_videos_per_channel: videosInput ? videosInput.value : null
        };
    })()"""
    reloaded_settings = send_command('eval', {'js': reloaded_settings_js}, session='default').get('data', {}).get('result', {})
    print("Reloaded Settings UI Values:", json.dumps(reloaded_settings, indent=2))
    evidence['reloaded_settings_ui'] = reloaded_settings

    # ----------------------------------------------------
    # SECTION 3: DIAGNOSTICS AUDIT (G-16)
    # ----------------------------------------------------
    print("\n=== Testing Diagnostics View (Gate G-16) ===")
    send_command('eval', {'js': "window.location.hash = '#/diagnostics';"}, session='default')
    time.sleep(1.5)

    # 3.1 Check diagnostic indicators
    diag_status_js = """(() => {
        const text = document.body.innerText;
        return {
            hasConnectedCore: text.includes('Connected') && text.includes('Core API'),
            hasDuckDb: text.includes('DuckDB Storage') && text.includes('connected'),
            hasOutbox: text.includes('IndexedDB Outbox Queue'),
            hasDiskSpace: text.includes('Free Disk Space')
        };
    })()"""
    diag_status = send_command('eval', {'js': diag_status_js}, session='default').get('data', {}).get('result', {})
    print("Diagnostics Status Metrics:", json.dumps(diag_status, indent=2))
    evidence['diagnostics_metrics'] = diag_status

    # 3.2 Click "Export diagnostics" button
    export_click_js = """(() => {
        const exportBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Export diagnostics'));
        if (exportBtn) {
            exportBtn.click();
            return { clicked: true };
        }
        return { clicked: false, error: 'export button not found' };
    })()"""
    export_click = send_command('eval', {'js': export_click_js}, session='default').get('data', {}).get('result', {})
    print("Export Diagnostics Click:", json.dumps(export_click, indent=2))
    time.sleep(1.0)

    # 3.3 Check confirmation message
    export_confirm_js = """(() => {
        const text = document.body.innerText;
        return {
            hasDownloadedMsg: text.includes('Diagnostics report downloaded successfully'),
            textSnippet: text.slice(0, 300)
        };
    })()"""
    export_confirm = send_command('eval', {'js': export_confirm_js}, session='default').get('data', {}).get('result', {})
    print("Export Confirmation Message:", json.dumps(export_confirm, indent=2))
    evidence['export_confirmation'] = export_confirm

    # Write all evidence to disk
    with open('ui_audit_full_evidence.json', 'w', encoding='utf-8') as f:
        json.dump(evidence, f, indent=2)
    print("\nAll live UI tests completed and evidence written to ui_audit_full_evidence.json")

if __name__ == '__main__':
    main()
