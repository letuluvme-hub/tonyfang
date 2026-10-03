#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 data/practice.json 和 data/practice/*.json 生成练习页，并同步各处派生内容。

    python3 scripts/gen_practice.py

新增一份材料的流程：

  1. 写 data/practice/<slug>.json（正文、词表或题目解答）
  2. 在 data/practice.json 的 items 里加一条
  3. 跑本脚本
  4. 按提示把 llms-full.txt 的摘要补上（长文，脚本只提醒不代写）

脚本重写这几处，不要再手改：

  - lianxi/<slug>.html   整页
  - index.html           首页的练习课程表（practice:start/end 之间）
  - zhongkao.html        练习区的精简入口卡（practice-brief:start/end 之间）
  - llms.txt             「## 中考练习材料」整节
  - sitemap.xml          调 gen_sitemap.py
  - 各页的 css:start/end  调 gen_css.py（新页面要注入 token 与练习页样式）

为什么正文也由脚本生成，而不是像博客那样手写 HTML：同一份词表要同时出现在
正文标注、释义卡数据、文末生词表三个地方，手写必然对不上。博客那边一篇文章
要同步 6 处，已经漏过一次；练习页把这类重复交给脚本，只留一份源 JSON。
"""
import io
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://fangtuo.top"

REG = os.path.join(ROOT, "data/practice.json")
SRC_DIR = os.path.join(ROOT, "data/practice")
OUT_DIR = os.path.join(ROOT, "lianxi")
HOME = os.path.join(ROOT, "index.html")
ZHONGKAO = os.path.join(ROOT, "zhongkao.html")
LLMS = os.path.join(ROOT, "llms.txt")
LLMS_FULL = os.path.join(ROOT, "llms-full.txt")

# 完整课程表写进首页（2026-08-10 起，练习是站点主推）；
# zhongkao 只留一张精简入口卡，专心做 32 篇文章的目录，两页内容不重复。
START = "  <!-- practice:start 由 scripts/gen_practice.py 生成，勿手改 -->"
END = "  <!-- practice:end -->"
# 首页「题库」标签里那张考纲模块表。数字必须从 data/questions/ 数出来 ——
# 之前它写死在脚本里（「11 个知识点各 8 道，88 题」），题库涨到 12 个知识点
# 108 题之后首页整整落后了一轮，没有任何一处会报错。
TIKU_START = "  <!-- tiku:start 由 scripts/gen_practice.py 生成，勿手改 -->"
TIKU_END = "  <!-- tiku:end -->"
MODULES = ["数与运算", "方程与代数", "函数与分析", "图形与几何", "数据整理与概率统计"]
BRIEF_START = "  <!-- practice-brief:start 由 scripts/gen_practice.py 生成，勿手改 -->"
BRIEF_END = "  <!-- practice-brief:end -->"

# 正文里的生词标注：[序号|词形]。词形可以带词尾变化（[3|persuaded]），
# 释义卡按序号取词，所以表里存的是原形，正文显示的是句子里的实际形式。
GLOSS = re.compile(r"\[(\d+)\|([^\]]+)\]")

DISPLAY = "'Noto Serif SC','Songti SC','SimSun',serif"


def read(p):
    return io.open(p, encoding="utf-8").read()


def write(p, s):
    io.open(p, "w", encoding="utf-8").write(s)


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def attr(s):
    return esc(s).replace('"', "&quot;")


def attr_json(obj):
    """把列表塞进 HTML 属性给 practice.js 解析。属性用单引号包，所以只需转义单引号。"""
    return json.dumps(obj, ensure_ascii=False).replace("'", "&#39;")


def load():
    reg = json.loads(read(REG))
    items = []
    for it in reg["items"]:
        path = os.path.join(SRC_DIR, it["slug"] + ".json")
        if not os.path.exists(path):
            sys.exit("缺源文件 data/practice/%s.json" % it["slug"])
        src = json.loads(read(path))
        src.update(it)          # 注册表里的字段优先，标题日期只写一处
        items.append(src)
    return reg["subjects"], items


# ── 页面骨架 ──────────────────────────────────────────────────────────

HEAD = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png">
<title>{title} — 方拓工作室</title>
<meta name="description" content="{desc}">
<meta name="keywords" content="{kw}">
<meta property="og:title" content="{title} — 方拓工作室">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="article">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<link rel="canonical" href="{base}/lianxi/{slug}">
<meta property="og:url" content="{base}/lianxi/{slug}">
<meta property="og:site_name" content="方拓个人工作室">
<meta property="og:locale" content="zh_CN">
<meta property="og:image" content="{base}/assets/og-cover.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="author" content="方拓">
<meta name="theme-color" content="#FAF9F6">
<meta name="format-detection" content="telephone=no">
<link rel="apple-touch-icon" href="../assets/apple-touch-icon.png">
<script type="application/ld+json">{ld}</script>
<style>
.sec-h{{font-family:var(--font-display);font-size:19px;font-weight:900;margin:0 0 10px;
  position:relative;padding-left:18px;line-height:1.45;}}
.sec-h::before{{content:"";position:absolute;left:0;top:0.62em;width:11px;height:2px;
  background:var(--color-tutoring);}}
</style>
</head>
<body>
<div class="shell">

  <header style="display:flex;align-items:center;justify-content:space-between;padding:14px 22px;background:rgba(250,249,246,0.97);position:sticky;top:0;z-index:10;">
    <a href="/" style="display:flex;align-items:center;gap:8px;">
      <div style="width:26px;height:26px;background:var(--color-brand);color:var(--color-paper);font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:15px;font-weight:900;display:flex;align-items:center;justify-content:center;">拓</div>
      <span style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:17px;font-weight:700;letter-spacing:2px;">方拓</span>
    </a>
    <a href="#wechat" data-cta="nav" style="font-size:13px;background:var(--color-ink);color:var(--color-paper);padding:7px 14px;border-radius:999px;">免费咨询</a>
  </header>

  <main>
  <article style="padding:24px 22px 8px;">
{crumb}
"""

TAIL = """{nav}  </article>

  <div style="padding:24px 22px 6px;">
    <div style="background:var(--color-tutoring-tint);border:1px solid var(--color-tutoring-chip);border-radius:14px;padding:22px 20px;text-align:center;">
      <div style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:20px;font-weight:900;margin-bottom:6px;">{cta_h}</div>
      <div style="font-size:13px;color:var(--color-tutoring-deep);margin-bottom:16px;">{cta_p}</div>
      <a href="#wechat" data-cta="price" style="display:block;padding:13px 0;background:var(--color-brand);color:var(--color-paper);font-size:15.5px;font-weight:700;letter-spacing:2px;border-radius:10px;">先做免费学情诊断</a>
      <div style="font-size:12.5px;color:var(--color-muted-2);margin-top:12px;">更多练习材料在<a href="/lianxi/" style="color:var(--color-tutoring);font-weight:600;border-bottom:1px solid var(--color-tutoring-border);">全部练习</a></div>
    </div>
  </div>

  <div id="wechat" style="scroll-margin-top:64px;background:var(--color-ink);padding:34px 22px;text-align:center;position:relative;overflow:hidden;margin-top:20px;">
    <div style="position:absolute;left:-30px;bottom:-46px;font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:170px;font-weight:900;color:rgba(250,249,246,0.045);line-height:1;">拓</div>
    <div style="position:relative;">
      <div style="font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:22px;font-weight:900;color:var(--color-paper);margin-bottom:6px;">练下来还是卡，就来问我。</div>
      <div style="font-size:13px;color:var(--color-muted-3);margin-bottom:18px;">长按识别二维码 · 备注「辅导」</div>
      <div style="width:126px;margin:0 auto 12px;"><img src="../assets/wechat-qr.png" alt="微信二维码" loading="lazy" decoding="async" style="display:block;width:126px;height:126px;border-radius:8px;background:var(--color-paper);"></div>
      <div style="font-size:13px;color:var(--color-border-6);margin-bottom:6px;">微信号：<span style="color:var(--color-paper);font-weight:700;letter-spacing:1px;">15900858511</span>（同手机号）<button class="copy-wx" style="margin-left:8px;font-size:11.5px;font-family:inherit;background:transparent;border:1px solid var(--color-muted);color:var(--color-border-6);padding:2px 10px;border-radius:999px;cursor:pointer;">复制</button></div>
      <div style="font-size:12.5px;color:var(--color-border-6);">15900858511@163.com</div>
    </div>
  </div>
  </main>

  <footer style="padding:20px 22px 32px;background:var(--color-paper-2);">
    <div style="display:flex;gap:18px;flex-wrap:wrap;margin-bottom:12px;font-size:13.5px;">
      <a href="/" style="color:var(--color-muted);">首页</a>
      <a href="/kanban/" style="color:var(--color-muted);">我的看板</a>
      <a href="/zhongkao" style="color:var(--color-muted);">中考干货</a>
      <a href="/tutoring" style="color:var(--color-muted);">辅导介绍</a>
      <a href="/blog/" style="color:var(--color-muted);">实操笔记</a>
    </div>
    <div style="font-size:12px;color:var(--color-muted-3);">© 2026 方拓个人工作室</div>
  </footer>
</div>

<script>
(function () {{
  document.querySelectorAll('.copy-wx').forEach(function (b) {{
    b.addEventListener('click', function () {{
      var t = '15900858511';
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
<script src="../assets/analytics.js" defer></script>
<script src="../assets/contact.js" defer></script>
<script src="../assets/cta-bar.js" defer></script>
<script src="../assets/practice.js" defer></script>
{extra_js}</body>
</html>
"""


def meta_row(pairs):
    """标题下面那行元信息（词数 / 生词数 / 难度）。末尾那枚「已练」徽章由
    practice.js 按本机进度显示，静态 HTML 里它是 hidden 的。"""
    out = ['    <div style="display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-bottom:18px;">']
    for k, v in pairs:
        out.append(
            '      <span style="font-family:var(--font-mono);font-size:10.5px;color:var(--color-tutoring);'
            'background:var(--color-tutoring-tint);border-radius:4px;padding:2px 8px;">%s %s</span>'
            % (esc(k), esc(v))
        )
    out.append('      <span id="done-badge" hidden style="font-family:var(--font-mono);font-size:10.5px;'
               'color:var(--color-paper);background:var(--color-ok);border-radius:4px;padding:2px 8px;">✓ 已练</span>')
    out.append("    </div>")
    return out


def crumb(it, sub):
    """面包屑。前两级可点，科目锚到那一科的分节，末级是当前知识点。

    第二三级 2026-08-20 从「/#lianxi」改到「/lianxi/」：44 条材料那天从网站
    首页搬到了 /lianxi/，各科分节的锚点跟着走，再指首页就落在一个不存在的锚上。
    """
    tail = it.get("point") or it.get("topic", "")
    sep = '<span style="color:var(--color-border-6);margin:0 5px;">›</span>'
    return ('    <nav style="font-size:12.5px;color:var(--color-muted-2);line-height:1.9;">'
            '<a href="/" style="color:var(--color-muted-2);">首页</a>%s'
            '<a href="/lianxi/" style="color:var(--color-muted-2);">全部练习</a>%s'
            '<a href="/lianxi/#lianxi-%s" style="color:var(--color-tutoring);">%s</a>%s'
            '<span style="color:var(--color-muted-3);">%s</span></nav>'
            % (sep, sep, sub["slug"], esc(sub["short"]), sep, esc(tail)))


def series_card(it, sub, mine):
    """同科序列卡。形制沿用博客的 series_nav（圆序号、当前篇标出），
    差别是这里还留了打勾的位置，由 practice.js 按本机进度填。"""
    out = ['    <div style="background:var(--color-white);border:1px solid var(--color-rule);'
           'border-radius:12px;padding:16px 18px;margin:28px 0 12px;">',
           '      <div style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);'
           'letter-spacing:2px;margin-bottom:10px;">%s · 共 %d 篇</div>' % (esc(sub["name"]), len(mine))]
    for k, p in enumerate(mine):
        top = "border-top:1px solid var(--color-paper-3);" if k else ""
        cur = p["slug"] == it["slug"]
        num = ('<span class="seq-n" data-slug="%s" style="flex-shrink:0;width:19px;height:19px;line-height:19px;'
               'text-align:center;border-radius:50%%;background:%s;color:%s;font-family:var(--font-mono);'
               'font-size:11px;">%d</span>'
               % (p["slug"],
                  "var(--color-tutoring)" if cur else "var(--color-tutoring-tint)",
                  "var(--color-paper)" if cur else "var(--color-tutoring)", k + 1))
        if cur:
            out.append('      <div style="display:flex;gap:10px;align-items:baseline;padding:8px 0;%s">%s'
                       '<span style="flex:1;font-size:14px;font-weight:700;color:var(--color-ink);">%s</span>'
                       '<span style="flex-shrink:0;font-size:11.5px;color:var(--color-muted-3);">当前</span></div>'
                       % (top, num, esc(p["navTitle"])))
        else:
            out.append('      <a href="/lianxi/%s" style="display:flex;gap:10px;align-items:baseline;padding:8px 0;%s">%s'
                       '<span style="flex:1;font-size:14px;color:var(--color-ink-3);">%s</span>'
                       '<span style="flex-shrink:0;color:var(--color-muted-5);font-size:13px;">→</span></a>'
                       % (p["slug"], top, num, esc(p["navTitle"])))
    out.append("    </div>")
    return "\n".join(out)


