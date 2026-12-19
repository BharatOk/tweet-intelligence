const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = process.env.SMOKE_BASE || 'http://127.0.0.1:3011';
const TOKEN = fs.readFileSync(path.join(__dirname, '..', '.bridge_token'), 'utf8').trim();
const SEQUENCE = ['overview', 'channels', 'diagnostics', 'library', 'settings', 'errors', 'linkedin', 'rejected', 'overview'];

(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true });
  const page = await browser.newPage({ extraHTTPHeaders: { Authorization: `Bearer ${TOKEN}` } });
  const consoleErrors = [];
  const pageErrors = [];
  const failed = [];
  page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });
  page.on('pageerror', (e) => pageErrors.push(String(e)));
  page.on('requestfailed', (r) => failed.push(`${r.method()} ${r.url()} :: ${r.failure() && r.failure().errorText}`));

  // Delay API responses so every route switch happens while fetches are in flight.
  await page.route('**/v1/**', async (route) => {
    await new Promise((r) => setTimeout(r, 350));
    try {
      await route.continue();
    } catch { /* request cancelled by the app while in flight - expected */ }
  });

  await page.goto(`${BASE}/#/overview`, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await page.waitForSelector('#root > *', { timeout: 20000 });

  let switches = 0;
  for (let round = 0; round < 3; round++) {
    for (const route of SEQUENCE) {
      await page.evaluate((r) => { location.hash = `#/${r}`; }, route);
      await page.waitForTimeout(120);
      switches++;
    }
  }
  await page.waitForTimeout(2000);

  const state = await page.evaluate(() => ({
    hash: location.hash,
    navItems: document.querySelectorAll('.app-nav-item').length,
    rootChildren: document.getElementById('root') ? document.getElementById('root').children.length : -1,
    hasErrorBoundary: /Interface error\. Open diagnostics/.test(document.body.innerText || ''),
  }));

  await browser.close();
  console.log(JSON.stringify({ switches, state, consoleErrors, pageErrors, failedRequests: failed }, null, 2));
  const bad = consoleErrors.length > 0 || pageErrors.length > 0 || state.navItems === 0 || state.hasErrorBoundary || state.rootChildren < 1;
  console.log(`INTERRUPT_${bad ? 'FAIL' : 'PASS'} switches=${switches} console_errors=${consoleErrors.length} page_errors=${pageErrors.length} failed_requests=${failed.length}`);
  process.exit(bad ? 1 : 0);
})();
