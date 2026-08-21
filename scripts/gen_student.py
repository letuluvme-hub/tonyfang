#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""错题管家：从 data/students/<编号>.json 生成学生私有错题页 /s/<token>/。

一个订户一个 JSON，脚本给他生成一张私有页：
  · 顶部薄弱点图谱（考纲模块 × 知识点的彩色格子，红=还没过 / 黄=过了一次 / 绿=过两次）
  · 本周重练任务（3~5 道，周三发链接给孩子）
  · 全部错题按试卷分组，可展开看分步解析和老师点评
  · 红格子点进去跳公共题库对应知识点（部分 A 是部分 B 的弹药库）

页面用 noindex + 长随机 token 的 unlisted 模式，不在站内任何地方出链。

隐私：学生 JSON 只写编号/昵称，不写真名与学校全名。仓库当前为私有；若转公开，
data/students/ 必须先迁走（私有仓库或 Cloudflare KV）。

  python3 scripts/gen_student.py            # 生成全部学生
  python3 scripts/gen_student.py demo       # 只生成一个
"""
import glob
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SDIR = os.path.join(ROOT, "data", "students")
BASE = "https://fangtuo.top"
WX = "15900858511"

MODULES = ["数与运算", "方程与代数", "函数与分析", "图形与几何", "数据整理与概率统计"]

# 考纲模块 → 公共题库知识点 slug（红格子点进去练哪一页）
TOPIC_OF_TAG = {
    "二次函数": "functions", "一次函数": "functions", "反比例函数": "functions",
    "k 的几何意义": "functions", "最值": "functions", "图像与系数": "functions",
    "动点": "functions",
    "相似三角形": "similarity", "判定": "similarity", "面积比": "similarity",
    "锐角三角比": "trigonometry", "解直角三角形": "trigonometry",
    "一元二次方程": "algebra", "判别式": "algebra", "韦达定理": "algebra",
    "分式方程": "algebra", "增根": "algebra",
    "待定系数法": "functions",
    "方差": "statistics", "概率": "statistics",
}

CAUSE_NAME = {
    "concept": "概念不清", "method": "方法没选对",
    "calc": "计算失误", "reading": "审题",
}
CAUSE_COLOR = {
    "concept": "#B5442E", "method": "#A8763E",
    "calc": "#7A6BA8", "reading": "#2E7D5B",
}


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def state_of(w):
    """一道错题的掌握状态：过两次算稳，过一次算半会，没过就是还欠着。"""
    n = len(w.get("passed", []))
    return 2 if n >= 2 else (1 if n == 1 else 0)


def build_map(stu):
    """薄弱点图谱：按考纲模块分组的知识点格子。"""
    by_mod = {}
    for w in stu["wrong"]:
        mod = by_mod.setdefault(w["module"], {})
        for tag in w["tags"]:
            cell = mod.setdefault(tag, {"total": 0, "passed": 0, "causes": {}})
            cell["total"] += 1
            if state_of(w) == 2:
                cell["passed"] += 1
            c = w.get("cause")
            if c:
                cell["causes"][c] = cell["causes"].get(c, 0) + 1

    rows = []
    for mod in MODULES:
        if mod not in by_mod:
            continue
        cells = []
        for tag, d in sorted(by_mod[mod].items(), key=lambda kv: -kv[1]["total"]):
            done = d["passed"] >= d["total"]
            half = d["passed"] > 0 and not done
            bg = "#E8F0EB" if done else ("#FBF3E3" if half else "#F7E7E2")
            bd = "#2E7D5B" if done else ("#A8763E" if half else "#B5442E")
            slug = TOPIC_OF_TAG.get(tag)
            inner = (
                '<div style="font-size:12.5px;font-weight:700;line-height:1.4;">%s</div>'
                '<div style="font-size:10.5px;color:#8B8578;margin-top:3px;">%d/%d 已过</div>'
                % (esc(tag), d["passed"], d["total"]))
            style = ("display:block;background:%s;border:1px solid %s;border-radius:8px;"
                     "padding:9px 10px;" % (bg, bd))
            if slug and not done:
                cells.append('<a href="/math/%s/" style="%s">%s</a>' % (slug, style, inner))
            else:
                cells.append('<div style="%s">%s</div>' % (style, inner))
        rows.append(
            '<div style="margin-bottom:14px;">'
            '<div style="font-size:11.5px;color:#8B8578;letter-spacing:1px;margin-bottom:7px;">%s</div>'
            '<div style="display:grid;grid-template-columns:1fr 1fr;gap:7px;">%s</div></div>'
            % (esc(mod), "".join(cells)))
    return "".join(rows)


def build_causes(stu):
    """错因分布：图谱的第二个维度，学习机给不出来的那一维。"""
    counts = {}
    for w in stu["wrong"]:
        c = w.get("cause")
        if c:
            counts[c] = counts.get(c, 0) + 1
    total = sum(counts.values()) or 1
    bars = []
    for c, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        pct = round(n / total * 100)
        bars.append(
            '<div style="display:flex;align-items:center;gap:9px;margin-bottom:7px;font-size:12.5px;">'
            '<span style="width:62px;color:#6E6A62;">%s</span>'
            '<span style="flex:1;height:8px;background:#ECE8DF;border-radius:99px;overflow:hidden;">'
            '<span style="display:block;height:100%%;width:%d%%;background:%s;"></span></span>'
            '<span style="width:30px;text-align:right;color:#8B8578;">%d</span></div>'
            % (CAUSE_NAME.get(c, c), pct, CAUSE_COLOR.get(c, "#8B8578"), n))
    return "".join(bars)


def q_card(w, idx, highlight=False):
    st = state_of(w)
    mark = ["还欠着", "过了一次", "已过关"][st]
    mark_color = ["#B5442E", "#A8763E", "#2E7D5B"][st]
    steps = "".join('<p style="margin:0 0 7px;">%s</p>' % esc(s) for s in w["analysis"])
    cause = w.get("cause")
    cause_chip = ""
    if cause:
        cause_chip = ('<span style="font-size:10.5px;color:%s;border:1px solid %s;'
                      'padding:2px 8px;border-radius:999px;margin-left:6px;">%s</span>'
                      % (CAUSE_COLOR.get(cause, "#8B8578"),
                         CAUSE_COLOR.get(cause, "#DCC9AE"), CAUSE_NAME.get(cause, cause)))
    border = "#B5442E" if highlight else "#ECE8DF"
    return """
