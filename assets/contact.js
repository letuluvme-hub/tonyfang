/* 方拓工作室 · 联系区转化增强（全站共用）
 *
 * 为什么有这个文件：
 * 数据（data/stats.json，2026-07-20 起 14 天）显示 121 次访问里有 20 次滚到了
 * 底部二维码区（16.5%），但「复制微信号」0 次 —— 到了联系区却一个都没加上。
 * 原始联系区的问题：
 *   1) 手机上看到的是二维码，而同一台手机没法扫自己屏幕上的码；
 *   2) 微信号那行是正文小字，「复制」是个 11.5px 的次要按钮，不像是要点的；
 *   3) 复制完没有下一步指引，用户不知道复制了要去微信干什么。
 *
 * 这里在运行时把所有页面的 #wechat 区块统一增强（11 个页面结构一致，改一处全站生效）：
 *   - 「复制微信号」升级为整行主按钮；复制后就地展开「去微信怎么加」四步指引
 *   - 非微信环境额外给「打开微信」（weixin:// 唤起 App）和「直接打电话」兜底
 *   - 二维码提示按环境分流：微信内提示长按识别，微信外提示扫一扫
 *   - 按页面自动生成备注词（诊断/论文诊断/建站/调研），降低「加了说什么」的犹豫
 *
 * 埋点：新按钮沿用 class="copy-wx"，analytics.js 的事件委托会继续记 wechat_copy；
 * 另外新增 wechat_open（唤起微信）、tel_click（打电话）两个事件。
 */