def prev_next(it, mine):
    """上一篇 / 下一篇。本科头尾两端换成回版块和换科的提示，
    不留死角 —— 走到哪一步都有下一步可点。"""
    i = [p["slug"] for p in mine].index(it["slug"])
    prev = mine[i - 1] if i else None
    nxt = mine[i + 1] if i + 1 < len(mine) else None

    def box(side, label, title, href):
        align = "left" if side == "prev" else "right"
        return ('      <a href="%s" style="flex:1;min-width:0;background:var(--color-paper-2);'
                'border-radius:10px;padding:12px 14px;text-align:%s;">'
                '<span style="display:block;font-family:var(--font-mono);font-size:10.5px;'
                'color:var(--color-muted-3);margin-bottom:3px;">%s</span>'
                '<span style="display:block;font-size:13.5px;font-weight:600;color:var(--color-ink-2);'
                'overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">%s</span></a>'
                % (href, align, label, esc(title)))

    out = ['    <div id="pn-nav" style="display:flex;gap:10px;margin:0 0 6px;">']
    out.append(box("prev", "← 上一篇", prev["navTitle"], "/lianxi/" + prev["slug"]) if prev
               else box("prev", "←", "回边读边练", "/#lianxi"))
    out.append(box("next", "下一篇 →", nxt["navTitle"], "/lianxi/" + nxt["slug"]) if nxt
               else box("next", "本科练完了", "换一科 →", "/#lianxi"))
    out.append("    </div>")
    return "\n".join(out)


def howto(steps, title="怎么用这一篇"):
    out = ['    <div style="background:var(--color-paper-2);border-radius:12px;padding:14px 16px;margin:0 0 20px;">',
           '      <div style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);letter-spacing:2px;margin-bottom:9px;">%s</div>' % esc(title)]
    for i, s in enumerate(steps, 1):
        out.append(
            '      <div style="display:flex;gap:9px;align-items:flex-start;margin-bottom:6px;">'
            '<span style="flex-shrink:0;font-family:var(--font-mono);font-size:11.5px;color:var(--color-tutoring);padding-top:2px;">%d</span>'
            '<span style="font-size:13.5px;color:var(--color-ink-3);">%s</span></div>' % (i, esc(s))
        )
    out.append("    </div>")
    return out


# ── 阅读型科目（英语晨读 / 文言文）──────────────────────────────────
# 两科同一形态：正文带可点注释、段落对照译文、文末词表、理解小题。
# 差别集中在文案和词表字段：英语的词带音标（ipa），文言文的词带课内出处
# （source，如「《孙权劝学》学过」）。前端 practice.js 一行不用改，释义卡里
# 那个 if (d.ipa) 的槽位，文言文塞的就是出处。

READING = {
    "english": {
        "badge": "英语晨读",
        "unit": "词数",
        "words_label": "生词",
        "core_label": "核心词",
        "tags": ("核心", "拓展"),
        "vocab_h": "生词表",
        "quiz_note": "三道题只测有没有读懂，不测记不记得单词。",
        "howto": [
            "先整篇读一遍，一个词都别查。读不懂的地方跳过去，只求知道大概在讲什么。",
            "第二遍点开带下划线的生词，读完释义再回到句子里，看它在这句话里是怎么用的。",
            "最后拉到文末的生词表，按「盖住释义」自己回忆一遍，想不起来的点开那一行。",
        ],
        "extra_key": "ipa",
    },
    "wenyan": {
        "badge": "文言晨读",
        "unit": "字数",
        "words_label": "注释",
        "core_label": "课内词",
        "tags": ("课内", "补充"),
        "vocab_h": "实词表",
        "quiz_note": "题目照课外文言文的考法出，断句、实词、内容理解都有。",
        "howto": [
            "先把全文通读一遍，别看注释，只弄清写了谁、他做了什么事。",
            "第二遍点开带下划线的词读注释，出处那栏告诉你这个词在哪篇课文里学过，回想那一句。",
            "最后拉到文末的实词表，盖住释义自己回忆，想不起来的词回到课文原句里再背一遍。",
        ],
        "extra_key": "source",
    },
}


def render_reading(it):
    cfg = READING[it["subject"]]
    out = []

    out.append('    <h1 style="margin:16px 0 4px;font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;font-size:25px;line-height:1.4;font-weight:900;">%s</h1>' % esc(it["title"]))
    out.append('    <div style="font-size:14px;color:var(--color-muted);margin-bottom:12px;">%s</div>' % esc(it["titleCn"]))

    core = sum(1 for w in it["words"] if w.get("core"))
    out += meta_row([
        (cfg["unit"], str(it["words_count"])),
        (cfg["words_label"], "%d 个" % len(it["words"])),
        (cfg["core_label"], "%d 个" % core),
        ("适合", it["grade"]),
    ])
    out.append('    <p style="font-size:15px;line-height:1.85;color:var(--color-ink-2);margin:0 0 20px;">%s</p>' % esc(it["intro"]))

    out += howto(cfg["howto"])

    # 正文。para["text"]（文言文用它放原文）优先，英语的老字段名是 en。
    # 正文整段转义后再替标注：[3|persuade] 里没有 HTML 特殊字符，转义不会破坏
    # 标记。数理那边的题干反过来，允许写 HTML（要用 sup/sub 和 .frac 排式子），
    # 源文件是自己写的，不接受外部输入。
    cn_label = "白话对照" if it["subject"] == "wenyan" else "中文对照"
    for i, para in enumerate(it["paragraphs"]):
        body = GLOSS.sub(
            lambda m: '<button type="button" class="w" data-w="%s">%s</button>' % (m.group(1), m.group(2)),
            esc(para.get("text") or para["en"]),
        )
        # data-tts="para" 是朗读模块认正文的标记（assets/tts.js）。只给英语打，
        # 中文对照那个 div 不带标记，所以不会被读进去。
        tts_attr = ' data-tts="para"' if it["subject"] == "english" else ""
        out.append('    <p%s style="margin:0 0 6px;font-size:16px;line-height:1.85;color:var(--color-ink-2);">%s</p>' % (tts_attr, body))
        out.append('    <button type="button" class="pbtn" data-toggle="cn%d" data-on="收起%s" hidden style="font-size:11.5px;padding:3px 10px;margin:0 0 16px;">%s</button>' % (i, cn_label[:2], cn_label))
        out.append('    <div id="cn%d" style="font-size:13.5px;color:var(--color-muted);margin:0 0 16px;padding-left:10px;border-left:2px solid var(--color-border);">%s</div>' % (i, esc(para["cn"])))

    # 词表
    out.append('    <div style="margin:30px 0 10px;display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap;">')
    out.append('      <h2 class="sec-h" style="margin:0;">%s（%d 个）</h2>' % (cfg["vocab_h"], len(it["words"])))
    out.append('      <button type="button" id="mask-btn" class="pbtn" style="font-size:12px;padding:5px 12px;">盖住释义，自己回忆</button>')
    out.append("    </div>")
    out.append('    <div class="vocab">')
    for w in it["words"]:
        tag = ("core", cfg["tags"][0]) if w.get("core") else ("ext", cfg["tags"][1])
        out.append('      <div class="vocab-row">')
        out.append('        <div><span class="vocab-w">%s</span><span class="vocab-ipa">%s</span><span class="vocab-tag %s">%s</span></div>'
                   % (esc(w["w"]), esc(w.get(cfg["extra_key"], "")), tag[0], tag[1]))
        out.append('        <div class="vocab-cn" style="font-size:14px;color:var(--color-ink-2);margin-top:3px;"><span><span style="font-family:var(--font-mono);font-size:11.5px;color:var(--color-tutoring);margin-right:5px;">%s</span>%s</span></div>'
                   % (esc(w.get("pos", "")), esc(w["cn"])))
        if w.get("note"):
            out.append('        <div style="font-size:12.5px;color:var(--color-muted-2);margin-top:3px;">%s</div>' % esc(w["note"]))
        eg_attr = ' data-tts="eg"' if it["subject"] == "english" else ""
        out.append('        <div%s style="font-size:13px;color:var(--color-muted);margin-top:4px;">%s</div>'
                   % (eg_attr, esc(w.get("eg", ""))))
        out.append("      </div>")
    out.append("    </div>")

    # 理解小题
    if it.get("questions"):
        out.append('    <h2 class="sec-h" style="margin:28px 0 4px;">读懂了没有</h2>')
        out.append('    <div style="font-size:12.5px;color:var(--color-muted-2);margin-bottom:12px;">%s</div>' % cfg["quiz_note"])
        out.append('    <div id="quiz">')
        for qi, q in enumerate(it["questions"]):
            out.append('      <div data-q="%d" data-answer="%d" style="padding:12px 0;border-top:1px solid var(--color-rule);">' % (qi, q["answer"]))
            out.append('        <div style="font-size:14.5px;color:var(--color-ink-2);margin-bottom:9px;">%d. %s</div>' % (qi + 1, esc(q["q"])))
            for oi, opt in enumerate(q["options"]):
                out.append('        <button type="button" data-opt="%d" style="display:block;width:100%%;text-align:left;font-family:inherit;font-size:13.5px;line-height:1.5;background:var(--color-paper);color:var(--color-ink-2);border:1px solid var(--color-border);border-radius:8px;padding:8px 11px;margin-bottom:6px;cursor:pointer;-webkit-appearance:none;appearance:none;">%s</button>'
                           % (oi, esc(opt)))
            out.append('        <div class="why" style="font-size:13px;color:var(--color-muted);background:var(--color-paper-2);border-radius:8px;padding:9px 11px;margin-top:4px;">%s</div>' % esc(q["why"]))
            out.append("      </div>")
        out.append("    </div>")

    # 释义卡数据。放在页面里而不是另发一个请求：一篇文章的词表也就几 KB，
    # 多一次请求反而更慢，而且断网状态下点词就没反应了。
    # 文言文没有音标，把课内出处塞进 ipa 这个槽位 —— practice.js 的释义卡
    # 只认 d.ipa 那一格（等宽小字灰色），出处正好用这个样式，前端不用改。
    dic = {}
    for w in it["words"]:
        d = {k: w.get(k, "") for k in ("w", "pos", "cn", "note", "eg", "egCn")}
        d["ipa"] = w.get(cfg["extra_key"], "")
        dic[str(w["id"])] = d
    out.append('    <script type="application/json" id="gloss-data">%s</script>'
               % json.dumps(dic, ensure_ascii=False).replace("<", "\\u003c"))

    return "\n".join(out) + "\n"


# ── 数理例题 ──────────────────────────────────────────────────────────

# ── 现代文阅读 ────────────────────────────────────────────────────────
# 第三种形态。阅读题的分很少丢在读不懂，丢在答案没按题型组织、写了却没写在
# 得分点上。所以这一类页面的重点不是「答案是什么」，是「四分的题拆成哪几个
# 点、每个点的依据在原文哪一句」。原文段落编号，就是为了让依据能指到某一段。

