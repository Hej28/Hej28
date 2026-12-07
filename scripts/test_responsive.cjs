// Run with Playwright installed and its Chromium/WebKit browsers available.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium, webkit } = require('playwright');

const root = path.join(__dirname, '..');
const pageURL = 'http://workshop.test/';
const bundle = JSON.parse(fs.readFileSync(path.join(root, 'assets/workshop/live.json')));
const viewports = [
  [320, 568], [568, 320], [390, 844], [844, 390], [430, 932],
  [600, 800], [700, 800], [701, 800], [768, 1024], [1024, 768],
  [820, 1180], [1180, 820], [1440, 900], [2560, 1080],
];

async function checkLayout(page, width) {
  const errors = await page.evaluate(expectedWidth => {
    const issues = new Set();
    if (Math.abs(innerWidth - expectedWidth) > 1 || document.documentElement.scrollWidth > innerWidth + 1) {
      issues.add('The document overflows horizontally');
    }
    const project=document.querySelector('.latest-project');
    if (!project || document.querySelectorAll('.latest-project').length!==1) issues.add('Expected one latest project');
    if (document.querySelector('.directory,#prev,#next,#play,.charm[role="button"]')) issues.add('Old interaction controls remain');
    for (const part of project.querySelectorAll('.caption,.scene')) {
      const box=part.getBoundingClientRect(), frame=project.getBoundingClientRect();
      if (box.left<frame.left-1 || box.right>frame.right+1 || box.bottom>frame.bottom+1) issues.add('Project content leaves its card');
    }
    const charmed=[...document.querySelectorAll('.hero')].find(el=>el.getBoundingClientRect().width>0);
    if (charmed?.querySelectorAll('.wall-swing').length!==3) issues.add('Expected three hanging letters');
    for (const element of document.querySelectorAll('.metric li,.metric h2,.section-heading')) {
      if (element.scrollWidth > element.clientWidth + 2) issues.add('A card or heading clips text');
    }
    return [...issues];
  }, width);
  assert.deepEqual(errors, []);
}

async function checkRefresh(page) {
  await page.evaluate(() => {
    const date=new Date(Date.now()+86400000).toISOString();
    noteEdit('example/chess-new-without-art',date);
    renderLatestProject();
  });
  const latest=page.locator('.latest-project');
  assert.equal(await latest.locator('h3').innerText(),'chess-new-without-art');
  assert.equal(await latest.locator('.scene').count(),0,'Unillustrated repositories must not borrow another project’s art');
  await page.emulateMedia({reducedMotion:'no-preference'});
  const swings=page.locator('.hero:visible .wall-swing');
  const pose=()=>swings.evaluateAll(nodes=>nodes.map(n=>getComputedStyle(n).transform));
  const before=await pose();
  await page.waitForTimeout(280);
  const after=await pose();
  assert.equal(after.length,3);assert.ok(after.every((v,i)=>v!==before[i]));
  await page.emulateMedia({reducedMotion:'reduce'});
  assert.deepEqual(await pose(),['none','none','none']);
}

async function run(engine, name) {
  const browser = await engine.launch();
  try {
    for (const [width, height] of viewports) {
      const touch = Math.min(width, height) <= 430;
      const context = await browser.newContext({
        viewport: { width, height }, isMobile: touch, hasTouch: touch, deviceScaleFactor: touch ? 3 : 1,
        reducedMotion: 'reduce',
      });
      try {
        const page = await context.newPage();
        await page.route('**/*', route => {
          const url = route.request().url();
          if (url === pageURL) return route.fulfill({ path: path.join(root, 'index.html'), contentType: 'text/html; charset=utf-8' });
          if (url === pageURL + 'api/live') return route.fulfill({ json: bundle });
          return route.abort();
        });
        await page.goto(pageURL);
        await page.evaluate(() => document.fonts.ready);
        for (const mode of ['light', 'dark']) {
          await page.emulateMedia({ colorScheme: mode, reducedMotion: 'reduce' });
          await page.waitForFunction(value => document.documentElement.dataset.theme === value, mode);
          await checkLayout(page, width);
        }
        if (width === 390 || width === 1440) await checkRefresh(page);
      } finally {
        await context.close();
      }
    }
    console.log(name + ' responsive layout checks passed');
  } finally {
    await browser.close();
  }
}

(async () => { await run(chromium, 'Chromium'); await run(webkit, 'WebKit'); })()
  .catch(error => { console.error(error); process.exitCode = 1; });
