/* 方拓 · 中考数学练习器（渐进增强，无依赖）
 *
 * 页面本身是「题干平铺 + <details> 解析」的静态文档：没有 JS 也能读、爬虫也能抓。
 * 这个脚本把每道题升级成可作答的卡片：
 *   fill   填空 —— 输入框 + 对答案，前端归一化后与 accept 列表比对
 *   choice 选择 —— 点选项即判
 *   solve  解答 —— 不自动判分，展开解析后自评（独立做出 / 看了才会 / 不会）
 *
 * 进度与错题存在 localStorage（换设备会丢，这是免费层的边界；错题管家的数据在服务端）：
 *   ft_progress  { "<topic>": { done:{id:1}, correct:{id:1} } }
 *   ft_wrongbook { "<id>": { topic, tags, ts, times, pass:[ts] } }
 *   ft_diag      [ { ts, byModule:{模块:{right,total}}, ids:[] } ]  诊断卷历次结果
 *   ft_math_log  逐题作答明细，战力的唯一输入，写在 assets/power.js 里
 *
 * 错题要重做通过两次才销号，跟错题管家私有页的 state_of() 一个规矩：
 * 做对一次只说明这次会了，隔几天再对一次才算真过。
 *
 * 一道题只做一次。诊断卷、知识点页、错题本用的是同一批题，作答记录也只有一份
 * （ft_math_log，老用户退回 ft_progress）。进页面先 recall()，做过的题摆出上次的
 * 结果、要重做才点一下，不再给一张空卡让人重填。诊断卷据此把知识点页做过的题
 * 直接算进报告，学生不用为了看报告把同一道题再做一遍。
 *
 * 埋点走 analytics.js 暴露的 window.__ftTrack，事件名见 collect_stats.py 的 KNOWN 集合。
 */
