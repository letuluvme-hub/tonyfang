#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 data/chan.json 生成参禅页 chan/index.html，并调 gen_css.py 注入共享样式。

    python3 scripts/gen_chan.py

新增一则公案的流程：

  1. 在 data/chan.json 的 koans 里加一条（cat 要用 categories 里已有的 id）
  2. 跑本脚本
  3. 跑 python3 scripts/check_font_coverage.py 与 check_prose.py

为什么整页由脚本生成：一则公案要同时出现在「逐则读」的卡片、目录看板的卡片、
范畴计数和进度点四个地方。手写必然对不上，跟练习页是同一个理由。

原文的取用规矩：逐字对维基文库的底本（无门关、碧岩录、六祖坛经、五灯会元），
只做繁转简、断句和加引号，不改字、不润色。节录的在 source 里写明「节自」。
页面底下那句「公案原文皆出典籍」是对读者的承诺，别让它变成空话。

样式上有一条不能破：本页自己的 <style> 里不许出现标题字体的名字。
gen_fonts.py 见到那个名字就把整页当成 class 驱动、连脚本一起收字，
公案里的钵、幡、庵、狐会把子集撑大一圈，而源字体不在仓库里，补不进去。
所以标题走系统楷体、正文走系统宋体，缘由同 chan/index.html 里的注释。
"""
import io
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, "data/chan.json")
OUT = os.path.join(ROOT, "chan/index.html")


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))


# ── 九记：一路一个墨记 ──────────────────────────────────────────────
# 每一路一个笔画记号，取意于这一路本身：圆相、缺口的方、两横之间一道朱、
# 相扣的两环、折过来的一笔、被划掉的三行字、一只钵、交叉的两笔、日压地平。
# 用 currentColor 走墨色，朱色处单独写 var(--cinnabar)，跟全页一套颜色。
# 新增范畴时在这里补一个；没补的会掉回原来那个方框印字，脚本会提醒。
MARKS = {
    "foxing": '<circle cx="24" cy="24" r="17" fill="none" stroke="currentColor" '
              'stroke-width="2.2" stroke-linecap="round" stroke-dasharray="92 15" '
              'transform="rotate(-38 24 24)"></circle>',
    "bore": '<rect x="9" y="9" width="30" height="30" fill="none" stroke="currentColor" '
            'stroke-width="2.2" stroke-dasharray="104 16"></rect>',
    "buer": '<path d="M10 14 L38 14 M10 34 L38 34" fill="none" stroke="currentColor" '
            'stroke-width="2.2" stroke-linecap="round"></path>'
            '<path d="M17 24 L31 24" stroke="var(--cinnabar)" stroke-width="2.2" '
            'stroke-linecap="round"></path>',
    "yinguo": '<circle cx="17" cy="24" r="10.5" fill="none" stroke="currentColor" '
              'stroke-width="2.2"></circle>'
              '<circle cx="31" cy="24" r="10.5" fill="none" stroke="currentColor" '
              'stroke-width="2.2" opacity="0.62"></circle>',
    "fangbian": '<path d="M8 34 L22 12 L28 22" fill="none" stroke="currentColor" '
                'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"></path>'
                '<path d="M33 27 L40 34" stroke="var(--cinnabar)" stroke-width="2.2" '
                'stroke-linecap="round"></path>',
    "yanquan": '<path d="M11 17 L37 17 M11 25 L30 25 M11 33 L24 33" fill="none" '
               'stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
               'opacity="0.6"></path>'
               '<path d="M7 38 L41 11" stroke="var(--cinnabar)" stroke-width="2.2" '
               'stroke-linecap="round"></path>',
    "riyong": '<path d="M11 20 Q24 36 37 20" fill="none" stroke="currentColor" '
              'stroke-width="2.2" stroke-linecap="round"></path>'
              '<path d="M9 20 L39 20" stroke="currentColor" stroke-width="2.2" '
              'stroke-linecap="round"></path>',
    "jifeng": '<path d="M11 11 L37 37 M37 11 L11 37" fill="none" stroke="currentColor" '
              'stroke-width="2.2" stroke-linecap="round"></path>',
    "shengsi": '<circle cx="24" cy="21" r="9.5" fill="none" stroke="currentColor" '
               'stroke-width="2.2"></circle>'
               '<line x1="5" y1="31" x2="43" y2="31" stroke="currentColor" '
               'stroke-width="2.2" stroke-linecap="round"></line>',
}


def columns(n):
    """给这一路挑一个列数，让最后一行尽量不留空格子。

    候选只有 4、5、6：1080px 的版心里，卡片落在 170–260px 之间才既排得下
    标题又不至于瘦成一条。同样空格子数时靠近 5 的优先，再并列取小的，
    因为卡片宽一点比密一点好看。
    """
    return min((4, 5, 6), key=lambda c: ((-n) % c, abs(c - 5), c))


# ── 逐则读：一则一篇 ────────────────────────────────────────────────
def koan_article(k, i, cat):
    return """
      <article class="koan{active}" id="k-{slug}" data-slug="{slug}" data-cat="{cat}">
        <div class="koan-meta"><span class="koan-num">{n}</span><span class="koan-tick" aria-hidden="true"></span><a class="koan-cat" href="#cat-{cat}" data-jump="{cat}" title="看这个范畴下的全部公案">{catname}</a><span class="koan-era">{era}</span></div>
        <h2 class="koan-title">{title}</h2>
        <div class="koan-keyline"><span class="koan-key">{key}</span><span class="koan-gradient" aria-hidden="true"></span></div>
        <p class="koan-text">{text}</p>
        <div class="koan-src">{source}</div>
        <button class="koan-toggle" type="button" aria-expanded="false" aria-controls="panel-{i}"><span class="koan-sign" aria-hidden="true">＋</span><span>现代解读</span><span class="koan-kbd" aria-hidden="true">space</span></button>
        <div class="koan-panel" id="panel-{i}"><div><div class="koan-quote"><p>{modern}</p></div></div></div>
      </article>""".format(
        active=" is-active" if i == 1 else "", i=i, slug=esc(k["slug"]),
        cat=esc(k["cat"]), catname=esc(cat["name"]), n=esc(k["n"]),
        era=esc(k["era"]), title=esc(k["title"]), key=esc(k["key"]),
        text=esc(k["text"]), source=esc(k["source"]), modern=esc(k["modern"]))


# ── 目录看板：一个范畴一节 ──────────────────────────────────────────
def board_section(cat, koans, idx):
    cards = "".join("""
            <a class="card" href="#k-{slug}" data-go="{i}" data-slug="{slug}">
              <span class="card-n">{n}</span>
              <span class="card-title">{title}</span>
              <span class="card-key">{key}</span>
              <span class="card-src">{source}</span>
            </a>""".format(i=k["_i"], slug=esc(k["slug"]), n=esc(k["n"]),
                           title=esc(k["title"]), key=esc(k["key"]),
                           source=esc(k["source"])) for k in koans)

    mark = MARKS.get(cat["id"])
    if mark:
        seal = ('<span class="cat-mark" aria-hidden="true">'
                '<svg viewBox="0 0 48 48">%s</svg></span>' % mark)
    else:
        # 没画记号的范畴掉回原来那个方框印字，页面不会开天窗
        seal = '<span class="cat-seal" aria-hidden="true">%s</span>' % esc(cat["seal"])

    return """
      <section class="cat{tint}" id="cat-{cid}">
        <div class="cat-inner">
          <div class="cat-hd">
            {seal}
            <div class="cat-text">
              <h2 class="cat-name">{name}<span class="cat-gloss">{gloss}</span></h2>
              <p class="cat-note">{note}</p>
            </div>
            <span class="cat-count" data-cat-count="{cid}">{count} 则</span>
          </div>
          <div class="cards" style="--cols:{cols};">{cards}
          </div>
        </div>
      </section>""".format(
        tint=" is-tinted" if idx % 2 else "", cid=esc(cat["id"]), seal=seal,
        name=esc(cat["name"]), gloss=esc(cat["gloss"]), note=esc(cat["note"]),
        count=len(koans), cols=columns(len(koans)), cards=cards)


PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 100 100%27%3E%3Crect width=%27100%27 height=%27100%27 fill=%27%239C3B2E%27/%3E%3Ctext x=%2750%27 y=%2774%27 font-size=%2764%27 text-anchor=%27middle%27 fill=%27%23F5F0E8%27 font-family=%27serif%27 font-weight=%27900%27%3E拓%3C/text%3E%3C/svg%3E">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<title>参禅 · {total}则禅宗公案与现代读法</title>
<meta name="description" content="{desc}">
<meta name="keywords" content="禅宗公案,无门关,碧岩录,五灯会元,六祖坛经,佛性,般若,不二,因果,方便,不立文字,平常心是道">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<link rel="canonical" href="https://fangtuo.top/chan/">
<meta property="og:type" content="article">
<meta property="og:title" content="参禅 · {total}则禅宗公案与现代读法">
<meta property="og:description" content="{ogdesc}">
<meta property="og:url" content="https://fangtuo.top/chan/">
<meta property="og:site_name" content="方拓个人工作室">
<meta property="og:locale" content="zh_CN">
<meta name="twitter:card" content="summary">
<meta name="author" content="方拓">
<meta name="theme-color" content="#F5F0E8">
<meta name="format-detection" content="telephone=no">
<noscript></noscript>
<script>document.documentElement.className+=" js";</script>
<style>
{css}
</style>
</head>
<body>

<div class="texture" aria-hidden="true"></div>

<div class="page">

  <header class="hd">
    <a class="hd-home" href="/">
      <span class="hd-arrow" aria-hidden="true">←</span>
      <span class="hd-seal" aria-hidden="true">拓</span>
      <span class="hd-home-short">主站</span>
      <span class="hd-home-long">返回 方拓主站</span>
    </a>
    <div class="hd-mid">
      <h1 class="hd-name">参禅</h1>
      <div class="hd-sub">{total}则公案 · {ncat}路</div>
    </div>
    <div class="hd-right">
      <a class="hd-view" id="view-toggle" href="#mulu">目录</a>
      <div class="hd-count" id="count">{total} 则</div>
    </div>
  </header>

  <main class="stage">
    <div class="decor decor-ring" aria-hidden="true"></div>
    <div class="decor decor-hill" aria-hidden="true">
      <svg viewBox="0 0 1440 150" preserveAspectRatio="none"><polyline points="0,132 210,58 340,104 520,34 700,120 880,66 1080,116 1240,72 1440,128" fill="none" stroke="#1F1D1A" stroke-width="2"></polyline></svg>
    </div>

    <div class="board" id="board">
      <div class="board-lead">
        <p>{total} 则公案，分 {ncat} 路。前七路是佛学范畴，机锋是禅门自己的接引方式，生死单列一路。从上往下读是一条完整的线，先问佛是什么，再拆掉问的人手里抱着的东西，落回吃饭洗碗，最后到闭眼那一刻。单拿一路读也行，每一节自己站得住。</p>\n        <p class="board-src">原文照录底本，《无门关》四十八则全收，另有《碧岩录》四十一则、《五灯会元》十一则、《六祖坛经》一则。逐字对过维基文库，只做繁转简、断句和加引号。</p>
        <p class="board-meta"><span id="read-count">读过 0 / {total}</span><button class="board-reset" id="reset-read" type="button">清空进度</button></p>
      </div>{sections}
    </div>

    <div class="deck" id="deck" aria-live="polite">{articles}

    </div>

    <nav class="pager" aria-label="公案翻页">
      <button class="arrow" type="button" data-dir="-1" aria-label="上一则">←</button>
      <div class="progress">
        <a class="pager-chip" id="pager-chip" href="#mulu">目录</a>
        <div class="track" id="track"></div>
      </div>
      <button class="arrow" type="button" data-dir="1" aria-label="下一则">→</button>
    </nav>

    <p class="hint"><span class="hint-swipe">左右滑动翻页</span><span class="hint-key">← → 翻页 &nbsp;·&nbsp; SPACE 展开解读 &nbsp;·&nbsp; M 目录</span></p>

  </main>

  <footer class="ft">
    <div>公案原文皆出典籍，逐字对过底本，只做繁转简与断句。范畴划分与解读为个人一家之言。</div>
    <a href="/">方拓 · tonyfang.top ↗</a>
  </footer>

</div>

<script>
window.CHAN = {data};
{js}
</script>

</body>
</html>
"""


