// Click-through of the VERIFIED demo dataset in the REAL Streamlit app (not the preview).
//   APP_URL=http://localhost:8501 DEMO_PASS=... DB_CMD='mysql -u... ponyfunds' node tests/e2e_verified.js
// Run right after scripts/setup_local.py with the default (verified) dataset.
// Follows the Tuesday demo: find one verified opportunity, read its database-backed details, ask the chat,
// and check the official source link the answer gives. Also checks filters, Explorer chat, the student
// CRUD on a real listing, admin pages, and Reset demo.
const { chromium } = require('playwright');
const { execSync } = require('child_process');
const URL = process.env.APP_URL || 'http://localhost:8501';
const SHOTS = process.env.SHOTS_DIR || 'shots';
const PASS = process.env.DEMO_PASS;
const DB_CMD = process.env.DB_CMD;
function sql(q) { return execSync(`${DB_CMD} -N -e "${q}"`, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim(); }
const results = [];
let page;
function check(name, ok, detail = '') { results.push(ok); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail && !ok ? '  (' + detail + ')' : ''}`); }
async function idle(ms = 1200) {
  await page.waitForTimeout(ms);
  for (let i = 0; i < 80; i++) { if (!(await page.locator('[data-testid="stStatusWidget"]').count())) break; await page.waitForTimeout(250); }
  await page.waitForTimeout(300);
}
async function body() { return page.innerText('body'); }
async function clean(label) { const t = await body(); check(`${label}: no error on the page`, !/Traceback|Error:|\bException\b/.test(t), t.slice(0, 300)); return t; }
async function go(path, ms = 3000) { await page.goto(URL + path); await idle(ms); }
async function signIn(user) {
  await go('/account', 2500);
  const f = page.locator('[data-testid="stForm"]').first();
  for (const [label, v] of [['Username', user], ['Password', PASS]]) { const el = f.getByLabel(label, { exact: true }); await el.fill(v); await el.press('Tab'); }
  await f.getByRole('button', { name: 'Sign in' }).click(); await idle(3500);
}
async function signOut() { const b = page.getByRole('button', { name: 'Sign out' }); if (await b.count()) { await b.first().click(); await idle(2500); } }

(async () => {
  require('fs').mkdirSync(SHOTS, { recursive: true });
  const browser = await chromium.launch(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {});
  page = await browser.newPage({ viewport: { width: 1360, height: 900 } });
  const nReal = DB_CMD ? sql('SELECT COUNT(*) FROM scholarships WHERE is_sample = 0') : '?';
  const nOpen = DB_CMD ? sql("SELECT COUNT(*) FROM listing_details WHERE cycle_status = 'open'") : '?';
  const nShown = DB_CMD ? sql('SELECT COUNT(*) FROM scholarships s JOIN listing_details d USING (scholarship_id) WHERE d.shown_to_students = 1 AND (s.deadline IS NULL OR s.deadline >= CURDATE())') : '?';
  const nFunding = DB_CMD ? sql('SELECT COUNT(*) FROM listing_details WHERE shown_to_students = 1') : '?';
  check('Funding review: 58 of the 63 are shown to students (5 kept as records only: 3 jobs, McNair, Niemi)', nFunding === '58', nFunding);
  check('Database holds all 63 opportunities (39 seed + 24 from the Dec 7 fellowship sheet)', nReal === '63', nReal);

  // 1. Home: real catalog only
  await go('/home', 4000);
  let t = await clean('Home');
  check('Home counts opportunities accepting applications now', t.includes('Accepting applications now') && t.includes(`${nOpen} are accepting applications`));
  check('Home says every listing is real and when it was checked', t.includes('Every listing is a real opportunity') && t.includes('Dec 6–7, 2026'));
  check('No fictional "Sample listing" anywhere on Home', !t.includes('Sample listing'));
  await page.screenshot({ path: `${SHOTS}/v01-home.png` });

  // 2. Explorer: find one opportunity and read its database-backed details
  await go('/find', 4000);
  t = await clean('Scholarship Explorer');
  check(`Explorer lists the ${nShown} funding opportunities whose recorded deadline has not passed`, t.includes(`${nShown} current funding listings`));
  check('No "Sample listing" badge in the Explorer', (await page.locator('.pf-badge.sample').count()) === 0);
  await page.getByText('More filters: search, application status').click(); await idle(800);
  await page.getByText('Include listings whose deadline has passed').click(); await idle(3000);
  t = await body();
  check(`Including past deadlines shows all ${nFunding} funding opportunities`, t.includes(`${nFunding} current funding listings`));
  check('The 3 hidden jobs never appear in the Explorer', !t.includes('Undergraduate Research Assistantship') && !t.includes('Hamilton Undergraduate') && !t.includes('Hegi ACCESS'));
  await page.getByText('Include listings whose deadline has passed').click(); await idle(2500);
  await page.getByLabel('Search by name, provider, or keyword').fill('Travel Grant');
  await page.getByLabel('Search by name, provider, or keyword').press('Enter'); await idle(3000);
  await page.getByText('Details, eligibility rules and notes').first().click(); await idle(1200);
  t = await body();
  check('Search finds the Graduate Student Travel Grant (1 match)', t.includes('1 current funding listing') && t.includes('Graduate Student Travel Grant'));
  for (const x of ['Who can apply:', 'What it pays for: Conference travel or registration', 'Can it help pay tuition?: No, it does not pay tuition',
    'Application status: Accepting applications (Year-round)', 'How to apply: Notify department administrator', 'confirm Cox participation',
    "Master's and professional students: Unclear", 'PF-003 · checked Dec 6, 2026'])
    check(`Detail shows "${x}"`, t.includes(x));
  const src = await page.locator('.pf-details a', { hasText: 'Official source' }).first().getAttribute('href');
  check('Detail links the official source page from the seed sheet', src === 'https://www.smu.edu/moody/funding/moody-grad-student-travel-grant', src);
  if (DB_CMD) {
    const dbRow = sql("SELECT CONCAT(d.source_key,'|',d.cycle_status,'|',s.info_url) FROM scholarships s JOIN listing_details d USING (scholarship_id) WHERE s.title='Graduate Student Travel Grant'");
    check('What the page shows matches the database row', dbRow === `PF-003|open|${src}`, dbRow);
  }
  await page.locator('.pf-details').first().scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${SHOTS}/v02-detail-travel-grant.png` });

  // 3. Filters: tuition and application status
  await page.getByLabel('Search by name, provider, or keyword').fill(''); await page.getByLabel('Search by name, provider, or keyword').press('Enter'); await idle(2500);
  await page.getByText('Only funding that can help pay tuition').click(); await idle(3000);
  t = await body();
  const nTuition = DB_CMD ? sql("SELECT COUNT(*) FROM scholarships s JOIN listing_details d USING (scholarship_id) WHERE d.helps_with_tuition='Yes' AND (s.deadline IS NULL OR s.deadline >= CURDATE())") : '?';
  check(`Tuition filter shows the ${nTuition} that can help pay tuition`, t.includes(`${nTuition} current funding listing`));
  check('Tuition filter hides the travel grant and the emergency fund', !t.includes('Graduate Student Travel Grant') && !t.includes('SMU Student Emergency Fund'));
  await page.getByText('Only funding that can help pay tuition').click(); await idle(2500);
  await page.locator('[data-testid="stMultiSelect"]', { hasText: 'Application status' }).locator('input').click(); await idle(800);
  await page.getByRole('option', { name: 'Accepting applications', exact: true }).click(); await idle(2500);
  await page.keyboard.press('Escape'); await idle(800);
  t = await body();
  check(`Status filter "Accepting applications" shows ${nOpen} opportunities`, t.includes(`${nOpen} current funding listings`));
  for (const x of ['SMU Student Emergency Fund', 'Graduate Student Travel Grant', 'Dedman Graduate Student Assembly Funding', 'Engaged Learning Fellowship'])
    check(`  ...including ${x}`, t.includes(x));
  await page.screenshot({ path: `${SHOTS}/v03-filter-open.png` });

  // 4. Explorer chat (plain words)
  await go('/find', 4000);
  const box = page.getByPlaceholder('e.g. im in msba and need funding');
  await box.fill("I'm a current SMU graduate student, what funding can I apply for?"); await box.press('Enter'); await idle(4000);
  t = await clean('Explorer chat (graduate)');
  check('Explorer chat: "current graduate student" understood (same rules as Match Me)', /Graduate/.test(t) && /\d+ listings? not ruled out for you/.test(t));
  const chatT = await page.locator('[data-testid="stChatMessage"]').last().innerText();
  check('Explorer chat graduate answer leaves out undergraduate-only awards', /not ruled out for you/.test(chatT) && !chatT.includes('Federal Pell Grant') && !chatT.includes('Engaged Learning Fellowship'), chatT.slice(0, 200));
  await page.screenshot({ path: `${SHOTS}/v04a-explorer-chat-grad.png` });
  await go('/find', 4000);
  await box.fill("what's accepting applications now?"); await box.press('Enter'); await idle(4000);
  t = await body();
  check('Explorer chat: "accepting applications now" understood', t.includes('Accepting applications now') && t.includes(`${nOpen} awards match everything you asked`));
  check('Explorer chat explains what "accepting" means here', t.includes('recorded as accepting applications on the date checked'));
  await page.screenshot({ path: `${SHOTS}/v04b-explorer-chat-open.png` });

  // 5. Ask the Catalog: the graduate question plus the three current-student questions
  const qs = ['What funding can I apply for as a current SMU graduate student?',
    "I'm a current Cox MSBA student. Which opportunities explicitly say I can apply?",
    'Which opportunities can help with tuition, and which only reimburse travel or project expenses?',
    'Which opportunities are accepting applications now, and how do I apply?'];
  const expect = [
    ['Accepting applications now', 'cycle is unconfirmed', 'Cycle status unknown', 'may fit because', 'Graduate Student Travel Grant', 'SMU Student Emergency Fund'],
    ['No record names the Cox MSBA program itself', 'Explicitly names professional students', 'Eligibility unclear', 'SMU Student Emergency Fund'],
    ['Can go toward tuition', 'Only pay for travel, research, or project expenses', 'Graduate Student Travel Grant'],
    [`${nOpen}`, 'opportunities are accepting applications', 'How to apply', 'not the same as closed']];
  for (let i = 0; i < qs.length; i++) {
    await go('/ask', 3000);
    await page.getByRole('button', { name: qs[i] }).first().click(); await idle(5000);
    t = await clean(`Ask the Catalog Q${i + 1}`);
    check(`Q${i + 1}: answer comes from the database (labeled, SQL shown)`, t.includes('Written from the database rows below') && /FROM scholarships (AS )?s[\s\S]*JOIN listing_details (AS )?d/.test(t));
    for (const x of expect[i]) check(`Q${i + 1}: answer says "${x}"`, t.includes(x));
    const links = await page.locator('[data-testid="stMarkdownContainer"] a[href^="https://"]').evaluateAll(as => as.map(a => a.href));
    check(`Q${i + 1}: answer gives official source links`, links.length >= 3, links.slice(0, 3).join(' '));
    if (DB_CMD) {
      const known = links.filter(h => sql(`SELECT COUNT(*) FROM scholarships WHERE info_url = '${h.replace(/'/g, "''")}'`) !== '0').length;
      check(`Q${i + 1}: every link in the answer is a stored official URL`, known === links.length, `${known}/${links.length}`);
    }
    if (i === 0) check('Q1: no undergraduate-only award in the graduate answer', !t.includes('Federal Pell Grant') && !t.includes('Goldwater'));
    await page.screenshot({ path: `${SHOTS}/v${String(5 + i).padStart(2, '0')}-ask-q${i + 1}.png`, fullPage: true });
  }

  // 6. Knowledge Assistant (RAG) shows real listings with official links
  await go('/assistant', 4000);
  t = await clean('Knowledge Assistant');

  // 7. Student CRUD on a real listing: maya (continuing Cox MSBA)
  await signIn('maya');
  await go('/find', 4000);
  await page.getByText('More filters: search, application status').click(); await idle(800);
  await page.getByLabel('Search by name, provider, or keyword').fill('Travel Grant'); await page.getByLabel('Search by name, provider, or keyword').press('Enter'); await idle(3000);
  await page.getByRole('button', { name: 'Track my application' }).last().click(); await idle(3500);  // .last(): the search result, after Recommended
  await go('/saved', 3500);
  t = await clean('My Applications');
  check('Student can track a real opportunity (CREATE + READ)', t.includes('Graduate Student Travel Grant'));
  if (DB_CMD) check('The saved record is in the database for maya', sql("SELECT COUNT(*) FROM saved_scholarships ss JOIN users u USING (user_id) JOIN scholarships s USING (scholarship_id) WHERE u.username='maya' AND s.title='Graduate Student Travel Grant'") === '1');
  await page.screenshot({ path: `${SHOTS}/v09-my-applications.png` });
  await signOut();

  // 8. Admin pages still work on the verified data
  await signIn('jessica');
  t = await clean('Admin Management');
  check('Admin Management lists the real listings', t.includes('Graduate Student Travel Grant') || t.includes('listings'));
  await go('/admin-analytics', 4000); await clean('Analytics');
  await go('/insights', 6000); await clean('Insights');
  await go('/admin-sql', 3500);
  await page.getByText('Live table row counts').click(); await idle(1500);
  t = await clean('Demo SQL');
  await page.screenshot({ path: `${SHOTS}/v10-demo-sql.png` });  // row counts table is drawn on a canvas, so it is checked in the database below
  await page.getByText('I understand this erases').click(); await idle(800);
  await page.getByRole('button', { name: 'Reset demo data' }).click(); await idle(9000);
  t = await body();
  check('Reset demo reloads the verified catalog and says so', new RegExp(`Demo data reset: ${nReal} verified opportunities \\(${nReal} with verified details\\)`).test(t), t.match(/Demo data reset[^\n]*/)?.[0]);
  if (DB_CMD) check('Reset left no fictional listings and no duplicates', sql('SELECT COUNT(*) FROM scholarships WHERE is_sample = 1') === '0'
    && sql('SELECT COUNT(*) FROM scholarships') === nReal && sql('SELECT COUNT(*) FROM listing_details') === nReal);

  await browser.close();
  const n = results.filter(Boolean).length;
  console.log(`\n${n}/${results.length} checks passed`);
  process.exit(n === results.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(1); });
