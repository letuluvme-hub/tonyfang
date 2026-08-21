/* /daoyou/ 子站的交互。页面本身是静态渲染的，关掉 JS 也是一份带答案的复习资料；
   这个文件把答案收起来，加上判定、进度、翻卡和抽签。

   HTML 里 <body> 顶上那行内联脚本已经给 <html> 挂了 dy-live，样式据此切换，
   所以不会先闪一下答案再收起来。

   存储（都只在本机，不上传）：
     ft_dy_progress  {知识点: {done:{题号:1}, correct:{题号:1}}}
     ft_dy_wrong     {题号: 时间戳}
     ft_dy_spot      {景点: 1}          已背的讲解词
     ft_dy_card      {闪卡号: 1}        标了还不熟的
*/
(function () {
  'use strict';

  var K = { prog: 'ft_dy_progress', wrong: 'ft_dy_wrong', spot: 'ft_dy_spot', card: 'ft_dy_card' };

  function read(k) {
    try { return JSON.parse(localStorage.getItem(k) || '{}') || {}; } catch (e) { return {}; }
  }
  function save(k, v) {
    try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {}
  }
  function count(o) { return Object.keys(o || {}).length; }
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }

  var prog = read(K.prog), wrong = read(K.wrong), spots = read(K.spot), cards = read(K.card);

  /* ── 错题本角标 ───────────────────────────────────────── */
  var wn = count(wrong);
  if (wn) { $$('.dy-wrong-n').forEach(function (e) { e.textContent = ' ' + wn; }); }

  /* ── 答题判定 ─────────────────────────────────────────── */
  function answerOf(q) {
    try { return JSON.parse(q.getAttribute('data-answer')); } catch (e) { return null; }
  }
  function markDone(q, ok) {
    var pt = q.getAttribute('data-point'), id = q.getAttribute('data-q');
    var t = prog[pt] || (prog[pt] = { done: {}, correct: {} });
    t.done[id] = 1;
    if (ok) { t.correct[id] = 1; delete wrong[id]; }
    else { delete t.correct[id]; wrong[id] = Date.now(); }
    save(K.prog, prog); save(K.wrong, wrong);
  }

  function judge(q) {
    var ans = answerOf(q), list = Array.isArray(ans) ? ans : [ans];
    var picked = $$('.dy-opt.is-pick', q).map(function (b) { return +b.getAttribute('data-i'); });
    if (!picked.length) { return false; }
    var ok = picked.length === list.length && picked.every(function (i) { return list.indexOf(i) !== -1; });
    $$('.dy-opt', q).forEach(function (b) {
      var i = +b.getAttribute('data-i');
      b.classList.remove('is-pick');
      b.disabled = true;
      if (list.indexOf(i) !== -1) {
        b.classList.add('is-right');
        $('.dy-opt-m', b).textContent = '✓';
        $('.dy-opt-m', b).style.color = '#2E7D5B';
      } else if (picked.indexOf(i) !== -1) {
        b.classList.add('is-wrong');
        $('.dy-opt-m', b).textContent = '✕';
        $('.dy-opt-m', b).style.color = '#B5442E';
      } else {
        b.classList.add('is-dim');
      }
    });
    q.classList.add('dy-done');
    markDone(q, ok);
    paintProgress();
    return true;
  }

  $$('.dy-q').forEach(function (q) {
    var multi = q.getAttribute('data-type') === 'multi';
    $$('.dy-opt', q).forEach(function (b) {
      b.addEventListener('click', function () {
        if (q.classList.contains('dy-done')) { return; }
        if (multi) { b.classList.toggle('is-pick'); return; }
        b.classList.add('is-pick');
        judge(q);
      });
    });
    var submit = $('.dy-submit', q);
    if (submit) {
      if (!multi) { submit.style.display = 'none'; }
      submit.addEventListener('click', function () {
        if (!judge(q)) { submit.textContent = '先选一个再提交'; }
      });
    }
  });

  /* ── 进度 ─────────────────────────────────────────────── */
  function subjectStat(slug) {
    var done = 0, ok = 0;
    Object.keys(prog).forEach(function (pt) {
      var any = $('.dy-q[data-point="' + pt + '"][data-subject="' + slug + '"]');
      if (!any && !bankMatch(pt, slug)) { return; }
      done += count(prog[pt].done); ok += count(prog[pt].correct);
    });
    return { done: done, ok: ok };
  }
  function bankMatch(pt, slug) {
    var b = window.__dyBank; if (!b) { return false; }
    for (var id in b) { if (b[id].pu === pt && b[id].su === slug) { return true; } }
    return false;
  }

  function paintProgress() {
    var box = $('.dy-subject-prog');
    if (box) {
      var slug = box.getAttribute('data-subject'), total = +box.getAttribute('data-total');
      var st = subjectStat(slug);
      if (st.done) {
        box.style.display = '';
        box.innerHTML = '<div style="display:flex;justify-content:space-between;align-items:baseline;' +
          'margin-bottom:9px;gap:10px;"><span style="font-size:13px;color:#6E6A62;">本科进度</span>' +
          '<span style="font-family:ui-monospace,Menlo,monospace;font-size:12px;color:#26251F;' +
          'font-weight:700;">' + st.done + ' / ' + total + ' 题</span></div>' +
          '<div style="height:5px;background:#ECE8DF;border-radius:99px;overflow:hidden;">' +
          '<span style="display:block;height:100%;width:' + Math.round(st.done / total * 100) +
          '%;background:' + (st.done >= total ? '#2E7D5B' : '#2B6D7C') + ';"></span></div>' +
          '<div style="font-size:12px;color:#A9A296;line-height:1.7;margin-top:9px;">做对 ' +
          st.ok + ' 道。' + (st.done - st.ok ? '错的都收在错题本里了。' : '') + '</div>';
      }
    }

    var totalDone = 0, totalOk = 0;
    Object.keys(prog).forEach(function (pt) {
      totalDone += count(prog[pt].done); totalOk += count(prog[pt].correct);
    });
    var ov = $('.dy-overall');
    if (ov && totalDone) {
      ov.style.display = '';
      ov.innerHTML = '你已经做了 <b style="color:#26251F;">' + totalDone + '</b> 道，通过 <b style="color:#26251F;">' +
        totalOk + '</b> 道' + (count(wrong) ? '，错题本里还有 <b style="color:#26251F;">' +
        count(wrong) + '</b> 道等着重做。' : '。');
    }

    $$('.dy-mod').forEach(function (card) {
      var slug = card.getAttribute('data-subject'), total = +card.getAttribute('data-total');
      var bar = $('.dy-mod-bar', card), num = $('.dy-mod-n', card);
      if (slug === 'english') {
        var n = count(spots);
        if (n) { num.textContent = n + '/' + total + ' 篇'; bar.style.width = Math.round(n / total * 100) + '%'; }
        if (n >= total) { bar.style.background = '#2E7D5B'; }
        return;
      }
      var st = subjectStat(slug);
      if (st.done) { num.textContent = st.done + '/' + total + ' 题'; bar.style.width = Math.round(st.done / total * 100) + '%'; }
      if (st.done >= total) { bar.style.background = '#2E7D5B'; }
    });
  }
  paintProgress();

  /* 首页「继续上次」指向最近做过题的那一科 */
  var resume = $('.dy-resume');
  if (resume && window.__dyBank) {
    var last = null;
    Object.keys(prog).forEach(function (pt) {
      for (var id in window.__dyBank) {
        if (window.__dyBank[id].pu === pt) { last = window.__dyBank[id]; break; }
      }
    });
    if (last) {
      resume.setAttribute('href', '/daoyou/' + last.su + '/#' + last.pu);
      resume.style.display = '';
      resume.textContent = '继续 ' + last.p;
    }
  }

  /* ── 首页两个视图切换 ─────────────────────────────────── */
  var tabs = $$('.dy-tab');
  if (tabs.length) {
    var ON = 'flex:1;font-size:13.5px;line-height:1;padding:10px 0;border-radius:8px;cursor:pointer;border:1px solid #BCD2D8;background:#E5EFF1;color:#2B6D7C;font-weight:700;';
    var OFF = 'flex:1;font-size:13.5px;line-height:1;padding:10px 0;border-radius:8px;cursor:pointer;border:1px solid #ECE8DF;background:#FFFFFF;color:#6E6A62;';
    var pick = function (name) {
      tabs.forEach(function (t) { t.style.cssText = t.getAttribute('data-tab') === name ? ON : OFF; });
      $$('.dy-panel').forEach(function (p) { p.style.display = p.getAttribute('data-tab') === name ? '' : 'none'; });
    };
    tabs.forEach(function (t) {
      t.addEventListener('click', function () { pick(t.getAttribute('data-tab')); });
    });
    pick('subjects');
  }

  /* ── 讲解词：中英对照三档 + 词条折叠 + 标记已背 ─────────── */
  var modeBox = $('.dy-mode');
  if (modeBox) {
    var MODES = ['中英对照', '只看英文', '只看中文'];
    var ONM = 'flex:1;font-size:13px;line-height:1;padding:10px 0;border-radius:8px;cursor:pointer;border:1px solid #BCD2D8;background:#E5EFF1;color:#2B6D7C;font-weight:700;';
    var OFFM = 'flex:1;font-size:13px;line-height:1;padding:10px 0;border-radius:8px;cursor:pointer;border:1px solid #ECE8DF;background:#FFFFFF;color:#6E6A62;';
    var setMode = function (m) {
      $$('button', modeBox).forEach(function (b) { b.style.cssText = b.textContent === m ? ONM : OFFM; });
      $$('.dy-en').forEach(function (e) { e.style.display = m === '只看中文' ? 'none' : ''; });
      $$('.dy-cn').forEach(function (e) { e.style.display = m === '只看英文' ? 'none' : ''; });
      try { localStorage.setItem('ft_dy_mode', m); } catch (e) {}
    };
    MODES.forEach(function (m) {
      var b = document.createElement('button');
      b.type = 'button'; b.textContent = m;
      b.addEventListener('click', function () { setMode(m); });
      modeBox.appendChild(b);
    });
    var saved = '中英对照';
    try { saved = localStorage.getItem('ft_dy_mode') || saved; } catch (e) {}
    setMode(MODES.indexOf(saved) === -1 ? '中英对照' : saved);
  }

  $$('.dy-word').forEach(function (w, i) {
    var body = $('.dy-foldable', w);
    if (i === 0) { body.classList.add('is-open'); }
    $('.dy-word-h', w).addEventListener('click', function () { body.classList.toggle('is-open'); });
  });

  var spotBtn = $('.dy-spot-done');
  if (spotBtn) {
    var slug = spotBtn.getAttribute('data-spot');
    var paintSpot = function () {
      var on = !!spots[slug];
      spotBtn.textContent = on ? '已标记背过，点一下取消' : '标记这篇已背';
      spotBtn.style.background = on ? '#EDF5F0' : '#E5EFF1';
      spotBtn.style.borderColor = on ? '#9CC7B0' : '#BCD2D8';
      spotBtn.style.color = on ? '#2E7D5B' : '#2B6D7C';
    };
    spotBtn.addEventListener('click', function () {
      if (spots[slug]) { delete spots[slug]; } else { spots[slug] = 1; }
      save(K.spot, spots); paintSpot();
    });
    paintSpot();
  }

  /* ── 英语总览：景点状态、筛选、抽签 ───────────────────── */
  var spotList = $('.dy-spot-list');
  if (spotList) {
    var paintSpots = function (filter) {
      $$('.dy-spot', spotList).forEach(function (a) {
        var s = a.getAttribute('data-spot'), on = !!spots[s];
        var state = on ? '已背' : '没动';
        var tag = $('.dy-spot-state', a), mark = $('.dy-spot-mark', a);
        tag.textContent = state;
        tag.style.background = on ? '#EDF5F0' : '#F3F1EA';
        tag.style.color = on ? '#2E7D5B' : '#A9A296';
        mark.style.background = on ? '#2E7D5B' : '#E0DCD1';
        a.style.display = (!filter || filter === '全部' || filter === state) ? '' : 'none';
      });
    };
    var fbox = $('.dy-spot-filter');
    if (fbox) {
      var cur = '全部';
      var ONF = 'font-size:12.5px;line-height:1;padding:7px 12px;border-radius:999px;cursor:pointer;border:1px solid #BCD2D8;background:#E5EFF1;color:#2B6D7C;font-weight:700;';
      var OFFF = 'font-size:12.5px;line-height:1;padding:7px 12px;border-radius:999px;cursor:pointer;border:1px solid #E6E2D8;background:#FFFFFF;color:#6E6A62;';
      ['全部', '已背', '没动'].forEach(function (label) {
        var b = document.createElement('button');
        b.type = 'button'; b.textContent = label;
        b.addEventListener('click', function () {
          cur = label;
          $$('button', fbox).forEach(function (x) { x.style.cssText = x.textContent === cur ? ONF : OFFF; });
          paintSpots(cur);
        });
        fbox.appendChild(b);
      });
      $$('button', fbox).forEach(function (x) { x.style.cssText = x.textContent === '全部' ? ONF : OFFF; });
    }
    paintSpots('全部');
  }

  var drawBtn = $('.dy-draw');
  if (drawBtn && window.__dyMeta) {
    var pool = window.__dyMeta.spots || [], lastDraw = null;
    drawBtn.addEventListener('click', function () {
      var pick = pool.filter(function (s) { return !lastDraw || s.slug !== lastDraw.slug; });
      if (!pick.length) { return; }
      var s = pick[Math.floor(Math.random() * pick.length)];
      lastDraw = s;
      var out = $('.dy-draw-out');
      out.style.display = '';
      out.innerHTML = '<div style="font-size:19px;font-weight:700;line-height:1.4;">' + s.en + '</div>' +
        '<div style="font-family:\'Noto Serif SC\',serif;font-size:15px;color:#6E6A62;margin-top:2px;">' + s.cn + '</div>' +
        '<a href="/daoyou/english/' + s.slug + '/" style="display:inline-block;font-size:12.5px;color:#2B6D7C;' +
        'margin-top:10px;border-bottom:1px solid #BCD2D8;">讲不下去就翻讲解词 →</a>';
      drawBtn.textContent = '再抽一个';
    });
  }

  /* ── 闪卡：分类筛选、翻面、标记、随机抽 ───────────────── */
  var cardList = $('.dy-card-list');
  if (cardList) {
    var all = $$('.dy-card', cardList);
    all.forEach(function (c) {
      var id = c.getAttribute('data-card');
      var body = $('.dy-foldable', c), flip = $('.dy-card-flip', c);
      var hint = $('.dy-card-hint', c), mark = $('.dy-card-mark', c);
      flip.addEventListener('click', function () {
        var open = body.classList.toggle('is-open');
        flip.textContent = open ? '收起答案' : '答完了，看参考';
        hint.style.display = open ? 'none' : '';
      });
      var paintMark = function () {
        var on = !!cards[id];
        mark.textContent = on ? '已标还不熟' : '还不熟';
        mark.style.background = on ? '#F7EDEA' : '#FFFFFF';
        mark.style.borderColor = on ? '#E0B4A9' : '#ECE8DF';
        mark.style.color = on ? '#B5442E' : '#6E6A62';
        mark.style.fontWeight = on ? '700' : '400';
      };
      mark.addEventListener('click', function () {
        if (cards[id]) { delete cards[id]; } else { cards[id] = 1; }
        save(K.card, cards); paintMark();
      });
      paintMark();
    });

    var cbox = $('.dy-card-filter');
    if (cbox) {
      var cats = ['全部'];
      all.forEach(function (c) {
        var t = c.getAttribute('data-cat');
        if (cats.indexOf(t) === -1) { cats.push(t); }
      });
      cats.push('还不熟');
      var ONC = 'font-size:12.5px;line-height:1;padding:7px 12px;border-radius:999px;cursor:pointer;border:1px solid #BCD2D8;background:#E5EFF1;color:#2B6D7C;font-weight:700;';
      var OFFC = 'font-size:12.5px;line-height:1;padding:7px 12px;border-radius:999px;cursor:pointer;border:1px solid #E6E2D8;background:#FFFFFF;color:#6E6A62;';
      var applyCat = function (cat) {
        $$('button', cbox).forEach(function (x) { x.style.cssText = x.textContent === cat ? ONC : OFFC; });
        all.forEach(function (c) {
          var keep = cat === '全部' ? true
            : cat === '还不熟' ? !!cards[c.getAttribute('data-card')]
            : c.getAttribute('data-cat') === cat;
          c.style.display = keep ? '' : 'none';
        });
      };
      cats.forEach(function (cat) {
        var b = document.createElement('button');
        b.type = 'button'; b.textContent = cat;
        b.addEventListener('click', function () { applyCat(cat); });
        cbox.appendChild(b);
      });
      applyCat('全部');
    }

    var cdraw = $('.dy-card-draw');
    if (cdraw) {
      cdraw.addEventListener('click', function () {
        var vis = all.filter(function (c) { return c.style.display !== 'none'; });
        if (!vis.length) { return; }
        var c = vis[Math.floor(Math.random() * vis.length)];
        var body = $('.dy-foldable', c);
        if (body.classList.contains('is-open')) {
          body.classList.remove('is-open');
          $('.dy-card-flip', c).textContent = '答完了，看参考';
          $('.dy-card-hint', c).style.display = '';
        }
        c.scrollIntoView({ behavior: 'smooth', block: 'center' });
        c.style.transition = 'box-shadow 400ms cubic-bezier(0.16,1,0.3,1)';
        c.style.boxShadow = '0 0 0 3px #BCD2D8';
        setTimeout(function () { c.style.boxShadow = 'none'; }, 1400);
      });
    }
  }

  /* ── 错题本 ───────────────────────────────────────────── */
  var cuoti = $('.dy-cuoti');
  if (cuoti) {
    var bank = window.__dyBank || {};
    var ids = Object.keys(wrong).filter(function (id) { return bank[id]; });
    ids.sort(function (a, b) { return wrong[b] - wrong[a]; });

    if (!ids.length) {
      cuoti.innerHTML = '<div style="background:#FFFFFF;border:1px solid #ECE8DF;border-radius:12px;' +
        'padding:18px 16px;font-size:14px;color:#6E6A62;line-height:1.9;">错题本是空的。' +
        '<br>做错的题会自动收到这里，重做对了再自动移走。</div>';
      return;
    }

    var KEYS = 'ABCDEFGH';
    var groups = {};
    ids.forEach(function (id) {
      (groups[bank[id].s] || (groups[bank[id].s] = [])).push(id);
    });

    var html = '<div style="font-size:13px;color:#6E6A62;line-height:1.8;margin-bottom:4px;">还剩 <b style="color:#B5442E;">' +
      ids.length + '</b> 道。重做对了就自动移出去。</div>';

    Object.keys(groups).forEach(function (sub) {
      html += '<h2 style="font-family:\'Noto Serif SC\',serif;font-size:17px;font-weight:900;margin:16px 0 8px;">' +
        sub + ' <span style="font-family:ui-monospace,Menlo,monospace;font-size:11px;color:#B0A99B;font-weight:400;">' +
        groups[sub].length + ' 道</span></h2>';
      groups[sub].forEach(function (id) {
        var q = bank[id], ans = Array.isArray(q.a) ? q.a : [q.a];
        var opts = q.o.map(function (o, i) {
          return '<button type="button" class="dy-opt" data-i="' + i + '">' +
            '<span class="dy-opt-k">' + KEYS[i] + '</span><span class="dy-opt-t">' + o +
            '</span><span class="dy-opt-m" style="flex-shrink:0;font-size:14px;font-weight:700;margin-top:1px;"></span></button>';
        }).join('');
        html += '<div class="dy-q" data-q="' + id + '" data-type="' + q.t + '" data-answer="' +
          JSON.stringify(q.a).replace(/"/g, '&quot;') + '" data-subject="' + q.su + '" data-point="' + q.pu +
          '" style="background:#FFFFFF;border:1px solid #ECE8DF;border-radius:12px;padding:15px 16px;margin-bottom:10px;">' +
          '<div style="font-family:ui-monospace,Menlo,monospace;font-size:10.5px;color:#A9A296;margin-bottom:10px;">' +
          q.p + '</div>' +
          '<div style="font-size:15.5px;line-height:1.7;font-weight:700;margin-bottom:12px;">' + q.q + '</div>' +
          '<div class="dy-opts">' + opts + '</div>' +
          '<button type="button" class="dy-submit">提交答案</button>' +
          '<div class="dy-why" style="border-top:1px solid #F3F1EA;margin-top:10px;padding-top:11px;">' +
          '<div style="font-family:ui-monospace,Menlo,monospace;font-size:11.5px;color:#2E7D5B;font-weight:700;margin-bottom:6px;">答案 ' +
          ans.map(function (i) { return KEYS[i]; }).join('、') + '</div>' +
          '<div style="font-size:13.5px;color:#3F3D36;line-height:1.85;">' + q.w + '</div></div></div>';
      });
    });
    cuoti.innerHTML = html;

    $$('.dy-q', cuoti).forEach(function (q) {
      var multi = q.getAttribute('data-type') === 'multi';
      $$('.dy-opt', q).forEach(function (b) {
        b.addEventListener('click', function () {
          if (q.classList.contains('dy-done')) { return; }
          if (multi) { b.classList.toggle('is-pick'); return; }
          b.classList.add('is-pick');
          judge(q);
        });
      });
      var submit = $('.dy-submit', q);
      if (!multi) { submit.style.display = 'none'; }
      submit.addEventListener('click', function () {
        if (!judge(q)) { submit.textContent = '先选一个再提交'; }
      });
    });
  }
})();
