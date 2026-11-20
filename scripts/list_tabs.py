import sys
sys.stdout.reconfigure(encoding='utf-8')
from browser_use.skill_cli.main import send_command

tabs = send_command('tab', {'tab_command': 'list'}, session='default')
print(tabs['data']['_raw_text'])