def render_yuedu(it):
    out = []
    out.append('    <h1 style="margin:16px 0 4px;font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;font-size:25px;line-height:1.4;font-weight:900;">%s</h1>' % esc(it["title"]))
    out.append('    <div style="font-size:14px;color:var(--color-muted);margin-bottom:12px;">%s</div>' % esc(it["titleCn"]))

    total = sum(q["points"] for q in it["questions"])
    out += meta_row([
        ("字数", "%d 字" % it["words_count"]),
        ("题量", "%d 题 / %d 分" % (len(it["questions"]), total)),
        ("适合", it["grade"]),
    ])
    out.append('    <p style="font-size:15px;line-height:1.85;color:var(--color-ink-2);margin:0 0 20px;">%s</p>' % it["intro"])

    out += howto([
        "先限时读完原文，别急着看题。读的时候只标四样，时间地点的转换处、议论抒情的句子、反复出现的东西、人物的动作神态。",
        "每道题先自己在纸上写完整答案，写完再点开对。心里想个大概就去看答案，等于没做。",
        "对答案不是看对错，是逐条比得分点。哪个点没写到，回原文找那一句，问自己当时为什么没往这个角度想。",
    ], "怎么用这一页")

    out.append('    <div style="border-top:2px solid var(--color-ink);padding-top:14px;margin-top:8px;">')
    out.append('      <div style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);letter-spacing:2px;margin-bottom:12px;">原文 · 段号是给你回文找依据用的</div>')
    for i, para in enumerate(it["passage"], 1):
        out.append('      <div style="display:flex;gap:10px;align-items:flex-start;margin-bottom:14px;">')
        out.append('        <span style="flex-shrink:0;width:20px;font-family:var(--font-mono);font-size:11px;color:var(--color-muted-3);padding-top:5px;">%d</span>' % i)
        out.append('        <p style="flex:1;min-width:0;margin:0;font-size:15.5px;line-height:1.9;color:var(--color-ink-2);">%s</p>' % para["text"])
        out.append("      </div>")
    if it.get("passageNote"):
        out.append('      <div style="font-size:12.5px;color:var(--color-muted-3);padding-left:30px;">%s</div>' % esc(it["passageNote"]))
    out.append("    </div>")

    for qi, q in enumerate(it["questions"], 1):
        sid = "sol%d" % qi
        out.append('    <div style="border-top:1px solid var(--color-rule);padding-top:14px;margin-top:24px;">')
        out.append('      <div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin-bottom:8px;">')
        out.append('        <span style="font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;font-size:18px;font-weight:900;">第 %d 题</span>' % qi)
        out.append('        <span style="flex-shrink:0;font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);background:var(--color-tutoring-tint);border-radius:4px;padding:2px 8px;">%s · %d 分</span>' % (esc(q["type"]), q["points"]))
        out.append("      </div>")
        out.append('      <div style="font-size:15px;line-height:1.75;color:var(--color-ink-2);margin-bottom:12px;">%s</div>' % q["q"])
        out.append('      <div style="background:var(--color-paper-2);border-radius:8px;padding:10px 12px;font-size:13px;color:var(--color-muted);margin-bottom:12px;">先在纸上写完整。%s</div>' % q["hint"])
        out.append('      <button type="button" class="pbtn" data-sol="%s" hidden style="display:block;width:100%%;margin-bottom:12px;padding:10px 0;">我写完了，看得分点</button>' % sid)

        out.append('      <div class="solution" id="%s">' % sid)
        out.append('        <div style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);letter-spacing:2px;margin-bottom:8px;">这 %d 分拆成 %d 个点</div>' % (q["points"], len(q["keys"])))
        for ki, k in enumerate(q["keys"], 1):
            # tag 走一枚独立的小标签，不写成「本义：……」。答题模板里那种标签式冒号，
            # 排下来一屏全是冒号，读起来像填空题；拆成标签之后，得分点本身是一句整话。
            tag = ('<span style="display:inline-block;font-family:var(--font-mono);font-size:10.5px;'
                   'color:var(--color-tutoring);background:var(--color-tutoring-tint);border-radius:4px;'
                   'padding:1px 6px;margin-right:6px;vertical-align:1px;">%s</span>' % esc(k["tag"])
                   ) if k.get("tag") else ""
            out.append('        <div class="step"><span class="step-n">%d</span><div style="flex:1;min-width:0;">'
                       '<div class="step-do">%s%s</div><div class="step-why">依据 · %s</div></div></div>'
                       % (ki, tag, k["p"], k["from"]))
        out.append('        <div style="background:var(--color-tutoring-tint);border-radius:8px;padding:11px 13px;margin:12px 0 0;">'
                   '<span style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);letter-spacing:2px;">连起来就是一份满分答案</span>'
                   '<div style="font-size:14.5px;color:var(--color-ink);margin-top:4px;line-height:1.8;">%s</div></div>' % q["sample"])
        out.append('        <div style="border:1px solid var(--color-border);border-radius:8px;padding:11px 13px;margin-top:10px;">'
                   '<span style="font-family:var(--font-mono);font-size:11px;color:var(--color-brand);letter-spacing:2px;">最常丢的那个点</span>'
                   '<div style="font-size:13.5px;color:var(--color-ink-3);margin-top:4px;">%s</div></div>' % q["pitfall"])
        out.append("      </div>")
        out.append("    </div>")

    return "\n".join(out) + "\n"


# ── 作文 ──────────────────────────────────────────────────────────────
# 第四种形态。作文给不出标准答案，能给的是三样：题目怎么拆、素材怎么调出来、
# 一篇范文每段在干什么。范文默认收起，跟例题一个道理 —— 先看范文再写，写出来
# 的是范文的影子；先写完再看，才知道自己差在哪一层。

def render_zuowen(it):
    out = []
    out.append('    <h1 style="margin:16px 0 4px;font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;font-size:25px;line-height:1.4;font-weight:900;">%s</h1>' % esc(it["title"]))
    out.append('    <div style="font-size:14px;color:var(--color-muted);margin-bottom:12px;">%s</div>' % esc(it["titleCn"]))

    out += meta_row([
        ("题目", it["promptNote"]),
        ("字数", "%d 字以上" % it["words_count"]),
        ("适合", it["grade"]),
    ])
    out.append('    <p style="font-size:15px;line-height:1.85;color:var(--color-ink-2);margin:0 0 20px;">%s</p>' % it["intro"])

    out += howto([
        "先看题目和下面的审题三层，自己定一个立意，写在草稿纸最上面一行。",
        "翻素材卡，挑一件自己身上真发生过的事往里套。挑不出来就换一件，别硬编。",
        "限时写完整篇再点开范文。范文的旁批写的是每段在干什么，对着看自己那一段在干什么。",
        "最后按改稿清单过一遍，隔一天再看一次。",
    ], "怎么用这一页")

    out.append('    <div style="border:2px solid var(--color-ink);border-radius:12px;padding:16px 18px;margin:0 0 22px;">')
    out.append('      <div style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);letter-spacing:2px;margin-bottom:8px;">题目</div>')
    out.append('      <div style="font-size:16px;line-height:1.85;color:var(--color-ink);">%s</div>' % it["prompt"])
    out.append("    </div>")

    out.append('    <div style="border-top:2px solid var(--color-ink);padding-top:14px;margin-top:8px;">')
    out.append('      <div style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);letter-spacing:2px;margin-bottom:4px;">审题 · 同一件事能写出三个高度</div>')
    out.append('      <div style="font-size:13px;color:var(--color-muted);margin-bottom:14px;">多数人停在第一层，分数就停在四十分上下。往上爬一层的问法是「这件事让我后来在别的地方也不一样了吗」。</div>')
    for li, l in enumerate(it["layers"], 1):
        out.append('      <div style="display:flex;gap:10px;align-items:flex-start;padding:11px 0;border-top:1px solid var(--color-rule);">')
        out.append('        <span class="step-n">%d</span>' % li)
        out.append('        <div style="flex:1;min-width:0;">')
        out.append('          <div style="font-size:14px;font-weight:700;color:var(--color-ink);margin-bottom:3px;">%s<span style="font-weight:400;color:var(--color-muted-2);font-size:12.5px;margin-left:8px;">%s</span></div>' % (esc(l["name"]), esc(l["grade"])))
        out.append('          <div style="font-size:14px;color:var(--color-ink-2);margin-bottom:3px;">%s</div>' % l["text"])
        out.append('          <div style="font-size:13px;color:var(--color-muted);">%s</div>' % l["why"])
        out.append("        </div></div>")
    out.append("    </div>")

    out.append('    <div style="background:var(--color-paper-2);border-radius:12px;padding:15px 17px;margin:22px 0;">')
    out.append('      <div style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);letter-spacing:2px;margin-bottom:4px;">素材卡 · 这道题能调出来的几件事</div>')
    out.append('      <div style="font-size:13px;color:var(--color-muted);margin-bottom:10px;">%s</div>' % esc(it["material"]["note"]))
    for m in it["material"]["items"]:
        out.append('      <div style="display:flex;gap:8px;align-items:flex-start;margin-bottom:7px;">'
                   '<span style="color:var(--color-tutoring);flex-shrink:0;">·</span>'
                   '<span style="font-size:13.5px;color:var(--color-ink-3);">%s</span></div>' % m)
    out.append("    </div>")

    out.append('    <div style="border-top:2px solid var(--color-ink);padding-top:14px;margin-top:24px;">')
    out.append('      <div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin-bottom:8px;">')
    out.append('        <span style="font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;font-size:18px;font-weight:900;">范文与旁批</span>')
    out.append('        <span style="flex-shrink:0;font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);background:var(--color-tutoring-tint);border-radius:4px;padding:2px 8px;">%s</span>' % esc(it["essayNote"]))
    out.append("      </div>")
    out.append('      <div style="background:var(--color-paper-2);border-radius:8px;padding:10px 12px;font-size:13px;color:var(--color-muted);margin-bottom:12px;">先把自己那篇写完。看过范文再动笔，写出来的多半是范文的影子。</div>')
    out.append('      <button type="button" class="pbtn" data-sol="essay" hidden style="display:block;width:100%;margin-bottom:12px;padding:10px 0;">我写完了，看范文</button>')
    out.append('      <div class="solution" id="essay">')
    for para in it["essay"]:
        out.append('        <p style="margin:0 0 6px;font-size:15.5px;line-height:1.9;color:var(--color-ink-2);">%s</p>' % para["text"])
        out.append('        <div style="border-left:2px solid var(--color-tutoring-border);padding:2px 0 2px 10px;margin:0 0 16px;font-size:13px;color:var(--color-muted);">%s</div>' % para["note"])
    out.append("      </div>")
    out.append("    </div>")

    out.append('    <div style="border:1px solid var(--color-border);border-radius:12px;padding:15px 17px;margin:22px 0 0;">')
    out.append('      <div style="font-family:var(--font-mono);font-size:11px;color:var(--color-brand);letter-spacing:2px;margin-bottom:4px;">改稿清单 · 隔一天再拿出来过一遍</div>')
    out.append('      <div style="font-size:13px;color:var(--color-muted);margin-bottom:10px;">写完当场改，看到的都是自己想写的；隔一天再看，看到的才是纸上真有的。</div>')
    for ci, c in enumerate(it["checklist"], 1):
        out.append('      <div style="display:flex;gap:9px;align-items:flex-start;margin-bottom:7px;">'
                   '<span style="flex-shrink:0;font-family:var(--font-mono);font-size:11.5px;color:var(--color-brand);padding-top:2px;">%d</span>'
                   '<span style="font-size:13.5px;color:var(--color-ink-3);">%s</span></div>' % (ci, c))
    out.append("    </div>")

    return "\n".join(out) + "\n"


SUBJ_CN = {"math": "数学", "physics": "物理", "chem": "化学"}


