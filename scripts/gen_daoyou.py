#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 data/daoyou/ 生成 /daoyou/ 下的全部页面，并自查题库数据。

生成（都是派生内容，不要手改，改内容请改 data/daoyou/）：
  daoyou/index.html                 学习路线：按科目 / 按 12 周计划
  daoyou/<subject>/index.html       四门笔试科目，每科一长页（速记卡 + 题）
  daoyou/english/index.html         英语现场考试总览：评分六项、抽签、景点清单
  daoyou/english/<spot>/index.html  景点英文讲解词（中英对照 + 词条）
  daoyou/oral/index.html            英文问答闪卡
  daoyou/cuoti/index.html           错题本（读 localStorage，noindex）
  assets/daoyou-bank.js             题库索引，错题本靠它把题重新画出来

题干和解析静态渲染，关掉 JS 也是一篇能读的复习资料；判定、进度、翻卡这些
交给 assets/daoyou.js 增强。这条子站是给自己和朋友学的，不放任何引流入口。

跑完会自查：题号全局唯一、选项数与答案下标对得上、每个知识点至少 3 题，
有问题列出来并以非 0 退出。

  python3 scripts/gen_daoyou.py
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
DDIR = os.path.join(ROOT, "data", "daoyou")
OUTDIR = os.path.join(ROOT, "daoyou")

# 导游线主色。oklch(0.500 0.070 214)，排在 website 绿(172) 与 thesis 蓝(255)
# 中间的空档上，跟现有四条服务线同明度同彩度。压在纸面 #FAF9F6 上 5.57:1。
AC       = "#2B6D7C"
AC_TINT  = "#E5EFF1"
AC_BD    = "#BCD2D8"
AC_CHIP  = "#D0E2E6"
AC_DEEP  = "#5C7A81"

INK, INK2, INK3 = "#26251F", "#3F3D36", "#4A473F"
MUTED, MUTED2, MUTED3, MUTED5 = "#6E6A62", "#8B8578", "#A9A296", "#B0A99B"
PAPER, PAPER2, WHITE, CANVAS = "#FAF9F6", "#F3F1EA", "#FFFFFF", "#E5E2DA"
RULE, BORDER, BORDER6 = "#ECE8DF", "#E6E2D8", "#CFCABD"
BRAND, OK = "#B5442E", "#2E7D5B"

SERIF = "'Noto Serif SC','Songti SC','SimSun',serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,monospace"

TYPE_NAME = {"single": "单选", "multi": "多选", "judge": "判断"}


def read(p):
    return io.open(p, encoding="utf-8").read()


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    io.open(p, "w", encoding="utf-8").write(s)


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def load(pattern):
    out = []
    for path in sorted(glob.glob(os.path.join(DDIR, pattern))):
        out.append(json.load(io.open(path, encoding="utf-8")))
    out.sort(key=lambda d: d.get("order", 99))
    return out


# ——————————————————————— 页面骨架 ———————————————————————

