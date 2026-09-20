import time
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
from browser_use.skill_cli.main import send_command

def main():
    tab_idx = 27
    send_command("tab", {"tab_command": "switch", "tab": tab_idx}, session="default")
    time.sleep(0.5)

    # 1. Test Overview Tab
    print("Navigating Tab 27 to #/overview...")
    send_command("eval", {"js": "window.location.hash = '#/overview'"}, session="default")
    time.sleep(2)

    overview_js = """(() => {
        const text = document.body.innerText;
        return {
            url: window.location.href,
            hash: window.location.hash,
            hasXTwitter: text.includes('X (Twitter)'),
            hasYouTube: text.includes('YouTube Channels'),
            counters: {
                newSaved: text.match(/([\\d,]+)\\s*\\n\\s*New saved/i)?.[1] || null,
                attentionNeeded: text.match(/([\\d,]+)\\s*\\n\\s*Need attention/i)?.[1] || null,
                pending: text.match(/([\\d,]+)\\s*\\n\\s*Pending/i)?.[1] || null
            },
            nextDue: text.match(/Next due:\\s*([^\\n]+)/i)?.[1] || null,
            bodySnippet: text.slice(0, 500)
        };
    })()"""
    ov_res = send_command("eval", {"js": overview_js}, session="default")
    ov_data = ov_res.get("data", {}).get("result", {})
    print("TC-APP-01 Overview:")
    print(json.dumps(ov_data, indent=2))

    # 2. Test Library Tab Filters
    print("\nNavigating Tab 27 to #/library...")
    send_command("eval", {"js": "window.location.hash = '#/library'"}, session="default")
    time.sleep(2.5)

    filter_results = {}
    for filter_name in ["All", "Tweet", "Article", "Video"]:
        click_js = f"""(() => {{
            const btns = Array.from(document.querySelectorAll('button'));
            const b = btns.find(btn => btn.innerText.trim().toLowerCase() === '{filter_name.lower()}');
            if (b) {{
                b.click();
                return true;
            }}
            return false;
        }})()"""
        send_command("eval", {"js": click_js}, session="default")
        time.sleep(1.5)

        eval_cards_js = f"""(() => {{
            const cards = Array.from(document.querySelectorAll('.ti-card'))
                .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
            const text = document.body.innerText;
            const countMatch = text.match(/(\\d+)\\s+items/i);
            return {{
                filter: '{filter_name}',
                renderedCards: cards.length,
                labelCount: countMatch ? countMatch[1] : null,
                sampleTitles: cards.slice(0, 3).map(c => c.querySelector('span[style*="font-weight: 600"], span[style*="fontWeight: 600"]')?.innerText || c.innerText.split('\\n')[0])
            }};
        }})()"""
        r = send_command("eval", {"js": eval_cards_js}, session="default")
        filter_results[filter_name] = r.get("data", {}).get("result", {})
        print(f"Filter [{filter_name}]: {json.dumps(filter_results[filter_name])}")

    # Check 150-char snippets on cards
    snippets_js = """(() => {
        const cards = Array.from(document.querySelectorAll('.ti-card'))
            .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
        const samples = cards.slice(0, 5).map(c => {
            const p = c.querySelector('p')?.innerText || '';
            const badge = c.querySelector('.status-badge')?.innerText || '';
            return {
                len: p.length,
                snippet: p,
                badge: badge
            };
        });
        return {
            totalCards: cards.length,
            samples: samples
        };
    })()"""
    snip_res = send_command("eval", {"js": snippets_js}, session="default")
    print("\nCards Snippets & Badges:")
    print(json.dumps(snip_res.get("data", {}).get("result", {}), indent=2))

    results = {
        "overview": ov_data,
        "filters": filter_results,
        "snippets": snip_res.get("data", {}).get("result", {})
    }
    with open("app_overview_and_filters_verified.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("\nWrote app_overview_and_filters_verified.json")

if __name__ == "__main__":
    main()