def render_stem(it):
    out = []
    out.append('    <h1 style="margin:16px 0 10px;font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;font-size:25px;line-height:1.4;font-weight:900;">%s</h1>' % esc(it["title"]))

    out += meta_row([
        ("题量", "%d 道" % len(it["problems"])),
        ("分量", it["weight"]),
    ])

    out += howto([
        "先看「开做之前」里的几条，想不起来的翻回课本，别带着漏洞往下做。",
        "每道题先自己动笔算，草稿纸上写完再点「看解答」。看着答案想「我也会」是最骗人的感觉。",
        "对完答案看「容易错在哪」，再做一遍下面的变式，能独立做出来才算过。",
    ], "怎么用这一页")

    out.append('    <div style="background:var(--color-tutoring-tint);border-left:3px solid var(--color-tutoring);border-radius:0 8px 8px 0;padding:12px 14px;margin:0 0 24px;">')
    out.append('      <div style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);letter-spacing:2px;margin-bottom:8px;">开做之前，这几条要能直接说出来</div>')
    for r in it["recall"]:
        out.append('      <div style="display:flex;gap:8px;align-items:flex-start;margin-bottom:5px;">'
                   '<span style="color:var(--color-tutoring);flex-shrink:0;">·</span>'
                   '<span style="font-size:13.5px;color:var(--color-ink-3);">%s</span></div>' % r)
    out.append("    </div>")

    for pi, p in enumerate(it["problems"], 1):
        sid = "sol%d" % pi
        out.append('    <div style="border-top:2px solid var(--color-ink);padding-top:14px;margin-top:26px;">')
        out.append('      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px;">')
        out.append('        <span style="font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;font-size:18px;font-weight:900;">例 %d</span>' % pi)
        out.append('        <span style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);background:var(--color-tutoring-tint);border-radius:4px;padding:2px 8px;">%s</span>' % esc(p["level"]))
        out.append("      </div>")
        out.append('      <div style="font-size:15px;line-height:1.75;color:var(--color-ink-2);margin-bottom:12px;">%s</div>' % p["stem"])
        # 几何、光路、装置图：题干下面直接给图，读者不用照着文字自己画。
        # 数据里只放 <svg>，图框和图注由这里统一出，改样式只改一处。
        if p.get("diagram"):
            out.append('      <div style="background:var(--color-white);border:1px solid var(--color-rule);border-radius:8px;padding:12px 8px 6px;text-align:center;margin-bottom:12px;">')
            out.append("        %s" % p["diagram"])
            out.append('        <div style="font-family:var(--font-mono);font-size:10.5px;color:var(--color-muted-5);letter-spacing:1px;margin-top:4px;">图 · 例 %d</div>' % pi)
            out.append("      </div>")
        out.append('      <div style="background:var(--color-paper-2);border-radius:8px;padding:10px 12px;font-size:13px;color:var(--color-muted);margin-bottom:12px;">先想三分钟。%s</div>' % p["hint"])
        # 能判的题先填答案再判，判完自动展开解答。判不了的（证明、现象描述）
        # 数据里不写 check，保持原来的「点开看解答」。
        if p.get("check"):
            out.append('      <div class="pcheck" data-check="%s" hidden>' % sid)
            out.append('        <div class="pcheck-hd">先自己算，把结果填进来</div>')
            for bi, b in enumerate(p["check"]):
                out.append('        <div class="pblank">'
                           '<span class="pblank-lb">%s</span>'
                           '<input class="pblank-in" type="text" inputmode="text" '
                           'autocomplete="off" autocapitalize="off" spellcheck="false" '
                           'aria-label="%s" data-accept=\'%s\'>'
                           '<span class="pblank-mk" aria-hidden="true"></span></div>'
                           % (esc(b["label"]), esc(b["label"]), attr_json(b["accept"])))
            tip = p.get("checkTip") or "写最简形式，单位可写可不写"
            # 这行没有做 % 格式化，百分号不要写成 %%，否则原样输出成非法 CSS
            out.append('        <button type="button" class="pbtn primary" data-check-go '
                       'style="display:block;width:100%;padding:10px 0;">对答案</button>')
            out.append('        <div class="pcheck-out" hidden></div>')
            out.append('        <div class="pcheck-tip">%s</div>' % esc(tip))
            out.append("      </div>")
        out.append('      <button type="button" class="pbtn" data-sol="%s" hidden style="display:block;width:100%%;margin-bottom:12px;padding:10px 0;">我做完了，看解答</button>' % sid)

        out.append('      <div class="solution" id="%s">' % sid)
        for si, s in enumerate(p["steps"], 1):
            out.append('        <div class="step"><span class="step-n">%d</span><div style="flex:1;min-width:0;">'
                       '<div class="step-do">%s</div><div class="step-why">%s</div></div></div>' % (si, s["do"], s["why"]))
        out.append('        <div style="background:var(--color-tutoring-tint);border-radius:8px;padding:11px 13px;margin:12px 0 0;">'
                   '<span style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);letter-spacing:2px;">答案</span>'
                   '<div style="font-size:14.5px;color:var(--color-ink);margin-top:4px;">%s</div></div>' % p["answer"])
        out.append('        <div style="border:1px solid var(--color-border);border-radius:8px;padding:11px 13px;margin-top:10px;">'
                   '<span style="font-family:var(--font-mono);font-size:11px;color:var(--color-brand);letter-spacing:2px;">容易错在哪</span>'
                   '<div style="font-size:13.5px;color:var(--color-ink-3);margin-top:4px;">%s</div></div>' % p["pitfall"])
        if p.get("variant"):
            out.append('        <div style="margin-top:10px;">')
            out.append('          <button type="button" class="pbtn" data-toggle="var%d" data-ev="variant_open" data-on="收起变式" hidden style="font-size:12px;">再做一道变式</button>' % pi)
            out.append('          <div id="var%d" style="font-size:13.5px;color:var(--color-ink-3);background:var(--color-paper-2);border-radius:8px;padding:11px 13px;margin-top:8px;">%s</div>' % (pi, p["variant"]))
            out.append("        </div>")
        out.append("      </div>")
        out.append("    </div>")

    return "\n".join(out) + "\n"


# ── JSON-LD ───────────────────────────────────────────────────────────

def build_ld(it):
    ld = {
        "@context": "https://schema.org",
        "@type": "LearningResource",
        "name": it["title"],
        "description": it["summary"],
        "url": "%s/lianxi/%s" % (BASE, it["slug"]),
        "inLanguage": "en" if it["subject"] == "english" else "zh-CN",
        "datePublished": it["date"],
        "dateModified": it["date"],
        "educationalLevel": "初中 · 上海中考",
        "isAccessibleForFree": True,
        "author": {"@type": "Person", "name": "方拓", "url": BASE + "/"},
        "publisher": {"@type": "Person", "name": "方拓", "url": BASE + "/"},
    }
    if it["subject"] == "english":
        ld["learningResourceType"] = "阅读材料"
        ld["teaches"] = "中考英语词汇与阅读"
    elif it["subject"] == "wenyan":
        ld["learningResourceType"] = "阅读材料"
        ld["teaches"] = "中考文言文实词与课外阅读"
    elif it["subject"] == "yuedu":
        ld["learningResourceType"] = "阅读材料与解析"
        ld["teaches"] = "中考现代文阅读答题结构"
        ld["hasPart"] = [
            {
                "@type": "Question",
                "name": "第 %d 题（%s · %d 分）" % (i, q["type"], q["points"]),
                "text": re.sub(r"<[^>]+>", "", q["q"]),
                "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", q["sample"])},
            }
            for i, q in enumerate(it["questions"], 1)
        ]
    elif it["subject"] == "zuowen":
        ld["learningResourceType"] = "写作指导与范文"
        ld["teaches"] = "中考作文审题、选材与立意分层"
    else:
        ld["learningResourceType"] = "例题与解答"
        ld["teaches"] = it["point"]
        # 每道题挂一条 Question/Answer。这是真能出富媒体结果的类型，
        # 也是搜索引擎理解「这页有几道题」的唯一途径。
        ld["hasPart"] = [
            {
                "@type": "Question",
                "name": "例 %d（%s）" % (i, p["level"]),
                "text": re.sub(r"<[^>]+>", "", p["stem"]),
                "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", p["answer"])},
            }
            for i, p in enumerate(it["problems"], 1)
        ]
    return json.dumps(ld, ensure_ascii=False, separators=(",", ":"))


# ── 学完一节，去测这一节 ──────────────────────────────────────────────
# 讲在 /lianxi/，题在 /math/，同一个知识点两边各有一页，原来互不相认：
# 学完二次根式的人不知道题库里还有 8 道，做题库做错的人不知道讲在哪。
# 配对只写在 data/practice.json 的 tiku 字段一处，两个方向都从它倒推
# （反向由 gen_math.py 读同一份注册表）。

def build_tiku_card(it, topics):
    """数学材料末尾那张「去测这一节」卡。没挂 tiku 的材料不出这张卡。"""
    ref = it.get("tiku")
    if not ref:
        return ""
    title, n = topics[ref["topic"]]
    return """
  <a href="/math/{topic}/" data-cta="lianxi-tiku" style="display:block;background:var(--color-white);border:1px solid var(--color-tutoring-border);border-radius:12px;padding:16px 18px;margin:26px 0 4px;">
    <div style="font-family:var(--font-mono);font-size:10.5px;letter-spacing:2px;color:var(--color-tutoring);margin-bottom:5px;">讲完了，测一测</div>
    <div style="display:flex;align-items:baseline;gap:10px;">
      <span style="flex:1;min-width:0;font-family:{display};font-size:17px;font-weight:900;color:var(--color-ink);">{title}</span>
      <span style="flex-shrink:0;font-family:var(--font-mono);font-size:10.5px;color:var(--color-muted-3);">{n} 题</span>
      <span style="flex-shrink:0;color:var(--color-muted-5);font-size:13px;">→</span>
    </div>
    <div style="font-size:12.5px;color:var(--color-muted);line-height:1.7;margin-top:6px;">{why}</div>
    <div style="font-size:11.5px;color:var(--color-muted-3);line-height:1.7;margin-top:8px;">题库里填了答案当场判对错，做错的自动进错题本。在这边做过的题也算数，不用做两遍。</div>
  </a>
""".format(topic=esc(ref["topic"]), title=esc(title), n=n,
           why=esc(ref["why"]), display=DISPLAY)


def render(it, subjects, items):
    sub = next(s for s in subjects if s["slug"] == it["subject"])
    mine = [p for p in items if p["subject"] == it["subject"]]

    if it["subject"] == "english":
        body = render_reading(it)
        kw = "中考英语阅读,中考英语单词,%s,英语生词表,初中英语阅读理解" % it["topic"]
        cta = ("这篇读下来吃力？", "词汇量和阅读速度是两回事，学情诊断里我会分开测，告诉你该补哪一头。")
    elif it["subject"] == "wenyan":
        body = render_reading(it)
        kw = "中考文言文,课外文言文,文言文实词,%s,初中文言文阅读,上海中考语文" % it["topic"]
        cta = ("课外文言总读不懂？", "断在课内到课外的哪一层，拿一篇没见过的文章测一测就知道。文言文我按周排进度、定期抽背。")
    elif it["subject"] == "yuedu":
        body = render_yuedu(it)
        kw = "中考现代文阅读,记叙文阅读答题模板,%s,阅读理解得分点,上海中考语文,初中阅读训练" % it["topic"]
        cta = ("答案总差那么两分？", "带上近期语文卷，我按题型把丢分归一遍，指出是没读到原文那句，还是读到了没往那个角度想。")
    elif it["subject"] == "zuowen":
        body = render_zuowen(it)
        kw = "中考作文,%s,作文立意,中考作文范文,上海中考语文,初中作文指导" % it["topic"]
        cta = ("作文卡在四十分上下？", "把最近三篇作文发我，我看的是立意停在哪一层、素材是不是每次都那一件事。")
    else:
        body = render_stem(it)
        kw = "%s,%s例题,中考%s,%s解题方法,上海中考" % (
            it["point"], it["point"], SUBJ_CN[it["subject"]], it["point"])
        cta = ("这类题总是卡在同一步？", "卡点大多不在这个知识点本身。带上你的草稿纸来，我看你怎么想的，比看答案有用。")

    head = HEAD.format(
        title=attr(it["title"]), desc=attr(it["summary"]), kw=attr(kw),
        base=BASE, slug=it["slug"], ld=build_ld(it), crumb=crumb(it, sub),
    )
    body += build_tiku_card(it, bank_topics())
    nav = series_card(it, sub, mine) + "\n" + prev_next(it, mine) + "\n"
    # 朗读模块只发给英语页：兜底音源是英文词典接口，中文材料用不上
    extra_js = ('<script src="../assets/tts.js" defer></script>\n'
                if it["subject"] == "english" else "")
    return head + body + TAIL.format(cta_h=esc(cta[0]), cta_p=esc(cta[1]), nav=nav,
                                     extra_js=extra_js)


# ── zhongkao.html 的版块 ──────────────────────────────────────────────

# 每科先露几条，其余收进「还有 N 篇」。英语有 15 份，全铺开的话光它一科就占掉
# 半屏以上，七科连着铺是一堵三十四行的墙，读者既挑不动也看不出各科的分量。
OPEN_ROWS = 2
# 只剩一两条还要点一下才看得到，那个按钮比它省下的两行更烦，所以尾巴短就全露出来
MIN_HIDDEN = 2


