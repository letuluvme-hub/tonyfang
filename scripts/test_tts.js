/* 英语朗读模块（assets/tts.js）的浏览器验证
 *
 * 这个模块最难的部分是「安卓微信里 speechSynthesis 存在但不出声」，属于本地点不出来、
 * 真机上才暴露的问题，所以用 Playwright 把四种环境都模拟一遍，改 tts.js 之后跑一次。
 *
 *   [A] Web Speech 可用            iOS 微信 / Safari / 桌面 Chrome
 *   [B] speak() 静默失败           安卓微信 X5：验证 1.6 秒探测后切音频引擎
 *   [C] 两个引擎都挂                验证给出「在浏览器打开」的提示而不是静默失灵
 *   [D] 安卓微信 UA                 验证跳过探测、首次点击就走音频
 *
 * 跑法（本仓库不带 node 依赖，playwright 需要单独装一次）：
 *   python3 -m http.server 8848 &
 *   npm i -g playwright && npx playwright install chromium
 *   node scripts/test_tts.js
 *
 * CHROME 环境变量可指定 chromium 路径，不设就用 playwright 自带的。
 */
const { chromium } = require('playwright');

const BASE = process.env.BASE || 'http://127.0.0.1:8848';
const LAUNCH = process.env.CHROME ? { executablePath: process.env.CHROME } : {};
const PAGE = BASE + '/blog/english-reading-practice-1.html';

// 一段极短的合法 WAV，给音频引擎当假音源（headless 下也能正常触发 playing/ended）
function wav(ms = 120) {
  const rate = 8000, n = Math.round(rate * ms / 1000);
  const b = Buffer.alloc(44 + n * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVE', 8);
  b.write('fmt ', 12); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22);
  b.writeUInt32LE(rate, 24); b.writeUInt32LE(rate * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34);
  b.write('data', 36); b.writeUInt32LE(n * 2, 40);
  return b;
}

const FAKE_WS = (mode) => `(() => {
  const spoken = [];
  window.__spoken = spoken;
  function Utt(t) { this.text = t; }
  const synth = {
    getVoices: () => (${mode === 'ok'} ? [{ lang: 'en-US', name: 'Fake US' }, { lang: 'en-GB', name: 'Fake UK' }] : []),
    cancel() { if (this._cur) { const u = this._cur; this._cur = null; clearTimeout(u._t1); clearTimeout(u._t2);
                 if (u.onerror) u.onerror({ error: 'canceled' }); } },
    pause() {}, resume() {},
    speak(u) {
      spoken.push({ text: u.text, lang: u.lang, rate: u.rate, voice: u.voice && u.voice.name, at: Date.now() });
      if (${mode !== 'ok'}) return;          // 安卓微信：不报错也不出声
      this._cur = u;
      u._t1 = setTimeout(() => { if (u.onstart) u.onstart(); }, 5);
      u._t2 = setTimeout(() => { this._cur = null; if (u.onend) u.onend(); }, 250);
    },
    addEventListener() {}
  };
  const sv = Element.prototype.scrollIntoView;
  Element.prototype.scrollIntoView = function (o) { return sv.call(this, { block: (o && o.block) || 'start' }); };
  Object.defineProperty(window, 'speechSynthesis', { value: synth, configurable: true });
  Object.defineProperty(window, 'SpeechSynthesisUtterance', { value: Utt, configurable: true });
})()`;

let failures = 0;
function check(name, cond, extra) {
  if (cond) { console.log('  PASS  ' + name); }
  else { failures++; console.log('  FAIL  ' + name + (extra !== undefined ? '  → ' + JSON.stringify(extra) : '')); }
}

