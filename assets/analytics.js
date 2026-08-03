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
 *
 * 每条 pv 附带的归因字段：
 *   s —— 来源（渠道标记 > App 内置浏览器 > 搜索引擎 > 外部域名 > direct），整个会话固定
 *   n —— 1 表示这是本次会话的第一个页面（按会话统计来源时只数它，避免翻几页算几个来源）
 *   v —— new / ret，首次访问还是回访
 *   d —— m / d，手机还是桌面
 *
 * 不统计谁：本地预览（localhost）、Cloudflare 预览域名（*.pages.dev），
 * 以及访问过 ?notrack=1 的设备（自己的手机/电脑各开一次即可永久排除，?notrack=0 恢复）。
 */
(function () {
  var BAIDU_ID = '';   // ← 可选：百度统计 32 位 ID
  var CLARITY_ID = ''; // ← 可选：Clarity 项目 ID
  var NTFY_TOPIC = 'ftuo-fbfbf64b0a186b1b'; // 事件通道（与 .github/workflows/collect-stats.yml 对应）

  function param(name) {
    var m = new RegExp('[?&]' + name + '=([^&#]*)').exec(location.search);
    return m ? decodeURIComponent(m[1].replace(/\+/g, ' ')) : '';
  }
  // localStorage/sessionStorage 在无痕模式和部分 App 内置浏览器里会直接抛异常，统一兜住
  function box(kind) { try { return kind === 'session' ? sessionStorage : localStorage; } catch (e) { return null; } }
  function sGet(kind, k) { try { var s = box(kind); return s ? s.getItem(k) : null; } catch (e) { return null; } }
  function sSet(kind, k, v) { try { var s = box(kind); if (s) { s.setItem(k, v); } } catch (e) {} }
  function sDel(kind, k) { try { var s = box(kind); if (s) { s.removeItem(k); } } catch (e) {} }

  // —— 先判断这次访问算不算数 ——
  var host = location.hostname;
  var isLocal = !host || host === 'localhost' || host === '127.0.0.1' ||
                /^(192\.168|10)\./.test(host) || /\.local$/.test(host);
  var isPreview = /\.pages\.dev$/.test(host);
  var nt = param('notrack');
  if (nt === '1') { sSet('local', 'ft_notrack', '1'); }
  if (nt === '0') { sDel('local', 'ft_notrack'); }
  var TRACK = !(isLocal || isPreview || sGet('local', 'ft_notrack') === '1');

  // —— 不蒜子全站计数（免注册）——
  if (TRACK) {
    var bz = document.createElement('script');
    bz.src = 'https://busuanzi.ibruce.info/busuanzi/2.3/busuanzi.pure.mini.js';
    bz.async = true;
    document.head.appendChild(bz);
  }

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

  // —— 来源归因 ——
  // 微信/小红书等 App 内置浏览器打开外链时基本不带 referrer，只能靠 UA 认；
  // 所以「没有 referrer」不等于「直接访问」，要先查 UA 再回落。
  var APPS = [
    [/MicroMessenger/i, 'app-wechat'],
    [/WeiBo/i, 'app-weibo'],
    [/xhsdiscover|XiaoHongShu/i, 'app-xiaohongshu'],
    [/Aweme|BytedanceWebview/i, 'app-douyin'],
    [/QQ\/|QQBrowser\/.*MQQBrowser/i, 'app-qq'],
    [/DingTalk/i, 'app-dingtalk'],
    [/Lark|Feishu/i, 'app-feishu'],
    [/AlipayClient/i, 'app-alipay'],
    [/Zhihu/i, 'app-zhihu']
  ];
  var SEARCH = [
    [/(^|\.)baidu\.com$/, 'se-baidu'], [/(^|\.)google\./, 'se-google'],
    [/(^|\.)bing\.com$/, 'se-bing'], [/(^|\.)so\.com$/, 'se-360'],
    [/(^|\.)sogou\.com$/, 'se-sogou'], [/(^|\.)sm\.cn$/, 'se-shenma'],
    [/(^|\.)duckduckgo\.com$/, 'se-duckduckgo'], [/(^|\.)yandex\./, 'se-yandex'],
    [/(^|\.)toutiao\.com$/, 'se-toutiao'], [/(^|\.)quark\.cn$/, 'se-quark']
  ];

  function detectSource() {
    // 1) 带渠道标记的链接最准：?s=xhs 或标准的 ?utm_source=xxx
    var tag = (param('s') || param('utm_source') || '').toLowerCase().replace(/[^a-z0-9_\-]/g, '').slice(0, 24);
    if (tag) { return tag; }
    // 2) App 内置浏览器
    var ua = navigator.userAgent || '';
    for (var i = 0; i < APPS.length; i++) { if (APPS[i][0].test(ua)) { return APPS[i][1]; } }
    // 3) referrer
    var ref = document.referrer ? (document.referrer.split('/')[2] || '') : '';
    if (ref) {
      if (ref === host || ref === 'www.' + host) { return 'internal'; }
      for (var j = 0; j < SEARCH.length; j++) { if (SEARCH[j][0].test(ref)) { return SEARCH[j][1]; } }
      return ref.replace(/^www\./, '').slice(0, 40);
    }
    // 4) 什么都没有：直接输入网址 / 扫码 / 收藏夹 / 被剥掉 referrer 的客户端
    return 'direct';
  }

  // 会话内固定来源：第一页认出来源后存住，站内翻页不会把来源冲成 internal
  var prevSrc = sGet('session', 'ft_src');
  var isNewSession = !prevSrc;
  var source = isNewSession ? detectSource() : prevSrc;
  if (isNewSession) { sSet('session', 'ft_src', source); }
  var isNewVisitor = !sGet('local', 'ft_seen');
  if (isNewVisitor) { sSet('local', 'ft_seen', '1'); }
  var isMobile = /Mobi|Android|iPhone|iPad|iPod/i.test(navigator.userAgent || '');

  // —— 事件上报 ——
  function beacon(ev, label) {
    if (!TRACK || !NTFY_TOPIC) return;
    try {
      var url = 'https://ntfy.sh/' + NTFY_TOPIC;
      var payload = {
        e: ev,
        p: location.pathname,
        l: label || '',
        r: document.referrer ? (document.referrer.split('/')[2] || '') : '',
        s: source
      };
      if (ev === 'pv') {
        if (isNewSession) { payload.n = 1; }              // 本次会话的第一页
        payload.v = isNewVisitor ? 'new' : 'ret';
        payload.d = isMobile ? 'm' : 'd';
      }
      var body = JSON.stringify(payload);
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
