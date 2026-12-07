// Clicks Insights stats and bars and checks the listings panel opens. APP_URL defaults to http://localhost:8501

const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1300,height:1000}});
  p.on('pageerror', e => console.log('PAGEERR', e.message));
  await p.goto((process.env.APP_URL || 'http://localhost:8501') + '/insights'); await p.waitForTimeout(9000);
  const body = async () => p.innerText('body');
  // metric button: For graduate students
  const btns = p.getByRole('button', { name: 'See the listings' });
  console.log('metric buttons', await btns.count());
  await btns.nth(7).click(); await p.waitForTimeout(3000);
  let t = await body(); let m = t.match(/For graduate students: \d+ listings?/); console.log('metric drill:', m && m[0]);
  // school chart: click the bar for Cox
  const charts = p.locator('[data-testid="stPlotlyChart"]');
  console.log('charts', await charts.count());
  const sch = charts.nth(0);
  const bars = sch.locator('g.point path');
  const n = await bars.count(); console.log('school bars', n);
  const labels = await sch.locator('g.ytick text').allTextContents(); console.log(labels.join(' | '));
  const iCox = labels.length - 1 - labels.findIndex(l => l.startsWith('Cox')); const vals = await sch.locator('g.point text, g.textpoint text').allTextContents(); console.log('vals', vals.join('|'));
  { await bars.nth(iCox).scrollIntoViewIfNeeded(); await p.waitForTimeout(500); const bb = await bars.nth(iCox).boundingBox(); console.log('bb', JSON.stringify(bb)); await p.mouse.click(bb.x + bb.width/2, bb.y + bb.height/2); } await p.waitForTimeout(3500);
  t = await body(); m = t.match(/Cox School of Business: \d+ listings?/); console.log('school drill:', m && m[0]);
  // level chart: Graduate
  const lv = charts.nth(1); const ll = await lv.locator('g.ytick text').allTextContents();
  const ig = ll.length - 1 - ll.findIndex(l => l.startsWith('Graduate (any')); console.log('levels', ll.join('|'));
  { await lv.locator('g.point path').nth(ig).scrollIntoViewIfNeeded(); await p.waitForTimeout(500); const bb = await lv.locator('g.point path').nth(ig).boundingBox(); await p.mouse.click(bb.x + bb.width/2, bb.y + bb.height/2); } await p.waitForTimeout(3500);
  t = await body(); m = t.match(/Graduate \(any program\): \d+ listings?/); console.log('level drill:', m && m[0]);
  await p.screenshot({path:'/tmp/insights_click.png', fullPage:false});
  await b.close();
})();
