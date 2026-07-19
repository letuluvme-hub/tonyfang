/* 方拓工作室 · 访问统计与转化漏斗埋点
 *
 * 使用方法：注册后把统计 ID 填到下面两个常量里即可全站生效。
 * 1) 百度统计（推荐，国内主力）：tongji.baidu.com 注册 → 新增站点
 *    → 获取代码里 hm.js? 后面的 32 位 ID，填入 BAIDU_ID。
 * 2) Microsoft Clarity（可选，热力图+会话回放）：clarity.microsoft.com
 *    注册 → 项目 ID 填入 CLARITY_ID。
 *
 * 漏斗事件（类别/动作）：
 *   funnel/cta_click     —— 点击任意「加微信」按钮
 *   funnel/wechat_view   —— 滚动到底部二维码区（真实触达）
 *   funnel/wechat_copy   —— 点击「复制」微信号（最强转化信号）
 *   funnel/article_read  —— 博客文章读完 75%
 *   nav/service_click    —— 点击服务页链接
 *   nav/blog_click       —— 点击博客链接
 */
(function () {
  var BAIDU_ID = '';   // ← 百度统计 32 位 ID
  var CLARITY_ID = ''; // ← Clarity 项目 ID（可选）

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

  function track(cat, act, label) {
    label = label || location.pathname;
    if (window._hmt) { window._hmt.push(['_trackEvent', cat, act, label]); }
    if (window.clarity) { window.clarity('event', cat + '_' + act); }
  }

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