def item_meta(it):
    """列表里那行分量说明。数字全部从材料源文件数出来，不写死也不估。"""
    parts = []
    if it["subject"] == "english":
        parts.append("%d 词" % it["words_count"])
        parts.append("%d 生词" % len(it["words"]))
    elif it["subject"] == "wenyan":
        parts.append("%d 字" % it["words_count"])
        parts.append("%d 实词" % len(it["words"]))
    elif it["subject"] in ("yuedu", "zuowen"):
        parts.append("%d 字" % it["words_count"])
    if it.get("questions"):
        parts.append("%d 题" % len(it["questions"]))
    if it.get("problems"):
        parts.append("%d 道例题" % len(it["problems"]))
    if it["subject"] == "zuowen":
        parts.append("%d 层立意" % len(it.get("layers", [])))
        parts.append("带旁批范文")
    # 数理化写考频而不是知识点。知识点跟标题基本是同一句（标题「压强与浮力」，
    # point 也是「压强与浮力」），列在标题下面等于把同一个词说两遍；
    # 考的多不多才是挑哪道先做的依据。太长的考频只取逗号前那半句。
    if it["subject"] in ("math", "physics", "chem") and it.get("weight"):
        parts.append(re.split(r"[，,]", it["weight"])[0])
    # 语言类里只有文言的题材值得写出来，人物短传还是寓言，考法不一样。
    # 现代文和作文的题材在标题里已经有了。
    elif it["subject"] == "wenyan" and it.get("topic"):
        parts.append(it["topic"])
    return " · ".join(parts)


def seq_row(it, n, meta):
    return [
        '      <a href="/lianxi/%s" class="seq-row" data-slug="%s" style="display:flex;gap:9px;'
        'align-items:flex-start;padding:8px 0 8px 34px;">' % (it["slug"], it["slug"]),
        '        <span class="seq-n" data-slug="%s" style="flex-shrink:0;width:19px;height:19px;'
        'line-height:19px;text-align:center;border-radius:50%%;background:var(--color-tutoring-tint);'
        'color:var(--color-tutoring);font-family:var(--font-mono);font-size:11px;">%d</span>' % (it["slug"], n),
        '        <span style="flex:1;min-width:0;">',
        '          <span class="seq-t" style="display:block;font-size:13.5px;line-height:1.5;'
        'color:var(--color-ink-2);">%s</span>' % esc(it["navTitle"]),
        '          <span style="display:block;font-family:var(--font-mono);font-size:10.5px;line-height:1.6;'
        'color:var(--color-muted-3);">%s</span>' % esc(meta),
        "        </span>",
        '        <span style="flex-shrink:0;line-height:1.5;color:var(--color-muted-5);font-size:13px;">→</span>',
        "      </a>",
    ]


def count(items, sub):
    return len([i for i in items if i["subject"] == sub["slug"]])


def chips(subjects, items):
    """学科条的条目。带 group 的几科（文言/现代文/作文都属语文）合成一枚，
    锚点指到那一组的容器。返回 (锚点 slug, 显示名, 属于它的 subject 列表)。"""
    out = []
    seen = {}
    for sub in subjects:
        if not count(items, sub):
            continue
        g = sub.get("group")
        if not g:
            out.append((sub["slug"], sub["short"], [sub]))
        elif g in seen:
            seen[g][2].append(sub)
        else:
            seen[g] = (sub["groupSlug"], g, [sub])
            out.append(seen[g])
    return out


def build_console(subjects, items, base="", filters=False):
    """首页顶上的「我的练习」。形制照 /lianxitai/ 那份练习台原型的首屏，
    但数字一个都不是编的：份数从 data/practice.json 数出来，进度是读者自己
    浏览器里的记录（practice.js 的 ft_practice_done），换台设备就没有。

    原型里那些「初二 · 小林」「连续 12 天」「掌握度 62%」是设计稿的示意数据，
    一概没有搬进来。首页是拿来接客的，摆一份看着像真学情的假数据，家长会当真。

    静态 HTML 里写的是「共 N 份材料」这类中性说法，JS 起来才换成「已练 3 / 44」。
    关掉 JS 读到的仍是通顺的一句话，下面整张课程表也照常在页面上。

    配色只用练习区一贯的棕金，没照搬原型那套六科六色。那六个色在本站是四条
    业务线的标识（蓝=论文、绿=建站、紫=数据），拿来当科目色会在同一个页面里
    表示两件事。设计交付包自己也写着，跟目标站已有的设计系统冲突时以后者为准。
    """
    # 静态态指向的那一份，要跟课程表里 DOM 顺序的第一条对上（按 subjects 排，
    # 不是注册表原序）。对不上的话，关掉 JS 看到的是甲、JS 起来换成乙，标题会跳一下。
    first = next(i for sub in subjects for i in items if i["subject"] == sub["slug"])

    out = []
    out.append('    <div style="background:var(--color-ink);border-radius:14px;padding:18px 20px;'
               'color:var(--color-paper);position:relative;overflow:hidden;margin-bottom:14px;">')
    # 幽灵大字，原型里每个深色卡角上都有一枚
    out.append('      <div aria-hidden="true" style="position:absolute;right:-18px;bottom:-38px;'
               'font-family:%s;font-size:120px;font-weight:900;color:rgba(250,249,246,0.05);'
               'line-height:1;pointer-events:none;">练</div>' % DISPLAY)
    out.append('      <div style="position:relative;">')
    out.append('        <div style="display:flex;align-items:center;gap:10px;margin-bottom:5px;">')
    out.append('          <span style="font-family:var(--font-mono);font-size:10.5px;letter-spacing:1px;'
               'color:var(--color-muted-3);">我的练习</span>')
    out.append('          <span id="lianxi-progress-text" style="font-size:12px;color:var(--color-muted-3);">'
               '共 %d 份材料</span>' % len(items))
    out.append('          <button type="button" id="lianxi-reset" hidden style="margin-left:auto;flex-shrink:0;'
               'font-family:inherit;font-size:11.5px;background:transparent;border:0;color:var(--color-muted-3);'
               'cursor:pointer;text-decoration:underline;padding:0;">清空记录</button>')
    out.append("        </div>")
    # 大字只放固定短语，会变的材料名另起一行走正文字体。
    #
    # 原本想照原型把材料名直接放进这行标题字体里，查了一下不行：标题字体是自托管
    # 的子集，44 个 navTitle 里有 13 个带子集外的字（频、鞋、脑、睡、猫、摔、披萨、
    # 梦、狗、淇淋、星、撒、兰、锐）。这行的内容由 JS 按各人的进度换，谁练到哪一份
    # 都可能被填进来，等于三成读者会看到一行里两种字体。固定短语这边全部覆盖过，
    # 材料名交给正文的系统无衬线体，什么字都排得出来。
    out.append('        <div style="font-family:%s;font-size:20px;font-weight:900;line-height:1.4;">'
               '<span id="lianxi-next-lead">从第一份开始</span></div>' % DISPLAY)
    out.append('        <div id="lianxi-next-title" style="font-size:14px;color:var(--color-border-6);'
               'line-height:1.6;margin-bottom:12px;">%s</div>' % esc(first["navTitle"]))
    # 不写 data-cta：analytics.js 只在 href 是 #wechat 时才读它，这个按钮指向
    # 练习材料，带上等于放一个永远不触发的属性。
    out.append('        <div style="display:flex;align-items:center;gap:12px;">')
    out.append('          <a id="lianxi-next-link" href="/lianxi/%s" '
               'style="display:inline-block;background:var(--color-brand);color:var(--color-paper);'
               'padding:10px 20px;border-radius:999px;font-size:14px;font-weight:700;line-height:1;">'
               '接着练 →</a>' % first["slug"])
    # 「换一份」是原地换卡上那份材料，不是去别处，所以写成 button 不写成
    # <a href="/lianxi/">。写成链接的话跟药丸一个毛病：点一下不跳（JS 拦下），
    # 长按或新标签打开却真跳走。没 JS 时它什么也做不了，所以先 hidden，
    # 由首页那段脚本放出来；那时候下面 44 条清单全摊着，本来就能自己挑。
    out.append('          <button type="button" id="lianxi-next-swap" hidden '
               'style="font-family:inherit;font-size:12.5px;color:var(--color-border-6);'
               'background:transparent;border:0;padding:0;cursor:pointer;">换一份</button>')
    out.append("        </div>")
    out.append("      </div>")
    out.append("    </div>")

    # 选科目。两列进度卡换成一排横向药丸：标签栏进来之后首屏要先让「接着练」
    # 和材料清单站住，六张带进度轨的卡片在中间占掉 150px，把清单顶到折线以下。
    # 每科练到哪从这里挪去「看板」标签，那边整版都在讲进度。
    #
    # 首页和 /lianxi/ 这排药丸长得一样，干的事不是一回事，所以标记也不一样：
    #
    #   首页（filters=True）  <button>，点了就地筛下面那 44 条，不跳页
    #   /lianxi/（默认）       <a>，锚点跳到本页对应那一科的小节
    #
    # 首页那版原来也是 <a href="/lianxi/#lianxi-english">，JS 再 preventDefault
    # 拦下来就地筛。一个元素两种身份：点一下是筛选，长按或中键新标签打开却真的
    # 跳走，鼠标悬停状态栏还显示一个不会去的地址。改成 button 就没这回事了。
    # button 没 JS 时是个死控件，所以整行先 hidden，由首页那段脚本放出来；
    # 关掉 JS 看到的是下面 44 条全摊开的清单，本来就不需要筛。
    if filters:
        out.append('    <div class="sub-chips" hidden style="display:flex;gap:7px;overflow-x:auto;'
                   'padding:2px 0 4px;margin-bottom:2px;">')
        out.append('      <button type="button" data-sub-all="1" aria-pressed="true" '
                   'style="flex-shrink:0;display:flex;align-items:baseline;gap:5px;padding:7px 12px;'
                   'border-radius:999px;background:var(--color-ink);border:1px solid var(--color-ink);'
                   'color:var(--color-paper);font-family:inherit;font-size:13px;line-height:1.2;'
                   'white-space:nowrap;cursor:pointer;-webkit-appearance:none;appearance:none;">全部'
                   '<span style="font-family:var(--font-mono);font-size:10.5px;'
                   'color:var(--color-muted-5);">%d</span></button>' % len(items))
        for key, name, subs in chips(subjects, items):
            n = sum(count(items, s) for s in subs)
            out.append('      <button type="button" data-sub="%s" aria-pressed="false" '
                       'style="flex-shrink:0;display:flex;align-items:baseline;gap:5px;padding:7px 12px;'
                       'border-radius:999px;background:var(--color-white);'
                       'border:1px solid var(--color-border-2);color:var(--color-muted);'
                       'font-family:inherit;font-size:13px;line-height:1.2;white-space:nowrap;'
                       'cursor:pointer;-webkit-appearance:none;appearance:none;">%s'
                       '<span class="sub-stat" style="font-family:var(--font-mono);font-size:10.5px;'
                       'color:var(--color-muted-3);">%d</span></button>' % (key, esc(name), n))
        out.append('    </div>')
        return out

    out.append('    <div class="sub-chips" style="display:flex;gap:7px;overflow-x:auto;'
               'padding:2px 0 4px;margin-bottom:2px;">')
    for key, name, subs in chips(subjects, items):
        n = sum(count(items, s) for s in subs)
        out.append('      <a href="%s#lianxi-%s" data-sub="%s" style="flex-shrink:0;display:flex;'
                   'align-items:baseline;gap:5px;padding:7px 12px;border-radius:999px;'
                   'background:var(--color-white);border:1px solid var(--color-border-2);'
                   'color:var(--color-muted);font-size:13px;line-height:1.2;white-space:nowrap;">%s'
                   '<span class="sub-stat" style="font-family:var(--font-mono);font-size:10.5px;'
                   'color:var(--color-muted-3);">%d</span></a>' % (base, key, key, esc(name), n))
    out.append('    </div>')
    return out


