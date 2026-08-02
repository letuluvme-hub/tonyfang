/* 方拓工作室 · 底部悬浮咨询条（全站共用）
 *
 * 作用：手机上滚动阅读时，底部始终有一个「价格 + 加微信」的转化入口，
 * 不用翻回顶部或翻到页尾就能咨询。
 *
 * 行为：
 * - 页面必须有 #wechat 区块（联系区），否则不显示（stats/404 天然不受影响）
 * - 向下滚过一屏的 40% 后出现；滚到 #wechat 联系区附近自动隐藏，不挡二维码
 * - 文案按页面自动匹配（tutoring/thesis/website/research/博客/首页）
 * - 点击走 href="#wechat"，analytics.js 会自动记为 cta_click（label=bar，用于区分
 *   悬浮条 / 首屏 / 导航栏各自的贡献）
 *
 * 调价提醒：这里的价格文案要和对应服务页「明码标价」区保持一致。
 */
(function () {
  var target = document.getElementById('wechat');
  if (!target || !document.body) return;

  var msgs = {
    tutoring: { t: '体验课 ¥99 · 不满意全额退', s: '第一次学情诊断免费' },
    thesis:   { t: '单次咨询 ¥299 · 套餐 ¥1499 起', s: '先免费评估 30 分钟' },
    website:  { t: '落地页 ¥1999 起 · 官网 ¥4999 起', s: '发需求 24 小时内回报价' },
    research: { t: '赛道快报 ¥1999 起', s: '带着问题聊，免费' }
  };
  var m;
  var path = location.pathname;
  var key = (path.match(/(tutoring|thesis|website|research)\.html$/) || [])[1];
  if (key) { m = msgs[key]; }
  else if (path.indexOf('/blog/') !== -1) {
    // 博客按文章分类兜底到对应服务的文案
    if (/junior-high|zhongkao/.test(path)) { m = msgs.tutoring; }
    else if (/thesis/.test(path)) { m = msgs.thesis; }
    else if (/website/.test(path)) { m = msgs.website; }
    else if (/xiaohongshu|data/.test(path)) { m = msgs.research; }
    else { m = { t: '有类似的问题？', s: '聊 30 分钟，不花钱' }; }
  } else { m = { t: '明码标价 · 免费咨询', s: '先聊清楚再谈钱，不合适不接单' }; }

  var bar = document.createElement('div');
  bar.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:9990;transform:translateY(110%);transition:transform .3s ease;';
  var inner = document.createElement('div');
  inner.style.cssText = 'max-width:375px;margin:0 auto;display:flex;align-items:center;gap:12px;' +
    'background:rgba(38,37,31,0.97);padding:10px 16px;padding-bottom:calc(10px + env(safe-area-inset-bottom));' +
    'box-shadow:0 -6px 24px rgba(38,37,31,0.25);' +
    "font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;";
  var txt = document.createElement('div');
  txt.style.cssText = 'flex:1;min-width:0;color:#FAF9F6;line-height:1.45;';
  var t1 = document.createElement('div');
  t1.style.cssText = 'font-size:13.5px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;';
  t1.textContent = m.t;
  var t2 = document.createElement('div');
  t2.style.cssText = 'font-size:11.5px;color:#A9A296;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;';
  t2.textContent = m.s;
  txt.appendChild(t1); txt.appendChild(t2);
  var btn = document.createElement('a');
  btn.href = '#wechat';
  btn.setAttribute('data-cta', 'bar');   // analytics.js 用它区分 CTA 位置
  // 「加微信」是个高承诺动作（要把陌生人放进通讯录），14 天 0 点击。
  // 改成先强调「免费/不花钱」这个低门槛动作，加微信只是顺带的手段。
  btn.textContent = '免费咨询';
  btn.style.cssText = 'flex-shrink:0;background:#B5442E;color:#FAF9F6;font-size:14.5px;font-weight:700;' +
    'letter-spacing:1px;padding:11px 22px;border-radius:999px;text-decoration:none;';
  inner.appendChild(txt); inner.appendChild(btn);
  bar.appendChild(inner);
  document.body.appendChild(bar);

  var nearContact = false, scrolled = false, shown = false;
  function update() {
    var want = scrolled && !nearContact;
    if (want === shown) return;
    shown = want;
    bar.style.transform = want ? 'translateY(0)' : 'translateY(110%)';
  }
  function onScroll() {
    scrolled = window.scrollY > window.innerHeight * 0.4;
    update();
  }
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (entries) {
      entries.forEach(function (x) { nearContact = x.isIntersecting; });
      update();
    }, { rootMargin: '0px 0px 40px 0px', threshold: 0 }).observe(target);
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
})();
