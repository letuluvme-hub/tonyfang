#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 data/daoyou/ 生成 /daoyou/ 下的全部页面，并自查题库数据。

生成（都是派生内容，不要手改，改内容请改 data/daoyou/）：
  daoyou/index.html                 学习路线：按科目 / 按 12 周计划
  daoyou/<subject>/index.html       四门笔试科目的目录页：知识点清单 + 各节进度
  daoyou/<subject>/<point>/index.html  一个知识点一页（速记卡 + 题 + 上一节下一节）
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
    ("study", "章节学习", "/daoyou/study/"),
    ("moni", "模拟卷", "/daoyou/moni/"),
    ("english", "英语现场", "/daoyou/english/"),
    ("oral", "问答闪卡", "/daoyou/oral/"),
    ("cuoti", "错题本", "/daoyou/cuoti/"),
    ("tongji", "我的统计", "/daoyou/tongji/"),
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
    <a href="/daoyou/tongji/" style="font-size:13px;line-height:1;padding:7px 13px;border-radius:999px;border:1px solid {border};background:{white};color:{muted};">我的<span class="dy-wrong-n" style="color:{brand};font-weight:700;"></span></a>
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
    """科目目录页。知识点一节一卡，点进去才是速记卡和题。

    以前整科堆在一页上，科目四 18 节 274 题一页 700KB，翻不到头也记不住
    看到哪。现在这页只当目录：每节一张卡，做过的节由 daoyou.js 画进度。
    旧链接 /daoyou/<科目>/#<节> 还能用，卡片上留着同名 id。"""
    slug, code, name = subj["slug"], subj["code"], subj["name"]
    n_q = sum(len(p["questions"]) for p in subj["points"])
    title = "%s %s · 全国导游资格考试笔试｜方拓" % (code, name)
    desc = ("%s%s共 %d 个知识点，一节一页，每节先给速记卡再做题，%d 道题带解析，"
            "做错自动进错题本。免费，不用注册。" % (code, name, len(subj["points"]), n_q))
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

    if subj.get("caveat"):
        out.append("""
  <div style="padding:16px 22px 0;">
    <div style="border-left:3px solid {chip};padding:2px 0 2px 12px;font-size:12.5px;color:{muted2};line-height:1.8;">{c}</div>
  </div>
""".format(chip=AC_CHIP, muted2=MUTED2, c=esc(subj["caveat"])))

    out.append("""
  <div style="padding:20px 22px 0;">
    <div style="font-size:12px;color:{muted2};margin-bottom:10px;">一节一页，从上往下按顺序过。做过的节会显示进度。</div>
    <div style="display:flex;flex-direction:column;gap:8px;">
""".format(muted2=MUTED2))
    for i, p in enumerate(subj["points"], 1):
        nq = len(p["questions"])
        meta = "没有题，只看速记卡" if p.get("noQuiz") else "%d 题" % nq
        out.append("""
      <a href="/daoyou/{slug}/{ps}/" id="{ps}" class="dy-pt" data-point="{ps}" data-total="{nq}" style="scroll-margin-top:64px;display:flex;align-items:center;gap:12px;background:{white};border:1px solid {rule};border-radius:12px;padding:13px 15px;">
        <span style="flex-shrink:0;width:26px;font-family:{mono};font-size:12px;color:{muted3};text-align:center;">{i:02d}</span>
        <span style="flex:1;min-width:0;">
          <span style="display:block;font-family:{serif};font-size:15px;font-weight:700;line-height:1.5;">{pn}</span>
          <span class="dy-pt-meta" style="display:block;font-family:{mono};font-size:11px;color:{muted3};line-height:1.6;margin-top:2px;">{meta}</span>
          <span style="display:block;height:4px;background:{rule};border-radius:99px;margin-top:8px;overflow:hidden;"><span class="dy-pt-bar" style="display:block;height:100%;width:0;background:{ac};"></span></span>
        </span>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="{border6}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;"><polyline points="9 18 15 12 9 6"></polyline></svg>
      </a>""".format(slug=esc(slug), ps=esc(p["slug"]), nq=nq, white=WHITE, rule=RULE,
                     mono=MONO, serif=SERIF, muted3=MUTED3, ac=AC, border6=BORDER6,
                     i=i, pn=esc(p["name"]), meta=meta))
    out.append("""
    </div>
  </div>
""")

    idx = [s["slug"] for s in subjects].index(slug)
    nxt = subjects[idx + 1] if idx + 1 < len(subjects) else None
    if nxt:
        nxt_label, nxt_href = ('接着看 %s %s →' % (nxt["code"], nxt["name"]),
                               "/daoyou/%s/" % nxt["slug"])
    else:
        nxt_label, nxt_href = "笔试四科看完了，去练英语现场 →", "/daoyou/english/"
    out.append("""
  <div style="padding:26px 22px 0;">
    <a href="{first}" style="display:block;text-align:center;padding:14px;border-radius:10px;background:{ac};color:{paper};font-size:15px;font-weight:700;letter-spacing:1px;">从第 1 节开始 →</a>
    <a href="{href}" style="display:block;text-align:center;padding:11px;margin-top:10px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;color:{muted};">{label}</a>
    <a href="/daoyou/" style="display:block;text-align:center;padding:11px;margin-top:10px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;color:{muted};">回学习路线</a>
  </div>
""".format(first="/daoyou/%s/%s/" % (slug, subj["points"][0]["slug"]),
           href=nxt_href, label=esc(nxt_label), ac=AC, paper=PAPER,
           rule=RULE, white=WHITE, muted=MUTED))

    out.append(shell_close(2))
    return "".join(out)


