import sys
import json
import time
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

def main():
    print("=== LIVE EXTENSION AUDIT: GATES G-09, G-11, G-12, G-15, G-16 ===")
    
    # 1. Find popup tab and app tab
    tabs_res = send_command('tab', {'tab_command': 'list'}, session='default')
    lines = tabs_res['data']['_raw_text'].splitlines()
    popup_tab = next(int(l.split()[0]) for l in lines[1:] if 'popup.html' in l)
    app_tab = next(int(l.split()[0]) for l in lines[1:] if 'app.html' in l)
    print(f"Detected Popup Tab: {popup_tab}, App Tab: {app_tab}")

    full_evidence = {}

    # ----------------------------------------------------
    # GATE G-09: AUDIT POPUP UI (Tab 25)
    # ----------------------------------------------------
    print("\n--- Gate G-09: Auditing Popup UI ---")
    send_command('tab', {'tab_command': 'switch', 'tab': popup_tab}, session='default')
    time.sleep(1.0)
    # Reload popup to fetch latest state from core
    send_command('eval', {'js': "window.location.reload();"}, session='default')
    time.sleep(2.0)

    popup_audit_js = """(() => {
        const text = document.body.innerText;
        const pill = document.querySelector('.connection-pill')?.innerText || '';
        const headline = document.querySelector('.status-headline')?.innerText || '';
        
        // Extract metrics
        const cards = Array.from(document.querySelectorAll('.source-card, .ti-card'));
        const sourceData = {};
        cards.forEach(c => {
            const t = c.innerText;
            if (t.includes('X (Twitter)') || t.includes('X Collection')) {
                sourceData['x'] = t;
            } else if (t.includes('YouTube') || t.includes('YouTube Learning')) {
                sourceData['youtube'] = t;
            }
        });

        // Extract key metrics
        const nextDueMatch = text.match(/Next due:\\s*([^\\n]+)/i);
        const lastAttemptMatch = text.match(/Last attempted:\\s*([^\\n]+)/i);
        const lastCompleteMatch = text.match(/Last completed:\\s*([^\\n]+)/i);
        const newSavedMatch = text.match(/(\\d+)\\s+New saved/i);
        const xItemsMatch = (sourceData['x'] || '').match(/Items captured:\\s*(\\d+)/i);
        const ytItemsMatch = (sourceData['youtube'] || '').match(/Items captured:\\s*(\\d+)/i);

        return {
            connectionPill: pill.trim(),
            headline: headline.trim(),
            nextDue: nextDueMatch ? nextDueMatch[1].trim() : null,
            lastAttempted: lastAttemptMatch ? lastAttemptMatch[1].trim() : null,
            lastCompleted: lastCompleteMatch ? lastCompleteMatch[1].trim() : null,
            newSaved: newSavedMatch ? parseInt(newSavedMatch[1], 10) : null,
            xItemsCaptured: xItemsMatch ? parseInt(xItemsMatch[1], 10) : null,
            ytItemsCaptured: ytItemsMatch ? parseInt(ytItemsMatch[1], 10) : null,
            fullTextSnippet: text.slice(0, 400)
        };
    })()"""
    popup_res = send_command('eval', {'js': popup_audit_js}, session='default').get('data', {}).get('result', {})
    print("Popup Audit Result:\n", json.dumps(popup_res, indent=2))
    full_evidence['popup_audit_g09'] = popup_res

    # ----------------------------------------------------
    # SWITCH TO APP TAB
    # ----------------------------------------------------
    print(f"\nSwitching to App Tab {app_tab}...")
    send_command('tab', {'tab_command': 'switch', 'tab': app_tab}, session='default')
    time.sleep(0.5)

    # ----------------------------------------------------
    # GATE G-11: CHANNELS TAB & VALIDATION
    # ----------------------------------------------------
    print("\n--- Gate G-11: Auditing Channels Tab ---")
    send_command('eval', {'js': "window.location.hash = '#/channels';"}, session='default')
    time.sleep(2.0)

    channels_audit_js = """(() => {
        const text = document.body.innerText;
        const countMatch = text.match(/TRACKED CHANNELS \\((\\d+)\\)/i);
        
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
            headerCount: countMatch ? parseInt(countMatch[1], 10) : null,
            renderedCount: channels.length,
            channels: channels
        };
    })()"""
    channels_res = send_command('eval', {'js': channels_audit_js}, session='default').get('data', {}).get('result', {})
    print("Channels UI Display:\n", json.dumps(channels_res, indent=2))
    full_evidence['channels_display_g11'] = channels_res

    # Test Validation 1: Video URL rejection
    print("Testing Video URL rejection validation...")
    val1_js = """(() => {
        const input = document.querySelector('#channel-input');
        if (!input) return { error: 'input not found' };
        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        nativeSetter.call(input, 'https://www.youtube.com/watch?v=RrESvSRNpeo');
        input.dispatchEvent(new Event('input', { bubbles: true }));
        
        const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add'));
        if (addBtn) addBtn.click();
        
        return new Promise(resolve => {
            setTimeout(() => {
                const errorEl = document.querySelector('#channel-input-error');
                resolve({
                    inputValue: input.value,
                    hasError: !!errorEl,
                    errorMessage: errorEl ? errorEl.innerText.trim() : null
                });
            }, 300);
        });
    })()"""
    val1_res = send_command('eval', {'js': val1_js}, session='default').get('data', {}).get('result', {})
    print("Video URL Validation:\n", json.dumps(val1_res, indent=2))
    full_evidence['validation_video_reject'] = val1_res

    # Test Validation 2: Duplicate channel rejection
    print("Testing Duplicate channel validation...")
    val2_js = """(() => {
        const input = document.querySelector('#channel-input');
        if (!input) return { error: 'input not found' };
        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        nativeSetter.call(input, '@hubermanlab');
        input.dispatchEvent(new Event('input', { bubbles: true }));
        
        const addBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Add'));
        if (addBtn) addBtn.click();
        
        return new Promise(resolve => {
            setTimeout(() => {
                const errorEl = document.querySelector('#channel-input-error');
                const res = {
                    hasError: !!errorEl,
                    errorMessage: errorEl ? errorEl.innerText.trim() : null
                };
                // Clean up input
                nativeSetter.call(input, '');
                input.dispatchEvent(new Event('input', { bubbles: true }));
                resolve(res);
            }, 300);
        });
    })()"""
    val2_res = send_command('eval', {'js': val2_js}, session='default').get('data', {}).get('result', {})
    print("Duplicate Channel Validation:\n", json.dumps(val2_res, indent=2))
    full_evidence['validation_duplicate_reject'] = val2_res

    # ----------------------------------------------------
    # GATE G-12 & G-15: SETTINGS VIEW & PERSISTENCE
    # ----------------------------------------------------
    print("\n--- Gate G-12 & G-15: Auditing Settings Persistence ---")
    send_command('eval', {'js': "window.location.hash = '#/settings';"}, session='default')
    time.sleep(2.0)

    # Read current settings in UI
    read_settings_js = """(() => {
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
    current_settings = send_command('eval', {'js': read_settings_js}, session='default').get('data', {}).get('result', {})
    print("Current Settings in UI before update:\n", json.dumps(current_settings, indent=2))

    # Update to 225 and 40, and click Save
    print("Modifying settings to max_posts=225, max_videos=40 and saving...")
    save_settings_js = """(() => {
        const labels = Array.from(document.querySelectorAll('label'));
        const postsLabel = labels.find(l => l.innerText.includes('Max Posts Per Run'));
        const videosLabel = labels.find(l => l.innerText.includes('Max Videos Per Channel Sync'));
        const postsInput = postsLabel?.closest('div')?.querySelector('input');
        const videosInput = videosLabel?.closest('div')?.querySelector('input');

        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        if (postsInput) {
            nativeSetter.call(postsInput, '225');
            postsInput.dispatchEvent(new Event('input', { bubbles: true }));
            postsInput.dispatchEvent(new Event('change', { bubbles: true }));
        }
        if (videosInput) {
            nativeSetter.call(videosInput, '40');
            videosInput.dispatchEvent(new Event('input', { bubbles: true }));
            videosInput.dispatchEvent(new Event('change', { bubbles: true }));
        }

        const saveBtn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Save Settings'));
        if (saveBtn) {
            saveBtn.click();
            return { clicked: true };
        }
        return { clicked: false, error: 'Save button not found' };
    })()"""
    save_res = send_command('eval', {'js': save_settings_js}, session='default').get('data', {}).get('result', {})
    print("Save Action Result:\n", json.dumps(save_res, indent=2))
    time.sleep(2.0)

    # Check for success toast
    toast_js = """(() => {
        const text = document.body.innerText;
        return {
            hasSuccess: text.includes('Settings saved successfully'),
            hasError: text.includes('Cannot reach Tweet Intelligence core') || text.includes('Failed to save'),
            textSnippet: text.slice(0, 300)
        };
    })()"""
    toast_res = send_command('eval', {'js': toast_js}, session='default').get('data', {}).get('result', {})
    print("Save Toast Notification:\n", json.dumps(toast_res, indent=2))
    full_evidence['settings_save_toast'] = toast_res

    # Anti-Reversion Check (F5): Reload Tab and re-check values
    print("Reloading Tab to verify persistence (Anti-Reversion F5 check)...")
    send_command('eval', {'js': "window.location.reload();"}, session='default')
    time.sleep(3.0)

    # Re-navigate to #/settings
    send_command('eval', {'js': "window.location.hash = '#/settings';"}, session='default')
    time.sleep(2.0)

    reloaded_settings = send_command('eval', {'js': read_settings_js}, session='default').get('data', {}).get('result', {})
    print("Settings UI after Tab Reload:\n", json.dumps(reloaded_settings, indent=2))
    full_evidence['settings_reloaded_g15'] = reloaded_settings

    # ----------------------------------------------------
    # GATE G-16: DIAGNOSTICS VIEW & EXPORT
    # ----------------------------------------------------
    print("\n--- Gate G-16: Auditing Diagnostics View ---")
    send_command('eval', {'js': "window.location.hash = '#/diagnostics';"}, session='default')
    time.sleep(2.0)

    diag_metrics_js = """(() => {
        const text = document.body.innerText;
        return {
            hasConnectedCore: text.includes('Connected') && text.includes('Core API'),
            hasDuckDb: text.includes('DuckDB Storage') && text.includes('connected'),
            hasOutbox: text.includes('IndexedDB Outbox Queue'),
            hasDiskSpace: text.includes('Free Disk Space')
        };
    })()"""
    diag_metrics = send_command('eval', {'js': diag_metrics_js}, session='default').get('data', {}).get('result', {})
    print("Diagnostics Metrics Display:\n", json.dumps(diag_metrics, indent=2))
    full_evidence['diagnostics_metrics_g16'] = diag_metrics

    # Click Export Diagnostics
    print("Clicking 'Export diagnostics'...")
    export_js = """(() => {
        const btn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Export diagnostics'));
        if (btn) {
            btn.click();
            return { clicked: true };
        }
        return { clicked: false, error: 'button not found' };
    })()"""
    export_res = send_command('eval', {'js': export_js}, session='default').get('data', {}).get('result', {})
    time.sleep(1.5)

    export_msg_js = """(() => {
        const text = document.body.innerText;
        return {
            hasDownloadedMsg: text.includes('Diagnostics report downloaded successfully'),
            textSnippet: text.slice(0, 300)
        };
    })()"""
    export_msg = send_command('eval', {'js': export_msg_js}, session='default').get('data', {}).get('result', {})
    print("Export Message:\n", json.dumps(export_msg, indent=2))
    full_evidence['diagnostics_export_g16'] = export_msg

    # Persist evidence to disk
    with open('ui_audit_full_evidence.json', 'w', encoding='utf-8') as f:
        json.dump(full_evidence, f, indent=2)
    print("\nAll Gate Audits complete! Evidence persisted to ui_audit_full_evidence.json")

if __name__ == '__main__':
    main()
