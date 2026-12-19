const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = process.env.SMOKE_BASE || 'http://127.0.0.1:3011';
const TOKEN = fs.readFileSync(path.join(__dirname, '..', '.bridge_token'), 'utf8').trim();
const ROUTES = ['overview', 'channels', 'linkedin', 'library', 'rejected', 'settings', 'diagnostics', 'errors'];

// Mega-Wave 114: page.evaluate can race a still-navigating SPA and throw
// "Execution context was destroyed". Wait for the app root first and retry
// only that transient class of error.
async function evaluateWithRetry(page, fn, tries = 3) {
  for (let i = 0; i < tries; i++) {
    try {
      return await page.evaluate(fn);
    } catch (e) {
      const msg = String((e && e.message) || e);
      if (!/Execution context was destroyed|Cannot find context|navigat/i.test(msg) || i === tries - 1) throw e;
      await page.waitForLoadState('domcontentloaded').catch(() => {});
      await page.waitForTimeout(300);
    }
  }
}

(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true });
  const results = [];
  for (const route of ROUTES) {
    const page = await browser.newPage({ extraHTTPHeaders: { Authorization: `Bearer ${TOKEN}` } });
    const consoleErrors = [];
    const pageErrors = [];
    const failedRequests = [];
    const apiOrigins = new Set();
    page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });
    page.on('pageerror', (e) => pageErrors.push(String(e)));
    page.on('requestfailed', (r) => failedRequests.push(`${r.method()} ${r.url()} :: ${r.failure() && r.failure().errorText}`));
    page.on('request', (r) => {
      try {
        const u = new URL(r.url());
        if (u.pathname.startsWith('/v1/') || u.pathname === '/mcp') apiOrigins.add(u.origin);
      } catch { /* ignore */ }
    });
    let status = 0;
    try {
      const resp = await page.goto(`${BASE}/#/${route}`, { waitUntil: 'networkidle', timeout: 45000 });
      status = resp ? resp.status() : 0;
      await page.waitForSelector('#root > *', { timeout: 20000 });
      await page.waitForLoadState('networkidle', { timeout: 15000 }).catch(() => {});
    } catch (e) {
      pageErrors.push('goto failed: ' + String(e));
    }
    const dom = await evaluateWithRetry(page, () => ({
      rootChildren: document.getElementById('root') ? document.getElementById('root').children.length : -1,
      navItems: document.querySelectorAll('.app-nav-item').length,
      hash: location.hash,
      title: document.title,
    })).catch((e) => ({ rootChildren: -1, navItems: 0, hash: '', title: '', evaluateError: String(e) }));
    results.push({ route, status, ...dom, consoleErrors, pageErrors, failedRequests, apiOrigins: [...apiOrigins] });
    await page.close();
  }
  await browser.close();

  console.table(results.map((r) => ({
    route: r.route, status: r.status, rootChildren: r.rootChildren, navItems: r.navItems, hash: r.hash,
    consoleErrors: r.consoleErrors.length, pageErrors: r.pageErrors.length,
    failedRequests: r.failedRequests.length, apiOrigins: r.apiOrigins.join(' '),
  })));
  for (const r of results) {
    if (r.consoleErrors.length || r.pageErrors.length || r.failedRequests.length) {
      console.log(`--- ${r.route} errors ---`);
      r.consoleErrors.forEach((e) => console.log('console:', e));
      r.pageErrors.forEach((e) => console.log('pageerror:', e));
      r.failedRequests.forEach((e) => console.log('requestfailed:', e));
    }
  }
  const bad = results.filter((r) => r.status !== 200 || r.rootChildren < 1 || r.consoleErrors.length || r.pageErrors.length);
  console.log('BAD_ROUTES=' + bad.length);
  console.log('TOTAL_CONSOLE_ERRORS=' + results.reduce((n, r) => n + r.consoleErrors.length, 0));
  console.log('TOTAL_PAGE_ERRORS=' + results.reduce((n, r) => n + r.pageErrors.length, 0));
  process.exit(bad.length ? 1 : 0);
})();
