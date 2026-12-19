const { chromium } = require('playwright');

const BASE = 'http://127.0.0.1:3011';
const TOKEN = require('fs').readFileSync('../.bridge_token', 'utf8').trim();
const ROUTES = ['overview', 'channels', 'linkedin', 'library', 'rejected', 'settings', 'diagnostics', 'errors'];

(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true });
  const results = [];
  for (const route of ROUTES) {
    const page = await browser.newPage();
    const consoleErrors = [];
    const pageErrors = [];
    page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });
    page.on('pageerror', (e) => pageErrors.push(String(e)));
    const failedRequests = [];
    page.on('requestfailed', (r) => failedRequests.push(`${r.method()} ${r.url()} :: ${r.failure() && r.failure().errorText}`));
    let status = 0;
    try {
      const resp = await page.goto(`${BASE}/#/${route}`, { waitUntil: 'networkidle', timeout: 30000 });
      status = resp ? resp.status() : 0;
      await page.waitForTimeout(800);
    } catch (e) {
      pageErrors.push('goto failed: ' + String(e));
    }
    const dom = await page.evaluate(() => ({
      rootChildren: document.getElementById('root') ? document.getElementById('root').children.length : -1,
      navItems: document.querySelectorAll('.app-nav-item').length,
      hash: location.hash,
      title: document.title,
      bodyText: (document.body.innerText || '').slice(0, 160).replace(/\s+/g, ' '),
    }));
    results.push({ route, status, ...dom, consoleErrors, pageErrors, failedRequests });
    await page.close();
  }
  await browser.close();
  const summary = results.map((r) => ({
    route: r.route, status: r.status, rootChildren: r.rootChildren, navItems: r.navItems, hash: r.hash,
    consoleErrors: r.consoleErrors.length, pageErrors: r.pageErrors.length,
  }));
  console.table(summary);
  for (const r of results) {
    if (r.consoleErrors.length || r.pageErrors.length) {
      console.log(`--- ${r.route} errors ---`);
      r.consoleErrors.forEach((e) => console.log('console:', e));
      r.pageErrors.forEach((e) => console.log('pageerror:', e));
      (r.failedRequests || []).forEach((e) => console.log('requestfailed:', e));
    }
  }
  const bad = results.filter((r) => r.status !== 200 || r.rootChildren < 1 || r.consoleErrors.length || r.pageErrors.length);
  console.log('BAD_ROUTES=' + bad.length);
  console.log('TOTAL_CONSOLE_ERRORS=' + results.reduce((n, r) => n + r.consoleErrors.length, 0));
  console.log('TOTAL_PAGE_ERRORS=' + results.reduce((n, r) => n + r.pageErrors.length, 0));
  process.exit(bad.length ? 1 : 0);
})();
