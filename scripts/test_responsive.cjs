// Run with Playwright installed and its Chromium/WebKit browsers available.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium, webkit } = require('playwright');

const root = path.join(__dirname, '..');
const pageURL = 'http://workshop.test/';
const bundle = JSON.parse(fs.readFileSync(path.join(root, 'assets/workshop/live.json')));
const recent = bundle.projects.slice(0,5);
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
    if (!project || document.querySelectorAll('.latest-project').length!==1) issues.add('Expected one project preview');
    if (!document.querySelector('.directory .project-entry') || document.querySelector('.charm[role="button"]')) issues.add('Incorrect project directory or keyring controls');
    for (const part of project.querySelectorAll('.caption,.scene')) {
      const box=part.getBoundingClientRect(), frame=project.getBoundingClientRect();
      if (box.left<frame.left-1 || box.right>frame.right+1 || box.bottom>frame.bottom+1) issues.add('Project content leaves its card');
    }
    const charmed=[...document.querySelectorAll('.hero')].find(el=>el.getBoundingClientRect().width>0);
    if (charmed?.querySelectorAll('.wall-swing').length!==3) issues.add('Expected three hanging letters');
    if (charmed.getBoundingClientRect().height<=document.querySelector('.project-frame').getBoundingClientRect().height) issues.add('The tool wall should be larger than the project card');
    if (Array.from(charmed.querySelectorAll('.tool-badge title'),el=>el.textContent).join(',')!=='Python,Java') issues.add('Missing language badges');
    const board=document.querySelector('.pacman '+(innerWidth<=700?'.small':'.wide')+' svg');
    const box=el=>el.getBoundingClientRect(),unit=box(board).width/board.viewBox.baseVal.width;
    const summary=box(board.querySelector('.pm-summary')),title=box(board.querySelector('.pm-title'));
    const grid=box(board.querySelector('.calendar-grid'));
    const divider=board.querySelector('.pm-divider');
    if (divider) {
      const rule=box(divider),total=box(board.querySelector('.pm-total')),word=box(board.querySelector('.pm-unit'));
      if (word.top-total.bottom<6*unit || rule.left-summary.right<12*unit) issues.add('Pac-Man summary is crowded');
      for (const day of board.querySelectorAll('.pm-weekday')) {
        if (box(day).left-rule.right<10*unit || grid.left-box(day).right<6*unit) issues.add('Weekday gutter is too narrow');
      }
    } else if (summary.top-title.bottom<5*unit || grid.top-summary.bottom<8*unit) issues.add('Mobile calendar header overlaps the grid');
    for (const element of document.querySelectorAll('.metric li,.metric h2,.section-heading')) {
      if (element.scrollWidth > element.clientWidth + 2) issues.add('A card or heading clips text');
    }
    return [...issues];
  }, width);
  assert.deepEqual(errors, []);
}

async function checkRefresh(page) {
  const entries=page.locator('.project-entry');
  await page.evaluate(sample=>{
    sample.cards[0][1].push(['Activity types',''],['AI Coding','1 hr'],['Codex Vscode','20 mins']);
    sample.projects.push({full_name:'example/Codex-CLI',last_edited_at:'2099-01-01T00:00:00Z'});
    noteEdit('Hej28/Hej28','2099-01-02T00:00:00Z','chore(carousel): update the directory');
    applyBundle(sample);
  },bundle);
  assert.equal(await page.getByText('Codex Vscode',{exact:true}).count(),0);
  assert.equal(await page.getByText('AI Coding',{exact:true}).count(),0);
  assert.equal(await entries.count(),recent.length);
  assert.deepEqual(await entries.evaluateAll(nodes=>nodes.map(n=>n.dataset.name)),recent.map(p=>p.full_name));
  await entries.last().click();
  assert.equal(await page.locator('.latest-project').getAttribute('href'),'https://github.com/'+recent.at(-1).full_name);
  await page.evaluate(() => {
    const date=new Date(Date.now()+86400000).toISOString();
    noteEdit('example/chess-new-without-art',date);
    renderProjects();
  });
  const latest=page.locator('.latest-project');
  assert.equal(await latest.locator('h3').innerText(),'chess-new-without-art');
  assert.equal(await latest.locator('.scene').count(),0,'Unillustrated repositories must not borrow another project’s art');
  assert.equal(await entries.count(),Math.min(recent.length+1,5));
  await page.mouse.move(0,0);
  await page.evaluate(()=>document.activeElement?.blur());
  await page.emulateMedia({reducedMotion:'no-preference'});
  const swings=page.locator('.hero:visible .wall-swing');
  const pose=()=>swings.evaluateAll(nodes=>nodes.map(n=>getComputedStyle(n).transform));
  const before=await pose();
  await page.waitForTimeout(280);
  const after=await pose();
  assert.equal(after.length,3);assert.ok(after.every((v,i)=>v!==before[i]));
  await page.waitForFunction(slug=>document.querySelector('.latest-project')?.dataset.slug===slug,
    bundle.projects[0].full_name.toLowerCase(),{timeout:6500});
  await page.emulateMedia({reducedMotion:'reduce'});
  assert.deepEqual(await pose(),['none','none','none']);
}

async function checkNativeProjects(browser) {
  const slugs=recent.map(p=>p.full_name.toLowerCase());
  if (!slugs.length) return;
  const page=await browser.newPage({reducedMotion:'no-preference'});
  try {
    for (const variant of ['','-dark','-mobile','-mobile-dark']) {
      await page.goto('file://'+path.join(root,'assets/workshop','projects'+variant+'.svg'));
      const frames=page.locator('[data-project]');
      assert.deepEqual(await frames.evaluateAll(els=>els.map(el=>el.dataset.project)),slugs);
      if (slugs.length===1) continue;
      const observed=await page.evaluate(async count=>{
        const animations=document.getAnimations();
        await Promise.all(animations.map(a=>a.ready));
        animations.forEach(a=>a.pause());
        const visible=els=>Array.from(els).filter(el=>Number(getComputedStyle(el).opacity)>.99);
        return Array.from({length:count+1},(_,i)=>{
          animations.forEach(a=>{a.currentTime=i*4000+100});
          const scenes=visible(document.querySelectorAll('[data-project]'));
          const pages=visible(document.querySelectorAll('g[class^="index-"]'));
          return [scenes.map(s=>s.dataset.project),pages.map(p=>p.getAttribute('class'))];
        });
      },slugs.length);
      for (const [i,[scenes,pages]] of observed.entries()) {
        assert.deepEqual(scenes,[slugs[i%slugs.length]]);
        assert.deepEqual(pages,['index-0']);
      }
      await page.emulateMedia({reducedMotion:'reduce'});
      assert.deepEqual(await frames.evaluateAll(els=>els.filter(el=>getComputedStyle(el).opacity==='1').map(el=>el.dataset.project)),slugs.slice(0,1));
      await page.emulateMedia({reducedMotion:'no-preference'});
    }
  } finally { await page.close(); }
}

async function run(engine, name) {
  const browser = await engine.launch();
  try {
    await checkNativeProjects(browser);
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
