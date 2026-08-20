#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 /kanban/ 我的看板：把散在四个 localStorage key 里的学习数据聚成一页。

读者在站里做的每一件事本来都记了，但记在四个互不相认的地方：

  ft_progress       数学题库的做题与通过（math-practice.js 写）
  ft_wrongbook      数学错题（math-practice.js 写）
  ft_diag           诊断卷结果（/math/diagnostic/ 写）
  ft_practice_done  /lianxi/ 练习材料的完成（practice.js 写）

这一页是它们唯一的汇总视图：画像一句、各科进度、数学薄弱点图谱、错题本、
诊断记录。数据全在读者本机，页面只做聚合，不上报、不需要注册、没有后端。

页面骨架（外壳、联系区、页脚）复用 gen_math.py 的 head/body_open/tail，
所以 /math/ 和 /kanban/ 是同一套视觉，不会看着像两个站。

知识点名单、题数、各科材料份数都从注册表数出来（data/questions/*.json 与
data/practice.json），不写死在模板里，加题加材料不用回来改这一页。

  python3 scripts/gen_kanban.py
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import gen_math  # noqa: E402  外壳与注册表读取都复用它

BASE = gen_math.BASE
MODULES = gen_math.MODULES
OUT = os.path.join(ROOT, "kanban", "index.html")

# 各科那一栏的口径：数学按题库正确率算，其余科目按材料完成度算。
# 两种口径混成一个数字就是个假分数，所以列在一起也要各自标明。
PRACTICE_SUBJECTS = [
    ("physics", "物理", "physics"),
    ("chem", "化学", "chem"),
    ("english", "英语", "english"),
    ("yuwen", "语文", "yuwen"),
]


def practice_counts():
    """按科目数出 /lianxi/ 的材料份数，语文三块合成一科。"""
    reg = json.load(io.open(os.path.join(ROOT, "data", "practice.json"),
                            encoding="utf-8"))
    group_of = {}
    for s in reg["subjects"]:
        group_of[s["slug"]] = s.get("groupSlug") or s["slug"]
    counts, slugs = {}, {}
    for item in reg["items"]:
        key = group_of.get(item["subject"], item["subject"])
        counts[key] = counts.get(key, 0) + 1
        slugs.setdefault(key, []).append(item["slug"])
    return counts, slugs


def build():
    topics = gen_math.load_topics()
    total_q = sum(len(t["questions"]) for t in topics)
    counts, slugs = practice_counts()

    # 数学题库：一个知识点一格，按考纲模块分组
    grid = []
    for mod in MODULES:
        cells = []
        for t in topics:
            if t["module"] != mod:
                continue
            cells.append(
                '<a class="ft-cell" data-topic="{slug}" data-total="{n}" '
                'data-title="{title}" '
                'href="/math/{slug}/" style="display:block;border:1px solid '
                'var(--color-border-2);background:var(--color-paper-2);'
                'border-radius:8px;padding:8px 10px;">'
                '<div style="font-size:12.5px;font-weight:700;line-height:1.5;">{title}</div>'
                '<div class="ft-cell-state" style="font-family:var(--font-mono);'
                'font-size:10.5px;color:var(--color-muted-2);margin-top:2px;">未练 · {n} 题</div>'
                "</a>".format(slug=t["topic"], n=len(t["questions"]),
                              title=gen_math.esc(t["title"])))
        if not cells:
            continue
        grid.append(
            '<div style="margin-bottom:12px;">'
            '<div style="font-size:11.5px;color:var(--color-muted-2);margin-bottom:6px;">{mod}</div>'
            '<div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;">{cells}</div>'
            "</div>".format(mod=gen_math.esc(mod), cells="".join(cells)))

    # 其余四科：进度按材料完成度算
    subject_rows = []
    for key, name, anchor in PRACTICE_SUBJECTS:
        n = counts.get(key, 0)
        if not n:
            continue
        subject_rows.append(
            '<a class="ft-sub" data-sub="{key}" data-total="{n}" '
            'href="/lianxi/#lianxi-{anchor}" style="display:flex;align-items:center;'
            'gap:10px;padding:9px 0;border-bottom:1px solid var(--color-rule);">'
            '<span style="width:40px;flex:none;font-size:13px;font-weight:700;">{name}</span>'
            '<span style="flex:1;height:7px;border-radius:4px;background:var(--color-rule);overflow:hidden;">'
            '<span class="ft-sub-bar" style="display:block;height:7px;width:0;background:var(--color-ink-3);"></span></span>'
            '<span class="ft-sub-num" style="width:96px;flex:none;text-align:right;'
            'font-family:var(--font-mono);font-size:11.5px;color:var(--color-muted);">'
            '0 / {n} 份</span></a>'.format(key=key, n=n, name=name, anchor=anchor))

    title = "我的看板 — 上海中考练习与题库"
    desc = ("把你在方拓站里做过的题、练过的材料、做过的诊断卷聚成一页：各科练到哪了、"
            "数学薄弱点图谱、错题本、诊断记录。数据只存在你自己的浏览器里。")
    html = gen_math.head(title, desc, BASE + "/kanban/", 1,
                         extra='<meta name="robots" content="noindex,follow">\n')
    html += gen_math.body_open()
    html += gen_math.sitenav("kanban", 1)
    html += """
  <div style="padding:22px 22px 6px;">
    <div style="display:flex;align-items:center;gap:9px;flex-wrap:wrap;margin-bottom:5px;">
      <h1 style="margin:0;font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:25px;font-weight:900;">我的看板</h1>
      <span style="font-family:var(--font-mono);font-size:10px;color:#2E7D5B;border:1px solid #C5D6CE;background:#E7F0EC;padding:2px 7px;">本机数据 · 不上传</span>
    </div>
    <div id="ft-kanban-meta" style="font-family:var(--font-mono);font-size:11.5px;color:var(--color-muted-5);">还没有记录</div>
  </div>

  <div style="padding:8px 22px 0;">
    <div id="ft-portrait" style="border:1px solid var(--color-border-2);background:var(--color-white);border-radius:12px;padding:16px 18px;">
      <div id="ft-portrait-title" style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:17px;font-weight:900;margin-bottom:5px;">先做一份诊断卷</div>
      <div id="ft-portrait-body" style="font-size:13px;color:var(--color-ink-3);line-height:1.8;">这一页会随着你做题长出来。20 题的诊断卷大约 25 分钟，做完就能看出五个模块里哪一块最该补。</div>
      <a id="ft-portrait-cta" href="/math/diagnostic/" style="display:inline-block;margin-top:12px;background:var(--color-brand);color:var(--color-paper);padding:9px 18px;border-radius:999px;font-size:13.5px;font-weight:700;">去做诊断卷 →</a>
    </div>
  </div>

  <div style="padding:18px 22px 0;">
    <h2 style="margin:0 0 3px;font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:16px;font-weight:900;">各科练到哪了</h2>
    <div style="font-size:11.5px;color:var(--color-muted-3);margin-bottom:10px;">数学按做过的题数算，右边同时给出做对多少；其余科目按练完的材料份数算。</div>
    <a class="ft-sub" data-sub="math" data-total="@@TOTALQ@@" href="/math/" style="display:flex;align-items:center;gap:10px;padding:9px 0;border-bottom:1px solid var(--color-rule);">
      <span style="width:40px;flex:none;font-size:13px;font-weight:700;">数学</span>
      <span style="flex:1;height:7px;border-radius:4px;background:var(--color-rule);overflow:hidden;"><span class="ft-sub-bar" style="display:block;height:7px;width:0;background:var(--color-ink-3);"></span></span>
      <span class="ft-sub-num" style="width:96px;flex:none;text-align:right;font-family:var(--font-mono);font-size:11.5px;color:var(--color-muted);">0 / @@TOTALQ@@ 题</span>
    </a>
@@SUBJECTS@@
  </div>

  <div style="padding:18px 22px 0;">
    <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:3px;">
      <h2 style="margin:0;font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:16px;font-weight:900;">数学 · 薄弱点图谱</h2>
      <span style="font-family:var(--font-mono);font-size:11px;color:var(--color-muted-5);">@@NTOPIC@@ 个知识点</span>
    </div>
    <div style="font-size:11.5px;color:var(--color-muted-3);margin-bottom:12px;">红格子点开就是对应的练习题。做完一个知识点的题、并且全部做对，格子才变绿。</div>
@@GRID@@
    <div style="display:flex;gap:14px;align-items:center;flex-wrap:wrap;font-size:11px;color:var(--color-muted-2);border-top:1px solid var(--color-rule);padding-top:10px;">
      <span><span style="display:inline-block;width:9px;height:9px;background:#B5442E;vertical-align:-1px;"></span> 待补</span>
      <span><span style="display:inline-block;width:9px;height:9px;background:#F5EDE2;border:1px solid #DCC9AE;vertical-align:-1px;"></span> 练到一半</span>
      <span><span style="display:inline-block;width:9px;height:9px;background:#E7F0EC;border:1px solid #C5D6CE;vertical-align:-1px;"></span> 已过关</span>
      <span><span style="display:inline-block;width:9px;height:9px;background:var(--color-paper-2);border:1px solid var(--color-border-2);vertical-align:-1px;"></span> 未练</span>
    </div>
  </div>

  <div style="padding:18px 22px 0;">
    <div style="border:1px solid var(--color-border-2);background:var(--color-white);border-radius:12px;padding:15px 16px;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px;">
        <div style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:15px;font-weight:900;">错题本</div>
        <div id="ft-wrong-count" style="font-family:var(--font-mono);font-size:11.5px;color:var(--color-muted-5);">还是空的</div>
      </div>
      <div id="ft-wrong-list" style="font-size:12.5px;color:var(--color-ink-3);line-height:1.8;">做错的题会自动收进来，重做做对就消失。</div>
      <div style="margin-top:10px;padding-top:10px;border-top:1px solid var(--color-rule);font-size:13px;"><a href="/math/review/" style="color:var(--color-brand);font-weight:700;">打开错题本 →</a></div>
    </div>
  </div>

  <div style="padding:18px 22px 0;">
    <h2 style="margin:0 0 8px;font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:16px;font-weight:900;">诊断记录</h2>
    <div id="ft-diag-list" style="font-size:13px;color:var(--color-muted);line-height:1.8;">还没做过诊断卷。<a href="/math/diagnostic/" style="color:var(--color-brand);font-weight:700;">现在做一份 →</a></div>
  </div>

  <div style="padding:18px 22px 0;">
    <div style="border:1px solid var(--color-tutoring-border);background:var(--color-tutoring-tint);border-radius:12px;padding:16px;">
      <div style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:15px;font-weight:900;margin-bottom:6px;">这张看板还缺一块</div>
      <div style="font-size:12.5px;color:var(--color-ink-3);line-height:1.85;margin-bottom:10px;">校内卷子上的错题它看不见，而月考、一模的卷子才是真正的丢分点。每周把卷子拍给我，我录入、排重做、出一张同样的图谱，家长周日收一句话周报。</div>
      <a href="#wechat" data-cta="guanjia" style="display:block;text-align:center;padding:11px;border-radius:8px;background:var(--color-ink);color:var(--color-paper);font-size:14px;font-weight:700;">让方老师帮孩子管错题</a>
    </div>
  </div>

  <div style="padding:14px 22px 0;">
    <div style="font-size:11.5px;color:var(--color-muted-3);line-height:1.8;">这一页的数据存在你这台设备的浏览器里，换手机或者清了浏览器数据就没了。<button type="button" id="ft-kanban-reset" style="font-family:inherit;font-size:11.5px;background:transparent;border:0;color:var(--color-muted-3);text-decoration:underline;cursor:pointer;padding:0;">清空本机记录</button></div>
  </div>

<script>
(function () {
  function read(k) { try { return JSON.parse(localStorage.getItem(k) || '{}'); } catch (e) { return {}; } }
  function readList(k) { try { var v = JSON.parse(localStorage.getItem(k) || '[]'); return v instanceof Array ? v : []; } catch (e) { return []; } }
  function pct(a, b) { return b ? Math.round(a / b * 100) : 0; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]; }); }
  function fmt(ts) {
    var d = new Date(ts);
    if (!ts || isNaN(d.getTime())) { return ''; }
    return (d.getMonth() + 1) + ' 月 ' + d.getDate() + ' 日';
  }

  var prog = read('ft_progress'), wrong = read('ft_wrongbook'), diag = read('ft_diag');
  var done = readList('ft_practice_done');

  // ——— 数学：按题算 ———
  var mathDone = 0, mathOk = 0, lastTs = 0;
  Object.keys(prog).forEach(function (slug) {
    var t = prog[slug] || {};
    mathDone += Object.keys(t.done || {}).length;
    mathOk += Object.keys(t.correct || {}).length;
  });

  // ——— 薄弱点图谱：一个知识点一格 ———
  var weak = [];          // 做完了但没全对的知识点，画像那一段照这个说话
  var weakHref = null;    // 第一块红格子的地址，给画像里的按钮用
  document.querySelectorAll('.ft-cell').forEach(function (cell) {
    var slug = cell.getAttribute('data-topic');
    var all = parseInt(cell.getAttribute('data-total'), 10) || 0;
    var t = prog[slug] || {};
    var d = Object.keys(t.done || {}).length, ok = Object.keys(t.correct || {}).length;
    var state = cell.querySelector('.ft-cell-state');
    var label, bg, border, color = '';
    if (!d) {
      label = '未练 · ' + all + ' 题';
      bg = 'var(--color-paper-2)'; border = 'var(--color-border-2)';
    } else if (d >= all && ok >= all) {
      label = '已过关 · ' + ok + '/' + all;
      bg = '#E7F0EC'; border = '#C5D6CE'; color = '#2E7D5B';
    } else if (d - ok > 0 && d >= all) {
      label = '待补 · 对 ' + ok + '/' + all;
      bg = '#B5442E'; border = '#B5442E'; color = '#FAF9F6';
      weak.push(cell.getAttribute('data-title'));
      if (!weakHref) { weakHref = cell.getAttribute('href'); }
    } else {
      label = '练到一半 · ' + d + '/' + all;
      bg = '#F5EDE2'; border = '#DCC9AE'; color = '#A8763E';
    }
    cell.style.background = bg;
    cell.style.borderColor = border;
    if (color) { cell.style.color = color; state.style.color = color; }
    state.textContent = label;
  });

  // ——— 各科横条 ———
  document.querySelectorAll('.ft-sub').forEach(function (row) {
    var key = row.getAttribute('data-sub');
    var all = parseInt(row.getAttribute('data-total'), 10) || 0;
    var num = row.querySelector('.ft-sub-num'), bar = row.querySelector('.ft-sub-bar');
    var cur, unit;
    if (key === 'math') {
      bar.style.width = pct(mathDone, all) + '%';
      num.textContent = mathDone ? mathDone + ' / ' + all + ' 题 · 对 ' + mathOk
                                 : '0 / ' + all + ' 题';
    } else {
      cur = done.filter(function (s) { return (SUBJ[key] || []).indexOf(s) >= 0; }).length;
      unit = ' 份';
      bar.style.width = pct(cur, all) + '%';
      num.textContent = cur + ' / ' + all + unit;
    }
    if (bar.style.width === '100%') { bar.style.background = '#2E7D5B'; }
  });

  // ——— 画像与顶部一行 ———
  var meta = document.getElementById('ft-kanban-meta');
  var bits = [];
  if (mathDone) { bits.push('做过 ' + mathDone + ' 道题'); }
  if (done.length) { bits.push('练完 ' + done.length + ' 份材料'); }
  var diagList = diag && diag.ts ? [diag] : [];
  if (diagList.length) { bits.push('做过 ' + diagList.length + ' 次诊断'); }
  if (bits.length) { meta.textContent = bits.join(' · '); }

  var wrongIds = Object.keys(wrong);
  if (mathDone || done.length || diagList.length) {
    var pt = document.getElementById('ft-portrait-title');
    var pb = document.getElementById('ft-portrait-body');
    var pc = document.getElementById('ft-portrait-cta');
    var rate = pct(mathOk, mathDone);
    if (weak.length) {
      pt.textContent = '先补' + weak[0];
      pb.innerHTML = '数学做了 ' + mathDone + ' 道，对了 ' + mathOk + ' 道（' + rate + '%）。' +
        (weak.length > 1 ? '图谱上有 ' + weak.length + ' 块还红着，' : '') +
        '从最红的那块开始，一次只练一个知识点。';
      pc.textContent = '去练' + weak[0] + ' →';
      pc.setAttribute('href', weakHref);
    } else if (mathDone) {
      pt.textContent = '按这个节奏往下练';
      pb.textContent = '数学做了 ' + mathDone + ' 道，对了 ' + mathOk + ' 道（' + rate + '%）。' +
        (wrongIds.length ? '错题本里还有 ' + wrongIds.length + ' 道等着重做。' : '还没有留下错题。');
      pc.textContent = wrongIds.length ? '去重做错题 →' : '继续做题 →';
      pc.setAttribute('href', wrongIds.length ? '/math/review/' : '/math/');
    } else {
      pt.textContent = '接着做题库';
      pb.textContent = '已经练完 ' + done.length + ' 份材料。题库里的题会判对错、留错题，比只看解析更能看出哪块没掌握。';
      pc.textContent = '去数学题库 →';
      pc.setAttribute('href', '/math/');
    }
  }

  // ——— 错题本 ———
  if (wrongIds.length) {
    document.getElementById('ft-wrong-count').textContent = wrongIds.length + ' 道待重做';
    var tagCount = {};
    wrongIds.forEach(function (id) {
      (wrong[id].tags || []).forEach(function (t) { tagCount[t] = (tagCount[t] || 0) + 1; });
    });
    var top = Object.keys(tagCount).sort(function (a, b) { return tagCount[b] - tagCount[a]; }).slice(0, 3);
    document.getElementById('ft-wrong-list').innerHTML = top.length
      ? '集中在 <b>' + esc(top.join('、')) + '</b>。重做做对就从错题本里消失。'
      : '重做做对就从错题本里消失。';
  }

  // ——— 诊断记录 ———
  if (diagList.length) {
    var rows = diagList.map(function (d) {
      var right = 0, all = 0;
      Object.keys(d.byModule || {}).forEach(function (m) {
        right += (d.byModule[m] || {}).right || 0;
        all += (d.byModule[m] || {}).total || 0;
      });
      return '<div style="display:flex;justify-content:space-between;align-items:baseline;padding:8px 0;border-bottom:1px solid var(--color-rule);">' +
        '<span>' + esc(fmt(d.ts)) + ' · 数学诊断卷</span>' +
        '<span style="font-family:var(--font-mono);font-size:12px;">' + right + '/' + all + '</span></div>';
    }).join('');
    document.getElementById('ft-diag-list').innerHTML = rows +
      '<div style="margin-top:10px;font-size:13px;"><a href="/math/diagnostic/" style="color:var(--color-brand);font-weight:700;">再测一次，看变化 →</a></div>';
  }

  // ——— 清空 ———
  document.getElementById('ft-kanban-reset').addEventListener('click', function () {
    if (!window.confirm('清空这台设备上的练习进度、错题和诊断记录？清了找不回来。')) { return; }
    ['ft_progress', 'ft_wrongbook', 'ft_diag', 'ft_practice_done'].forEach(function (k) {
      try { localStorage.removeItem(k); } catch (e) {}
    });
    location.reload();
  });
})();
</script>
"""
    html = html.replace("@@TOTALQ@@", str(total_q))
    html = html.replace("@@NTOPIC@@", str(len(topics)))
    html = html.replace("@@GRID@@", "".join(grid))
    html = html.replace("@@SUBJECTS@@", "".join(subject_rows))
    # 各科材料的 slug 名单：前端拿它跟 ft_practice_done 求交集
    html = html.replace(
        "<script>\n(function () {",
        "<script>\n(function () {\n  var SUBJ = %s;" % json.dumps(
            {k: v for k, v in slugs.items()
             if k in [s[0] for s in PRACTICE_SUBJECTS]},
            ensure_ascii=False, separators=(",", ":")), 1)
    html += gen_math.tail(1, "看板上红着的那几块",
                          "带上最近的卷子，30 分钟给你一份补漏顺序")
    return html


def main():
    html = build()
    gen_math.write(OUT, html)
    print("写好 kanban/index.html（%d 字节）" % len(html.encode("utf-8")))

    # 自查：SUBJ 名单必须真的插进去了，否则各科横条一直是 0
    if '  var SUBJ = {' not in html:
        print("× 各科材料名单没有插进页面，检查 build() 里的 replace 锚点")
        return 1
    for key, name, _ in PRACTICE_SUBJECTS:
        if 'data-sub="%s"' % key not in html:
            print("× 少了 %s 这一科的横条" % name)
            return 1
    subprocess_rc = os.system(
        "cd %s && python3 scripts/gen_sitemap.py" % ROOT)
    return 0 if subprocess_rc == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
