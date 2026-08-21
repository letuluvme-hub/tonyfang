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
 *   cta_click     —— 点击任意咨询按钮（label 区分位置：hero/nav/price）
 *   wechat_view   —— 滚动到底部二维码区（真实触达）
 *   wechat_copy   —— 点击「复制微信号」（最强转化信号）
 *   wechat_open   —— 微信外点「打开微信」唤起 App
 *   tel_click     —— 点「直接打电话」
 *   qr_press      —— 长按二维码（想加但可能没加成）
 *   share_click   —— 点「转发给需要的人」（首页转发钩子 2026-08-21 已删，暂时没有页面在发这个事件）
 *   scroll_50 / scroll_90 —— 页面滚动深度
 *   article_read  —— 博客文章读完 75%
 *   service_click / blog_click —— 站内导流
 *
 * 2026-08 增补 scroll_50/scroll_90 的原因：首页吃掉 89% 的流量却几乎没产生站内点击，
 * 光看 pv 无法区分「没看到 CTA」还是「看到了不想点」，加滚动深度才能定位。
 *
 * 每条事件带的来源字段：
 *   r —— referrer 域名
 *   q —— 落地页 s / utm_source / from / ref 参数原值（发渠道链接用 ?s=标记，如 ?s=moments）
 *   s —— 归一化来源：ai:ChatGPT / search:百度 / social:小红书 / ref:域名或标记 / internal / direct
 *        微信/小红书等 App 内打开不带 referrer，按 UA 兜底认成 social:*，不再错记 direct
 * pv 额外附带：n=1 本会话第一页（按会话统计来源只数它）；v=new/ret 新老访客；d=m/d 手机/桌面
 *
 * 不统计谁：本地预览（localhost/内网 IP）、Cloudflare 预览域名（*.pages.dev），
 * 以及访问过 ?notrack=1 的设备（自己的手机/电脑各开一次即可永久排除，?notrack=0 恢复）。
 */