(function () {
  'use strict';

  var C = {
    ok: '#2E7D5B', bad: '#B5442E', line: '#ECE8DF', paper: '#FFFFFF',
    ink: '#26251F', sub: '#8B8578', gold: '#A8763E', wash: '#F5EDE2'
  };

  // —— 存储 ——
  function read(key) {
    try { return JSON.parse(localStorage.getItem(key) || '{}'); } catch (e) { return {}; }
  }
  function write(key, val) {
    try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) {}
  }
  function track(ev, label) {
    if (typeof window.__ftTrack === 'function') { window.__ftTrack(ev, label); }
  }

  // —— 答案归一化：全角转半角、去空格、统一常见等价写法 ——
  function norm(s) {
    if (s == null) { return ''; }
    s = String(s).replace(/[！-～]/g, function (ch) {
      return String.fromCharCode(ch.charCodeAt(0) - 0xFEE0);
    });
    s = s
      .replace(/\s+/g, '')
      .replace(/^答[:：]?/, '')
      .replace(/[。．.]+$/, '')
      .replace(/[，、；;]/g, ',')
      .replace(/[：]/g, ':')
      .replace(/[−–—]/g, '-')
      .replace(/[×✕]/g, '*')
      .replace(/[÷]/g, '/')
      .replace(/根号|sqrt/gi, '√')
      .replace(/派|pi/gi, 'π')
      .replace(/<=/g, '≤')
      .replace(/>=/g, '≥')
      .replace(/度$/, '°')
      .toLowerCase();
    // 「r=4」和「4」算同一个答案，等号右边才是要判的量。
    // 这一段连同上面五条都是从 assets/practice.js 的 normAnswer 搬过来的：
    // 同一个学生写「根号3」，不该在练习页判对、在题库判错。
    if (s.indexOf('=') > -1 && s.split('=').length === 2) {
      var rhs = s.split('=')[1];
      if (rhs) { return rhs; }
    }
    return s;
  }

  function matches(input, accept) {
    var v = norm(input);
    if (!v) { return false; }
    for (var i = 0; i < accept.length; i++) {
      if (norm(accept[i]) === v) { return true; }
    }
    return false;
  }

  // —— 记录一次作答 ——
  function record(q, correct) {
    var prog = read('ft_progress');
    var t = prog[q.topic] || (prog[q.topic] = { done: {}, correct: {} });
    t.done[q.id] = 1;
    if (correct) { t.correct[q.id] = 1; } else { delete t.correct[q.id]; }
    write('ft_progress', prog);

    var wb = read('ft_wrongbook');
    var prev = wb[q.id];
    if (correct) {
      if (prev) {
        var pass = (prev.pass || []).concat(Date.now());
        // 通过两次才销号；只过一次的留在本子里，标着「还差一次」
        if (pass.length >= 2) { delete wb[q.id]; }
        else { prev.pass = pass; prev.ts = Date.now(); }
      }
    } else {
      wb[q.id] = {
        topic: q.topic, topicTitle: q.topicTitle, tags: q.tags,
        stem: q.stemText, href: location.pathname,
        ts: Date.now(), times: (prev && prev.times || 0) + 1,
        pass: (prev && prev.pass) || []
      };
    }
    write('ft_wrongbook', wb);

    if (window.__ftPower) { window.__ftPower.record(q.id, q.topic, correct); }

    track('q_answer', q.topic + ':' + q.diff + ':' + (correct ? 'ok' : 'no'));
    refreshProgress();
  }

  // —— 这道题以前做过吗 ——
  // 战力日志是全站唯一一份作答记录，诊断卷、知识点页、错题本写的是同一条，
  // 所以读它就知道这道题在别的页面做过没有。老用户可能只有 ft_progress，退回去读。
  // recallMap() 把两份存储各读一次，返回一个查一道题的函数。进度条、页尾小结、
  // 题卡三处都用它，页面上「已做 8/9」和卡片上「这道你做对过」不会各说各的。
  function recallMap() {
    var lg = window.__ftPower ? window.__ftPower.log() : null;
    var prog = read('ft_progress');
    return function (q) {
      var r = lg && lg[q.id];
      if (r && r.n) { return { ok: !!r.ok, ts: r.ts || 0 }; }
      var t = prog[q.topic];
      if (t && t.done && t.done[q.id]) {
        return { ok: !!(t.correct && t.correct[q.id]), ts: 0 };
      }
      return null;
    };
  }

  function recall(q) { return recallMap()(q); }

  function shortDate(ts) {
    if (!ts) { return ''; }
    var d = new Date(ts);
    return (d.getMonth() + 1) + ' 月 ' + d.getDate() + ' 日';
  }

  function paint(node, correct) {
    node.style.borderColor = correct ? C.ok : C.bad;
    node.style.boxShadow = 'inset 3px 0 0 ' + (correct ? C.ok : C.bad);
  }

  // —— 做过的题：摆出上次的结果，要重做点一下 ——
  function buildRecall(q, r) {
    var wrap = el('div', 'margin-top:12px;display:flex;align-items:center;gap:10px;' +
      'flex-wrap:wrap;padding:9px 12px;border-radius:8px;background:' +
      (r.ok ? '#EAF3EE' : '#F9ECE8') + ';');
    var when = shortDate(r.ts);
    wrap.appendChild(el('div',
      'flex:1;min-width:140px;font-size:13px;font-weight:700;color:' + (r.ok ? C.ok : C.bad) + ';',
      (r.ok ? '这道你做对过 ✓' : '这道你做错过') +
      (when ? '<span style="font-weight:400;color:' + C.sub + ';"> · ' + when + '</span>' : '')));
    var again = btn('重做', 'font-size:12.5px;padding:6px 12px;flex:none;');
    again.onclick = function () { redo(q); };
    wrap.appendChild(again);
    return wrap;
  }

  function builderFor(q) {
    return q.type === 'fill' ? buildFill : (q.type === 'choice' ? buildChoice : buildSolve);
  }

  function redo(q) {
    if (!q || !q.recalled) { return; }
    q.recalled = false;
    q.redoing = true;   // 重做期间这道按「还没做」算，进度条和小结先不计它
    q.answered = false;
    q.node.style.borderColor = C.line;
    q.node.style.boxShadow = 'none';
    while (q.ctrl.firstChild) { q.ctrl.removeChild(q.ctrl.firstChild); }
    q.ctrl.appendChild(builderFor(q)(q));
  }

  function redoAll() {
    questions.forEach(redo);
    refreshProgress();
    renderReport();
  }

  // —— 战力：判完之后就地报一个变化，跨段位再多说一句 ——
  function powerNow() {
    if (!window.__ftPower) { return null; }
    return window.__ftPower.compute();
  }

  function powerNote(before, after) {
    if (!before || !after) { return null; }
    var box = el('div', 'margin-top:12px;padding-top:11px;border-top:1px solid ' + C.line + ';' +
      'opacity:0;transition:opacity .4s var(--ease-out, cubic-bezier(0.16,1,0.3,1));');
    var delta = after.score - before.score;
    if (!after.enough) {
      box.innerHTML = '<div style="font-size:12.5px;color:' + C.sub + ';line-height:1.75;">' +
        '已测 ' + after.tested + ' / ' + after.total + '，再做 ' + after.need + ' 道出第一次战力</div>';
    } else {
      var head = '<div style="display:flex;align-items:baseline;justify-content:space-between;gap:10px;">' +
        '<span style="font-size:14px;font-weight:700;">战力 ' + after.score + '</span>' +
        '<span style="font-family:var(--font-mono,monospace);font-size:13px;font-weight:700;color:' +
        (delta >= 0 ? C.ok : C.bad) + ';">' + (delta >= 0 ? '+' : '') + delta + '</span></div>';
      var tailLine = '';
      if (before.enough && after.rank.name !== before.rank.name) {
        tailLine = '<div style="font-size:12.5px;color:' + C.ink + ';margin-top:4px;">段位到了' +
          after.rank.name + '</div>';
      } else if (after.next) {
        tailLine = '<div style="font-size:12px;color:' + C.sub + ';margin-top:4px;">再 ' +
          after.next.gap + ' 分到' + after.next.name + '</div>';
      }
      box.innerHTML = head + tailLine;
    }
    // 只动透明度，不做回弹；开了减弱动效就直接显示
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (still) { box.style.transition = 'none'; box.style.opacity = '1'; }
    else { setTimeout(function () { box.style.opacity = '1'; }, 30); }
    return box;
  }

  // —— 小工具 ——
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c];
    });
  }
  function el(tag, style, html) {
    var n = document.createElement(tag);
    if (style) { n.setAttribute('style', style); }
    if (html != null) { n.innerHTML = html; }
    return n;
  }
  function btn(label, style) {
    var b = el('button', 'font:inherit;cursor:pointer;border-radius:8px;padding:9px 14px;' +
      'border:1px solid ' + C.line + ';background:' + C.paper + ';color:' + C.ink + ';' + (style || ''));
    b.type = 'button';
    b.textContent = label;
    return b;
  }

  var questions = [];

  function parseQ(node) {
    var accept = [];
    try { accept = JSON.parse(node.getAttribute('data-accept') || '[]'); } catch (e) {}
    var options = [];
    try { options = JSON.parse(node.getAttribute('data-options') || '[]'); } catch (e) {}
    var check = [];
    try { check = JSON.parse(node.getAttribute('data-check') || '[]'); } catch (e) {}
    var stemNode = node.querySelector('.ft-stem');
    return {
      node: node,
      id: node.getAttribute('data-qid'),
      type: node.getAttribute('data-type'),
      topic: node.getAttribute('data-topic'),
      topicTitle: document.body.getAttribute('data-topic-title') || '',
      diff: node.getAttribute('data-diff') || '1',
      tags: (node.getAttribute('data-tags') || '').split(',').filter(Boolean),
      answer: node.getAttribute('data-answer') || '',
      accept: accept,
      options: options,
      check: check,
      checkTip: node.getAttribute('data-check-tip') || '',
      stemText: stemNode ? (stemNode.textContent || '').trim().slice(0, 120) : '',
      details: node.querySelector('details'),
      answered: false,
      recalled: false,
      redoing: false
    };
  }

  // —— 判定后的统一收尾：着色、展开解析、记录 ——
  function settle(q, correct, msg) {
    if (q.answered) { return; }
    q.answered = true;
    q.redoing = false;
    paint(q.node, correct);

    var tip = el('div', 'margin-top:10px;font-size:13.5px;font-weight:700;color:' +
      (correct ? C.ok : C.bad) + ';', msg);
    q.ctrl.appendChild(tip);

    if (q.details) {
      q.details.open = true;
      var sum = q.details.querySelector('summary');
      if (sum) { sum.textContent = '解题过程'; }
    }
    var before = powerNow();
    record(q, correct);
    var after = powerNow();
    if (after) {
      var note = powerNote(before, after);
      if (note) { q.ctrl.appendChild(note); }
      window.__ftPower.snapshot(after.score);
    }
    renderReport();
    // 诊断卷页靠这个事件收本页新做的题；它进页面时已经把存档里做过的那些算进去了
    try {
      document.dispatchEvent(new CustomEvent('ft:answer', {
        detail: { id: q.id, topic: q.topic, correct: correct, diff: q.diff }
      }));
    } catch (e) {}
  }

  // —— 三种题型的作答区 ——
  function buildFill(q) {
    var row = el('div', 'display:flex;gap:8px;margin-top:12px;flex-wrap:wrap;');
    var input = el('input', 'flex:1;min-width:150px;font:inherit;font-size:15px;padding:9px 12px;' +
      'border:1px solid ' + C.line + ';border-radius:8px;background:' + C.paper + ';color:' + C.ink + ';');
    input.type = 'text';
    input.placeholder = '把答案写在这里';
    input.setAttribute('inputmode', 'text');
    var go = btn('对答案', 'background:' + C.ink + ';color:#FAF9F6;border-color:' + C.ink + ';font-weight:700;');
    var give = btn('不会，看解析', 'color:' + C.sub + ';');

    function judge() {
      var ok = matches(input.value, q.accept);
      input.disabled = true; go.disabled = true; give.disabled = true;
      input.style.borderColor = ok ? C.ok : C.bad;
      settle(q, ok, ok ? '答对了 ✓' : '答案：' + q.answer + '　（你填的是 ' + (input.value || '空') + '）');
    }
    go.onclick = judge;
    give.onclick = function () {
      input.disabled = true; go.disabled = true; give.disabled = true;
      settle(q, false, '答案：' + q.answer + '　这道进错题本了，过几天再做一次');
    };
    input.addEventListener('keydown', function (e) { if (e.key === 'Enter') { judge(); } });

    row.appendChild(input); row.appendChild(go); row.appendChild(give);
    return row;
  }

  function buildChoice(q) {
    var box = el('div', 'margin-top:12px;display:grid;gap:8px;');
    q.options.forEach(function (opt) {
      var b = btn(opt, 'text-align:left;width:100%;font-size:14.5px;line-height:1.6;');
      b.onclick = function () {
        var key = (opt.match(/^\s*([A-D])/) || [])[1] || opt;
        var ok = norm(key) === norm(q.answer);
        Array.prototype.forEach.call(box.children, function (x) { x.disabled = true; });
        b.style.borderColor = ok ? C.ok : C.bad;
        b.style.background = ok ? '#EAF3EE' : '#F9ECE8';
        if (!ok) {
          Array.prototype.forEach.call(box.children, function (x) {
            if ((x.textContent.match(/^\s*([A-D])/) || [])[1] === q.answer) {
              x.style.borderColor = C.ok; x.style.background = '#EAF3EE';
            }
          });
        }
        settle(q, ok, ok ? '答对了 ✓' : '正确答案是 ' + q.answer);
      };
      box.appendChild(b);
    });
    return box;
  }

  // 解答题带 check 时，先填最终答案让机器判，判不了的（证明、说理）才退回自评。
  // 形状跟 /lianxi/ 的例题一样：check: [{label, accept}]，一问一个空。
  function buildSolveCheck(q) {
    var wrap = el('div', 'margin-top:12px;');
    wrap.appendChild(el('div', 'font-size:12.5px;color:' + C.sub + ';margin-bottom:8px;',
      '先自己算，把结果填进来'));
    var inputs = [];
    q.check.forEach(function (b) {
      var row = el('div', 'display:flex;gap:8px;align-items:center;margin-bottom:8px;flex-wrap:wrap;');
      row.appendChild(el('span', 'font-size:13px;color:' + C.sub + ';flex:none;', esc(b.label || '答案')));
      var input = el('input', 'flex:1;min-width:120px;font:inherit;font-size:15px;padding:8px 11px;' +
        'border:1px solid ' + C.line + ';border-radius:8px;background:' + C.paper + ';color:' + C.ink + ';');
      input.type = 'text';
      input.setAttribute('inputmode', 'text');
      row.appendChild(input);
      inputs.push({ el: input, accept: b.accept || [], label: b.label || '答案' });
      wrap.appendChild(row);
    });

    var row2 = el('div', 'display:flex;gap:8px;margin-top:4px;flex-wrap:wrap;');
    var go = btn('对答案', 'background:' + C.ink + ';color:#FAF9F6;border-color:' + C.ink + ';font-weight:700;');
    var give = btn('不会，看解析', 'color:' + C.sub + ';');

    function judge() {
      var right = 0, miss = [];
      inputs.forEach(function (b) {
        var ok = matches(b.el.value, b.accept);
        b.el.disabled = true;
        b.el.style.borderColor = ok ? C.ok : C.bad;
        if (ok) { right++; }
        else { miss.push(b.label + ' ' + (b.accept[0] || '')); }
      });
      go.disabled = true; give.disabled = true;
      var all = right === inputs.length;
      settle(q, all, all ? (inputs.length > 1 ? inputs.length + ' 问全对 ✓' : '答对了 ✓')
                         : '对 ' + right + ' / ' + inputs.length + '　正确答案：' + miss.join('；'));
    }
    go.onclick = judge;
    give.onclick = function () {
      inputs.forEach(function (b) { b.el.disabled = true; });
      go.disabled = true; give.disabled = true;
      settle(q, false, '这道进错题本了，过几天再做一次');
    };
    inputs.forEach(function (b) {
      b.el.addEventListener('keydown', function (e) { if (e.key === 'Enter') { judge(); } });
    });

    row2.appendChild(go); row2.appendChild(give);
    wrap.appendChild(row2);
    if (q.checkTip) {
      wrap.appendChild(el('div', 'font-size:11.5px;color:' + C.sub + ';margin-top:8px;line-height:1.7;',
        esc(q.checkTip)));
    }
    return wrap;
  }

  function buildSolve(q) {
    if (q.check && q.check.length) { return buildSolveCheck(q); }
    var wrap = el('div', 'margin-top:12px;');
    var hint = el('div', 'font-size:12.5px;color:' + C.sub + ';margin-bottom:8px;',
      '先在草稿纸上做完，再展开解析对照，然后如实选一个：');
    var row = el('div', 'display:flex;gap:8px;flex-wrap:wrap;');
    [['独立做出', true], ['看了才会', false], ['完全不会', false]].forEach(function (pair) {
      var b = btn(pair[0], 'font-size:13.5px;');
      b.onclick = function () {
        Array.prototype.forEach.call(row.children, function (x) { x.disabled = true; });
        b.style.borderColor = pair[1] ? C.ok : C.bad;
        b.style.background = pair[1] ? '#EAF3EE' : '#F9ECE8';
        settle(q, pair[1], pair[1] ? '很好，这道过了 ✓' : '已收进错题本，过几天再做一次');
      };
      row.appendChild(b);
    });
    wrap.appendChild(hint); wrap.appendChild(row);
    return wrap;
  }

  function enhance(node, seen) {
    var q = parseQ(node);
    if (!q.id || !q.type) { return; }
    var slot = node.querySelector('.ft-worth');
    if (slot && window.__ftPower) {
      var w = window.__ftPower.worth(q.id);
      if (w) { slot.textContent = ' · 做对 +' + w + ' 战力'; }
    }
    q.ctrl = el('div', '');
    var was = seen(q);
    if (was) {
      q.recalled = true;
      paint(node, was.ok);
      q.ctrl.appendChild(buildRecall(q, was));
    } else {
      q.ctrl.appendChild(builderFor(q)(q));
    }
    // 作答区插在题干之后、解析之前
    if (q.details) { node.insertBefore(q.ctrl, q.details); } else { node.appendChild(q.ctrl); }
    questions.push(q);
  }

  // —— 顶部进度条 ——
  var bar, barText;
  function refreshProgress() {
    if (!bar) { return; }
    var done = 0, ok = 0, seen = recallMap();
    questions.forEach(function (q) {
      var r = q.redoing ? null : seen(q);
      if (r) { done++; if (r.ok) { ok++; } }
    });
    var pct = questions.length ? Math.round(done / questions.length * 100) : 0;
    bar.style.width = pct + '%';
    barText.textContent = '已做 ' + done + '/' + questions.length +
      (done ? '　通过 ' + ok + ' 道' : '');
    if (done === questions.length && questions.length && !refreshProgress.reported) {
      refreshProgress.reported = true;   // 每刷新一次进度条就报一遍的话，一页会重复上报
      track('topic_done', questions[0].topic);
    }
  }

  function buildProgress(anchor) {
    var box = el('div', 'position:sticky;top:52px;z-index:9;background:rgba(250,249,246,0.97);' +
      'padding:10px 0 12px;margin:0 0 18px;border-bottom:1px solid ' + C.line + ';');
    barText = el('div', 'font-size:12px;color:' + C.sub + ';margin-bottom:6px;', '');
    var track_ = el('div', 'height:5px;background:' + C.line + ';border-radius:99px;overflow:hidden;');
    bar = el('div', 'height:100%;width:0;background:' + C.gold + ';transition:width .3s;');
    track_.appendChild(bar);
    box.appendChild(barText); box.appendChild(track_);
    anchor.parentNode.insertBefore(box, anchor);
  }

  // —— 页尾知识点报告 ——
  var reportBox;
  function renderReport() {
    if (!reportBox) { return; }
    var seen = recallMap();
    var byDiff = { 1: [0, 0], 2: [0, 0], 3: [0, 0] };
    var weak = {};
    questions.forEach(function (q) {
      var r = q.redoing ? null : seen(q);
      if (!r) { return; }
      var d = byDiff[q.diff] || (byDiff[q.diff] = [0, 0]);
      d[0]++;
      if (r.ok) { d[1]++; }
      else { q.tags.forEach(function (t) { weak[t] = (weak[t] || 0) + 1; }); }
    });
    var done = byDiff[1][0] + byDiff[2][0] + byDiff[3][0];
    if (done < questions.length) {
      reportBox.style.display = 'none';
      return;
    }
    reportBox.style.display = '';
    var names = { 1: '基础', 2: '中档', 3: '压轴' };
    var rows = [1, 2, 3].map(function (d) {
      var n = byDiff[d][0], c = byDiff[d][1];
      if (!n) { return ''; }
      var pct = Math.round(c / n * 100);
      return '<div style="display:flex;align-items:center;gap:10px;margin:0 0 8px;font-size:13px;">' +
        '<span style="width:30px;color:' + C.sub + ';">' + names[d] + '</span>' +
        '<span style="flex:1;height:8px;background:' + C.line + ';border-radius:99px;overflow:hidden;">' +
        '<span style="display:block;height:100%;width:' + pct + '%;background:' +
        (pct >= 70 ? C.ok : C.bad) + ';"></span></span>' +
        '<span style="width:56px;text-align:right;">' + c + '/' + n + '</span></div>';
    }).join('');
    var weakList = Object.keys(weak).sort(function (a, b) { return weak[b] - weak[a]; }).slice(0, 3);
    var advice = weakList.length
      ? '这一轮丢分集中在 <b>' + weakList.join('、') + '</b>。建议隔两天回来把错题重做一遍。'
      : '这一轮全部通过，可以去做诊断卷检验一下整体水平。';
    reportBox.querySelector('.ft-report-body').innerHTML = rows +
      '<div style="margin-top:12px;font-size:13.5px;line-height:1.8;">' + advice + '</div>';
  }

  function buildReport(parent) {
    reportBox = el('div', 'display:none;background:' + C.wash + ';border:1px solid #E4D8C4;' +
      'border-radius:12px;padding:18px;margin:26px 0 8px;');
    reportBox.innerHTML =
      '<div style="font-family:\'Noto Serif SC\',serif;font-size:17px;font-weight:900;margin-bottom:14px;">' +
      '本知识点小结</div><div class="ft-report-body"></div>' +
      '<div style="margin-top:16px;display:grid;gap:8px;">' +
      '<a href="/math/review/" style="display:block;text-align:center;padding:11px;border-radius:8px;' +
      'border:1px solid ' + C.line + ';background:' + C.paper + ';font-size:14px;">去错题本重做错题 →</a>' +
      '<a href="#wechat" data-cta="report" style="display:block;text-align:center;padding:11px;border-radius:8px;' +
      'background:' + C.ink + ';color:#FAF9F6;font-size:14px;font-weight:700;">' +
      '让方老师看看孩子的丢分点（免费）</a></div>';
    parent.appendChild(reportBox);
  }

  // —— 启动 ——
  function init() {
    var nodes = document.querySelectorAll('.ft-q');
    if (!nodes.length) { return; }
    var seen = recallMap();
    Array.prototype.forEach.call(nodes, function (n) { enhance(n, seen); });
    if (!questions.length) { return; }
    buildProgress(nodes[0]);
    var host = document.querySelector('.ft-questions') || nodes[0].parentNode;
    buildReport(host);
    refreshProgress();
    renderReport();
    jumped();
  }

  // 错题本的链接是 <原题页>#<qid>。带着题号进来的人就是来重做这一道的，
  // 直接给他作答区，别再让他先点一次卡片上的「重做」。
  function jumped() {
    var id = (location.hash || '').slice(1);
    if (!id) { return; }
    var q = null;
    questions.forEach(function (x) { if (x.id === id) { q = x; } });
    if (!q) { return; }
    if (q.recalled) { redo(q); refreshProgress(); renderReport(); }
    if (q.node.scrollIntoView) { q.node.scrollIntoView({ block: 'start' }); }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  // 供 /math/、/math/review/、诊断卷复用
  window.__ftPractice = {
    read: read, write: write, norm: norm, matches: matches, track: track,
    recall: recall, redoAll: redoAll
  };
})();
