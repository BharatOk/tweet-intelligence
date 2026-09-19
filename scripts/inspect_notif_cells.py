import time
import json
from browser_use.skill_cli.main import send_command

def main():
    send_command("tab", {"tab_command": "switch", "tab": 28}, session="default")
    time.sleep(1)

    js = """
    (() => {
        const cells = Array.from(document.querySelectorAll('[data-testid="cellInnerDiv"], article, div[data-testid="notification"]'));
        return {
            totalCells: cells.length,
            cells: cells.slice(0, 5).map(c => ({
                tag: c.tagName,
                testid: c.getAttribute('data-testid'),
                text: (c.innerText || '').slice(0, 200).replace(/\\n/g, ' -- '),
                links: Array.from(c.querySelectorAll('a[href]')).map(a => a.getAttribute('href'))
            }))
        };
    })()
    """
    res = send_command("eval", {"js": js}, session="default")
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