<div style="background:#FFFFFF;border:1px solid %s;border-left:3px solid %s;border-radius:10px;padding:15px;margin:0 0 12px;">
  <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px;">
    <span style="font-family:monospace;font-size:10.5px;color:#A8763E;letter-spacing:1px;">%s%s</span>
    <span style="font-size:10.5px;color:%s;font-weight:700;">%s</span>
  </div>
  <div style="font-size:14px;color:#3F3D36;line-height:1.8;">%s</div>
  <div style="font-size:11.5px;color:#B0A99B;margin-top:8px;">%s</div>
  <details style="margin-top:10px;">
    <summary style="font-size:13px;color:#A8763E;font-weight:700;cursor:pointer;padding:5px 0;">看解析和点评 ▾</summary>
    <div style="background:#F5EDE2;border-radius:8px;padding:13px;margin-top:6px;font-size:13px;color:#4A473F;line-height:1.85;">%s
      <div style="margin-top:10px;padding-top:10px;border-top:1px dashed #DCC9AE;font-size:12.5px;color:#6E6A62;"><b>方老师：</b>%s</div>
    </div>
  </details>
</div>""" % (border, mark_color, esc(w["id"]), cause_chip, mark_color, mark,
             esc(w["stem"]), esc(" · ".join(w["tags"])), steps, esc(w.get("comment", "")))


def build_page(stu):
    total = len(stu["wrong"])
    passed = sum(1 for w in stu["wrong"] if state_of(w) == 2)
    week = stu.get("week", {})
    assigned = [w for w in stu["wrong"] if w["id"] in week.get("assigned", [])]

    weekly = ""
    if assigned:
        weekly = """
  <div style="padding:4px 22px 8px;">
    <div style="background:#26251F;border-radius:12px;padding:17px;">
      <div style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:17px;font-weight:900;color:#FAF9F6;margin-bottom:5px;">本周重练（%d 道）</div>
      <div style="font-size:12.5px;color:#CFCABD;line-height:1.8;">%s</div>
    </div>
  </div>
  <div style="padding:12px 22px 0;">%s</div>""" % (
            len(assigned), esc(week.get("note", "")),
            "".join(q_card(w, i, highlight=True) for i, w in enumerate(assigned)))

    papers = "".join(
        '<div style="display:flex;justify-content:space-between;font-size:12.5px;'
        'color:#6E6A62;padding:7px 0;border-bottom:1px solid #F0EDE5;">'
        '<span>%s</span><span style="color:#B0A99B;">%s · %d 道</span></div>'
        % (esc(p["name"]), esc(p["date"]), p["wrong"])
        for p in stu.get("papers", []))

    by_paper = {}
    for w in stu["wrong"]:
        by_paper.setdefault(w["from"], []).append(w)
    groups = []
    for name in sorted(by_paper, reverse=True):
        groups.append(
            '<h2 style="font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;'
            'font-size:16px;font-weight:900;margin:24px 0 11px;">%s<span '
            'style="font-size:12px;color:#B0A99B;font-weight:400;">　%d 道</span></h2>%s'
            % (esc(name), len(by_paper[name]),
               "".join(q_card(w, i) for i, w in enumerate(by_paper[name]))))

    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<link rel="icon" href="data:image/svg+xml,%%3Csvg xmlns=%%27http://www.w3.org/2000/svg%%27 viewBox=%%270 0 100 100%%27%%3E%%3Crect width=%%27100%%27 height=%%27100%%27 fill=%%27%%23B5442E%%27/%%3E%%3Ctext x=%%2750%%27 y=%%2774%%27 font-size=%%2764%%27 text-anchor=%%27middle%%27 fill=%%27%%23FAF9F6%%27 font-family=%%27serif%%27 font-weight=%%27900%%27%%3E拓%%3C/text%%3E%%3C/svg%%3E">
<title>%(nick)s的错题本 — 方拓 · 错题管家</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@600;700;900&display=swap" rel="stylesheet" media="print" onload="this.media='all'">
<style>
html{scroll-behavior:smooth;}
body{margin:0;background:#E5E2DA;-webkit-font-smoothing:antialiased;}
a{color:#26251F;text-decoration:none;}
@media(min-width:480px){body>div:first-of-type{min-height:100vh;box-shadow:0 12px 48px rgba(38,37,31,0.14);}}
</style>
</head>
<body>
<div style="width:100%%;max-width:375px;margin:0 auto;background:#FAF9F6;color:#26251F;font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;font-size:16px;line-height:1.7;">

  <div style="display:flex;align-items:center;justify-content:space-between;padding:14px 22px;background:rgba(250,249,246,0.97);position:sticky;top:0;z-index:10;">
    <div style="display:flex;align-items:center;gap:8px;">
      <div style="width:26px;height:26px;background:#B5442E;color:#FAF9F6;font-family:'Noto Serif SC',serif;font-size:15px;font-weight:900;display:flex;align-items:center;justify-content:center;">拓</div>
      <span style="font-family:'Noto Serif SC',serif;font-size:15px;font-weight:700;letter-spacing:1px;">错题管家</span>
    </div>
    <span style="font-size:12px;color:#B0A99B;">%(nick)s · %(grade)s</span>
  </div>

  <div style="padding:22px 22px 6px;">
    <h1 style="margin:0 0 6px;font-family:'Noto Serif SC',serif;font-size:23px;font-weight:900;">%(nick)s的错题本</h1>
    <div style="font-size:13px;color:#6E6A62;line-height:1.8;">收录 <b>%(total)d</b> 道，已过关 <b>%(passed)d</b> 道　·　自 %(since)s 起</div>
  </div>
%(weekly)s
  <!-- 题库战力：读的是同域 localStorage，所以只有孩子自己这台设备上有数。
       家长在自己手机上打开看不到，这一点必须写在脸上，不能让人误以为没练。 -->
  <div id="ft-power-box" hidden style="padding:18px 22px 0;">
    <div style="border:1px solid #E0DCD1;background:#FFFFFF;padding:15px 16px;">
      <div style="display:flex;align-items:flex-end;justify-content:space-between;gap:12px;">
        <div>
          <div style="font-size:12px;color:#8B8578;margin-bottom:2px;">题库战力</div>
          <div style="display:flex;align-items:baseline;gap:7px;">
            <div id="ft-power-score" style="font-family:'Noto Serif SC',serif;font-size:36px;font-weight:900;color:#26251F;line-height:1;"></div>
            <div style="font-family:ui-monospace,Menlo,monospace;font-size:12px;color:#8B8578;">/ 1000</div>
          </div>
        </div>
        <div style="text-align:right;padding-bottom:3px;">
          <div id="ft-power-rank" style="font-size:14px;font-weight:700;color:#26251F;"></div>
          <div id="ft-power-tested" style="font-size:11px;color:#8B8578;margin-top:2px;"></div>
        </div>
      </div>
      <div style="margin-top:11px;height:7px;background:#ECE8DF;border-radius:4px;overflow:hidden;">
        <div id="ft-power-bar" style="width:0;height:7px;background:#26251F;"></div>
      </div>
      <div style="font-size:11.5px;color:#A9A296;line-height:1.7;margin-top:9px;">这是<b>这台设备</b>上在公共题库里做题攒下的分。换台手机打开这一页看不到，下面的错题图谱不受影响。</div>
    </div>
  </div>

  <div style="padding:18px 22px 0;">
    <h2 style="font-family:'Noto Serif SC',serif;font-size:17px;font-weight:900;margin:0 0 4px;">薄弱点图谱</h2>
    <div style="font-size:12px;color:#8B8578;margin-bottom:13px;line-height:1.7;">红色是还没过关的知识点，<b>点开就是对应的练习题</b>；两次重做都通过才变绿。</div>
%(map)s
    <div style="background:#F5EDE2;border:1px solid #E4D8C4;border-radius:10px;padding:14px;margin-top:4px;">
      <div style="font-size:13px;font-weight:700;margin-bottom:10px;">错因分布</div>
%(causes)s
      <div style="font-size:11.5px;color:#8B8578;margin-top:9px;line-height:1.7;">同样是做错，概念不清要重学，计算失误要改习惯——分开看才知道该补哪里。</div>
    </div>
  </div>

  <div style="padding:20px 22px 0;">
    <h2 style="font-family:'Noto Serif SC',serif;font-size:17px;font-weight:900;margin:0 0 8px;">收到的卷子</h2>
%(papers)s
  </div>

  <div style="padding:8px 22px 0;">
    <h2 style="font-family:'Noto Serif SC',serif;font-size:17px;font-weight:900;margin:22px 0 4px;">全部错题</h2>
%(groups)s
  </div>

  <div style="background:#26251F;padding:28px 22px;text-align:center;margin-top:24px;">
    <div style="font-family:'Noto Serif SC',serif;font-size:17px;font-weight:900;color:#FAF9F6;margin-bottom:6px;">这周做完了，发给方老师</div>
    <div style="font-size:12.5px;color:#A9A296;line-height:1.8;">把重练的过程拍给我，我看步骤不看答案。<br>微信 %(wx)s</div>
  </div>

  <div style="padding:16px 22px 30px;background:#F3F1EA;font-size:11.5px;color:#A9A296;line-height:1.7;">
    这是 %(nick)s 的专属页面，链接请不要外传。<br>© 2026 方拓个人工作室 · 错题管家
  </div>
</div>
<script src="/assets/power-table.js" defer></script>
<script src="/assets/power.js" defer></script>
<script>
document.addEventListener('DOMContentLoaded', function () {
  if (!window.__ftPower) { return; }
  var p = window.__ftPower.compute();
  if (!p || !p.enough) { return; }       // 没做够题就整块不出现，不摆一个空槽
  document.getElementById('ft-power-box').removeAttribute('hidden');
  document.getElementById('ft-power-score').textContent = p.score;
  document.getElementById('ft-power-rank').textContent = p.rank.name;
  document.getElementById('ft-power-tested').textContent = '已测 ' + p.tested + ' / ' + p.total;
  document.getElementById('ft-power-bar').style.width = (p.score / 10) + '%%';
});
</script>
</body>
</html>
""" % {
        "nick": esc(stu["nick"]), "grade": esc(stu.get("grade", "")),
        "total": total, "passed": passed, "since": esc(stu.get("since", "")),
        "weekly": weekly, "map": build_map(stu), "causes": build_causes(stu),
        "papers": papers, "groups": "".join(groups), "wx": WX,
    }


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    files = sorted(glob.glob(os.path.join(SDIR, "*.json")))
    if not files:
        print("data/students/ 下没有学生数据")
        return 1
    n = 0
    for path in files:
        stu = json.load(io.open(path, encoding="utf-8"))
        if only and stu["id"] != only:
            continue
        out = os.path.join(ROOT, "s", stu["token"], "index.html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        io.open(out, "w", encoding="utf-8").write(build_page(stu))
        wk = len(stu.get("week", {}).get("assigned", []))
        print("%-10s → /s/%s/　错题 %d 道，本周重练 %d 道"
              % (stu["nick"], stu["token"], len(stu["wrong"]), wk))
        n += 1
    print("\n共生成 %d 个学生页。注意：页面 noindex 且不出链，靠 token 保护，别把链接贴到公开处。" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
