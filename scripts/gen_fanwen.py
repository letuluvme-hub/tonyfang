#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 data/fanwen.json 生成「范文逐篇讲」：目录页 zuowen/fanwen/index.html，
每篇范文一页 zuowen/fanwen/<slug>/index.html。

    python3 scripts/gen_fanwen.py

数据结构
  types[]      四类题型，id 固定为 s1-s4（题型地图 /zuowen/ 的按钮链到 fanwen/#s1 这类锚点）
    flow / key   结构条四段，key 是慢镜头那一段的下标
    items[]      kind=classic 名家片段，kind=essay 原创范文
      year       有就是上海中考真题年份，没有就是练手题
      prompt     原题带材料时填，页面上照录
      paras[]    正好四段，与 flow 一一对应，每段 text + note（旁批）

新增一篇
  1. 在对应题型的 items 里加一条，slug 用拼音，定下来就别改（改了就是改线上 URL）
  2. 跑本脚本，它会检查字数（600-700）、段数、slug 重复、引号是不是“”
  3. 跑 python3 .claude/skills/human-writing/scripts/check_prose.py 查正文（名家原文除外）

页面不用标题字体子集，标题走 Google Fonts 的 ZCOOL XiaoWei，跟其他作文页一致，
不用跑 check_font_coverage.py。作文页不进 sitemap，跟 /zuowen/ 其他页面保持一致。
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "fanwen.json")
OUT = os.path.join(ROOT, "zuowen", "fanwen")
NUMS = "①②③④"
MIN_CHARS = 600
MAX_CHARS = 700   # 题目要求“600字左右”，超过 700 就不算左右了

e = lambda s: html.escape(s, quote=False)
ea = lambda s: html.escape(s, quote=True)


def chars(paras):
    return sum(len(re.sub(r"\s", "", p["text"])) for p in paras)


def check(data):
    errs, seen = [], set()
    for t in data["types"]:
        if len(t["flow"]) != 4:
            errs.append(f"{t['name']} 结构条不是四段")
        for it in t["items"]:
            s = it["slug"]
            if not re.fullmatch(r"[a-z0-9-]+", s):
                errs.append(f"{s} slug 只能用小写字母、数字和连字符")
            if s in seen:
                errs.append(f"slug 重复：{s}")
            seen.add(s)
            if it["kind"] == "essay":
                if len(it["paras"]) != 4:
                    errs.append(f"《{it['title']}》不是四段")
                n = chars(it["paras"])
                if n < MIN_CHARS:
                    errs.append(f"《{it['title']}》只有 {n} 字，不到 {MIN_CHARS}")
                if n > MAX_CHARS:
                    errs.append(f"《{it['title']}》有 {n} 字，超过 {MAX_CHARS}，不像“600字左右”")
                if "「" in "".join(p["text"] for p in it["paras"]):
                    errs.append(f"《{it['title']}》用了「」，中考按国家标点规范用“”")
                for k in ("eye", "eyeNote", "material", "beats", "steal", "try", "hook"):
                    if not it.get(k):
                        errs.append(f"《{it['title']}》缺 {k}")
    return errs


