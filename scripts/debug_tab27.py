from browser_use.skill_cli.main import send_command
import json

send_command('tab', {'tab_command': 'switch', 'tab': 27}, session='default')
js = """(() => {
    const sel1 = document.querySelector('[data-testid="SideNav_AccountSwitcher_Button"]');
    const sel2 = document.querySelector('a[data-testid="AppTabBar_Profile_Link"]');
    const nav = document.querySelector('nav');
    const notifs = document.querySelectorAll('article[data-testid="notification"]');
    const postsHeading = Array.from(document.querySelectorAll('h2, [role="heading"]')).find(h => h.textContent && h.textContent.trim().toLowerCase() === 'posts');
    const firstNotif = notifs.length > 0 ? notifs[0].innerText : null;
    return {
        url: window.location.href,
        sel1: sel1 ? sel1.textContent : null,
        sel2: sel2 ? sel2.textContent : null,
        navCount: nav ? nav.querySelectorAll('*').length : 0,
        notifCount: notifs.length,
        firstNotif: firstNotif,
        hasPostsHeading: !!postsHeading
    };
})()"""
res = send_command('eval', {'js': js}, session='default')
print(json.dumps(res, indent=2))
