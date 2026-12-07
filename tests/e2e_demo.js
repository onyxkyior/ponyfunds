// End-to-end check of the classroom demo path against a running app.
//   APP_URL=http://localhost:8501 ADMIN_USER=... ADMIN_PASS=... DB_CMD='mysql -u... ponyfunds' node tests/e2e_demo.js
// DB_CMD (optional) lets the test read saved records straight from the database.
// Needs Playwright (npm i playwright). Screenshots go to SHOTS_DIR.
const { chromium } = require('playwright');
const URL = process.env.APP_URL || 'http://localhost:8501';
const SHOTS = process.env.SHOTS_DIR || 'shots';
const DB_CMD = process.env.DB_CMD;
const { execSync } = require('child_process');
function sql(q) { return execSync(`${DB_CMD} -N -e "${q}"`, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim(); }
const ADMIN_USER = process.env.ADMIN_USER, ADMIN_PASS = process.env.ADMIN_PASS;
const stamp = Date.now().toString().slice(-5);
const S1 = 'junior' + stamp, S2 = 'msba' + stamp, PW = 'DemoPass-123';
const results = [];
let page;

function check(name, ok, detail = '') { results.push({ name, ok }); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? '  (' + detail + ')' : ''}`); }
async function idle(ms = 900) {
  await page.waitForTimeout(ms);
  for (let i = 0; i < 40; i++) {
    const running = await page.locator('[data-testid="stStatusWidget"]').count();
    if (!running) break; await page.waitForTimeout(250);
  }
  await page.waitForTimeout(300);
}
async function shot(n) { await page.screenshot({ path: `${SHOTS}/${n}.png`, fullPage: false }); }
async function body() { return page.innerText('body'); }
async function nav(label) {
  const link = page.getByRole('link', { name: label, exact: true }).first();
  // Smaller pages sit under the "More" or "Admin" menus: open each until the link shows.
  for (const section of ['More', 'Admin']) {
    if (await page.getByRole('link', { name: label, exact: true }).first().isVisible().catch(() => false)) break;
    const menu = page.locator('[data-testid="stTopNavSection"]').filter({ hasText: section });
    if (await menu.count()) { await menu.first().click(); await page.waitForTimeout(500); }
  }
  const again = page.getByRole('link', { name: label, exact: true }).first();
  if (await again.isVisible().catch(() => false)) await again.click();
  else await page.getByText(label, { exact: true }).last().click();
  await idle(1500);
}
async function hasInputValue(v) { return page.evaluate(v => [...document.querySelectorAll('input,textarea')].some(i => i.value === v), v); }
async function card(title) { return page.locator('[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stVerticalBlock"]').filter({ has: page.locator('.pf-title', { hasText: new RegExp('^' + title + '$') }) }).last(); }
async function fillLabel(scope, label, value) { const el = scope.getByLabel(label, { exact: true }); await el.fill(value); await el.press('Tab'); }
async function pickSelect(scope, label, option) {
  const cb = scope.getByRole('combobox', { name: label, exact: true });
  for (let attempt = 0; attempt < 3; attempt++) {
    await cb.scrollIntoViewIfNeeded(); await cb.click(); await page.waitForTimeout(400);
    const opt = page.getByRole('option', { name: option, exact: true });
    if (await opt.isVisible().catch(() => false)) { await opt.click(); await page.waitForTimeout(300); return; }
    await page.keyboard.press('Escape'); await page.waitForTimeout(300);
  }
  throw new Error(`option "${option}" not found in "${label}"`);
}
async function signIn(user, pw) {
  await page.goto(URL + '/account'); await idle(2500);
  const f = page.locator('[data-testid="stForm"]').first();
  await fillLabel(f, 'Username', user); await fillLabel(f, 'Password', pw);
  await f.getByRole('button', { name: 'Sign in' }).click(); await idle(2500);
}
async function signOut() { await page.getByRole('button', { name: 'Sign out' }).click(); await idle(2000); }
async function signUp(user, name, year, opts = {}) {
  await page.getByRole('radio', { name: 'Create account' }).first().click(); await idle();
  const f = page.locator('[data-testid="stForm"]').first();
  await fillLabel(f, 'Your name', name); await fillLabel(f, 'Username', user);
  await fillLabel(f, 'Email', user + '@example.edu');
  await fillLabel(f, 'Password', PW); await fillLabel(f, 'Confirm password', PW);
  await pickSelect(f, 'Class year', year);
  if (opts.degree) await pickSelect(f, 'If graduate: degree', opts.degree);
  if (opts.school) await pickSelect(f, 'School (optional)', opts.school);
  if (opts.status) await pickSelect(f, 'Incoming or continuing?', opts.status);
  await f.getByRole('button', { name: 'Create account' }).click(); await idle(2000);
}
async function signInHere(user) {
  const f = page.locator('[data-testid="stForm"]').first();
  await fillLabel(f, 'Username', user); await fillLabel(f, 'Password', PW);
  await f.getByRole('button', { name: 'Sign in' }).click(); await idle(3000);
}
async function seg(name) { await page.getByRole('radio', { name, exact: true }).first().click(); await idle(); }
async function count() { const m = (await body()).match(/(\d+) awards? match/); return m ? parseInt(m[1]) : NaN; }
async function occurrences(title) { return page.locator('.pf-title', { hasText: new RegExp('^' + title + '$') }).count(); }

(async () => {
  const browser = await chromium.launch();
  // colorScheme 'dark' imitates a phone or laptop set to dark mode: the app must still open in light mode.
  page = await browser.newPage({ viewport: { width: 1300, height: 950 }, colorScheme: 'dark' });
  require('fs').mkdirSync(SHOTS, { recursive: true });
  let t, c;

  // 1. Home page
  await page.goto(URL); await page.waitForSelector('.pf-wordmark', { timeout: 60000 }); await idle(1500);
  t = await body();
  check('Opens on Home with the exact headline and sub-text', t.includes('A simpler way to fund your education.')
    && t.includes('Explore scholarships and fellowships for SMU students. See who qualifies, which awards come with admission, and where to apply.'));
  check('Founder section text is exact', t.includes("We're Jessica Ogwuru and Raissa Umwali, two SMU students who wanted one place to look for funding. Some opportunities appear on admissions pages, others arrive in department emails, and it can be hard to know which ones still apply to you. We built Pony Funds to make that search easier."));
  check('Identified as a student-built project, not an official SMU site', t.includes('Student-built project') && t.includes('not an official SMU website'));
  const colors = await page.evaluate(() => {
    const h1 = getComputedStyle(document.querySelector('.pf-hero h1')).color;
    const btn = [...document.querySelectorAll('button')].find(b => b.innerText.trim() === 'Search');
    return { h1, btn: getComputedStyle(btn).backgroundColor, bg: getComputedStyle(document.querySelector('.stApp')).backgroundColor };
  });
  check('SMU blue headings, SMU red primary button, white background (even when the device is in dark mode)',
    colors.h1 === 'rgb(53, 76, 161)' && colors.btn === 'rgb(204, 0, 53)' && colors.bg === 'rgb(255, 255, 255)', JSON.stringify(colors));
  await shot('01-home');
  await page.keyboard.press('Tab'); await page.keyboard.press('Tab'); await page.keyboard.press('Tab');
  const focus = await page.evaluate(() => { const a = document.activeElement; const cs = getComputedStyle(a); return { tag: a.tagName, outline: cs.outlineStyle + ' ' + cs.outlineWidth }; });
  check('Keyboard focus is visible', focus.outline.startsWith('solid') && focus.outline !== 'solid 0px', JSON.stringify(focus));
  await page.getByRole('button', { name: 'Browse scholarships' }).click(); await idle(2000);
  t = await body(); check('"Browse scholarships" opens Find Scholarships', t.includes('1. Your class year'));
  await page.locator('a.pf-wordmark').click(); await idle(2000);
  t = await body(); check('Clicking the wordmark returns home', t.includes('A simpler way to fund your education.'));
  // Home cards are clickable and lead to real explanations
  await page.locator('.st-key-card-how').click({ position: { x: 60, y: 120 } }); await idle(2500);
  t = await body(); check('Clicking the "How am I considered?" card opens its explanation', page.url().includes('how-it-works')
    && t.includes('1. How am I considered?') && t.includes('Automatic with admission.') && t.includes('Department nomination.'));
  await page.locator('a.pf-wordmark').click(); await idle(2000);
  await page.locator('.st-key-card-next').click({ position: { x: 60, y: 120 } }); await idle(2500);
  t = await body(); check('Clicking the "What do I do next?" card opens next steps', t.includes('1. What do I do next?') && t.includes('View admissions details'));
  await page.locator('a.pf-wordmark').click(); await idle(2000);
  await page.locator('.st-key-card-fit').click({ position: { x: 60, y: 120 } }); await idle(2500);
  t = await body(); check('Clicking the "What funding fits me?" card opens Find Scholarships', t.includes('1. Your class year'));
  // Display setting: Light by default, Dark on request, back to Light
  await page.getByRole('button', { name: /Display/ }).click(); await idle(600);
  await page.getByRole('radio', { name: 'Dark', exact: true }).click(); await idle(2000); await page.keyboard.press('Escape'); await idle(500);
  const darkBg = await page.evaluate(() => getComputedStyle(document.querySelector('.stApp')).backgroundColor);
  await shot('01b-dark-mode');
  await page.getByRole('button', { name: /Display/ }).click(); await idle(600);
  await page.getByRole('radio', { name: 'Light', exact: true }).click(); await idle(2000); await page.keyboard.press('Escape'); await idle(500);
  const lightBg = await page.evaluate(() => getComputedStyle(document.querySelector('.stApp')).backgroundColor);
  check('Display setting switches to Dark and back to Light', darkBg === 'rgb(17, 21, 34)' && lightBg === 'rgb(255, 255, 255)', darkBg + ' / ' + lightBg);
  // Freshman + law school: a clear message and sensible options instead of a confusing list
  await seg('Freshman'); await pickSelect(page, 'School', 'Dedman School of Law');
  t = await body(); check('Freshman + law school explains the mismatch', t.includes('Dedman School of Law does not admit freshmen') && t.includes('Juris Doctor (J.D.)'));
  await shot('01c-freshman-law');
  await page.getByRole('button', { name: 'Show Pre-Law awards for freshmen' }).click(); await idle(2500);
  t = await body(); check('"Show Pre-Law awards" switches to Pre-Law awards at every school', (await occurrences('First-Year Pre-Law Scholars Award')) === 1 && !t.includes('does not admit freshmen'));
  await seg('Graduate'); await pickSelect(page, 'School', 'Dedman School of Law');
  { const cb = page.getByRole('combobox', { name: 'Program (optional)', exact: true }); await cb.click(); await idle(500);
    const opts = await page.getByRole('option').allInnerTexts(); await page.keyboard.press('Escape');
    check('Law school lists its programs (J.D., LL.M., S.J.D.)', ['Juris Doctor (J.D.)', 'Master of Laws (LL.M.)', 'Doctor of the Science of Law (S.J.D.)'].every(o => opts.includes(o)), opts.join('|')); }
  await page.goto(URL + '/find'); await idle(3000);
  await page.locator('a.pf-wordmark').click(); await idle(2000);
  await nav('Knowledge Assistant');
  check('Find Scholarships is reachable from other pages (header button)', await page.getByRole('button', { name: 'Explore' }).isVisible());
  await page.getByRole('button', { name: 'Explore' }).click(); await idle(2000);

  // 2. Incoming Cox MSBA applicant
  const total = await count();
  await seg('Graduate'); await seg("Master's");
  await pickSelect(page, 'School', 'Cox School of Business'); await idle();
  await pickSelect(page, 'Program (optional)', 'Master of Science in Business Analytics (MSBA)'); await idle();
  await seg('Incoming student');
  t = await body(); const msba = await count();
  c = await card('MSBA Incoming Merit Award');
  const ct = await c.innerText();
  check('Incoming Cox MSBA applicant finds an automatic award', ct.includes('Automatic with admission')
    && ct.includes('You are considered when you submit your application to the Cox MSBA program')
    && (await c.getByRole('button', { name: /View admissions details/ }).count()) > 0, `${total} -> ${msba} awards`);
  check('Program filter excludes unrelated programs (no MBA grant, no J.D., no PhD awards)',
    !t.includes('Professional Program Grant A') && !t.includes('Law Entering Class Scholarship') && !t.includes('PhD Fellowship A'));
  check('University-wide award shows alongside Cox awards, exactly once', (await occurrences('Mustang All-Class Service Award')) === 1
    && /for Cox School of Business and \d+ open to all SMU schools/.test(t));
  check('Renewal GPA is shown as a renewal rule only', ct.includes('Keep at least a 3.00 GPA to renew. This is not a requirement to win it.')
    && !/WHO IS ELIGIBLE[^]*3\.00[^]*HOW RECIPIENTS/i.test(ct));
  await c.screenshot({ path: `${SHOTS}/02-msba-automatic-award.png` });
  await shot('02-msba-filter');

  // 3. Continuing undergraduate
  await seg('Junior'); await pickSelect(page, 'School', 'All schools'); await seg('Continuing student');
  t = await body();
  c = await card('Junior Scholarship A');
  check('Continuing undergraduate finds a separate-application award',
    (await c.innerText()).includes('Separate application') && (await c.getByRole('button', { name: /Apply on provider site/ }).count()) > 0
    && (await c.getByRole('button', { name: 'Track my application' }).count()) > 0);
  check('Incoming-only awards are hidden for continuing students', !t.includes('Freshman Scholarship A'));
  const nom = await card('Upperclass Fellowship A');
  check('Sample listings are labeled and their links are disabled', (await nom.innerText()).includes('Sample listing')
    && await c.getByRole('button', { name: /Apply on provider site/ }).isDisabled());

  // 4. Guest saves -> account -> back to the listing
  await c.getByRole('button', { name: 'Save', exact: true }).click(); await idle(2500);
  t = await body(); check('Save as guest asks to sign in', t.includes('Sign in or create a free student account to save'));
  await signUp(S1, 'Demo Junior', 'Junior', { school: 'Cox School of Business', status: 'Continuing' });
  t = await body(); check('Student account created', t.includes('Account created for ' + S1));
  await signInHere(S1);
  t = await body();
  await page.getByText('You just picked this one').first().waitFor({ timeout: 10000 }).catch(() => {}); t = await body();
  check('After sign-in, returns to the listing and saves it', t.includes('You just picked this one') && /In my list: Saved/.test(t)
    && (await occurrences('Junior Scholarship A')) >= 1);
  check('Recommendations explain why, without probabilities', t.includes('Recommended for you') && t.includes("Why it's here")
    && t.includes('it does not predict who receives them') && !/probab|% chance/i.test(t));
  await shot('03-returned-to-listing');

  // 5. Student CRUD: create (done), read, update, re-read after sign-out, delete
  await nav('My Applications'); t = await body();
  check('Read: My Saved lists the record', t.includes('Junior Scholarship A'));
  let sc = await card('Junior Scholarship A');
  await sc.getByRole('combobox', { name: 'Status' }).click();
  const opts = await page.getByRole('option').allInnerTexts();
  await page.getByRole('option', { name: 'Applying', exact: true }).click();
  await fillLabel(sc, 'Note (optional)', 'Asked Prof. Lee for a letter');
  await sc.getByRole('button', { name: 'Update' }).click(); await idle(2000);
  t = await body(); check('Update: status Applying with a note', t.includes('Updated “Junior Scholarship A”') && await hasInputValue('Asked Prof. Lee for a letter'));
  check('Separate-application award offers Saved / Applying / Applied', opts.join('|') === 'Saved|Applying|Applied', opts.join('|'));
  if (DB_CMD) {
    const row = sql(`SELECT ss.status, ss.notes FROM saved_scholarships ss JOIN users u USING (user_id) WHERE u.username='${S1}'`);
    check('The update is stored in the database', row === 'Applying\tAsked Prof. Lee for a letter', row);
  }
  await signOut();
  t = await body(); check('Signed out (back on Home)', t.includes('You are signed out') || t.includes('A simpler way'));
  await page.goto(URL + '/account'); await idle(2500); await signInHere(S1);
  await nav('My Applications');
  await page.locator('.pf-title', { hasText: 'Junior Scholarship A' }).first().waitFor({ timeout: 15000 }).catch(() => {});
  await page.locator('[data-testid="stSelectbox"]').first().waitFor({ timeout: 15000 }).catch(() => {}); t = await body();
  check('Re-read after signing in again: status and note persisted', t.includes('Junior Scholarship A') && await hasInputValue('Asked Prof. Lee for a letter')
    && (await page.getByRole('combobox', { name: 'Status', exact: true }).first().inputValue()) === 'Applying');
  await shot('05-my-saved');
  sc = await card('Junior Scholarship A');
  await sc.getByRole('button', { name: 'Remove' }).click(); await idle(1500);
  await page.getByRole('button', { name: 'Yes, remove' }).click(); await idle(2000);
  t = await body(); check('Delete: record removed after confirmation', t.includes('Removed “Junior Scholarship A”') && t.includes('Nothing saved yet'));
  if (DB_CMD) check('The delete is reflected in the database', sql(`SELECT COUNT(*) FROM saved_scholarships ss JOIN users u USING (user_id) WHERE u.username='${S1}'`) === '0');
  await signOut();

  // 6. MSBA student: automatic award uses admission wording, profile, recommendations
  await page.goto(URL + '/account'); await idle(2000);
  await signUp(S2, 'Demo MSBA', 'Graduate', { degree: "Master's", school: 'Cox School of Business', status: 'Incoming' });
  await signInHere(S2);
  await nav('My Profile');
  await pickSelect(page, 'Program', 'Master of Science in Business Analytics (MSBA)');
  await page.getByRole('button', { name: 'Save profile' }).click(); await idle(2000);
  await nav('Scholarship Explorer');
  const rec = await page.locator('[data-testid="stExpander"]').first().innerText();
  check('MSBA profile recommends the MSBA award first, as a program match', rec.indexOf('MSBA Incoming Merit Award') > -1
    && rec.indexOf("Why it's here: it is for your program.") > -1, rec.split('\n').slice(0, 6).join(' | '));
  c = await card('MSBA Incoming Merit Award');
  check('Track application is not offered for an automatic award', (await c.getByRole('button', { name: /Track/ }).count()) === 0);
  await c.getByRole('button', { name: 'Save', exact: true }).first().click(); await idle(2000);
  await nav('My Applications');
  sc = await card('MSBA Incoming Merit Award');
  await sc.getByRole('combobox', { name: 'Status' }).click();
  const opts2 = await page.getByRole('option').allInnerTexts(); await page.keyboard.press('Escape');
  check('Automatic award offers Saved / Applied for admission (no application-tracking words)', opts2.join('|') === 'Saved|Applied for admission', opts2.join('|'));
  await signOut();

  // 7. Public suggestion
  await nav('Did we miss a scholarship?');
  { const sf = page.locator('[data-testid="stForm"]').first();
    await fillLabel(sf, 'Scholarship name *', 'Demo Suggested Scholarship ' + stamp); await fillLabel(sf, 'Official source URL *', 'https://www.example.org/scholarship');
    await sf.getByRole('button', { name: 'Send suggestion' }).click(); await idle(2000); }
  t = await body(); check('Suggestion saved and confirmed', /Your suggestion was saved \(reference #\d+\)/.test(t));

  // 8. Admin CRUD on a test listing, checked in the public catalog each time
  if (!ADMIN_USER) { console.log('ADMIN_USER not set; skipping admin checks'); }
  else {
    await page.goto(URL + '/account'); await idle(2000); 
    { const f = page.locator('[data-testid="stForm"]').first(); await fillLabel(f, 'Username', ADMIN_USER); await fillLabel(f, 'Password', ADMIN_PASS);
      await f.getByRole('button', { name: 'Sign in' }).click(); await idle(3000); }
    t = await body(); check('Admin signs in and lands on Manage Scholarships', t.includes('Admin Management') && /Needs review \(\d+\)/.test(t));
    await page.getByRole('tab', { name: /Needs review/ }).click(); await idle();
    t = await body(); check('Needs review lists unconfirmed details', t.includes('How students are considered is not confirmed'));
    await page.getByRole('tab', { name: 'Add a listing' }).click(); await idle();
    const af = page.locator('[role="tabpanel"]:visible [data-testid="stForm"]').first();
    const T = 'Demo Test Listing ' + stamp;
    await fillLabel(af, 'Title *', T); await fillLabel(af, 'Provider *', 'Demo Provider');
    await fillLabel(af, 'Amount in dollars (leave blank if not published)', '1500');
    await af.getByLabel('Description *').fill('Created during the demo.');
    { const cb = af.getByRole('combobox', { name: 'Class years *' }); await cb.click(); await cb.fill('Junior'); await page.waitForTimeout(300); await page.keyboard.press('Enter'); await page.keyboard.press('Escape'); }
    await pickSelect(af, 'Consideration method *', 'Separate application');
    await fillLabel(af, 'Official information URL (required unless sample)', 'https://www.example.org/info');
    await fillLabel(af, 'Verified application URL (separate applications only)', 'https://www.example.org/apply');
    await af.getByText('Confirmed', { exact: true }).click();
    await af.getByLabel('Eligibility requirements').fill('Junior standing');
    await fillLabel(af, 'Minimum GPA to keep (renew) it', '3.2');
    await af.getByRole('button', { name: 'Add listing' }).click(); await idle(2500);
    await page.getByText('Added “' + T + '”').first().waitFor({ timeout: 10000 }).catch(() => {});
    t = await body(); if (!t.includes('Added “' + T + '”')) await shot('07-create-failed'); check('Create: admin adds a test listing', t.includes('Added “' + T + '”'));
    async function publicSearch(q) {
      await page.getByRole('button', { name: 'Explore' }).click(); await idle(2000);
      await page.getByText(/More filters/).click(); await idle(500);
      const box = page.getByLabel('Search by name, provider, or keyword');
      await box.fill(q); await box.press('Enter'); await idle(1500); return body();
    }
    t = await publicSearch(T);
    c = await card(T);
    check('Public catalog shows the new listing with "Apply on provider site"', t.includes('$1,500')
      && (await c.getByRole('link', { name: /Apply on provider site/ }).getAttribute('href')) === 'https://www.example.org/apply'
      && (await c.getByRole('link', { name: /Official information page/ }).count()) === 1);
    await nav('Admin Management');
    await page.getByRole('tab', { name: 'All listings' }).click(); await idle();
    { const cb = page.getByRole('combobox', { name: 'Choose a listing to edit or delete' }); await cb.click(); await cb.fill(T); await page.waitForTimeout(400); await page.keyboard.press('Enter'); await idle(1500); }
    t = await body(); check('View: admin opens the listing in the edit form', await hasInputValue(T) && await hasInputValue('3.20'));
    const ef = page.locator('[role="tabpanel"]:visible [data-testid="stForm"]').first();
    await fillLabel(ef, 'Amount in dollars (leave blank if not published)', '2000');
    await pickSelect(ef, 'Consideration method *', 'Department nomination');
    await fillLabel(ef, 'If nomination: who nominates', 'your academic advisor');
    await ef.getByRole('button', { name: 'Save listing' }).click(); await idle(2500);
    t = await body(); check('Update: admin edits the listing', t.includes('Updated “' + T + '”'));
    t = await publicSearch(T); c = await card(T);
    check('Public catalog reflects the edit (amount, method, action)', t.includes('$2,000') && (await c.innerText()).includes('Nominated by your academic advisor')
      && (await c.getByRole('link', { name: /View nomination details/ }).count()) === 1);
    await shot('08-public-after-admin-update');
    await nav('Admin Management');
    await page.getByRole('tab', { name: 'All listings' }).click(); await idle();
    { const cb = page.getByRole('combobox', { name: 'Choose a listing to edit or delete' }); await cb.click(); await cb.fill(T); await page.waitForTimeout(400); await page.keyboard.press('Enter'); await idle(1500); }
    await page.getByRole('button', { name: 'Delete listing...' }).click(); await idle(1500);
    t = await body(); check('Delete asks for confirmation and names affected saves', t.includes('This also removes it from 0 student saved lists'));
    await page.getByRole('button', { name: 'Yes, delete' }).click(); await idle(2500);
    t = await body(); check('Delete: listing removed', t.includes('Deleted “' + T + '”'));
    t = await publicSearch(T); check('Public catalog no longer shows it', t.includes('0 awards match'));

    await nav('Analytics'); await page.locator('.js-plotly-plot').first().waitFor({ timeout: 20000 }).catch(() => {}); t = await body();
    if (!((await page.locator('.js-plotly-plot').count()) > 0 && t.includes('Automatic with admission'))) await shot('09-analytics-failed');
    check('Analytics shows chart and consideration-method counts', (await page.locator('.js-plotly-plot').count()) > 0 && t.includes('Automatic with admission'));
    await nav('Demo SQL'); t = await body();
    check('Demo SQL shows parameterized SQL and no password', t.includes('INSERT INTO saved_scholarships') && t.includes('scholarship_schools') && !/password\s*=\s*"/.test(t));
    await signOut();
  }

  // 9. Assistant (guest): SQL matches + sources beside the answer + fallback
  await nav('Knowledge Assistant');
  await seg('Graduate'); await seg("Master's");
  await pickSelect(page, 'School', 'Cox School of Business'); await idle();
  await pickSelect(page, 'Program (optional)', 'Master of Science in Business Analytics (MSBA)'); await idle();
  await seg('Incoming student');
  await page.getByText('What do I do next?', { exact: true }).click(); await idle();
  await page.getByRole('button', { name: 'Get guidance' }).click(); await idle(4000);
  t = await body();
  check('Assistant shows SQL matches with official sources beside the answer', t.includes('Sources (the labels match') && t.includes('MSBA Incoming Merit Award')
    && !t.includes('Professional Program Grant A'));
  check('Assistant explains the model status and keeps listings usable', t.includes('no LLM API key') || t.includes('Written by an AI model'),
    t.includes('Written by an AI model') ? 'LLM answer shown' : 'no key configured: fallback shown');
  check('Assistant privacy note is shown', t.includes('It never receives your name, email, interests, notes, or saved list'));
  await shot('09-assistant');

  // 10. Phone width
  await page.setViewportSize({ width: 390, height: 844 });
  for (const path of ['', '/find']) {
    await page.goto(URL + path); await page.waitForSelector('.pf-wordmark', { timeout: 60000 }); await idle(1500);
    const sw = await page.evaluate(() => document.documentElement.scrollWidth);
    check(`Phone width ${path || '/'}: no sideways scrolling, Find Scholarships visible`, sw <= 390
      && (path === '/find' || await page.getByRole('button', { name: 'Explore' }).isVisible()), `scrollWidth ${sw}`);
    await shot('10-phone' + (path.replace('/', '-') || '-home'));
  }
  await browser.close();
  const failed = results.filter(r => !r.ok).length;
  console.log(`\n${results.length - failed}/${results.length} checks passed`);
  process.exit(failed ? 1 : 0);
})().catch(async e => { console.error('ERROR', e.message); try { await page.screenshot({ path: `${SHOTS}/error.png` }); } catch {} process.exit(1); });