CSS = """
:root{
  --bg:#F5F6F2;--card:#FFFFFF;--ink:#1E2A45;--muted:#5D6678;--line:#D4DAD4;
  --grid:#B9D3C6;--grid-strong:#6FA58B;--soft:#E9EEE9;
  --yellow:#E9B824;--rouge:#B8323F;--green:#2D7560;--on-ink:#FFFFFF;--on-rouge:#FFFFFF;
  --display:"ZCOOL XiaoWei","Songti SC","STSong","Noto Serif SC","SimSun",serif;
  --body:system-ui,-apple-system,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans SC",sans-serif;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --bg:#12171F;--card:#1B222D;--ink:#E8ECF2;--muted:#A2ABBA;--line:#2E3745;--grid:#24342F;--grid-strong:#4C7A66;--soft:#222A35;--rouge:#D9505D;--green:#6DBA9F;--on-ink:#12171F;}}
:root[data-theme="dark"]{--bg:#12171F;--card:#1B222D;--ink:#E8ECF2;--muted:#A2ABBA;--line:#2E3745;--grid:#24342F;--grid-strong:#4C7A66;--soft:#222A35;--rouge:#D9505D;--green:#6DBA9F;--on-ink:#12171F;}
html{scroll-padding-top:calc(76px + env(safe-area-inset-top,0px));scroll-behavior:smooth}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
*,*::before,*::after{box-sizing:border-box}
body{margin:0;background-color:var(--bg);color:var(--ink);font-family:var(--body);font-size:18px;line-height:1.85;-webkit-text-size-adjust:100%;
  background-image:linear-gradient(color-mix(in srgb,var(--grid) 40%,transparent) 1px,transparent 1px),linear-gradient(90deg,color-mix(in srgb,var(--grid) 40%,transparent) 1px,transparent 1px);
  background-size:36px 36px;background-position:-1px -1px;background-attachment:fixed;
  padding-bottom:env(safe-area-inset-bottom,0px)}
:focus-visible{outline:3px solid var(--yellow);outline-offset:3px}
h1,h2,h3,p,ol,ul,dl{margin:0}
a{color:inherit}
button{font:inherit;color:inherit;cursor:pointer}
.top{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--bg) 93%,transparent);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding-top:env(safe-area-inset-top,0px)}
.top-in{max-width:980px;margin:0 auto;padding:10px 20px;display:flex;align-items:center;gap:14px;min-height:58px}
.mark{display:flex;align-items:center;gap:10px;font-family:var(--display);font-size:1.05rem;white-space:nowrap;text-decoration:none}
.mark .cm{width:28px;height:28px;border:1.5px solid var(--grid-strong);display:grid;place-items:center}
.mark .cm b{font-weight:400;color:var(--rouge);transform:translate(4px,-5px) rotate(-8deg)}
.chipnav{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;flex:1;-webkit-mask-image:linear-gradient(90deg,transparent,#000 14px)}
.chipnav::-webkit-scrollbar{display:none}
.chipnav a{font-size:.84rem;text-decoration:none;color:var(--muted);padding:5px 11px;border:1px solid var(--line);border-radius:999px;background:var(--card);white-space:nowrap}
.writing-links{max-width:980px;margin:0 auto;padding:12px 20px 0;display:flex;flex-wrap:wrap;gap:8px}
.writing-links a{display:flex;align-items:center;min-height:44px;padding:8px 11px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--muted);font-size:.85rem;line-height:1.35;text-decoration:none;white-space:nowrap}
.writing-links a[aria-current="page"]{background:var(--ink);color:var(--on-ink);border-color:var(--ink)}
main{max-width:980px;margin:0 auto;padding:0 20px 80px}
.narrow{max-width:740px;margin:0 auto}
footer{max-width:740px;margin:0 auto;padding:20px;color:var(--muted);font-size:.85rem;text-align:center}
.kicker{font-size:.8rem;letter-spacing:.08em;color:var(--muted)}
h1{font-family:var(--display);font-weight:400;font-size:clamp(30px,7.4vw,46px);line-height:1.25;text-wrap:balance}
h2{font-family:var(--display);font-weight:400;font-size:clamp(24px,5.6vw,32px);line-height:1.3}
h3{font-family:var(--display);font-weight:400;font-size:1.2rem;line-height:1.4}
.tag{display:inline-block;font-size:.74rem;line-height:1.7;padding:0 7px;letter-spacing:.02em;vertical-align:2px;white-space:nowrap}
.tag.real{background:var(--rouge);color:var(--on-rouge)}
.tag.classic{background:var(--ink);color:var(--on-ink)}
.tag.drill{border:1px solid var(--grid-strong);color:var(--muted);line-height:1.5}
.note{border-left:4px solid var(--yellow);background:var(--card);padding:12px 16px;margin:14px 0;font-size:.95rem}
.note b{display:block;font-size:.8rem;letter-spacing:.1em;color:var(--muted)}
.method{display:grid;grid-template-columns:44px 1fr;gap:14px;background:var(--card);border:1.5px solid var(--ink);padding:14px 16px;margin:16px 0}
.seal{width:44px;height:44px;background:var(--rouge);color:var(--on-rouge);display:grid;place-items:center;font-family:var(--display);font-size:1.4rem;transform:rotate(-4deg);box-shadow:inset 0 0 0 3px var(--rouge),inset 0 0 0 4.5px var(--on-rouge)}
.method b{font-family:var(--display);font-weight:400;font-size:1.15rem;display:block}
.method p{font-size:.96rem}
.flowbar{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border:1.5px solid var(--grid-strong);background:var(--card)}
.flowbar li{padding:6px 4px;text-align:center;font-size:.82rem;line-height:1.4;border-right:1px solid var(--grid);color:var(--muted)}
.flowbar li:last-child{border-right:0}
.flowbar li b{display:block;font-weight:400;font-family:var(--display);font-size:1rem;color:var(--ink)}
.flowbar li.k{background:var(--rouge);color:var(--on-rouge)}
.flowbar li.k b{color:var(--on-rouge)}
@media (max-width:360px){body{font-size:17px}.top-in,main,.writing-links{padding-left:14px;padding-right:14px}.flowbar li{font-size:.74rem;padding:6px 2px}}
@media print{.top,.writing-links,.toggle,.pager{display:none!important}body{background:#fff;font-size:12pt}}
"""