def head(title, desc, canon, depth, extra="", ld=""):
    up = "../" * depth
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 100 100%27%3E%3Crect width=%27100%27 height=%27100%27 fill=%27%23B5442E%27/%3E%3Ctext x=%2750%27 y=%2774%27 font-size=%2764%27 text-anchor=%27middle%27 fill=%27%23FAF9F6%27 font-family=%27serif%27 font-weight=%27900%27%3E拓%3C/text%3E%3C/svg%3E">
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
<meta name="theme-color" content="{paper}">
<meta name="format-detection" content="telephone=no">
<link rel="apple-touch-icon" href="{up}assets/apple-touch-icon.png">
{extra}{ld}<style>
html{{scroll-behavior:smooth;}}
body{{margin:0;background:{canvasc};-webkit-font-smoothing:antialiased;-webkit-text-size-adjust:100%;text-size-adjust:100%;}}
a{{color:{ink};text-decoration:none;}}
a:hover{{color:{brand};}}
:focus-visible{{outline:2px solid {ink};outline-offset:2px;}}
button{{font-family:inherit;}}
.dy-opt{{display:flex;width:100%;align-items:flex-start;gap:11px;text-align:left;font-size:15px;line-height:1.65;padding:12px 14px;border-radius:10px;border:1px solid {rule};background:{white};color:{ink};margin:0 0 8px;}}
.dy-opt-k{{flex-shrink:0;width:22px;height:22px;border-radius:50%;font-family:{mono};font-size:11.5px;display:flex;align-items:center;justify-content:center;font-weight:700;margin-top:2px;background:{paper2};color:{muted};}}
.dy-opt-t{{flex:1;min-width:0;}}
.dy-live .dy-opt{{cursor:pointer;}}
.dy-live .dy-why{{display:none;}}
.dy-live .dy-q.dy-done .dy-why{{display:block;}}
.dy-live .dy-submit{{display:block;}}
.dy-submit{{display:none;width:100%;text-align:center;padding:11px;border:1px solid {ac_bd};border-radius:9px;background:{ac_tint};color:{ac};font-size:13.5px;font-weight:700;cursor:pointer;margin-top:2px;}}
.dy-q.dy-done .dy-submit{{display:none;}}
.dy-opt.is-right{{border-color:#9CC7B0;background:#EDF5F0;}}
.dy-opt.is-right .dy-opt-k{{background:{okc};color:{paper};}}
.dy-opt.is-wrong{{border-color:#E0B4A9;background:#F7EDEA;}}
.dy-opt.is-wrong .dy-opt-k{{background:{brand};color:{paper};}}
.dy-opt.is-dim{{color:{muted2};}}
.dy-opt.is-pick{{border-color:{ac_bd};background:{ac_tint};}}
.dy-fold{{display:none;}}
.dy-live .dy-fold{{display:block;}}
.dy-live .dy-foldable{{display:none;}}
.dy-live .dy-foldable.is-open{{display:block;}}
@media(min-width:480px){{body>div:first-of-type{{min-height:100vh;box-shadow:0 12px 48px rgba(38,37,31,0.14);}}}}
</style>
</head>
""".format(title=esc(title), desc=esc(desc), canon=canon, base=BASE, up=up,
           extra=extra, ld=ld, paper=PAPER, canvasc=CANVAS, ink=INK, brand=BRAND,
           rule=RULE, white=WHITE, paper2=PAPER2, muted=MUTED, muted2=MUTED2,
           mono=MONO, ac=AC, ac_bd=AC_BD, ac_tint=AC_TINT, okc=OK)


NAV = [
    ("luxian", "学习路线", "/daoyou/"),
    ("moni", "模拟卷", "/daoyou/moni/"),
    ("english", "英语现场", "/daoyou/english/"),
    ("oral", "问答闪卡", "/daoyou/oral/"),
    ("cuoti", "错题本", "/daoyou/cuoti/"),
]

_NAV_ITEM = ("font-size:13px;line-height:1;padding:7px 10px;border:1px solid %s;"
             "border-radius:999px;background:%s;color:%s;white-space:nowrap;"
             "flex-shrink:0;" % (BORDER, WHITE, MUTED))
_NAV_CUR = ("font-size:13px;line-height:1;padding:7px 10px;border:1px solid %s;"
            "border-radius:999px;background:%s;color:%s;font-weight:700;"
            "white-space:nowrap;flex-shrink:0;" % (AC_BD, AC_TINT, AC))


def shell_open():
    """站头。这条线不做引流，右上角放的是自己的进度，不是咨询入口。"""
    return ("""<body>
<script>document.documentElement.className+=' dy-live';</script>
<div style="width:100%;max-width:375px;margin:0 auto;background:{paper};color:{ink};font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;font-size:16px;line-height:1.7;">

  <div style="display:flex;align-items:center;justify-content:space-between;padding:14px 22px;background:rgba(250,249,246,0.97);position:sticky;top:0;z-index:10;">
    <a href="/daoyou/" style="display:flex;align-items:center;gap:8px;">
      <div style="width:26px;height:26px;background:{brand};color:{paper};font-family:{serif};font-size:15px;font-weight:900;display:flex;align-items:center;justify-content:center;">拓</div>
      <span style="font-family:{serif};font-size:17px;font-weight:700;letter-spacing:2px;">导游证</span>
    </a>
    <a href="/daoyou/cuoti/" style="font-size:13px;line-height:1;padding:7px 13px;border-radius:999px;border:1px solid {border};background:{white};color:{muted};">错题本<span class="dy-wrong-n" style="color:{brand};font-weight:700;"></span></a>
  </div>
""").format(paper=PAPER, ink=INK, brand=BRAND, serif=SERIF, border=BORDER,
            white=WHITE, muted=MUTED)


def sitenav(current):
    items = []
    for key, label, href in NAV:
        if key == current:
            items.append('<span aria-current="page" style="%s">%s</span>' % (_NAV_CUR, label))
        else:
            items.append('<a href="%s" style="%s">%s</a>' % (href, _NAV_ITEM, label))
    return ('\n  <div style="padding:10px 22px 2px;">\n'
            '    <nav aria-label="站内导航" style="display:flex;gap:5px;overflow-x:auto;'
            '-webkit-overflow-scrolling:touch;">\n      '
            + "\n      ".join(items) + "\n    </nav>\n  </div>\n")


def crumb(parts):
    """parts 是 (文字, 链接或 None) 的列表，最后一项不带链接。"""
    sep = '<span style="color:%s;margin:0 5px;">›</span>' % BORDER6
    out = []
    for text, href in parts:
        if href:
            out.append('<a href="%s" style="color:%s;">%s</a>' % (href, MUTED2, esc(text)))
        else:
            out.append('<span style="color:%s;">%s</span>' % (AC, esc(text)))
    return ('\n  <div style="padding:12px 22px 0;">\n'
            '    <nav style="font-size:12.5px;color:%s;line-height:1.9;">%s</nav>\n  </div>\n'
            % (MUTED2, sep.join(out)))


def shell_close(depth, extra_js=""):
    up = "../" * depth
    return """
  <div style="padding:22px 22px 30px;margin-top:24px;background:{paper2};">
    <div style="display:flex;gap:16px;flex-wrap:wrap;font-size:13.5px;margin-bottom:12px;">
      <a href="/daoyou/" style="color:{muted};">学习路线</a>
      <a href="/daoyou/english/" style="color:{muted};">英语现场</a>
      <a href="/daoyou/oral/" style="color:{muted};">问答闪卡</a>
      <a href="/daoyou/cuoti/" style="color:{muted};">错题本</a>
      <a href="/" style="color:{muted};">方拓首页</a>
    </div>
    <div style="font-size:12px;color:{muted3};line-height:1.8;">进度存在你自己这台设备的浏览器里，换设备不同步，清缓存会丢。<br>© 2026 方拓个人工作室</div>
  </div>
</div>
<script src="{up}assets/analytics.js" defer></script>
<script src="{up}assets/daoyou-bank.js" defer></script>
<script src="{up}assets/daoyou.js" defer></script>
{extra}</body>
</html>
""".format(paper2=PAPER2, muted=MUTED, muted3=MUTED3, up=up, extra=extra_js)


# ——————————————————————— 题目卡片 ———————————————————————

KEYS = "ABCDEFGH"


def question_card(q, seq, subj_slug, point_slug):
    """题干、选项、解析全部静态渲染。关掉 JS 就是一份带答案的复习资料；
    开着 JS 时 daoyou.js 会把解析收起来，选完才判、判完才展开。"""
    opts = q["options"]
    ans = q["answer"]
    ans_list = ans if isinstance(ans, list) else [ans]
    ans_txt = "、".join(KEYS[i] for i in ans_list)

    rows = []
    for i, o in enumerate(opts):
        rows.append(
            '<button type="button" class="dy-opt" data-i="%d">'
            '<span class="dy-opt-k">%s</span><span class="dy-opt-t">%s</span>'
            '<span class="dy-opt-m" style="flex-shrink:0;font-size:14px;font-weight:700;margin-top:1px;"></span>'
            "</button>" % (i, KEYS[i], esc(o))
        )

    return """
    <div class="dy-q" id="q-{qid}" data-q="{qid}" data-type="{typ}" data-answer="{ansj}" data-subject="{subj}" data-point="{point}" style="background:{white};border:1px solid {rule};border-radius:12px;padding:15px 16px;margin-bottom:10px;">
      <div style="display:flex;gap:8px;align-items:center;margin-bottom:10px;">
        <span style="font-family:{mono};font-size:10.5px;color:{muted3};">{seq:02d}</span>
        <span style="font-family:{mono};font-size:10.5px;color:{ac};background:{ac_tint};border-radius:4px;padding:2px 8px;">{typn}</span>
      </div>
      <div style="font-size:15.5px;line-height:1.7;font-weight:700;margin-bottom:12px;">{stem}</div>
      <div class="dy-opts">
        {rows}
      </div>
      <button type="button" class="dy-submit">提交答案</button>
      <div class="dy-why" style="border-top:1px solid {paper2};margin-top:10px;padding-top:11px;">
        <div style="font-family:{mono};font-size:11.5px;color:{okc};font-weight:700;margin-bottom:6px;">答案 {anst}</div>
        <div style="font-size:13.5px;color:{ink2};line-height:1.85;">{why}</div>
      </div>
    </div>
""".format(qid=esc(q["id"]), typ=q["type"], ansj=esc(json.dumps(ans)),
           subj=esc(subj_slug), point=esc(point_slug), seq=seq,
           typn=TYPE_NAME[q["type"]], stem=esc(q["stem"]), rows="\n        ".join(rows),
           anst=ans_txt, why=esc(q["why"]), white=WHITE, rule=RULE, mono=MONO,
           muted3=MUTED3, ac=AC, ac_tint=AC_TINT, paper2=PAPER2, okc=OK, ink2=INK2)


def facts_card(facts):
    rows = []
    for f in facts:
        rows.append(
            '<div style="display:flex;gap:9px;align-items:flex-start;font-size:14px;'
            'line-height:1.8;color:%s;"><span style="flex-shrink:0;width:5px;height:5px;'
            'border-radius:50%%;background:%s;margin-top:10px;"></span>'
            '<span style="flex:1;min-width:0;">%s</span></div>' % (INK2, AC_BD, esc(f))
        )
    return """
      <div style="background:{tint};border:1px solid {chip};border-radius:12px;padding:14px 16px;margin-bottom:12px;">
        <div style="font-size:12px;color:{deep};margin-bottom:9px;">速记卡</div>
        <div style="display:flex;flex-direction:column;gap:7px;">
          {rows}
        </div>
      </div>
""".format(tint=AC_TINT, chip=AC_CHIP, deep=AC_DEEP, rows="\n          ".join(rows))


# ——————————————————————— 科目页 ———————————————————————

def build_subject(subj, subjects):
    slug, code, name = subj["slug"], subj["code"], subj["name"]
    n_q = sum(len(p["questions"]) for p in subj["points"])
    title = "%s %s · 全国导游资格考试笔试｜方拓" % (code, name)
    desc = ("%s%s：%d 个知识点，每个先给速记卡再做题，%d 道题带解析，做错自动进错题本。"
            "免费，不用注册。" % (code, name, len(subj["points"]), n_q))
    canon = "%s/daoyou/%s/" % (BASE, slug)

    ld = ('<script type="application/ld+json">%s</script>\n' % json.dumps({
        "@context": "https://schema.org", "@type": "Course",
        "name": "%s %s" % (code, name), "description": desc,
        "inLanguage": "zh-CN", "url": canon,
        "provider": {"@type": "Person", "name": "方拓", "url": BASE + "/"},
        "hasCourseInstance": {"@type": "CourseInstance", "courseMode": "online",
                              "courseWorkload": "PT45M"},
    }, ensure_ascii=False))

    out = [head(title, desc, canon, 2, ld=ld), shell_open(),
           crumb([("学习路线", "/daoyou/"), (code, None)])]

    out.append("""
  <div style="padding:14px 22px 6px;">
    <h1 style="margin:0 0 4px;font-family:{serif};font-size:24px;line-height:1.45;font-weight:900;">{name}</h1>
    <div style="font-family:{mono};font-size:12px;color:{muted3};margin-bottom:10px;">{code} · {np} 个知识点 · {nq} 题</div>
    <div style="font-size:14px;color:{muted};line-height:1.8;">{intro}</div>
  </div>
""".format(serif=SERIF, mono=MONO, name=esc(name), code=esc(code),
           np=len(subj["points"]), nq=n_q, muted=MUTED, muted3=MUTED3,
           intro=esc(subj["intro"])))

    # 本科进度。没做过题的时候整块不出现，免得一进来就是一排 0。
    out.append("""
  <div style="padding:14px 22px 0;">
    <div class="dy-subject-prog" data-subject="{slug}" data-total="{nq}" style="display:none;background:{white};border:1px solid {rule};border-radius:12px;padding:14px 16px;"></div>
  </div>
""".format(slug=esc(slug), nq=n_q, white=WHITE, rule=RULE))

    jump = []
    for i, p in enumerate(subj["points"], 1):
        jump.append('<a href="#%s" style="font-size:12.5px;line-height:1;padding:7px 11px;'
                    'border-radius:999px;border:1px solid %s;background:%s;color:%s;'
                    'white-space:nowrap;">%d %s</a>'
                    % (esc(p["slug"]), BORDER, WHITE, MUTED, i, esc(p["name"])))
    out.append("""
  <div style="padding:18px 22px 0;">
    <div style="font-size:12px;color:{muted2};margin-bottom:9px;">跳到知识点</div>
    <div style="display:flex;gap:6px;flex-wrap:wrap;">
      {jump}
    </div>
  </div>
""".format(muted2=MUTED2, jump="\n      ".join(jump)))

    if subj.get("caveat"):
        out.append("""
  <div style="padding:16px 22px 0;">
    <div style="border-left:3px solid {chip};padding:2px 0 2px 12px;font-size:12.5px;color:{muted2};line-height:1.8;">{c}</div>
  </div>
""".format(chip=AC_CHIP, muted2=MUTED2, c=esc(subj["caveat"])))

    seq = 0
    for i, p in enumerate(subj["points"], 1):
        out.append("""
  <div style="padding:26px 22px 0;">
    <h2 id="{ps}" style="scroll-margin-top:64px;font-family:{serif};font-size:19px;font-weight:900;margin:0 0 3px;">{i}. {pn}</h2>
    <div style="font-family:{mono};font-size:11px;color:{muted3};margin-bottom:12px;">{nq} 题</div>
{facts}""".format(ps=esc(p["slug"]), serif=SERIF, mono=MONO, i=i, pn=esc(p["name"]),
                  nq=len(p["questions"]), muted3=MUTED3, facts=facts_card(p["facts"])))
        for q in p["questions"]:
            seq += 1
            out.append(question_card(q, seq, slug, p["slug"]))
        out.append("  </div>\n")

    idx = [s["slug"] for s in subjects].index(slug)
    nxt = subjects[idx + 1] if idx + 1 < len(subjects) else None
    links = []
    if nxt:
        links.append(('接着看 %s %s →' % (nxt["code"], nxt["name"]), "/daoyou/%s/" % nxt["slug"]))
    else:
        links.append(("笔试四科看完了，去练英语现场 →", "/daoyou/english/"))
    out.append("""
  <div style="padding:26px 22px 0;">
    <a href="{href}" style="display:block;text-align:center;padding:14px;border-radius:10px;background:{ac};color:{paper};font-size:15px;font-weight:700;letter-spacing:1px;">{label}</a>
    <a href="/daoyou/" style="display:block;text-align:center;padding:11px;margin-top:10px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;color:{muted};">回学习路线</a>
  </div>
""".format(href=links[0][1], label=esc(links[0][0]), ac=AC, paper=PAPER,
           rule=RULE, white=WHITE, muted=MUTED))

    out.append(shell_close(2))
    return "".join(out)


# ——————————————————————— 首页 ———————————————————————

WEEKS = [
    ("第 1–3 周", "打底", "笔试四科照考纲过一遍，先把判断题和单选题的手感做出来。多选题留到第二轮。", "20 题加半小时读大纲"),
    ("第 4–7 周", "背词", "外滩、豫园、东方明珠一周三篇，出声念，念到不看稿能起头。", "一篇讲解词读三遍"),
    ("第 8–10 周", "串讲", "三分钟不看稿讲完一个景点，录下来自己听一遍，听哪里卡住。", "录一段再回听"),
    ("第 11–12 周", "冲刺", "错题本清零，问答闪卡随机抽，把答不上来的那几张单独拎出来。", "错题 15 道加闪卡 20 张"),
]

MILESTONES = [("报名", "[8–9 月]"), ("笔试", "[11 月]"),
              ("现场考试", "[11–12 月]"), ("发证", "[次年初]")]


def build_index(subjects, spots, oral):
    n_q = sum(len(p["questions"]) for s in subjects for p in s["points"])
    n_pt = sum(len(s["points"]) for s in subjects)
    title = "上海英语导游证学习站 — 笔试四科加英语现场，免费系统练｜方拓"
    desc = ("按考纲拆开的导游资格考试复习站：笔试四科 %d 个知识点 %d 道题，%d 篇上海景点"
            "英文讲解词，%d 张英文问答闪卡。免费，不用注册，做错自动进错题本。"
            % (n_pt, n_q, len(spots), len(oral["cards"])))
    canon = BASE + "/daoyou/"

    ld = ('<script type="application/ld+json">%s</script>\n' % json.dumps({
        "@context": "https://schema.org", "@type": "Course",
        "name": "上海英语导游证系统复习", "description": desc,
        "inLanguage": "zh-CN", "url": canon,
        "provider": {"@type": "Person", "name": "方拓", "url": BASE + "/"},
        "hasCourseInstance": {"@type": "CourseInstance", "courseMode": "online",
                              "courseWorkload": "PT12H"},
    }, ensure_ascii=False))

    out = [head(title, desc, canon, 1, ld=ld), shell_open(), sitenav("luxian")]

    out.append("""
  <div style="padding:26px 22px 6px;">
    <h1 style="margin:0 0 10px;font-family:{serif};font-size:26px;line-height:1.45;font-weight:900;">上海英语导游证<br>从报名到开口的完整路线</h1>
    <div style="font-size:14px;color:{muted};line-height:1.8;margin-bottom:16px;">笔试四科加英语现场考试，按考纲拆成 {npt} 个知识点、{nq} 道题、{ns} 篇上海景点英文讲解词。<b style="color:{ink2};">免费，不用注册，网页打开就能练。</b></div>
    <a href="/daoyou/zhengce/" style="display:block;text-align:center;padding:14px;border-radius:10px;background:{brand};color:{paper};font-size:15px;font-weight:700;letter-spacing:1px;margin-bottom:10px;">从科目一开始 →</a>
    <div style="display:flex;gap:10px;">
      <a href="/daoyou/english/" style="flex:1;text-align:center;padding:11px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;">英语现场</a>
      <a href="#jixu" class="dy-resume" style="flex:1;text-align:center;padding:11px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;display:none;">继续上次</a>
    </div>
  </div>
""".format(serif=SERIF, muted=MUTED, ink2=INK2, brand=BRAND, paper=PAPER,
           rule=RULE, white=WHITE, npt=n_pt, nq=n_q, ns=len(spots)))

    ms = []
    for i, (nm, wh) in enumerate(MILESTONES):
        ms.append('<div style="flex:1;display:flex;flex-direction:column;align-items:center;'
                  'gap:6px;text-align:center;"><div style="width:9px;height:9px;border-radius:50%%;'
                  'background:%s;"></div><div style="font-size:12.5px;font-weight:700;color:%s;'
                  'line-height:1.4;">%s</div><div style="font-family:%s;font-size:10.5px;'
                  'color:%s;line-height:1.4;">%s</div></div>'
                  % (AC if i < 2 else "#DDD8CC", INK2, nm, MONO, MUTED3, wh))
    out.append("""
  <div style="padding:14px 22px 0;">
    <div style="border:1px solid {rule};background:{white};border-radius:12px;padding:14px 16px;">
      <div style="font-size:12px;color:{muted2};margin-bottom:10px;">考期节点</div>
      <div style="display:flex;align-items:flex-start;">{ms}</div>
      <div style="font-size:11.5px;color:{muted3};line-height:1.7;margin-top:12px;border-top:1px solid {rule};padding-top:10px;">方括号里的月份要换成当年的准信。报名和考试时间以文化和旅游部与上海市文化和旅游局的公告为准。</div>
    </div>
  </div>
""".format(rule=RULE, white=WHITE, muted2=MUTED2, muted3=MUTED3, ms="".join(ms)))

    out.append("""
  <div style="padding:14px 22px 0;">
    <div class="dy-overall" style="display:none;background:{tint};border:1px solid {chip};border-radius:10px;padding:13px 15px;font-size:13px;color:{deep};line-height:1.8;"></div>
  </div>
""".format(tint=AC_TINT, chip=AC_CHIP, deep=AC_DEEP))

    out.append("""
  <div style="padding:22px 22px 0;">
    <div class="dy-tabs" style="display:flex;gap:6px;margin-bottom:14px;">
      <button type="button" class="dy-tab" data-tab="subjects">按科目</button>
      <button type="button" class="dy-tab" data-tab="plan">按 12 周计划</button>
    </div>
""")

    cards = []
    for s in subjects:
        nq = sum(len(p["questions"]) for p in s["points"])
        cards.append("""
      <a href="/daoyou/{slug}/" class="dy-mod" data-subject="{slug}" data-total="{nq}" style="display:block;background:{white};border:1px solid {rule};border-radius:12px;padding:14px 16px;margin-bottom:10px;">
        <div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;">
          <span style="font-family:{serif};font-size:16.5px;font-weight:700;">{code} · {name}</span>
          <span class="dy-mod-n" style="font-family:{mono};font-size:11px;color:{muted5};flex-shrink:0;">{nq} 题</span>
        </div>
        <div style="font-size:12.5px;color:{muted2};margin-top:4px;line-height:1.6;">{desc}</div>
        <div style="height:4px;background:{rule};border-radius:99px;margin-top:10px;overflow:hidden;"><span class="dy-mod-bar" style="display:block;height:100%;width:0;background:{ac};"></span></div>
      </a>""".format(slug=esc(s["slug"]), nq=nq, white=WHITE, rule=RULE, serif=SERIF,
                     mono=MONO, muted5=MUTED5, muted2=MUTED2, ac=AC,
                     code=esc(s["code"]), name=esc(s["name"]), desc=esc(s["short"])))

    cards.append("""
      <a href="/daoyou/english/" class="dy-mod" data-subject="english" data-total="{ns}" style="display:block;background:{white};border:1px solid {rule};border-radius:12px;padding:14px 16px;margin-bottom:10px;">
        <div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;">
          <span style="font-family:{serif};font-size:16.5px;font-weight:700;">英语现场考试</span>
          <span class="dy-mod-n" style="font-family:{mono};font-size:11px;color:{muted5};flex-shrink:0;">{ns} 篇</span>
        </div>
        <div style="font-size:12.5px;color:{muted2};margin-top:4px;line-height:1.6;">{ns} 篇上海景点英文讲解词、{nc} 张问答闪卡、评分六项拆解</div>
        <div style="height:4px;background:{rule};border-radius:99px;margin-top:10px;overflow:hidden;"><span class="dy-mod-bar" style="display:block;height:100%;width:0;background:{ac};"></span></div>
      </a>""".format(ns=len(spots), nc=len(oral["cards"]), white=WHITE, rule=RULE,
                     serif=SERIF, mono=MONO, muted5=MUTED5, muted2=MUTED2, ac=AC))

    out.append('    <div class="dy-panel" data-tab="subjects">%s\n    </div>\n' % "".join(cards))

    wk = []
    for span, nm, what, daily in WEEKS:
        wk.append("""
      <div style="background:{white};border:1px solid {rule};border-radius:12px;padding:14px 16px;margin-bottom:10px;">
        <div style="display:flex;align-items:baseline;gap:10px;margin-bottom:6px;">
          <span style="font-family:{mono};font-size:11px;color:{ac};background:{tint};border-radius:4px;padding:2px 8px;flex-shrink:0;">{span}</span>
          <span style="font-family:{serif};font-size:16px;font-weight:700;">{nm}</span>
        </div>
        <div style="font-size:13px;color:{muted};line-height:1.8;">{what}</div>
        <div style="font-size:12px;color:{muted3};line-height:1.7;margin-top:6px;">每天 {daily}</div>
      </div>""".format(white=WHITE, rule=RULE, mono=MONO, ac=AC, tint=AC_TINT,
                       serif=SERIF, muted=MUTED, muted3=MUTED3, span=span, nm=nm,
                       what=esc(what), daily=esc(daily)))
    out.append('    <div class="dy-panel" data-tab="plan"><div style="font-family:%s;'
               'font-size:12px;color:%s;margin-bottom:10px;">按报名到考试大约三个月排的，'
               '起点自己往前挪。</div>%s\n    </div>\n  </div>\n'
               % (MONO, MUTED2, "".join(wk)))

    out.append("""
  <div id="jixu" style="padding:22px 22px 0;scroll-margin-top:64px;">
    <div style="background:{ink};border-radius:12px;padding:18px;color:{paper};">
      <div style="font-family:{serif};font-size:17px;font-weight:900;margin-bottom:8px;">这个站怎么用</div>
      <div style="font-size:13px;color:{border6};line-height:1.9;">笔试四科每科一长页，一个知识点一张速记卡，看完就在下面做题。做错的自动进错题本，隔天回来重做。<br><br>英语现场那条线不一样。讲解词不能只用眼睛看，得出声念，念到不看稿能起头。问答闪卡先自己答一遍再翻参考，答不上来的标出来。<br><br>进度存在你这台设备的浏览器里，不上传，也不用注册。想分享给朋友，把网址发过去就行，各自的进度互不打架。</div>
    </div>
  </div>
""".format(ink=INK, paper=PAPER, serif=SERIF, border6=BORDER6))

    out.append(shell_close(1))
    return "".join(out)


# ——————————————————————— 英语现场总览 ———————————————————————

CRITERIA = [
    ("礼仪规范", "Appearance and manners", "进门、问好、站姿，考官第一眼就在打分。"),
    ("语言表达", "Language competence", "发音、连贯、用词准不准，比句子花不花哨重要。"),
    ("景点讲解", "Site commentary", "抽签定题，英文讲，讲到点上还要收得住。"),
    ("导游服务规范", "Service procedure", "接团、行程、送站的标准动作，用英文说出来。"),
    ("应变能力", "Problem handling", "游客走丢、证件丢了、行程临时改，当场给处置顺序。"),
    ("综合知识", "General knowledge", "上海和中国的常识，问到什么答什么，不知道也别硬编。"),
]


def build_english(spots, oral):
    title = "英语导游现场考试 — 12 篇上海景点英文讲解词｜方拓"
    desc = ("外语类导游资格现场考试怎么准备：评分六项逐条拆开，%d 篇上海景点英文讲解词"
            "中英对照带词条，%d 张英文问答闪卡。免费，不用注册。"
            % (len(spots), len(oral["cards"])))
    canon = BASE + "/daoyou/english/"

    out = [head(title, desc, canon, 2), shell_open(), sitenav("english")]

    out.append("""
  <div style="padding:20px 22px 6px;">
    <h1 style="margin:0 0 10px;font-family:{serif};font-size:25px;line-height:1.45;font-weight:900;">英语现场考试<br>要开口的那几分钟</h1>
    <div style="font-size:14px;color:{muted};line-height:1.8;">抽签、讲解、问答，全程英文。评分表上有六项，背熟的讲解词只管得住其中一项，剩下五项从你进门那一刻就开始算分。</div>
  </div>
""".format(serif=SERIF, muted=MUTED))

    out.append("""
  <div style="padding:16px 22px 0;">
    <div style="background:{tint};border:1px solid {chip};border-radius:12px;padding:16px;">
      <div style="font-family:{serif};font-size:16px;font-weight:900;margin-bottom:4px;">抽签模拟</div>
      <div style="font-size:12.5px;color:{deep};line-height:1.7;margin-bottom:12px;">按下去随机抽一个景点，掐三分钟，别看稿。</div>
      <div class="dy-draw-out" style="display:none;background:{white};border:1px solid {bd};border-radius:10px;padding:14px 16px;margin-bottom:10px;"></div>
      <button type="button" class="dy-draw dy-fold" style="width:100%;text-align:center;padding:12px;border:0;border-radius:8px;background:{ac};color:{paper};font-size:14.5px;font-weight:700;letter-spacing:1px;cursor:pointer;">抽一个景点</button>
    </div>
  </div>
""".format(tint=AC_TINT, chip=AC_CHIP, deep=AC_DEEP, white=WHITE, bd=AC_BD,
           ac=AC, paper=PAPER, serif=SERIF))

    rows = []
    for i, (cn, en, note) in enumerate(CRITERIA, 1):
        rows.append("""
      <div style="display:flex;gap:12px;align-items:flex-start;background:{white};border:1px solid {rule};border-radius:10px;padding:12px 14px;">
        <span style="flex-shrink:0;width:22px;height:22px;border-radius:50%;background:{tint};color:{ac};font-family:{mono};font-size:11px;display:flex;align-items:center;justify-content:center;font-weight:700;">{i}</span>
        <div style="flex:1;min-width:0;">
          <div style="font-size:14.5px;font-weight:700;line-height:1.5;">{cn}</div>
          <div style="font-size:12px;color:{muted3};line-height:1.5;margin-top:1px;">{en}</div>
          <div style="font-size:12.5px;color:{muted};line-height:1.7;margin-top:5px;">{note}</div>
        </div>
      </div>""".format(white=WHITE, rule=RULE, tint=AC_TINT, ac=AC, mono=MONO,
                       i=i, cn=cn, en=en, note=esc(note), muted3=MUTED3, muted=MUTED))
    out.append("""
  <div style="padding:24px 22px 0;">
    <h2 style="font-family:{serif};font-size:18px;font-weight:900;margin:0 0 4px;">评分表上的六项</h2>
    <div style="font-size:12.5px;color:{muted2};line-height:1.7;margin-bottom:12px;">各项占比以当年《导游服务能力》评分标准为准，这里只排了先后。</div>
    <div style="display:flex;flex-direction:column;gap:8px;">{rows}
    </div>
  </div>
""".format(serif=SERIF, muted2=MUTED2, rows="".join(rows)))

    cards = []
    for s in spots:
        cards.append("""
      <a href="/daoyou/english/{slug}/" class="dy-spot" data-spot="{slug}" style="display:flex;align-items:center;gap:12px;background:{white};border:1px solid {rule};border-radius:10px;padding:12px 14px;">
        <span class="dy-spot-mark" style="flex-shrink:0;width:3px;height:34px;border-radius:2px;background:{bd2};"></span>
        <span style="flex:1;min-width:0;">
          <span style="display:block;font-size:14.5px;font-weight:700;line-height:1.45;">{en}</span>
          <span style="display:block;font-size:13px;color:{muted2};line-height:1.5;">{cn}</span>
        </span>
        <span class="dy-spot-state" style="flex-shrink:0;font-size:11px;line-height:1;padding:4px 9px;border-radius:999px;background:{paper2};color:{muted3};">没动</span>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="{border6}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;"><polyline points="9 18 15 12 9 6"></polyline></svg>
      </a>""".format(slug=esc(s["slug"]), white=WHITE, rule=RULE, bd2="#E0DCD1",
                     en=esc(s["en"]), cn=esc(s["cn"]), serif=SERIF, muted2=MUTED2,
                     paper2=PAPER2, muted3=MUTED3, border6=BORDER6))

    out.append("""
  <div style="padding:26px 22px 0;">
    <h2 style="font-family:{serif};font-size:18px;font-weight:900;margin:0 0 10px;">上海景点讲解词</h2>
    <div class="dy-spot-filter dy-fold" style="display:flex;gap:6px;margin-bottom:12px;flex-wrap:wrap;"></div>
    <div class="dy-spot-list" style="display:flex;flex-direction:column;gap:8px;">{cards}
    </div>
    <div style="font-size:11.5px;color:{muted3};line-height:1.7;margin-top:12px;">这份清单照往年常考景点排的，报名后要拿当年上海考区的正式篇目对一遍再背。</div>
  </div>
""".format(serif=SERIF, cards="".join(cards), muted3=MUTED3))

    out.append("""
  <div style="padding:24px 22px 0;">
    <a href="/daoyou/oral/" style="display:block;background:{ink};border-radius:12px;padding:18px;color:{paper};">
      <div style="font-family:{serif};font-size:17px;font-weight:900;margin-bottom:8px;">讲完之后还有问答</div>
      <div style="font-size:13px;color:{border6};line-height:1.8;margin-bottom:14px;">考官会顺着你讲的往下问，也会问跟景点没关系的。{n} 张闪卡按应变能力、服务规范、综合知识分好了，先自己答再翻参考。</div>
      <span style="display:block;text-align:center;padding:11px;border-radius:8px;background:{brand};color:{paper};font-size:14px;font-weight:700;">去看问答闪卡</span>
    </a>
  </div>
""".format(ink=INK, paper=PAPER, serif=SERIF, border6=BORDER6, brand=BRAND,
           n=len(oral["cards"])))

    out.append(shell_close(2))
    return "".join(out)


# ——————————————————————— 景点讲解词 ———————————————————————

_KW = re.compile(r"\[(\d+)\|([^\]]+)\]")


def render_en(text):
    """把 [3|embankment] 变成带下划线和角标的词，跟词条列表对上号。"""
    def one(m):
        return ('<span style="border-bottom:1.5px solid %s;">%s</span>'
                '<sup style="font-family:%s;font-size:9.5px;color:%s;line-height:0;'
                'margin-left:1px;">%s</sup>' % (AC_BD, esc(m.group(2)), MONO, AC, m.group(1)))
    return _KW.sub(one, esc(text))


def word_count(spot):
    return sum(len(re.sub(r"\[\d+\|([^\]]+)\]", r"\1", p["en"]).split())
               for p in spot["paragraphs"])


def build_spot(spot, prev_s, next_s):
    title = "%s %s 英文导游词 — 中英对照带词条｜方拓" % (spot["cn"], spot["en"])
    desc = ("外语类导游资格现场考试用的%s英文讲解词：%d 段中英对照，%d 个词条带音标和例句，"
            "另附三分钟讲解骨架。免费，不用注册。"
            % (spot["cn"], len(spot["paragraphs"]), len(spot["words"])))
    canon = "%s/daoyou/english/%s/" % (BASE, spot["slug"])
    wc = word_count(spot)

    out = [head(title, desc, canon, 3), shell_open(),
           crumb([("学习路线", "/daoyou/"), ("英语现场", "/daoyou/english/"),
                  (spot["cn"], None)])]

    out.append("""
  <div style="padding:14px 22px 6px;">
    <h1 style="margin:0 0 2px;font-size:26px;line-height:1.35;font-weight:700;letter-spacing:0.2px;">{en}</h1>
    <div style="font-family:{serif};font-size:18px;font-weight:700;color:{muted};margin-bottom:12px;">{cn}</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;font-family:{mono};font-size:10.5px;color:{ac};">
      <span style="background:{tint};border-radius:4px;padding:3px 9px;">建议 {min} 分钟</span>
      <span style="background:{tint};border-radius:4px;padding:3px 9px;">{wc} words</span>
      <span style="background:{tint};border-radius:4px;padding:3px 9px;">{nw} 个词条</span>
    </div>
  </div>
""".format(en=esc(spot["en"]), cn=esc(spot["cn"]), serif=SERIF, muted=MUTED,
           mono=MONO, ac=AC, tint=AC_TINT, min=spot.get("minutes", 3), wc=wc,
           nw=len(spot["words"])))

    sk = "".join('<span style="font-size:12px;line-height:1;padding:6px 10px;border-radius:6px;'
                 'background:%s;color:%s;">%s</span>' % (PAPER2, INK3, esc(k))
                 for k in spot["skeleton"])
    out.append("""
  <div style="padding:16px 22px 0;">
    <div style="background:{white};border:1px solid {rule};border-radius:12px;padding:14px 16px;">
      <div style="font-size:12px;color:{muted2};margin-bottom:9px;">讲解骨架，忘词的时候顺着往下走</div>
      <div style="display:flex;flex-wrap:wrap;gap:6px;">{sk}</div>
    </div>
  </div>
""".format(white=WHITE, rule=RULE, muted2=MUTED2, sk=sk))

    out.append("""
  <div style="padding:16px 22px 0;">
    <div class="dy-mode dy-fold" style="display:flex;gap:6px;"></div>
  </div>
  <div style="padding:16px 22px 0;">
""")
    for i, p in enumerate(spot["paragraphs"], 1):
        out.append("""
    <div style="background:{white};border:1px solid {rule};border-radius:12px;padding:16px;margin-bottom:12px;">
      <div style="font-family:{mono};font-size:10.5px;color:{muted5};margin-bottom:8px;">{i:02d} · {label}</div>
      <p class="dy-en" style="margin:0;font-size:15.5px;line-height:1.85;color:{ink};">{en}</p>
      <p class="dy-cn" style="margin:10px 0 0;font-size:14.5px;line-height:1.9;color:{muted};">{cn}</p>
    </div>
""".format(white=WHITE, rule=RULE, mono=MONO, muted5=MUTED5, i=i,
           label=esc(p["label"]), ink=INK, en=render_en(p["en"]), serif=SERIF,
           muted=MUTED, cn=esc(p["cn"])))
    out.append("  </div>\n")

    ws = []
    for i, w in enumerate(spot["words"], 1):
        ws.append("""
      <div class="dy-word" style="background:{white};border:1px solid {rule};border-radius:10px;overflow:hidden;">
        <button type="button" class="dy-word-h" style="display:flex;width:100%;align-items:baseline;gap:10px;text-align:left;background:transparent;border:0;padding:12px 14px;cursor:pointer;">
          <span style="flex-shrink:0;font-family:{mono};font-size:10.5px;color:{ac};background:{tint};border-radius:4px;padding:2px 7px;">{i}</span>
          <span style="flex:1;min-width:0;">
            <span style="display:block;font-size:15px;font-weight:700;color:{ink};line-height:1.5;">{w}</span>
            <span style="display:block;font-size:12px;color:{muted3};font-family:{mono};line-height:1.5;">{ipa} {pos}</span>
          </span>
          <span style="flex-shrink:0;font-size:13.5px;color:{muted};">{cn}</span>
        </button>
        <div class="dy-foldable" style="padding:0 14px 13px;border-top:1px solid {paper2};">
          <div style="font-size:13px;color:{muted};line-height:1.8;margin-top:10px;">{note}</div>
          <div style="font-size:13.5px;color:{ink2};line-height:1.75;margin-top:8px;padding-left:10px;border-left:2px solid {bd};">{eg}</div>
        </div>
      </div>""".format(white=WHITE, rule=RULE, mono=MONO, ac=AC, tint=AC_TINT, i=i,
                       ink=INK, w=esc(w["w"]), muted3=MUTED3, ipa=esc(w["ipa"]),
                       pos=esc(w["pos"]), serif=SERIF, muted=MUTED, cn=esc(w["cn"]),
                       paper2=PAPER2, note=esc(w["note"]), ink2=INK2, bd=AC_BD,
                       eg=esc(w["eg"])))

    out.append("""
  <div style="padding:12px 22px 0;">
    <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;gap:10px;">
      <h2 style="font-family:{serif};font-size:18px;font-weight:900;margin:0;">词条</h2>
      <span class="dy-fold" style="font-family:{mono};font-size:11px;color:{muted5};flex-shrink:0;">点开看例句</span>
    </div>
    <div style="display:flex;flex-direction:column;gap:8px;">{ws}
    </div>
  </div>
""".format(serif=SERIF, mono=MONO, muted5=MUTED5, ws="".join(ws)))

    out.append("""
  <div style="padding:22px 22px 0;">
    <div style="background:{tint};border:1px solid {chip};border-radius:12px;padding:16px;">
      <div style="font-family:{serif};font-size:16px;font-weight:900;margin-bottom:6px;">背到第三遍再看这条</div>
      <div style="font-size:13px;color:{deep};line-height:1.8;">{tip}</div>
    </div>
  </div>
""".format(tint=AC_TINT, chip=AC_CHIP, serif=SERIF, deep=AC_DEEP, tip=esc(spot["tip"])))

    nav = []
    if prev_s:
        nav.append('<a href="/daoyou/english/%s/" style="flex:1;text-align:center;padding:12px;'
                   'border-radius:10px;border:1px solid %s;background:%s;font-size:13.5px;'
                   'color:%s;">← %s</a>' % (prev_s["slug"], RULE, WHITE, MUTED, esc(prev_s["cn"])))
    if next_s:
        nav.append('<a href="/daoyou/english/%s/" style="flex:1;text-align:center;padding:12px;'
                   'border-radius:10px;border:1px solid %s;background:%s;font-size:13.5px;'
                   'color:%s;">%s →</a>' % (next_s["slug"], RULE, WHITE, MUTED, esc(next_s["cn"])))
    out.append("""
  <div style="padding:20px 22px 0;">
    <button type="button" class="dy-spot-done dy-fold" data-spot="{slug}" style="width:100%;text-align:center;padding:13px;border-radius:10px;border:1px solid {bd};background:{tint};color:{ac};font-size:14px;font-weight:700;cursor:pointer;margin-bottom:10px;">标记这篇已背</button>
    <div style="display:flex;gap:10px;">{nav}</div>
  </div>
""".format(slug=esc(spot["slug"]), bd=AC_BD, tint=AC_TINT, ac=AC, nav="".join(nav)))

    out.append(shell_close(3))
    return "".join(out)


# ——————————————————————— 问答闪卡 ———————————————————————

def build_oral(oral):
    cards = oral["cards"]
    cats = []
    for c in cards:
        if c["cat"] not in cats:
            cats.append(c["cat"])
    title = "英语导游口试问答 — %d 张中英对照闪卡｜方拓" % len(cards)
    desc = ("外语类导游现场考试的英文问答：应变能力、导游服务规范、综合知识共 %d 张闪卡，"
            "每张给中文思路和分步英文参考答案。免费，不用注册。" % len(cards))
    canon = BASE + "/daoyou/oral/"

    out = [head(title, desc, canon, 2), shell_open(), sitenav("oral")]
    out.append("""
  <div style="padding:20px 22px 6px;">
    <h1 style="margin:0 0 10px;font-family:{serif};font-size:25px;line-height:1.45;font-weight:900;">英文问答闪卡</h1>
    <div style="font-size:14px;color:{muted};line-height:1.8;">先自己出声答一遍，再翻开看参考。答不上来的标出来，隔天回来只看标过的那几张。</div>
  </div>

  <div style="padding:16px 22px 0;">
    <button type="button" class="dy-card-draw dy-fold" style="width:100%;text-align:center;padding:13px;border-radius:10px;border:0;background:{ac};color:{paper};font-size:14.5px;font-weight:700;letter-spacing:1px;cursor:pointer;">随机抽一张</button>
  </div>

  <div style="padding:16px 22px 0;">
    <div class="dy-card-filter dy-fold" style="display:flex;gap:6px;flex-wrap:wrap;"></div>
  </div>

  <div style="padding:16px 22px 0;">
    <div class="dy-card-list" style="display:flex;flex-direction:column;gap:10px;">
""".format(serif=SERIF, muted=MUTED, ac=AC, paper=PAPER))

    for c in cards:
        steps = "".join("""
          <div style="display:flex;gap:10px;align-items:flex-start;">
            <span style="flex-shrink:0;width:19px;height:19px;border-radius:50%%;background:%s;color:%s;font-family:%s;font-size:10.5px;font-weight:700;display:flex;align-items:center;justify-content:center;margin-top:4px;">%d</span>
            <span style="flex:1;min-width:0;font-size:14.5px;line-height:1.75;color:%s;">%s</span>
          </div>""" % (AC_TINT, AC, MONO, i, INK2, esc(t))
            for i, t in enumerate(c["steps"], 1))
        out.append("""
      <div class="dy-card" id="c-{cid}" data-card="{cid}" data-cat="{cat}" style="scroll-margin-top:64px;background:{white};border:1px solid {rule};border-radius:14px;padding:18px;">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px;">
          <span style="font-family:{mono};font-size:10.5px;color:{ac};background:{tint};border-radius:4px;padding:3px 9px;">{cat}</span>
          <button type="button" class="dy-card-mark dy-fold" style="flex-shrink:0;font-size:11.5px;line-height:1;padding:5px 10px;border-radius:999px;border:1px solid {rule};background:{white};color:{muted};cursor:pointer;">还不熟</button>
        </div>
        <div style="font-size:17px;line-height:1.6;font-weight:700;letter-spacing:0.1px;">{q}</div>
        <div class="dy-card-hint" style="font-size:13.5px;color:{muted2};line-height:1.8;margin-top:10px;">{hint}</div>
        <button type="button" class="dy-card-flip dy-fold" style="width:100%;text-align:center;margin-top:14px;padding:11px;border-radius:9px;border:1px solid {bd};background:{tint};color:{ac};font-size:13.5px;font-weight:700;cursor:pointer;">答完了，看参考</button>
        <div class="dy-foldable" style="margin-top:14px;border-top:1px solid {paper2};padding-top:13px;">
          <div style="font-size:12px;color:{muted2};margin-bottom:9px;">参考答案</div>
          <div style="display:flex;flex-direction:column;gap:9px;">{steps}
          </div>
          <div style="font-size:13px;color:{deep};line-height:1.85;margin-top:13px;background:{tint};border-radius:8px;padding:11px 13px;">{note}</div>
        </div>
      </div>
""".format(cid=esc(c["id"]), cat=esc(c["cat"]), white=WHITE, rule=RULE, mono=MONO,
           ac=AC, tint=AC_TINT, muted=MUTED, muted2=MUTED2, q=esc(c["q"]),
           serif=SERIF, hint=esc(c["hint"]), bd=AC_BD, paper2=PAPER2,
           steps=steps, deep=AC_DEEP, note=esc(c["note"])))

    out.append("""    </div>
  </div>

  <div style="padding:22px 22px 0;">
    <div style="border-left:3px solid {chip};padding:2px 0 2px 12px;font-size:12.5px;color:{muted2};line-height:1.8;">参考答案是给你搭句子用的，不是标准答案。考场上按自己的节奏说，把该有的步骤说全就行。</div>
  </div>
""".format(chip=AC_CHIP, muted2=MUTED2))
    out.append(shell_close(2))
    return "".join(out)


# ——————————————————————— 模拟卷 ———————————————————————

def build_mock(subjects):
    n_q = sum(len(p["questions"]) for s in subjects for p in s["points"])
    title = "导游证笔试模拟卷 — 随机组卷、计时、交卷出分｜方拓"
    desc = ("从 %d 道题里随机组一张卷，计时作答，交卷后出分并按四科给正确率，"
            "错题自动进错题本。免费，不用注册。" % n_q)
    canon = BASE + "/daoyou/moni/"

    out = [head(title, desc, canon, 2), shell_open(), sitenav("moni")]
    out.append("""
  <div style="padding:20px 22px 6px;">
    <h1 style="margin:0 0 10px;font-family:{serif};font-size:25px;line-height:1.45;font-weight:900;">模拟卷</h1>
    <div style="font-size:14px;color:{muted};line-height:1.8;">一个知识点一个知识点地刷，刷完还是不知道自己什么水平。这里从全部 {nq} 道题里随机组一张卷，计时作答，交完卷出分，再按四科告诉你哪一科拖后腿。</div>
  </div>

  <div class="dy-mock" style="padding:16px 22px 0;"></div>

  <noscript>
    <div style="padding:16px 22px 0;">
      <div style="background:{white};border:1px solid {rule};border-radius:12px;padding:15px 16px;font-size:13.5px;color:{muted};line-height:1.85;">模拟卷要计时、要随机抽题、要记你选了什么，这些都得开着 JavaScript 才能做。关掉 JS 的话，四科的题目连着解析都在各科页面上，一样能看。</div>
    </div>
  </noscript>

  <div style="padding:20px 22px 0;">
    <div style="border-left:3px solid {chip};padding:2px 0 2px 12px;font-size:12.5px;color:{muted2};line-height:1.8;">这张卷子每题 1 分，60 分及格，多选题全对才算对。真实笔试的题型配比、分值和时长以当年考试说明为准，这里只用来看自己大概到了什么水平。</div>
  </div>

  <div style="padding:20px 22px 0;">
    <div style="display:flex;gap:10px;">
      <a href="/daoyou/" style="flex:1;text-align:center;padding:12px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;color:{muted};">回学习路线</a>
      <a href="/daoyou/cuoti/" style="flex:1;text-align:center;padding:12px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;color:{muted};">错题本</a>
    </div>
  </div>
""".format(serif=SERIF, muted=MUTED, muted2=MUTED2, nq=n_q, white=WHITE,
           rule=RULE, chip=AC_CHIP))
    out.append(shell_close(2))
    return "".join(out)


# ——————————————————————— 错题本 ———————————————————————

def build_cuoti():
    title = "导游证错题本 — 做错的题隔天回来重做｜方拓"
    desc = "笔试四科做错的题自动收在这里，按科目分组，随时重做。数据只存在你自己的浏览器里。"
    canon = BASE + "/daoyou/cuoti/"
    out = [head(title, desc, canon, 2,
                extra='<meta name="robots" content="noindex,follow">\n'),
           shell_open(), sitenav("cuoti")]
    out.append("""
  <div style="padding:20px 22px 6px;">
    <h1 style="margin:0 0 10px;font-family:{serif};font-size:25px;line-height:1.45;font-weight:900;">错题本</h1>
    <div style="font-size:14px;color:{muted};line-height:1.8;">笔试四科里做错的题都在这儿。重做对了就自动移出去，还是错就留着。</div>
  </div>

  <div style="padding:16px 22px 0;">
    <div class="dy-cuoti" style="display:flex;flex-direction:column;gap:10px;"></div>
    <noscript><div style="font-size:13.5px;color:{muted};line-height:1.8;background:{white};border:1px solid {rule};border-radius:12px;padding:15px 16px;">错题本要靠浏览器的本地存储，得开着 JavaScript 才能用。</div></noscript>
  </div>

  <div style="padding:20px 22px 0;">
    <a href="/daoyou/" style="display:block;text-align:center;padding:12px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;color:{muted};">回学习路线</a>
  </div>
""".format(serif=SERIF, muted=MUTED, white=WHITE, rule=RULE))
    out.append(shell_close(2))
    return "".join(out)


# ——————————————————————— 题库索引与自查 ———————————————————————

def build_bank(subjects, spots):
    """错题本要把题重新画出来，得有一份能按题号查回去的索引。"""
    bank = {}
    for s in subjects:
        for p in s["points"]:
            for q in p["questions"]:
                bank[q["id"]] = {
                    "s": s["code"] + " " + s["name"], "su": s["slug"],
                    "p": p["name"], "pu": p["slug"], "t": q["type"],
                    "q": q["stem"], "o": q["options"], "a": q["answer"],
                    "w": q["why"],
                }
    meta = {"spots": [{"slug": s["slug"], "en": s["en"], "cn": s["cn"]} for s in spots]}
    return ("/* 由 scripts/gen_daoyou.py 生成，勿手改。改题请改 data/daoyou/。\n"
            "   错题本和抽签靠这份索引把内容找回来。 */\n"
            "window.__dyBank = %s;\nwindow.__dyMeta = %s;\n"
            % (json.dumps(bank, ensure_ascii=False, separators=(",", ":")),
               json.dumps(meta, ensure_ascii=False, separators=(",", ":"))))


def audit(subjects, spots, oral):
    problems = []
    seen = {}
    for s in subjects:
        if not s["points"]:
            problems.append("%s 没有知识点" % s["slug"])
        for p in s["points"]:
            n = len(p["questions"])
            if n < 3:
                problems.append("%s/%s 只有 %d 题，至少 3 题" % (s["slug"], p["slug"], n))
            if not p.get("facts"):
                problems.append("%s/%s 没有速记卡" % (s["slug"], p["slug"]))
            for q in p["questions"]:
                qid = q["id"]
                if qid in seen:
                    problems.append("题号重复：%s（%s 与 %s）" % (qid, seen[qid], p["slug"]))
                seen[qid] = p["slug"]
                if q["type"] not in TYPE_NAME:
                    problems.append("%s 的题型 %s 不认识" % (qid, q["type"]))
                opts = q.get("options") or []
                if len(opts) < 2:
                    problems.append("%s 选项少于 2 个" % qid)
                ans = q["answer"]
                al = ans if isinstance(ans, list) else [ans]
                if q["type"] == "multi" and len(al) < 2:
                    problems.append("%s 是多选题却只有一个答案" % qid)
                if q["type"] != "multi" and isinstance(ans, list):
                    problems.append("%s 不是多选题，答案不该是列表" % qid)
                if q["type"] == "judge" and len(opts) != 2:
                    problems.append("%s 是判断题，选项应为 2 个" % qid)
                for a in al:
                    if not isinstance(a, int) or a < 0 or a >= len(opts):
                        problems.append("%s 的答案下标 %r 超出选项范围" % (qid, a))
                if not q.get("why", "").strip():
                    problems.append("%s 没有解析" % qid)

    for sp in spots:
        nums = []
        for para in sp["paragraphs"]:
            nums += [int(m[0]) for m in _KW.findall(para["en"])]
        want = list(range(1, len(sp["words"]) + 1))
        if sorted(nums) != want:
            problems.append("%s 正文里的词条角标 %s 跟词条表 %d 条对不上"
                            % (sp["slug"], sorted(nums), len(sp["words"])))
        if not sp.get("skeleton"):
            problems.append("%s 没有讲解骨架" % sp["slug"])

    cids = [c["id"] for c in oral["cards"]]
    if len(cids) != len(set(cids)):
        problems.append("闪卡编号有重复")
    for c in oral["cards"]:
        if not c.get("steps"):
            problems.append("闪卡 %s 没有参考答案" % c["id"])
    return problems


def main():
    subjects = load("subjects/*.json")
    spots = load("spots/*.json")
    oral = json.load(io.open(os.path.join(DDIR, "oral.json"), encoding="utf-8"))
    if not subjects or not spots:
        print("data/daoyou/ 下没有内容")
        return 1

    problems = audit(subjects, spots, oral)

    write(os.path.join(OUTDIR, "index.html"), build_index(subjects, spots, oral))
    for s in subjects:
        write(os.path.join(OUTDIR, s["slug"], "index.html"), build_subject(s, subjects))
    write(os.path.join(OUTDIR, "english", "index.html"), build_english(spots, oral))
    for i, sp in enumerate(spots):
        write(os.path.join(OUTDIR, "english", sp["slug"], "index.html"),
              build_spot(sp, spots[i - 1] if i else None,
                         spots[i + 1] if i + 1 < len(spots) else None))
    write(os.path.join(OUTDIR, "oral", "index.html"), build_oral(oral))
    write(os.path.join(OUTDIR, "moni", "index.html"), build_mock(subjects))
    write(os.path.join(OUTDIR, "cuoti", "index.html"), build_cuoti())
    write(os.path.join(ROOT, "assets", "daoyou-bank.js"), build_bank(subjects, spots))

    n_q = sum(len(p["questions"]) for s in subjects for p in s["points"])
    n_pt = sum(len(s["points"]) for s in subjects)
    print("已生成 /daoyou/：%d 科 %d 个知识点 %d 题，%d 篇讲解词，%d 张闪卡，共 %d 页"
          % (len(subjects), n_pt, n_q, len(spots), len(oral["cards"]),
             1 + len(subjects) + 1 + len(spots) + 3))

    if problems:
        print("\n自查没过：")
        for p in problems:
            print("  - " + p)
        return 1

    for name in ("gen_css.py", "gen_sitemap.py"):
        script = os.path.join(ROOT, "scripts", name)
        if os.path.exists(script):
            subprocess.run([sys.executable, script], cwd=ROOT, check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