def build_table(subjects, items):
    """按科分节的整张课程表，44 条全在。/lianxi/ 首页用它。

    每科先露 %d 条、其余收进「还有 N 篇」，收起是 practice.js 的 [data-toggle]
    施加的，关掉 JS 全部条目照样在页面上。

    2026-08-20 前这张表长在网站首页上，一段 2243px、占掉整页一半。现在首页
    只留控制台加每科一份，整张表搬到 /lianxi/，这个函数是那次拆分留下的共用件。
    """ % OPEN_ROWS
    out = []

    group_open = None
    for sub in subjects:
        mine = [i for i in items if i["subject"] == sub["slug"]]
        if not mine:
            continue

        # 语文那三块（文言 / 现代文 / 作文）在一个组里，组头写总数，
        # 三块各自还是独立小节，序号和收起都按小节算。
        g = sub.get("group")
        if group_open and group_open != g:
            out.append("    </div>")
            group_open = None
        if g and group_open != g:
            total = sum(count(items, s) for s in subjects if s.get("group") == g)
            out.append('    <div id="lianxi-%s" style="scroll-margin-top:64px;padding:12px 0 0;'
                       'border-top:1px solid var(--color-rule);">' % sub["groupSlug"])
            out.append('      <div style="display:flex;gap:10px;align-items:baseline;margin-bottom:8px;">')
            out.append('        <span style="flex:1;min-width:0;font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;'
                       'font-size:15px;font-weight:900;color:var(--color-tutoring);">%s</span>' % esc(g))
            out.append('        <span style="flex-shrink:0;font-family:var(--font-mono);font-size:10.5px;'
                       'color:var(--color-muted-3);">%d 篇 · 分三块</span>' % total)
            out.append("      </div>")
            group_open = g

        # 组里的小节缩进一格、不再画分隔线，省得跟组头抢层级
        if g:
            out.append('    <div id="lianxi-%s" style="scroll-margin-top:64px;padding:0 0 10px 12px;'
                       'border-left:2px solid var(--color-tutoring-tint);margin-bottom:8px;">' % sub["slug"])
        else:
            out.append('    <div id="lianxi-%s" style="scroll-margin-top:64px;padding:12px 0;'
                       'border-top:1px solid var(--color-rule);">' % sub["slug"])
        # 科名和分量同一行，说明另起一行占满宽度。原来三样挤在一行，说明一长
        # 就把篇数顶到自己上方，几科排下来每科的头部都长得不一样。
        out.append('      <div style="display:flex;gap:10px;align-items:baseline;">')
        out.append('        <span style="flex:1;min-width:0;font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;font-size:%s;font-weight:900;color:var(--color-tutoring);">%s</span>'
                   % ("14px" if g else "15px", esc(sub["short"])))
        out.append('        <span style="flex-shrink:0;font-family:var(--font-mono);font-size:10.5px;color:var(--color-muted-3);">%d 篇 · %s</span>'
                   % (len(mine), esc(sub["pace"])))
        out.append("      </div>")
        out.append('      <div style="font-size:13px;color:var(--color-muted);margin:2px 0 6px;">%s</div>' % esc(sub["desc"]))
        head = mine if len(mine) - OPEN_ROWS < MIN_HIDDEN else mine[:OPEN_ROWS]
        for k, i in enumerate(head, 1):
            out += seq_row(i, k, item_meta(i))
        rest = mine[len(head):]
        if rest:
            box = "lianxi-%s-rest" % sub["slug"]
            out.append('      <button type="button" data-toggle="%s" data-on="收起这 %d 篇" hidden '
                       'style="font-family:inherit;font-size:12.5px;line-height:1.4;background:var(--color-paper-2);'
                       'color:var(--color-muted);border:1px solid var(--color-border);border-radius:999px;'
                       'padding:5px 13px;margin:6px 0 0 34px;cursor:pointer;-webkit-appearance:none;appearance:none;">'
                       "还有 %d 篇 ▾</button>" % (box, len(rest), len(rest)))
            out.append('      <div id="%s">' % box)
            for k, i in enumerate(rest, len(head) + 1):
                out += seq_row(i, k, item_meta(i))
            out.append("      </div>")
        out.append("    </div>")
    if group_open:
        out.append("    </div>")
    out.append('    <div style="font-size:12.5px;color:var(--color-muted-2);padding:12px 0 0;border-top:1px solid var(--color-rule);">材料还在往里加。想先练哪个知识点，微信上说一声，我按需求排。</div>')
    return out


def build_order(subjects, items):
    """给 practice.js 的材料清单（顺序、标题、归哪一科）。

    首页只剩 5 条材料了，控制台却要报「已练 N / 44」、还要挑出下一份没练的，
    靠数页面上的 .seq-row 只能数到 5。所以把整份清单作为数据放在页面上，
    JS 优先读它。不渲染、不占版面，44 条约 2 KB。

    /lianxi/ 那边整张表都在页面上，用不上这份清单，也就不发。
    """
    order = []
    for sub in subjects:
        key = sub.get("groupSlug") or sub["slug"]
        for it in items:
            if it["subject"] == sub["slug"]:
                order.append({"s": it["slug"], "t": it["navTitle"], "g": key})
    return ['    <script type="application/json" id="lianxi-order">%s</script>'
            % json.dumps(order, ensure_ascii=False, separators=(",", ":"))]


def weave(subjects, items):
    """按科轮流取，语文那三块合成一科。

    注册表是按科归堆的，直接切前 N 条会整屏都是英语（光英语就有 15 份）。
    轮流取一遍，第一屏五科都在，跟改版前「每科先来一份」是同一个意思，
    只是往后能一直翻下去。
    """
    groups = []
    for key, name, subs in chips(subjects, items):
        mine = [i for sb in subs for i in items if i["subject"] == sb["slug"]]
        if mine:
            groups.append((key, name, mine))
    out = []
    i = 0
    while True:
        more = False
        for key, name, mine in groups:
            if i < len(mine):
                out.append((key, name, mine[i]))
                more = True
        if not more:
            return out
        i += 1


def home_row(key, name, it):
    """首页清单的一行。跟 /lianxi/ 的 seq_row 分两份写，是因为两处的左槽不是
    一回事：那边是小节内的序号圆圈，练过打勾；这边跨科混排，左槽得写科名，
    打勾要是打在科名上，「英语」会变成一个绿勾，科目信息就没了。
    所以状态挪到行尾 .seq-mark，静态是箭头，practice.js 读到记录才换成「已练」。
    """
    return [
        '      <a href="/lianxi/%s" class="seq-row" data-slug="%s" data-group="%s" '
        'style="display:flex;gap:10px;align-items:flex-start;padding:11px 0;'
        'border-top:1px solid var(--color-rule);">' % (it["slug"], it["slug"], key),
        '        <span style="flex-shrink:0;width:32px;font-family:%s;font-size:13px;font-weight:900;'
        'color:var(--color-tutoring);padding-top:1px;">%s</span>' % (DISPLAY, esc(name)),
        '        <span style="flex:1;min-width:0;">',
        '          <span class="seq-t" style="display:block;font-size:13.5px;line-height:1.5;'
        'color:var(--color-ink-2);">%s</span>' % esc(it["navTitle"]),
        '          <span style="display:block;font-family:var(--font-mono);font-size:10.5px;'
        'line-height:1.6;color:var(--color-muted-3);">%s</span>' % esc(item_meta(it)),
        "        </span>",
        '        <span class="seq-mark" style="flex-shrink:0;line-height:1.5;'
        'color:var(--color-muted-5);font-size:13px;">→</span>',
        "      </a>",
    ]


def build_home_rows(subjects, items):
    """首页「练习」标签里的整份清单，44 条全在 DOM 里，一条不藏。

    全在 DOM 里药丸才筛得动，关掉 JS 也是一整份能读的清单。默认只露前 12 条
    这件事交给 index.html 里那段脚本做（它同时管筛选，收起和筛选搅在一起只能
    由一处管），所以这里不用 practice.js 的 [data-toggle] —— 两边各改一半状态
    必然打架，露几条这个数字也不在这边留副本。
    """
    out = ['    <div id="lianxi-home-list">']
    for key, name, it in weave(subjects, items):
        out += home_row(key, name, it)
    out.append("    </div>")
    return out


def load_bank():
    """按考纲模块汇总 data/questions/。

    返回 [(模块名, 模块题数, [(知识点 slug, 知识点名, 题数), ...])]。
    slug 要带出来 —— 首页题库那一格原来五行都指 /math/，五行看着是五个去处，
    点哪行都落到同一页。有 slug 才能各指各的 /math/<topic>/。
    """
    import glob

    mods = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "questions", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        m = d.get("module", "")
        topic = d.get("topic") or os.path.splitext(os.path.basename(f))[0]
        mods.setdefault(m, [])
        mods[m].append((topic, d.get("title", topic), len(d.get("questions", []))))
    order = [m for m in MODULES if m in mods] + [m for m in mods if m not in MODULES]
    return [(m, sum(n for _, _, n in mods[m]), mods[m]) for m in order]


def bank_topics():
    """知识点 slug -> (标题, 题数)。学材料末尾那张「去测这一节」卡要报题数。"""
    import glob

    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "questions", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        topic = d.get("topic") or os.path.splitext(os.path.basename(f))[0]
        out[topic] = (d.get("title", topic), len(d.get("questions", [])))
    return out


def diag_size():
    """诊断卷题数和大致用时。题数由 gen_math.pick_diagnostic() 实挑，加题会变。

    上面 TIKU_START 那段注释记着一次教训：首页的题库数字写死在脚本里，题库涨了
    一轮首页没跟上，没有一处会报错。诊断卷这个 20 是同一个坑的第二次，
    2026-08-25 一并改成实算。用时按每题一分半估，取整到五分钟。
    """
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import gen_math  # noqa: E402  只借它的挑题规则，不生成任何页面

    n = len(gen_math.pick_diagnostic(gen_math.load_topics()))
    return n, max(5, int(round(n * 1.3 / 5.0)) * 5)


def build_tiku():
    """首页「题库」标签。诊断卷入口 + 按考纲模块的知识点表 + 错题本。

    整块只是 /math/ 的目录视图，题目本身在那边。放首页是因为标签栏给了它一格，
    读者点「题库」得看到东西，不能一格点过去只有一条链接。
    """
    bank = load_bank()
    total = sum(n for _, n, _ in bank)
    topics = sum(len(ts) for _, _, ts in bank)

    out = [TIKU_START]
    out.append('    <a href="/math/diagnostic/" style="display:block;background:var(--color-ink);'
               'border-radius:14px;padding:16px 18px;color:var(--color-paper);margin-bottom:14px;">')
    out.append('      <div style="font-family:var(--font-mono);font-size:10.5px;letter-spacing:1px;'
               'color:var(--color-muted-3);margin-bottom:6px;">先测一份</div>')
    out.append('      <div style="font-family:%s;font-size:20px;font-weight:900;line-height:1.35;'
               'margin-bottom:3px;">数学诊断卷</div>' % DISPLAY)
    out.append('      <div style="font-size:12.5px;color:var(--color-border-6);line-height:1.6;">'
               '%d 题约 %d 分钟，交卷就知道哪几块薄弱</div>' % diag_size())
    out.append("    </a>")

    out.append('    <div style="display:flex;align-items:baseline;justify-content:space-between;'
               'margin-bottom:2px;">')
    # 标题不写「按考纲模块」：标题字体是自托管子集，「纲」不在里面，一行标题
    # 会出现两种字体（源字体 24 MB 不进仓库，多数会话重新子集化不了）。
    # 「考纲」这个词在下面的正文里照写，正文用系统无衬线体，什么字都排得出来。
    out.append('      <span style="font-family:%s;font-size:16px;font-weight:900;">按模块分</span>' % DISPLAY)
    out.append('      <span style="font-family:var(--font-mono);font-size:10.5px;'
               'color:var(--color-muted-3);">%d 题 · %d 个知识点</span>' % (total, topics))
    out.append("    </div>")
    for name, n, topics in bank:
        out.append('    <div style="display:flex;align-items:baseline;justify-content:space-between;'
                   'gap:10px;padding:14px 0 4px;border-top:1px solid var(--color-border-2);">')
        out.append('      <span style="font-size:13px;color:var(--color-muted);">%s</span>' % esc(name))
        out.append('      <span style="flex-shrink:0;font-family:var(--font-mono);font-size:10.5px;'
                   'color:var(--color-muted-3);">%d 题</span>' % n)
        out.append("    </div>")
        for topic, title, tn in topics:
            out.append('      <a href="/math/%s/" style="display:flex;gap:10px;align-items:flex-start;'
                       'padding:10px 0;border-top:1px solid var(--color-rule);">' % topic)
            out.append('        <span style="flex:1;min-width:0;font-size:13.5px;line-height:1.5;'
                       'color:var(--color-ink-2);">%s</span>' % esc(title))
            out.append('        <span style="flex-shrink:0;font-family:var(--font-mono);font-size:10.5px;'
                       'color:var(--color-muted-3);padding-top:2px;">%d 题</span>' % tn)
            out.append('        <span style="flex-shrink:0;line-height:1.5;color:var(--color-muted-5);'
                       'font-size:13px;">→</span>')
            out.append("      </a>")

    out.append(TIKU_END)
    return "\n".join(out)