CSS_INDEX = """
.cover{padding:6vh 0 22px}
.cover h1{margin-top:6px}
.cover p.sub{color:var(--muted);margin-top:12px;max-width:640px}
.how{list-style:none;padding:0;margin:20px 0 0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;counter-reset:st}
.how li{counter-increment:st;background:var(--card);border:1.5px solid var(--grid-strong);padding:12px 14px 12px 50px;position:relative;font-size:.93rem;line-height:1.65}
.how li::before{content:counter(st);position:absolute;left:12px;top:12px;width:28px;height:28px;border:1.5px solid var(--rouge);color:var(--rouge);display:grid;place-items:center;font-family:var(--display);line-height:1}
.how li b{display:block;font-weight:600}
@media (max-width:760px){.how{grid-template-columns:1fr}}
.type{padding-top:40px}
.typehead{display:flex;align-items:center;gap:14px}
.typehead i{font-style:normal;width:52px;height:52px;border:1.5px solid var(--rouge);color:var(--rouge);display:grid;place-items:center;font-family:var(--display);font-size:1.8rem;flex:0 0 auto;background:var(--card)}
.typehead small{display:block;color:var(--muted);font-size:.85rem;font-family:var(--body);letter-spacing:.02em}
.type .lead{color:var(--muted);margin:10px 0 14px;max-width:700px;font-size:.96rem}
.type .flowbar{max-width:560px;margin-bottom:16px}
.cards{list-style:none;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
@media (max-width:700px){.cards{grid-template-columns:1fr}}
.cards a{display:flex;flex-direction:column;gap:4px;height:100%;background:var(--card);border:1.5px solid var(--grid-strong);padding:14px 16px;text-decoration:none;transition:border-color .15s,transform .15s}
.cards a:hover{border-color:var(--ink);transform:translateY(-1px)}
@media (prefers-reduced-motion:reduce){.cards a{transition:none}.cards a:hover{transform:none}}
.cards .row1{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.cards h3{font-size:1.25rem}
.cards p{color:var(--muted);font-size:.92rem;line-height:1.6}
.cards .foot{margin-top:auto;padding-top:6px;font-size:.8rem;color:var(--muted)}
.cards .foot span+span::before{content:"·";margin:0 6px}
.nocl{font-size:.88rem;color:var(--muted);margin:-4px 0 12px}
.years{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:8px;margin-top:12px}
.years a{display:flex;gap:10px;align-items:baseline;background:var(--card);border:1px solid var(--line);padding:9px 12px;text-decoration:none;min-height:44px;font-size:.93rem;line-height:1.5}
.years a b{font-family:var(--display);font-weight:400;color:var(--rouge);flex:0 0 auto}
.years a i{font-style:normal;color:var(--muted);font-size:.8rem;margin-left:auto;flex:0 0 auto}
.src{font-size:.8rem;color:var(--muted);margin-top:10px}
details.more{margin-top:40px;background:var(--card);border:1.5px solid var(--grid-strong)}
details.more summary{cursor:pointer;padding:14px 16px;font-family:var(--display);font-size:1.2rem;list-style:none;display:flex;justify-content:space-between;align-items:center;min-height:52px}
details.more summary::-webkit-details-marker{display:none}
details.more summary::after{content:"+";color:var(--rouge);font-size:1.4rem;line-height:1}
details.more[open] summary::after{content:"−"}
details.more .body{padding:0 16px 16px}
details.more ol{padding-left:1.3em}
details.more li{margin:6px 0;font-size:.95rem}
details.more li b{font-weight:600}
"""

