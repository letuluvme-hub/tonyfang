/* 练习页交互（/lianxi/ 下的页面）。原生 JS，无依赖，defer 引入。
 *
 * 四件事：
 *   1. 点正文里的生词，底部抬起释义卡
 *   2. 生词表「盖住释义」自测，盖住状态下点单行可临时揭开
 *   3. 例题的解答默认收起，点了才展开
 *   4. 英语文章的段落中文对照按需展开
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
      if (on) { trackOnce('gloss_hide', slug); }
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
        if (show) { trackOnce('answer_reveal', slug); }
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
    initGloss();
    initMask();
    initSolutions();
    initToggles();
    initQuiz();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
