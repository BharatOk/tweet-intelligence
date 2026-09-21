import sys
import json
import time
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

def main():
    tabs_res = send_command('tab', {'tab_command': 'list'}, session='default')
    lines = tabs_res['data']['_raw_text'].splitlines()
    app_tab = next(int(l.split()[0]) for l in lines[1:] if 'app.html' in l)

    print('Switching to App Tab:', app_tab)
    send_command('tab', {'tab_command': 'switch', 'tab': app_tab}, session='default')
    time.sleep(0.5)

    results = {}

    # 1. Test Filter tabs: Tweet, Article, Video, All
    filter_counts = {}
    for f_name in ['Tweet', 'Article', 'Video', 'All']:
        click_f_js = f"""(() => {{
            const btns = Array.from(document.querySelectorAll('button'));
            const b = btns.find(x => x.innerText.trim().toLowerCase() === '{f_name.lower()}');
            if (b) {{ b.click(); return true; }}
            return false;
        }})()"""
        send_command('eval', {'js': click_f_js}, session='default')
        time.sleep(1.5)
        count_js = """(() => {
            const cards = Array.from(document.querySelectorAll('.ti-card'))
                .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
            const text = document.body.innerText;
            const countMatch = text.match(/(\\d+)\\s+items/i);
            return {
                rendered: cards.length,
                label: countMatch ? parseInt(countMatch[1], 10) : null
            };
        })()"""
        fc = send_command('eval', {'js': count_js}, session='default').get('data', {}).get('result', {})
        filter_counts[f_name] = fc
        print(f"Filter [{f_name}]: Rendered = {fc.get('rendered')}, Label = {fc.get('label')}")

    results['filters'] = filter_counts

    # 2. Test search with keyword 'cold'
    print("\n--- Testing Search Input with 'cold' ---")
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
    send_command('eval', {'js': search_run_js}, session='default')
    time.sleep(2.0)

    search_eval_js = """(() => {
        const cards = Array.from(document.querySelectorAll('.ti-card'))
            .filter(c => c.innerText.includes('View full') || c.innerText.includes('complete') || c.innerText.includes('partial'));
        const text = document.body.innerText;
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
            rendered: cards.length,
            label: countMatch ? parseInt(countMatch[1], 10) : null,
            allSnippetsUnder155: cardDetails.every(c => c.snippetLength > 0 && c.snippetLength <= 155),
            samples: cardDetails.slice(0, 3)
        };
    })()"""
    search_res = send_command('eval', {'js': search_eval_js}, session='default').get('data', {}).get('result', {})
    print("Search 'cold' Result:\n", json.dumps(search_res, indent=2))
    results['search'] = search_res

    # 3. Test card click -> DocumentDetailModal
    print("\n--- Testing Card Click -> DocumentDetailModal ---")
    click_card_js = """(() => {
        const card = document.querySelector('.ti-card[role="button"], .ti-card[tabindex="0"]');
        if (card) { card.click(); return true; }
        return false;
    })()"""
    send_command('eval', {'js': click_card_js}, session='default')
    time.sleep(1.5)

    modal_eval_js = """(() => {
        const modal = document.querySelector('[role="dialog"], .modal, .detail-modal, [class*="modal"]');
        const text = modal ? modal.innerText : document.body.innerText;
        const closeBtn = document.querySelector('button[aria-label="Close"], button.close, [class*="close"]');
        const res = {
            hasModal: !!modal || text.includes('Source URL') || text.includes('Collected:'),
            fullTextLength: text.length,
            textSnippet: text.slice(0, 300)
        };
        if (closeBtn) closeBtn.click();
        return res;
    })()"""
    modal_res = send_command('eval', {'js': modal_eval_js}, session='default').get('data', {}).get('result', {})
    print("DocumentDetailModal Result:\n", json.dumps(modal_res, indent=2))
    results['modal'] = modal_res

    # Reset search
    send_command('eval', {'js': """(() => {
        const input = document.querySelector('input[placeholder*="Search" i]');
        if (input) {
            const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            nativeSetter.call(input, '');
            input.dispatchEvent(new Event('input', { bubbles: true }));
            const form = input.closest('form');
            if (form) form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
        }
    })()"""}, session='default')

    with open('library_test_evidence.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    print("\nAll Library interactions tested and saved to library_test_evidence.json")

if __name__ == '__main__':
    main()