CSS_PIECE = """
.crumb{font-size:.85rem;color:var(--muted);padding:22px 0 0}
.crumb a{color:var(--muted)}
.head{padding:14px 0 18px}
.head h1{margin:8px 0 4px}
.head .hook{color:var(--muted);font-size:.98rem}
.head .kicker{display:block;margin-top:6px}
.meta{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;font-size:.93rem;line-height:1.7;margin:4px 0 18px;background:var(--card);border:1.5px solid var(--grid-strong);padding:12px 14px}
.meta dt{color:var(--muted);white-space:nowrap}
.meta dd{margin:0}
.meta .sig{color:var(--rouge);font-weight:600;margin-right:8px}
.prompt{font-size:.9rem;color:var(--ink)}
.paper{background:var(--card);border:1.5px solid var(--grid-strong);padding:6px 20px 14px;margin-top:16px}
.para{padding:12px 0;border-top:1px dashed var(--grid)}
.para:first-child{border-top:0}
.para .seg{font-size:.82rem;color:var(--muted);margin-bottom:4px}
.para.k .seg{color:var(--rouge);font-weight:600}
.para .seg .tag{margin-left:6px;background:var(--rouge);color:var(--on-rouge)}
.para .txt{text-indent:2em;font-size:1.05rem;line-height:2}
.para.k .txt{background:color-mix(in srgb,var(--rouge) 6%,var(--card));box-shadow:-10px 0 0 color-mix(in srgb,var(--rouge) 6%,var(--card)),10px 0 0 color-mix(in srgb,var(--rouge) 6%,var(--card))}
.pz{margin-top:8px;border-left:4px solid var(--yellow);background:var(--soft);padding:9px 12px;font-size:.93rem;line-height:1.75}
.pz b,.try b{display:block;font-size:.78rem;letter-spacing:.1em;color:var(--muted);font-weight:600}
.bare .pz,.bare .beats{display:none}
.beats{margin:18px 0 4px}
.beats .bh{font-size:.82rem;color:var(--muted);margin-bottom:6px}
.beats ol{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:6px;counter-reset:bt}
.beats li{counter-increment:bt;font-size:.86rem;line-height:1.4;padding:4px 10px 4px 4px;border:1.5px solid var(--rouge);color:var(--rouge);background:var(--card);display:flex;align-items:center;gap:6px}
.beats li::before{content:counter(bt);width:18px;height:18px;background:var(--rouge);color:var(--on-rouge);display:grid;place-items:center;font-size:.72rem;line-height:1;flex:0 0 auto}
.try{border:1.5px dashed var(--green);padding:12px 16px;margin-top:14px;background:var(--card)}
.try p{font-size:.95rem}
.plabel{font-size:.82rem;color:var(--rouge);font-weight:600;margin:16px 0 4px}
.orig{margin:0;padding:12px 16px;border-left:3px solid var(--ink);background:var(--card);font-family:var(--display);font-size:1.04rem;line-height:2}
.orig p{text-indent:2em}
.orig p+p{margin-top:4px}
.src{font-size:.8rem;color:var(--muted);margin-top:8px}
h2.h{font-size:1.3rem;margin:26px 0 10px}
.map{display:grid;grid-template-columns:auto 1fr;border:1.5px solid var(--grid-strong);background:var(--card)}
.map dt,.map dd{margin:0;padding:10px 12px;border-bottom:1px solid var(--grid);font-size:.94rem;line-height:1.75}
.map dt{font-family:var(--display);white-space:nowrap;border-right:1px solid var(--grid)}
.map dt.k{color:var(--rouge)}
.map dt:last-of-type,.map dd:last-of-type{border-bottom:0}
.pager{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:34px}
.pager a{display:flex;flex-direction:column;gap:2px;background:var(--card);border:1.5px solid var(--grid-strong);padding:12px 14px;text-decoration:none;min-height:64px}
.pager a small{color:var(--muted);font-size:.8rem}
.pager a span{font-family:var(--display);font-size:1.05rem;line-height:1.4}
.pager a.next{text-align:right}
.pager .back{grid-column:1/-1;text-align:center;align-items:center;justify-content:center;flex-direction:row;min-height:48px}
.toggle{position:fixed;right:14px;bottom:calc(14px + env(safe-area-inset-bottom,0px));z-index:30;border:1.5px solid var(--ink);background:var(--ink);color:var(--on-ink);border-radius:999px;padding:8px 16px;min-height:44px;font-size:.9rem;box-shadow:0 4px 14px rgba(0,0,0,.16)}
.toggle[aria-pressed="true"]{background:var(--card);color:var(--ink)}
.toggle[hidden]{display:none}
@media (max-width:360px){.paper{padding:4px 14px 12px}}
"""

