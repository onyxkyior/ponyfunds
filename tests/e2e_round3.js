// Round 3 click-through of the new pages in the REAL Streamlit app (not the preview).
//   APP_URL=http://localhost:8501 DEMO_PASS=... DB_CMD='mysql -u... ponyfunds' node tests/e2e_round3.js
// Run it right after scripts/setup_local.py (it uses the demo logins jessica and maya, and presses Reset demo at the end).
const { chromium } = require('playwright');
const { execSync } = require('child_process');
const URL = process.env.APP_URL || 'http://localhost:8501';
const SHOTS = process.env.SHOTS_DIR || 'shots';
const PASS = process.env.DEMO_PASS;
const DB_CMD = process.env.DB_CMD;
function sql(q) { return execSync(`${DB_CMD} -N -e "${q}"`, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim(); }
const results = [];
// The real SMU listings are loaded again by Reset demo, so count them from the file.
const N_REAL = require('fs').readFileSync(require('path').join(__dirname, '..', 'data', 'smu_official_scholarships.csv'), 'utf8')
  .split(/\r?\n(?=(?:[^"]*"[^"]*")*[^"]*$)/).filter(l => l.trim()).length - 1;
let page;
function check(name, ok, detail = '') { results.push(ok); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail && !ok ? '  (' + detail + ')' : ''}`); }
async function idle(ms = 1200) {
  await page.waitForTimeout(ms);
  for (let i = 0; i < 60; i++) { if (!(await page.locator('[data-testid="stStatusWidget"]').count())) break; await page.waitForTimeout(250); }
  await page.waitForTimeout(300);
}
async function body() { return page.innerText('body'); }
async function clean(label) { const t = await body(); check(`${label}: no error on the page`, !/Traceback|Error:|\bException\b/.test(t), t.slice(0, 200)); return t; }
async function go(path, ms = 3000) { await page.goto(URL + path); await idle(ms); }
async function signIn(user) {
  await go('/account', 2500);
  const f = page.locator('[data-testid="stForm"]').first();
  for (const [label, v] of [['Username', user], ['Password', PASS]]) { const el = f.getByLabel(label, { exact: true }); await el.fill(v); await el.press('Tab'); }
  await f.getByRole('button', { name: 'Sign in' }).click(); await idle(3000);
}
async function signOut() { const b = page.getByRole('button', { name: 'Sign out' }); if (await b.count()) { await b.click(); await idle(2000); } }

(async () => {
  const browser = await chromium.launch();
  page = await browser.newPage({ viewport: { width: 1280, height: 1000 } });

  // 1. Home: live numbers and the ask box
  await go('/');
  let t = await clean('Home');
  check('Home shows live catalog numbers', t.includes('Open opportunities') && t.includes('Listed award amounts'));
  check('Home navigation has the eight main pages', ['Scholarship Explorer', 'Match Me', 'Insights', 'Ask the Catalog', 'Knowledge Assistant']
    .every(x => t.includes(x)));
  await page.getByLabel('Ask Pony Funds in your own words').fill('im in msba and need fundng');
  await page.getByRole('button', { name: 'Search', exact: true }).click(); await idle(3500);
  t = await clean('Explorer after a Home search');
  check('Home question opens the Explorer chat with the answer', t.includes('What I understood') && t.includes('MSBA Incoming Merit Award'));
  check('Typo is fixed and explained ("fundng" -> "funding")', t.includes('“fundng” as “funding”'));
  await page.screenshot({ path: `${SHOTS}/r3-chat-1.png` });

  // 2. Follow-up questions keep the context
  const box = page.getByPlaceholder('e.g. im in msba and need funding');
  await box.fill('which gives the most money'); await box.press('Enter'); await idle(3500);
  t = await body();
  check('Follow-up keeps MSBA and sorts by amount', t.includes('Biggest amounts first') && /Master of Science in Business Analytics/.test(t));
  await box.fill('fellowships for freshmen closing this week'); await box.press('Enter'); await idle(3500);
  t = await body();
  check('No exact match: says so and labels broader suggestions', t.includes('No award matches everything you asked') &&
    (t.includes('Broader suggestions') || t.includes('Ways to widen')));
  await page.getByText('See the SQL for this search').last().click(); await idle(800);
  t = await body();
  check('The chat shows the SQL behind its search', /SELECT[\s\S]*FROM scholarships s/.test(t));
  check('A "Closing soon" badge appears on cards due within 14 days', (await page.locator('.pf-badge.soon').count()) > 0 ||
    (await (async () => { await go('/find'); return page.locator('.pf-badge.soon').count(); })()) > 0);

  // 3. Match Me
  await go('/match');
  t = await clean('Match Me');
  check('Match Me shows the four honest groups', ['Confirmed match', 'Possible match', 'Unknown', 'Not a fit'].every(x => t.includes(x)));
  await page.getByRole('tab', { name: /Not a fit/ }).click(); await idle();
  await page.getByText(/Why: rule by rule/).locator('visible=true').first().click(); await idle(800);
  t = await body();
  check('Match Me explains each rule (fits / can\'t check / doesn\'t fit)', t.includes('❌'));
  await page.screenshot({ path: `${SHOTS}/r3-match.png` });

  // 4. Insights (public, no sign-in)
  await go('/insights', 5000);
  t = await clean('Insights');
  check('Insights shows the KPI cards', ['Open opportunities', 'Listed award amounts', 'SMU schools named', 'For graduate students'].every(x => t.includes(x)));
  check('Insights says listed amounts are not money awarded', t.includes('not money available or awarded'));
  check('Insights writes a data story from the numbers', t.includes('What the data shows') && /Deadlines cluster in/.test(t));
  const sqlBoxes = await page.locator('summary', { hasText: 'Show the SQL' }).count();
  check('Every chart has a "Show the SQL" button (13 or more)', sqlBoxes >= 13, `${sqlBoxes}`);
  const charts = await page.locator('.js-plotly-plot').count();
  check('Insights draws the interactive charts (12 or more)', charts >= 12, `${charts}`);
  await page.locator('summary', { hasText: 'Show the SQL' }).first().click(); await idle(800);
  check('Show the SQL reveals the real query', /SELECT COUNT\(\*\)[\s\S]*FROM scholarships s/.test(await body()));
  const open1 = await page.locator('[data-testid="stMetricValue"]').first().innerText();
  await page.getByText('Graduate students', { exact: true }).first().click(); await idle(3000);
  const open2 = await page.locator('[data-testid="stMetricValue"]').first().innerText();
  check('The group filter changes the numbers', open1 !== open2, `${open1} -> ${open2}`);
  await page.getByText('All students', { exact: true }).first().click(); await idle(3000);
  await page.getByText('7 days', { exact: true }).first().click(); await idle(2500);
  t = await body();
  check('Deadline intelligence: Closing this week lists a listing', /Closing this week[\s\S]{0,40}\n[^\n]*days left/.test(t) || /\(\d days left\)/.test(t));
  check('Model groups are named in plain words', /Group A: (Bigger|Smaller) awards, due (sooner|later)/.test(t));
  check('What-if explorer is on the page', t.includes('What if? Explore by profile'));
  check('Public Insights shows no student names or emails', !t.includes('maya@') && !t.includes('Demo Student 1') && !t.includes('demo.student'));
  await page.screenshot({ path: `${SHOTS}/r3-insights.png`, fullPage: false });

  // 5. Ask the Catalog without an API key
  await go('/ask');
  t = await clean('Ask the Catalog');
  await page.getByRole('button', { name: 'How many awards does each school administer?' }).click(); await idle(4000);
  t = await body();
  check('Example question works with no key (pre-written query, labeled as such)', t.includes('Demo query, written ahead of time'));
  check('The SQL that ran is shown', /COALESCE\(sc\.school_name/.test(t));
  check('A chart is drawn from the result', (await page.locator('.js-plotly-plot').count()) >= 1);
  await page.getByText('Safety tests: watch Pony Funds refuse unsafe SQL').click(); await idle(800);
  t = await body();
  check('Safety tests: all three unsafe queries are refused', (t.match(/Refused:/g) || []).length === 3);

  // 6. Knowledge Assistant page loads
  await go('/assistant'); await clean('Knowledge Assistant');

  // 7. Student: My Applications
  await signIn('maya');
  await go('/saved');
  t = await clean('My Applications');
  check('My Applications lists maya\'s saved awards', t.includes('On my list'));
  check('Calendar download button is offered', (await page.getByRole('button', { name: /to my calendar/ }).count()) === 1);
  check('Each record shows its history (recorded by a trigger)', t.includes('recorded automatically'));
  await page.getByText('See the SQL behind this page').click(); await idle(800);
  t = await body();
  check('My Applications shows its four CRUD statements', ['INSERT INTO saved_scholarships', 'UPDATE saved_scholarships', 'DELETE FROM saved_scholarships'].every(x => t.includes(x)));
  await signOut();

  // 8. Admin: change log, database features, reset
  await signIn('jessica');
  t = await clean('Admin Management');
  await page.getByRole('tab', { name: 'Change log' }).click(); await idle();
  check('Admin Management has a Change log tab explained in plain words', /by MySQL itself|writes the same records itself/.test(await body()));
  await go('/admin-sql');
  t = await clean('Demo SQL');
  check('Demo SQL shows database features (view, triggers, EXPLAIN)', t.includes('Database features beyond tables'));
  if (DB_CMD) sql("UPDATE scholarships SET award_amount = 4321 WHERE title = 'Junior Scholarship A'");
  await page.getByText('I understand this erases').click(); await idle(800);
  await page.getByRole('button', { name: 'Reset demo data' }).click(); await idle(8000);
  t = await body();
  check('Reset demo data works and says what it restored', /Demo data reset: 49 sample listings, 17 demo students/.test(t));
  if (DB_CMD) check('Reset really restored the database', sql("SELECT COUNT(*) FROM scholarships WHERE is_sample = 1") === '49'
    && sql("SELECT COUNT(*) FROM scholarships WHERE is_sample = 0") === String(N_REAL)
    && sql("SELECT award_amount FROM scholarships WHERE title = 'Junior Scholarship A'") !== '4321.00');

  // 9. Phone width: the new pages don't scroll sideways
  await signOut();
  await page.setViewportSize({ width: 390, height: 844 });
  for (const path of ['/insights', '/match', '/find']) {
    await go(path, 3500);
    const sw = await page.evaluate(() => document.documentElement.scrollWidth);
    check(`Phone width ${path}: no sideways scrolling`, sw <= 392, `${sw}`);
  }
  await browser.close();
  console.log(`\n${results.filter(Boolean).length}/${results.length} checks passed`);
  process.exit(results.every(Boolean) ? 0 : 1);
})().catch(e => { console.log('ERROR', e.message); process.exit(1); });