(async () => {
  const browser = await chromium.launch(LAUNCH);

  // ---------- 场景 A：Web Speech 可用（iOS 微信 / Safari / 桌面 Chrome）----------
  {
    console.log('\n[A] Web Speech 可用');
    const ctx = await browser.newContext();
    const page = await ctx.newPage();
    await page.addInitScript(FAKE_WS('ok'));
    await page.goto(PAGE, { waitUntil: 'load' });

    const bars = await page.locator('.ft-tts-bar').count();
    check('每篇原文各生成一条控制条（3）', bars === 3, bars);

    const sents = await page.locator('[data-tts="passage"] .ft-tts-s').count();
    check('正文按句拆分（>20 句）', sents > 20, sents);

    const words = await page.locator('[data-tts="vocab"] .ft-tts-w').count();
    check('生词全部可点（>25 个）', words > 25, words);

    // 句子拆分质量：第一篇第一段应为 3 句，且句末标点齐全
    const first = await page.evaluate(() =>
      [...document.querySelectorAll('[data-tts="passage"]')][0]
        .querySelectorAll('p')[0].querySelectorAll('.ft-tts-s')
        .length);
    check('第一段拆成 3 句', first === 3, first);

    const noOrphan = await page.evaluate(() =>
      [...document.querySelectorAll('.ft-tts-s')].every(s => /[A-Za-z]/.test(s.textContent)));
    check('没有产生空句子片段', noOrphan);

    // —— 全文朗读 ——
    await page.evaluate(() => { window.__spoken.length = 0; });
    await page.locator('.ft-tts-main').first().click();
    await page.waitForTimeout(900);
    const spoken = await page.evaluate(() => window.__spoken.map(s => s.text));
    check('全文朗读按顺序念多句', spoken.length >= 3, spoken.slice(0, 2));
    check('第一句正确', /^In a small town in Yunnan Province/.test(spoken[0] || ''), spoken[0]);
    check('第二句正确', /^The nearest one is over forty/.test((spoken[1] || '').trim()), spoken[1]);
    const lang = await page.evaluate(() => window.__spoken[0].lang);
    check('默认美音 en-US', lang === 'en-US', lang);

    const live = await page.locator('.ft-tts-bar.is-live').count();
    check('播放中控制条吸顶（is-live）', live === 1, live);
    const hl = await page.locator('.ft-tts-on').count();
    check('当前句高亮唯一', hl === 1, hl);

    // 暂停 / 继续
    await page.locator('.ft-tts-main').first().click();
    await page.waitForTimeout(120);
    const label = await page.locator('.ft-tts-main').first().textContent();
    check('暂停后按钮变「继续」', /继续/.test(label), label);
    await page.evaluate(() => { window.__spoken.length = 0; });
    await page.locator('.ft-tts-main').first().click();
    await page.waitForTimeout(300);
    const resumed = await page.evaluate(() => window.__spoken.length);
    check('继续后重念当前句', resumed >= 1, resumed);

    // 停止
    await page.locator('.ft-tts-bar').first().locator('button', { hasText: '■' }).click();
    await page.waitForTimeout(80);
    check('停止后清除高亮', (await page.locator('.ft-tts-on').count()) === 0);

    // —— 例句朗读：点单句 ——
    await page.evaluate(() => { window.__spoken.length = 0; });
    await page.locator('[data-tts="passage"] .ft-tts-s').nth(4).click();
    await page.waitForTimeout(600);
    const one = await page.evaluate(() => window.__spoken.map(s => s.text));
    check('点句子只念这一句', one.length === 1, one);

    // —— 生词朗读 ——
    await page.evaluate(() => { window.__spoken.length = 0; });
    await page.locator('[data-tts="vocab"] .ft-tts-w').first().click();
    await page.waitForTimeout(600);
    const w = await page.evaluate(() => window.__spoken.map(s => s.text));
    check('点生词只念这个词', w.length === 1 && w[0] === 'public library', w);

    // —— 生词 + 例句 ——
    await page.locator('button', { hasText: '只读单词' }).first().click();
    await page.evaluate(() => { window.__spoken.length = 0; });
    // "showed up" 在原文第 3 段出现，属于第一篇
    await page.locator('[data-tts="vocab"] .ft-tts-w', { hasText: 'showed up' }).first().click();
    await page.waitForTimeout(1200);
    const we = await page.evaluate(() => window.__spoken.map(s => s.text));
    check('单词+例句：先词后句', we.length === 2 && we[0] === 'showed up' &&
          /only three or four kids showed up/.test(we[1] || ''), we);

    // —— 连读全部生词 ——
    await page.locator('button', { hasText: '单词+例句' }).first().click();  // 切回只读单词
    await page.evaluate(() => { window.__spoken.length = 0; });
    await page.locator('button', { hasText: '连读全部' }).first().click();
    await page.waitForTimeout(6000);
    const all = await page.evaluate(() => window.__spoken.map(s => s.text));
    check('连读全部念完 9 个生词', all.length === 9, all);

    // —— 语速 / 口音 ——
    await page.locator('.ft-tts-bar').first().locator('button', { hasText: '0.75×' }).click();
    await page.locator('.ft-tts-bar').first().locator('button', { hasText: '英音' }).click();
    await page.evaluate(() => { window.__spoken.length = 0; });
    await page.locator('[data-tts="passage"] .ft-tts-s').first().click();
    await page.waitForTimeout(600);
    const opt = await page.evaluate(() => window.__spoken[0]);
    check('语速 0.75 生效', opt && opt.rate === 0.75, opt);
    check('英音 en-GB 生效', opt && opt.lang === 'en-GB' && opt.voice === 'Fake UK', opt);

    // —— 逐句跟读：句与句之间留出 ≥1.2 秒空档 ——
    await page.locator('.ft-tts-bar').first().locator('button', { hasText: '1.0×' }).click();
    await page.locator('.ft-tts-bar').first().locator('button', { hasText: '美音' }).click();
    await page.locator('.ft-tts-bar').first().locator('button', { hasText: '逐句跟读' }).click();
    await page.evaluate(() => { window.__spoken.length = 0; });
    await page.locator('.ft-tts-main').first().click();
    await page.waitForTimeout(3200);
    const sh = await page.evaluate(() => window.__spoken.map(s => s.at));
    const gap = sh.length >= 2 ? sh[1] - sh[0] : 0;
    check('逐句跟读留出复述空档（≥1.4s）', sh.length >= 2 && gap >= 1400, [sh.length, gap]);
    check('跟读模式下节奏明显放慢（3.2s 内不超过 3 句）', sh.length <= 3, sh.length);
    await page.locator('.ft-tts-bar').first().locator('button', { hasText: '■' }).click();
    await page.locator('.ft-tts-bar').first().locator('button', { hasText: '逐句跟读' }).click();  // 关掉
    // 复原成非默认值，好让下面的「跨页记忆」确实在验证持久化
    await page.locator('.ft-tts-bar').first().locator('button', { hasText: '0.75×' }).click();
    await page.locator('.ft-tts-bar').first().locator('button', { hasText: '英音' }).click();

    // 跨页记忆
    const page2 = await ctx.newPage();
    await page2.addInitScript(FAKE_WS('ok'));
    await page2.goto(BASE + '/blog/english-essay-practice-2.html', { waitUntil: 'load' });
    const persisted = await page2.evaluate(() =>
      [localStorage.getItem('ft_tts_rate'), localStorage.getItem('ft_tts_accent')]);
    check('语速/口音跨文章记住', persisted[0] === '0.75' && persisted[1] === 'uk', persisted);
    const br = await page2.evaluate(() =>
      [...document.querySelectorAll('[data-tts="passage"]')][0].innerHTML.includes('<br>'));
    check('书信体里的 <br> 未被破坏', br);
    await ctx.close();
  }

  // ---------- 场景 B：speak() 静默失败（安卓微信 X5）----------
  {
    console.log('\n[B] Web Speech 静默失败 → 音频引擎兜底');
    const ctx = await browser.newContext();
    const page = await ctx.newPage();
    const hits = [];
    await page.route('**://dict.youdao.com/**', route => {
      hits.push(route.request().url());
      route.fulfill({ status: 200, contentType: 'audio/wav', body: wav() });
    });
    await page.addInitScript(FAKE_WS('dead'));
    await page.goto(PAGE, { waitUntil: 'load' });

    await page.locator('[data-tts="passage"] .ft-tts-s').first().click();
    await page.waitForTimeout(2600);   // 探测窗口 1.6s + 播放
    check('探测超时后切到音频引擎', hits.length >= 1, hits.length);
    check('请求带上正文句子', /In%20a%20small%20town/.test(hits[0] || ''), (hits[0] || '').slice(0, 120));
    check('默认美音 type=2', /type=2/.test(hits[0] || ''), hits[0]);
    const eng = await page.evaluate(() => sessionStorage.getItem('ft_tts_engine'));
    check('引擎结论记入 sessionStorage', eng === 'audio', eng);

    // 结论记住之后不再空等探测
    hits.length = 0;
    const t0 = Date.now();
    await page.locator('[data-tts="passage"] .ft-tts-s').nth(1).click();
    await page.waitForFunction(() => true);
    await page.waitForTimeout(700);
    check('第二次直接走音频，不再等 1.6 秒', hits.length >= 1 && Date.now() - t0 < 1600, [hits.length, Date.now() - t0]);
    check('后续没有再调用 Web Speech', (await page.evaluate(() => window.__spoken.length)) === 1);

    // 长句切段
    hits.length = 0;
    await page.evaluate(() => {
      const s = [...document.querySelectorAll('[data-tts="passage"] .ft-tts-s')]
        .sort((a, b) => b.textContent.length - a.textContent.length)[0];
      window.__longLen = s.textContent.trim().length; s.click();
    });
    await page.waitForTimeout(1200);
    const longLen = await page.evaluate(() => window.__longLen);
    check('超长句按词边界切成多段请求', longLen <= 150 || hits.length >= 2, [longLen, hits.length]);
    await ctx.close();
  }

  // ---------- 场景 C：两个引擎都不可用 ----------
  {
    console.log('\n[C] 两个引擎都失败 → 给出微信外打开的提示');
    const ctx = await browser.newContext();
    const page = await ctx.newPage();
    await page.route('**://dict.youdao.com/**', route => route.abort('failed'));
    await page.addInitScript(FAKE_WS('dead'));
    await page.goto(PAGE, { waitUntil: 'load' });
    await page.locator('[data-tts="passage"] .ft-tts-s').first().click();
    await page.waitForTimeout(3200);
    const warn = await page.locator('.ft-tts-warn').first().textContent();
    check('提示「在浏览器打开」', /浏览器打开/.test(warn || ''), warn);
    check('失败后不留高亮', (await page.locator('.ft-tts-on').count()) === 0);
    await ctx.close();
  }

  // ---------- 场景 D：安卓微信 UA 直接走音频，不空等 ----------
  {
    console.log('\n[D] 安卓微信 UA：跳过探测直接用音频引擎');
    const ctx = await browser.newContext({
      userAgent: 'Mozilla/5.0 (Linux; Android 13; PGEM10 Build/TP1A) AppleWebKit/537.36 (KHTML, like Gecko) ' +
                 'Version/4.0 Chrome/107.0.5304.141 Mobile Safari/537.36 MMWEBID/1234 MicroMessenger/8.0.42.2460(0x28002A35) WeChat/arm64'
    });
    const page = await ctx.newPage();
    const hits = [];
    await page.route('**://dict.youdao.com/**', route => {
      hits.push(route.request().url());
      route.fulfill({ status: 200, contentType: 'audio/wav', body: wav() });
    });
    await page.addInitScript(FAKE_WS('dead'));
    await page.goto(PAGE, { waitUntil: 'load' });
    const t0 = Date.now();
    await page.locator('[data-tts="passage"] .ft-tts-s').first().click();
    await page.waitForTimeout(600);
    check('首次点击即走音频（无 1.6s 空等）', hits.length >= 1 && Date.now() - t0 < 1500, [hits.length, Date.now() - t0]);
    check('完全没碰 Web Speech', (await page.evaluate(() => window.__spoken.length)) === 0);
    await ctx.close();
  }


  // ---------- 场景 E：/lianxi/ 练习页（正文嵌着 practice.js 的生词按钮）----------
  {
    console.log('\n[E] 练习页：行内生词按钮 + 自带例句');
    const ctx = await browser.newContext();
    const page = await ctx.newPage();
    page.on('pageerror', e => { failures++; console.log('  FAIL  页面报错 → ' + e.message); });
    await page.addInitScript(FAKE_WS('ok'));
    await page.goto(BASE + '/lianxi/en-cat-physics.html', { waitUntil: 'load' });

    check('整篇正文只有一条控制条', (await page.locator('.ft-tts-bar').count()) === 1);

    // 最关键的一条：句子不能被行内 <button class="w"> 切碎
    const withLands = await page.evaluate(() =>
      [...document.querySelectorAll('.ft-tts-s')]
        .map(s => s.textContent.replace(/\s+/g, ' ').trim())
        .filter(t => /\blands\b/.test(t)));
    check('含行内生词按钮的句子保持完整',
      withLands.length === 1 && withLands[0] === 'It lands on its feet.', withLands);

    const btnInside = await page.evaluate(() =>
      [...document.querySelectorAll('.ft-tts-s')].some(s => s.querySelector('.w')));
    check('生词按钮留在句子 span 里（没被移走）', btnInside);

    const wCount = await page.locator('[data-tts="para"] .w').count();
    check('正文生词按钮一个没少（16 个）', wCount === 16, wCount);

    // 中文对照不能被读进去
    const anyCn = await page.evaluate(() =>
      [...document.querySelectorAll('.ft-tts-s')].some(s => /[一-龥]/.test(s.textContent)));
    check('中文对照没有被当成正文', !anyCn);

    // 点生词按钮：应该弹 practice.js 的释义卡，且不触发朗读
    await page.evaluate(() => { window.__spoken.length = 0; });
    await page.locator('[data-tts="para"] .w').first().click();
    await page.waitForTimeout(300);
    check('点生词弹出释义卡（practice.js 未被抢）',
      await page.locator('#gloss.on').count() === 1);
    check('点生词不会顺带朗读整句',
      (await page.evaluate(() => window.__spoken.length)) === 0);

    // 释义卡里注入的喇叭：读单词 + 例句
    check('释义卡里加了朗读按钮', (await page.locator('#gloss-inner .ft-tts-gloss').count()) === 1);
    await page.evaluate(() => { window.__spoken.length = 0; });
    await page.locator('#gloss-inner .ft-tts-gloss').click();
    await page.waitForTimeout(700);
    const g = await page.evaluate(() => window.__spoken.map(s => s.text));
    check('释义卡朗读：先词后例句',
      g.length === 2 && g[0] === 'land' && /lands on its feet/.test(g[1] || ''), g);

    // 正文点句仍然可用
    await page.evaluate(() => { window.__spoken.length = 0; });
    await page.locator('.ft-tts-s').first().click();
    await page.waitForTimeout(400);
    const one = await page.evaluate(() => window.__spoken.map(s => s.text));
    check('点正文句子照常朗读', one.length === 1 && /^Drop a cat from your lap/.test(one[0]), one);

    // 文末词表：点词读词
    await page.evaluate(() => { window.__spoken.length = 0; });
    await page.locator('.vocab-row .ft-tts-w').first().click();
    await page.waitForTimeout(400);
    const vw = await page.evaluate(() => window.__spoken.map(s => s.text));
    check('词表点词只读词', vw.length === 1 && vw[0] === 'land', vw);

    // 切「单词+例句」：练习页自带 eg，命中率应当是 100%
    await page.locator('button', { hasText: '只读单词' }).first().click();
    let egHit = 0;
    const rows = await page.locator('.vocab-row .ft-tts-w').count();
    for (let i = 0; i < rows; i++) {
      await page.evaluate(() => { window.__spoken.length = 0; });
      await page.locator('.vocab-row .ft-tts-w').nth(i).click();
      for (let t = 0; t < 30 && (await page.evaluate(() => window.__spoken.length)) < 2; t++) {
        await page.waitForTimeout(25);
      }
      if ((await page.evaluate(() => window.__spoken.length)) >= 2) egHit++;
    }
    check('词表 16 个词例句全部命中（自带 eg，不用猜）', egHit === rows && rows === 16, [egHit, rows]);

    // 控件混进了「盖住释义」那一行，且用的是站内 .pbtn 样式
    check('控件用站内 .pbtn 样式', (await page.locator('#mask-btn').locator('xpath=..').locator('.pbtn').count()) >= 3);
    await ctx.close();
  }

  await browser.close();
  console.log(failures ? `\n${failures} 项失败` : '\n全部通过');
  process.exit(failures ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
