/* 练习页交互（/lianxi/ 下的页面，以及 /zhongkao 的边读边练版块）。
 * 原生 JS，无依赖，defer 引入。
 *
 * 五件事：
 *   0. 学习进度（localStorage，只在本机，不上报）
 *   1. 点正文里的生词，底部抬起释义卡
 *   2. 生词表「盖住释义」自测，盖住状态下点单行可临时揭开
 *   3. 例题的解答默认收起，点了才展开
 *   3.5 例题先填答案再判，判完自动展开解答（判不了的题没有填空）
 *   4. 英语文章的段落中文对照按需展开
 *
 * zhongkao 页只有第 0 件事用得上，其余几个 init 在找不到对应元素时自己返回。
 *
 * 页面在没有 JS 的时候也要能读：正文、生词表、解答全部是静态 HTML，
 * 收起状态由本脚本在启动时施加（见 initSolutions）。反过来做的话，
 * JS 挂掉或还没加载完，读者就看不到解答了。
 *
 * 埋点走 analytics.js 暴露的 window.__ftTrack(事件名, 标签)。
 * 新增事件必须同步加进 scripts/collect_stats.py 的 KNOWN 集合，
 * 否则聚合时会被当未知事件丢掉。
 */
(function () {
  'use strict';

  function track(ev, label) {
    if (window.__ftTrack) { window.__ftTrack(ev, label); }
  }

  /* 每个事件每页只记一次。读者点二十个生词是同一个行为，
     记二十条只会把 ntfy 通道刷满，还看不出有多少页面真的被用起来了。 */
  var once = {};
  function trackOnce(ev, label) {
    if (once[ev]) { return; }
    once[ev] = 1;
    track(ev, label);
  }

  var slug = (location.pathname.split('/').pop() || '').replace(/\.html$/, '');

  /* ── 0. 学习进度 ─────────────────────────────────
     只存在读者自己的浏览器里，不上报、不进 analytics。
     判定标准是「动过手」而不是「打开过」：展开过解答、盖过词表自测才算练过，
     光扫一眼标题不算，否则这个数字就没有意义了。
     打勾一律由 JS 在运行时施加，静态 HTML 不含任何进度状态，关掉 JS 页面照样完整。 */

  var KEY = 'ft_practice_done';

  function doneList() {
    try {
      var v = JSON.parse(localStorage.getItem(KEY) || '[]');
      return Object.prototype.toString.call(v) === '[object Array]' ? v : [];
    } catch (e) { return []; }
  }

  function markDone() {
    if (!slug) { return; }
    var l = doneList();
    if (l.indexOf(slug) !== -1) { return; }
    l.push(slug);
    try { localStorage.setItem(KEY, JSON.stringify(l)); } catch (e) {}
    paintProgress();
  }

  function tick(el) {
    /* 序号圆圈换成勾。宽高和行高都不动，打勾前后列表不跳行。 */
    el.textContent = '✓';
    el.style.background = 'var(--color-ok)';
    el.style.color = 'var(--color-paper)';
  }

  function paintProgress() {
    var done = doneList();

    var badge = document.getElementById('done-badge');
    if (badge) { badge.hidden = done.indexOf(slug) === -1; }

    Array.prototype.forEach.call(document.querySelectorAll('.seq-n'), function (n) {
      var s = n.getAttribute('data-slug');
      /* 当前篇的圆圈本来就是实心的，不覆盖它，否则「当前」和「已练」看着一样 */
      if (s && s !== slug && done.indexOf(s) !== -1) { tick(n); }
      if (s && s === slug && done.indexOf(s) !== -1 && !document.getElementById('done-badge')) { tick(n); }
    });

    Array.prototype.forEach.call(document.querySelectorAll('.seq-row'), function (r) {
      var on = done.indexOf(r.getAttribute('data-slug')) !== -1;
      /* 首页的行跨科混排，左槽写的是科名不是序号，勾没处打，状态改挂行尾的
         .seq-mark（箭头换成「已练」）。/lianxi/ 的行没有这个槽，仍按老办法
         把序号圆圈打成勾、整行压淡一档。两种记号只出一种，别叠着用 —— 压淡
         之后那个绿色的「已练」也跟着灰掉，等于把刚加的状态又抹了。 */
      var mark = r.querySelector('.seq-mark');
      r.style.opacity = (on && !mark) ? '0.72' : '';
      if (!mark) { return; }
      if (on) {
        mark.textContent = '已练';
        mark.style.fontFamily = 'var(--font-mono)';
        mark.style.fontSize = '10.5px';
        mark.style.color = 'var(--color-ok)';
        mark.style.paddingTop = '3px';
      } else {
        mark.textContent = '→';
        mark.style.fontFamily = '';
        mark.style.fontSize = '';
        mark.style.color = '';
        mark.style.paddingTop = '';
      }
    });

    var txt = document.getElementById('lianxi-progress-text');
    var reset = document.getElementById('lianxi-reset');
    if (txt) {
      /* 网站首页只渲染 5 条，总数要从材料清单来，数 DOM 会报成「共 5 份」 */
      var all = orderList();
      var total = all ? all.length : document.querySelectorAll('.seq-row').length;
      var n = all
        ? done.filter(function (s) {
            return all.some(function (o) { return o.s === s; });
          }).length
        : done.filter(function (s) {
            return document.querySelector('.seq-row[data-slug="' + s + '"]');
          }).length;
      /* 这行跟它下面那句大字挨着，别把同一件事说两遍：大字已经在讲「接着练下一份」，
         这里就只报数。静态 HTML 里写的是「共 N 份材料」，零进度时保持原样。 */
      if (n) {
        txt.textContent = n >= total ? total + ' 份全练过了' : '已练 ' + n + ' / ' + total;
        if (reset) { reset.hidden = false; }
      } else {
        txt.textContent = '共 ' + total + ' 份材料';
        if (reset) { reset.hidden = true; }
      }
    }
  }

  /* 首页课程表每科只露前几条，其余收在「还有 N 篇」后面。收起的那截里如果已经
     有打过勾的，就把它展开：练过的痕迹被折叠藏起来，进度条说「已练 5 份」而列表
     上一个勾都看不见，读者会以为记录丢了。 */
  function openGroupsWithDone() {
    var done = doneList();
    if (!done.length) { return; }
    Array.prototype.forEach.call(document.querySelectorAll('[data-toggle]'), function (btn) {
      var box = document.getElementById(btn.getAttribute('data-toggle'));
      if (!box || !box.hidden) { return; }
      var hit = done.some(function (s) {
        return box.querySelector('.seq-row[data-slug="' + s + '"]');
      });
      if (hit) { btn.click(); }
    });
  }

  /* 首页「我的练习」那张深色卡和下面的选科目格子。只有首页有 #lianxi-next-link，
     其余页面这个函数直接返回。

     卡片和格子里的数字全部现从页面上的课程表算：列表是静态 HTML，卡片是它的
     一个视图，两处不会说不一样的话。练过哪些只存在本机（见上面的 KEY），
     不上报、不进 analytics。 */
  /* 整份材料清单。网站首页只渲染 5 条材料，控制台却要报「已练 N / 44」、
     还要挑出下一份没练的，数页面上的 .seq-row 只能数到 5，所以那边把清单
     作为 JSON 放在页面上。/lianxi/ 整张表都在，读不到清单就退回数 DOM。 */
  function orderList() {
    var el = document.getElementById('lianxi-order');
    if (!el) { return null; }
    try {
      var v = JSON.parse(el.textContent || '[]');
      return Object.prototype.toString.call(v) === '[object Array]' && v.length ? v : null;
    } catch (e) { return null; }
  }

  function paintConsole() {
    var link = document.getElementById('lianxi-next-link');
    if (!link) { return; }
    var done = doneList();
    var order = orderList();
    var rows = order
      ? order.map(function (o) {
          return {
            getAttribute: function (k) {
              return k === 'data-slug' ? o.s : '/lianxi/' + o.s;
            },
            querySelector: function () { return { textContent: o.t }; },
            group: o.g
          };
        })
      : document.querySelectorAll('.seq-row');

    /* 接着练：第一份没打过勾的。全练完了就把卡片收回到「都练过一遍了」，
       按钮仍指向第一份，想重练的人点得动。 */
    var next = null;
    for (var i = 0; i < rows.length; i++) {
      if (done.indexOf(rows[i].getAttribute('data-slug')) === -1) { next = rows[i]; break; }
    }
    var lead = document.getElementById('lianxi-next-lead');
    var title = document.getElementById('lianxi-next-title');
    if (next) {
      if (lead) { lead.textContent = done.length ? '接着练下一份' : '从第一份开始'; }
      if (title) { title.textContent = next.querySelector('.seq-t').textContent; }
      link.setAttribute('href', next.getAttribute('href'));
      link.textContent = '接着练 →';
    } else if (rows.length) {
      /* 全练完了。按钮仍指向第一份，想重练的人点得动。 */
      if (lead) { lead.textContent = '都练过一遍了'; }
      if (title) { title.textContent = '挑一份重练，或者微信上说一声要练哪个知识点'; }
      link.textContent = '再练一遍 →';
    }

    /* 每科的进度轨。科目格子的 data-sub 跟下面那一节的 id 是同一个 key，
       所以直接按 id 找到那一节，数里面的 .seq-row。 */
    Array.prototype.forEach.call(document.querySelectorAll('[data-sub]'), function (card) {
      var key = card.getAttribute('data-sub');
      var mine;
      if (order) {
        mine = order.filter(function (o) { return o.g === key; }).map(function (o) { return o.s; });
      } else {
        var sec = document.getElementById('lianxi-' + key);
        if (!sec) { return; }
        mine = Array.prototype.map.call(sec.querySelectorAll('.seq-row'), function (r) {
          return r.getAttribute('data-slug');
        });
      }
      if (!mine.length) { return; }
      var n = 0;
      mine.forEach(function (slug) {
        if (done.indexOf(slug) !== -1) { n++; }
      });
      var bar = card.querySelector('.sub-bar');
      if (bar) { bar.style.width = Math.round(n / mine.length * 100) + '%'; }
      /* 只要总共练过一份，六个格子就统一换成「n / 总数」。留一半「8 份」一半
         「3 / 15」的话，同一排里两种格式，扫不出哪科落下了。 */
      var stat = card.querySelector('.sub-stat');
      if (stat && done.length) { stat.textContent = n + ' / ' + mine.length; }
    });
  }

  function initProgress() {
    paintProgress();
    paintConsole();
    var reset = document.getElementById('lianxi-reset');
    if (reset) {
      reset.addEventListener('click', function () {
        if (!window.confirm('清空这台设备上的练习记录？记录只存在本机，清了就找不回来。')) { return; }
        try { localStorage.removeItem(KEY); } catch (e) {}
        Array.prototype.forEach.call(document.querySelectorAll('.seq-n'), function (n) {
          n.textContent = n.getAttribute('data-n') || n.textContent;
        });
        location.reload();
      });
    }
  }

  /* ── 1. 生词释义卡 ───────────────────────────────── */

  function initGloss() {
    var words = document.querySelectorAll('.w');
    if (!words.length) { return; }

    var data = document.getElementById('gloss-data');
    if (!data) { return; }
    var dict;
    try { dict = JSON.parse(data.textContent); } catch (e) { return; }

    var sheet = document.createElement('div');
    sheet.id = 'gloss';
    sheet.setAttribute('role', 'dialog');
    sheet.setAttribute('aria-label', '生词释义');
    var inner = document.createElement('div');
    inner.id = 'gloss-inner';
    sheet.appendChild(inner);
    document.body.appendChild(sheet);

    var current = null;

    function close() {
      sheet.classList.remove('on');
      if (current) { current.classList.remove('on'); current = null; }
    }

    function esc(s) {
      return String(s == null ? '' : s)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    function open(btn) {
      var d = dict[btn.getAttribute('data-w')];
      if (!d) { return; }
      if (current) { current.classList.remove('on'); }
      current = btn;
      btn.classList.add('on', 'seen');

      var h = '';
      h += '<div style="display:flex;align-items:baseline;justify-content:space-between;gap:10px;margin-bottom:8px;">';
      h += '<div style="min-width:0;"><span style="font-family:var(--font-mono);font-size:19px;font-weight:700;">' + esc(d.w) + '</span>';
      if (d.ipa) { h += '<span style="font-family:var(--font-mono);font-size:12.5px;color:var(--color-muted-3);margin-left:8px;">' + esc(d.ipa) + '</span>'; }
      h += '</div>';
      h += '<button type="button" class="pbtn" data-close style="flex-shrink:0;padding:4px 12px;">收起</button>';
      h += '</div>';
      h += '<div style="font-size:15.5px;color:var(--color-ink);margin-bottom:6px;">';
      if (d.pos) { h += '<span style="font-family:var(--font-mono);font-size:12px;color:var(--color-tutoring);margin-right:6px;">' + esc(d.pos) + '</span>'; }
      h += esc(d.cn) + '</div>';
      if (d.note) { h += '<div style="font-size:13px;color:var(--color-muted);margin-bottom:8px;">' + esc(d.note) + '</div>'; }
      if (d.eg) {
        h += '<div style="border-top:1px solid var(--color-rule);padding-top:8px;">';
        h += '<div style="font-size:13.5px;color:var(--color-ink-2);line-height:1.6;">' + esc(d.eg) + '</div>';
        if (d.egCn) { h += '<div style="font-size:12.5px;color:var(--color-muted-2);margin-top:2px;">' + esc(d.egCn) + '</div>'; }
        h += '</div>';
      }
      inner.innerHTML = h;
      sheet.classList.add('on');
      trackOnce('word_tap', slug);
    }

    Array.prototype.forEach.call(words, function (btn) {
      btn.addEventListener('click', function () {
        if (current === btn) { close(); return; }
        open(btn);
      });
    });

    inner.addEventListener('click', function (e) {
      if (e.target.closest('[data-close]')) { close(); }
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { close(); }
    });

    /* 点正文空白处关掉卡片。生词本身的 click 在上面处理，这里要放过，
       否则点一个词会先 open 再被这个 handler 立刻 close。 */
    document.addEventListener('click', function (e) {
      if (!sheet.classList.contains('on')) { return; }
      if (e.target.closest('.w') || e.target.closest('#gloss')) { return; }
      close();
    });
  }

  /* ── 2. 生词表盖住释义 ───────────────────────────── */

  function initMask() {
    var table = document.querySelector('.vocab');
    var btn = document.getElementById('mask-btn');
    if (!table || !btn) { return; }

    btn.addEventListener('click', function () {
      var on = table.classList.toggle('masked');
      btn.textContent = on ? '显示释义' : '盖住释义，自己回忆';
      btn.classList.toggle('primary', on);
      /* 还原时把临时揭开的那几行也收回去，否则下次盖住有几行是漏的 */
      if (!on) {
        Array.prototype.forEach.call(table.querySelectorAll('.peek'), function (c) {
          c.classList.remove('peek');
        });
      }
      if (on) { trackOnce('gloss_hide', slug); markDone(); }
    });

    table.addEventListener('click', function (e) {
      if (!table.classList.contains('masked')) { return; }
      var cell = e.target.closest('.vocab-cn');
      if (cell) { cell.classList.toggle('peek'); }
    });
  }

  /* ── 3. 例题解答 ─────────────────────────────────── */

  function initSolutions() {
    var blocks = document.querySelectorAll('.solution');
    Array.prototype.forEach.call(blocks, function (sol) {
      /* 收起状态在这里施加，不写死在 HTML 里 —— 关掉 JS 的读者
         看到的是完整的解答，而不是一个点不开的按钮。 */
      sol.hidden = true;
      var btn = document.querySelector('[data-sol="' + sol.id + '"]');
      if (!btn) { sol.hidden = false; return; }
      btn.hidden = false;
      btn.setAttribute('aria-expanded', 'false');
      btn.setAttribute('aria-controls', sol.id);

      btn.addEventListener('click', function () {
        var show = sol.hidden;
        sol.hidden = !show;
        btn.setAttribute('aria-expanded', show ? 'true' : 'false');
        btn.textContent = show ? '收起解答' : '我做完了，看解答';
        btn.classList.toggle('primary', !show);
        if (show) { trackOnce('answer_reveal', slug); markDone(); }
      });
    });
  }

  /* ── 3.5 例题答题：填了才判，判完才展开解答 ─────────── */

  /* 答案归一化。同一个答案读者能写出好几种样子，这里把无关的差别抹平：
     全角写成半角、去掉所有空格、根号和 π 的几种写法统一、单位和「答：」去掉。
     抹不平的写法差异（比如 12√3 和 12倍根号3）走数据里的 accept 列表。 */
  function normAnswer(s) {
    if (s == null) { return ''; }
    s = String(s).replace(/[！-～]/g, function (c) {
      return String.fromCharCode(c.charCodeAt(0) - 0xFEE0);
    });
    s = s.replace(/\s+/g, '')
      .replace(/^答[:：]?/, '')
      .replace(/[。．.]+$/, '')
      .replace(/[，、；;]/g, ',')
      .replace(/[−–—]/g, '-')
      .replace(/[×✕]/g, '*')
      .replace(/[÷]/g, '/')
      .replace(/根号|sqrt/gi, '√')
      .replace(/派|pi/gi, 'π')
      .replace(/<=/g, '≤')
      .replace(/>=/g, '≥')
      .replace(/度$/, '°')
      .toLowerCase();
    /* 「r=4」和「4」算同一个答案：等号右边才是要判的量 */
    if (s.indexOf('=') > -1 && s.split('=').length === 2) {
      var rhs = s.split('=')[1];
      if (rhs) { return rhs; }
    }
    return s;
  }

  function hitAnswer(input, accept) {
    var v = normAnswer(input);
    if (!v) { return false; }
    for (var i = 0; i < accept.length; i++) {
      if (normAnswer(accept[i]) === v) { return true; }
    }
    return false;
  }

  function initCheck() {
    Array.prototype.forEach.call(document.querySelectorAll('.pcheck'), function (box) {
      box.hidden = false;                       // 没有 JS 就不显示填空，解答本来就是摊开的
      var blanks = box.querySelectorAll('.pblank');
      var go = box.querySelector('[data-check-go]');
      var out = box.querySelector('.pcheck-out');
      var sid = box.getAttribute('data-check');
      var sol = document.getElementById(sid);
      var solBtn = document.querySelector('[data-sol="' + sid + '"]');
      if (!go || !blanks.length) { return; }

      function judge() {
        var right = 0;
        Array.prototype.forEach.call(blanks, function (b) {
          var inp = b.querySelector('.pblank-in');
          var mk = b.querySelector('.pblank-mk');
          var accept = [];
          try { accept = JSON.parse(inp.getAttribute('data-accept') || '[]'); } catch (e) {}
          var ok = hitAnswer(inp.value, accept);
          if (ok) { right++; }
          b.classList.remove('ok', 'no');
          b.classList.add(ok ? 'ok' : 'no');
          mk.textContent = ok ? '✓' : '✗';
          inp.disabled = true;
        });
        go.disabled = true;
        go.hidden = true;

        var all = blanks.length;
        var std = [];
        Array.prototype.forEach.call(blanks, function (b) {
          var inp = b.querySelector('.pblank-in');
          var lb = b.querySelector('.pblank-lb').textContent;
          var accept = [];
          try { accept = JSON.parse(inp.getAttribute('data-accept') || '[]'); } catch (e) {}
          if (!b.classList.contains('ok')) {
            std.push(lb + ' ' + (accept[0] || ''));
          }
        });
        out.hidden = false;
        out.innerHTML = right === all
          ? '<span class="ok">' + (all > 1 ? all + ' 问全对' : '答对了') + '</span>　解答已经展开，对一遍步骤，看有没有走弯路。'
          : '<span class="no">对 ' + right + ' / ' + all + '</span>　正确答案：<span class="std">' +
            std.join('；') + '</span>　解答已经展开，重点看错的那一问。';

        /* 判完直接把解答摊开，不用再点一次 */
        if (sol) {
          sol.hidden = false;
          if (solBtn) {
            solBtn.textContent = '收起解答';
            solBtn.classList.add('primary');
            solBtn.setAttribute('aria-expanded', 'true');
          }
        }
        markDone();
        trackOnce('problem_check', slug + (right === all ? ':right' : ':wrong'));
      }

      go.addEventListener('click', judge);
      Array.prototype.forEach.call(blanks, function (b) {
        b.querySelector('.pblank-in').addEventListener('keydown', function (e) {
          if (e.key === 'Enter') { e.preventDefault(); judge(); }
        });
      });
    });
  }

  /* ── 4. 段落中文对照 / 变式 ─────────────────────── */

  function initToggles() {
    Array.prototype.forEach.call(document.querySelectorAll('[data-toggle]'), function (btn) {
      var box = document.getElementById(btn.getAttribute('data-toggle'));
      if (!box) { return; }
      box.hidden = true;
      btn.hidden = false;
      btn.setAttribute('aria-expanded', 'false');
      btn.setAttribute('aria-controls', box.id);
      var shown = btn.getAttribute('data-on') || '收起';
      var hidden = btn.textContent;

      btn.addEventListener('click', function () {
        var show = box.hidden;
        box.hidden = !show;
        btn.setAttribute('aria-expanded', show ? 'true' : 'false');
        btn.textContent = show ? shown : hidden;
        if (show && btn.hasAttribute('data-ev')) { trackOnce(btn.getAttribute('data-ev'), slug); }
      });
    });
  }

  /* ── 5. 理解小题 ─────────────────────────────────── */

  function initQuiz() {
    var quiz = document.getElementById('quiz');
    if (!quiz) { return; }

    Array.prototype.forEach.call(quiz.querySelectorAll('[data-q]'), function (q) {
      var right = q.getAttribute('data-answer');
      var why = q.querySelector('.why');
      if (why) { why.hidden = true; }

      Array.prototype.forEach.call(q.querySelectorAll('[data-opt]'), function (opt) {
        opt.addEventListener('click', function () {
          var ok = opt.getAttribute('data-opt') === right;
          Array.prototype.forEach.call(q.querySelectorAll('[data-opt]'), function (o) {
            o.disabled = true;
            var isRight = o.getAttribute('data-opt') === right;
            if (isRight) {
              o.style.borderColor = 'var(--color-ok)';
              o.style.color = 'var(--color-ok)';
            } else if (o === opt) {
              o.style.borderColor = 'var(--color-brand)';
              o.style.color = 'var(--color-brand)';
            }
          });
          if (why) { why.hidden = false; }
          trackOnce('quiz_submit', slug + (ok ? ':right' : ':wrong'));
        });
      });
    });
  }

  function start() {
    initProgress();
    initGloss();
    initMask();
    initSolutions();
    initCheck();
    initToggles();
    initQuiz();
    /* 要等 initToggles 把该收的都收起来之后再看哪些该展开 */
    openGroupsWithDone();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