FONT = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        '<link href="https://fonts.googleapis.com/css2?family=ZCOOL+XiaoWei&display=swap" rel="stylesheet" media="print" onload="this.media=\'all\'">')


def head(title, desc, css):
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#F5F6F2" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#12171F" media="(prefers-color-scheme: dark)">
<script src="/zuowen/theme.js?v=20261003"></script>
<title>{e(title)}</title>
<meta name="description" content="{ea(desc)}">
{FONT}
<style>{CSS.strip()}
{css.strip()}</style>
<link rel="stylesheet" href="/zuowen/theme.css?v=20261003">
</head>
<body>"""


def topbar(chips=""):
    return f"""<header class="top">
  <div class="top-in">
    <a class="mark" href="/zuowen/fanwen/"><span class="cm" aria-hidden="true"><b>范</b></span><span>范文逐篇讲</span></a>
    <nav class="chipnav" aria-label="题型">{chips}</nav>
  </div>
</header>
<nav class="writing-links" aria-label="作文工具">
  <a href="/zuowen/">题型地图</a>
  <a href="/zuowen/bujuyige/">不拘一格引导</a>
  <a href="/zuowen/shouce/">写作手册</a>
  <a href="/zuowen/fanwen/" aria-current="page">范文逐篇讲</a>
</nav>"""


def tag(it):
    if it["kind"] == "classic":
        return '<span class="tag classic">名家片段</span>'
    if it.get("year"):
        return f'<span class="tag real">上海中考 {it["year"]} 年真题</span>'
    return '<span class="tag drill">练手题</span>'


def flowbar(t):
    lis = []
    for i, f in enumerate(t["flow"]):
        cls = ' class="k"' if i == t["key"] else ""
        lis.append(f"<li{cls}><b>{NUMS[i]}</b>{e(f)}</li>")
    return '<ol class="flowbar" aria-label="结构条">' + "".join(lis) + "</ol>"


def card(t, it):
    if it["kind"] == "classic":
        foot = f'<span>{e(it["author"])}</span><span>{e(it["when"].split("，")[0])}</span>'
    else:
        foot = f'<span>题眼「{e(it["eye"])}」</span><span>约 {round(chars(it["paras"]), -1)} 字</span>'
    return (f'<li><a href="{it["slug"]}/"><span class="row1">{tag(it)}</span>'
            f'<h3>《{e(it["title"])}》</h3><p>{e(it["hook"])}</p><span class="foot">{foot}</span></a></li>')


def build_index(data):
    chips = "".join(f'<a href="#{t["id"]}">{e(t["seal"])} {e(t["name"][:2])}</a>' for t in data["types"])
    secs = []
    for t in data["types"]:
        n_real = sum(1 for it in t["items"] if it.get("year") and it["kind"] == "essay")
        secs.append(f"""  <section class="type" id="{t['id']}">
    <div class="typehead"><i>{e(t['seal'])}</i><h2>{e(t['name'])}<small>{len(t['items'])} 篇，其中 {n_real} 篇是中考真题</small></h2></div>
    <p class="lead">{e(t['lead'])}</p>
    {flowbar(t)}
    {f'<p class="nocl">{e(t["classicNote"])}</p>' if t.get("classicNote") else ''}
    <ol class="cards">
      {chr(10).join('      ' + card(t, it) for it in t['items']).strip()}
    </ol>
  </section>""")
    real = sorted(((it["year"], it, t) for t in data["types"] for it in t["items"]
                   if it["kind"] == "essay" and it.get("year")), key=lambda x: x[0], reverse=True)
    years = "".join(f'<li><a href="{it["slug"]}/"><b>{y}</b><span>《{e(it["title"])}》</span><i>{e(t["seal"])}</i></a></li>'
                    for y, it, t in real)
    total = sum(len(t["items"]) for t in data["types"])
    n_es = sum(1 for t in data["types"] for it in t["items"] if it["kind"] == "essay")
    page = head("四类作文范文逐篇讲",
                f"上海中考记叙文四类题型的范文，{len(real)} 道历年中考真题各配一篇原创范文，另有名家片段，逐段旁批，标出慢镜头，附仿写练习。",
                CSS_INDEX)
    page += f"""
{topbar(chips)}
<main id="top">
  <div class="cover">
    <p class="kicker">作文 · 范文</p>
    <h1>四类作文，{total} 篇范文逐篇讲</h1>
    <p class="sub">{n_es} 篇原创范文，其中 {len(real)} 篇用的是上海中考 {real[-1][0]} 到 {real[0][0]} 年的真题，另有 {total - n_es} 段名家片段。按四类题型排好，点开一篇单独读。</p>
    <ol class="how">
      <li><b>先藏起旁批读一遍</b>读完用一句话说出它写了一件什么事。</li>
      <li><b>打开旁批读第二遍</b>对着结构条找四段，数一数慢镜头放慢了几个动作。</li>
      <li><b>只仿写一段</b>每篇最后有一个两百字左右的小练习。</li>
    </ol>
  </div>

