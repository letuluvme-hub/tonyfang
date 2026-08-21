/* 方拓工作室 · 底部悬浮咨询条（全站共用）
 *
 * 为什么要有它：改版后移动端首页 4.8 屏里只有 3 个 CTA，最长有 3.7 屏完全没有可点的
 * 入口（iPhone 13 视口实测）。访客滑过第一屏之后要连划三四屏才能再看到咨询入口，
 * 这条常驻的悬浮条就是补这段空白。
 *
 * 行为：
 * - 页面必须有 #wechat 区块（联系区），否则不显示（stats/404 天然不受影响）
 * - 向下滚过一屏的 40% 后出现；滚到 #wechat 联系区附近自动隐藏，不挡二维码
 * - 文案按页面自动匹配（tutoring/thesis/website/research/博客/首页）
 * - 点击走 href="#wechat"，analytics.js 会自动记为 cta_click（label=bar，用于区分
 *   悬浮条 / 首屏 / 导航栏各自的贡献）
 *
 * 文案约束：除 thesis 外各页不提具体价格（README「关键词布局」段），这里也只说
 * 「免费 / 先聊」这类低门槛动作。论文文案跟随「免费领书面开题诊断」的统一口径
 * （README「价格表」一节，本文件已列入改价联动表——改免费诊断的说法时这里要同步）。
 * 每行文案是 nowrap + ellipsis，320px 窄屏下第一行控制在 12 个汉字内才不会被截断。
 */
(function () {
  var target = document.getElementById('wechat');
  if (!target || !document.body) return;

  var msgs = {
    tutoring: { t: '学情诊断，第一次免费', s: '先聊清楚再谈钱，不合适不接单' },
    thesis:   { t: '免费领书面开题诊断', s: '发题目或稿子，48 小时回意见' },
    website:  { t: '发需求，24 小时内回报价', s: '先免费评估，不合适不接单' },
    research: { t: '带着问题来聊，先不花钱', s: '只用公开数据，不碰隐私' }
  };
  var m;
  var path = location.pathname;
  // 线上是无后缀的 clean URL（/tutoring），本地预览可能带 .html，两种都认
  var key = (path.match(/(?:^|\/)(tutoring|thesis|website|research|zhongkao)(?:\.html)?$/) || [])[1];
  // 中考干货合集页（海报扫码承接页）用辅导的文案
  if (key === 'zhongkao') { key = 'tutoring'; }
  if (key) { m = msgs[key]; }
  // 练习页（/lianxi/）承接的是中考辅导的读者，跟干货合集页同一套文案
  else if (path.indexOf('/lianxi/') !== -1) { m = msgs.tutoring; }
  else if (path.indexOf('/blog/') !== -1) {
    // 博客按文章分类兜底到对应服务的文案
    if (/junior-high|zhongkao/.test(path)) { m = msgs.tutoring; }
    else if (/thesis/.test(path)) { m = msgs.thesis; }
    else if (/website/.test(path)) { m = msgs.website; }
    else if (/xiaohongshu|data/.test(path)) { m = msgs.research; }
    else { m = { t: '有类似的问题？', s: '聊 30 分钟，不花钱' }; }
  }
  // 首页 2026-08-21 起不引用本文件（首页正文只讲产品，不挂悬浮咨询条），
  // 这条分支现在走不到，留着是防以后又有别的入口把首页路径带进来
  else if (path === '/' || /(^|\/)index\.html$/.test(path)) { m = msgs.tutoring; }
  else { m = { t: '先聊清楚再谈钱', s: '咨询免费 · 不合适不接单' }; }

  var bar = document.createElement('div');
  bar.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:9990;transform:translateY(110%);transition:transform .3s ease;';
  var inner = document.createElement('div');
  // 宽度与左右内边距由 base.css 的 #ft-cta-bar-inner 按断点给（跟随正文列）。
  // 这里不写死，否则内联样式会压过样式表，宽屏下悬浮条会卡在手机宽度。
  inner.id = 'ft-cta-bar-inner';
  inner.style.cssText = 'margin:0 auto;display:flex;align-items:center;gap:12px;' +
    'background:rgba(38,37,31,0.97);padding-top:10px;padding-bottom:calc(10px + env(safe-area-inset-bottom));' +
    'box-shadow:0 -6px 24px rgba(38,37,31,0.25);' +
    "font-family:var(--font-body);";
  var txt = document.createElement('div');
  txt.style.cssText = 'flex:1;min-width:0;color:var(--color-paper);line-height:1.45;';
  var t1 = document.createElement('div');
  t1.style.cssText = 'font-size:13.5px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;';
  t1.textContent = m.t;
  var t2 = document.createElement('div');
  t2.style.cssText = 'font-size:11.5px;color:var(--color-muted-3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;';
  t2.textContent = m.s;
  txt.appendChild(t1); txt.appendChild(t2);
  var btn = document.createElement('a');
  btn.href = '#wechat';
  btn.setAttribute('data-cta', 'bar');   // analytics.js 用它区分 CTA 位置
  // 「加微信」是个高承诺动作（要把陌生人放进通讯录）。改成先强调「免费」这个
  // 低门槛动作，加微信只是顺带的手段——和导航栏、首屏按钮的说法保持一致。
  btn.textContent = '免费咨询';
  btn.style.cssText = 'flex-shrink:0;background:var(--color-brand);color:var(--color-paper);font-size:14.5px;font-weight:700;' +
    'letter-spacing:1px;padding:11px 20px;border-radius:999px;text-decoration:none;';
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
