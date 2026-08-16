#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把整个 /math/ 练习 App 打包成一个自包含的单文件 demo：demo/index.html。

用途：发给家长/学生试用的可分享 demo（可发布成 Artifact，也可以直接扔到任何静态托管）。
和线上多页版的区别只有「装法」：数据、判分逻辑、文案完全同源，改了题库重跑一次即可。

  python3 scripts/gen_demo.py

自包含意味着：题库 JSON、样板学生数据、微信二维码全部内联，
不发任何外部请求（不外链字体——会被 Artifact 的 CSP 拦掉导致静默降级）。
"""
import base64
import glob
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QDIR = os.path.join(ROOT, "data", "questions")
SDIR = os.path.join(ROOT, "data", "students")
OUT = os.path.join(ROOT, "demo", "index.html")

MODULES = ["数与运算", "方程与代数", "函数与分析", "图形与几何", "数据整理与概率统计"]

TOPIC_OF_TAG = {
    "二次函数": "functions", "一次函数": "functions", "反比例函数": "functions",
    "k 的几何意义": "functions", "最值": "functions", "图像与系数": "functions",
    "动点": "functions", "待定系数法": "functions",
    "相似三角形": "similarity", "判定": "similarity", "面积比": "similarity",
    "锐角三角比": "trigonometry", "解直角三角形": "trigonometry",
    "一元二次方程": "algebra", "判别式": "algebra", "韦达定理": "algebra",
    "分式方程": "algebra", "增根": "algebra",
    "方差": "statistics", "概率": "statistics",
}


def load_topics():
    ts = []
    for p in sorted(glob.glob(os.path.join(QDIR, "*.json"))):
        t = json.load(io.open(p, encoding="utf-8"))
        for q in t["questions"]:
            q["topic"] = t["topic"]
            q["module"] = t["module"]
            q.pop("_topic", None)
            q.pop("_module", None)
        ts.append(t)
    ts.sort(key=lambda t: (MODULES.index(t["module"]) if t["module"] in MODULES else 99,
                           t["topic"]))
    return ts


def pick_diagnostic(topics):
    """与 gen_math.py 保持同一套抽题规则，保证 demo 和线上是同一张卷。"""
    picked = []
    for mod in MODULES:
        pool = [q for t in topics if t["module"] == mod
                for q in sorted(t["questions"], key=lambda x: (x["difficulty"], x["id"]))]
        if not pool:
            continue
        want = [1, 1, 2] if len(pool) >= 12 else [1, 2]
        for d in want:
            cand = [q for q in pool if q["difficulty"] == d and q not in picked]
            if cand:
                picked.append(cand[len(picked) % len(cand)])
    return [q["id"] for q in picked]


def data_uri(path):
    mime = "image/png"
    return "data:%s;base64,%s" % (
        mime, base64.b64encode(io.open(path, "rb").read()).decode("ascii"))


# 注意：输出的是「正文片段」，不带 <!DOCTYPE>/<html>/<head>/<body>。
# 发布成 Artifact 时宿主会自己套一层骨架，我们再套一层就成了嵌套文档。
# 片段在浏览器里直接打开也能正常渲染（html/head/body 会被自动补全）。
TEMPLATE = r"""<title>上海中考数学练习</title>
<style>
/* 沿用线上站点已有的设计系统，demo 的职责是展示真实产品，不做二次设计。
   刻意单一视觉世界（暖纸面）：因此所有颜色都显式绘制，并锁定 color-scheme，
   否则宿主是深色主题时，UA 会把按钮文字翻成白色 —— 白底白字，按钮看起来就是空白框。 */
:root{
  color-scheme:light;
  --paper:#FAF9F6; --ground:#E5E2DA; --ink:#26251F; --brand:#B5442E;
  --gold:#A8763E; --wash:#F5EDE2; --line:#ECE8DF; --muted:#8B8578;
  --faint:#B0A99B; --body:#3F3D36; --pass:#2E7D5B; --washline:#E4D8C4;
  --serif:'Noto Serif SC','Songti SC','SimSun',serif;
  --sans:-apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei','Helvetica Neue',sans-serif;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}
*{box-sizing:border-box;}
html{scroll-behavior:smooth;}
body{margin:0;background:var(--ground);color:var(--ink);font-family:var(--sans);
  font-size:16px;line-height:1.7;-webkit-font-smoothing:antialiased;text-size-adjust:100%;}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;}}
a{color:var(--ink);text-decoration:none;}
button,input{font:inherit;}
/* 按钮不显式给 color 就会用 UA 的 buttontext 系统色，深色宿主下会翻成白色。
   统一继承页面文字色，具体按钮再各自覆盖。 */
button{cursor:pointer;color:var(--ink);}
button:disabled{cursor:default;opacity:.9;}
:focus-visible{outline:2px solid var(--brand);outline-offset:2px;}

.frame{width:100%;max-width:375px;margin:0 auto;background:var(--paper);min-height:100vh;}
@media(min-width:480px){.frame{box-shadow:0 12px 48px rgba(38,37,31,.14);}}

