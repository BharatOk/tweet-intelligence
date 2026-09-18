import sys
import json
from browser_use.skill_cli.main import send_command

def main():
    if len(sys.argv) < 2:
        print("Usage: python eval_tab.py <code> [tab_id]")
        sys.exit(1)
    code = sys.argv[1]
    if len(sys.argv) > 2:
        tab_id = sys.argv[2]
        send_command("tab", {"action": "switch", "target": tab_id}, session="default")
    
    resp = send_command("eval", {"code": code}, session="default")
    print(json.dumps(resp, indent=2))

if __name__ == "__main__":
    main()
