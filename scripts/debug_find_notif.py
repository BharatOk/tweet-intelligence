#!/usr/bin/env python3
import json
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 20}, session="default")
    
    js = """
    (() => {
        const SELECTORS = {
            notification: 'article[data-testid="notification"]',
        };
        const root = document;
        const notifications = root.querySelectorAll(SELECTORS.notification);
        let found = null;
        let matchedBy = null;

        for (const notif of Array.from(notifications)) {
            const link = notif.querySelector('a[href*="/i/timeline"]');
            if (link) { found = link; matchedBy = 'a[href*="/i/timeline"]'; break; }

            const allLinks = Array.from(notif.querySelectorAll('a[href]'));
            const timelineAnchor = allLinks.find(
              (a) =>
                a.getAttribute('href')?.includes('/i/timeline') ||
                a.textContent?.toLowerCase().includes('new post')
            );
            if (timelineAnchor) { found = timelineAnchor; matchedBy = 'timelineAnchor'; break; }

            const cardText = notif.textContent?.toLowerCase() || '';
            if (cardText.includes('new post') || cardText.includes('recent post')) {
              found = notif;
              matchedBy = 'cardText match';
              break;
            }
        }

        if (!found) {
            const directTimeline = root.querySelector('a[href*="/i/timeline"]');
            if (directTimeline) { found = directTimeline; matchedBy = 'directTimeline'; }
            else {
                const firstNotif = root.querySelector(SELECTORS.notification);
                if (firstNotif) { found = firstNotif; matchedBy = 'firstNotif fallback'; }
            }
        }

        return {
            found: !!found,
            matchedBy: matchedBy,
            tagName: found ? found.tagName : null,
            text: found ? found.innerText.slice(0, 80) : null,
            href: found ? found.getAttribute('href') : null
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print("findNewPostNotificationLink test:", json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
