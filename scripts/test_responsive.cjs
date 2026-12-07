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
    const frame = document.querySelector('.projects-frame');
    const directory = document.querySelector('.directory');
    const initialHeight = frame.getBoundingClientRect().height;
    if (Math.abs(innerWidth - expectedWidth) > 1 || document.documentElement.scrollWidth > innerWidth + 1) {
      issues.add('The document overflows horizontally');
    }
    for (const button of directory.querySelectorAll('.entry')) {
      button.click();
      const selected = button.getBoundingClientRect(), viewport = directory.getBoundingClientRect();
      if (selected.top < viewport.top - 2 || selected.bottom > viewport.bottom + 2) issues.add('The active row is clipped');
      const slide = frame.querySelector('.slide:not([hidden])');
      const art = slide.querySelector('.scene').getBoundingClientRect();
      const caption = slide.querySelector('.caption').getBoundingClientRect();
      const border = frame.getBoundingClientRect();
      if (art.bottom > caption.top + 2 || caption.bottom > border.bottom + 2) issues.add('The caption overlaps or escapes its frame');
      if (Math.abs(border.height - initialHeight) > 2) issues.add('The slideshow moves the content below it');
    }
    for (const element of document.querySelectorAll('.metric li,.metric h2,.section-heading')) {
      if (element.scrollWidth > element.clientWidth + 2) issues.add('A card or heading clips text');
    }
    directory.querySelector('.entry')?.click();
    return [...issues];
  }, width);
  assert.deepEqual(errors, []);
}

async function checkTouch(page, context) {
  const directory = page.locator('.directory'), cdp = await context.newCDPSession(page);
  await directory.scrollIntoViewIfNeeded();
  const box = await directory.boundingBox();
  const x = box.x + box.width / 2, y = box.y + box.height - 12;
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
  for (let distance = 18; distance <= Math.min(200, box.height - 16); distance += 18) {
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x, y: y - distance }] });
  }
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  const selected = await directory.locator('[aria-pressed=true] span').innerText();
  assert.ok(Number(selected) >= Math.min(3, bundle.projects.length), 'Touch drag stopped when capture transferred from text to the directory');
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
        if (name === 'Chromium' && width === 390 && bundle.projects.length >= 3) await checkTouch(page, context);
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