(function () {
  var box = document.getElementById('wechat');
  if (!box) return;

  var WX = '15900858511';
  var isWeChat = /MicroMessenger/i.test(navigator.userAgent);
  var isMobile = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);

  // 按页面给备注词，用户加好友时直接照抄
  var path = location.pathname;
  // 线上是无后缀 clean URL（/tutoring），本地预览才是 /tutoring.html —— 两种都要认，
  // 否则线上永远匹配不到，备注词全部退回默认的「咨询」。
  var key = (path.match(/(tutoring|thesis|website|research|zhongkao)(\.html)?$/) || [])[1];
  // 中考干货合集页（海报扫码承接页）走辅导的备注词
  if (key === 'zhongkao') { key = 'tutoring'; }
  // 首页主推中考辅导（辅导入口卡承诺的是「卷子拍照发我，48 小时回一份免费书面诊断」），
  // 备注词跟着这句走；论文等其他访客从分流条进各自服务页，那边的备注词各归各。
  // 这条注释 2026-08-26 之前写的是「hero CTA 承诺的是免费约学情诊断」，首页上并没有这样
  // 一个 hero CTA，照注释找会找错地方。改口径时以页面为准，别信这里的转述。
  if (!key && (path === '/' || /(^|\/)index\.html$/.test(path))) { key = 'tutoring'; }
  if (!key && path.indexOf('/blog/') !== -1) {
    if (/junior-high|zhongkao/.test(path)) { key = 'tutoring'; }
    else if (/thesis/.test(path)) { key = 'thesis'; }
    else if (/website/.test(path)) { key = 'website'; }
    else if (/xiaohongshu|data/.test(path)) { key = 'research'; }
  }
  // 论文页用「论文诊断」而不是「论文」：改版后首单交付物是免费的书面开题诊断，
  // 备注词跟 CTA 文案对上，加好友时对方一看就知道是来领诊断的。
  // 辅导线 2026-08 改版后同理：首单交付物是免费的一页纸书面学情诊断，备注词从「辅导」
  // 改成「诊断」。tutoring 这一档同时覆盖首页、zhongkao.html 和中考类博客页，所以从
  // 这几个入口加微信的家长看到的备注词也一起变了，tutoring.html 与 zhongkao.html 里
  // 硬写的那两行「备注「诊断」」要跟着这里一致。
  var remark = { tutoring: '诊断', thesis: '论文诊断', website: '建站', research: '调研' }[key] || '咨询';

  function track(ev) {
    if (window.__ftTrack) { window.__ftTrack(ev); }
  }

  // —— 找到原来那行「微信号：15900858511 [复制]」，整行替换掉 ——
  // 注意：必须从「复制」按钮往上取它的直接父节点。用 querySelector('.copy-wx') 从
  // #wechat 往下找会命中最外层的 position:relative 包裹层（它也包含这个按钮），
  // 一替换就把标题、二维码提示和二维码图片一起删掉了。
  var oldBtn = box.querySelector('.copy-wx');
  var oldLine = oldBtn ? oldBtn.parentNode : null;
  if (!oldLine || oldLine === box || oldLine.textContent.indexOf('微信号') === -1) return;

  var wrap = document.createElement('div');
  wrap.style.cssText = 'margin:14px 0 6px;';

  // 主按钮：复制微信号
  var btn = document.createElement('button');
  btn.className = 'copy-wx';
  btn.type = 'button';
  btn.style.cssText = 'display:flex;align-items:center;justify-content:center;gap:8px;width:100%;box-sizing:border-box;' +
    'background:var(--color-brand);color:var(--color-paper);border:0;border-radius:10px;padding:14px 12px;cursor:pointer;' +
    'font-family:inherit;font-size:16px;font-weight:700;letter-spacing:1px;' +
    'box-shadow:0 6px 18px rgba(181,68,46,0.35);transition:background .2s;';
  btn.innerHTML = '<span style="font-size:15px;">复制微信号</span>' +
    '<span style="font-family:monospace;font-size:16.5px;letter-spacing:1.5px;">' + WX + '</span>';

  // 复制后的四步指引（默认收起）
  var guide = document.createElement('div');
  guide.style.cssText = 'display:none;margin-top:10px;background:rgba(250,249,246,0.07);border:1px solid var(--color-ink-3);' +
    'border-radius:10px;padding:12px 14px;text-align:left;font-size:12.5px;color:var(--color-border-6);line-height:1.85;';
  guide.innerHTML =
    '<div style="color:var(--color-paper);font-weight:700;font-size:13px;margin-bottom:4px;">微信号已复制，接着这样加：</div>' +
    '<div>① 打开微信，点右上角 <b style="color:var(--color-paper);">+</b> → 添加朋友</div>' +
    '<div>② 在搜索框<b style="color:var(--color-paper);">长按粘贴</b>，搜索这个号</div>' +
    '<div>③ 点「添加到通讯录」</div>' +
    '<div>④ 验证信息写上 <b style="color:var(--color-paper);">「' + remark + '」</b>，我会优先通过</div>';

  // 兜底入口：微信外唤起 App / 直接打电话
  var alt = document.createElement('div');
  alt.style.cssText = 'display:flex;gap:10px;margin-top:10px;';
  function altBtn(text, href, ev) {
    var a = document.createElement('a');
    a.href = href;
    a.textContent = text;
    a.style.cssText = 'flex:1;text-align:center;padding:11px 6px;border:1px solid var(--color-muted);border-radius:10px;' +
      'color:var(--color-paper);font-size:13.5px;font-weight:600;text-decoration:none;';
    a.addEventListener('click', function () { track(ev); });
    return a;
  }
  if (!isWeChat && isMobile) { alt.appendChild(altBtn('打开微信', 'weixin://', 'wechat_open')); }
  alt.appendChild(altBtn('直接打电话', 'tel:' + WX, 'tel_click'));

  var mail = document.createElement('div');
  mail.style.cssText = 'font-size:12px;color:var(--color-muted-3);margin-top:10px;';
  mail.textContent = '也可以邮件：15900858511@163.com';

  wrap.appendChild(btn);
  wrap.appendChild(guide);
  wrap.appendChild(alt);
  wrap.appendChild(mail);
  oldLine.parentNode.replaceChild(wrap, oldLine);

  // 原来那行邮箱重复了，去掉
  var sib = wrap.nextElementSibling;
  if (sib && sib.textContent.trim() === '15900858511@163.com') { sib.parentNode.removeChild(sib); }

  // —— 复制逻辑（原页面的内联脚本只绑定了页面初始的 .copy-wx，这里自带一份）——
  function copied() {
    btn.innerHTML = '<span style="font-size:15.5px;">✓ 已复制 ' + WX + '，去微信搜索添加</span>';
    btn.style.background = 'var(--color-ok)';
    btn.style.boxShadow = '0 6px 18px rgba(74,155,110,0.35)';
    guide.style.display = 'block';
  }
  btn.addEventListener('click', function () {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(WX).then(copied, fallback);
    } else { fallback(); }
    function fallback() {
      var i = document.createElement('input');
      i.value = WX;
      i.setAttribute('readonly', '');
      i.style.cssText = 'position:absolute;left:-9999px;';
      document.body.appendChild(i);
      i.select();
      i.setSelectionRange(0, WX.length);
      try { document.execCommand('copy'); } catch (e) {}
      document.body.removeChild(i);
      copied();   // 兜底失败也展开指引，用户可以手抄号码
    }
  });

  // —— 二维码提示按环境分流 ——
  var qr = box.querySelector('img[src*="wechat-qr"]');
  var hint = null;
  var all = box.querySelectorAll('div');
  for (var j = 0; j < all.length; j++) {
    if (all[j].children.length === 0 && all[j].textContent.indexOf('长按识别') !== -1) { hint = all[j]; break; }
  }
  if (hint) {
    hint.innerHTML = isWeChat
      ? '长按下方二维码 → 识别图中二维码 · 备注「' + remark + '」'
      // 手机上打开的不是微信时，二维码没法扫自己屏幕，只能复制微信号或存图再识别
      : (isMobile ? '手机上扫不了自己屏幕上的码，用下面的方式加我 · 备注「' + remark + '」'
                  : '手机微信「扫一扫」扫这个码 · 备注「' + remark + '」');
  }

  // 非微信的手机浏览器：补一条「存图 → 微信扫一扫 → 相册选图」的路径。
  // 长按保存到相册后，微信「扫一扫」右上角可以从相册选图识别，这条路是通的，
  // 只是没人会主动想到，得写出来。
  if (qr && isMobile && !isWeChat) {
    var save = document.createElement('div');
    save.style.cssText = 'margin:10px auto 0;max-width:310px;font-size:12px;color:var(--color-muted-3);line-height:1.75;';
    save.innerHTML = '<b style="color:var(--color-border-6);font-weight:600;">或者</b>：长按上面的二维码存到相册 → 打开微信「扫一扫」→ ' +
      '点右上角<b style="color:var(--color-border-6);font-weight:600;">相册</b> → 选中刚存的图';
    // 放在「复制微信号」主按钮之后：复制是最快的一条路，存图识别是备选
    wrap.insertBefore(save, alt);
  }
  // 长按二维码 = 想加但没加成的信号，单独记一笔
  if (qr) {
    var t = null;
    qr.addEventListener('touchstart', function () {
      t = setTimeout(function () { track('qr_press'); }, 600);
    }, { passive: true });
    ['touchend', 'touchmove', 'touchcancel'].forEach(function (e) {
      qr.addEventListener(e, function () { if (t) { clearTimeout(t); t = null; } }, { passive: true });
    });
  }
})();