def build_block(subjects, items):
    """网站首页的练习版块。控制台 + 每科一份 + 一个通往整张表的入口。

    2026-08-20 之前这里是 44 条全铺开的课程表，一段 2243px，占掉整页一半，
    访客要找的那一份埋在五屏里的某一屏。现在整张表在 /lianxi/，首页只留
    「接着练什么」和每科的门面，其余一律不在首页罗列。
    """
    out = [START]
    out += build_console(subjects, items, base="/lianxi/", filters=True)

    out.append('    <div style="display:flex;align-items:baseline;justify-content:space-between;'
               'margin:16px 0 2px;">')
    out.append('      <span id="lianxi-list-title" style="font-family:%s;font-size:16px;'
               'font-weight:900;">全部材料</span>' % DISPLAY)
    out.append("    </div>")
    out += build_home_rows(subjects, items)
    # 通往 /lianxi/ 的唯一出口。原来它在清单表头，跟「换一份」「全部 44」
    # 三个措辞挤在首屏、指同一个地方；挪到清单末尾，翻完了才问要不要换个翻法。
    out.append('    <a href="/lianxi/" style="display:flex;align-items:center;'
               'justify-content:space-between;gap:10px;margin-top:14px;padding:12px 14px;'
               'background:var(--color-paper-2);border:1px solid var(--color-border);'
               'border-radius:12px;font-size:13px;color:var(--color-ink-2);">'
               '<span>按科分节看全部 %d 份</span>'
               '<span style="flex-shrink:0;color:var(--color-muted-5);">→</span></a>' % len(items))
    out += build_order(subjects, items)
    out.append(END)
    return "\n".join(out)


# ── /lianxi/ 首页 ────────────────────────────────────────────────

INDEX_OUT = os.path.join(OUT_DIR, "index.html")


# lianxi/index.html 里有别处手工插进来的块（八年级语文学习入口，见
# docs/shiju-deployment.md），本脚本整页重写时会把它冲掉。重写前从旧文件里
# 取出来，插回 h1 后面。2026-10-03 跑本脚本时漏掉过一次，入口在线下消失了。
HAND_BLOCKS = ("shiju-entry",)


def keep_hand_blocks(path, html_text):
    try:
        old = open(path, encoding="utf-8").read()
    except FileNotFoundError:
        return html_text
    for name in HAND_BLOCKS:
        m = re.search(r"<!-- %s:start -->.*?<!-- %s:end -->\n*" % (name, name), old, re.S)
        if not m or ("<!-- %s:start -->" % name) in html_text:
            continue
        h1 = html_text.find("</h1>")
        if h1 < 0:
            sys.exit("lianxi/index.html 找不到 </h1>，手工块 %s 没处放" % name)
        cut = h1 + len("</h1>\n")
        html_text = html_text[:cut] + m.group(0) + html_text[cut:]
    return html_text

INDEX_HEAD = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png">
<title>上海中考练习材料 · {n} 份免费 — 方拓工作室</title>
<meta name="description" content="{desc}">
<meta name="keywords" content="上海中考练习,中考英语阅读,中考文言文,中考数学例题,中考物理例题,中考化学例题,免费中考材料">
<meta property="og:title" content="上海中考练习材料 · {n} 份免费 — 方拓工作室">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<link rel="canonical" href="{base}/lianxi/">
<meta property="og:url" content="{base}/lianxi/">
<meta property="og:site_name" content="方拓个人工作室">
<meta property="og:locale" content="zh_CN">
<meta property="og:image" content="{base}/assets/og-cover.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="author" content="方拓">
<meta name="theme-color" content="#FAF9F6">
<meta name="format-detection" content="telephone=no">
<link rel="apple-touch-icon" href="../assets/apple-touch-icon.png">
<script type="application/ld+json">{ld}</script>
<style>
</style>
</head>
<body>
<div class="shell">

  <header style="display:flex;align-items:center;justify-content:space-between;padding:14px 22px;background:rgba(250,249,246,0.97);position:sticky;top:0;z-index:10;">
    <a href="/" style="display:flex;align-items:center;gap:8px;">
      <div style="width:26px;height:26px;background:var(--color-brand);color:var(--color-paper);font-family:{df};font-size:15px;font-weight:900;display:flex;align-items:center;justify-content:center;">拓</div>
      <span style="font-family:{df};font-size:17px;font-weight:700;letter-spacing:2px;">方拓</span>
    </a>
    <a href="#wechat" data-cta="nav" style="font-size:13px;background:var(--color-ink);color:var(--color-paper);padding:7px 14px;border-radius:999px;">免费咨询</a>
  </header>

  <main>
  <div style="padding:10px 22px 2px;">
    <nav class="sitenav" aria-label="站内导航">
      <span aria-current="page">题库</span>
      <a href="/math/diagnostic/">诊断</a>
      <a href="/kanban/">我的看板</a>
      <a href="/#cankao">参考</a>
    </nav>
  </div>

  <div style="padding:18px 22px 12px;">
    <h1 style="margin:0 0 6px;font-family:{df};font-size:26px;line-height:1.35;font-weight:900;">全部练习材料</h1>
    <p style="margin:0 0 12px;font-size:14px;color:var(--color-muted);line-height:1.7;">{desc}</p>
"""

INDEX_TAIL = """  </div>

  <div style="padding:20px 22px 6px;">
    <div style="background:var(--color-tutoring-tint);border:1px solid var(--color-tutoring-chip);border-radius:14px;padding:22px 20px;text-align:center;">
      <div style="font-family:{df};font-size:20px;font-weight:900;margin-bottom:6px;">练到卡住的地方，来问我。</div>
      <div style="font-size:13px;color:var(--color-tutoring-deep);margin-bottom:16px;">材料照着练不花钱。第一次学情诊断也不花钱。</div>
      <a href="#wechat" data-cta="price" style="display:block;padding:13px 0;background:var(--color-brand);color:var(--color-paper);font-size:15.5px;font-weight:700;letter-spacing:2px;border-radius:10px;">先做免费学情诊断</a>
    </div>
  </div>

  <div id="wechat" style="scroll-margin-top:64px;background:var(--color-ink);padding:34px 22px;text-align:center;position:relative;overflow:hidden;margin-top:20px;">
    <div style="position:absolute;left:-30px;bottom:-46px;font-family:{df};font-size:170px;font-weight:900;color:rgba(250,249,246,0.045);line-height:1;">拓</div>
    <div style="position:relative;">
      <div style="font-family:{df};font-size:22px;font-weight:900;color:var(--color-paper);margin-bottom:6px;">聊一下，不花钱。</div>
      <div style="font-size:13px;color:var(--color-muted-3);margin-bottom:18px;">长按识别二维码 · 备注「辅导」</div>
      <div style="width:126px;margin:0 auto 12px;"><img src="../assets/wechat-qr.png" alt="微信二维码" loading="lazy" decoding="async" style="display:block;width:126px;height:126px;border-radius:8px;background:var(--color-paper);"></div>
      <div style="font-size:13px;color:var(--color-border-6);margin-bottom:6px;">微信号：<span style="color:var(--color-paper);font-weight:700;letter-spacing:1px;">15900858511</span>（同手机号）</div>
    </div>
  </div>
  </main>

  <footer style="padding:20px 22px 32px;background:var(--color-paper-2);">
    <div style="display:flex;gap:18px;flex-wrap:wrap;margin-bottom:12px;font-size:13.5px;">
      <a href="/" style="color:var(--color-muted);">首页</a>
      <a href="/kanban/" style="color:var(--color-muted);">我的看板</a>
      <a href="/zhongkao" style="color:var(--color-muted);">中考干货</a>
      <a href="/tutoring" style="color:var(--color-muted);">辅导介绍</a>
      <a href="/blog/" style="color:var(--color-muted);">实操笔记</a>
    </div>
    <div style="font-size:12px;color:var(--color-muted-3);">© 2026 方拓个人工作室</div>
  </footer>
</div>

