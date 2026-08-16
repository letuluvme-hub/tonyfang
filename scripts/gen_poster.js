/* 把 zhongkao-poster.html 截成可转发的海报图 assets/zhongkao-poster.png。
 *
 * 页面画布 375×667，按 3 倍设备像素截出 1125×2001，微信聊天和朋友圈都够清晰。
 * 改了海报页或二维码之后重跑：
 *
 *     python3 -m http.server 8000 &          # 字体走 /assets/... 绝对路径，必须起本地服务
 *     NODE_PATH="$(npm root -g)" node scripts/gen_poster.js
 *
 * 截图机器上没有 PingFang，海报页字体只用自托管衬线和 monospace，各环境截出来一致。
 */
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({
    viewport: { width: 375, height: 667 },
    deviceScaleFactor: 3,
  });
  await page.goto('http://localhost:8000/zhongkao-poster.html', { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: 'assets/zhongkao-poster.png', fullPage: false });
  await browser.close();
  console.log('已写入 assets/zhongkao-poster.png（1125×2001）');
})();
