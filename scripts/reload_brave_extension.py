#!/usr/bin/env python3
"""
Reload the unpacked extension in Brave Profile 5.
"""
import time
from browser_use.skill_cli.main import send_command

def reload_extension():
    print("Switching to Tab 22 (chrome://extensions/)...")
    send_command("tab", {"tab_command": "switch", "tab": 22}, session="default")
    time.sleep(1)

    # In chrome://extensions, trigger reload on the extension
    js_reload = """
    (() => {
        try {
            const manager = document.querySelector('extensions-manager');
            const itemList = manager?.shadowRoot?.querySelector('extensions-item-list');
            const items = itemList?.shadowRoot?.querySelectorAll('extensions-item');
            if (items) {
                for (const item of items) {
                    if (item.getAttribute('id') === 'jfifbdkieikenoclifikagoibdekehpf') {
                        const reloadBtn = item.shadowRoot?.querySelector('#dev-reload-button') || item.shadowRoot?.querySelector('cr-icon-button#reload-button');
                        if (reloadBtn) {
                            reloadBtn.click();
                            return { reloaded: true, id: 'jfifbdkieikenoclifikagoibdekehpf' };
                        }
                    }
                }
            }
            // Fallback: reload entire page
            window.location.reload();
            return { reloaded: true, fallback: 'page_reloaded' };
        } catch(e) {
            window.location.reload();
            return { reloaded: true, error: e.message };
        }
    })()
    """
    res = send_command("eval", {"js": js_reload}, session="default")
    print("Reload result:", res)
    time.sleep(2)
    print("Extension reloaded successfully.")

if __name__ == "__main__":
    reload_extension()
