from browser_use.skill_cli.main import send_command
import json

send_command('tab', {'tab_command': 'switch', 'tab': 27}, session='default')

js = """(() => {
    // Navigate to a tweet status page
    window.location.href = 'https://x.com/MitchellKeller_/status/2100692473383452747';
    return { navigating: true };
})()"""
send_command('eval', {'js': js}, session='default')
