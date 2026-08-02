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
 *   cta_click     —— 点击任意「加微信」按钮（label 区分位置：hero/bar/nav/inline）
 *   wechat_view   —— 滚动到底部二维码区（真实触达）
 *   wechat_copy   —— 点击「复制微信号」（最强转化信号）
 *   wechat_open   —— 微信外点「打开微信」唤起 App
 *   tel_click     —— 点「直接打电话」
 *   qr_press      —— 长按二维码（想加但可能没加成）
 *   share_click   —— 点「转发给需要的人」
 *   scroll_50 / scroll_90 —— 页面滚动深度
 *   article_read  —— 博客文章读完 75%
 *   service_click / blog_click —— 站内导流
 *
 * 2026-08 增补 scroll_50/scroll_90 的原因：首页吃掉 89% 的流量却没产生一次
 * 站内点击，光看 pv 无法区分「没看到 CTA」还是「看到了不想点」，加滚动深度才能定位。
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

  // 供 contact.js / 页面内联脚本上报自定义事件
  window.__ftTrack = function (ev, label) { track('funnel', ev, label); };

  // 点击类事件
  document.addEventListener('click', function (e) {
    var el = e.target && e.target.closest ? e.target.closest('a,button') : null;
    if (!el) return;
    if (el.classList.contains('copy-wx')) { track('funnel', 'wechat_copy'); return; }
    var h = el.getAttribute('href') || '';
    if (h === '#wechat') { track('funnel', 'cta_click', el.getAttribute('data-cta') || 'inline'); }
    else if (/(?:^|\/)(tutoring|thesis|website|research)\.html$/.test(h)) { track('nav', 'service_click', h); }
    else if (h.indexOf('blog/') !== -1 || (location.pathname.indexOf('/blog/') !== -1 && /\.html$/.test(h))) { track('nav', 'blog_click', h); }
  }, true);

  // 滚动深度：看到页面 50% / 90%（每页各记一次）
  (function () {
    var hit50 = false, hit90 = false;
    function onScroll() {
      var doc = document.documentElement;
      var h = doc.scrollHeight - window.innerHeight;
      if (h <= 0) return;
      var d = (window.scrollY || doc.scrollTop) / h;
      if (!hit50 && d >= 0.5) { hit50 = true; track('funnel', 'scroll_50'); }
      if (!hit90 && d >= 0.9) { hit90 = true; track('funnel', 'scroll_90'); }
      if (hit50 && hit90) { window.removeEventListener('scroll', onScroll); }
    }
    window.addEventListener('scroll', onScroll, { passive: true });
  })();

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

/* —— 内容更新提醒 ——
 * GitHub Pages 对 HTML/资源统一下发 Cache-Control: max-age=600（10 分钟，且改不了），
 * 回访用户可能在缓存窗口内看到旧内容。这里检测「当前页」在服务器上是否出现新版本，
 * 有更新就弹一个小提示条让用户刷新；用内容型 ETag 比对，避免内容未变的重新部署误报。
 */
(function () {
  if (!window.fetch) return;
  var baseETag = null, baseLM = null, shown = false, checking = false, last = 0;
  var url = location.pathname.split('#')[0].split('?')[0];

  function readVer(cb) {
    var u = url + (url.indexOf('?') > -1 ? '&' : '?') + '_cb=' + Date.now();
    fetch(u, { method: 'HEAD', cache: 'no-store' })
      .then(function (r) { cb(r.headers.get('ETag'), r.headers.get('Last-Modified')); })
      .catch(function () { cb(null, null); });
  }
  function changed(et, lm) {
    if (baseETag && et) return et !== baseETag;   // 优先内容型 ETag
    if (baseLM && lm) return lm !== baseLM;        // 回退 Last-Modified
    return false;
  }
  function check() {
    if (shown || checking) return;
    var n = Date.now();
    if (n - last < 60000) return;
    last = n;
    checking = true;
    readVer(function (et, lm) {
      checking = false;
      if (baseETag == null && baseLM == null) { baseETag = et; baseLM = lm; return; } // 建立基线
      if (changed(et, lm)) showToast();
    });
  }
  function showToast() {
    if (shown || !document.body) return;
    shown = true;
    var bar = document.createElement('div');
    bar.setAttribute('role', 'status');
    bar.style.cssText = 'position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:99999;' +
      'width:calc(100% - 32px);max-width:340px;box-sizing:border-box;display:flex;align-items:center;gap:10px;' +
      'background:#26251F;color:#FAF9F6;border-radius:12px;box-shadow:0 8px 30px rgba(0,0,0,0.28);' +
      'padding:12px 14px;font-family:-apple-system,\'PingFang SC\',\'Microsoft YaHei\',sans-serif;' +
      'font-size:14px;line-height:1.5;opacity:0;transition:opacity .3s,transform .3s;';
    var msg = document.createElement('span');
    msg.style.cssText = 'flex:1;';
    msg.textContent = '网站有更新，刷新看看新版本';
    var btn = document.createElement('button');
    btn.textContent = '刷新';
    btn.style.cssText = 'flex-shrink:0;background:#B5442E;color:#FAF9F6;border:0;border-radius:999px;' +
      'padding:7px 16px;font-size:13.5px;font-weight:700;cursor:pointer;font-family:inherit;';
    btn.addEventListener('click', function () { location.reload(); });
    var x = document.createElement('button');
    x.textContent = '×';
    x.setAttribute('aria-label', '关闭');
    x.style.cssText = 'flex-shrink:0;background:transparent;color:#A9A296;border:0;font-size:18px;' +
      'line-height:1;cursor:pointer;padding:0 2px;font-family:inherit;';
    x.addEventListener('click', function () { bar.parentNode && bar.parentNode.removeChild(bar); });
    bar.appendChild(msg); bar.appendChild(btn); bar.appendChild(x);
    document.body.appendChild(bar);
    requestAnimationFrame(function () { bar.style.opacity = '1'; bar.style.transform = 'translateX(-50%) translateY(0)'; });
  }

  setTimeout(check, 2000);
  setInterval(check, 5 * 60 * 1000);
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'visible') check();
  });
})();
