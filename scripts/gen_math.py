#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 data/questions/*.json 生成 /math/ 下的全部练习页，并自查题库数据。

生成（都是派生内容，不要手改，改题请改 data/questions/*.json）：
  math/index.html              App 首页：考纲知识图谱 + 进度 + 诊断卷入口
  math/<topic>/index.html      11 个知识点练习页（题干静态渲染保 SEO，交互由 practice.js 增强）
  math/review/index.html       错题本（读 localStorage）
  math/diagnostic/index.html   诊断卷（固定卷）+ 薄弱点报告。题目取自同一批题库，
                               知识点页做过的直接算进报告，不用再做第二遍

跑完会自查：id 全局唯一、fill 必有 accept、choice 必有 options、每知识点难度分布，
有问题列出来并以非 0 退出。

  python3 scripts/gen_math.py
"""
import glob
import io
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://fangtuo.top"
QDIR = os.path.join(ROOT, "data", "questions")
OUTDIR = os.path.join(ROOT, "math")

# 考纲模块顺序（决定首页分组与诊断报告的排列）
MODULES = ["数与运算", "方程与代数", "函数与分析", "图形与几何", "数据整理与概率统计"]

WX = "15900858511"
DIFF_NAME = {1: "基础", 2: "中档", 3: "压轴"}


def read(p):
    return io.open(p, encoding="utf-8").read()


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    io.open(p, "w", encoding="utf-8").write(s)


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def attr_json(obj):
    """把列表放进 HTML 属性里，交给 practice.js 解析。"""
    return esc(json.dumps(obj, ensure_ascii=False))


def plain(s):
    return re.sub(r"<[^>]+>", "", s).replace("&nbsp;", " ").strip()


def load_topics():
    topics = []
    for path in sorted(glob.glob(os.path.join(QDIR, "*.json"))):
        t = json.load(io.open(path, encoding="utf-8"))
        for q in t["questions"]:
            q["_topic"] = t["topic"]      # 题目卡片要用，落到 data-topic
            q["_module"] = t["module"]
        topics.append(t)
    topics.sort(key=lambda t: (MODULES.index(t["module"]) if t["module"] in MODULES else 99,
                               t["topic"]))
    return topics


# ——————————————————————— 页面骨架 ———————————————————————

# 试点部署用：FT_PILOT=1 时给 /math/ 全部页面加 noindex，
# 线上已经有一套 /lianxi/ 练习页，试点期间不参与收录、不抢排名。
PILOT = os.environ.get("FT_PILOT") == "1"


def head(title, desc, canon, depth, extra=""):
    up = "../" * depth
    if PILOT and "robots" not in extra:
        extra = '<meta name="robots" content="noindex,follow">\n' + extra
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<link rel="canonical" href="{canon}">
<meta property="og:url" content="{canon}">
<meta property="og:site_name" content="方拓个人工作室">
<meta property="og:locale" content="zh_CN">
<meta property="og:image" content="{base}/assets/og-cover.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="author" content="方拓">
<meta name="theme-color" content="#FAF9F6">
<meta name="format-detection" content="telephone=no">
<link rel="apple-touch-icon" href="{up}assets/apple-touch-icon.png">
{extra}<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@600;700;900&display=swap" rel="stylesheet" media="print" onload="this.media='all'">
<noscript><link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@600;700;900&display=swap" rel="stylesheet"></noscript>
<style>
html{{scroll-behavior:smooth;}}
body{{margin:0;background:#E5E2DA;-webkit-font-smoothing:antialiased;-webkit-text-size-adjust:100%;text-size-adjust:100%;}}
a{{color:#26251F;text-decoration:none;}}
a:hover{{color:#B5442E;}}
button:disabled{{cursor:default;opacity:.85;}}
@media(min-width:480px){{body{{padding:0;}}body>div:first-of-type{{min-height:100vh;box-shadow:0 12px 48px rgba(38,37,31,0.14);}}}}
</style>
</head>
""".format(title=esc(title), desc=esc(desc), canon=canon, base=BASE, up=up, extra=extra)


def body_open(body_attr=""):
    return """<body{attr}>
<div style="width:100%;max-width:375px;margin:0 auto;background:#FAF9F6;color:#26251F;font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;font-size:16px;line-height:1.7;">

  <div style="display:flex;align-items:center;justify-content:space-between;padding:14px 22px;background:rgba(250,249,246,0.97);position:sticky;top:0;z-index:10;">
    <a href="/" style="display:flex;align-items:center;gap:8px;">
      <div style="width:26px;height:26px;background:#B5442E;color:#FAF9F6;font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:15px;font-weight:900;display:flex;align-items:center;justify-content:center;">拓</div>
      <span style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:17px;font-weight:700;letter-spacing:2px;">方拓</span>
    </a>
    <a href="#wechat" data-cta="nav" style="font-size:13px;background:#26251F;color:#FAF9F6;padding:7px 14px;border-radius:999px;">免费咨询</a>
  </div>
""".format(attr=body_attr)


# 主线三项加一个参考出口。四个 .shell 页面（index / zhongkao / tutoring /
# blog）里是同一份名单，但那边用 assets/shell.css 的 .sitenav 类；这个外壳
# 不发 shell.css，所以样式写在行内。**改名单要两处一起改。**
NAV = [
    ("tiku", "题库", "/math/"),
    ("diag", "诊断", "/math/diagnostic/"),
    ("kanban", "我的看板", "/kanban/"),
    ("cankao", "参考", "/#cankao"),
]

_NAV_ITEM = ('font-size:13px;line-height:1;padding:7px 10px;border:1px solid '
             '#E6E2D8;border-radius:999px;background:#FFFFFF;color:#6E6A62;'
             'white-space:nowrap;flex-shrink:0;')
_NAV_CUR = ('font-size:13px;line-height:1;padding:7px 10px;border:1px solid '
            '#DCC9AE;border-radius:999px;background:#F5EDE2;color:#A8763E;'
            'font-weight:700;white-space:nowrap;flex-shrink:0;')


def sitenav(current, depth=1):
    """站内导航条。current 是 NAV 里的 key，没有匹配项就整条都是链接。"""
    items = []
    for key, label, href in NAV:
        if key == current:
            items.append('<span aria-current="page" style="%s">%s</span>'
                         % (_NAV_CUR, label))
        else:
            items.append('<a href="%s" style="%s">%s</a>' % (href, _NAV_ITEM, label))
    return ('\n  <div style="padding:10px 22px 2px;">\n'
            '    <nav aria-label="站内导航" style="display:flex;gap:5px;'
            'overflow-x:auto;-webkit-overflow-scrolling:touch;">\n      '
            + "\n      ".join(items) + "\n    </nav>\n  </div>\n")


def tail(depth, title, sub):
    up = "../" * depth
    return """
  <div id="wechat" style="scroll-margin-top:64px;background:#26251F;padding:34px 22px;text-align:center;position:relative;overflow:hidden;margin-top:28px;">
    <div style="position:relative;">
      <div style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:20px;font-weight:900;color:#FAF9F6;margin-bottom:6px;">{title}</div>
      <div style="font-size:13px;color:#A9A296;margin-bottom:18px;">{sub}</div>
      <div style="width:126px;margin:0 auto 12px;"><img src="{up}assets/wechat-qr.png" alt="微信二维码" loading="lazy" decoding="async" style="display:block;width:126px;height:126px;border-radius:8px;background:#FAF9F6;"></div>
      <div style="font-size:13px;color:#CFCABD;margin-bottom:6px;">微信号：<span style="color:#FAF9F6;font-weight:700;letter-spacing:1px;">{wx}</span>（同手机号）<button class="copy-wx" style="margin-left:8px;font-size:11.5px;font-family:inherit;background:transparent;border:1px solid #6E6A62;color:#CFCABD;padding:2px 10px;border-radius:999px;cursor:pointer;">复制</button></div>
      <div style="font-size:12.5px;color:#CFCABD;">1{wx}@163.com</div>
    </div>
  </div>

  <div style="padding:20px 22px 32px;background:#F3F1EA;">
    <div style="display:flex;gap:18px;flex-wrap:wrap;margin-bottom:12px;font-size:13.5px;">
      <a href="/math/" style="color:#6E6A62;">数学练习</a>
      <a href="/" style="color:#6E6A62;">首页</a>
      <a href="/blog/" style="color:#6E6A62;">实操笔记</a>
      <a href="/tutoring" style="color:#6E6A62;">初中辅导</a>
      <a href="/thesis" style="color:#6E6A62;">论文指导</a>
    </div>
    <div style="font-size:12px;color:#A9A296;">© 2026 方拓个人工作室</div>
  </div>
</div>

<script>
(function () {{
  document.querySelectorAll('.copy-wx').forEach(function (b) {{
    b.addEventListener('click', function () {{
      var t = '{wx}';
      function done() {{ b.textContent = '已复制'; setTimeout(function () {{ b.textContent = '复制'; }}, 1500); }}
      function fallback() {{
        var i = document.createElement('input');
        i.value = t; i.setAttribute('readonly', ''); document.body.appendChild(i); i.select(); i.setSelectionRange(0, t.length);
        try {{ document.execCommand('copy'); done(); }} catch (e) {{}}
        document.body.removeChild(i);
      }}
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(t).then(done, fallback);
      }} else {{ fallback(); }}
    }});
  }});
}})();
</script>
<script src="{up}assets/analytics.js" defer></script>
<script src="{up}assets/power-table.js" defer></script>
<script src="{up}assets/power.js" defer></script>
<script src="{up}assets/math-practice.js" defer></script>
<script src="{up}assets/contact.js" defer></script>
<script src="{up}assets/cta-bar.js" defer></script>
</body>
</html>
""".format(up=up, wx=WX, title=title, sub=sub)


# ——————————————————————— 讲在哪 ———————————————————————
# 讲在 /lianxi/，题在这里。配对写在 data/practice.json 的 tiku 字段一处，
# 正向（学完去测）由 gen_practice.py 渲染，反向（先看讲）读同一份注册表。
# 一个知识点可能有不止一份讲（几何下面挂着全等三角形和圆与切线两份）。

def learn_pages():
    """知识点 slug -> [{slug, navTitle, point}]，按注册表顺序。"""
    reg = os.path.join(ROOT, "data", "practice.json")
    if not os.path.exists(reg):
        return {}
    items = json.loads(read(reg)).get("items", [])
    out = {}
    for it in items:
        ref = it.get("tiku")
        if not ref:
            continue
        out.setdefault(ref["topic"], []).append(
            {"slug": it["slug"], "navTitle": it.get("navTitle") or it["title"],
             "point": it.get("point", "")})
    return out


def learn_card(mine):
    """知识点页顶上那张「先看讲」卡。没有对应材料的知识点不出这张卡。"""
    if not mine:
        return ""
    rows = []
    for k, m in enumerate(mine):
        top = "border-top:1px solid #E4D8C4;" if k else ""
        rows.append(
            '<a href="/lianxi/%s.html" data-cta="tiku-lianxi" style="display:flex;gap:10px;'
            'align-items:baseline;padding:9px 0;%s">'
            '<span style="flex:1;min-width:0;font-size:14px;font-weight:700;color:#26251F;">%s</span>'
            '<span style="flex-shrink:0;color:#B0A99B;font-size:13px;">→</span></a>'
            % (esc(m["slug"]), top, esc(m["point"] or m["navTitle"])))
    return """
    <div style="background:#FFFFFF;border:1px solid #DCC9AE;border-radius:10px;padding:14px 16px;margin:0 0 14px;">
      <div style="font-family:monospace;font-size:10.5px;letter-spacing:2px;color:#A8763E;margin-bottom:2px;">还没学过？先看这里</div>
      <div style="font-size:12.5px;color:#6E6A62;line-height:1.7;margin-bottom:4px;">考点回顾、例题的分步解答和易错点都在讲的那页，看完再回来做题。</div>
{rows}
    </div>""".format(rows="\n".join("      " + r for r in rows))


# ——————————————————————— 题目卡片 ———————————————————————

def question_card(q, seq):
    """题干与解析静态渲染（无 JS 也完整可读），交互属性交给 practice.js。"""
    attrs = [
        'class="ft-q"',
        # 错题本那边的链接是 <原题页>#<qid>，题卡得有这个 id 才跳得过去。
        # 跳过去之后 math-practice.js 会把这道直接切回作答态，不用再点一次「重做」。
        'id="%s"' % esc(q["id"]),
        'data-qid="%s"' % esc(q["id"]),
        'data-type="%s"' % esc(q["type"]),
        'data-topic="%s"' % esc(q["_topic"]),
        'data-diff="%d"' % q["difficulty"],
        'data-tags="%s"' % esc(",".join(q.get("tags", []))),
    ]
    if q["type"] == "fill":
        attrs.append('data-answer="%s"' % esc(q.get("answer", "")))
        attrs.append("data-accept='%s'" % attr_json(q.get("accept", [])))
    elif q["type"] == "choice":
        attrs.append('data-answer="%s"' % esc(q.get("answer", "")))
        attrs.append("data-options='%s'" % attr_json(q.get("options", [])))
    elif q["type"] == "solve" and q.get("check"):
        # 解答题也能客观判的那部分：一问一个空，形状跟 /lianxi/ 的例题一样。
        # 证明题、要讲道理的问答不要加 check，机器判不了，硬判把对的判成错更糟。
        attrs.append("data-check='%s'" % attr_json(q["check"]))
        if q.get("checkTip"):
            attrs.append('data-check-tip="%s"' % esc(q["checkTip"]))

    steps = "".join(
        '<p style="margin:0 0 7px;">%s</p>' % s for s in q.get("analysis", []))
    badge = "%s·%s" % (DIFF_NAME.get(q["difficulty"], ""), "填空" if q["type"] == "fill"
                            else ("选择" if q["type"] == "choice" else "解答"))

    return """
<div {attrs} style="background:#FFFFFF;border:1px solid #ECE8DF;border-radius:12px;padding:16px;margin:0 0 16px;scroll-margin-top:108px;">
  <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:9px;">
    <span style="font-family:monospace;font-size:11px;color:#A8763E;letter-spacing:2px;">第 {seq} 题</span>
    <span style="font-size:10.5px;color:#B0A99B;letter-spacing:1px;">{badge}<span class="ft-worth"></span></span>
  </div>
  <div class="ft-stem" style="font-size:14.5px;color:#3F3D36;line-height:1.85;">{stem}</div>
  <details style="margin-top:12px;">
    <summary style="font-size:13.5px;color:#A8763E;font-weight:700;cursor:pointer;padding:6px 0;">点击查看解题过程 ▾</summary>
    <div style="background:#F5EDE2;border-radius:8px;padding:14px;margin-top:6px;font-size:13.5px;color:#4A473F;line-height:1.9;">{steps}</div>
  </details>
</div>""".format(attrs=" ".join(attrs), seq=seq, badge=badge, stem=q["stem"], steps=steps)


# ——————————————————————— 知识点练习页 ———————————————————————

def topic_jsonld(t):
    qs = []
    for q in t["questions"][:8]:
        qs.append({
            "@type": "Question",
            "name": plain(q["stem"])[:180],
            "acceptedAnswer": {
                "@type": "Answer",
                "text": plain(" ".join(q.get("analysis", []))[:400]),
            },
        })
    data = {
        "@context": "https://schema.org",
        "@type": "Quiz",
        "name": "上海中考数学练习：" + t["title"],
        "about": {"@type": "Thing", "name": t["module"]},
        "educationalLevel": "初中",
        "inLanguage": "zh-CN",
        "url": "%s/math/%s/" % (BASE, t["topic"]),
        "hasPart": qs,
    }
    return '<script type="application/ld+json">%s</script>\n' % json.dumps(
        data, ensure_ascii=False, separators=(",", ":"))


def build_topic_page(t, prev_t, next_t, learn=None):
    title = "上海中考数学练习：%s — 方拓工作室" % t["title"]
    desc = "%s。%d 道例题逐题练，每题附分步解析，可在线作答并自动收集错题。免费、无需注册。" % (
        t["desc"], len(t["questions"]))
    canon = "%s/math/%s/" % (BASE, t["topic"])

    cards, seq = [], 0
    last_diff = None
    for q in sorted(t["questions"], key=lambda x: (x["difficulty"], x["id"])):
        if q["difficulty"] != last_diff:
            last_diff = q["difficulty"]
            cards.append(
                '\n<h2 style="font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;'
                'font-size:18px;font-weight:900;margin:26px 0 12px;">%s题</h2>'
                % DIFF_NAME.get(q["difficulty"], ""))
        seq += 1
        cards.append(question_card(q, seq))

    nav = []
    if prev_t:
        nav.append('<a href="/math/%s/" style="font-size:13px;color:#6E6A62;">← %s</a>'
                   % (prev_t["topic"], prev_t["title"]))
    else:
        nav.append("<span></span>")
    if next_t:
        nav.append('<a href="/math/%s/" style="font-size:13px;color:#6E6A62;">%s →</a>'
                   % (next_t["topic"], next_t["title"]))
    else:
        nav.append("<span></span>")

    tags = sorted({tg for q in t["questions"] for tg in q.get("tags", [])})
    chips = "".join(
        '<span style="display:inline-block;font-size:11.5px;color:#A8763E;border:1px solid #DCC9AE;'
        'padding:3px 10px;border-radius:999px;margin:0 6px 6px 0;background:#FAF9F6;">%s</span>' % esc(x)
        for x in tags)

    html = head(title, desc, canon, 2, extra=topic_jsonld(t))
    html += body_open(' data-topic-title="%s"' % esc(t["title"]))
    html += sitenav("tiku", 2)
    html += """
  <div style="padding:24px 22px 8px;">
    <a href="/math/" style="font-size:12.5px;color:#8B8578;">← 数学练习</a>
    <div style="margin:14px 0 10px;"><span style="display:inline-block;font-family:monospace;font-size:11px;color:#A8763E;letter-spacing:2px;border:1px solid #DCC9AE;padding:3px 10px;border-radius:999px;background:#FAF9F6;">{module}</span></div>
    <h1 style="margin:0 0 8px;font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:25px;line-height:1.45;font-weight:900;">{title}</h1>
    <div style="font-size:13.5px;color:#6E6A62;margin-bottom:12px;">{desc}</div>
    <div style="margin-bottom:6px;">{chips}</div>
  </div>

  <div class="ft-questions" style="padding:0 22px 8px;">
{learn}
    <div style="background:#F5EDE2;border:1px solid #E4D8C4;border-radius:10px;padding:12px 14px;margin:0 0 18px;font-size:13px;color:#6E6A62;line-height:1.75;">
      先自己做，再对答案。做错的题会自动进<a href="/math/review/" style="color:#A8763E;font-weight:700;">错题本</a>，过几天回来重做一遍。
    </div>
{cards}
  </div>

  <div style="display:flex;justify-content:space-between;padding:10px 22px 4px;">{nav}</div>
""".format(module=esc(t["module"]), title=esc(t["title"]), desc=esc(t["desc"]),
           chips=chips, cards="".join(cards), nav="".join(nav),
           learn=learn_card((learn or {}).get(t["topic"], [])))
    html += tail(2, "%s这块还没摸透？" % t["title"],
                 "带上最近的卷子，免费帮你看一次丢分点")
    return html


# ——————————————————————— App 首页 ———————————————————————

def build_index(topics, diag_ids):
    diag_n = len(diag_ids)
    total = sum(len(t["questions"]) for t in topics)
    title = "上海中考数学练习 — 按考纲逐个知识点练透｜方拓工作室"
    desc = ("按上海中考考纲组织的数学练习："
            "%d 个知识点、%d 道例题，每题附分步解析，"
            "做错自动进错题本。免费、无需注册。" % (len(topics), total))
    canon = BASE + "/math/"

    groups = []
    for mod in MODULES:
        ts = [t for t in topics if t["module"] == mod]
        if not ts:
            continue
        cards = []
        for t in ts:
            n = len(t["questions"])
            cards.append("""
      <a href="/math/{slug}/" class="ft-topic" data-topic="{slug}" style="display:block;background:#FFFFFF;border:1px solid #ECE8DF;border-radius:12px;padding:14px 16px;margin-bottom:10px;">
        <div style="display:flex;justify-content:space-between;align-items:baseline;">
          <span style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:16.5px;font-weight:700;">{title}</span>
          <span class="ft-topic-prog" style="font-family:monospace;font-size:11px;color:#B0A99B;">{n} 题</span>
        </div>
        <div style="font-size:12.5px;color:#8B8578;margin-top:4px;line-height:1.6;">{desc}</div>
        <div class="ft-topic-bar" style="height:4px;background:#ECE8DF;border-radius:99px;margin-top:10px;overflow:hidden;"><span style="display:block;height:100%;width:0;background:#A8763E;"></span></div>
      </a>""".format(slug=t["topic"], title=esc(t["title"]), desc=esc(t["desc"]), n=n))
        groups.append("""
    <h2 style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:17px;font-weight:900;margin:24px 0 12px;">{mod}</h2>
{cards}""".format(mod=esc(mod), cards="".join(cards)))

    jsonld = {
        "@context": "https://schema.org",
        "@type": "Course",
        "name": "上海中考数学逐知识点练习",
        "description": plain(desc),
        "inLanguage": "zh-CN",
        "url": canon,
        "provider": {"@type": "Person", "name": "方拓", "url": BASE + "/"},
        "hasCourseInstance": {
            "@type": "CourseInstance",
            "courseMode": "online",
            "courseWorkload": "PT30M",
        },
    }
    extra = '<script type="application/ld+json">%s</script>\n' % json.dumps(
        jsonld, ensure_ascii=False, separators=(",", ":"))

    html = head(title, desc, canon, 1, extra=extra)
    html += body_open()
    html += sitenav("tiku", 1)
    html += """
  <div style="padding:26px 22px 6px;">
    <h1 style="margin:0 0 10px;font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:26px;line-height:1.45;font-weight:900;">上海中考数学<br>按考纲一个个练透</h1>
    <div style="font-size:14px;color:#6E6A62;line-height:1.8;margin-bottom:16px;">@@TOTAL@@ 道例题，每题附分步解析。做错的自动进错题本。<br><b>免费，不用注册，网页打开就能做。</b></div>

    <a href="/math/diagnostic/" class="ft-diag-cta" data-cta="diag" style="display:block;text-align:center;padding:14px;border-radius:10px;background:#B5442E;color:#FAF9F6;font-size:15px;font-weight:700;letter-spacing:1px;margin-bottom:10px;">先做 @@DIAGN@@ 题诊断卷 →</a>
    <div style="display:flex;gap:10px;">
      <a href="/math/review/" style="flex:1;text-align:center;padding:11px;border-radius:10px;border:1px solid #ECE8DF;background:#FFFFFF;font-size:13.5px;">错题本<span class="ft-wrong-count" style="color:#B5442E;font-weight:700;"></span></a>
      <a href="#继续" class="ft-resume" style="flex:1;text-align:center;padding:11px;border-radius:10px;border:1px solid #ECE8DF;background:#FFFFFF;font-size:13.5px;display:none;">继续上次</a>
    </div>
  </div>

  <div style="padding:6px 22px 8px;">
    <div class="ft-overall" style="display:none;background:#F5EDE2;border:1px solid #E4D8C4;border-radius:10px;padding:13px 15px;margin:14px 0 4px;font-size:13px;color:#6E6A62;line-height:1.8;"></div>
    <a class="ft-power-line" href="/kanban/" style="display:none;align-items:baseline;justify-content:space-between;gap:10px;border:1px solid #ECE8DF;background:#FFFFFF;border-radius:10px;padding:12px 15px;margin:8px 0 4px;"></a>
@@GROUPS@@
  </div>

  <div style="padding:8px 22px 0;">
    <div style="background:#26251F;border-radius:12px;padding:18px;color:#FAF9F6;">
      <div style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:17px;font-weight:900;margin-bottom:8px;">卷子上的错题，有人帮你管</div>
      <div style="font-size:13px;color:#CFCABD;line-height:1.8;margin-bottom:14px;">网页上做错的能自动进错题本，但孩子真正的丢分在月考、一模的卷子上。每周把卷子拍给我，我整理成错题、排重做、给你一份薄弱点图谱。</div>
      <a href="#wechat" data-cta="guanjia" style="display:block;text-align:center;padding:11px;border-radius:8px;background:#B5442E;color:#FAF9F6;font-size:14px;font-weight:700;">看看错题管家怎么做</a>
    </div>
  </div>

<script>
(function () {
  function read(k) { try { return JSON.parse(localStorage.getItem(k) || '{}'); } catch (e) { return {}; } }
  var prog = read('ft_progress'), wrong = read('ft_wrongbook');
  var totalDone = 0, totalOk = 0, lastTopic = null;
  document.querySelectorAll('.ft-topic').forEach(function (card) {
    var slug = card.getAttribute('data-topic'), t = prog[slug];
    if (!t) { return; }
    var done = Object.keys(t.done || {}).length, ok = Object.keys(t.correct || {}).length;
    var all = parseInt((card.querySelector('.ft-topic-prog').textContent || '0').trim(), 10) || 0;
    totalDone += done; totalOk += ok;
    if (done) { lastTopic = card.getAttribute('href'); }
    card.querySelector('.ft-topic-prog').textContent = done + '/' + all;
    var fill = card.querySelector('.ft-topic-bar span');
    if (all) { fill.style.width = Math.round(done / all * 100) + '%'; }
    if (all && done >= all) { fill.style.background = '#2E7D5B'; }
  });
  var wc = Object.keys(wrong).length;
  if (wc) { document.querySelectorAll('.ft-wrong-count').forEach(function (n) { n.textContent = ' ' + wc; }); }
  if (lastTopic) {
    var r = document.querySelector('.ft-resume');
    r.setAttribute('href', lastTopic); r.style.display = '';
  }
  if (totalDone) {
    var box = document.querySelector('.ft-overall');
    box.style.display = '';
    box.innerHTML = '你已经做了 <b>' + totalDone + '</b> 道，通过 <b>' + totalOk +
      '</b> 道' + (wc ? '，错题本里还有 <b>' + wc + '</b> 道等着重做。' : '。');
  }
})();
// 诊断卷的题就是下面这些知识点里的题，做过的直接算数，所以入口按钮说的是
// 「还差几题」，不是「先做 20 题」。学生不用为了看报告把做过的题再做一遍。
var FT_DIAG_IDS = @@DIAGIDS@@;
// 这一条和战力那一行都要等 power.js（defer）加载完再填，所以单独挂一次
document.addEventListener('DOMContentLoaded', function () {
  if (!window.__ftPower) { return; }
  var lg = window.__ftPower.log(), diagDone = 0;
  FT_DIAG_IDS.forEach(function (id) { if (lg[id] && lg[id].n) { diagDone++; } });
  var cta = document.querySelector('.ft-diag-cta');
  if (cta && diagDone) {
    cta.textContent = diagDone >= FT_DIAG_IDS.length
      ? '看你的诊断报告 →'
      : '诊断卷还差 ' + (FT_DIAG_IDS.length - diagDone) + ' 题 →';
  }
  var p = window.__ftPower.compute();
  if (!p || !p.tested) { return; }
  var line = document.querySelector('.ft-power-line');
  line.style.display = 'flex';
  if (p.enough) {
    window.__ftPower.snapshot(p.score);
    line.innerHTML = '<span style="font-size:13px;color:#6E6A62;">数学战力 <b style="font-size:17px;color:#26251F;">' +
      p.score + '</b> <span style="color:#8B8578;">· ' + p.rank.name + '</span></span>' +
      '<span style="font-size:12.5px;color:#B5442E;flex:none;">看板 →</span>';
  } else {
    line.innerHTML = '<span style="font-size:13px;color:#6E6A62;">已测 ' + p.tested + ' / ' + p.total +
      '，再做 ' + p.need + ' 道出第一次战力</span><span style="font-size:12.5px;color:#B5442E;flex:none;">看板 →</span>';
  }
});
</script>
""".replace("@@TOTAL@@", str(total)).replace("@@GROUPS@@", "".join(groups)) \
        .replace("@@DIAGN@@", str(diag_n)) \
        .replace("@@DIAGIDS@@", json.dumps(diag_ids, ensure_ascii=False))
    html += tail(1, "不知道先补哪块？",
                 "带上最近的卷子，30 分钟给你一份补漏顺序")
    return html


# ——————————————————————— 错题本 ———————————————————————

def build_review(learn=None):
    title = "我的错题本 — 上海中考数学练习"
    desc = "做错的题自动收在这里，随时重做。"
    html = head(title, desc, BASE + "/math/review/", 2,
                extra='<meta name="robots" content="noindex,follow">\n')
    html += body_open()
    html += sitenav("kanban", 2)
    html += """
  <div style="padding:26px 22px 8px;">
    <a href="/math/" style="font-size:12.5px;color:#8B8578;">← 数学练习</a>
    <h1 style="margin:14px 0 8px;font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:25px;font-weight:900;">我的错题本</h1>
    <div id="ft-review-sum" style="font-size:13.5px;color:#6E6A62;line-height:1.8;margin-bottom:16px;"></div>
    <div id="ft-review-list"></div>
  </div>

  <div style="padding:6px 22px 0;">
    <div style="background:#F5EDE2;border:1px solid #E4D8C4;border-radius:12px;padding:16px;">
      <div style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:16px;font-weight:900;margin-bottom:8px;">这个错题本有两个坑</div>
      <div style="font-size:13px;color:#6E6A62;line-height:1.85;margin-bottom:12px;">一是换个手机就没了（它存在这台设备里）；二是孩子卷子上的错题进不来——而月考、一模的卷子才是真正的丢分点。<b>错题管家</b>把这两件事都接过去：每周拍卷子给我，我录入、排重做、出薄弱点图谱。</div>
      <a href="#wechat" data-cta="guanjia" style="display:block;text-align:center;padding:11px;border-radius:8px;background:#26251F;color:#FAF9F6;font-size:14px;font-weight:700;">让方老师帮孩子管错题</a>
    </div>
  </div>

<script>
// 哪个知识点有人讲，由 data/practice.json 的 tiku 字段倒推，见 gen_math.learn_pages()
var FT_LEARN = @@LEARN@@;
(function () {
  function read(k) { try { return JSON.parse(localStorage.getItem(k) || '{}'); } catch (e) { return {}; } }
  var wrong = read('ft_wrongbook');
  var ids = Object.keys(wrong);
  var sum = document.getElementById('ft-review-sum');
  var list = document.getElementById('ft-review-list');
  if (!ids.length) {
    sum.innerHTML = '错题本还是空的。去 <a href="/math/" style="color:#A8763E;font-weight:700;">知识点练习</a> 做几题，做错的会自动收进来。';
    return;
  }
  var byTopic = {};
  ids.forEach(function (id) {
    var w = wrong[id];
    (byTopic[w.topicTitle || w.topic] = byTopic[w.topicTitle || w.topic] || []).push([id, w]);
  });
  var tagCount = {};
  ids.forEach(function (id) { (wrong[id].tags || []).forEach(function (t) { tagCount[t] = (tagCount[t] || 0) + 1; }); });
  var top = Object.keys(tagCount).sort(function (a, b) { return tagCount[b] - tagCount[a]; }).slice(0, 3);
  sum.innerHTML = '共 <b>' + ids.length + '</b> 道错题' +
    (top.length ? '，集中在 <b>' + top.join('、') + '</b>。' : '。') +
    '<br>点标题跳回原题重做，做对了就会从这里消失。';
  Object.keys(byTopic).forEach(function (name) {
    var h = document.createElement('h2');
    h.setAttribute('style', "font-family:'Noto Serif SC',serif;font-size:16px;font-weight:900;margin:22px 0 10px;");
    h.textContent = name + '（' + byTopic[name].length + '）';
    list.appendChild(h);
    // 这一节有人讲就给条回路。同一道错了两三遍，多半不是手生，是这一节没学透。
    var mine = FT_LEARN[byTopic[name][0][1].topic] || [];
    if (mine.length) {
      var back = document.createElement('div');
      back.setAttribute('style', 'margin:-4px 0 10px;font-size:12.5px;color:#8B8578;line-height:1.7;');
      back.innerHTML = '还错着就回去看一遍讲：' + mine.map(function (m) {
        return '<a href="/lianxi/' + m.slug + '.html" data-cta="review-lianxi" ' +
          'style="color:#A8763E;font-weight:700;">' + m.point + '</a>';
      }).join('、');
      list.appendChild(back);
    }
    byTopic[name].forEach(function (pair) {
      var w = pair[1];
      var a = document.createElement('a');
      a.setAttribute('href', (w.href || '/math/') + '#' + pair[0]);
      a.setAttribute('style', 'display:block;background:#FFFFFF;border:1px solid #ECE8DF;border-left:3px solid #B5442E;border-radius:10px;padding:13px 15px;margin-bottom:9px;');
      a.innerHTML = '<div style="font-size:13.5px;color:#3F3D36;line-height:1.7;">' +
        (w.stem || '').replace(/[<>]/g, '') + '</div>' +
        '<div style="font-size:11.5px;color:#B0A99B;margin-top:7px;">' +
        (w.tags && w.tags.length ? w.tags.join(' · ') + '　' : '') +
        '错了 ' + (w.times || 1) + ' 次</div>';
      list.appendChild(a);
    });
  });
})();
</script>
"""
    html = html.replace("@@LEARN@@", json.dumps(
        {k: [{"slug": m["slug"], "point": m["point"] or m["navTitle"]} for m in v]
         for k, v in (learn or {}).items()}, ensure_ascii=False))
    html += tail(2, "错题总是重复犯？",
                 "带上错题本，免费帮你看一次")
    return html


# ——————————————————————— 诊断卷 ———————————————————————

def pick_diagnostic(topics):
    """从各模块按难度挑固定题目组成诊断卷（固定卷，保证报告可比）。

    挑的是题库原题，不是另出一批。诊断卷和知识点页共用一份作答记录，
    在哪边做的都算数，学生不会为了看报告把同一道题做两遍。
    """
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
    return picked


def build_diagnostic(topics):
    qs = pick_diagnostic(topics)
    title = "上海中考数学诊断卷 — %d 题摸清薄弱模块" % len(qs)
    desc = ("%d 道题跨五大考纲模块，做完给一份薄弱点报告："
            "哪个模块在丢分、下一步先补哪里。免费、无需注册。" % len(qs))
    html = head(title, desc, BASE + "/math/diagnostic/", 2)
    html += body_open(' data-topic-title="诊断卷"')
    html += sitenav("diag", 2)

    cards = []
    for i, q in enumerate(qs, 1):
        cards.append(question_card(q, i))

    module_of = {}
    for t in topics:
        for q in t["questions"]:
            module_of[q["id"]] = t["module"]

    html += """
  <div style="padding:26px 22px 8px;">
    <a href="/math/" style="font-size:12.5px;color:#8B8578;">← 数学练习</a>
    <h1 style="margin:14px 0 8px;font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:25px;font-weight:900;">{n} 题诊断卷</h1>
    <div style="font-size:13.5px;color:#6E6A62;line-height:1.8;">跨五大考纲模块各抽几题，大约 20 分钟。<b>做完会给你一份薄弱点报告</b>，看哪个模块在丢分、下一步先补哪儿。</div>
    <div id="ft-diag-state" style="display:none;margin-top:12px;background:#F5EDE2;border:1px solid #E4D8C4;border-radius:10px;padding:12px 14px;font-size:13px;color:#6E6A62;line-height:1.8;"></div>
  </div>

  <div class="ft-questions" style="padding:8px 22px 8px;">
{cards}
  </div>

  <div id="ft-diag-report" style="display:none;padding:8px 22px 0;"></div>

<script>
var FT_DIAG_MODULE = {modmap};
var FT_DIAG_IDS = {idlist};
(function () {{
  var order = {order};
  var ids = FT_DIAG_IDS;

  // 诊断卷的题就是题库里的题。学生在知识点页做过的那几道，成绩直接算进报告，
  // 不再让他为了看报告把同一道题再做一遍。作答记录全站只有一份，power.js 的
  // ft_math_log 就是它，这里读的和知识点页写的是同一条。
  var answered = {{}};   // id -> 对错
  var fresh = 0;         // 本页这一轮新做的题数
  var started = false;

  function stored() {{
    var out = {{}};
    var lg = window.__ftPower ? window.__ftPower.log() : null;
    var prog = null;
    try {{ prog = JSON.parse(localStorage.getItem('ft_progress') || '{{}}'); }} catch (e) {{ prog = {{}}; }}
    ids.forEach(function (id) {{
      var r = lg && lg[id];
      if (r && r.n) {{ out[id] = !!r.ok; return; }}
      Object.keys(prog).forEach(function (topic) {{   // 老用户只有 ft_progress
        var t = prog[topic] || {{}};
        if (t.done && t.done[id]) {{ out[id] = !!(t.correct && t.correct[id]); }}
      }});
    }});
    return out;
  }}

  document.addEventListener('ft:answer', function (e) {{
    var d = e.detail || {{}};
    if (!(d.id in FT_DIAG_MODULE)) {{ return; }}
    if (!started) {{
      started = true;
      if (window.__ftTrack) {{ window.__ftTrack('diag_start'); }}
    }}
    if (!(d.id in answered)) {{ fresh++; }}
    answered[d.id] = !!d.correct;
    state();
    check();
  }});

  // 存档里做过的先算进来。defer 的 power.js 已经跑完，读得到 __ftPower。
  document.addEventListener('DOMContentLoaded', function () {{
    var s = stored();
    Object.keys(s).forEach(function (id) {{ answered[id] = s[id]; }});
    state();
    check();
  }});

  function count() {{
    var n = 0;
    ids.forEach(function (id) {{ if (id in answered) {{ n++; }} }});
    return n;
  }}

  // 题卡上方那条：告诉学生哪几道不用再做了
  function state() {{
    var box = document.getElementById('ft-diag-state');
    if (!box) {{ return; }}
    var done = count(), left = ids.length - done;
    if (!done) {{ box.style.display = 'none'; return; }}
    box.style.display = '';
    box.innerHTML = left
      ? '这 ' + ids.length + ' 题都是题库里的原题。你已经做过 <b>' + done +
        '</b> 道，成绩直接算进来，再做 <b>' + left + '</b> 道就出报告。做过的题想重测就点它自己的「重做」。'
      : '这 ' + ids.length + ' 道你在题库里都做过了，下面就是报告。想重测就点报告里的整卷重做。';
  }}

  function check() {{
    var done = 0, byMod = {{}};
    ids.forEach(function (id) {{
      if (!(id in answered)) {{ return; }}
      done++;
      var m = FT_DIAG_MODULE[id];
      var b = byMod[m] || (byMod[m] = [0, 0]);
      b[0]++; if (answered[id]) {{ b[1]++; }}
    }});
    if (done < ids.length) {{ return; }}
    render(byMod);
  }}

  // 报告出来时把这一轮写进 ft_diag，看板的「诊断记录」读的就是它。
  // 存成数组保留最近 10 次，一次一条，模块用 {{right, total}} 对象，
  // 跟 gen_kanban.py 的读取口径对齐。本页一道题没新做、而且之前已经存过一条的，
  // 不再重复写，否则每刷新一次页面看板就多一条假记录。
  function persist(byMod) {{
    var hist;
    try {{ hist = JSON.parse(localStorage.getItem('ft_diag') || '[]'); }} catch (e) {{ hist = []; }}
    if (!(hist instanceof Array)) {{ hist = hist && hist.ts ? [hist] : []; }}  // 兼容早先的单条对象
    if (!fresh && hist.length) {{ return; }}
    var out = {{}};
    Object.keys(byMod).forEach(function (m) {{
      out[m] = {{ right: byMod[m][1], total: byMod[m][0] }};
    }});
    hist.push({{ ts: Date.now(), byModule: out, ids: ids.slice() }});
    if (hist.length > 10) {{ hist = hist.slice(hist.length - 10); }}
    try {{ localStorage.setItem('ft_diag', JSON.stringify(hist)); }} catch (e) {{}}
  }}

  function reset() {{
    var box = document.getElementById('ft-diag-report');
    if (window.__ftPractice && window.__ftPractice.redoAll) {{ window.__ftPractice.redoAll(); }}
    answered = {{}}; fresh = 0; started = false;
    box.style.display = 'none';
    box.removeAttribute('data-done');
    box.innerHTML = '';
    state();
    var first = document.querySelector('.ft-q');
    if (first) {{ first.scrollIntoView({{ behavior: 'smooth', block: 'start' }}); }}
  }}

  function render(byMod) {{
    var box = document.getElementById('ft-diag-report');
    if (box.getAttribute('data-done')) {{ return; }}
    box.setAttribute('data-done', '1');
    box.style.display = '';
    persist(byMod);
    if (window.__ftTrack) {{ window.__ftTrack('diag_done'); }}
    var rows = '', weak = [];
    order.forEach(function (m) {{
      var b = byMod[m]; if (!b) {{ return; }}
      var pct = Math.round(b[1] / b[0] * 100);
      if (pct < 70) {{ weak.push([m, pct]); }}
      rows += '<div style="display:flex;align-items:center;gap:10px;margin:0 0 9px;font-size:12.5px;">' +
        '<span style="width:84px;color:#6E6A62;">' + m + '</span>' +
        '<span style="flex:1;height:9px;background:#ECE8DF;border-radius:99px;overflow:hidden;">' +
        '<span style="display:block;height:100%;width:' + pct + '%;background:' + (pct >= 70 ? '#2E7D5B' : '#B5442E') + ';"></span></span>' +
        '<span style="width:44px;text-align:right;">' + b[1] + '/' + b[0] + '</span></div>';
    }});
    weak.sort(function (a, b) {{ return a[1] - b[1]; }});
    var advice = weak.length
      ? '最弱的是 <b>' + weak.slice(0, 2).map(function (x) {{ return x[0]; }}).join('、') +
        '</b>。建议先把这两块的知识点练一遍，再回来重做这张卷。'
      : '五大模块都在 70% 以上，基础稳。下一步可以直接上压轴题。';
    var source = fresh === ids.length
      ? ''
      : '<div style="margin-top:10px;font-size:12px;color:#8B8578;line-height:1.7;">这份报告算上了你在知识点页做过的 ' +
        (ids.length - fresh) + ' 道。</div>';
    box.innerHTML =
      '<div style="background:#F5EDE2;border:1px solid #E4D8C4;border-radius:12px;padding:18px;">' +
      '<div style="font-family:\\'Noto Serif SC\\',serif;font-size:18px;font-weight:900;margin-bottom:14px;">你的薄弱点报告</div>' +
      rows + '<div style="margin-top:12px;font-size:13.5px;line-height:1.85;">' + advice + '</div>' + source +
      '<div style="margin-top:16px;display:grid;gap:8px;">' +
      '<a href="#wechat" data-cta="report-tutoring" style="display:block;text-align:center;padding:12px;border-radius:8px;background:#B5442E;color:#FAF9F6;font-size:14.5px;font-weight:700;">带这份报告找方老师：免费 30 分钟学情诊断</a>' +
      '<a href="#wechat" data-cta="report-guanjia" style="display:block;text-align:center;padding:12px;border-radius:8px;border:1px solid #DCC9AE;background:#FFFFFF;font-size:14px;">让方老师每周帮孩子管错题</a>' +
      '<button type="button" id="ft-diag-redo" style="font:inherit;cursor:pointer;display:block;width:100%;text-align:center;padding:12px;border-radius:8px;border:1px solid #ECE8DF;background:#FFFFFF;color:#26251F;font-size:14px;">整卷重做一遍</button>' +
      '</div><div style="margin-top:12px;font-size:12px;color:#8B8578;line-height:1.7;">截图保存这份报告，发给家长或同学都行。</div></div>';
    var again = document.getElementById('ft-diag-redo');
    if (again) {{ again.onclick = reset; }}
    // 报告说哪块弱，补漏顺序说接下来两周先做哪一节。后端没开通就什么都不加。
    if (window.__ftPlan) {{
      var host = {{}};
      Object.keys(byMod).forEach(function (m) {{
        host[m] = {{ right: byMod[m][1], total: byMod[m][0] }};
      }});
      window.__ftPlan.mount(box.firstChild, host);
    }}
    if (fresh) {{ box.scrollIntoView({{ behavior: 'smooth', block: 'start' }}); }}
  }}
}})();
</script>
""".format(n=len(qs), cards="".join(cards),
           modmap=json.dumps({q["id"]: module_of[q["id"]] for q in qs}, ensure_ascii=False),
           idlist=json.dumps([q["id"] for q in qs], ensure_ascii=False),
           order=json.dumps(MODULES, ensure_ascii=False))
    # plan.js 只发诊断卷这一页，其余 /math/ 页面用不到
    html += '<script src="../../assets/plan.js" defer></script>\n'
    html += tail(2, "报告看完不知道怎么转化？",
                 "把报告截图发我，免费给一份补漏顺序")
    return html


# ——————————————————————— 给后端的知识点清单 ———————————————————————
# functions/api/plan.js 要拿这份清单去约束模型：补漏顺序里出现的知识点必须是站上
# 真有的，不许它编。清单从题库和 data/practice.json 实算，加题加材料自动跟着变，
# 后端一行不用改。文件名下划线开头，Cloudflare Pages 不会把它当成路由。

CATALOG = os.path.join(ROOT, "functions", "_catalog.js")


def build_catalog(topics, learn):
    out = []
    for t in topics:
        diffs = {}
        for q in t["questions"]:
            diffs[DIFF_NAME[q["difficulty"]]] = diffs.get(DIFF_NAME[q["difficulty"]], 0) + 1
        mine = learn.get(t["topic"], [])
        out.append({
            "topic": t["topic"],
            "title": t["title"],
            "module": t["module"],
            "desc": t["desc"],
            "n": len(t["questions"]),
            "diff": diffs,
            "tags": sorted({tg for q in t["questions"] for tg in q.get("tags", [])}),
            "learn": [{"slug": m["slug"], "point": m["point"] or m["navTitle"]} for m in mine],
        })
    return out


def write_catalog(topics, learn):
    data = {
        "modules": MODULES,
        "topics": build_catalog(topics, learn),
        "diagIds": [q["id"] for q in pick_diagnostic(topics)],
    }
    write(CATALOG,
          "// 由 scripts/gen_math.py 生成，勿手改。改题库或 data/practice.json 后重跑。\n"
          "export const CATALOG = %s;\n"
          % json.dumps(data, ensure_ascii=False, indent=2))
    return len(data["topics"])


# ——————————————————————— 自查 ———————————————————————

def audit(topics):
    problems = []
    seen = {}
    for t in topics:
        if t["module"] not in MODULES:
            problems.append("%s：模块名「%s」不在考纲模块表里" % (t["topic"], t["module"]))
        diffs = set()
        for q in t["questions"]:
            qid = q["id"]
            if qid in seen:
                problems.append("题号重复：%s（%s 与 %s）" % (qid, seen[qid], t["topic"]))
            seen[qid] = t["topic"]
            diffs.add(q["difficulty"])
            if not q.get("stem"):
                problems.append("%s：缺题干" % qid)
            if not q.get("analysis"):
                problems.append("%s：缺解析" % qid)
            if q.get("difficulty") not in DIFF_W:
                problems.append("%s：difficulty 只能是 1/2/3，现在是 %r"
                                % (qid, q.get("difficulty")))
            for k, b in enumerate(q.get("check") or []):
                if not isinstance(b, dict) or not b.get("accept"):
                    problems.append("%s：check 第 %d 空缺 accept" % (qid, k + 1))
                elif any(not str(a).strip() for a in b["accept"]):
                    problems.append("%s：check 第 %d 空的 accept 里有空串" % (qid, k + 1))
            if q["type"] != "solve" and q.get("check"):
                problems.append("%s：check 只给解答题用，填空题写 accept" % qid)
            if q["type"] == "fill" and not q.get("accept"):
                problems.append("%s：填空题缺 accept 列表" % qid)
            if q["type"] == "choice" and not q.get("options"):
                problems.append("%s：选择题缺 options" % qid)
            if q["type"] not in ("fill", "choice", "solve"):
                problems.append("%s：未知题型 %s" % (qid, q["type"]))
        if not diffs & {1}:
            problems.append("%s：没有基础题" % t["topic"])
    return problems


# ——————————————————————— 战力权重表 ———————————————————————

# 每题的满分权重 = w(难度) × c(证据强度)。这两个系数和段位门槛都在这里实算，
# 写成 assets/power-table.js 发给前端，**前端不许硬编码满分权重**：
# 以后给解答题补了客观空、或者加了题，重跑这个脚本，所有分值自动跟着变。
DIFF_W = {1: 1.0, 2: 2.0, 3: 4.0}      # 一道压轴顶四道基础
OBJECTIVE_C = 1.0                      # 机器判得准的算满分
SELF_C = 0.7                           # 只能学生自评的打七折
MIN_TESTED = 15                        # 做够这些题才给数字，不够就说不够


def evidence_c(q):
    """这道题机器判得了吗。判据是「有没有客观空」，不是题型。

    填空和选择天然判得了；解答题补上 check 之后也判得了，那一道当场从 0.7 升到 1.0。
    所以给压轴题补客观空是能直接提分的活儿，补一道升一道，前端一行不用改。
    """
    if q["type"] in ("fill", "choice"):
        return OBJECTIVE_C
    return OBJECTIVE_C if q.get("check") else SELF_C


def power_table(topics):
    """段位门槛不是拍的，是几个能说清楚的里程碑实算出来的。"""
    q, by_diff = {}, {1: 0.0, 2: 0.0, 3: 0.0}
    for t in topics:
        for it in t["questions"]:
            w = DIFF_W[it["difficulty"]]
            c = evidence_c(it)
            q[it["id"]] = [w, c, t["topic"], t["module"]]
            by_diff[it["difficulty"]] += w * c
    total = sum(by_diff.values())

    def pt(x):
        return int(round(x / total * 1000)) if total else 0

    ranks = [
        [0, "起步"],
        [pt(by_diff[1]), "基础稳"],                              # 基础题全拿下
        [pt(by_diff[1] + by_diff[2] * 0.5), "中档能拿"],          # 中档过半
        [pt(by_diff[1] + by_diff[2]), "压轴有戏"],               # 基础中档全对，开始啃压轴
        [pt(by_diff[1] + by_diff[2] + by_diff[3] * 0.75), "全卷在手"],
    ]
    return {"max": round(total, 4), "min": MIN_TESTED, "ranks": ranks, "q": q}


def write_power_table(topics):
    tb = power_table(topics)
    js = ("/* 由 scripts/gen_math.py 从 data/questions/*.json 实算生成，勿手改。\n"
          "   每题一条 [w 难度权重, c 证据强度, 知识点, 考纲模块]，算法见 assets/power.js。 */\n"
          "window.__ftPowerTable = %s;\n" % json.dumps(tb, ensure_ascii=False,
                                                       separators=(",", ":")))
    write(os.path.join(ROOT, "assets", "power-table.js"), js)
    return tb