.bar{display:flex;align-items:center;justify-content:space-between;padding:14px 22px;
  background:rgba(250,249,246,.97);position:sticky;top:0;z-index:20;backdrop-filter:blur(6px);}
.logo{display:flex;align-items:center;gap:8px;}
.mark{width:26px;height:26px;background:var(--brand);color:var(--paper);font-family:var(--serif);
  font-size:15px;font-weight:900;display:flex;align-items:center;justify-content:center;}
.wordmark{font-family:var(--serif);font-size:17px;font-weight:700;letter-spacing:2px;}
.pill{font-size:13px;background:var(--ink);color:var(--paper);padding:7px 14px;border-radius:999px;border:0;}

.pad{padding:0 22px;}
h1{font-family:var(--serif);font-size:26px;line-height:1.45;font-weight:900;margin:0 0 10px;
  text-wrap:balance;}
h2{font-family:var(--serif);font-size:17px;font-weight:900;margin:24px 0 12px;text-wrap:balance;}
.lede{font-size:14px;color:#6E6A62;line-height:1.8;}
.eyebrow{font-family:var(--mono);font-size:11px;color:var(--gold);letter-spacing:2px;}
.crumb{font-size:12.5px;color:var(--muted);background:none;border:0;padding:0;}

.btn{display:block;width:100%;text-align:center;padding:14px;border-radius:10px;
  background:var(--brand);color:var(--paper);font-size:15px;font-weight:700;letter-spacing:1px;border:0;}
.btn.ghost{background:var(--paper);color:var(--ink);border:1px solid var(--line);font-weight:400;
  font-size:13.5px;padding:11px;letter-spacing:0;}
.row{display:flex;gap:10px;}
.row>*{flex:1;}

.card{display:block;width:100%;text-align:left;background:#FFF;color:var(--ink);
  border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin-bottom:10px;}
.card .t{font-family:var(--serif);font-size:16.5px;font-weight:700;}
.card .d{font-size:12.5px;color:var(--muted);margin-top:4px;line-height:1.6;}
.card .n{font-family:var(--mono);font-size:11px;color:var(--faint);
  font-variant-numeric:tabular-nums;}
.card .head{display:flex;justify-content:space-between;align-items:baseline;gap:10px;}
.track{height:4px;background:var(--line);border-radius:99px;margin-top:10px;overflow:hidden;}
.track>span{display:block;height:100%;width:0;background:var(--gold);transition:width .3s;}

.q{background:#FFF;border:1px solid var(--line);border-radius:12px;padding:16px;margin:0 0 16px;
  transition:border-color .2s,box-shadow .2s;}
.q.ok{border-color:var(--pass);box-shadow:inset 3px 0 0 var(--pass);}
.q.no{border-color:var(--brand);box-shadow:inset 3px 0 0 var(--brand);}
.q .meta{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:9px;gap:8px;}
.q .stem{font-size:14.5px;color:var(--body);line-height:1.85;}
.q .badge{font-size:10.5px;color:var(--faint);letter-spacing:1px;white-space:nowrap;}
.ctrl{margin-top:12px;}
.ctrl input{width:100%;font-size:15px;padding:10px 12px;border:1px solid var(--line);
  border-radius:8px;background:#FFF;color:var(--ink);}
.ctrl .acts{display:flex;gap:8px;margin-top:8px;}
.ctrl .acts button{flex:1;border-radius:8px;padding:10px;border:1px solid var(--line);
  background:#FFF;color:var(--ink);}
.ctrl .acts button.primary{background:var(--ink);color:var(--paper);border-color:var(--ink);font-weight:700;}
.selfrate{display:flex;gap:8px;flex-wrap:wrap;}
.selfrate button{flex:1;min-width:88px;font-size:13.5px;border-radius:8px;padding:9px 6px;
  border:1px solid var(--line);background:#FFF;color:var(--ink);}
.verdict{margin-top:10px;font-size:13.5px;font-weight:700;}
.verdict.ok{color:var(--pass);} .verdict.no{color:var(--brand);}
.hint{font-size:12.5px;color:var(--muted);margin-bottom:8px;}

details{margin-top:12px;}
summary{font-size:13.5px;color:var(--gold);font-weight:700;cursor:pointer;padding:6px 0;list-style:none;}
summary::-webkit-details-marker{display:none;}
summary::before{content:'▸ ';}
details[open] summary::before{content:'▾ ';}
.steps{background:var(--wash);border-radius:8px;padding:14px;margin-top:6px;font-size:13.5px;
  color:#4A473F;line-height:1.9;}
.steps p{margin:0 0 7px;}
.steps p:last-child{margin:0;}

.note{background:var(--wash);border:1px solid var(--washline);border-radius:10px;
  padding:12px 14px;font-size:13px;color:#6E6A62;line-height:1.75;}
.dark{background:var(--ink);border-radius:12px;padding:18px;color:var(--paper);}
.dark .t{font-family:var(--serif);font-size:17px;font-weight:900;margin-bottom:8px;}
.dark .d{font-size:13px;color:#CFCABD;line-height:1.8;margin-bottom:14px;}

.prog{position:sticky;top:53px;z-index:15;background:rgba(250,249,246,.97);padding:10px 22px 12px;
  border-bottom:1px solid var(--line);backdrop-filter:blur(6px);}
.prog .lbl{font-size:12px;color:var(--muted);margin-bottom:6px;font-variant-numeric:tabular-nums;}
.prog .track{margin-top:0;height:5px;}

.report{background:var(--wash);border:1px solid var(--washline);border-radius:12px;padding:18px;}
.report h3{font-family:var(--serif);font-size:18px;font-weight:900;margin:0 0 14px;}
.mrow{display:flex;align-items:center;gap:10px;margin-bottom:9px;font-size:12.5px;}
.mrow .nm{width:84px;color:#6E6A62;}
.mrow .bar2{flex:1;height:9px;background:var(--line);border-radius:99px;overflow:hidden;}
.mrow .bar2>span{display:block;height:100%;background:var(--brand);}
.mrow .bar2>span.good{background:var(--pass);}
.mrow .v{width:44px;text-align:right;font-variant-numeric:tabular-nums;}

.grid2{display:grid;grid-template-columns:1fr 1fr;gap:7px;}
.cell{border-radius:8px;padding:9px 10px;border:1px solid;display:block;text-align:left;
  background:#FFF;color:var(--ink);font:inherit;}
.cell .nm{font-size:12.5px;font-weight:700;line-height:1.4;}
.cell .st{font-size:10.5px;color:var(--muted);margin-top:3px;font-variant-numeric:tabular-nums;}
.cell.red{background:#F7E7E2;border-color:var(--brand);}
.cell.amber{background:#FBF3E3;border-color:var(--gold);}
.cell.green{background:#E8F0EB;border-color:var(--pass);}
.modlabel{font-size:11.5px;color:var(--muted);letter-spacing:1px;margin-bottom:7px;}

.wrongitem{display:block;width:100%;text-align:left;background:#FFF;color:var(--ink);
  border:1px solid var(--line);border-left:3px solid var(--brand);border-radius:10px;
  padding:13px 15px;margin-bottom:9px;}
.wrongitem .s{font-size:13.5px;color:var(--body);line-height:1.7;}
.wrongitem .m{font-size:11.5px;color:var(--faint);margin-top:7px;}

.contact{background:var(--ink);padding:34px 22px;text-align:center;margin-top:28px;}
.contact .t{font-family:var(--serif);font-size:20px;font-weight:900;color:var(--paper);margin-bottom:6px;}
.contact .s{font-size:13px;color:#A9A296;margin-bottom:18px;}
.contact img{display:block;width:126px;height:126px;border-radius:8px;background:var(--paper);margin:0 auto 12px;}
.contact .wx{font-size:13px;color:#CFCABD;}
.contact .wx b{color:var(--paper);letter-spacing:1px;}
.foot{padding:20px 22px 32px;background:#F3F1EA;font-size:12px;color:#A9A296;}

.demobar{background:var(--wash);border-bottom:1px solid var(--washline);padding:9px 22px;
  font-size:12px;color:#6E6A62;line-height:1.6;}
.demobar b{color:var(--brand);}
.sp{height:8px;}
</style>
<div class="frame">
  <div class="bar">
    <div class="logo"><div class="mark">拓</div><span class="wordmark">方拓</span></div>
    <button class="pill" onclick="go('#/contact')">免费咨询</button>
  </div>
  <div id="app"></div>
</div>

<script type="application/json" id="ft-data">__DATA__</script>
<script>
(function () {
  'use strict';
  var D = JSON.parse(document.getElementById('ft-data').textContent);
  var DIFF = { 1: '基础', 2: '中档', 3: '压轴' };
  var TYPE = { fill: '填空', choice: '选择', solve: '解答' };
  var CAUSE = { concept: '概念不清', method: '方法没选对', calc: '计算失误', reading: '审题' };

  var byId = {}, byTopic = {};
  D.topics.forEach(function (t) {
    byTopic[t.topic] = t;
    t.questions.forEach(function (q) { byId[q.id] = q; });
  });

  // —— 本地进度（demo 与线上同一套 key，边界也一样：换设备会丢）——
  function load(k) { try { return JSON.parse(localStorage.getItem(k) || '{}'); } catch (e) { return {}; } }
  function save(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  var progress = load('ftd_progress'), wrongbook = load('ftd_wrongbook');

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function norm(s) {
    if (s == null) return '';
    s = String(s).replace(/[！-～]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0xFEE0); });
    return s.replace(/\s+/g, '').replace(/[，、；;]/g, ',').replace(/[：]/g, ':')
      .replace(/[−–—]/g, '-').replace(/[×✕]/g, '*').replace(/[÷]/g, '/')
      .replace(/。$/, '').toLowerCase();
  }
  function hit(v, accept) {
    var n = norm(v); if (!n) return false;
    return (accept || []).some(function (a) { return norm(a) === n; });
  }
  function topicState(slug) { return progress[slug] || (progress[slug] = { done: {}, correct: {} }); }

  function record(q, correct) {
    var st = topicState(q.topic);
    st.done[q.id] = 1;
    if (correct) delete wrongbook[q.id]; else wrongbook[q.id] = { t: Date.now() };
    if (correct) st.correct[q.id] = 1; else delete st.correct[q.id];
    save('ftd_progress', progress); save('ftd_wrongbook', wrongbook);
  }

  // —— 题目卡片 ——
  function qCard(q, seq) {
    return '<div class="q" id="q-' + q.id + '" data-qid="' + q.id + '">' +
      '<div class="meta"><span class="eyebrow">第 ' + seq + ' 题</span>' +
      '<span class="badge">' + DIFF[q.difficulty] + '·' + TYPE[q.type] + '</span></div>' +
      '<div class="stem">' + q.stem + '</div>' +
      '<div class="ctrl"></div>' +
      '<details><summary>点击查看解题过程</summary><div class="steps">' +
      q.analysis.map(function (s) { return '<p>' + s + '</p>'; }).join('') +
      '</div></details></div>';
  }

  function settle(node, q, correct, msg, onDone) {
    node.classList.add(correct ? 'ok' : 'no');
    var v = document.createElement('div');
    v.className = 'verdict ' + (correct ? 'ok' : 'no');
    v.innerHTML = msg;
    node.querySelector('.ctrl').appendChild(v);
    var d = node.querySelector('details');
    d.open = true;
    d.querySelector('summary').textContent = '解题过程';
    record(q, correct);
    if (onDone) onDone(q, correct);
  }

  function wire(node, q, onDone) {
    var ctrl = node.querySelector('.ctrl');
    if (q.type === 'fill') {
      ctrl.innerHTML = '<input type="text" placeholder="把答案写在这里" aria-label="填写答案">' +
        '<div class="acts"><button class="primary">对答案</button><button class="give">不会，看解析</button></div>';
      var inp = ctrl.querySelector('input');
      var lock = function () { inp.disabled = true;
        ctrl.querySelectorAll('button').forEach(function (b) { b.disabled = true; }); };
      var judge = function () {
        var ok = hit(inp.value, q.accept); lock();
        inp.style.borderColor = ok ? 'var(--pass)' : 'var(--brand)';
        settle(node, q, ok, ok ? '答对了 ✓' :
          '答案：' + esc(q.answer) + '　（你填的是 ' + esc(inp.value || '空') + '）', onDone);
      };
      ctrl.querySelector('.primary').onclick = judge;
      ctrl.querySelector('.give').onclick = function () {
        lock(); settle(node, q, false, '答案：' + esc(q.answer) + '　这道进错题本了，过几天再做一次', onDone);
      };
      inp.addEventListener('keydown', function (e) { if (e.key === 'Enter') judge(); });
    } else if (q.type === 'choice') {
      ctrl.innerHTML = '<div class="selfrate">' + (q.options || []).map(function (o) {
        return '<button style="flex:1 1 100%;text-align:left">' + esc(o) + '</button>'; }).join('') + '</div>';
      ctrl.querySelectorAll('button').forEach(function (b) {
        b.onclick = function () {
          var key = (b.textContent.match(/^\s*([A-D])/) || [])[1];
          var ok = norm(key) === norm(q.answer);
          ctrl.querySelectorAll('button').forEach(function (x) { x.disabled = true; });
          b.style.borderColor = ok ? 'var(--pass)' : 'var(--brand)';
          settle(node, q, ok, ok ? '答对了 ✓' : '正确答案是 ' + esc(q.answer), onDone);
        };
      });
    } else {
      ctrl.innerHTML = '<div class="hint">先在草稿纸上做完，展开解析对照，然后如实选一个：</div>' +
        '<div class="selfrate"><button data-ok="1">独立做出</button>' +
        '<button data-ok="0">看了才会</button><button data-ok="0">完全不会</button></div>';
      ctrl.querySelectorAll('button').forEach(function (b) {
        b.onclick = function () {
          var ok = b.dataset.ok === '1';
          ctrl.querySelectorAll('button').forEach(function (x) { x.disabled = true; });
          b.style.borderColor = ok ? 'var(--pass)' : 'var(--brand)';
          settle(node, q, ok, ok ? '很好，这道过了 ✓' : '已收进错题本，过几天再做一次', onDone);
        };
      });
    }
  }

  // ——————————— 视图 ———————————
  var app = document.getElementById('app');

  function contactBlock(title, sub) {
    return '<div class="contact" id="contact"><div class="t">' + esc(title) + '</div>' +
      '<div class="s">' + esc(sub) + '</div>' +
      '<img src="' + D.qr + '" alt="方拓的微信二维码">' +
      '<div class="wx">微信号：<b>' + D.wx + '</b>（同手机号）</div></div>' +
      '<div class="foot">这是可分享的试用版，进度只存在这台设备上。<br>© 2026 方拓个人工作室</div>';
  }

  function viewHome() {
    var totalDone = 0, totalOk = 0, resume = null;
    var groups = D.modules.map(function (mod) {
      var ts = D.topics.filter(function (t) { return t.module === mod; });
      if (!ts.length) return '';
      return '<h2>' + esc(mod) + '</h2>' + ts.map(function (t) {
        var st = progress[t.topic] || { done: {}, correct: {} };
        var done = Object.keys(st.done).length, ok = Object.keys(st.correct).length;
        totalDone += done; totalOk += ok;
        if (done && done < t.questions.length) resume = t.topic;
        var pct = Math.round(done / t.questions.length * 100);
        return '<button class="card" onclick="go(\'#/t/' + t.topic + '\')">' +
          '<div class="head"><span class="t">' + esc(t.title) + '</span>' +
          '<span class="n">' + (done ? done + '/' + t.questions.length : t.questions.length + ' 题') + '</span></div>' +
          '<div class="d">' + esc(t.desc) + '</div>' +
          '<div class="track"><span style="width:' + pct + '%' +
          (done >= t.questions.length ? ';background:var(--pass)' : '') + '"></span></div></button>';
      }).join('');
    }).join('');

    var nWrong = Object.keys(wrongbook).length;
    var overall = totalDone ? '<div class="note" style="margin:14px 0 4px">你已经做了 <b>' + totalDone +
      '</b> 道，通过 <b>' + totalOk + '</b> 道' +
      (nWrong ? '，错题本里还有 <b>' + nWrong + '</b> 道等着重做。' : '。') + '</div>' : '';

    app.innerHTML =
      '<div class="demobar">这是给家长和同学试用的<b>内测版</b>，题目和判分跟正式版一样。有想法直接微信告诉方老师。</div>' +
      '<div class="pad" style="padding-top:26px">' +
      '<h1>上海中考数学<br>按考纲一个个练透</h1>' +
      '<div class="lede">' + D.total + ' 道例题，每题附分步解析。做错的自动进错题本。<br><b>免费，不用注册，网页打开就能做。</b></div>' +
      '<div class="sp"></div><div class="sp"></div>' +
      '<button class="btn" onclick="go(\'#/diag\')">先做 ' + D.diagnostic.length + ' 题诊断卷 →</button>' +
      '<div class="sp"></div>' +
      '<div class="row"><button class="btn ghost" onclick="go(\'#/wrong\')">错题本' +
      (nWrong ? ' <b style="color:var(--brand)">' + nWrong + '</b>' : '') + '</button>' +
      (resume ? '<button class="btn ghost" onclick="go(\'#/t/' + resume + '\')">继续上次</button>' : '') +
      '</div>' + overall + groups +
      '<div class="sp"></div>' +
      '<div class="dark"><div class="t">卷子上的错题，有人帮你管</div>' +
      '<div class="d">网页上做错的能自动进错题本，但孩子真正的丢分在月考、一模的卷子上。每周把卷子拍给方老师，他整理成错题、排重做、给一份薄弱点图谱。</div>' +
      '<button class="btn" onclick="go(\'#/guanjia\')">看看错题管家长什么样 →</button></div>' +
      '</div>' + contactBlock('不知道先补哪块？', '带上最近的卷子，30 分钟给你一份补漏顺序');
  }

  function viewTopic(slug) {
    var t = byTopic[slug];
    if (!t) return go('#/');
    var qs = t.questions.slice().sort(function (a, b) {
      return a.difficulty - b.difficulty || a.id.localeCompare(b.id); });
    var tags = [];
    qs.forEach(function (q) { (q.tags || []).forEach(function (x) {
      if (tags.indexOf(x) < 0) tags.push(x); }); });

    var body = '', last = null, seq = 0;
    qs.forEach(function (q) {
      if (q.difficulty !== last) { last = q.difficulty; body += '<h2>' + DIFF[q.difficulty] + '题</h2>'; }
      body += qCard(q, ++seq);
    });

    app.innerHTML =
      '<div class="prog"><div class="lbl" id="plabel"></div><div class="track"><span id="pbar"></span></div></div>' +
      '<div class="pad" style="padding-top:18px">' +
      '<button class="crumb" onclick="go(\'#/\')">← 数学练习</button>' +
      '<div style="margin:14px 0 8px"><span class="eyebrow">' + esc(t.module) + '</span></div>' +
      '<h1 style="font-size:25px">' + esc(t.title) + '</h1>' +
      '<div class="lede" style="font-size:13.5px;margin-bottom:12px">' + esc(t.desc) + '</div>' +
      '<div class="note" style="margin-bottom:18px">先自己做，再对答案。做错的题会自动进错题本，过几天回来重做一遍。</div>' +
      body + '<div id="treport"></div><div class="sp"></div></div>' +
      contactBlock(t.title + '这块还没摸透？', '带上最近的卷子，免费帮你看一次丢分点');

    qs.forEach(function (q) {
      wire(document.getElementById('q-' + q.id), q, function () { refresh(); });
    });

    function refresh() {
      var st = progress[slug] || { done: {}, correct: {} };
      var done = qs.filter(function (q) { return st.done[q.id]; }).length;
      var ok = qs.filter(function (q) { return st.correct[q.id]; }).length;
      document.getElementById('pbar').style.width = Math.round(done / qs.length * 100) + '%';
      document.getElementById('plabel').textContent =
        '已做 ' + done + '/' + qs.length + (done ? '　通过 ' + ok + ' 道' : '');
      if (done < qs.length) return;

      var byDiff = { 1: [0, 0], 2: [0, 0], 3: [0, 0] }, weak = {};
      qs.forEach(function (q) {
        var d = byDiff[q.difficulty]; d[0]++;
        if (st.correct[q.id]) d[1]++;
        else (q.tags || []).forEach(function (x) { weak[x] = (weak[x] || 0) + 1; });
      });
      var rows = [1, 2, 3].map(function (d) {
        var b = byDiff[d]; if (!b[0]) return '';
        var pct = Math.round(b[1] / b[0] * 100);
        return '<div class="mrow"><span class="nm" style="width:30px">' + DIFF[d] + '</span>' +
          '<span class="bar2"><span class="' + (pct >= 70 ? 'good' : '') + '" style="width:' + pct + '%"></span></span>' +
          '<span class="v">' + b[1] + '/' + b[0] + '</span></div>';
      }).join('');
      var top = Object.keys(weak).sort(function (a, b) { return weak[b] - weak[a]; }).slice(0, 3);
      document.getElementById('treport').innerHTML =
        '<div class="report" style="margin-top:20px"><h3>本知识点小结</h3>' + rows +
        '<div style="margin-top:12px;font-size:13.5px;line-height:1.8">' +
        (top.length ? '这一轮丢分集中在 <b>' + top.map(esc).join('、') + '</b>。建议隔两天回来把错题重做一遍。'
                    : '这一轮全部通过，可以去做诊断卷检验整体水平。') + '</div>' +
        '<div class="sp"></div><button class="btn ghost" onclick="go(\'#/wrong\')">去错题本重做 →</button>' +
        '<div class="sp"></div><button class="btn" onclick="go(\'#/contact\')">让方老师看看孩子的丢分点（免费）</button></div>';
    }
    refresh();
  }

  function viewDiag() {
    var qs = D.diagnostic.map(function (id) { return byId[id]; }).filter(Boolean);
    var answered = {};
    app.innerHTML = '<div class="pad" style="padding-top:22px">' +
      '<button class="crumb" onclick="go(\'#/\')">← 数学练习</button>' +
      '<h1 style="font-size:25px;margin-top:14px">' + qs.length + ' 题诊断卷</h1>' +
      '<div class="lede" style="font-size:13.5px">跨五大考纲模块各抽几题，大约 20 分钟。<b>做完会给你一份薄弱点报告</b>：哪个模块在丢分、下一步先补哪里。</div>' +
      '<div class="sp"></div>' +
      qs.map(function (q, i) { return qCard(q, i + 1); }).join('') +
      '<div id="dreport"></div><div class="sp"></div></div>' +
      contactBlock('报告看完不知道怎么转化？', '把报告截图发我，免费给一份补漏顺序');

    qs.forEach(function (q) {
      wire(document.getElementById('q-' + q.id), q, function (qq, ok) {
        answered[qq.id] = ok;
        if (Object.keys(answered).length < qs.length) return;
        var byMod = {};
        qs.forEach(function (x) {
          var b = byMod[x.module] || (byMod[x.module] = [0, 0]);
          b[0]++; if (answered[x.id]) b[1]++;
        });
        var weak = [];
        var rows = D.modules.map(function (m) {
          var b = byMod[m]; if (!b) return '';
          var pct = Math.round(b[1] / b[0] * 100);
          if (pct < 70) weak.push([m, pct]);
          return '<div class="mrow"><span class="nm">' + esc(m) + '</span>' +
            '<span class="bar2"><span class="' + (pct >= 70 ? 'good' : '') + '" style="width:' + pct + '%"></span></span>' +
            '<span class="v">' + b[1] + '/' + b[0] + '</span></div>';
        }).join('');
        weak.sort(function (a, b) { return a[1] - b[1]; });
        document.getElementById('dreport').innerHTML =
          '<div class="report" style="margin-top:18px"><h3>你的薄弱点报告</h3>' + rows +
          '<div style="margin-top:12px;font-size:13.5px;line-height:1.85">' +
          (weak.length ? '最弱的是 <b>' + weak.slice(0, 2).map(function (x) { return esc(x[0]); }).join('、') +
            '</b>。建议先把这两块的知识点练一遍，再回来重做这张卷。'
            : '五大模块都在 70% 以上，基础稳。下一步可以直接上压轴题。') + '</div>' +
          '<div class="sp"></div><button class="btn" onclick="go(\'#/contact\')">带这份报告找方老师：免费 30 分钟学情诊断</button>' +
          '<div class="sp"></div><button class="btn ghost" onclick="go(\'#/guanjia\')">让方老师每周帮孩子管错题</button>' +
          '<div style="margin-top:12px;font-size:12px;color:var(--muted);line-height:1.7">截图保存这份报告，发给家长或同学都行。</div></div>';
        document.getElementById('dreport').scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
    });
  }

  function viewWrong() {
    var ids = Object.keys(wrongbook);
    var body;
    if (!ids.length) {
      body = '<div class="note">错题本还是空的。回去做几题，做错的会自动收进来。</div>' +
        '<div class="sp"></div><button class="btn ghost" onclick="go(\'#/\')">去挑一个知识点 →</button>';
    } else {
      var groups = {}, tagCount = {};
      ids.forEach(function (id) {
        var q = byId[id]; if (!q) return;
        (groups[byTopic[q.topic].title] = groups[byTopic[q.topic].title] || []).push(q);
        (q.tags || []).forEach(function (t) { tagCount[t] = (tagCount[t] || 0) + 1; });
      });
      var top = Object.keys(tagCount).sort(function (a, b) { return tagCount[b] - tagCount[a]; }).slice(0, 3);
      body = '<div class="lede" style="font-size:13.5px;margin-bottom:16px">共 <b>' + ids.length +
        '</b> 道错题' + (top.length ? '，集中在 <b>' + top.map(esc).join('、') + '</b>。' : '。') +
        '<br>点一条跳回原题重做，做对了就会从这里消失。</div>' +
        Object.keys(groups).map(function (name) {
          return '<h2>' + esc(name) + '（' + groups[name].length + '）</h2>' +
            groups[name].map(function (q) {
              return '<button class="wrongitem" onclick="goq(\'' + q.topic + '\',\'' + q.id + '\')">' +
                '<div class="s">' + q.stem.replace(/<[^>]+>/g, ' ').slice(0, 60) + '…</div>' +
                '<div class="m">' + esc((q.tags || []).join(' · ')) + '</div></button>';
            }).join('');
        }).join('');
    }
    app.innerHTML = '<div class="pad" style="padding-top:26px">' +
      '<button class="crumb" onclick="go(\'#/\')">← 数学练习</button>' +
      '<h1 style="font-size:25px;margin-top:14px">我的错题本</h1>' + body +
      '<div class="sp"></div>' +
      '<div class="note"><b>这个错题本有两个坑</b><br>一是换个手机就没了（它存在这台设备里）；二是孩子卷子上的错题进不来——而月考、一模的卷子才是真正的丢分点。错题管家把这两件事都接过去。</div>' +
      '<div class="sp"></div><button class="btn" onclick="go(\'#/guanjia\')">看看错题管家 →</button>' +
      '<div class="sp"></div></div>' +
      contactBlock('错题总是重复犯？', '带上错题本，免费帮你看一次');
  }

  function viewGuanjia() {
    var s = D.student;
    var byMod = {};
    s.wrong.forEach(function (w) {
      var m = byMod[w.module] || (byMod[w.module] = {});
      w.tags.forEach(function (tag) {
        var c = m[tag] || (m[tag] = { total: 0, passed: 0 });
        c.total++; if ((w.passed || []).length >= 2) c.passed++;
      });
    });
    var map = D.modules.filter(function (m) { return byMod[m]; }).map(function (m) {
      var cells = Object.keys(byMod[m]).sort(function (a, b) {
        return byMod[m][b].total - byMod[m][a].total; }).map(function (tag) {
        var c = byMod[m][tag];
        var cls = c.passed >= c.total ? 'green' : (c.passed > 0 ? 'amber' : 'red');
        var slug = D.tagTopic[tag];
        var inner = '<div class="nm">' + esc(tag) + '</div><div class="st">' + c.passed + '/' + c.total + ' 已过</div>';
        return (slug && cls !== 'green')
          ? '<button class="cell ' + cls + '" onclick="go(\'#/t/' + slug + '\')">' + inner + '</button>'
          : '<div class="cell ' + cls + '">' + inner + '</div>';
      }).join('');
      return '<div style="margin-bottom:14px"><div class="modlabel">' + esc(m) + '</div>' +
        '<div class="grid2">' + cells + '</div></div>';
    }).join('');

    var causes = {}; s.wrong.forEach(function (w) { if (w.cause) causes[w.cause] = (causes[w.cause] || 0) + 1; });
    var ctot = Object.keys(causes).reduce(function (a, k) { return a + causes[k]; }, 0) || 1;
    var cbars = Object.keys(causes).sort(function (a, b) { return causes[b] - causes[a]; })
      .map(function (c) {
        return '<div class="mrow"><span class="nm" style="width:62px">' + CAUSE[c] + '</span>' +
          '<span class="bar2"><span style="width:' + Math.round(causes[c] / ctot * 100) + '%"></span></span>' +
          '<span class="v">' + causes[c] + '</span></div>';
      }).join('');

    var assigned = s.wrong.filter(function (w) { return (s.week.assigned || []).indexOf(w.id) >= 0; });
    var wcard = function (w) {
      var n = (w.passed || []).length;
      var mark = n >= 2 ? '已过关' : (n === 1 ? '过了一次' : '还欠着');
      var col = n >= 2 ? 'var(--pass)' : (n === 1 ? 'var(--gold)' : 'var(--brand)');
      return '<div class="q" style="border-left:3px solid ' + col + '">' +
        '<div class="meta"><span class="eyebrow">' + esc(w.id) +
        (w.cause ? '　<span style="color:' + col + '">' + CAUSE[w.cause] + '</span>' : '') + '</span>' +
        '<span class="badge" style="color:' + col + ';font-weight:700">' + mark + '</span></div>' +
        '<div class="stem">' + esc(w.stem) + '</div>' +
        '<div class="m" style="font-size:11.5px;color:var(--faint);margin-top:8px">' + esc(w.tags.join(' · ')) + '</div>' +
        '<details><summary>看解析和点评</summary><div class="steps">' +
        w.analysis.map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('') +
        '<div style="margin-top:10px;padding-top:10px;border-top:1px dashed var(--washline);font-size:12.5px;color:#6E6A62"><b>方老师：</b>' +
        esc(w.comment) + '</div></div></details></div>';
    };

    app.innerHTML = '<div class="pad" style="padding-top:22px">' +
      '<button class="crumb" onclick="go(\'#/\')">← 数学练习</button>' +
      '<div class="demobar" style="margin:14px -22px 16px">这是<b>错题管家</b>订户看到的专属页面样子（示例数据）。真实订户的链接只发给本人。</div>' +
      '<h1 style="font-size:23px">' + esc(s.nick) + '的错题本</h1>' +
      '<div class="lede" style="font-size:13px">收录 <b>' + s.wrong.length + '</b> 道，已过关 <b>' +
      s.wrong.filter(function (w) { return (w.passed || []).length >= 2; }).length +
      '</b> 道　·　自 ' + esc(s.since) + ' 起</div><div class="sp"></div>' +
      (assigned.length ? '<div class="dark"><div class="t">本周重练（' + assigned.length + ' 道）</div>' +
        '<div class="d" style="margin-bottom:0">' + esc(s.week.note) + '</div></div>' +
        '<div class="sp"></div>' + assigned.map(wcard).join('') : '') +
      '<h2>薄弱点图谱</h2>' +
      '<div class="hint" style="margin-top:-6px">红色是还没过关的知识点，<b>点开就是对应的练习题</b>；两次重做都通过才变绿。</div>' +
      map +
      '<div class="note"><div style="font-weight:700;margin-bottom:10px;color:var(--ink)">错因分布</div>' + cbars +
      '<div style="margin-top:9px;font-size:11.5px">同样是做错，概念不清要重学、计算失误要改习惯——分开看才知道该补哪里。</div></div>' +
      '<h2>全部错题</h2>' + s.wrong.map(wcard).join('') +
      '<div class="sp"></div></div>' +
      contactBlock('想让孩子也用上？', '每周把卷子拍给我，我来整理、排重做、出图谱');
  }

  function viewContact() {
    app.innerHTML = '<div class="pad" style="padding-top:26px">' +
      '<button class="crumb" onclick="go(\'#/\')">← 数学练习</button>' +
      '<h1 style="font-size:24px;margin-top:14px">聊聊孩子的情况</h1>' +
      '<div class="lede" style="font-size:13.5px">带上最近的错题或试卷，边讲题边摸底，当场给学业规划建议。<b>第一次免费。</b></div>' +
      '<div class="sp"></div></div>' +
      contactBlock('孩子的情况，聊 30 分钟就有数', '长按识别二维码 · 备注「数学」');
  }

  // ——————————— 路由 ———————————
  function render() {
    var h = location.hash || '#/';
    window.scrollTo(0, 0);
    if (h.indexOf('#/t/') === 0) viewTopic(h.slice(4).split('?')[0]);
    else if (h === '#/diag') viewDiag();
    else if (h === '#/wrong') viewWrong();
    else if (h === '#/guanjia') viewGuanjia();
    else if (h === '#/contact') viewContact();
    else viewHome();
    var pend = sessionStorage.getItem('ftd_scroll');
    if (pend) {
      sessionStorage.removeItem('ftd_scroll');
      var el = document.getElementById('q-' + pend);
      if (el) setTimeout(function () { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); }, 60);
    }
  }
  window.go = function (h) { if (location.hash === h) render(); else location.hash = h; };
  window.goq = function (slug, id) {
    try { sessionStorage.setItem('ftd_scroll', id); } catch (e) {}
    window.go('#/t/' + slug);
  };
  window.addEventListener('hashchange', render);
  render();
})();
</script>
"""


def main():
    topics = load_topics()
    if not topics:
        print("data/questions/ 下没有题库")
        return 1
    student = json.load(io.open(os.path.join(SDIR, "demo.json"), encoding="utf-8"))
    student.pop("token", None)          # demo 里不带任何真实 token
    student.pop("_说明", None)

    payload = {
        "modules": MODULES,
        "topics": [{"topic": t["topic"], "module": t["module"], "title": t["title"],
                    "desc": t["desc"], "questions": t["questions"]} for t in topics],
        "diagnostic": pick_diagnostic(topics),
        "student": student,
        "tagTopic": TOPIC_OF_TAG,
        "total": sum(len(t["questions"]) for t in topics),
        "wx": "15900858511",
        "qr": data_uri(os.path.join(ROOT, "assets", "wechat-qr.png")),
    }
    blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    blob = blob.replace("</", "<\\/")   # 防止提前闭合 <script>

    html = TEMPLATE.replace("__DATA__", blob)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    io.open(OUT, "w", encoding="utf-8").write(html)
    print("已生成 %s（%d KB，%d 题，诊断卷 %d 题，样板学生错题 %d 道）"
          % (os.path.relpath(OUT, ROOT), len(html.encode("utf-8")) // 1024,
             payload["total"], len(payload["diagnostic"]), len(student["wrong"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