def build_point(subj, i, p, subjects):
    """一个知识点一页：速记卡 + 题 + 上一节下一节。i 从 1 数。"""
    slug, code, name = subj["slug"], subj["code"], subj["name"]
    points = subj["points"]
    nq = len(p["questions"])
    title = "%s · %s %s 第 %d 节｜方拓" % (p["name"], code, name, i)
    if p.get("noQuiz"):
        desc = ("%s%s第 %d 节%s，速记卡带考点，不出题。免费，不用注册。"
                % (code, name, i, p["name"]))
    else:
        desc = ("%s%s第 %d 节%s，先看速记卡再做 %d 道题，都带解析，做错自动进错题本。"
                "免费，不用注册。" % (code, name, i, p["name"], nq))
    canon = "%s/daoyou/%s/%s/" % (BASE, slug, p["slug"])

    out = [head(title, desc, canon, 3), shell_open(),
           crumb([("学习路线", "/daoyou/"), (code, "/daoyou/%s/" % slug),
                  (p["name"], None)])]

    out.append("""
  <div style="padding:14px 22px 6px;">
    <div style="font-family:{mono};font-size:11px;color:{muted3};margin-bottom:6px;">{code} · 第 {i} 节 / 共 {np} 节</div>
    <h1 style="margin:0 0 4px;font-family:{serif};font-size:23px;line-height:1.45;font-weight:900;">{pn}</h1>
    <div style="font-family:{mono};font-size:12px;color:{muted3};">{meta}</div>
  </div>
""".format(serif=SERIF, mono=MONO, code=esc(code), i=i, np=len(points),
           pn=esc(p["name"]), muted3=MUTED3,
           meta=("没有题" if p.get("noQuiz") else "%d 题" % nq)))

    # 本节进度。没做过题时不出现。
    if not p.get("noQuiz"):
        out.append("""
  <div style="padding:12px 22px 0;">
    <div class="dy-point-prog" data-point="{ps}" data-total="{nq}" style="display:none;background:{white};border:1px solid {rule};border-radius:12px;padding:14px 16px;"></div>
  </div>
""".format(ps=esc(p["slug"]), nq=nq, white=WHITE, rule=RULE))

    out.append('\n  <div style="padding:16px 22px 0;">\n')
    out.append(facts_card(p["facts"]))
    if p.get("noQuiz"):
        out.append("""
      <div style="border-left:3px solid {chip};padding:2px 0 2px 12px;font-size:12.5px;color:{muted2};line-height:1.8;margin-bottom:4px;">{why}</div>
""".format(chip=AC_CHIP, muted2=MUTED2, why=esc(p.get("noQuizWhy", "这一节不出题。"))))
    for seq, q in enumerate(p["questions"], 1):
        out.append(question_card(q, seq, slug, p["slug"]))
    out.append("  </div>\n")

    # 上一节 / 下一节。最后一节接下一科，第一节的「上一节」回目录。
    prv = points[i - 2] if i > 1 else None
    nxt = points[i] if i < len(points) else None
    if nxt:
        big_label, big_href = ("下一节 %s →" % nxt["name"],
                               "/daoyou/%s/%s/" % (slug, nxt["slug"]))
    else:
        idx = [s["slug"] for s in subjects].index(slug)
        nxt_s = subjects[idx + 1] if idx + 1 < len(subjects) else None
        if nxt_s:
            big_label, big_href = ("%s 完，接着看 %s →" % (code, nxt_s["code"]),
                                   "/daoyou/%s/" % nxt_s["slug"])
        else:
            big_label, big_href = "笔试四科看完了，去练英语现场 →", "/daoyou/english/"
    small = []
    if prv:
        small.append('<a href="/daoyou/%s/%s/" style="flex:1;text-align:center;padding:11px;'
                     'border-radius:10px;border:1px solid %s;background:%s;font-size:13.5px;'
                     'color:%s;">← %s</a>' % (esc(slug), esc(prv["slug"]), RULE, WHITE,
                                              MUTED, esc(prv["name"])))
    small.append('<a href="/daoyou/%s/" style="flex:1;text-align:center;padding:11px;'
                 'border-radius:10px;border:1px solid %s;background:%s;font-size:13.5px;'
                 'color:%s;">回%s目录</a>' % (esc(slug), RULE, WHITE, MUTED, esc(code)))
    out.append("""
  <div style="padding:26px 22px 0;">
    <a href="{href}" style="display:block;text-align:center;padding:14px;border-radius:10px;background:{ac};color:{paper};font-size:15px;font-weight:700;letter-spacing:1px;">{label}</a>
    <div style="display:flex;gap:10px;margin-top:10px;">{small}</div>
  </div>
""".format(href=big_href, label=esc(big_label), ac=AC, paper=PAPER,
           small="".join(small)))

    out.append(shell_close(3))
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
    desc = ("按考纲拆开的导游资格考试复习站，笔试四科 %d 个知识点 %d 道题，%d 篇上海景点"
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
        <div style="font-size:12.5px;color:{muted2};margin-top:4px;line-height:1.6;">机考流程、九项分值、{ns} 篇讲解词、{nc} 张问答闪卡</div>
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
      <div style="font-size:13px;color:{border6};line-height:1.9;">笔试四科一节一页，每节先看速记卡，看完就在下面做题，做完点下一节接着走。做错的自动进错题本，隔天回来重做。<br><br>英语现场那条线不一样。讲解词不能只用眼睛看，得出声念，念到不看稿能起头。问答闪卡先自己答一遍再翻参考，答不上来的标出来。<br><br>进度存在你这台设备的浏览器里，不上传，也不用注册。想分享给朋友，把网址发过去就行，各自的进度互不打架。</div>
    </div>
  </div>
""".format(ink=INK, paper=PAPER, serif=SERIF, border6=BORDER6))

    out.append(shell_close(1))
    return "".join(out)


# ——————————————————————— 英语现场总览 ———————————————————————

# 2026 年上海现场考试大纲（英语类）的分值构成。出处见 docs/daoyou-kaogang-2026.md。
CRITERIA = [
    ("上海城市概况讲解", "1 题", "10 分", "城市定位、地理环境、历史沿革、面积人口、行政区划、市标市花、旅游资源、城市精神"),
    ("上海文化旅游概况讲解", "1 题", "10 分", "红色文化、海派文化、江南文化三选一，讲总体概况就行，不用细讲某个知识点"),
    ("景点讲解", "2 题", "20 分", "从外滩、人民广场、陆家嘴、豫园、玉佛寺五个景区里抽"),
    ("综合知识问答", "1 题", "5 分", "一江一河、南京路步行街、徐家汇源、朱家角古镇、上海国际旅游度假区、石库门建筑等"),
    ("导游服务规范", "1 题", "10 分", "地陪全陪领队的服务程序、讲解方法、各类团的接待技巧、集体间的合作"),
    ("特殊问题处理与应变能力", "1 题", "5 分", "游客的个性化要求，以及漏接、误机、走失、丢证件、患病这类旅游故障"),
    ("礼貌礼仪", "全程考核", "5 分", "礼貌用语、态度、着装、举止，从进场那一刻就开始算"),
    ("口译", "中译外、外译中各 1 题", "20 分", "外译中要先朗读后口译，占五分之一，最容易被忽略"),
    ("语言表达能力", "不单独出题", "25 分", "其中 10 分已计入讲解题，另 15 分是其他题目的语言综合得分"),
]

AREAS = ["外滩景区", "人民广场景区", "陆家嘴景区", "豫园景区", "玉佛寺景区"]

def build_english(spots, oral):
    title = "英语导游现场考试 — 机考流程、分值构成与景点讲解词｜方拓"
    desc = ("2026 年上海现场考试外语类怎么考，机考流程和九项分值构成逐条拆开，"
            "%d 篇上海景点英文讲解词中英对照带词条，%d 张英文问答闪卡。免费，不用注册。"
            % (len(spots), len(oral["cards"])))
    canon = BASE + "/daoyou/english/"

    out = [head(title, desc, canon, 2), shell_open(), sitenav("english")]

    out.append("""
  <div style="padding:20px 22px 6px;">
    <h1 style="margin:0 0 10px;font-family:{serif};font-size:25px;line-height:1.45;font-weight:900;">英语现场考试<br>对着麦克风讲的那 25 分钟</h1>
    <div style="font-size:14px;color:{muted};line-height:1.8;">按 2026 年上海现场考试大纲，这一科是机考。全程录制视频，考生佩戴收声麦克风，站立在指定区域读题并答题，题目当天由机考系统抽取。外语类答题时间不少于 25 分钟，满分 100 分，全程用英语作答。</div>
  </div>

  <div style="padding:16px 22px 0;">
    <div style="background:{tint};border:1px solid {chip};border-radius:12px;padding:16px;">
      <div style="font-family:{serif};font-size:16px;font-weight:900;margin-bottom:9px;">这一科怎么进行</div>
      <div style="display:flex;flex-direction:column;gap:7px;">
        <div style="display:flex;gap:9px;align-items:flex-start;font-size:13px;line-height:1.8;color:{deep};"><span style="flex-shrink:0;width:5px;height:5px;border-radius:50%;background:{ac};margin-top:10px;"></span><span style="flex:1;">机考，不是面对考官问答。屏幕上出题，你对着麦克风讲。</span></div>
        <div style="display:flex;gap:9px;align-items:flex-start;font-size:13px;line-height:1.8;color:{deep};"><span style="flex-shrink:0;width:5px;height:5px;border-radius:50%;background:{ac};margin-top:10px;"></span><span style="flex:1;">全程录像，站立答题，礼貌礼仪从进场那一刻就开始算分。</span></div>
        <div style="display:flex;gap:9px;align-items:flex-start;font-size:13px;line-height:1.8;color:{deep};"><span style="flex-shrink:0;width:5px;height:5px;border-radius:50%;background:{ac};margin-top:10px;"></span><span style="flex:1;">答题时间不少于 25 分钟，备考景区不少于 5 个。</span></div>
        <div style="display:flex;gap:9px;align-items:flex-start;font-size:13px;line-height:1.8;color:{deep};"><span style="flex-shrink:0;width:5px;height:5px;border-radius:50%;background:{ac};margin-top:10px;"></span><span style="flex:1;">考前用全国导游资格考试网上报名系统上海首页的在线模拟练习功能走一遍流程。</span></div>
      </div>
    </div>
  </div>
""".format(serif=SERIF, muted=MUTED, tint=AC_TINT, chip=AC_CHIP, deep=AC_DEEP, ac=AC))

    rows = []
    for cn, n, score, note in CRITERIA:
        rows.append("""
      <div style="background:{white};border:1px solid {rule};border-radius:10px;padding:12px 14px;">
        <div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;">
          <span style="font-size:14.5px;font-weight:700;line-height:1.5;">{cn}</span>
          <span style="flex-shrink:0;font-family:{mono};font-size:12.5px;color:{ac};font-weight:700;">{score}</span>
        </div>
        <div style="font-family:{mono};font-size:11px;color:{muted3};line-height:1.5;margin-top:2px;">{n}</div>
        <div style="font-size:12.5px;color:{muted};line-height:1.7;margin-top:6px;">{note}</div>
      </div>""".format(white=WHITE, rule=RULE, mono=MONO, ac=AC, muted3=MUTED3, muted=MUTED,
                       cn=esc(cn), n=esc(n), score=esc(score), note=esc(note)))
    out.append("""
  <div style="padding:24px 22px 0;">
    <h2 style="font-family:{serif};font-size:18px;font-weight:900;margin:0 0 4px;">100 分是怎么分的</h2>
    <div style="font-size:12.5px;color:{muted2};line-height:1.7;margin-bottom:12px;">照 2026 年上海现场考试大纲英语类的分值抄的。口译 20 分，两块概况讲解合起来 20 分，这三项加起来比景点讲解还多。下面九项直接加起来是 110，因为语言表达那 25 分里有 10 分已经算进讲解题，只有 15 分另计，减掉重复的 10 分正好 100。</div>
    <div style="display:flex;flex-direction:column;gap:8px;">{rows}
    </div>
  </div>
""".format(serif=SERIF, muted2=MUTED2, rows="".join(rows)))

    out.append("""
  <div style="padding:20px 22px 0;">
    <div style="background:{tint};border:1px solid {chip};border-radius:12px;padding:16px;">
      <div style="font-family:{serif};font-size:16px;font-weight:900;margin-bottom:4px;">抽一处练</div>
      <div style="font-size:12.5px;color:{deep};line-height:1.7;margin-bottom:12px;">景点讲解 2 题从五个景区里抽。按下去随机给一处，掐三分钟，别看稿。</div>
      <div class="dy-draw-out" style="display:none;background:{white};border:1px solid {bd};border-radius:10px;padding:14px 16px;margin-bottom:10px;"></div>
      <button type="button" class="dy-draw dy-fold" style="width:100%;text-align:center;padding:12px;border:0;border-radius:8px;background:{ac};color:{paper};font-size:14.5px;font-weight:700;letter-spacing:1px;cursor:pointer;">抽一个景点</button>
    </div>
  </div>
""".format(tint=AC_TINT, chip=AC_CHIP, deep=AC_DEEP, white=WHITE, bd=AC_BD,
           ac=AC, paper=PAPER, serif=SERIF))

    def spot_card(sp):
        return """
        <a href="/daoyou/english/{slug}/" class="dy-spot" data-spot="{slug}" style="display:flex;align-items:center;gap:12px;background:{white};border:1px solid {rule};border-radius:10px;padding:12px 14px;">
          <span class="dy-spot-mark" style="flex-shrink:0;width:3px;height:34px;border-radius:2px;background:#E0DCD1;"></span>
          <span style="flex:1;min-width:0;">
            <span style="display:block;font-size:14.5px;font-weight:700;line-height:1.45;">{en}</span>
            <span style="display:block;font-size:13px;color:{muted2};line-height:1.5;">{cn}</span>
          </span>
          <span class="dy-spot-state" style="flex-shrink:0;font-size:11px;line-height:1;padding:4px 9px;border-radius:999px;background:{paper2};color:{muted3};">没动</span>
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="{border6}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;"><polyline points="9 18 15 12 9 6"></polyline></svg>
        </a>""".format(slug=esc(sp["slug"]), white=WHITE, rule=RULE, en=esc(sp["en"]),
                       cn=esc(sp["cn"]), muted2=MUTED2, paper2=PAPER2, muted3=MUTED3,
                       border6=BORDER6)

    out.append("""
  <div style="padding:26px 22px 0;">
    <h2 style="font-family:{serif};font-size:18px;font-weight:900;margin:0 0 4px;">景点讲解的五个景区</h2>
    <div style="font-size:12.5px;color:{muted2};line-height:1.7;margin-bottom:14px;">大纲给英语类划的就是这五个，2 题 20 分从这里出。</div>
    <div class="dy-spot-filter dy-fold" style="display:flex;gap:6px;margin-bottom:12px;flex-wrap:wrap;"></div>
""".format(serif=SERIF, muted2=MUTED2))

    in_scope = [sp for sp in spots if sp.get("scope") == "景点讲解"]
    for area in AREAS:
        got = [sp for sp in in_scope if sp.get("area") == area]
        cards = "".join(spot_card(sp) for sp in got) or (
            '\n        <div style="font-size:12.5px;color:%s;line-height:1.7;background:%s;'
            'border:1px dashed %s;border-radius:10px;padding:12px 14px;">这个景区的讲解词还没写。</div>'
            % (MUTED3, PAPER2, BORDER6))
        out.append("""
    <div style="margin-bottom:16px;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;margin-bottom:8px;">
        <span style="font-family:{serif};font-size:15px;font-weight:700;">{area}</span>
        <span style="flex-shrink:0;font-family:{mono};font-size:11px;color:{muted5};">{n}</span>
      </div>
      <div class="dy-spot-list" style="display:flex;flex-direction:column;gap:8px;">{cards}
      </div>
    </div>
""".format(serif=SERIF, mono=MONO, muted5=MUTED5, area=esc(area),
           n=("%d 篇" % len(got)) if got else "还没写", cards=cards))
    out.append("  </div>\n")

    by = {}
    for sp in spots:
        if sp.get("scope") != "景点讲解":
            by.setdefault(sp.get("scope", "课外"), []).append(sp)
    if by:
        out.append("""
  <div style="padding:14px 22px 0;">
    <h2 style="font-family:{serif};font-size:18px;font-weight:900;margin:0 0 12px;">不在景点讲解范围里的</h2>
""".format(serif=SERIF))
        for scope, label in [("综合知识", "属于综合知识问答的范围，那一项只有 1 题 5 分，讲三五句说清楚就够"),
                             ("课外", "英语类不考这几处，中文类考区的范围更宽。留着当背景知识和练口语的材料")]:
            got = by.get(scope) or []
            if not got:
                continue
            out.append("""
    <div style="margin-bottom:16px;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;margin-bottom:4px;">
        <span style="font-family:{serif};font-size:15px;font-weight:700;">{scope}</span>
        <span style="flex-shrink:0;font-family:{mono};font-size:11px;color:{muted5};">{n} 篇</span>
      </div>
      <div style="font-size:12px;color:{muted3};line-height:1.65;margin-bottom:8px;">{label}</div>
      <div class="dy-spot-list" style="display:flex;flex-direction:column;gap:8px;">{cards}
      </div>
    </div>
""".format(serif=SERIF, mono=MONO, muted5=MUTED5, muted3=MUTED3, scope=esc(scope),
           label=esc(label), n=len(got), cards="".join(spot_card(sp) for sp in got)))
        out.append("  </div>\n")

    out.append("""
  <div style="padding:14px 22px 0;">
    <div style="border-left:3px solid {chip};padding:2px 0 2px 12px;font-size:12.5px;color:{muted2};line-height:1.8;">景区和篇目照 2026 年上海现场考试大纲英语类抄的。每年报名后要拿当年的大纲再对一遍。</div>
  </div>

  <div style="padding:20px 22px 0;">
    <a href="/daoyou/english/gaikuang/" style="display:block;background:{tint2};border:1px solid {chip2};border-radius:12px;padding:16px;margin-bottom:10px;">
      <div style="font-family:{serif};font-size:16px;font-weight:900;margin-bottom:6px;">概况讲解，两题 20 分</div>
      <div style="font-size:13px;color:{deep2};line-height:1.8;">城市概况 1 题 10 分，文化旅游概况 1 题 10 分，红色、海派、江南三选一。四篇中英对照都在这儿。</div>
    </a>
    <a href="/daoyou/english/kouyi/" style="display:block;background:{tint2};border:1px solid {chip2};border-radius:12px;padding:16px;margin-bottom:10px;">
      <div style="font-family:{serif};font-size:16px;font-weight:900;margin-bottom:6px;">口译，两题 20 分</div>
      <div style="font-size:13px;color:{deep2};line-height:1.8;">中译外、外译中各 1 题，外译中要先朗读后口译。占五分之一，最容易被漏掉。</div>
    </a>
    <a href="/daoyou/oral/" style="display:block;background:{ink};border-radius:12px;padding:18px;color:{paper};">
      <div style="font-family:{serif};font-size:17px;font-weight:900;margin-bottom:8px;">服务规范加应变，一共 15 分</div>
      <div style="font-size:13px;color:{border6};line-height:1.8;margin-bottom:14px;">导游服务规范 1 题 10 分，特殊问题处理与应变能力 1 题 5 分。{n} 张闪卡按类分好了，先自己答再翻参考。</div>
      <span style="display:block;text-align:center;padding:11px;border-radius:8px;background:{brand};color:{paper};font-size:14px;font-weight:700;">去看问答闪卡</span>
    </a>
  </div>
""".format(chip=AC_CHIP, muted2=MUTED2, ink=INK, paper=PAPER, serif=SERIF,
           border6=BORDER6, brand=BRAND, n=len(oral["cards"]),
           tint2=AC_TINT, chip2=AC_CHIP, deep2=AC_DEEP))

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


def build_spot(spot, prev_s, next_s, base="/daoyou/english/", depth=3,
               crumbs=None, kindWord="讲解词"):
    title = "%s %s 英文%s — 中英对照带词条｜方拓" % (spot["cn"], spot["en"], kindWord)
    desc = ("外语类导游资格现场考试用的%s英文讲解词，%d 段中英对照，%d 个词条带音标和例句，"
            "另附讲解骨架。免费，不用注册。"
            % (spot["cn"], len(spot["paragraphs"]), len(spot["words"])))
    canon = "%s%s%s/" % (BASE, base, spot["slug"])
    wc = word_count(spot)

    out = [head(title, desc, canon, depth), shell_open(),
           crumb(crumbs or [("学习路线", "/daoyou/"), ("英语现场", "/daoyou/english/"),
                            (spot["cn"], None)])]

    out.append("""
  <div style="padding:14px 22px 6px;">
    <h1 style="margin:0 0 2px;font-size:26px;line-height:1.35;font-weight:700;letter-spacing:0.2px;">{en}</h1>
    <div style="font-family:{serif};font-size:18px;font-weight:700;color:{muted};margin-bottom:12px;">{cn}</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;font-family:{mono};font-size:10.5px;color:{ac};">
      <span style="background:{tint};border-radius:4px;padding:3px 9px;">建议 {min} 分钟</span>
      <span style="background:{tint};border-radius:4px;padding:3px 9px;">{wc} words</span>
      <span style="background:{tint};border-radius:4px;padding:3px 9px;">{nw} 个词条</span>
      <span style="background:{scopeBg};color:{scopeFg};border-radius:4px;padding:3px 9px;">{scopeTag}</span>
    </div>
  </div>
""".format(en=esc(spot["en"]), cn=esc(spot["cn"]), serif=SERIF, muted=MUTED,
           mono=MONO, ac=AC, tint=AC_TINT, min=spot.get("minutes", 3), wc=wc,
           nw=len(spot["words"]),
           scopeTag=esc((spot.get("area") or spot.get("scope") or "").replace("景区", "") or "课外"),
           scopeBg=(AC_TINT if spot.get("scope") == "景点讲解" else PAPER2),
           scopeFg=(AC if spot.get("scope") == "景点讲解" else MUTED3)))

    sk = "".join('<span style="font-size:12px;line-height:1;padding:6px 10px;border-radius:6px;'
                 'background:%s;color:%s;">%s</span>' % (PAPER2, INK3, esc(k))
                 for k in spot["skeleton"])
    if spot.get("scopeNote"):
        out.append("""
  <div style="padding:14px 22px 0;">
    <div style="border-left:3px solid {chip};padding:2px 0 2px 12px;font-size:12.5px;color:{muted2};line-height:1.8;">{note}</div>
  </div>
""".format(chip=AC_CHIP, muted2=MUTED2, note=esc(spot["scopeNote"])))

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
        nav.append('<a href="%s%s/" style="flex:1;text-align:center;padding:12px;'
                   'border-radius:10px;border:1px solid %s;background:%s;font-size:13.5px;'
                   'color:%s;">← %s</a>' % (base, prev_s["slug"], RULE, WHITE, MUTED, esc(prev_s["cn"])))
    if next_s:
        nav.append('<a href="%s%s/" style="flex:1;text-align:center;padding:12px;'
                   'border-radius:10px;border:1px solid %s;background:%s;font-size:13.5px;'
                   'color:%s;">%s →</a>' % (base, next_s["slug"], RULE, WHITE, MUTED, esc(next_s["cn"])))
    out.append("""
  <div style="padding:20px 22px 0;">
    <button type="button" class="dy-spot-done dy-fold" data-spot="{slug}" style="width:100%;text-align:center;padding:13px;border-radius:10px;border:1px solid {bd};background:{tint};color:{ac};font-size:14px;font-weight:700;cursor:pointer;margin-bottom:10px;">标记这篇已背</button>
    <div style="display:flex;gap:10px;">{nav}</div>
  </div>
""".format(slug=esc(spot["slug"]), bd=AC_BD, tint=AC_TINT, ac=AC, nav="".join(nav)))

    out.append(shell_close(depth))
    return "".join(out)


# ——————————————————————— 概况讲解 ———————————————————————

def build_overview(items):
    title = "上海概况讲解 — 城市概况与红色、海派、江南三条文化线｜方拓"
    desc = ("外语类导游资格现场考试的两道概况讲解题共 20 分，上海城市概况 1 题 10 分，"
            "上海文化旅游概况 1 题 10 分，红色、海派、江南三选一。四篇中英对照讲解词带词条。")
    canon = BASE + "/daoyou/english/gaikuang/"

    out = [head(title, desc, canon, 3), shell_open(),
           crumb([("学习路线", "/daoyou/"), ("英语现场", "/daoyou/english/"), ("概况讲解", None)])]
    out.append("""
  <div style="padding:14px 22px 6px;">
    <h1 style="margin:0 0 10px;font-family:{serif};font-size:25px;line-height:1.45;font-weight:900;">概况讲解<br>两题 20 分，最容易被漏掉</h1>
    <div style="font-size:14px;color:{muted};line-height:1.8;">大纲把概况讲解排在景点讲解前面。上海城市概况 1 题 10 分，上海文化旅游概况 1 题 10 分。加起来跟景点讲解一样多，很多人只顾着背景点，这 20 分就白丢了。</div>
  </div>

  <div style="padding:16px 22px 0;">
    <div style="background:{tint};border:1px solid {chip};border-radius:12px;padding:16px;">
      <div style="font-family:{serif};font-size:16px;font-weight:900;margin-bottom:9px;">城市概况要盖到的八项</div>
      <div style="display:flex;flex-wrap:wrap;gap:6px;">
        <span style="font-size:12px;line-height:1;padding:6px 10px;border-radius:6px;background:{white};color:{ink3};">城市定位</span>
        <span style="font-size:12px;line-height:1;padding:6px 10px;border-radius:6px;background:{white};color:{ink3};">地理环境</span>
        <span style="font-size:12px;line-height:1;padding:6px 10px;border-radius:6px;background:{white};color:{ink3};">历史沿革</span>
        <span style="font-size:12px;line-height:1;padding:6px 10px;border-radius:6px;background:{white};color:{ink3};">面积人口</span>
        <span style="font-size:12px;line-height:1;padding:6px 10px;border-radius:6px;background:{white};color:{ink3};">行政区划</span>
        <span style="font-size:12px;line-height:1;padding:6px 10px;border-radius:6px;background:{white};color:{ink3};">市标市花</span>
        <span style="font-size:12px;line-height:1;padding:6px 10px;border-radius:6px;background:{white};color:{ink3};">旅游资源</span>
        <span style="font-size:12px;line-height:1;padding:6px 10px;border-radius:6px;background:{white};color:{ink3};">城市精神</span>
      </div>
      <div style="font-size:12.5px;color:{deep};line-height:1.8;margin-top:11px;">这八项是大纲原文列的，讲的时候一项都别落。文化旅游概况那一题从红色、海派、江南里抽一条，讲总体概况就行，不用把某个知识点讲深。</div>
    </div>
  </div>

  <div style="padding:22px 22px 0;">
    <div style="display:flex;flex-direction:column;gap:8px;">
""".format(serif=SERIF, muted=MUTED, tint=AC_TINT, chip=AC_CHIP, white=WHITE,
           ink3=INK3, deep=AC_DEEP))
    for it in items:
        out.append("""
      <a href="/daoyou/english/gaikuang/{slug}/" class="dy-spot" data-spot="ov-{slug}" style="display:flex;align-items:center;gap:12px;background:{white};border:1px solid {rule};border-radius:10px;padding:13px 15px;">
        <span class="dy-spot-mark" style="flex-shrink:0;width:3px;height:38px;border-radius:2px;background:#E0DCD1;"></span>
        <span style="flex:1;min-width:0;">
          <span style="display:block;font-family:{serif};font-size:15.5px;font-weight:700;line-height:1.45;">{cn}</span>
          <span style="display:block;font-size:12.5px;color:{muted2};line-height:1.5;">{en}</span>
          <span style="display:block;font-family:{mono};font-size:10.5px;color:{ac};line-height:1.5;margin-top:3px;">{score}</span>
        </span>
        <span class="dy-spot-state" style="flex-shrink:0;font-size:11px;line-height:1;padding:4px 9px;border-radius:999px;background:{paper2};color:{muted3};">没动</span>
      </a>""".format(slug=esc(it["slug"]), white=WHITE, rule=RULE, serif=SERIF,
                     cn=esc(it["cn"]), en=esc(it["en"]), muted2=MUTED2, mono=MONO, ac=AC,
                     score=esc(it.get("score", "")), paper2=PAPER2, muted3=MUTED3))
    out.append("""
    </div>
  </div>

  <div style="padding:20px 22px 0;">
    <div style="border-left:3px solid {chip};padding:2px 0 2px 12px;font-size:12.5px;color:{muted2};line-height:1.8;">文化旅游概况三条线只会抽一条，但抽哪条不由你定，三条都要能开口。三篇的骨架都放在各自页面顶上，背不动整篇就先背骨架。</div>
  </div>

  <div style="padding:20px 22px 0;">
    <div style="display:flex;gap:10px;">
      <a href="/daoyou/english/" style="flex:1;text-align:center;padding:12px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;color:{muted};">回英语现场</a>
      <a href="/daoyou/english/kouyi/" style="flex:1;text-align:center;padding:12px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;color:{muted};">口译练习</a>
    </div>
  </div>
""".format(chip=AC_CHIP, muted2=MUTED2, rule=RULE, white=WHITE, muted=MUTED))
    out.append(shell_close(3))
    return "".join(out)


# ——————————————————————— 口译 ———————————————————————

def build_interp(data):
    n = len(data["cn2en"]) + len(data["en2cn"])
    title = "英语导游口译练习 — 中译外、外译中各 10 分｜方拓"
    desc = ("外语类导游资格现场考试的口译占 20 分，中译外、外译中各 1 题，外译中须先朗读后口译。"
            "%d 段练习材料，先自己口译再对参考译文。免费，不用注册。" % n)
    canon = BASE + "/daoyou/english/kouyi/"

    out = [head(title, desc, canon, 3), shell_open(),
           crumb([("学习路线", "/daoyou/"), ("英语现场", "/daoyou/english/"), ("口译", None)])]
    out.append("""
  <div style="padding:14px 22px 6px;">
    <h1 style="margin:0 0 10px;font-family:{serif};font-size:25px;line-height:1.45;font-weight:900;">口译<br>两题 20 分，占五分之一</h1>
    <div style="font-size:14px;color:{muted};line-height:1.8;">中译外、外译中各 1 题，每题 10 分。大纲的要求是全面、准确、顺畅地转述原文内容。<b style="color:{ink2};">外译中那一题要先朗读原文，再口译。</b></div>
  </div>

  <div style="padding:16px 22px 0;">
    <div style="background:{tint};border:1px solid {chip};border-radius:12px;padding:16px;">
      <div style="font-family:{serif};font-size:16px;font-weight:900;margin-bottom:9px;">怎么练</div>
      <div style="display:flex;flex-direction:column;gap:7px;">
        <div style="display:flex;gap:9px;align-items:flex-start;font-size:13px;line-height:1.8;color:{deep};"><span style="flex-shrink:0;width:5px;height:5px;border-radius:50%;background:{ac};margin-top:10px;"></span><span style="flex:1;">先把原文读一遍，读的时候就在心里定住数字、人名和年份。</span></div>
        <div style="display:flex;gap:9px;align-items:flex-start;font-size:13px;line-height:1.8;color:{deep};"><span style="flex-shrink:0;width:5px;height:5px;border-radius:50%;background:{ac};margin-top:10px;"></span><span style="flex:1;">出声译一遍，别在心里默译。考场上是要开口的。</span></div>
        <div style="display:flex;gap:9px;align-items:flex-start;font-size:13px;line-height:1.8;color:{deep};"><span style="flex-shrink:0;width:5px;height:5px;border-radius:50%;background:{ac};margin-top:10px;"></span><span style="flex:1;">译完再翻参考。参考是给你搭句子用的，不是标准答案，意思到了就算过。</span></div>
        <div style="display:flex;gap:9px;align-items:flex-start;font-size:13px;line-height:1.8;color:{deep};"><span style="flex-shrink:0;width:5px;height:5px;border-radius:50%;background:{ac};margin-top:10px;"></span><span style="flex:1;">卡住的地方标出来，隔天只看标过的那几段。</span></div>
      </div>
    </div>
  </div>
""".format(serif=SERIF, muted=MUTED, ink2=INK2, tint=AC_TINT, chip=AC_CHIP,
           deep=AC_DEEP, ac=AC))

    for key, title2, note, srcLabel, refLabel in [
        ("cn2en", "中译外", "看中文原文，口译成英文。", "中文原文", "英文参考"),
        ("en2cn", "外译中", "先把英文原文朗读一遍，再口译成中文。朗读这一步是大纲写明的，别省。", "英文原文", "中文参考")]:
        out.append("""
  <div style="padding:24px 22px 0;">
    <div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;margin-bottom:4px;">
      <h2 style="font-family:{serif};font-size:18px;font-weight:900;margin:0;">{t}</h2>
      <span style="flex-shrink:0;font-family:{mono};font-size:11px;color:{ac};">1 题 10 分</span>
    </div>
    <div style="font-size:12.5px;color:{muted2};line-height:1.7;margin-bottom:12px;">{note}</div>
    <div class="dy-card-list" style="display:flex;flex-direction:column;gap:10px;">
""".format(serif=SERIF, mono=MONO, ac=AC, muted2=MUTED2, t=title2, note=esc(note)))
        for it in data[key]:
            out.append("""
      <div class="dy-card" id="k-{cid}" data-card="{cid}" data-cat="{t}" style="scroll-margin-top:64px;background:{white};border:1px solid {rule};border-radius:14px;padding:17px;">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:11px;">
          <span style="font-family:{mono};font-size:10.5px;color:{ac};background:{tint};border-radius:4px;padding:3px 9px;">{topic}</span>
          <button type="button" class="dy-card-mark dy-fold" style="flex-shrink:0;font-size:11.5px;line-height:1;padding:5px 10px;border-radius:999px;border:1px solid {rule};background:{white};color:{muted};cursor:pointer;">还不熟</button>
        </div>
        <div style="font-size:12px;color:{muted2};margin-bottom:6px;">{srcLabel}</div>
        <div style="font-size:15px;line-height:1.85;color:{ink};">{src}</div>
        <div class="dy-card-hint" style="font-size:13px;color:{muted2};line-height:1.8;margin-top:11px;">{note2}</div>
        <button type="button" class="dy-card-flip dy-fold" style="width:100%;text-align:center;margin-top:14px;padding:11px;border-radius:9px;border:1px solid {bd};background:{tint};color:{ac};font-size:13.5px;font-weight:700;cursor:pointer;">译完了，看参考</button>
        <div class="dy-foldable" style="margin-top:14px;border-top:1px solid {paper2};padding-top:13px;">
          <div style="font-size:12px;color:{muted2};margin-bottom:7px;">{refLabel}</div>
          <div style="font-size:14.5px;line-height:1.85;color:{ink2};">{ref}</div>
        </div>
      </div>
""".format(cid=esc(it["id"]), t=title2, white=WHITE, rule=RULE, mono=MONO, ac=AC,
           tint=AC_TINT, muted=MUTED, muted2=MUTED2, ink=INK, ink2=INK2, bd=AC_BD,
           paper2=PAPER2, topic=esc(it["topic"]), src=esc(it["src"]), ref=esc(it["ref"]),
           note2=esc(it["note"]), srcLabel=srcLabel, refLabel=refLabel))
        out.append("    </div>\n  </div>\n")

    out.append("""
  <div style="padding:22px 22px 0;">
    <div style="border-left:3px solid {chip};padding:2px 0 2px 12px;font-size:12.5px;color:{muted2};line-height:1.8;">这些材料照考纲的范围选的，涵盖景点、城市概况、导游服务和游客提问几类。真题的原文不会跟这里一样，练的是把意思稳稳转过去的手感。</div>
  </div>

  <div style="padding:20px 22px 0;">
    <div style="display:flex;gap:10px;">
      <a href="/daoyou/english/gaikuang/" style="flex:1;text-align:center;padding:12px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;color:{muted};">概况讲解</a>
      <a href="/daoyou/english/" style="flex:1;text-align:center;padding:12px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;color:{muted};">回英语现场</a>
    </div>
  </div>
""".format(chip=AC_CHIP, muted2=MUTED2, rule=RULE, white=WHITE, muted=MUTED))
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
    desc = ("外语类导游现场考试的英文问答，应变能力、导游服务规范、综合知识共 %d 张闪卡，"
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
    desc = ("按 2026 年笔试大纲的题型配比组卷，判断 40、单选 90、多选 35，"
            "满分 100 分，交卷出分并给出两科与三种题型的正确率。免费，不用注册。")
    canon = BASE + "/daoyou/moni/"

    out = [head(title, desc, canon, 2), shell_open(), sitenav("moni")]
    out.append("""
  <div style="padding:20px 22px 6px;">
    <h1 style="margin:0 0 10px;font-family:{serif};font-size:25px;line-height:1.45;font-weight:900;">模拟卷</h1>
    <div style="font-size:14px;color:{muted};line-height:1.8;">笔试是两张卷。卷一考科目一加科目二，卷二考科目三加科目四，两科各占 50%。每张卷 165 题、90 分钟、100 分。这里按真实卷面的题型配比从 {nq} 道题里组卷，交完出分，再告诉你哪一科、哪种题型拖后腿。</div>
  </div>

  <div class="dy-mock" style="padding:16px 22px 0;"></div>

  <noscript>
    <div style="padding:16px 22px 0;">
      <div style="background:{white};border:1px solid {rule};border-radius:12px;padding:15px 16px;font-size:13.5px;color:{muted};line-height:1.85;">模拟卷要计时、要按配比组卷、要记你选了什么，这些都得开着 JavaScript 才能做。关掉 JS 的话，四科的题目连着解析都在各科页面上，一样能看。</div>
    </div>
  </noscript>

  <div style="padding:20px 22px 0;">
    <div style="border-left:3px solid {chip};padding:2px 0 2px 12px;font-size:12.5px;color:{muted2};line-height:1.8;">分值照 2026 年笔试大纲，判断题 40 题各 0.5 分，单项选择题 90 题各 0.5 分，多项选择题 35 题各 1 分，满分 100，60 分及格。多选题全对才给分。短卷按同一比例缩，及格线还是 60%。</div>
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


# ——————————————————————— 我的统计 ———————————————————————

def build_tongji():
    title = "我的进度与正确率 — 导游证复习统计｜方拓"
    desc = "四科的做题量与正确率、每一节的薄弱程度、三种题型的表现、模拟卷历次成绩。数据只存在你自己的浏览器里。"
    canon = BASE + "/daoyou/tongji/"
    out = [head(title, desc, canon, 2,
                extra='<meta name="robots" content="noindex,follow">\n'),
           shell_open(), sitenav("tongji")]
    out.append("""
  <div style="padding:20px 22px 6px;">
    <h1 style="margin:0 0 10px;font-family:{serif};font-size:25px;line-height:1.45;font-weight:900;">我的统计</h1>
    <div style="font-size:14px;color:{muted};line-height:1.8;">做了多少、对了多少、哪一节最弱、模拟卷考到几分，都在这儿。数据只存在你这台设备的浏览器里，不上传。</div>
  </div>

  <div class="dy-tongji" style="padding:16px 22px 0;"></div>

  <noscript>
    <div style="padding:16px 22px 0;">
      <div style="background:{white};border:1px solid {rule};border-radius:12px;padding:15px 16px;font-size:13.5px;color:{muted};line-height:1.85;">统计要读浏览器的本地存储，得开着 JavaScript 才能算。</div>
    </div>
  </noscript>

  <div style="padding:20px 22px 0;">
    <div style="display:flex;gap:10px;">
      <a href="/daoyou/" style="flex:1;text-align:center;padding:12px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;color:{muted};">回学习路线</a>
      <a href="/daoyou/cuoti/" style="flex:1;text-align:center;padding:12px;border-radius:10px;border:1px solid {rule};background:{white};font-size:13.5px;color:{muted};">错题本</a>
    </div>
  </div>
""".format(serif=SERIF, muted=MUTED, white=WHITE, rule=RULE))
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
    meta = {"spots": [{"slug": s["slug"], "en": s["en"], "cn": s["cn"],
                       "area": s.get("area", "")}
                      for s in spots if s.get("scope") == "景点讲解"]}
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
            if p.get("noQuiz"):
                if n:
                    problems.append("%s/%s 标了 noQuiz 却带着 %d 题" % (s["slug"], p["slug"], n))
            elif n < 3:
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


def say(msg):
    """打印，管道断了就算了。生成工作已经做完，不该因为 head 截断而中断。"""
    try:
        print(msg)
        sys.stdout.flush()
    except (BrokenPipeError, ValueError, OSError):
        pass


def main():
    subjects = load("subjects/*.json")
    spots = load("spots/*.json")
    overview = load("overview/*.json")
    interp = json.load(io.open(os.path.join(DDIR, "interp.json"), encoding="utf-8"))
    oral = json.load(io.open(os.path.join(DDIR, "oral.json"), encoding="utf-8"))
    if not subjects or not spots:
        say("data/daoyou/ 下没有内容")
        return 1

    problems = audit(subjects, spots + overview, oral)

    write(os.path.join(OUTDIR, "index.html"), build_index(subjects, spots, oral))
    for s in subjects:
        write(os.path.join(OUTDIR, s["slug"], "index.html"), build_subject(s, subjects))
        for i, p in enumerate(s["points"], 1):
            write(os.path.join(OUTDIR, s["slug"], p["slug"], "index.html"),
                  build_point(s, i, p, subjects))
    write(os.path.join(OUTDIR, "english", "index.html"), build_english(spots, oral))
    for i, sp in enumerate(spots):
        write(os.path.join(OUTDIR, "english", sp["slug"], "index.html"),
              build_spot(sp, spots[i - 1] if i else None,
                         spots[i + 1] if i + 1 < len(spots) else None))
    write(os.path.join(OUTDIR, "english", "gaikuang", "index.html"), build_overview(overview))
    for i, it in enumerate(overview):
        write(os.path.join(OUTDIR, "english", "gaikuang", it["slug"], "index.html"),
              build_spot(it, overview[i - 1] if i else None,
                         overview[i + 1] if i + 1 < len(overview) else None,
                         base="/daoyou/english/gaikuang/", depth=4,
                         crumbs=[("学习路线", "/daoyou/"), ("英语现场", "/daoyou/english/"),
                                 ("概况讲解", "/daoyou/english/gaikuang/"), (it["cn"], None)],
                         kindWord="概况讲解词"))
    write(os.path.join(OUTDIR, "english", "kouyi", "index.html"), build_interp(interp))
    write(os.path.join(OUTDIR, "oral", "index.html"), build_oral(oral))
    write(os.path.join(OUTDIR, "moni", "index.html"), build_mock(subjects))
    write(os.path.join(OUTDIR, "tongji", "index.html"), build_tongji())
    write(os.path.join(OUTDIR, "cuoti", "index.html"), build_cuoti())
    write(os.path.join(ROOT, "assets", "daoyou-bank.js"), build_bank(subjects, spots))

    if problems:
        say("自查没过：")
        for p in problems:
            say("  - " + p)
        return 1

    # 派生脚本要先跑完再打汇总。汇总排在前面的话，命令行上一个 `| head -2`
    # 就会在这里把进程 SIGPIPE 掉，gen_css.py 根本轮不到跑，页面少掉整段内联
    # 样式（连 @font-face 一起），推上去还看不出来。2026-08-22 栽过一次。
    for name in ("gen_css.py", "gen_sitemap.py"):
        script = os.path.join(ROOT, "scripts", name)
        if os.path.exists(script):
            subprocess.run([sys.executable, script], cwd=ROOT, check=False)

    n_q = sum(len(p["questions"]) for s in subjects for p in s["points"])
    n_pt = sum(len(s["points"]) for s in subjects)
    say("已生成 /daoyou/：%d 科 %d 个知识点 %d 题，%d 篇讲解词，%d 张闪卡，共 %d 页"
          % (len(subjects), n_pt, n_q, len(spots), len(oral["cards"]),
             1 + len(subjects) + n_pt + 1 + len(spots) + 6 + len(overview)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
