// Ask the Catalog + Scholarship Assistant checks for the preview: example questions, safety check, live-AI path (with a stand-in for Claude). Run: NODE_PATH=$(npm root -g) node tests/preview_ask_check.js
const { chromium } = require('playwright');
const file = 'file://' + require('path').resolve(__dirname, '../preview/pony_funds_preview.html');
(async () => {
  const b = await chromium.launch(); let ok=0, bad=0; const check=(n,c,x='')=>{ console.log((c?'PASS  ':'FAIL  ')+n+(x?'  ('+x+')':'')); c?ok++:bad++; };
  // ---- no AI (like the downloaded file) ----
  let page = await b.newPage({viewport:{width:1280,height:900}}); const errs=[]; page.on('pageerror', e=>errs.push(e.message));
  await page.goto(file+'#ask'); await page.waitForTimeout(400);
  let t = await page.innerText('main');
  check('Ask the Catalog page and nav link', t.startsWith('Ask the Catalog') && await page.locator('nav a[href="#ask"]').count()===1);
  check('Scholarship Assistant still in nav', await page.locator('nav a[href="#assistant"]').count()===1);
  const expect = [r=>r.cols[0]==='Award' && r.n===10, r=>r.cols.join()==='School,Awards' && r.n>=5, r=>r.n>=3 && r.t.includes('MSBA'), r=>r.n>=3 && r.cols.includes('Days left'), r=>r.n===5, r=>r.n===6 && r.t.includes('3.50')];
  for(let i=0;i<6;i++){
    await page.click(`button[data-askex="${i}"]`); await page.waitForTimeout(700); t = await page.innerText('main');
    const r = await page.evaluate(()=>({cols:ui.ask.cols, n:ui.ask.rows.length, status:ui.ask.status, t:document.querySelector('main').innerText}));
    check(`Example ${i+1} runs: ${r.n} rows`, r.status==='ok' && expect[i](r) && t.includes('Demo query, written ahead of time') && t.includes('Checked before running') && t.includes('Demo answer made by the preview'), r.status+' '+r.cols.join('|'));
  }
  console.log(await page.evaluate(()=>ui.ask.summary));
  for(let i=0;i<3;i++){ await page.click('details summary >> text=See the safety check'); await page.click(`button[data-askbad="${i}"]`); await page.waitForTimeout(300);
    const m = await page.evaluate(()=>[ui.ask.status, ui.ask.message]); check(`Bad query ${i+1} refused`, m[0]==='rejected', m[1]); }
  await page.fill('#ask-q','which cox awards have no deadline'); await page.click('#ask-form button[type=submit]'); await page.waitForTimeout(300);
  t = await page.innerText('main'); check('Typed question without AI explains it needs live AI', t.includes('needs the live AI'));
  // checker unit tests
  const cases = await page.evaluate(()=>{ const T = (sql)=>{ try{ return 'OK '+checkSql(sql).split('\n').pop(); }catch(e){ return 'NO '+e.message; } };
    return {
      ok1:T('SELECT title AS Award FROM scholarships'), ok2:T('SELECT COUNT(*) AS n FROM scholarships s JOIN scholarship_levels l ON l.scholarship_id = s.scholarship_id LIMIT 5;'),
      ok3:T("SELECT title FROM scholarships WHERE description LIKE '%drop table users%'"), ok4:T('WITH big AS (SELECT title, award_amount FROM scholarships) SELECT title FROM big LIMIT 999'),
      ok5:T('SELECT award_amount * 2 AS x FROM scholarships'),
      star:T('SELECT * FROM scholarships'), star2:T('SELECT s.* FROM scholarships s'), users:T('SELECT username FROM users'), usersq:T('SELECT title FROM "users"'),
      comment:T('SELECT title FROM scholarships -- hi'), comment2:T('SELECT title /* x */ FROM scholarships'), two:T('SELECT 1 FROM scholarships; SELECT 2 FROM schools'),
      upd:T('UPDATE scholarships SET title = 1'), union:T('SELECT title FROM scholarships UNION SELECT school_name FROM schools'), varq:T('SELECT @@version FROM scholarships'),
      sleep:T('SELECT SLEEP(5) FROM scholarships'), master:T('SELECT name FROM sqlite_master'), other:T('SELECT x FROM otherdb.users'), cteabuse:T('WITH scholarships AS (SELECT 1) SELECT 1 FROM scholarships'),
      offset:T('SELECT title FROM scholarships LIMIT 5 OFFSET 2'), into:T("SELECT title INTO OUTFILE '/tmp/x' FROM scholarships"), sub:T('SELECT title FROM scholarships WHERE scholarship_id IN (SELECT user_id FROM saved_scholarships)'),
      email:T('SELECT contact_email FROM scholarships'), pragma:T('SELECT name FROM pragma_table_info(\'scholarships\')'), comma:T('SELECT a.title FROM scholarships a, users b'),
    }; });
  for(const [k,v] of Object.entries(cases)) check(`checker ${k}`, k.startsWith('ok') ? v.startsWith('OK') : v.startsWith('NO'), v);
  check('No page errors (no AI)', errs.length===0, errs.join('; '));
  await page.close();
  // ---- with a stand-in for live AI ----
  page = await b.newPage({viewport:{width:1280,height:900}}); const errs2=[]; page.on('pageerror', e=>errs2.push(e.message));
  await page.addInitScript(()=>{ const s = async (input, o)=>{ window.__sum = input; o&&o.onText&&o.onText({text:'Two awards matched.'}); return {text:'Two awards matched (sample data).'}; };
    s.json = async (input)=>{ window.__asked = input[0].content; const q = input[0].content;
      if(q.includes('emails')) return {answerable:false, sql:'', explanation:'Student account data is not in the public catalog.'};
      if(q.includes('sneaky')) return {answerable:true, sql:'SELECT email FROM users', explanation:'x'};
      return {answerable:true, sql:"SELECT s.title AS Award, s.award_amount AS Amount FROM scholarships s JOIN schools sc ON sc.school_id = s.admin_school_id WHERE sc.school_code = 'COX' AND s.deadline IS NULL", explanation:'Cox-run awards with no published deadline.'}; };
    window.claude = {use: async n => n==='sample' ? s : null}; });
  await page.goto(file+'#ask'); await page.waitForTimeout(400);
  await page.fill('#ask-q','Which Cox awards have no published deadline?'); await page.click('#ask-form button[type=submit]'); await page.waitForTimeout(800);
  let r = await page.evaluate(()=>({st:ui.ask.status, n:ui.ask.rows.length, rows:ui.ask.rows, src:ui.ask.source, by:ui.ask.summaryBy, prompt:window.__asked}));
  t = await page.innerText('main');
  check('Live: AI-written SQL runs and is labeled', r.st==='ok' && r.n>=1 && r.src==='ai' && t.includes('Written by Claude just now') && t.includes('Written by Claude from the rows below'), JSON.stringify(r.rows));
  check('Live: prompt has schema but no private tables', r.prompt.includes('TABLE scholarships') && !r.prompt.includes('TABLE users') && !r.prompt.includes('password_hash'));
  await page.fill('#ask-q','list student emails'); await page.click('#ask-form button[type=submit]'); await page.waitForTimeout(400);
  t = await page.innerText('main'); check('Live: unanswerable question explained', t.includes("can't be answered from the public catalog"));
  await page.fill('#ask-q','a sneaky one'); await page.click('#ask-form button[type=submit]'); await page.waitForTimeout(400);
  t = await page.innerText('main'); check('Live: unsafe AI SQL is refused, not run', t.includes('failed a safety check') && t.includes('holds account data'));
  await page.click('button[data-askex="0"]'); await page.waitForTimeout(700); t = await page.innerText('main');
  check('Live: example uses demo SQL + Claude summary', t.includes('Demo query, written ahead of time') && t.includes('Two awards matched (sample data).'));
  // assistant still works with AI stand-in
  await page.click('nav a[href="#assistant"]'); await page.click('button[data-ayear="Junior"]'); await page.click('#a-topic-0'); await page.click('button[data-act="guide"]'); await page.waitForTimeout(800);
  t = await page.innerText('main'); check('Scholarship Assistant answers with RAG passages + AI text', t.includes('Guide passages the assistant used') && t.includes('Two awards matched') && t.includes('Matching open awards'));
  // phone width
  await page.setViewportSize({width:390, height:800}); await page.goto(file+'#ask'); await page.waitForTimeout(300); await page.click('button[data-askex="2"]'); await page.waitForTimeout(700);
  const sw = await page.evaluate(()=>document.documentElement.scrollWidth); check('Phone width: no sideways page scroll', sw<=390, String(sw));
  await page.screenshot({path:'/tmp/phone.png', fullPage:false});
  await page.setViewportSize({width:1280, height:900}); await page.click('button[data-askex="0"]'); await page.waitForTimeout(700); await page.screenshot({path:'/tmp/desk.png', fullPage:true});
  check('No page errors (with AI)', errs2.length===0, errs2.join('; '));
  console.log(`\n${ok} passed, ${bad} failed`); await b.close(); process.exit(bad?1:0);
})();