(function () {
  var BAIDU_ID = '';   // ← 可选：百度统计 32 位 ID
  var CLARITY_ID = ''; // ← 可选：Clarity 项目 ID
  var NTFY_TOPIC = 'ftuo-fbfbf64b0a186b1b'; // 事件通道（与 .github/workflows/collect-stats.yml 对应）

  // —— 先判断这次访问算不算数（不统计自己）——
  // localStorage/sessionStorage 在无痕模式和部分 App 内置浏览器里会直接抛异常，统一兜住
  function store(kind) { try { return kind === 's' ? sessionStorage : localStorage; } catch (e) { return null; } }
  function sGet(kind, k) { try { var s = store(kind); return s ? s.getItem(k) : null; } catch (e) { return null; } }
  function sSet(kind, k, v) { try { var s = store(kind); if (s) { s.setItem(k, v); } } catch (e) {} }
  function sDel(kind, k) { try { var s = store(kind); if (s) { s.removeItem(k); } } catch (e) {} }
  var isLocal = !location.hostname || location.hostname === 'localhost' || location.hostname === '127.0.0.1' ||
                /^(192\.168|10)\./.test(location.hostname) || /\.local$/.test(location.hostname);
  var isPreview = /\.pages\.dev$/.test(location.hostname);
  var ntm = /[?&]notrack=([01])/.exec(location.search);
  if (ntm && ntm[1] === '1') { sSet('l', 'ft_notrack', '1'); }
  if (ntm && ntm[1] === '0') { sDel('l', 'ft_notrack'); }
  var TRACK = !(isLocal || isPreview || sGet('l', 'ft_notrack') === '1');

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

  // —— 来源识别（重点：认出 AI 搜索导流）——
  // AI 回答里给出的外链通常带 utm_source（ChatGPT 是 ?utm_source=chatgpt.com，
  // Perplexity 是 ?utm_source=perplexity），而不少 AI 客户端（豆包/Kimi/元宝的内置
  // 浏览器）不发 referrer。所以两条线索都要看：referrer 域名 + utm 参数。
  var AI = [
    [/(^|\.)(chatgpt|openai)\.com$/, 'ChatGPT'],
    [/(^|\.)perplexity\.ai$/, 'Perplexity'],
    [/(^|\.)claude\.ai$/, 'Claude'],
    [/(^|\.)gemini\.google\.com$|(^|\.)bard\.google\.com$/, 'Gemini'],
    [/(^|\.)copilot\.microsoft\.com$/, 'Copilot'],
    [/(^|\.)doubao\.com$/, '豆包'],
    [/(^|\.)(kimi\.com|kimi\.moonshot\.cn|moonshot\.cn)$/, 'Kimi'],
    [/(^|\.)yuanbao\.tencent\.com$/, '腾讯元宝'],
    [/(^|\.)metaso\.cn$/, '秘塔搜索'],
    [/(^|\.)(chatglm\.cn|bigmodel\.cn)$/, '智谱清言'],
    [/(^|\.)tongyi\.(aliyun\.)?com$/, '通义'],
    [/(^|\.)(yiyan|chat)\.baidu\.com$/, '文心一言'],
    [/(^|\.)deepseek\.com$/, 'DeepSeek'],
    [/(^|\.)tiangong\.cn$/, '天工'],
    [/(^|\.)n\.cn$/, '纳米搜索'],
    [/(^|\.)(felo\.ai|devv\.ai|you\.com|poe\.com|phind\.com|monica\.im|grok\.com|meta\.ai)$/, '其他AI']
  ];
  var SEARCH = [
    [/(^|\.)google\./, 'Google'], [/(^|\.)bing\.com$/, 'Bing'], [/(^|\.)baidu\.com$/, '百度'],
    [/(^|\.)sogou\.com$/, '搜狗'], [/(^|\.)so\.com$|(^|\.)360\.cn$/, '360'], [/(^|\.)sm\.cn$/, '神马'],
    [/(^|\.)duckduckgo\.com$/, 'DuckDuckGo'], [/(^|\.)yandex\./, 'Yandex']
  ];
  var SOCIAL = [
    [/(^|\.)(qq\.com|weixin\.qq\.com|weixin110\.qq\.com)$/, '微信'],
    [/(^|\.)(xiaohongshu\.com|xhslink\.com)$/, '小红书'],
    [/(^|\.)(douyin\.com|iesdouyin\.com)$/, '抖音'],
    [/(^|\.)(goofish\.com|idlefish\.com)$/, '闲鱼'],
    [/(^|\.)zhihu\.com$/, '知乎'], [/(^|\.)(weibo\.com|t\.cn)$/, '微博'],
    [/(^|\.)bilibili\.com$/, 'B站']
  ];
  // utm_source 的取值不一定是域名（如 perplexity、openai），单独归一化一次
  var UTM_AI = {
    'chatgpt.com': 'ChatGPT', 'chatgpt': 'ChatGPT', 'openai': 'ChatGPT', 'chat.openai.com': 'ChatGPT',
    'perplexity': 'Perplexity', 'perplexity.ai': 'Perplexity', 'claude': 'Claude', 'claude.ai': 'Claude',
    'gemini': 'Gemini', 'copilot': 'Copilot', 'doubao': '豆包', 'kimi': 'Kimi', 'metaso': '秘塔搜索',
    'deepseek': 'DeepSeek', 'yuanbao': '腾讯元宝'
  };

  function match(list, host) {
    for (var i = 0; i < list.length; i++) { if (list[i][0].test(host)) return list[i][1]; }
    return '';
  }
  function param(name) {
    try {
      var m = new RegExp('[?&]' + name + '=([^&#]*)').exec(location.search);
      return m ? decodeURIComponent(m[1]).slice(0, 40).toLowerCase() : '';
    } catch (e) { return ''; }
  }

  var REF_HOST = document.referrer ? (document.referrer.split('/')[2] || '') : '';
  // 落地页带的来源参数：?s= 是自己发渠道链接用的标记（如 ?s=moments 朋友圈、?s=xhs 小红书、
  // ?s=qr 线下码），utm_source 最通用，from/ref 是国内平台常用写法
  var UTM = param('s') || param('utm_source') || param('from') || param('ref');

  // 归一化来源：ai:xxx / search:xxx / social:xxx / ref:域名 / internal / direct
  var SOURCE = (function () {
    var host = REF_HOST.toLowerCase();
    var hit = UTM_AI[UTM] || (UTM ? match(AI, UTM) : '');
    if (hit) return 'ai:' + hit;
    if (host) {
      hit = match(AI, host); if (hit) return 'ai:' + hit;
      hit = match(SEARCH, host); if (hit) return 'search:' + hit;
      hit = match(SOCIAL, host); if (hit) return 'social:' + hit;
      if (host === location.hostname) return 'internal';
      return 'ref:' + host;
    }
    if (UTM) return 'ref:' + UTM;
    // 微信/小红书等 App 内打开外链基本不带 referrer，按 UA 兜底认渠道，
    // 否则这部分（国内流量的大头）会整批错记成 direct
    var ua = navigator.userAgent || '';
    var APPS = [[/MicroMessenger/i, '微信'], [/xhsdiscover|XiaoHongShu/i, '小红书'],
      [/Aweme|BytedanceWebview/i, '抖音'], [/WeiBo/i, '微博'], [/Zhihu/i, '知乎'],
      [/DingTalk/i, '钉钉'], [/Lark|Feishu/i, '飞书'], [/AlipayClient/i, '支付宝'],
      [/\bQQ\//i, 'QQ']];
    for (var k = 0; k < APPS.length; k++) { if (APPS[k][0].test(ua)) return 'social:' + APPS[k][1]; }
    return 'direct';
  })();

  // —— 会话与访客维度（按会话统计来源时只数每次会话的第一页）——
  var isNewSession = !sGet('s', 'ft_sess');
  if (isNewSession) { sSet('s', 'ft_sess', '1'); }
  var isNewVisitor = !sGet('l', 'ft_seen');
  if (isNewVisitor) { sSet('l', 'ft_seen', '1'); }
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
        r: REF_HOST,
        q: UTM,      // 落地页 s/utm_source/from/ref 原值
        s: SOURCE    // 归一化来源，stats.html 直接按它分组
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

  // 供 contact.js / 页面内联脚本上报自定义事件
  window.__ftTrack = function (ev, label) { track('funnel', ev, label); };

  // 点击类事件
  document.addEventListener('click', function (e) {
    var el = e.target && e.target.closest ? e.target.closest('a,button') : null;
    if (!el) return;
    if (el.classList.contains('copy-wx')) { track('funnel', 'wechat_copy'); return; }
    var h = el.getAttribute('href') || '';
    if (h === '#wechat') { track('funnel', 'cta_click', el.getAttribute('data-cta') || 'inline'); }
    // 站点已改用无后缀 clean URL（/tutoring），旧的 .html 写法也一并兼容
    else if (/(?:^|\/)(tutoring|thesis|website|research)(\.html)?$/.test(h)) { track('nav', 'service_click', h); }
    else if (h.indexOf('blog/') !== -1) { track('nav', 'blog_click', h); }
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
  // 只在文章页记「读完」。列表页线上是 /blog/（没有 index.html），
  // 光排除 index.html 会让列表页也算一次 article_read，把读完率灌高。
  if (/\/blog\/[^/]+$/.test(location.pathname) && location.pathname.indexOf('index.html') === -1) {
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
      'background:var(--color-ink);color:var(--color-paper);border-radius:12px;box-shadow:0 8px 30px rgba(0,0,0,0.28);' +
      'padding:12px 14px;font-family:-apple-system,\'PingFang SC\',\'Microsoft YaHei\',sans-serif;' +
      'font-size:14px;line-height:1.5;opacity:0;transition:opacity .3s,transform .3s;';
    var msg = document.createElement('span');
    msg.style.cssText = 'flex:1;';
    msg.textContent = '网站有更新，刷新看看新版本';
    var btn = document.createElement('button');
    btn.textContent = '刷新';
    btn.style.cssText = 'flex-shrink:0;background:var(--color-brand);color:var(--color-paper);border:0;border-radius:999px;' +
      'padding:7px 16px;font-size:13.5px;font-weight:700;cursor:pointer;font-family:inherit;';
    btn.addEventListener('click', function () { location.reload(); });
    var x = document.createElement('button');
    x.textContent = '×';
    x.setAttribute('aria-label', '关闭');
    x.style.cssText = 'flex-shrink:0;background:transparent;color:var(--color-muted-3);border:0;font-size:18px;' +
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