def main():
    reg = json.load(io.open(REG, encoding="utf-8"))
    cats = reg["categories"]
    koans = reg["koans"]
    by_id = {c["id"]: c for c in cats}

    problems = []
    seen = set()
    for i, k in enumerate(koans):
        k["_i"] = i
        who = "第 %s 则 %s" % (k.get("n", "?"), k.get("title", "?"))
        for field in ("n", "slug", "cat", "title", "key", "era", "source", "text", "modern"):
            if not k.get(field):
                problems.append("%s 缺 %s" % (who, field))
        if k.get("cat") not in by_id:
            problems.append("%s 的 cat「%s」不在 categories 里" % (who, k.get("cat")))
        if k.get("slug") in seen:
            problems.append("slug 重复：%s" % k.get("slug"))
        seen.add(k.get("slug"))
        # 原文里出现破折号多半是从别处粘来的，页面正文不许有
        for ch in ("—", "–"):
            if ch in k.get("modern", ""):
                problems.append("%s 的解读里有破折号" % who)

    # 序号要跟排列顺序一致，否则目录卡片上的号和翻页时的号对不上。
    # 位数跟着总数走：不到一百则补两位，到了一百则补三位，一列数字才对得齐。
    w = max(2, len(str(len(koans))))
    for i, k in enumerate(koans, 1):
        want = str(i).zfill(w)
        if k["n"] != want:
            problems.append("第 %d 条的 n 是「%s」，应为「%s」" % (i, k["n"], want))

    # 注册表里的顺序必须按范畴聚拢，看板才不会把同一范畴拆成两段
    order = [k["cat"] for k in koans]
    for c in cats:
        pos = [i for i, x in enumerate(order) if x == c["id"]]
        if pos and pos[-1] - pos[0] + 1 != len(pos):
            problems.append("范畴「%s」的公案在注册表里不连续，看板会拆成两段" % c["name"])
        if not pos:
            problems.append("范畴「%s」下一则公案都没有" % c["name"])

    nomark = [c["name"] for c in cats if c["id"] not in MARKS]

    if problems:
        print("注册表有问题，没有生成页面：")
        for p in problems:
            print("  ! " + p)
        return 1

    articles = "".join(koan_article(k, i, by_id[k["cat"]])
                       for i, k in enumerate(koans, 1))
    sections = "".join(
        board_section(c, [k for k in koans if k["cat"] == c["id"]], i)
        for i, c in enumerate(cats))

    data = json.dumps(
        {"koans": [{"s": k["slug"], "n": k["n"], "t": k["title"], "c": k["cat"]}
                   for k in koans],
         "cats": [{"id": c["id"], "name": c["name"]} for c in cats]},
        ensure_ascii=False, separators=(",", ":"))

    desc = ("%d 则禅宗公案，分 %d 路编排（佛性、般若、不二、因果、方便、言诠、日用、机锋、生死）。"
            "《无门关》四十八则全收，另收《碧岩录》《五灯会元》《六祖坛经》。"
            "文言原文逐字对过底本，附出处与现代白话解读，有目录看板可按范畴学。"
            % (len(koans), len(cats)))
    ogdesc = "%d 则公案，%d 路编排。原文逐字对底本，解读为个人一家之言。一屏一则，读完即停。" % (
        len(koans), len(cats))

    css = io.open(os.path.join(ROOT, "scripts/chan.css"), encoding="utf-8").read().strip()
    js = io.open(os.path.join(ROOT, "scripts/chan.js"), encoding="utf-8").read().strip()

    html = PAGE.format(total=len(koans), ncat=len(cats), desc=desc, ogdesc=ogdesc,
                       css=css, js=js, articles=articles, sections=sections, data=data)
    io.open(OUT, "w", encoding="utf-8").write(html)
    print("已写入 chan/index.html：%d 则公案，%d 个范畴" % (len(koans), len(cats)))
    for c in cats:
        n = sum(1 for k in koans if k["cat"] == c["id"])
        print("  %s · %s  %d 则" % (c["name"], c["gloss"], n))

    if nomark:
        print("\n提醒：这几路还没画墨记，暂时掉回方框印字 —— " + "、".join(nomark))

    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts/gen_css.py")],
                       cwd=ROOT, capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode:
        sys.stderr.write(r.stderr)
        return r.returncode

    print("\n提醒：跑一次 check_font_coverage.py 和 check_prose.py 再上线。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