def main():
    topics = load_topics()
    if not topics:
        print("data/questions/ 下没有题库")
        return 1

    problems = audit(topics)
    learn = learn_pages()
    unknown = [k for k in learn if k not in {t["topic"] for t in topics}]
    if unknown:
        problems.append("data/practice.json 的 tiku 指向不存在的知识点：%s"
                        % "、".join(sorted(unknown)))

    for i, t in enumerate(topics):
        prev_t = topics[i - 1] if i else None
        next_t = topics[i + 1] if i + 1 < len(topics) else None
        write(os.path.join(OUTDIR, t["topic"], "index.html"),
              build_topic_page(t, prev_t, next_t, learn))

    write(os.path.join(OUTDIR, "index.html"),
          build_index(topics, [q["id"] for q in pick_diagnostic(topics)]))
    write(os.path.join(OUTDIR, "review", "index.html"), build_review(learn))
    write(os.path.join(OUTDIR, "diagnostic", "index.html"), build_diagnostic(topics))
    n_cat = write_catalog(topics, learn)

    total = sum(len(t["questions"]) for t in topics)
    kinds = {}
    for t in topics:
        for q in t["questions"]:
            kinds[q["type"]] = kinds.get(q["type"], 0) + 1
    tb = write_power_table(topics)
    print("生成 %d 个知识点页 + 首页/错题本/诊断卷" % len(topics))
    print("functions/_catalog.js：%d 个知识点，诊断卷 %d 题" % (n_cat, len(pick_diagnostic(topics))))
    print("题库：%d 题 %s" % (total, kinds))
    print("战力满分权重 %.1f，一分 = %.4f 权重；段位门槛 %s"
          % (tb["max"], tb["max"] / 1000.0,
             " / ".join("%s %d" % (r[1], r[0]) for r in tb["ranks"])))

    sitemap = os.path.join(ROOT, "scripts", "gen_sitemap.py")
    if os.path.exists(sitemap):
        subprocess.call([sys.executable, sitemap])

    if problems:
        print("\n⚠ 题库自查发现 %d 处问题：" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("自查通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