{chr(10).join(secs)}

  <section class="type" id="years">
    <div class="typehead"><i>年</i><h2>按年份找<small>上海中考 {real[-1][0]} 到 {real[0][0]} 年作文题</small></h2></div>
    <ol class="years">{years}</ol>
    <p class="src">题目据澎湃新闻 2025 年 6 月 14 日、2026 年 6 月 20 日两篇中考报道所附历年题目汇总，2021 年至 2026 年另与光明网报道核对，带材料的原题见各篇页面。每年都要求写 600 字左右，文中不得透露个人信息。</p>
  </section>

  <details class="more" id="about">
    <summary>范文从哪来</summary>
    <div class="body">
      <p>原创范文是工作室按《写作手册》的四段结构写的，情节虚构，不是哪位同学的考场作文。上海中考不公布满分作文。网上标着“满分作文”的文章，我们查了几家，都没写清是考场原卷、考生回忆还是机构代写，这里一篇不收。名家片段选的是课本里读得到、作者去世已超过五十年的作品，原文取自维基文库。</p>
    </div>
  </details>
  <details class="more" id="parents">
    <summary>家长怎么陪着读</summary>
    <div class="body"><ol>
      <li><b>一周读两篇就够。</b>一篇名家片段，一篇原创范文。名家片段读出声，原创范文让孩子自己默读。</li>
      <li><b>读完别问“你学到了什么”。</b>问慢镜头那一段写了几个动作，让孩子用手指在文章上点出来。</li>
      <li><b>仿写只写一段。</b>写完圈出里面的“我很感动”“我明白了”，每一处换成当时手在干什么、眼睛看着哪里。</li>
      <li><b>四类都读过一篇，回到题型地图。</b>拿一道真题走一遍五分钟流程，看能不能认出它属于哪一类。</li>
    </ol></div>
  </details>
