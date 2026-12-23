// No tracking, checked in a real browser: a new visitor opens every public page and then signs in.
// Fails if the browser contacts any other site, or if any cookie or stored item appears that is
// not on the "needed to run the site" list below. The app's own code has nothing to ask
// about, so there is no cookie banner. Streamlit's hosting adds trackers of its own (see the Privacy
// note page). If you ever add analytics, load them only after the visitor clicks Accept.
// Usage: node tests/e2e_no_tracking.js http://localhost:8501 [username password]
const { chromium } = require('playwright');
const base = process.argv[2] || 'http://localhost:8501';
const [user, password] = process.argv.slice(3);
const PAGES = ['', 'find', 'match', 'international', 'insights', 'ask', 'assistant', 'how-it-works', 'suggest', 'privacy', 'account'];
const NEEDED_COOKIES = ['_streamlit_xsrf', 'ponyfunds_auth'];   // form security, staying signed in
const NEEDED_STORAGE = /^stActiveTheme-/;                       // light or dark mode
let fail = 0;
const ok = (c, m) => { if (!c) fail++; console.log(c ? 'PASS' : 'FAIL', m); };

async function visit(browser, path, act) {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const others = new Set();
  const note = (url) => { const u = new URL(url); if (/^(http|ws)/.test(u.protocol) && u.host !== new URL(base).host) others.add(u.host + u.pathname); };
  page.on('websocket', (w) => note(w.url()));
  ctx.on('request', (r) => note(r.url()));
  await page.goto(`${base}/${path}`);
  await page.locator('.pf-footer').waitFor({ timeout: 90000 });   // the footer is drawn last
  if (act) await act(page);
  await page.waitForTimeout(5000);                                // late trackers would show up here
  const cookies = (await ctx.cookies()).map((c) => c.name);
  const stored = await page.evaluate(() => [...Object.keys(localStorage), ...Object.keys(sessionStorage)]);
  const name = '/' + path + (act ? ' (signed in)' : '');
  ok(!others.size, `${name}: contacts no other site ${[...others].join(', ')}`);
  const extra = [...cookies.filter((c) => !NEEDED_COOKIES.includes(c)), ...stored.filter((k) => !NEEDED_STORAGE.test(k))];
  ok(!extra.length, `${name}: stores only what the site needs ${extra.join(', ')}`);
  if (act) ok(cookies.includes('ponyfunds_auth'), `${name}: sign-in worked`);
  await ctx.close();
}

(async () => {
  const browser = await chromium.launch();
  await Promise.all(PAGES.map((p) => visit(browser, p)));
  if (user) {
    await visit(browser, 'account', async (page) => {
      await page.getByLabel('Username').first().fill(user);
      await page.getByLabel('Password').first().fill(password);
      await page.locator('[data-testid="stFormSubmitButton"] button').first().click();
      await page.getByText('Signed in as').waitFor({ timeout: 60000 });
    });
  }
  await browser.close();
  console.log(fail ? `${fail} FAILED` : 'ALL PASSED');
  process.exit(fail ? 1 : 0);
})();
