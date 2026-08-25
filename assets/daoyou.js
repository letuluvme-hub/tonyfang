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
  function esc(t) {
    return String(t).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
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

    /* 科目目录页上每一节的卡片 */
    $$('.dy-pt').forEach(function (card) {
      var pt = card.getAttribute('data-point'), total = +card.getAttribute('data-total');
      if (!total || !prog[pt]) { return; }
      var done = count(prog[pt].done), ok = count(prog[pt].correct);
      if (!done) { return; }
      var bar = $('.dy-pt-bar', card), meta = $('.dy-pt-meta', card);
      if (bar) {
        bar.style.width = Math.round(done / total * 100) + '%';
        if (done >= total && ok >= total) { bar.style.background = '#2E7D5B'; }
      }
      if (meta) { meta.textContent = done + '/' + total + ' 题 · 对 ' + ok; }
    });

    /* 知识点页顶上的本节进度 */
    var pp = $('.dy-point-prog');
    if (pp) {
      var ppt = pp.getAttribute('data-point'), ptotal = +pp.getAttribute('data-total');
      var pdone = prog[ppt] ? count(prog[ppt].done) : 0;
      var pok = prog[ppt] ? count(prog[ppt].correct) : 0;
      if (pdone) {
        pp.style.display = '';
        pp.innerHTML = '<div style="display:flex;justify-content:space-between;align-items:baseline;' +
          'margin-bottom:9px;gap:10px;"><span style="font-size:13px;color:#6E6A62;">本节进度</span>' +
          '<span style="font-family:ui-monospace,Menlo,monospace;font-size:12px;color:#26251F;' +
          'font-weight:700;">' + pdone + ' / ' + ptotal + ' 题</span></div>' +
          '<div style="height:5px;background:#ECE8DF;border-radius:99px;overflow:hidden;">' +
          '<span style="display:block;height:100%;width:' + Math.round(pdone / ptotal * 100) +
          '%;background:' + (pdone >= ptotal ? '#2E7D5B' : '#2B6D7C') + ';"></span></div>' +
          '<div style="font-size:12px;color:#A9A296;line-height:1.7;margin-top:9px;">做对 ' +
          pok + ' 道。' + (pdone - pok ? '错的都收在错题本里了。' : '') + '</div>';
      }
    }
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
      resume.setAttribute('href', '/daoyou/' + last.su + '/' + last.pu + '/');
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
    /* 景区分组后页面上有好几个 .dy-spot-list，状态和筛选要按整页的 .dy-spot 来做 */
    var paintSpots = function (filter) {
      $$('.dy-spot').forEach(function (a) {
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
      out.innerHTML = (s.area ? '<div style="font-family:ui-monospace,Menlo,monospace;font-size:10.5px;color:#2B6D7C;background:#E5EFF1;border-radius:4px;padding:2px 8px;display:inline-block;margin-bottom:7px;">' + esc(s.area) + '</div>' : '') +
        '<div style="font-size:19px;font-weight:700;line-height:1.4;">' + esc(s.en) + '</div>' +
        '<div style="font-size:15px;color:#6E6A62;margin-top:2px;">' + esc(s.cn) + '</div>' +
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
        esc(sub) + ' <span style="font-family:ui-monospace,Menlo,monospace;font-size:11px;color:#B0A99B;font-weight:400;">' +
        groups[sub].length + ' 道</span></h2>';
      groups[sub].forEach(function (id) {
        var q = bank[id], ans = Array.isArray(q.a) ? q.a : [q.a];
        var opts = q.o.map(function (o, i) {
          return '<button type="button" class="dy-opt" data-i="' + i + '">' +
            '<span class="dy-opt-k">' + KEYS[i] + '</span><span class="dy-opt-t">' + esc(o) +
            '</span><span class="dy-opt-m" style="flex-shrink:0;font-size:14px;font-weight:700;margin-top:1px;"></span></button>';
        }).join('');
        html += '<div class="dy-q" data-q="' + id + '" data-type="' + q.t + '" data-answer="' +
          JSON.stringify(q.a).replace(/"/g, '&quot;') + '" data-subject="' + q.su + '" data-point="' + q.pu +
          '" style="background:#FFFFFF;border:1px solid #ECE8DF;border-radius:12px;padding:15px 16px;margin-bottom:10px;">' +
          '<div style="font-family:ui-monospace,Menlo,monospace;font-size:10.5px;color:#A9A296;margin-bottom:10px;">' +
          esc(q.p) + '</div>' +
          '<div style="font-size:15.5px;line-height:1.7;font-weight:700;margin-bottom:12px;">' + esc(q.q) + '</div>' +
          '<div class="dy-opts">' + opts + '</div>' +
          '<button type="button" class="dy-submit">提交答案</button>' +
          '<div class="dy-why" style="border-top:1px solid #F3F1EA;margin-top:10px;padding-top:11px;">' +
          '<div style="font-family:ui-monospace,Menlo,monospace;font-size:11.5px;color:#2E7D5B;font-weight:700;margin-bottom:6px;">答案 ' +
          ans.map(function (i) { return KEYS[i]; }).join('、') + '</div>' +
          '<div style="font-size:13.5px;color:#3F3D36;line-height:1.85;">' + esc(q.w) + '</div></div></div>';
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

  /* ── 模拟卷 ───────────────────────────────────────────
     按 2026 年笔试大纲组卷。笔试是两张卷：卷一考科目一加科目二，卷二考
     科目三加科目四，两科各占 50%。每张卷 165 题 90 分钟 100 分，判断 40
     题各 0.5 分，单选 90 题各 0.5 分，多选 35 题各 1 分。
     答到一半刷新不丢，在途卷子存 ft_dy_mock，成绩存 ft_dy_mock_last。 */
  var mockBox = $('.dy-mock');
  if (mockBox && window.__dyBank) {
    var BANK = window.__dyBank;
    var MK = 'ft_dy_mock', MKL = 'ft_dy_mock_last';
    var KEYS2 = 'ABCDEFGH';
    var W = { judge: 0.5, single: 0.5, multi: 1 };
    var TYPE_CN = { judge: '判断', single: '单选', multi: '多选' };
    var PAPERS = {
      A: { name: '卷一', subs: ['zhengce', 'yewu'], label: '政策与法律法规 + 导游业务' },
      B: { name: '卷二', subs: ['jichu', 'shanghai'], label: '全国导游基础知识 + 地方导游基础知识' }
    };
    /* 真实卷面的题型配比，短卷按同一比例缩 */
    var FULL = { judge: 40, single: 90, multi: 35 };
    var LENGTHS = [
      { k: 'full', label: '整卷 165 题', q: FULL },
      { k: 'half', label: '半卷 83 题', q: { judge: 20, single: 45, multi: 18 } },
      { k: 'quick', label: '快测 33 题', q: { judge: 8, single: 18, multi: 7 } }
    ];
    var tick = null;

    function shuffle(a) {
      for (var i = a.length - 1; i > 0; i--) {
        var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t;
      }
      return a;
    }
    function pool(paper, type) {
      var subs = PAPERS[paper].subs, out = [];
      Object.keys(BANK).forEach(function (id) {
        if (BANK[id].t === type && subs.indexOf(BANK[id].su) !== -1) { out.push(id); }
      });
      return out;
    }
    /* 每种题型各取一半来自本卷的两科，取不满就从另一科补 */
    function drawPaper(paper, quota) {
      var subs = PAPERS[paper].subs, picked = [];
      Object.keys(quota).forEach(function (type) {
        var want = quota[type], got = [];
        var per = Math.floor(want / subs.length);
        subs.forEach(function (su) {
          var p2 = shuffle(pool(paper, type).filter(function (id) { return BANK[id].su === su; }));
          got = got.concat(p2.slice(0, per));
        });
        if (got.length < want) {
          var rest = shuffle(pool(paper, type).filter(function (id) { return got.indexOf(id) === -1; }));
          got = got.concat(rest.slice(0, want - got.length));
        }
        picked = picked.concat(got.slice(0, want));
      });
      return shuffle(picked);
    }
    function maxScore(ids) {
      return ids.reduce(function (s2, id) { return s2 + W[BANK[id].t]; }, 0);
    }
    function fmt(ms) {
      var s2 = Math.floor(ms / 1000), m = Math.floor(s2 / 60);
      return (m < 10 ? '0' : '') + m + ':' + ((s2 % 60) < 10 ? '0' : '') + (s2 % 60);
    }
    function isRight(id, picked) {
      if (picked === undefined || picked === null) { return false; }
      var a = BANK[id].a, list = Array.isArray(a) ? a : [a];
      var p2 = Array.isArray(picked) ? picked : [picked];
      return p2.length === list.length && p2.every(function (i) { return list.indexOf(i) !== -1; });
    }
    function round1(n) { return Math.round(n * 10) / 10; }

    var BTN_MAIN = 'display:block;width:100%;text-align:center;padding:14px;border:0;border-radius:10px;background:#B5442E;color:#FAF9F6;font-size:15px;font-weight:700;letter-spacing:1px;cursor:pointer;';
    var BTN_SUB = 'flex:1;text-align:center;padding:12px;border-radius:10px;border:1px solid #ECE8DF;background:#FFFFFF;font-size:13.5px;color:#6E6A62;cursor:pointer;';
    var CARD = 'background:#FFFFFF;border:1px solid #ECE8DF;border-radius:12px;padding:15px 16px;';
    var ONP = 'flex:1;padding:12px 10px;border-radius:10px;cursor:pointer;border:1px solid #BCD2D8;background:#E5EFF1;color:#2B6D7C;font-weight:700;font-size:13.5px;';
    var OFFP = 'flex:1;padding:12px 10px;border-radius:10px;cursor:pointer;border:1px solid #ECE8DF;background:#FFFFFF;color:#6E6A62;font-size:13.5px;';

    var setupPaper = 'A';

    function renderSetup() {
      if (tick) { clearInterval(tick); tick = null; }
      var run = read(MK), last = read(MKL), h = '';

      if (run.ids && run.ids.length) {
        h += '<div style="' + CARD + 'margin-bottom:12px;border-color:#BCD2D8;background:#E5EFF1;">' +
          '<div style="font-size:14px;color:#2B6D7C;font-weight:700;margin-bottom:6px;">有一张没做完的卷子</div>' +
          '<div style="font-size:13px;color:#5C7A81;line-height:1.8;margin-bottom:12px;">' +
          (PAPERS[run.paper] ? PAPERS[run.paper].name + '，' : '') + run.ids.length + ' 题，已答 ' +
          count(run.ans) + ' 题。</div>' +
          '<button type="button" class="mk-resume" style="' + BTN_MAIN + '">接着做</button>' +
          '<button type="button" class="mk-drop" style="' + BTN_SUB + 'margin-top:8px;width:100%;">扔掉重来</button></div>';
      }
      if (last.total) {
        var pass = last.score >= last.line;
        h += '<div style="' + CARD + 'margin-bottom:12px;">' +
          '<div style="font-size:12px;color:#8B8578;margin-bottom:6px;">上一次 ' + esc(last.paperName || '') + '</div>' +
          '<div style="display:flex;align-items:baseline;gap:8px;">' +
          '<span style="font-family:ui-monospace,Menlo,monospace;font-size:26px;font-weight:700;color:' +
          (pass ? '#2E7D5B' : '#B5442E') + ';">' + last.score + '</span>' +
          '<span style="font-size:13px;color:#8B8578;">/ ' + last.full + '　用时 ' + fmt(last.ms) + '</span></div></div>';
      }

      h += '<div style="' + CARD + '">' +
        '<div style="font-size:12px;color:#8B8578;margin-bottom:9px;">先选考哪张卷</div>' +
        '<div class="mk-papers" style="display:flex;gap:8px;margin-bottom:14px;">' +
        Object.keys(PAPERS).map(function (k) {
          return '<button type="button" class="mk-paper" data-p="' + k + '" style="' +
            (k === setupPaper ? ONP : OFFP) + '">' + PAPERS[k].name +
            '<span style="display:block;font-size:11px;font-weight:400;margin-top:3px;line-height:1.4;">' +
            esc(PAPERS[k].label) + '</span></button>';
        }).join('') + '</div>' +
        '<div style="font-size:12px;color:#8B8578;margin-bottom:9px;">再选卷长</div>' +
        '<div style="display:flex;gap:8px;margin-bottom:12px;">' +
        LENGTHS.map(function (l) {
          return '<button type="button" class="mk-start" data-k="' + l.k + '" style="' + BTN_SUB + '">' +
            esc(l.label) + '</button>';
        }).join('') + '</div>' +
        '<div style="font-size:12px;color:#A9A296;line-height:1.75;">整卷跟真题一样是 165 题：判断 40 题各 0.5 分，单选 90 题各 0.5 分，多选 35 题各 1 分，满分 100，60 分及格。短卷按同一比例缩，及格线还是 60%。</div></div>';

      mockBox.innerHTML = h;
      $$('.mk-paper', mockBox).forEach(function (b) {
        b.addEventListener('click', function () { setupPaper = b.getAttribute('data-p'); renderSetup(); });
      });
      $$('.mk-start', mockBox).forEach(function (b) {
        b.addEventListener('click', function () { start(setupPaper, b.getAttribute('data-k')); });
      });
      var r = $('.mk-resume', mockBox);
      if (r) { r.addEventListener('click', function () { renderRun(read(MK).at || 0); }); }
      var dp = $('.mk-drop', mockBox);
      if (dp) { dp.addEventListener('click', function () { save(MK, {}); renderSetup(); }); }
    }

    function start(paper, kind) {
      var len = LENGTHS.filter(function (l) { return l.k === kind; })[0] || LENGTHS[0];
      var ids = drawPaper(paper, len.q);
      save(MK, { paper: paper, ids: ids, ans: {}, start: Date.now(), at: 0 });
      renderRun(0);
    }

    function renderRun(at) {
      var run = read(MK);
      if (!run.ids || !run.ids.length) { renderSetup(); return; }
      at = Math.max(0, Math.min(at, run.ids.length - 1));
      run.at = at; save(MK, run);

      var id = run.ids[at], q = BANK[id];
      var multi = q.t === 'multi';
      var picked = run.ans[id];
      var pickedArr = picked === undefined ? [] : (Array.isArray(picked) ? picked : [picked]);

      var opts = q.o.map(function (o, i) {
        var on = pickedArr.indexOf(i) !== -1;
        return '<button type="button" class="dy-opt mk-opt' + (on ? ' is-pick' : '') +
          '" data-i="' + i + '"><span class="dy-opt-k">' + KEYS2[i] +
          '</span><span class="dy-opt-t">' + esc(o) + '</span></button>';
      }).join('');

      mockBox.innerHTML =
        '<div style="position:sticky;top:54px;z-index:9;background:#FAF9F6;padding:8px 0 10px;margin-bottom:4px;">' +
          '<div style="display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:8px;">' +
            '<span style="font-family:ui-monospace,Menlo,monospace;font-size:13px;font-weight:700;">' +
            (at + 1) + ' / ' + run.ids.length + '</span>' +
            '<span class="mk-clock" style="font-family:ui-monospace,Menlo,monospace;font-size:13px;color:#6E6A62;"></span>' +
            '<span style="display:flex;gap:6px;">' +
            '<button type="button" class="mk-sheet" style="font-size:12.5px;line-height:1;padding:7px 11px;border-radius:999px;border:1px solid #E6E2D8;background:#FFFFFF;color:#6E6A62;cursor:pointer;">答题卡</button>' +
            '<button type="button" class="mk-hand" style="font-size:12.5px;line-height:1;padding:7px 11px;border-radius:999px;border:0;background:#2B6D7C;color:#FAF9F6;font-weight:700;cursor:pointer;">交卷</button>' +
            '</span></div>' +
          '<div style="height:4px;background:#ECE8DF;border-radius:99px;overflow:hidden;"><span style="display:block;height:100%;background:#2B6D7C;width:' +
          Math.round(count(run.ans) / run.ids.length * 100) + '%;"></span></div>' +
        '</div>' +
        '<div class="mk-sheet-panel" style="display:none;' + CARD + 'margin-bottom:12px;"></div>' +
        '<div style="' + CARD + '">' +
          '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px;">' +
            '<span style="font-family:ui-monospace,Menlo,monospace;font-size:10.5px;color:#8B8578;background:#F3F1EA;border-radius:4px;padding:2px 8px;">' + esc(q.s) + '</span>' +
            '<span style="font-family:ui-monospace,Menlo,monospace;font-size:10.5px;color:#2B6D7C;background:#E5EFF1;border-radius:4px;padding:2px 8px;">' +
            TYPE_CN[q.t] + ' ' + W[q.t] + ' 分</span>' +
          '</div>' +
          '<div style="font-size:16px;line-height:1.7;font-weight:700;margin-bottom:14px;">' + esc(q.q) + '</div>' +
          '<div class="mk-opts">' + opts + '</div>' +
          (multi ? '<div style="font-size:12px;color:#A9A296;margin-top:2px;">多选题，选完直接翻下一题，全对才给分。</div>' : '') +
        '</div>' +
        '<div style="display:flex;gap:10px;margin-top:12px;">' +
          '<button type="button" class="mk-prev" style="' + BTN_SUB + '">← 上一题</button>' +
          '<button type="button" class="mk-next" style="' + BTN_SUB + '">下一题 →</button>' +
        '</div>';

      $$('.mk-opt', mockBox).forEach(function (b) {
        b.addEventListener('click', function () {
          var r2 = read(MK), i = +b.getAttribute('data-i');
          if (multi) {
            var cur = r2.ans[id] === undefined ? [] : [].concat(r2.ans[id]);
            var k = cur.indexOf(i);
            if (k === -1) { cur.push(i); } else { cur.splice(k, 1); }
            cur.sort(function (x, y) { return x - y; });
            if (cur.length) { r2.ans[id] = cur; } else { delete r2.ans[id]; }
            save(MK, r2);
            b.classList.toggle('is-pick');
            return;
          }
          r2.ans[id] = i; save(MK, r2);
          renderRun(at + 1 < r2.ids.length ? at + 1 : at);
        });
      });
      $('.mk-prev', mockBox).addEventListener('click', function () { renderRun(at - 1); });
      $('.mk-next', mockBox).addEventListener('click', function () { renderRun(at + 1); });
      $('.mk-hand', mockBox).addEventListener('click', function () { confirmHand(); });
      $('.mk-sheet', mockBox).addEventListener('click', function () { toggleSheet(at); });

      var clock = $('.mk-clock', mockBox);
      var paint = function () { clock.textContent = '用时 ' + fmt(Date.now() - run.start); };
      paint();
      if (tick) { clearInterval(tick); }
      tick = setInterval(paint, 1000);
    }

    function toggleSheet(at) {
      var panel = $('.mk-sheet-panel', mockBox);
      if (panel.style.display !== 'none') { panel.style.display = 'none'; return; }
      var run = read(MK);
      var cells = run.ids.map(function (id, i) {
        var done = run.ans[id] !== undefined;
        return '<button type="button" class="mk-jump" data-i="' + i + '" style="aspect-ratio:1;font-family:ui-monospace,Menlo,monospace;font-size:11px;border-radius:6px;cursor:pointer;border:1px solid ' +
          (i === at ? '#2B6D7C' : done ? '#BCD2D8' : '#E6E2D8') + ';background:' +
          (done ? '#E5EFF1' : '#FFFFFF') + ';color:' + (done ? '#2B6D7C' : '#A9A296') +
          ';font-weight:' + (i === at ? '700' : '400') + ';">' + (i + 1) + '</button>';
      }).join('');
      panel.innerHTML = '<div style="font-size:12px;color:#8B8578;margin-bottom:9px;">已答 ' +
        count(run.ans) + ' / ' + run.ids.length + '，点格子跳过去</div>' +
        '<div style="display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:5px;">' + cells + '</div>';
      panel.style.display = '';
      $$('.mk-jump', panel).forEach(function (b) {
        b.addEventListener('click', function () { renderRun(+b.getAttribute('data-i')); });
      });
    }

    function confirmHand() {
      var run = read(MK), left = run.ids.length - count(run.ans);
      if (left && !window.confirm('还有 ' + left + ' 题没答，没答的算错。确定交卷？')) { return; }
      hand();
    }

    function hand() {
      var run = read(MK);
      if (tick) { clearInterval(tick); tick = null; }
      var ms = Date.now() - run.start;
      var bySub = {}, byPoint = {}, byType = {}, score = 0;

      run.ids.forEach(function (id) {
        var q = BANK[id], right = isRight(id, run.ans[id]), w = W[q.t];
        if (right) { score += w; }
        var a = bySub[q.s] || (bySub[q.s] = { n: 0, ok: 0, pts: 0, got: 0 });
        a.n++; a.pts += w; if (right) { a.ok++; a.got += w; }
        var ty = byType[q.t] || (byType[q.t] = { n: 0, ok: 0 });
        ty.n++; if (right) { ty.ok++; }
        if (!right) {
          var b = byPoint[q.p] || (byPoint[q.p] = { n: 0, su: q.su, pu: q.pu });
          b.n++;
        }
        if (run.ans[id] !== undefined) {
          var t = prog[q.pu] || (prog[q.pu] = { done: {}, correct: {} });
          t.done[id] = 1;
          if (right) { t.correct[id] = 1; delete wrong[id]; }
          else { delete t.correct[id]; wrong[id] = Date.now(); }
        }
      });
      save(K.prog, prog); save(K.wrong, wrong);
      var full = round1(maxScore(run.ids));
      var rec = { score: round1(score), full: full, line: round1(full * 0.6), total: run.ids.length,
                  ms: ms, bySub: bySub, byPoint: byPoint, byType: byType,
                  paper: run.paper, paperName: (PAPERS[run.paper] || {}).name || '',
                  ids: run.ids, ans: run.ans, at: Date.now() };
      save(MKL, rec);
      /* 历史只留最近 20 次，够画趋势又不撑爆 localStorage */
      var hist = [];
      try { hist = JSON.parse(localStorage.getItem('ft_dy_mock_hist') || '[]') || []; } catch (e) { hist = []; }
      hist.push({ at: rec.at, paper: rec.paper, paperName: rec.paperName,
                  score: rec.score, full: rec.full, line: rec.line, total: rec.total, ms: ms });
      save('ft_dy_mock_hist', hist.slice(-20));
      save(MK, {});
      renderResult();
    }

    function renderResult() {
      var r = read(MKL);
      var pass = r.score >= r.line;
      var h = '<div style="' + CARD + 'text-align:center;padding:24px 16px;margin-bottom:12px;">' +
        '<div style="font-size:12px;color:#8B8578;margin-bottom:6px;">' + esc(r.paperName) + '　' + r.total + ' 题</div>' +
        '<div style="font-family:ui-monospace,Menlo,monospace;font-size:52px;font-weight:700;line-height:1;color:' +
        (pass ? '#2E7D5B' : '#B5442E') + ';">' + r.score + '</div>' +
        '<div style="font-size:13px;color:#8B8578;margin-top:8px;">满分 ' + r.full +
        '，及格线 ' + r.line + '，用时 ' + fmt(r.ms) + '</div>' +
        '<div style="font-size:15px;font-weight:700;margin-top:12px;color:' +
        (pass ? '#2E7D5B' : '#B5442E') + ';">' +
        (pass ? '过线了' : '差 ' + round1(r.line - r.score) + ' 分到线') + '</div></div>';

      h += '<div style="' + CARD + 'margin-bottom:12px;"><div style="font-size:12px;color:#8B8578;margin-bottom:11px;">两科各自的得分</div>';
      Object.keys(r.bySub).forEach(function (s2) {
        var a = r.bySub[s2], pct = Math.round(a.got / a.pts * 100);
        h += '<div style="margin-bottom:11px;"><div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;margin-bottom:5px;">' +
          '<span style="font-size:13.5px;">' + esc(s2) + '</span>' +
          '<span style="font-family:ui-monospace,Menlo,monospace;font-size:12px;color:#26251F;font-weight:700;">' +
          round1(a.got) + '/' + round1(a.pts) + ' 分　' + pct + '%</span></div>' +
          '<div style="height:5px;background:#ECE8DF;border-radius:99px;overflow:hidden;"><span style="display:block;height:100%;width:' +
          pct + '%;background:' + (pct >= 60 ? '#2E7D5B' : '#B5442E') + ';"></span></div></div>';
      });
      h += '</div>';

      h += '<div style="' + CARD + 'margin-bottom:12px;"><div style="font-size:12px;color:#8B8578;margin-bottom:10px;">三种题型的正确率</div>';
      ['judge', 'single', 'multi'].forEach(function (t) {
        var a = r.byType[t]; if (!a) { return; }
        var pct = Math.round(a.ok / a.n * 100);
        h += '<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:7px 0;border-top:1px solid #ECE8DF;">' +
          '<span style="font-size:13.5px;">' + TYPE_CN[t] + '题</span>' +
          '<span style="font-family:ui-monospace,Menlo,monospace;font-size:12px;color:' +
          (pct >= 60 ? '#26251F' : '#B5442E') + ';font-weight:700;">' + a.ok + '/' + a.n + '　' + pct + '%</span></div>';
      });
      h += '<div style="font-size:11.5px;color:#A9A296;line-height:1.7;margin-top:10px;">多选题每题 1 分，判断和单选各 0.5 分。多选丢分最伤，全对才给分。</div></div>';

      var weak = Object.keys(r.byPoint).sort(function (a, b) { return r.byPoint[b].n - r.byPoint[a].n; }).slice(0, 6);
      if (weak.length) {
        h += '<div style="' + CARD + 'margin-bottom:12px;"><div style="font-size:12px;color:#8B8578;margin-bottom:10px;">错得最多的几节</div>';
        weak.forEach(function (p2) {
          var b = r.byPoint[p2];
          h += '<a href="/daoyou/' + b.su + '/' + b.pu + '/" style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:9px 0;border-top:1px solid #ECE8DF;">' +
            '<span style="font-size:13.5px;color:#3F3D36;">' + esc(p2) + '</span>' +
            '<span style="flex-shrink:0;font-family:ui-monospace,Menlo,monospace;font-size:11.5px;color:#B5442E;">错 ' + b.n + ' 题</span></a>';
        });
        h += '</div>';
      }

      h += '<div style="display:flex;gap:10px;margin-bottom:12px;">' +
        '<a href="/daoyou/cuoti/" style="' + BTN_SUB + 'text-decoration:none;">去错题本</a>' +
        '<button type="button" class="mk-again" style="' + BTN_SUB + '">再来一卷</button></div>';
      h += '<button type="button" class="mk-review" style="' + BTN_SUB + 'width:100%;">逐题回顾</button>' +
        '<div class="mk-review-body" style="display:none;margin-top:12px;"></div>';

      mockBox.innerHTML = h;
      $('.mk-again', mockBox).addEventListener('click', renderSetup);
      $('.mk-review', mockBox).addEventListener('click', function () {
        var body = $('.mk-review-body', mockBox);
        if (body.style.display !== 'none') { body.style.display = 'none'; return; }
        body.innerHTML = r.ids.map(function (id, i) {
          var q = BANK[id], right = isRight(id, r.ans[id]);
          var a = Array.isArray(q.a) ? q.a : [q.a];
          var mine = r.ans[id] === undefined ? '没答' :
            [].concat(r.ans[id]).map(function (x) { return KEYS2[x]; }).join('、');
          return '<div style="' + CARD + 'margin-bottom:8px;border-color:' + (right ? '#C6DED2' : '#EBD3CC') + ';">' +
            '<div style="display:flex;gap:8px;align-items:baseline;margin-bottom:7px;flex-wrap:wrap;">' +
            '<span style="font-family:ui-monospace,Menlo,monospace;font-size:11px;color:#A9A296;">' + (i + 1) + '</span>' +
            '<span style="font-size:12px;font-weight:700;color:' + (right ? '#2E7D5B' : '#B5442E') + ';">' +
            (right ? '对' : '错') + '</span>' +
            '<span style="font-family:ui-monospace,Menlo,monospace;font-size:11px;color:#8B8578;">' +
            TYPE_CN[q.t] + ' ' + W[q.t] + ' 分　你选 ' + mine +
            '，答案 ' + a.map(function (x) { return KEYS2[x]; }).join('、') + '</span></div>' +
            '<div style="font-size:14px;line-height:1.7;margin-bottom:7px;">' + esc(q.q) + '</div>' +
            '<div style="font-size:13px;color:#6E6A62;line-height:1.8;">' + esc(q.w) + '</div></div>';
        }).join('');
        body.style.display = '';
      });
    }

    renderSetup();
  }


  /* ── 我的统计 ─────────────────────────────────────────
     全部从 localStorage 和 __dyBank 现算，不存任何汇总值。 */
  var tj = $('.dy-tongji');
  if (tj && window.__dyBank) {
    var B = window.__dyBank;
    var TN = { judge: '判断', single: '单选', multi: '多选' };
    var CARD2 = 'background:#FFFFFF;border:1px solid #ECE8DF;border-radius:12px;padding:15px 16px;';

    /* 题库侧的分母 */
    var totBySub = {}, totByPoint = {}, totByType = {}, pointMeta = {};
    Object.keys(B).forEach(function (id) {
      var q = B[id];
      totBySub[q.su] = (totBySub[q.su] || 0) + 1;
      totByPoint[q.pu] = (totByPoint[q.pu] || 0) + 1;
      totByType[q.t] = (totByType[q.t] || 0) + 1;
      pointMeta[q.pu] = { name: q.p, sub: q.s, su: q.su };
    });

    /* 做题侧的分子 */
    var didBySub = {}, okBySub = {}, didByPoint = {}, okByPoint = {}, didByType = {}, okByType = {};
    var totalDone = 0, totalOk = 0;
    Object.keys(prog).forEach(function (pu) {
      var t = prog[pu] || {};
      Object.keys(t.done || {}).forEach(function (id) {
        var q = B[id]; if (!q) { return; }
        totalDone++;
        didBySub[q.su] = (didBySub[q.su] || 0) + 1;
        didByPoint[pu] = (didByPoint[pu] || 0) + 1;
        didByType[q.t] = (didByType[q.t] || 0) + 1;
        if (t.correct && t.correct[id]) {
          totalOk++;
          okBySub[q.su] = (okBySub[q.su] || 0) + 1;
          okByPoint[pu] = (okByPoint[pu] || 0) + 1;
          okByType[q.t] = (okByType[q.t] || 0) + 1;
        }
      });
    });

    var totalQ = Object.keys(B).length;
    var wrongN = count(wrong);
    var spotN = count(spots), cardN = count(cards);
    var hist = [];
    try { hist = JSON.parse(localStorage.getItem('ft_dy_mock_hist') || '[]') || []; } catch (e) { hist = []; }

    function bar(pct, good) {
      return '<div style="height:5px;background:#ECE8DF;border-radius:99px;overflow:hidden;">' +
        '<span style="display:block;height:100%;width:' + pct + '%;background:' +
        (good ? '#2E7D5B' : pct >= 60 ? '#2B6D7C' : '#B5442E') + ';"></span></div>';
    }
    function row(label, done, tot, ok, href) {
      var pctDone = tot ? Math.round(done / tot * 100) : 0;
      var acc = done ? Math.round(ok / done * 100) : 0;
      var inner = '<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;margin-bottom:5px;">' +
        '<span style="font-size:13.5px;color:#3F3D36;">' + esc(label) + '</span>' +
        '<span style="flex-shrink:0;font-family:ui-monospace,Menlo,monospace;font-size:11.5px;color:' +
        (done ? (acc >= 60 ? '#26251F' : '#B5442E') : '#B0A99B') + ';">' +
        (done ? done + '/' + tot + ' 题　对 ' + acc + '%' : '还没做') + '</span></div>' +
        bar(pctDone, done && acc >= 85 && done >= tot);
      return href ? '<a href="' + href + '" style="display:block;margin-bottom:12px;">' + inner + '</a>'
                  : '<div style="margin-bottom:12px;">' + inner + '</div>';
    }

    var h = '';
    if (!totalDone) {
      h += '<div style="' + CARD2 + 'font-size:14px;color:#6E6A62;line-height:1.9;">还没做过题。' +
        '<br>先去<a href="/daoyou/zhengce/" style="color:#2B6D7C;border-bottom:1px solid #BCD2D8;">科目一</a>' +
        '做几道，或者直接来一张<a href="/daoyou/moni/" style="color:#2B6D7C;border-bottom:1px solid #BCD2D8;">模拟卷</a>，这一页就有东西看了。</div>';
      tj.innerHTML = h;
    } else {
      var acc = Math.round(totalOk / totalDone * 100);
      h += '<div style="' + CARD2 + 'margin-bottom:12px;">' +
        '<div style="display:flex;gap:14px;">' +
        '<div style="flex:1;"><div style="font-family:ui-monospace,Menlo,monospace;font-size:28px;font-weight:700;line-height:1;">' +
        totalDone + '</div><div style="font-size:12px;color:#8B8578;margin-top:5px;">做过的题，共 ' + totalQ + ' 道</div></div>' +
        '<div style="flex:1;"><div style="font-family:ui-monospace,Menlo,monospace;font-size:28px;font-weight:700;line-height:1;color:' +
        (acc >= 60 ? '#2E7D5B' : '#B5442E') + ';">' + acc + '%</div>' +
        '<div style="font-size:12px;color:#8B8578;margin-top:5px;">正确率，做对 ' + totalOk + ' 道</div></div>' +
        '</div>' +
        '<div style="margin-top:12px;">' + bar(Math.round(totalDone / totalQ * 100)) + '</div>' +
        (wrongN ? '<div style="font-size:12.5px;color:#8B8578;line-height:1.7;margin-top:9px;">错题本里还有 <a href="/daoyou/cuoti/" style="color:#B5442E;font-weight:700;">' + wrongN + '</a> 道等着重做。</div>' : '') +
        '</div>';

      /* 四科 */
      h += '<div style="' + CARD2 + 'margin-bottom:12px;"><div style="font-size:12px;color:#8B8578;margin-bottom:11px;">四科</div>';
      ['zhengce', 'yewu', 'jichu', 'shanghai'].forEach(function (su) {
        if (!totBySub[su]) { return; }
        var name = '';
        for (var id in B) { if (B[id].su === su) { name = B[id].s; break; } }
        h += row(name, didBySub[su] || 0, totBySub[su], okBySub[su] || 0, '/daoyou/' + su + '/');
      });
      h += '</div>';

      /* 题型 */
      h += '<div style="' + CARD2 + 'margin-bottom:12px;"><div style="font-size:12px;color:#8B8578;margin-bottom:11px;">三种题型</div>';
      ['judge', 'single', 'multi'].forEach(function (t) {
        if (!totByType[t]) { return; }
        h += row(TN[t] + '题', didByType[t] || 0, totByType[t], okByType[t] || 0, null);
      });
      h += '<div style="font-size:11.5px;color:#A9A296;line-height:1.7;">多选题每题 1 分，判断和单选各 0.5 分。多选正确率低最伤分。</div></div>';

      /* 最弱的几节：做过 3 题以上、按正确率从低到高 */
      var weak = Object.keys(didByPoint).filter(function (pu) { return didByPoint[pu] >= 3; })
        .sort(function (a, b) {
          return (okByPoint[a] || 0) / didByPoint[a] - (okByPoint[b] || 0) / didByPoint[b];
        }).slice(0, 8);
      if (weak.length) {
        h += '<div style="' + CARD2 + 'margin-bottom:12px;"><div style="font-size:12px;color:#8B8578;margin-bottom:4px;">最弱的几节</div>' +
          '<div style="font-size:11.5px;color:#A9A296;line-height:1.6;margin-bottom:11px;">做过 3 题以上的才排，按正确率从低到高。</div>';
        weak.forEach(function (pu) {
          var m = pointMeta[pu];
          h += row(m.name, didByPoint[pu], totByPoint[pu], okByPoint[pu] || 0,
                   '/daoyou/' + m.su + '/' + pu + '/');
        });
        h += '</div>';
      }

      /* 还没碰过的几节 */
      var untouched = Object.keys(totByPoint).filter(function (pu) { return !didByPoint[pu]; });
      if (untouched.length) {
        h += '<div style="' + CARD2 + 'margin-bottom:12px;">' +
          '<div style="font-size:12px;color:#8B8578;margin-bottom:9px;">还没碰过的 ' + untouched.length + ' 节</div>' +
          '<div style="display:flex;flex-wrap:wrap;gap:6px;">' +
          untouched.slice(0, 24).map(function (pu) {
            var m = pointMeta[pu];
            return '<a href="/daoyou/' + m.su + '/' + pu + '/" style="font-size:12px;line-height:1;padding:6px 10px;' +
              'border-radius:999px;border:1px solid #E6E2D8;background:#FFFFFF;color:#6E6A62;">' + esc(m.name) + '</a>';
          }).join('') +
          (untouched.length > 24 ? '<span style="font-size:12px;color:#A9A296;padding:6px 4px;">还有 ' + (untouched.length - 24) + ' 节</span>' : '') +
          '</div></div>';
      }

      /* 模拟卷历史 */
      if (hist.length) {
        h += '<div style="' + CARD2 + 'margin-bottom:12px;"><div style="font-size:12px;color:#8B8578;margin-bottom:11px;">模拟卷，最近 ' +
          hist.length + ' 次</div>';
        hist.slice().reverse().forEach(function (r) {
          var d = new Date(r.at);
          var pass = r.score >= r.line;
          h += '<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:8px 0;border-top:1px solid #ECE8DF;">' +
            '<span style="font-size:13px;color:#3F3D36;">' + esc(r.paperName || '') + '　' +
            '<span style="font-family:ui-monospace,Menlo,monospace;font-size:11px;color:#A9A296;">' +
            (d.getMonth() + 1) + '月' + d.getDate() + '日</span></span>' +
            '<span style="flex-shrink:0;font-family:ui-monospace,Menlo,monospace;font-size:12.5px;font-weight:700;color:' +
            (pass ? '#2E7D5B' : '#B5442E') + ';">' + r.score + ' / ' + r.full + '</span></div>';
        });
        h += '</div>';
      }

      /* 英语线 */
      h += '<div style="' + CARD2 + '"><div style="font-size:12px;color:#8B8578;margin-bottom:11px;">英语现场</div>' +
        '<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:7px 0;">' +
        '<span style="font-size:13.5px;">标记背过的讲解词</span>' +
        '<span style="font-family:ui-monospace,Menlo,monospace;font-size:12.5px;font-weight:700;">' + spotN + ' 篇</span></div>' +
        '<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:7px 0;border-top:1px solid #ECE8DF;">' +
        '<span style="font-size:13.5px;">标了还不熟的卡片</span>' +
        '<span style="font-family:ui-monospace,Menlo,monospace;font-size:12.5px;font-weight:700;color:' +
        (cardN ? '#B5442E' : '#26251F') + ';">' + cardN + ' 张</span></div>' +
        '<div style="font-size:11.5px;color:#A9A296;line-height:1.7;margin-top:9px;">口译和概况讲解没法自动判分，练过几遍自己心里有数就行。</div></div>';

      tj.innerHTML = h;
    }
  }

})();
