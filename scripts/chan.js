(function () {
  var root = document.documentElement;
  var D = window.CHAN;
  var deck = document.getElementById('deck');
  var board = document.getElementById('board');
  var trackBox = document.getElementById('track');
  var count = document.getElementById('count');
  var viewBtn = document.getElementById('view-toggle');
  var chip = document.getElementById('pager-chip');
  var readOut = document.getElementById('read-count');
  var resetBtn = document.getElementById('reset-read');

  if (!D || !deck || !board || !trackBox || !count) { root.classList.remove('js'); return; }
  var koans = Array.prototype.slice.call(deck.querySelectorAll('.koan'));
  if (koans.length !== D.koans.length || koans.length < 2) { root.classList.remove('js'); return; }

  var TOTAL = koans.length;
  var catName = {};
  D.cats.forEach(function (c) { catName[c.id] = c.name; });
  var bySlug = {};
  D.koans.forEach(function (k, i) { bySlug[k.s] = i; });

  var cur = 0;
  var busy = false;
  var touchX = 0, touchY = 0;

  // ── 读过的记在本机。换设备不同步，也不上报，就是给自己看的一个记号 ──
  var KEY = 'chan:read';
  var read = {};
  try {
    (JSON.parse(localStorage.getItem(KEY) || '[]') || []).forEach(function (s) { read[s] = 1; });
  } catch (e) { read = {}; }

  function saveRead() {
    try { localStorage.setItem(KEY, JSON.stringify(Object.keys(read))); } catch (e) {}
  }

  var cards = Array.prototype.slice.call(board.querySelectorAll('.card'));

  function paintRead() {
    var n = 0;
    cards.forEach(function (c) {
      var hit = !!read[c.dataset.slug];
      if (hit) n++;
      c.classList.toggle('is-read', hit);
    });
    if (readOut) readOut.textContent = '读过 ' + n + ' / ' + TOTAL;
  }

  function markRead(i) {
    var s = D.koans[i].s;
    if (read[s]) return;
    read[s] = 1;
    saveRead();
    paintRead();
  }

  // ── 进度条。一段一路，段宽按该路的则数分。
  //    读过的路填满墨，正在读的那一路填到当前位置并加粗，一眼看得出走到哪儿。
  //    一百则排一百个点在任何屏宽都放不下，所以按范畴聚合。
  var segs = [];
  (function buildTrack() {
    D.cats.forEach(function (c) {
      var list = D.koans.filter(function (k) { return k.c === c.id; });
      if (!list.length) return;
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'seg';
      b.style.flexGrow = String(list.length);
      b.setAttribute('aria-label', c.name + ' 一路，共 ' + list.length + ' 则');
      b.title = c.name + ' · ' + list.length + ' 则';
      b.appendChild(document.createElement('i'));
      var first = D.koans.indexOf(list[0]);
      b.addEventListener('click', function () { goTo(first); });
      trackBox.appendChild(b);
      segs.push({el: b, fill: b.firstChild, id: c.id, from: first, n: list.length});
      return;
    });
  })();

  function paintTrack() {
    var here = D.koans[cur].c;
    segs.forEach(function (s) {
      var pct = 0;
      if (s.id === here) pct = (cur - s.from + 1) / s.n * 100;
      else if (s.from < cur) pct = 100;
      s.fill.style.width = pct + '%';
      s.el.classList.toggle('is-here', s.id === here);
      if (s.id === here) { s.el.setAttribute('aria-current', 'true'); }
      else { s.el.removeAttribute('aria-current'); }
    });
  }

  // ── 视图 ────────────────────────────────────────────────────────
  function view() { return document.body.dataset.view === 'board' ? 'board' : 'read'; }

  function setView(v) {
    document.body.dataset.view = v;
    var toBoard = v !== 'board';
    if (viewBtn) viewBtn.textContent = toBoard ? '目录' : '逐则读';
    if (viewBtn) viewBtn.setAttribute('href', toBoard ? '#mulu' : '#k-' + D.koans[cur].s);
    if (chip) chip.setAttribute('href', '#mulu');
    paintCount();
  }

  function paintCount() {
    count.textContent = view() === 'board'
      ? TOTAL + ' 则'
      : D.koans[cur].n + ' / ' + TOTAL;
    if (chip) chip.textContent = catName[D.koans[cur].c] + ' · ' + D.koans[cur].n + '/' + TOTAL;
  }

  function paint() {
    koans.forEach(function (el, i) { el.classList.toggle('is-active', i === cur); });
    paintTrack();
    paintCount();
    markRead(cur);
  }

  // ── 翻页 ────────────────────────────────────────────────────────
  function closePanel(el) {
    var panel = el.querySelector('.koan-panel');
    var toggle = el.querySelector('.koan-toggle');
    if (!panel || !toggle) return;
    panel.classList.remove('is-open');
    toggle.setAttribute('aria-expanded', 'false');
    toggle.querySelector('.koan-sign').textContent = '＋';
  }

  // 旧页 200ms 淡出并往反方向移 40px；新页从 +40px 淡入 320ms。
  // 中间那一帧要先把新页摆到起点（phase-pre，transition:none），
  // 连等两个 rAF 再摘掉，否则浏览器把起点和终点合成一次样式计算，动画不发生。
  function slide(next, dir) {
    if (busy || next === cur) return;
    busy = true;
    var out = koans[cur];
    out.style.setProperty('--shift', (-40 * dir) + 'px');
    out.classList.add('phase-out');

    setTimeout(function () {
      out.classList.remove('phase-out');
      out.style.removeProperty('--shift');
      closePanel(out);

      cur = next;
      var el = koans[cur];
      closePanel(el);
      el.style.setProperty('--shift', (40 * dir) + 'px');
      el.classList.add('phase-pre');
      paint();
      stamp();

      requestAnimationFrame(function () {
        requestAnimationFrame(function () {
          el.classList.remove('phase-pre');
          el.style.removeProperty('--shift');
          busy = false;
        });
      });
    }, 200);
  }

  function nav(dir) { if (view() === 'read') slide((cur + dir + TOTAL) % TOTAL, dir); }

  function goTo(i) {
    if (view() !== 'read') { jump('#k-' + D.koans[i].s, true); return; }
    if (i !== cur) slide(i, i > cur ? 1 : -1);
  }

  function toggle(el) {
    var panel = el.querySelector('.koan-panel');
    var btn = el.querySelector('.koan-toggle');
    if (!panel || !btn) return;
    var open = !panel.classList.contains('is-open');
    panel.classList.toggle('is-open', open);
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    btn.querySelector('.koan-sign').textContent = open ? '－' : '＋';
  }

  // ── 地址栏 ──────────────────────────────────────────────────────
  // 翻页只换地址不留历史（replaceState），点目录、点卡片才进历史，
  // 这样浏览器的后退键退的是「我从哪个视图来的」，不是「我翻过几页」。
  function stamp() {
    try { history.replaceState(null, '', '#k-' + D.koans[cur].s); } catch (e) {}
    if (viewBtn && view() === 'read') viewBtn.setAttribute('href', '#mulu');
  }

  function jump(hash, push) {
    try {
      if (push) history.pushState(null, '', hash);
      else history.replaceState(null, '', hash);
    } catch (e) {}
    route();
  }

  function scrollToCat(id) {
    var sec = document.getElementById('cat-' + id);
    if (sec) sec.scrollIntoView({block: 'start'});
  }

  function route() {
    var h = (location.hash || '').replace(/^#/, '');
    if (h === 'mulu') { setView('board'); window.scrollTo(0, 0); return; }
    if (h.indexOf('cat-') === 0) { setView('board'); scrollToCat(h.slice(4)); return; }
    if (h.indexOf('k-') === 0 && bySlug[h.slice(2)] !== undefined) {
      var i = bySlug[h.slice(2)];
      setView('read');
      if (i !== cur) { cur = i; koans.forEach(function (el, j) { el.classList.toggle('is-active', j === i); }); }
      paint();
      window.scrollTo(0, 0);
      return;
    }
    setView('read');
    paint();
  }

  // ── 绑事件 ──────────────────────────────────────────────────────
  koans.forEach(function (el) {
    var btn = el.querySelector('.koan-toggle');
    if (btn) btn.addEventListener('click', function () { toggle(el); });
    closePanel(el);
  });

  Array.prototype.forEach.call(document.querySelectorAll('.arrow'), function (b) {
    b.addEventListener('click', function () { nav(Number(b.dataset.dir)); });
  });

  // 卡片、范畴标、目录按钮都是真链接，这里只是把跳转接管过来，
  // 免得浏览器先滚到那个锚点、再被我们切走，中间闪一下。
  Array.prototype.forEach.call(
    document.querySelectorAll('.card, .koan-cat, .hd-view, .pager-chip'),
    function (a) {
      a.addEventListener('click', function (e) {
        var href = a.getAttribute('href') || '';
        if (href.charAt(0) !== '#') return;
        e.preventDefault();
        if (href === '#mulu' && view() === 'board') { jump('#k-' + D.koans[cur].s, true); return; }
        jump(href, true);
      });
    });

  if (resetBtn) {
    resetBtn.addEventListener('click', function () {
      read = {};
      saveRead();
      paintRead();
    });
  }

  window.addEventListener('popstate', route);

  document.addEventListener('keydown', function (e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    var tag = (e.target && e.target.tagName || '').toLowerCase();
    var typing = tag === 'input' || tag === 'textarea' || (e.target && e.target.isContentEditable);
    if (typing) return;
    if (e.key === 'm' || e.key === 'M') {
      e.preventDefault();
      jump(view() === 'board' ? '#k-' + D.koans[cur].s : '#mulu', true);
      return;
    }
    if (view() !== 'read') return;
    if (e.key === 'ArrowRight') { e.preventDefault(); nav(1); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); nav(-1); }
    else if (e.key === ' ' || e.code === 'Space') {
      // 空格落在按钮或链接上时是「按下它」，不抢
      if (tag === 'button' || tag === 'a') return;
      e.preventDefault();
      toggle(koans[cur]);
    }
  });

  // 横向滑动翻页。竖向位移更大时当成滚动，不拦。
  deck.addEventListener('touchstart', function (e) {
    touchX = e.touches[0].clientX;
    touchY = e.touches[0].clientY;
  }, {passive: true});
  deck.addEventListener('touchend', function (e) {
    var dx = e.changedTouches[0].clientX - touchX;
    var dy = e.changedTouches[0].clientY - touchY;
    if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) nav(dx < 0 ? 1 : -1);
  }, {passive: true});

  paintRead();
  route();
})();
