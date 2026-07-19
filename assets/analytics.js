/* 方拓工作室 · 访问统计与转化漏斗埋点（免注册方案）
 *
 * 数据链路（无需注册任何账号）：
 * A) 不蒜子（busuanzi）：全站 UV/PV 计数，stats.html 页展示。
 * B) 漏斗事件 → ntfy.sh 公共通道 → GitHub Actions 每 6 小时聚合到
 *    data/stats.json → stats.html 仪表盘展示。
 * C) 预留：注册百度统计/Clarity 后填入 ID 即可叠加启用。
 *
 * 漏斗事件：
 *   pv            —— 页面访问
 *   cta_click     —— 点击任意「加微信」按钮
 *   wechat_view   —— 滚动到底部二维码区（真实触达）
 *   wechat_copy   —— 点击「复制」微信号（最强转化信号）
 *   article_read  —— 博客文章读完 75%
 *   service_click / blog_click —— 站内导流
 */
(function () {
  var BAIDU_ID = '';   // ← 可选：百度统计 32 位 ID
  var CLARITY_ID = ''; // ← 可选：Clarity 项目 ID
  var NTFY_TOPIC = 'ftuo-fbfbf64b0a186b1b'; // 事件通道（与 .github/workflows/collect-stats.yml 对应）

  // —— 不蒜子全站计数（免注册）——
  var bz = document.createElement('script');
  bz.src = 'https://busuanzi.ibruce.info/busuanzi/2.3/busuanzi.pure.mini.js';
  bz.async = true;
  document.head.appendChild(bz);

  // —— 可选的第三方统计 ——
  if (BAIDU_ID) {
    window._hmt = window._hmt || [];
    var hm = document.createElement('script');
    hm.src = 'https://hm.baidu.com/hm.js?' + BAIDU_ID;
    hm.async = true;
    document.head.appendChild(hm);
  }
  if (CLARITY_ID) {
    (function (c, l, a, r, i, t, y) {
      c[a] = c[a] || function () { (c[a].q = c[a].q || []).push(arguments); };
      t = l.createElement(r); t.async = 1; t.src = 'https://www.clarity.ms/tag/' + i;
      y = l.getElementsByTagName(r)[0]; y.parentNode.insertBefore(t, y);
    })(window, document, 'clarity', 'script', CLARITY_ID);
  }

  // —— 事件上报 ——
  function beacon(ev, label) {
    if (!NTFY_TOPIC) return;
    try {
      var url = 'https://ntfy.sh/' + NTFY_TOPIC;
      var body = JSON.stringify({
        e: ev,
        p: location.pathname,
        l: label || '',
        r: document.referrer ? (document.referrer.split('/')[2] || '') : ''
      });
      if (navigator.sendBeacon) { navigator.sendBeacon(url, body); }
      else if (window.fetch) { fetch(url, { method: 'POST', body: body, keepalive: true }).catch(function () {}); }
    } catch (err) {}
  }
  function track(cat, act, label) {
    beacon(act, label);
    if (window._hmt) { window._hmt.push(['_trackEvent', cat, act, label || location.pathname]); }
    if (window.clarity) { window.clarity('event', cat + '_' + act); }
  }

  // 页面访问
  beacon('pv');

  // 点击类事件
  document.addEventListener('click', function (e) {
    var el = e.target && e.target.closest ? e.target.closest('a,button') : null;
    if (!el) return;
    if (el.classList.contains('copy-wx')) { track('funnel', 'wechat_copy'); return; }
    var h = el.getAttribute('href') || '';
    if (h === '#wechat') { track('funnel', 'cta_click'); }
    else if (/(?:^|\/)(tutoring|thesis|website|research)\.html$/.test(h)) { track('nav', 'service_click', h); }
    else if (h.indexOf('blog/') !== -1 || (location.pathname.indexOf('/blog/') !== -1 && /\.html$/.test(h))) { track('nav', 'blog_click', h); }
  }, true);

  // 触达底部微信区
  var w = document.getElementById('wechat');
  if (w && 'IntersectionObserver' in window) {
    var seen = false;
    new IntersectionObserver(function (entries) {
      entries.forEach(function (x) {
        if (x.isIntersecting && !seen) { seen = true; track('funnel', 'wechat_view'); }
      });
    }, { threshold: 0.3 }).observe(w);
  }

  // 博客文章读完 75%
  if (location.pathname.indexOf('/blog/') !== -1 && location.pathname.indexOf('index.html') === -1) {
    var fired = false;
    window.addEventListener('scroll', function () {
      if (fired) return;
      var doc = document.documentElement;
      if ((window.scrollY + window.innerHeight) / doc.scrollHeight > 0.75) {
        fired = true;
        track('funnel', 'article_read');
      }
    }, { passive: true });
  }
})();
