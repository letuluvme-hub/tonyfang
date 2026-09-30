const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.RESUME_PLAYWRIGHT_PATH || 'playwright');

(async () => {
  const html = fs.readFileSync(path.join(__dirname, '../cv/index.html'), 'utf8');
  assert(html.includes('https://fangtuo.top/cv/'));
  assert(!html.includes('chatgpt.site'));
  const server = http.createServer((request, response) => {
    if (request.url === '/cv' || request.url === '/cv/') {
      response.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      response.end(html);
    } else {
      response.writeHead(404);
      response.end();
    }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const origin = 'http://127.0.0.1:' + server.address().port;
  let browser;
  try {
    browser = await chromium.launch({ headless: true });
    for (const width of [320, 375, 1440]) {
      const context = await browser.newContext({ viewport: { width, height: 1000 }, permissions: ['clipboard-read', 'clipboard-write'] });
      const page = await context.newPage();
      const errors = [];
      const external = [];
      page.on('pageerror', error => errors.push(error.message));
      page.on('request', request => {
        if (!request.url().startsWith(origin) && !request.url().startsWith('data:')) external.push(request.url());
      });
      await page.goto(origin + '/cv/', { waitUntil: 'load' });
      const overflow = await page.evaluate(() => [...document.querySelectorAll('body *')].filter(element => {
        if (element.classList.contains('skip-link') || element.classList.contains('sr-only')) return false;
        const rect = element.getBoundingClientRect();
        return rect.width && (rect.right > innerWidth + 1 || rect.left < -1);
      }).map(element => element.tagName + '.' + element.className).slice(0, 12));
      assert.deepEqual(overflow, [], 'Horizontal overflow at ' + width);
      assert.deepEqual(external, [], 'Page should load without external services');
      assert.deepEqual(errors, []);
      assert.equal(await page.locator('.job').count(), 6);
      await page.locator('.main-nav a[href="#experience"]').click();
      assert.equal(new URL(page.url()).hash, '#experience');
      await page.locator('#copy-email').click();
      await page.getByRole('status').filter({ hasText: '邮箱已复制' }).waitFor();
      assert.equal(await page.evaluate(() => navigator.clipboard.readText()), '15900858511@163.com');
      await page.evaluate(() => { window.__printCalled = false; window.print = () => { window.__printCalled = true; }; });
      await page.locator('.print-button').click();
      assert.equal(await page.evaluate(() => window.__printCalled), true);
      await page.emulateMedia({ media: 'print' });
      assert.equal(await page.locator('.site-header').isVisible(), false);
      console.log(JSON.stringify({ width, horizontalOverflow: 0, consoleErrors: errors.length, externalRequests: external.length, copyAndPrint: 'passed' }));
      await context.close();
    }
    const nojs = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 375, height: 1000 } });
    const nojsPage = await nojs.newPage();
    await nojsPage.goto(origin + '/cv/');
    assert.equal(await nojsPage.locator('.job').count(), 6);
    assert.equal(await nojsPage.locator('#hero-title').isVisible(), true);
    await nojs.close();
    const zoom = await browser.newPage({ viewport: { width: 375, height: 1000 } });
    await zoom.goto(origin + '/cv/');
    await zoom.addStyleTag({ content: 'html{font-size:200% !important}' });
    const overflow = await zoom.evaluate(() => [...document.querySelectorAll('body *')].filter(element => {
      if (element.classList.contains('skip-link') || element.classList.contains('sr-only')) return false;
      const rect = element.getBoundingClientRect();
      return rect.width && (rect.right > innerWidth + 1 || rect.left < -1);
    }).map(element => element.tagName + '.' + element.className).slice(0, 12));
    assert.deepEqual(overflow, [], 'Horizontal overflow at 200% text size');
    console.log('No-JS content and 200% text enlargement passed');
  } finally {
    if (browser) await browser.close();
    server.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