<script src="../assets/analytics.js" defer></script>
<script src="../assets/contact.js" defer></script>
<script src="../assets/cta-bar.js" defer></script>
<script src="../assets/practice.js" defer></script>
</body>
</html>
"""


def build_lianxi_index(subjects, items):
    """/lianxi/ 整页。44 条材料从网站首页搬过来之后的新家。

    首页那边只留控制台和每科一份，整张表在这里，所以这一页才是「全部练习材料」
    这个搜索意图的落地页，canonical 指自己，进 sitemap。
    """
    desc = ("语数英物化 %d 份中考练习材料，点开就能做，不用注册也不收费。"
            "答案和解析收在按钮后面，先自己做完再对。" % len(items))
    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "上海中考练习材料",
        "description": desc,
        "url": BASE + "/lianxi/",
        "inLanguage": "zh-CN",
        "isAccessibleForFree": True,
        "author": {"@type": "Person", "name": "方拓", "url": BASE + "/"},
        "publisher": {"@type": "Person", "name": "方拓", "url": BASE + "/"},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(items),
            "itemListElement": [
                {"@type": "ListItem", "position": n,
                 "name": it["title"], "url": "%s/lianxi/%s" % (BASE, it["slug"])}
                for n, it in enumerate(items, 1)
            ],
        },
    }, ensure_ascii=False, separators=(",", ":"))

    head = INDEX_HEAD.format(n=len(items), desc=esc(desc), base=BASE, ld=ld, df=DISPLAY)
    body = "\n".join(build_console(subjects, items) + build_table(subjects, items))
    return head + body + INDEX_TAIL.format(df=DISPLAY)


def build_brief(subjects, items):
    """zhongkao 上的精简入口卡。完整课程表在首页，这里只报科目和数量再指过去，
    两页内容不重复，免得同一份清单在两个 URL 上自己跟自己抢排名。"""
    parts = []
    for sub in subjects:
        n = len([i for i in items if i["subject"] == sub["slug"]])
        if n:
            parts.append("%s %d 篇" % (sub["short"], n))
    out = [BRIEF_START,
           '    <a href="/#lianxi" style="display:block;background:var(--color-tutoring-tint);'
           'border:1px solid var(--color-tutoring-chip);border-radius:14px;padding:20px;">',
           '      <div style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);'
           'letter-spacing:2px;margin-bottom:6px;">读完方法，接着练</div>',
           '      <div style="font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;'
           'font-size:21px;font-weight:900;margin-bottom:6px;">边读边练 · %d 份材料</div>' % len(items),
           '      <div style="font-size:13.5px;color:var(--color-tutoring-deep);margin-bottom:14px;">%s。'
           '文言文和英语点词看注释，阅读题按分值拆得分点，作文给审题分层和带旁批的范文，'
           '数理化例题先自己做再看分步解答。</div>' % "、".join(parts),
           '      <span style="display:block;text-align:center;padding:12px 0;background:var(--color-tutoring);'
           'color:var(--color-paper);font-size:15px;font-weight:700;letter-spacing:2px;border-radius:10px;">'
           '去首页开始练 →</span>',
           "    </a>", BRIEF_END]
    return "\n".join(out)


# ── 博客文章末尾的「照着练」卡 ────────────────────────────────────────
# 方法讲解和练习材料要双向可达。博客是搜索流量的主要落点，没有这个入口，
# 读者读完方法根本到不了练习区。配对不单独维护，从 items 的 method 字段倒推。

BLOG_START = "<!-- practice-link:start 由 scripts/gen_practice.py 生成，勿手改 -->"
BLOG_END = "<!-- practice-link:end -->"


def build_blog_card(mine):
    out = [BLOG_START,
           '<div style="background:var(--color-tutoring-tint);border:1px solid var(--color-tutoring-chip);'
           'border-radius:12px;padding:16px 18px;margin:26px 0 4px;">',
           '<div style="font-family:var(--font-mono);font-size:11px;color:var(--color-tutoring);'
           'letter-spacing:2px;margin-bottom:4px;">方法看完了，去练这几篇</div>',
           '<div style="font-size:12.5px;color:var(--color-tutoring-deep);margin-bottom:10px;">'
           '站内的练习材料，点开就能用，不用注册。</div>']
    for k, p in enumerate(mine):
        top = "border-top:1px solid var(--color-tutoring-chip);" if k else ""
        out.append('<a href="/lianxi/%s" style="display:flex;gap:9px;align-items:baseline;padding:8px 0;%s">'
                   '<span style="flex-shrink:0;font-family:var(--font-mono);font-size:10.5px;'
                   'color:var(--color-tutoring);">练</span>'
                   '<span style="flex:1;min-width:0;font-size:14px;font-weight:600;color:var(--color-ink);">%s</span>'
                   '<span style="flex-shrink:0;color:var(--color-muted-5);font-size:13px;">→</span></a>'
                   % (p["slug"], top, esc(p["navTitle"])))
    out += ["</div>", BLOG_END]
    return "\n".join(out)


def write_blog_cards(items):
    """把「照着练」卡写进相关博客正文。只动 practice-link 标记之间的内容，
    博客其余部分归 gen_blog.py 管，两个脚本的标记互不重叠。"""
    by_method = {}
    for it in items:
        m = it.get("method")
        if m:
            by_method.setdefault(m["slug"], []).append(it)

    touched, missing = [], []
    for slug, mine in sorted(by_method.items()):
        f = os.path.join(ROOT, "blog/%s.html" % slug)
        if not os.path.exists(f):
            missing.append(slug)
            continue
        s = read(f)
        if BLOG_START not in s:
            missing.append(slug + "（正文里没有 practice-link 标记）")
            continue
        new = splice(s, BLOG_START, BLOG_END, build_blog_card(mine))
        if new != s:
            write(f, new)
            touched.append(slug)
    return touched, missing


def build_llms(subjects, items):
    lines = ["## 中考练习材料（可在站内直接练）", "",
             "英语和文言文点开正文里带下划线的词就有释义（文言文的注释还写明这个词在哪篇课文学过），"
             "文末词表可以盖住释义自测；现代文阅读的参考答案按分值拆成得分点，每个点都注明依据在原文第几段；"
             "作文给审题三层、素材卡和一篇逐段带旁批的范文；数理化例题的解答默认收起，先自己做完再展开，"
             "每一步都写了「为什么这么做」。除了原文和题目，答案一律先收起，先动手再对答案。"
             "全部免费，不用注册。", ""]
    for sub in subjects:
        mine = [i for i in items if i["subject"] == sub["slug"]]
        if not mine:
            continue
        lines.append("%s" % sub["name"])
        for i in mine:
            lines.append("- [%s](%s/lianxi/%s)：%s" % (i["title"], BASE, i["slug"], i.get("summary", "")))
        lines.append("")
    return "\n".join(lines)


def splice(text, start, end, new):
    i, j = text.index(start), text.index(end) + len(end)
    return text[:i] + new + text[j:]


def main():
    subjects, items = load()

    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)

    for it in items:
        write(os.path.join(OUT_DIR, it["slug"] + ".html"), render(it, subjects, items))
    write(INDEX_OUT, keep_hand_blocks(INDEX_OUT, build_lianxi_index(subjects, items)))
    print("已生成 %d 个练习页，外加 /lianxi/ 首页" % len(items))

    touched, missing_cards = write_blog_cards(items)
    if touched:
        print("已刷新博客的「照着练」卡：%s" % "、".join(touched))

    home = read(HOME)
    if START not in home:
        sys.exit("index.html 里找不到 practice:start 标记，先手工加一次版块外壳")
    # 首页 title / meta / 首屏徽章里写死的材料数，2026-08 曾在 11→13 时忘了改，
    # 从此交给脚本一起刷
    home = re.sub(r"\d+ 份(中考)?练习材料", lambda m: "%d 份%s练习材料" % (len(items), m.group(1) or ""), home)
    home = splice(home, START, END, build_block(subjects, items))
    if TIKU_START not in home:
        sys.exit("index.html 里找不到 tiku:start 标记，先手工加一次版块外壳")
    home = splice(home, TIKU_START, TIKU_END, build_tiku())
    # 「站上还有什么」2026-08-20 从首页去掉了，连同 build_map 一起：四个去处在
    # 页脚导航和练习区的科目格子里各有一份，它是第三份，368px 全是重复。
    write(HOME, home)

    zk = read(ZHONGKAO)
    if BRIEF_START not in zk:
        sys.exit("zhongkao.html 里找不到 practice-brief:start 标记，先手工加一次外壳")
    write(ZHONGKAO, splice(zk, BRIEF_START, BRIEF_END, build_brief(subjects, items)))

    llms = read(LLMS)
    m = re.search(r"## 中考练习材料.*?(?=\n## |\Z)", llms, re.S)
    if not m:
        sys.exit("llms.txt 里找不到「## 中考练习材料」小节")
    llms = llms[: m.start()] + build_llms(subjects, items) + llms[m.end():]
    llms = re.sub(r"\d+ 份(中考)?练习材料", lambda m2: "%d 份%s练习材料" % (len(items), m2.group(1) or ""), llms)
    write(LLMS, llms)
    print("已重写首页课程表、zhongkao 入口卡、llms.txt")

    for script in ("scripts/gen_sitemap.py", "scripts/gen_css.py"):
        r = subprocess.run([sys.executable, os.path.join(ROOT, script)],
                           cwd=ROOT, capture_output=True, text=True)
        sys.stdout.write(r.stdout)
        if r.returncode:
            sys.stderr.write(r.stderr)

    # ── 自查 ──────────────────────────────────────────────────────
    warn = []
    full = read(LLMS_FULL)
    subj_slugs = {s["slug"] for s in subjects}
    post_slugs = {p["slug"] for p in json.loads(read(os.path.join(ROOT, "data/posts.json")))["posts"]}
    topic_slugs = set(bank_topics())
    for s in missing_cards:
        warn.append("博客 %s 收不到「照着练」卡" % s)

    # 首页「怎么用」第一步那句是手写的，不在任何生成标记里，改诊断卷题数时
    # 很容易漏掉。这里比一次，对不上就报出来。
    dn, dm = diag_size()
    want = "%d 题约 %d 分钟" % (dn, dm)
    home = read(HOME)
    for bad in re.findall(r"\d+ 题约 \d+ 分钟", home):
        if bad != want:
            warn.append("index.html 里「%s」跟诊断卷对不上，现在是 %s" % (bad, want))

    for it in items:
        who = it["slug"]
        if it["subject"] not in subj_slugs:
            warn.append("%s 的 subject「%s」不在 subjects 里" % (who, it["subject"]))
        m = it.get("method")
        if not m:
            warn.append("%s 缺 method（该配哪篇方法文章）" % who)
        elif m["slug"] not in post_slugs:
            warn.append("%s 的 method 指向不存在的文章 /blog/%s" % (who, m["slug"]))
        # tiku 是选填的，只有数学材料在题库里有对应知识点；填了就必须指得中。
        t = it.get("tiku")
        if t and t["topic"] not in topic_slugs:
            warn.append("%s 的 tiku 指向不存在的知识点 /math/%s/" % (who, t["topic"]))
        if t and not t.get("why"):
            warn.append("%s 的 tiku 缺 why（卡片上那句说明）" % who)
        if it["subject"] == "math" and not t:
            warn.append("%s 是数学材料却没挂 tiku，学完这一节没有去处" % who)
        if not it.get("summary"):
            warn.append("%s 缺 summary（llms.txt 要用）" % who)
        if "/lianxi/%s" % it["slug"] not in full:
            warn.append("llms-full.txt 缺《%s》的摘要（需手写）" % it["title"])

        if it["subject"] in READING:
            # 英语和文言文共用词表校验，只有必带字段不同：
            # 英语要音标（ipa），文言文要课内出处（source）
            extra = READING[it["subject"]]["extra_key"]
            ids = {int(w["id"]) for w in it["words"]}
            if len(ids) != len(it["words"]):
                warn.append("%s 的词表里 id 有重复" % who)
            used = set()
            for para in it["paragraphs"]:
                for m in GLOSS.finditer(para.get("text") or para["en"]):
                    used.add(int(m.group(1)))
                if not para.get("cn"):
                    warn.append("%s 有段落缺对照译文" % who)
            for i in sorted(used - ids):
                warn.append("%s 正文标了 [%d|…] 但词表里没有第 %d 条" % (who, i, i))
            for i in sorted(ids - used):
                w = next(x for x in it["words"] if int(x["id"]) == i)
                warn.append("%s 词表有「%s」（id %d）但正文里没标注，读者点不到" % (who, w["w"], i))
            for w in it["words"]:
                miss = [k for k in ("w", extra, "pos", "cn", "eg") if not w.get(k)]
                if miss:
                    warn.append("%s 的「%s」缺字段：%s" % (who, w.get("w", "?"), "、".join(miss)))
                if "core" not in w:
                    warn.append("%s 的「%s」没标 core（%s还是%s）"
                                % (who, w["w"], *READING[it["subject"]]["tags"]))
            for q in it.get("questions", []):
                if not (0 <= q["answer"] < len(q["options"])):
                    warn.append("%s 有小题的 answer 下标越界" % who)
        elif it["subject"] == "yuedu":
            if len(it.get("passage", [])) < 3:
                warn.append("%s 的原文不足 3 段（段号要能当依据指路）" % who)
            for qi, q in enumerate(it.get("questions", []), 1):
                for k in ("type", "q", "hint", "sample", "pitfall"):
                    if not q.get(k):
                        warn.append("%s 第 %d 题缺 %s" % (who, qi, k))
                if not q.get("points"):
                    warn.append("%s 第 %d 题没写分值（得分点要按分值拆）" % (who, qi))
                keys = q.get("keys") or []
                if not keys:
                    warn.append("%s 第 %d 题没拆得分点" % (who, qi))
                # 得分点比分值还多，说明分值写错了或者点拆得太碎，
                # 学生照着自评会得出一个假的分数。
                if q.get("points") and len(keys) > q["points"]:
                    warn.append("%s 第 %d 题拆了 %d 个点，却只有 %d 分"
                                % (who, qi, len(keys), q["points"]))
                for ki, k in enumerate(keys, 1):
                    if not k.get("p") or not k.get("from"):
                        warn.append("%s 第 %d 题第 %d 个得分点缺 p 或 from（依据必须指到原文）"
                                    % (who, qi, ki))
        elif it["subject"] == "zuowen":
            for k in ("prompt", "promptNote", "essayNote", "intro"):
                if not it.get(k):
                    warn.append("%s 缺 %s" % (who, k))
            if len(it.get("layers", [])) != 3:
                warn.append("%s 的审题不是三层（事件层 / 情感层 / 认识层）" % who)
            for li, l in enumerate(it.get("layers", []), 1):
                for k in ("name", "grade", "text", "why"):
                    if not l.get(k):
                        warn.append("%s 第 %d 层缺 %s" % (who, li, k))
            if not (it.get("material") or {}).get("items"):
                warn.append("%s 缺素材卡" % who)
            if not it.get("essay"):
                warn.append("%s 缺范文" % who)
            for pi, para in enumerate(it.get("essay", []), 1):
                if not para.get("text") or not para.get("note"):
                    warn.append("%s 范文第 %d 段缺正文或旁批（旁批要写这段在干什么）" % (who, pi))
            if len(it.get("checklist", [])) < 3:
                warn.append("%s 的改稿清单不足 3 条" % who)
        else:
            if not it.get("recall"):
                warn.append("%s 缺 recall（开做之前要能说出来的几条）" % who)
            for pi, p in enumerate(it.get("problems", []), 1):
                for k in ("level", "stem", "hint", "answer", "pitfall"):
                    if not p.get(k):
                        warn.append("%s 例 %d 缺 %s" % (who, pi, k))
                if not p.get("steps"):
                    warn.append("%s 例 %d 没有分步解答" % (who, pi))
                for si, s in enumerate(p.get("steps", []), 1):
                    if not s.get("do") or not s.get("why"):
                        warn.append("%s 例 %d 第 %d 步缺 do 或 why（两栏都要写）" % (who, pi, si))
                for bi, b in enumerate(p.get("check") or [], 1):
                    if not b.get("label"):
                        warn.append("%s 例 %d 第 %d 空缺 label（要写清楚填的是哪个量）" % (who, pi, bi))
                    if not b.get("accept"):
                        warn.append("%s 例 %d 第 %d 空缺 accept（至少给一个标准答案）" % (who, pi, bi))
                    elif not isinstance(b["accept"], list):
                        warn.append("%s 例 %d 第 %d 空的 accept 要写成列表" % (who, pi, bi))

    # 注册表外的孤儿页面。改过 slug 之后旧文件会留在目录里，线上就有一个
    # 谁都链不到、却被搜索引擎收录的死页。
    known = {it["slug"] + ".html" for it in items} | {"index.html"}
    for f in sorted(os.listdir(OUT_DIR)):
        if f.endswith(".html") and f not in known:
            warn.append("lianxi/%s 不在注册表里（改过 slug？删掉或补进 data/practice.json）" % f)

    # 源文件多了没注册的，等于写了没上线
    reg_slugs = {it["slug"] for it in items}
    for f in sorted(os.listdir(SRC_DIR)):
        if f.endswith(".json") and f[:-5] not in reg_slugs:
            warn.append("data/practice/%s 没进注册表，页面不会生成" % f)

    if warn:
        print("\n还有下面几处要处理：")
        for w in warn:
            print("  ! " + w)
        return 1

    print("各处内容齐了，没有遗漏。")
    print("提醒：新增了中文标题就跑一次 python3 scripts/check_font_coverage.py，"
          "字体子集里没有的字会掉回宋体。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
