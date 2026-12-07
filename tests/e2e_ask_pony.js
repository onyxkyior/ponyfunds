// Ask Pony (floating chat on every page) + resume upload + dark mode, in a real browser.
// Usage: node tests/e2e_ask_pony.js http://localhost:8501 [phone]
const { chromium } = require('playwright');
const path = require('path');
const base = process.argv[2] || 'http://localhost:8501';
const phone = process.argv[3] === 'phone';
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) { pass++; console.log('PASS', m); } else { fail++; console.log('FAIL', m); } };
const fx = (f) => path.join(__dirname, 'fixtures', f);
async function idle(page) { await page.waitForTimeout(600); await page.waitForFunction(() => !document.querySelector('[data-testid="stStatusWidget"] [data-testid="stSpinner"], [data-testid="stSpinner"]'), null, { timeout: 90000 }).catch(() => {}); await page.waitForTimeout(500); }
const dialog = (page) => page.locator('[role="dialog"]');
const lastReply = async (page) => (await dialog(page).locator('[data-testid="stChatMessage"]').last().innerText()).replace(/\s+/g, ' ');
(async () => {
  const b = await chromium.launch();
  const page = await b.newPage({ viewport: phone ? { width: 375, height: 812 } : { width: 1280, height: 900 } });
  await page.goto(base + '/'); await page.waitForSelector('h1', { timeout: 120000 }); await idle(page);
  for (const p of ['/', '/find', '/insights', '/ask']) {
    await page.goto(base + p); await page.waitForSelector('h1'); await idle(page);
    const fab = page.locator('.st-key-askpony-fab button');
    ok(await fab.isVisible(), `Ask Pony button visible on ${p}`);
    const box = await fab.boundingBox(); const vp = page.viewportSize();
    ok(box && box.x + box.width > vp.width - 60 && box.y + box.height > vp.height - 160, `button floats bottom-right on ${p}`);
  }
  // 1. a typed question
  await page.locator('.st-key-askpony-fab button').click(); await page.waitForSelector('[role="dialog"]');
  ok(await dialog(page).getByText('never saved').isVisible(), 'dialog says resumes are never saved');
  const input = dialog(page).locator('textarea');
  await input.fill('What funding can I apply for as a current SMU graduate student?'); await input.press('Enter'); await idle(page);
  let t = await lastReply(page);
  ok(/opportunit/.test(t) && /Accepting applications/.test(t), 'graduate question returns matches with status');
  const links = await dialog(page).locator('[data-testid="stChatMessage"]').last().locator('a[href^="https://www.smu.edu"]').count();
  ok(links >= 3, `answer has official smu.edu links (${links})`);
  ok(!/Pell|Engaged Learning/.test(t), 'no undergraduate-only awards in the graduate answer');
  // 2. a follow-up keeps context
  await input.fill('only ones accepting applications'); await input.press('Enter'); await idle(page);
  t = await lastReply(page);
  ok(/found \*{0,2}\d/.test(t) || /found \d/.test(t), 'follow-up answers');
  ok(!/Upcoming|unconfirmed|unknown/.test(t), 'follow-up keeps only accepting applications');
  // 3. resume PDF
  await dialog(page).getByRole('button', { name: /Start over/ }).click(); await idle(page);
  await dialog(page).locator('input[type="file"]').setInputFiles(fx('resume_msba.pdf')); await page.waitForTimeout(800);
  await input.press('Enter'); await idle(page);
  t = await lastReply(page);
  ok(/not saved/.test(t), 'resume reply says it was not saved');
  ok(/Business Analytics|MSBA/.test(t) && /3\.72/.test(t) && /2027/.test(t), 'PDF resume: MSBA, GPA 3.72, 2027 read');
  ok(/Accepting applications/.test(t) && /smu\.edu/.test(await dialog(page).locator('[data-testid="stChatMessage"]').last().innerHTML()), 'resume matches have status and official links');
  ok(!/alex\.rivera@example\.com/.test(t), 'contact details are not repeated');
  // 4. resume DOCX
  await dialog(page).getByRole('button', { name: /Start over/ }).click(); await idle(page);
  await dialog(page).locator('input[type="file"]').setInputFiles(fx('resume_lyle_junior.docx')); await page.waitForTimeout(800);
  await input.fill('anything for research?'); await input.press('Enter'); await idle(page);
  t = await lastReply(page);
  ok(/Junior/.test(t) && /Computer Science/.test(t) && /3\.45/.test(t), 'Word resume: junior, CS, GPA 3.45 read');
  ok(/Engaged Learning/.test(t), 'junior research resume finds the Engaged Learning Fellowship');
  // 5. how-to question uses the guides (RAG)
  await input.fill('How do nominations work?'); await input.press('Enter'); await idle(page);
  t = await lastReply(page);
  ok(/From our guide|nominat/i.test(t), 'how-to question answered from the guides');
  await page.screenshot({ path: `/tmp/askpony_${phone ? 'phone' : 'desktop'}.png` });
  await page.keyboard.press('Escape'); await page.waitForTimeout(500);
  // 6. Home "Match my resume" opens the same chat
  await page.goto(base + '/'); await page.waitForSelector('h1'); await idle(page);
  await page.getByRole('button', { name: /Match my resume/ }).click(); await page.waitForSelector('[role="dialog"]');
  ok(await dialog(page).getByText('Ask Pony').first().isVisible(), 'Home "Match my resume" opens Ask Pony');
  console.log(`\n${pass} passed, ${fail} failed`); await b.close(); process.exit(fail ? 1 : 0);
})();