</main>
<footer>范文逐篇讲 · 配合<a href="/zuowen/">题型地图</a>和<a href="/zuowen/shouce/">写作手册</a>使用</footer>
</body>
</html>
"""
    return page


TOGGLE_JS = """<script>
(() => {
  'use strict';
  const KEY='zuowen_fanwen_bare', b=document.getElementById('toggle');
  if(!b) return;
  const apply=on=>{ document.body.classList.toggle('bare',on); b.hidden=false; b.textContent=on?'显示旁批':'藏起旁批'; b.setAttribute('aria-pressed',on?'true':'false'); };
  let bare=false; try{ bare=localStorage.getItem(KEY)==='1'; }catch(e){}
  apply(bare);
  b.addEventListener('click',()=>{ bare=!bare; apply(bare); try{ localStorage.setItem(KEY,bare?'1':'0'); }catch(e){} });
})();
</script>"""


def pager(seq, i):
    prev_ = seq[i - 1] if i > 0 else None
    next_ = seq[i + 1] if i + 1 < len(seq) else None
    h = ['<nav class="pager" aria-label="上一篇和下一篇">']
    h.append(f'<a class="prev" href="../{prev_[1]["slug"]}/"><small>← 上一篇</small><span>《{e(prev_[1]["title"])}》</span></a>' if prev_ else "<span></span>")
    h.append(f'<a class="next" href="../{next_[1]["slug"]}/"><small>下一篇 →</small><span>《{e(next_[1]["title"])}》</span></a>' if next_ else "<span></span>")
    t = seq[i][0]
    h.append(f'<a class="back" href="../#{t["id"]}"><span>回到目录 · {e(t["seal"])} {e(t["name"])}</span></a>')
    h.append("</nav>")
    return "".join(h)


def crumb(t):
    return f'<p class="crumb"><a href="../">范文逐篇讲</a> / <a href="../#{t["id"]}">{e(t["seal"])} {e(t["name"])}</a></p>'


def build_essay(t, it, seq, i):
    n = chars(it["paras"])
    kind = f"上海中考 {it['year']} 年真题" if it.get("year") else "练手题"
    desc = f"《{it['title']}》，{kind}，{t['name']}原创范文约 {round(n, -1)} 字，逐段旁批，标出慢镜头，附仿写练习。{it['hook']}。"
    h = [head(f"《{it['title']}》范文逐段讲 · {t['name']}", desc, CSS_PIECE), topbar(), '<main><div class="narrow">', crumb(t)]
    h.append(f'<div class="head">{tag(it)} <span class="kicker">原创范文 · 学生视角 · 情节虚构</span>'
             f'<h1>《{e(it["title"])}》</h1><p class="hook">{e(it["hook"])}</p></div>')
    h.append('<dl class="meta">')
    if it.get("prompt"):
        h.append(f'<dt>原题</dt><dd class="prompt">{e(it["prompt"])}</dd>')
    h.append(f'<dt>题眼</dt><dd><span class="sig">{e(it["eye"])}</span>{e(it["eyeNote"])}</dd>'
             f'<dt>素材</dt><dd>四个抽屉里的“{e(it["material"])}”</dd>'
             f'<dt>篇幅</dt><dd>约 {round(n, -1)} 字</dd></dl>')
    h.append(flowbar(t))
    h.append('<div class="paper">')
    for j, p in enumerate(it["paras"]):
        k = j == t["key"]
        slow = '<span class="tag">慢镜头</span>' if k else ""
        h.append(f'<div class="para{" k" if k else ""}"><p class="seg">{NUMS[j]} {e(t["flow"][j])}{slow}</p>'
                 f'<p class="txt">{e(p["text"])}</p><p class="pz"><b>旁批</b>{e(p["note"])}</p></div>')
    h.append("</div>")
    h.append('<div class="beats"><p class="bh">慢镜头拆开看</p><ol>' + "".join(f"<li>{e(b)}</li>" for b in it["beats"]) + "</ol></div>")
    h.append(f'<div class="method"><span class="seal" aria-hidden="true">学</span><div><b>能学走的一招</b><p>{e(it["steal"])}</p></div></div>')
    h.append(f'<div class="try"><b>仿写一下</b><p>{e(it["try"])}</p></div>')
    h.append(pager(seq, i))
    h.append('</div></main>\n<footer>范文逐篇讲 · 原创范文，情节虚构</footer>\n'
             '<button type="button" class="toggle" id="toggle" aria-pressed="false" hidden>藏起旁批</button>\n'
             + TOGGLE_JS + "\n</body>\n</html>\n")
    return "\n".join(h)


def build_classic(t, it, seq, i):
    desc = f"{it['author']}《{it['title']}》片段，对照{t['name']}的结构条逐段讲，{it['hook']}。"
    h = [head(f"《{it['title']}》片段精读 · {t['name']}", desc, CSS_PIECE), topbar(), '<main><div class="narrow">', crumb(t)]
    h.append(f'<div class="head">{tag(it)} <span class="kicker">{e(it["author"])} · {e(it["when"])}</span>'
             f'<h1>《{e(it["title"])}》</h1><p class="hook">{e(it["hook"])}</p></div>')
    h.append(flowbar(t))
    for part in it["parts"]:
        h.append(f'<p class="plabel">{e(part["label"])}</p><blockquote class="orig">'
                 + "".join(f"<p>{e(p)}</p>" for p in part["paras"]) + "</blockquote>")
    h.append(f'<p class="src">{e(it["source"])}</p>')
    h.append('<h2 class="h">对着结构条读</h2><dl class="map">')
    for k, v in it["notes"]:
        cls = ' class="k"' if k in ("那一刻", "那个细节", "起点", "慢镜头") else ""
        h.append(f"<dt{cls}>{e(k)}</dt><dd>{e(v)}</dd>")
    h.append("</dl>")
    h.append(f'<div class="method"><span class="seal" aria-hidden="true">学</span><div><b>能学走的一招</b><p>{e(it["steal"])}</p></div></div>')
    h.append(f'<div class="note"><b>注意</b>{e(it["warn"])}</div>')
    h.append(pager(seq, i))
    h.append("</div></main>\n<footer>范文逐篇讲 · 名家原文已进入公有领域</footer>\n</body>\n</html>\n")
    return "\n".join(h)


def main():
    data = json.load(open(DATA, encoding="utf-8"))
    errs = check(data)
    if errs:
        for x in errs:
            print("✗", x)
        return 1
    seq = [(t, it) for t in data["types"] for it in t["items"]]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(build_index(data))
    for i, (t, it) in enumerate(seq):
        d = os.path.join(OUT, it["slug"])
        os.makedirs(d, exist_ok=True)
        page = build_essay(t, it, seq, i) if it["kind"] == "essay" else build_classic(t, it, seq, i)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(page)
    slugs = {it["slug"] for _, it in seq}
    stale = [x for x in os.listdir(OUT) if os.path.isdir(os.path.join(OUT, x)) and x not in slugs]
    for x in stale:
        print(f"! zuowen/fanwen/{x}/ 不在 data/fanwen.json 里。删页面要先问站长，确认后再手动删")
    print(f"写入目录页和 {len(seq)} 篇（原创 {sum(1 for _, it in seq if it['kind'] == 'essay')}，名家 {sum(1 for _, it in seq if it['kind'] == 'classic')}）")
    for t, it in seq:
        if it["kind"] == "essay":
            print(f"  {t['seal']} {it['slug']:<16} {it.get('year', '练手'):<4} {chars(it['paras'])} 字")
    return 0


if __name__ == "__main__":
    sys.exit(main())
