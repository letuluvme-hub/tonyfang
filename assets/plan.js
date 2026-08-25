/* 方拓 · 两周补漏顺序（只发给 /math/diagnostic/）
 *
 * 诊断报告告诉学生哪块弱，这一步告诉他接下来两周先做哪一节。排顺序的是豆包大模型，
 * 候选知识点由站点给死（functions/_catalog.js），模型编出来的会在后端被丢掉，
 * 所以顺序里每一步都落在站上真实存在的页面上。分工和理由写在 functions/_plan.js 顶上。
 *
 * 后端没配 ARK_API_KEY 时 /api/plan 回 configured:false，这个按钮就不出现，
 * 线上不会留一个点了没反应的按钮。
 *
 * 学生的作答记录不上传服务器保存，按下按钮时才发一份匿名快照过去，
 * 里面只有模块对错数和错题的知识点，没有姓名也没有账号。
 */
(function () {
  'use strict';

  var API = '/api/plan';
  var C = { ok: '#2E7D5B', bad: '#B5442E', line: '#ECE8DF', ink: '#26251F',
            sub: '#8B8578', gold: '#A8763E', wash: '#F5EDE2', paper: '#FFFFFF' };

  var probe = null;
  function available() {
    if (!probe) {
      probe = fetch(API, { method: 'GET' })
        .then(function (r) { return r.json(); })
        .then(function (j) { return !!(j && j.configured); })
        .catch(function () { return false; });
    }
    return probe;
  }

  function el(tag, style, html) {
    var n = document.createElement(tag);
    if (style) { n.setAttribute('style', style); }
    if (html != null) { n.innerHTML = html; }
    return n;
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c];
    });
  }

  // 把学生这一侧的材料收齐。全部来自本机 localStorage。
  function snapshot(byModule) {
    var out = { byModule: byModule || {} };
    try {
      var wb = JSON.parse(localStorage.getItem('ft_wrongbook') || '{}');
      out.wrong = Object.keys(wb).slice(0, 40).map(function (id) {
        var w = wb[id] || {};
        return { topic: w.topic || '', tags: (w.tags || []).slice(0, 3), times: w.times || 1 };
      }).filter(function (w) { return w.topic; });
    } catch (e) { out.wrong = []; }
    if (window.__ftPower) {
      var p = window.__ftPower.compute();
      if (p) { out.tested = p.tested; out.total = p.total; }
    }
    return out;
  }

  function stepRow(s, i) {
    var links = '<a href="' + esc(s.href) + '" style="color:' + C.gold + ';font-weight:700;">做这 ' +
      s.n + ' 道 →</a>';
    if (s.learn) {
      links = '<a href="' + esc(s.learnHref) + '" style="color:' + C.gold + ';font-weight:700;">先看讲 →</a>' +
        '<span style="color:' + C.sub + ';margin:0 8px;">·</span>' + links;
    }
    return '<div style="padding:12px 0;' + (i ? 'border-top:1px solid #E4D8C4;' : '') + '">' +
      '<div style="display:flex;align-items:baseline;gap:9px;">' +
      '<span style="flex:none;font-family:var(--font-mono,monospace);font-size:10.5px;color:' + C.sub + ';">' +
      esc(s.days) + '</span>' +
      '<span style="flex:1;min-width:0;font-size:14.5px;font-weight:700;color:' + C.ink + ';">' +
      esc(s.title) + '</span></div>' +
      '<div style="font-size:12.5px;color:#6E6A62;line-height:1.7;margin:5px 0 7px;">' + esc(s.why) + '</div>' +
      '<div style="font-size:13px;">' + links + '</div></div>';
  }

  function render(box, plan) {
    var rows = plan.steps.map(stepRow).join('');
    box.innerHTML =
      '<div style="background:' + C.paper + ';border:1px solid #DCC9AE;border-radius:12px;padding:16px 18px;">' +
      '<div style="font-family:var(--font-mono,monospace);font-size:10.5px;letter-spacing:2px;color:' + C.gold +
      ';margin-bottom:4px;">接下来两周</div>' +
      (plan.summary ? '<div style="font-size:14px;color:' + C.ink + ';line-height:1.75;margin-bottom:4px;">' +
        esc(plan.summary) + '</div>' : '') +
      rows +
      (plan.ask ? '<div style="margin-top:12px;padding-top:12px;border-top:1px solid #E4D8C4;font-size:13px;' +
        'color:#6E6A62;line-height:1.8;">练的时候留意这个问题：<b style="color:' + C.ink + ';">' +
        esc(plan.ask) + '</b></div>' : '') +
      '<a href="#wechat" data-cta="plan-tutoring" style="display:block;text-align:center;margin-top:14px;' +
      'padding:11px;border-radius:8px;background:' + C.ink + ';color:#FAF9F6;font-size:14px;font-weight:700;">' +
      '把这份顺序发给方老师，问问对不对</a>' +
      '<div style="margin-top:10px;font-size:11.5px;color:' + C.sub + ';line-height:1.7;">' +
      '这份顺序是模型照着你的作答排的，方老师没有过目。它只会从站上真有的章节里挑，' +
      '但排得对不对要人来判断。</div></div>';
  }

  function mount(host, byModule) {
    available().then(function (yes) {
      if (!yes) { return; }
      var wrap = el('div', 'margin-top:14px;');
      var btn = el('button', 'font:inherit;cursor:pointer;display:block;width:100%;text-align:center;' +
        'padding:12px;border-radius:8px;border:1px solid #DCC9AE;background:' + C.paper + ';color:' + C.ink +
        ';font-size:14px;font-weight:700;', '排一份两周补漏顺序');
      btn.type = 'button';
      var out = el('div', 'margin-top:12px;');
      wrap.appendChild(btn);
      wrap.appendChild(out);
      host.appendChild(wrap);

      btn.onclick = function () {
        btn.disabled = true;
        btn.textContent = '正在排…';
        if (window.__ftTrack) { window.__ftTrack('plan_ask'); }
        fetch(API, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(snapshot(byModule))
        }).then(function (r) {
          return r.json().then(function (j) { return { status: r.status, body: j }; });
        }).then(function (res) {
          if (res.body && res.body.plan) {
            btn.parentNode.removeChild(btn);
            render(out, res.body.plan);
            if (window.__ftTrack) { window.__ftTrack('plan_done'); }
            out.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            return;
          }
          btn.disabled = false;
          btn.textContent = '再排一次';
          out.innerHTML = '<div style="font-size:12.5px;color:' + C.bad + ';line-height:1.7;">' +
            esc((res.body && res.body.error) || '这会儿排不出来') + '</div>';
        }).catch(function () {
          btn.disabled = false;
          btn.textContent = '再排一次';
          out.innerHTML = '<div style="font-size:12.5px;color:' + C.bad + ';line-height:1.7;">' +
            '网络没通，过一会儿再点。</div>';
        });
      };
    });
  }

  window.__ftPlan = { mount: mount, available: available };
})();
