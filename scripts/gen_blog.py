#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 data/posts.json 重新生成博客的各处派生列表，并检查有没有漏更新的地方。

新增一篇文章的流程：
  1. 写 blog/<slug>.html 正文
  2. 在 data/posts.json 的 posts 里加一条（同日期的按你想要的先后放）
  3. 想让它进某个服务页的推荐位，就往 pages.<页面>.picks 里加一条
  4. 跑 python3 scripts/gen_blog.py
  5. 按提示把 llms-full.txt 的全文摘要补上（长文，脚本只提醒不代写）

脚本负责重写这几处「派生内容」，不要再手改：
  - blog/index.html  篇数、分类筛选条、分区文章列表（posts:start/end 之间）
  - blog/index.html  head 里的 Blog JSON-LD
  - blog/<slug>.html 系列文章正文末尾的系列导航（series:start/end 之间）
  - index/tutoring/thesis/website/research.html 的「实操笔记」板块（notes:start/end 之间）
  - llms.txt         「## 实操笔记（博客）」整节
  - sitemap.xml      调 gen_sitemap.py 重新生成

之所以要有这个脚本：一篇文章要出现在 7 个地方，手工同步反复漏。漏过整整一批
（三篇择校文只进了列表页和 sitemap）、漏过一整个分支（文章合进了不部署的默认分支），
也漏过计数（首页同一板块一处写「全部 35 篇」、另一处写「共 27 篇」——校验只认
`?cat=` 形式的计数，裸 /blog/ 的没人管，于是 27 挂了很久没人发现）。
凡是能从注册表算出来的，一律不许手写。
"""
import io
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://fangtuo.top"

REG = os.path.join(ROOT, "data/posts.json")
INDEX = os.path.join(ROOT, "blog/index.html")
LLMS = os.path.join(ROOT, "llms.txt")
LLMS_FULL = os.path.join(ROOT, "llms-full.txt")

SERIF = "'Noto Serif SC','Songti SC','SimSun',serif"

START = "  <!-- posts:start 由 scripts/gen_blog.py 生成，勿手改 -->"
END = "  <!-- posts:end -->"
SER_START = "<!-- series:start 由 scripts/gen_blog.py 生成，勿手改 -->"
SER_END = "<!-- series:end -->"
NOTE_START = "  <!-- notes:start 由 scripts/gen_blog.py 生成，勿手改 -->"
NOTE_END = "  <!-- notes:end -->"

# 首屏「最近更新」放几条。6 条配合下面的「每类最多两条」，四个板块通常都能露一条，
# 顺带把「这站不只写一个方向」说清楚，又不至于长到和分区重复
RECENT_N = 6


def read(p):
    return io.open(p, encoding="utf-8").read()


def write(p, s):
    io.open(p, "w", encoding="utf-8").write(s)


def load():
    reg = json.loads(read(REG))
    return reg["categories"], reg["posts"], reg.get("groups", []), reg.get("pages", {})


def mmdd(p):
    """列表右侧的日期。从 date 派生——手写 mmdd 就是又一个会对不上的地方。"""
    return p["date"][5:]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------- 列表页

def group_card(g, members, cats, color):
    """系列卡：一张卡代表一整组文章，把原本被压平的父子关系显式画出来。

    组里第一篇是入口（lead），其余按 groupSection 分小节列出。
    列表项少了，层级却看得见——10 张等重卡片摊在时间流里是读不出结构的。
    """
    has_overview = g.get("leadKind") == "overview"
    lead = next((m for m in members if m["slug"] == g["lead"]), members[0])
    rest = [m for m in members if m is not lead] if has_overview else list(members)
    c = color[g["cat"]]

    out = ['    <div class="post-card series-card" data-cat="%s" style="border-left-color:%s;">'
           % (g["cat"], c)]
    out.append('      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:7px;">')
    out.append('        <span style="font-family:monospace;font-size:10.5px;color:%s;letter-spacing:1px;">系列</span>' % c)
    out.append('        <span style="font-family:monospace;font-size:11px;color:#B0A99B;">%d 篇</span>' % len(members))
    out.append("      </div>")
    open_t = ('<a href="/blog/%s" style="display:block;">' % lead["slug"]) if has_overview else "<div>"
    out.append("      " + open_t)
    out.append('        <div style="font-family:%s;font-size:17px;font-weight:700;line-height:1.5;'
               'margin-bottom:4px;">%s</div>' % (SERIF, esc(g["name"])))
    out.append('        <div style="font-size:13px;color:#8B8578;">%s</div>' % esc(g["blurb"]))
    out.append("      " + ("</a>" if has_overview else "</div>"))

    sections = g.get("sectionOrder") or []
    buckets = [(s, [m for m in rest if m.get("groupSection") == s]) for s in sections]
    loose = [m for m in rest if not m.get("groupSection")]
    if loose:
        buckets.insert(0, (None, loose))

    for label, items in buckets:
        if not items:
            continue
        out.append('      <div style="border-top:1px solid #F0EDE4;margin-top:10px;padding-top:8px;">')
        if label:
            out.append('        <div style="font-family:monospace;font-size:10px;color:#A9A296;'
                       'letter-spacing:1px;margin-bottom:2px;">%s</div>' % esc(label))
        for m in items:
            out.append('        <a href="/blog/%s" style="display:flex;gap:8px;align-items:baseline;padding:5px 0;">'
                       '<span style="color:%s;flex-shrink:0;font-size:11px;">◦</span>'
                       '<span style="flex:1;font-size:13.5px;color:#4A473F;">%s</span>'
                       '<span style="flex-shrink:0;font-family:monospace;font-size:10.5px;color:#C4BFB3;">%s</span></a>'
                       % (m["slug"], c, esc(m.get("navTitle") or m["title"]), mmdd(m)))
        out.append("      </div>")
    out.append("    </div>")
    return "\n".join(out)


def post_card(p, color):
    """散篇卡。标签只写主题（择校 / 图），不写分类名——分区标题已经说了是哪类。"""
    c = color[p["cat"]]
    out = ['    <a href="/blog/%s" class="post-card" data-cat="%s" style="border-left-color:%s;">'
           % (p["slug"], p["cat"], c)]
    # 大多数文章没有主题标签，这一行就只剩日期：靠 flex-end 顶到右边，
    # 不留空 span 占位
    just = "space-between" if p.get("tag") else "flex-end"
    out.append('      <div style="display:flex;justify-content:%s;align-items:baseline;margin-bottom:6px;">' % just)
    if p.get("tag"):
        out.append('        <span style="font-family:monospace;font-size:10.5px;color:%s;letter-spacing:1px;">%s</span>'
                   % (c, esc(p["tag"])))
    out.append('        <span style="font-family:monospace;font-size:11px;color:#B0A99B;">%s</span>' % mmdd(p))
    out.append("      </div>")
    out.append('      <div style="font-family:%s;font-size:17px;font-weight:700;line-height:1.5;'
               'margin-bottom:4px;">%s</div>' % (SERIF, esc(p["title"])))
    out.append('      <div style="font-size:13px;color:#8B8578;">%s</div>' % esc(p["excerpt"]))
    out.append("    </a>")
    return "\n".join(out)


def recent_strip(posts, groups, color):
    """最近更新：跨分类的几条最新，给回访读者看「有什么新的」。

    分区排版把时间顺序打散了（这是对的：四个板块面向四拨不重叠的读者，
    没人想滑过 75% 与自己无关的内容），但「最新」这个信号不该一起丢掉，
    所以单独拎一条出来。它跨分类，所以筛选到单个分类时整条隐藏。

    两条去重规则，否则这条会变成下面分区的复读机：整组文章只占一行
    （不然一个系列刚发完就能把五行全吃掉），每个分类最多两行。
    """
    gmap = {g["id"]: g for g in groups}
    rows, per_cat, seen_g = [], {}, set()
    for p in sorted(posts, key=lambda p: p["date"], reverse=True):
        if len(rows) >= RECENT_N:
            break
        if per_cat.get(p["cat"], 0) >= 2:
            continue
        gid = p.get("group")
        if gid:
            if gid in seen_g:
                continue
            seen_g.add(gid)
            g = gmap[gid]
            rows.append((g["lead"], g["cat"], g["name"], mmdd(p)))
        else:
            rows.append((p["slug"], p["cat"], p.get("navTitle") or p["title"], mmdd(p)))
        per_cat[p["cat"]] = per_cat.get(p["cat"], 0) + 1

    out = ['    <div id="recent">', '      <div class="recent-h">最近更新</div>']
    for slug, cat, title, d in rows:
        out.append('      <a href="/blog/%s" class="recent-row">'
                   '<span class="dot" style="background:%s;"></span>'
                   '<span class="t">%s</span>'
                   '<span class="d">%s</span></a>' % (slug, color[cat], esc(title), d))
    out.append("    </div>")
    return "\n".join(out)


def build_block(cats, posts, groups):
    """篇数 + 筛选条 + 分区列表，整段生成。

    列表按分类分区，而不是全站一条时间流。四个板块的读者互不重叠
    （家长 / 写论文的学生 / 小生意主 / 做小红书的），混排等于让每个人
    滑过大部分与自己无关的内容；同主题的文章也会被日期打散
    （论文 7 篇曾散落在 6 个位置）。分区内先系列卡后散篇，各自按日期倒序。
    """
    color = {c["slug"]: c["color"] for c in cats}
    counts = {}
    for p in posts:
        counts[p["cat"]] = counts.get(p["cat"], 0) + 1

    out = [START]
    out.append('  <div style="padding:30px 22px 4px;">')
    out.append('    <h1 style="margin:0 0 6px;font-family:%s;font-size:28px;font-weight:900;'
               'letter-spacing:2px;">实操笔记</h1>' % SERIF)
    out.append('    <p style="margin:0 0 14px;font-size:14px;color:#8B8578;">边做事，边把有用的方法写下来。'
               '四个板块共 <span id="post-count">%d</span> 篇，标 <span style="font-family:monospace;'
               'font-size:12px;color:#6E6A62;border:1px solid #DDD8CC;border-radius:4px;padding:0 4px;">图</span>'
               " 的配了图解。</p>" % len(posts))
    out.append("  </div>")
    out.append("")
    out.append('  <div class="chips" id="chips">')
    out.append('    <button class="chip on" data-cat="all">全部 %d</button>' % len(posts))
    for c in cats:
        n = counts.get(c["slug"], 0)
        if not n:
            continue
        out.append('    <button class="chip" data-cat="%s" style="color:%s;">%s %d</button>'
                   % (c["slug"], c["color"], c["name"], n))
    out.append("  </div>")
    out.append("")
    out.append('  <div style="padding:6px 22px 8px;" id="post-list">')
    out.append("")
    out.append(recent_strip(posts, groups, color))

    gmap = {g["id"]: g for g in groups}
    members = {}
    for p in posts:
        if p.get("group"):
            members.setdefault(p["group"], []).append(p)

    for c in cats:
        mine = [p for p in posts if p["cat"] == c["slug"]]
        if not mine:
            continue
        out.append("")
        out.append('    <section class="cat-sec" data-cat="%s" data-n="%d">' % (c["slug"], len(mine)))
        out.append('      <div class="sec-h"><span class="bar" style="background:%s;"></span>'
                   '<span class="name">%s</span><span class="n">%d 篇</span>'
                   '<span class="rule"></span></div>' % (c["color"], c["name"], len(mine)))
        out.append('      <div class="sec-blurb">%s</div>' % esc(c["blurb"]))
        # 系列卡排在散篇前面：它们是整组文章的入口，比任何单篇都更该先被看到。
        # 组内按最新一篇的日期排，组与组之间也就还是新的在前。
        gids, seen = [], set()
        for p in mine:
            gid = p.get("group")
            if gid and gid not in seen:
                seen.add(gid)
                gids.append(gid)
        gids.sort(key=lambda g: max(m["date"] for m in members[g]), reverse=True)
        for gid in gids:
            out.append("")
            out.append(group_card(gmap[gid], members[gid], cats, color))
        for p in mine:
            if p.get("group"):
                continue
            out.append("")
            out.append(post_card(p, color))
        out.append("    </section>")

    out.append("  </div>")
    out.append(END)
    return "\n".join(out)


def build_jsonld(posts):
    ld = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": "实操笔记 — 方拓工作室",
        "url": BASE + "/blog/",
        "inLanguage": "zh-CN",
        "author": {"@type": "Person", "name": "方拓", "url": BASE + "/"},
        "blogPost": [
            {"@type": "BlogPosting", "headline": p["title"],
             "url": "%s/blog/%s" % (BASE, p["slug"]), "datePublished": p["date"]}
            for p in sorted(posts, key=lambda p: p["date"], reverse=True)
        ],
    }
    return '<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False, separators=(",", ":"))


def build_llms(posts):
    lines = ["## 实操笔记（博客）", ""]
    lines.append("- [实操笔记（博客列表）](%s/blog/)" % BASE)
    return "\n".join(lines + [
        "- [%s](%s/blog/%s)：%s" % (p["title"], BASE, p["slug"], p.get("summary", ""))
        for p in sorted(posts, key=lambda p: p["date"], reverse=True)
    ]) + "\n"


# ------------------------------------------------- 服务页的「实操笔记」板块

def note_row(p, pick, cat, compact):
    """服务页推荐位的一行。标签写主题（择校/开题/预算），不写分类名——
    「调研实操笔记」板块里每行都标「数据」，那个标签等于没标。"""
    title = pick.get("title") or p["title"]
    # 首页的「也写别的」是次要位，字号小一档、不加粗、字色退一层
    size, pad = ("13.5px", "10px") if compact else ("14px", "12px")
    weight = "color:#4A473F;" if compact else "font-weight:600;"
    tag = ""
    if pick.get("tag"):
        tag = ('<span style="flex-shrink:0;font-size:10.5px;color:%s;background:%s;border-radius:4px;'
               'padding:1px 6px;">%s</span>' % (cat["color"], cat["chipBg"], esc(pick["tag"])))
    else:
        tag = ('<span style="flex-shrink:0;font-size:10.5px;color:%s;background:%s;border-radius:4px;'
               'padding:1px 6px;">%s</span>' % (cat["color"], cat["chipBg"], cat["name"]))
    return ('    <a href="/blog/%s" style="display:flex;align-items:center;gap:8px;padding:%s 0;'
            'border-bottom:1px solid #ECE8DF;font-size:%s;">\n'
            "      %s\n"
            '      <span style="flex:1;color:#4A473F;%s">%s</span>\n'
            '      <span style="color:#B0A99B;font-size:13px;flex-shrink:0;">→</span>\n'
            "    </a>" % (p["slug"], pad, size, tag, weight, esc(title)))


def build_notes(page, cfg, cats, posts):
    """一个服务页的整块「实操笔记」。五个页面同一套行形态，计数一律算出来。"""
    by = {p["slug"]: p for p in posts}
    cmap = {c["slug"]: c for c in cats}
    total = len(posts)

    if cfg.get("cat"):
        c = cmap[cfg["cat"]]
        n = sum(1 for p in posts if p["cat"] == cfg["cat"])
        more_href, more_txt = "/blog/?cat=%s" % c["slug"], "全部 %d 篇 →" % n
        pad = "32px 22px 8px"
    else:
        more_href, more_txt = "/blog/", "全部 %d 篇 →" % total
        pad = "26px 22px 4px"

    out = [NOTE_START, '  <div style="padding:%s;">' % pad]
    out.append('    <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:2px;">')
    out.append('      <h2 style="font-family:%s;font-size:20px;font-weight:900;margin:0;">%s</h2>'
               % (SERIF, esc(cfg["heading"])))
    out.append('      <a href="%s" style="font-size:13px;color:#8B8578;">%s</a>' % (more_href, more_txt))
    out.append("    </div>")
    out.append('    <div style="font-size:12.5px;color:#8B8578;margin-bottom:6px;">%s</div>' % esc(cfg["lead"]))

    rows = []
    for pick in cfg["picks"]:
        p = by[pick["slug"]]
        rows.append(note_row(p, pick, cmap[p["cat"]], compact=False))
    if cfg.get("more"):
        # 首页：主位是论文，其余三类各带一条，让「也写别的」看得见但不抢主线
        rows[-1] = rows[-1].replace("border-bottom:1px solid #ECE8DF;", "")
        out += rows
        out.append('    <div style="margin:16px 0 0;padding-top:14px;border-top:1px dashed #E6E2D8;'
                   'font-size:12.5px;color:#8B8578;">%s · <a href="/blog/" style="color:#6E6A62;'
                   'font-weight:600;">共 %d 篇 →</a></div>' % (esc(cfg["moreLead"]), total))
        rows = [note_row(by[m["slug"]], m, cmap[by[m["slug"]]["cat"]], compact=True) for m in cfg["more"]]
    rows[-1] = rows[-1].replace("border-bottom:1px solid #ECE8DF;", "")
    out += rows
    out.append("  </div>")
    out.append(NOTE_END)
    return "\n".join(out)


def write_notes(cats, posts, pages):
    touched = []
    for page, cfg in pages.items():
        f = os.path.join(ROOT, page)
        if not os.path.exists(f):
            continue
        s = read(f)
        if NOTE_START not in s:
            sys.exit("%s 里找不到 notes:start 标记" % page)
        write(f, splice(s, NOTE_START, NOTE_END, build_notes(page, cfg, cats, posts)))
        touched.append(page)
    return touched


# ---------------------------------------------------------------- 系列导航

def splice(text, start, end, new):
    i, j = text.index(start), text.index(end) + len(end)
    return text[:i] + new + text[j:]


def series_nav(members, current, color):
    """正文末尾的系列导航：整个系列列出来，当前篇标出，其余可点。"""
    out = [SER_START,
           '<div style="background:#FFFFFF;border:1px solid #ECE8DF;border-radius:12px;padding:16px 18px;margin:26px 0 4px;">',
           '<div style="font-family:monospace;font-size:11px;color:%s;letter-spacing:2px;margin-bottom:10px;">%s · 共 %d 篇</div>'
           % (color, current["series"], len(members))]
    for k, p in enumerate(members):
        top = "border-top:1px solid #F0EDE4;" if k else ""
        cur = p is current
        num = ('<span style="flex-shrink:0;width:19px;height:19px;line-height:19px;text-align:center;'
               'border-radius:50%%;background:%s;color:%s;font-family:monospace;font-size:11px;">%d</span>'
               % (color if cur else "#F5EDE2", "#FAF9F6" if cur else color, p["seriesIndex"]))
        title = p.get("navTitle") or p["title"]
        if cur:
            out.append('<div style="display:flex;gap:10px;align-items:baseline;padding:8px 0;%s">%s'
                       '<span style="flex:1;font-size:14px;font-weight:700;color:#26251F;">%s</span>'
                       '<span style="flex-shrink:0;font-size:11.5px;color:#A9A296;">当前</span></div>' % (top, num, title))
        else:
            out.append('<a href="/blog/%s" style="display:flex;gap:10px;align-items:baseline;padding:8px 0;%s">%s'
                       '<span style="flex:1;font-size:14px;color:#4A473F;">%s</span>'
                       '<span style="flex-shrink:0;color:#B0A99B;font-size:13px;">→</span></a>'
                       % (p["slug"], top, num, title))
    out += ["</div>", SER_END]
    return "\n".join(out)


def write_series(cats, posts):
    color = {c["slug"]: c["color"] for c in cats}
    groups = {}
    for p in posts:
        if p.get("series"):
            groups.setdefault(p["series"], []).append(p)
    touched = []
    for members in groups.values():
        members.sort(key=lambda p: p["seriesIndex"])
        for p in members:
            f = os.path.join(ROOT, "blog/%s.html" % p["slug"])
            if not os.path.exists(f):
                continue
            s = read(f)
            nav = series_nav(members, p, color[p["cat"]])
            if SER_START not in s:
                continue
            write(f, splice(s, SER_START, SER_END, nav))
            touched.append(p["slug"])
    return touched


# ------------------------------------------------------------------ 校验

def check(cats, posts, groups, pages):
    warn = []
    full = read(LLMS_FULL)
    known = {p["slug"] for p in posts}
    for p in posts:
        f = os.path.join(ROOT, "blog/%s.html" % p["slug"])
        if not os.path.exists(f):
            warn.append("缺正文文件 blog/%s.html" % p["slug"])
        else:
            s = read(f)
            h1 = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S)
            if h1 and h1.group(1).strip() != p["title"]:
                warn.append("blog/%s.html 的 h1 与注册表标题不一致：\n      h1    = %s\n      注册表 = %s"
                            % (p["slug"], h1.group(1).strip(), p["title"]))
            hl = re.search(r'"headline":"(.*?)"', s)
            if hl and hl.group(1) != p["title"]:
                warn.append("blog/%s.html 的 JSON-LD headline 与注册表标题不一致：\n      headline = %s\n      注册表    = %s"
                            % (p["slug"], hl.group(1), p["title"]))
        if not p.get("summary"):
            warn.append("llms.txt 缺《%s》的一句话摘要（注册表 summary 字段）" % p["title"])
        if "/blog/%s" % p["slug"] not in full:
            warn.append("llms-full.txt 缺《%s》的全文摘要（需手写）" % p["title"])
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", p.get("date", "")):
            warn.append("《%s》的 date 不是 YYYY-MM-DD：%r" % (p["title"], p.get("date")))

    # 组：lead 必须是组内成员，成员分类要一致（分区排版按分类走，混了就会串区）
    for g in groups:
        mem = [p for p in posts if p.get("group") == g["id"]]
        if not mem:
            warn.append("组「%s」没有任何成员" % g["id"])
            continue
        if g["lead"] not in {m["slug"] for m in mem}:
            warn.append("组「%s」的 lead=%s 不在组内" % (g["id"], g["lead"]))
        odd = {m["cat"] for m in mem} - {g["cat"]}
        if odd:
            warn.append("组「%s」的成员分类不统一：%s" % (g["id"], "、".join(sorted(odd))))
        for m in mem:
            sec = m.get("groupSection")
            if sec and sec not in (g.get("sectionOrder") or []):
                warn.append("组「%s」的 %s 用了未声明的小节「%s」" % (g["id"], m["slug"], sec))

    # 服务页推荐位：slug 得存在，分类页只推本分类的文章
    cmap = {c["slug"]: c for c in cats}
    for page, cfg in pages.items():
        if cfg.get("cat") and cfg["cat"] not in cmap:
            warn.append("%s 的 cat=%s 不是有效分类" % (page, cfg["cat"]))
        for pick in cfg["picks"] + cfg.get("more", []):
            p = next((x for x in posts if x["slug"] == pick["slug"]), None)
            if not p:
                warn.append("%s 的推荐位引用了不存在的文章 /blog/%s" % (page, pick["slug"]))
            elif cfg.get("cat") and p["cat"] != cfg["cat"] and pick in cfg["picks"]:
                warn.append("%s（%s 板块）推荐了 %s 分类的 /blog/%s"
                            % (page, cfg["cat"], p["cat"], pick["slug"]))

    # 全站正文里手写的博客链接与计数——生成块之外还有 FAQ、CTA 之类的散链
    bycat = {}
    for p in posts:
        bycat[p["cat"]] = bycat.get(p["cat"], 0) + 1
    for page in ("index.html", "tutoring.html", "thesis.html", "website.html", "research.html", "404.html"):
        f = os.path.join(ROOT, page)
        if not os.path.exists(f):
            continue
        s = read(f)
        for slug in sorted(set(re.findall(r'href="/blog/([a-z0-9-]+)"', s))):
            if slug not in known:
                warn.append("%s 引用了不存在的文章 /blog/%s" % (page, slug))
        for cat, n in re.findall(r'href="/blog/\?cat=([a-z]+)"[^>]*>\D*(\d+) 篇', s):
            if cat not in cmap:
                warn.append("%s 的分类深链 ?cat=%s 不是有效分类" % (page, cat))
            elif int(n) != bycat.get(cat, 0):
                warn.append("%s 写着「%s 篇」（?cat=%s），实际 %d 篇" % (page, n, cat, bycat.get(cat, 0)))
        # 裸 /blog/ 后面的计数也要对——「共 27 篇」就是从这里漏掉的
        for n in re.findall(r'href="/blog/"[^>]*>\D*(\d+) 篇', s):
            if int(n) != len(posts):
                warn.append("%s 写着「%s 篇」（链到 /blog/），实际 %d 篇" % (page, n, len(posts)))

    ser = {}
    for p in posts:
        if p.get("series"):
            ser.setdefault(p["series"], []).append(p["seriesIndex"])
    for name, ix in ser.items():
        if sorted(ix) != list(range(1, len(ix) + 1)):
            warn.append("系列「%s」序号不连续：%s" % (name, sorted(ix)))
    return warn


def main():
    cats, posts, groups, pages = load()

    idx = read(INDEX)
    if START not in idx:
        sys.exit("blog/index.html 里找不到 posts:start 标记")
    idx = splice(idx, START, END, build_block(cats, posts, groups))
    old = re.search(r'<script type="application/ld\+json">\{"@context"[^<]*?"@type":"Blog".*?</script>', idx, re.S)
    if not old:
        sys.exit("blog/index.html 里找不到 Blog JSON-LD")
    idx = idx[: old.start()] + build_jsonld(posts) + idx[old.end():]
    write(INDEX, idx)

    llms = read(LLMS)
    m = re.search(r"## 实操笔记（博客）.*?(?=\n## |\Z)", llms, re.S)
    if not m:
        sys.exit("llms.txt 里找不到「## 实操笔记（博客）」小节")
    write(LLMS, llms[: m.start()] + build_llms(posts) + llms[m.end():])

    notes = write_notes(cats, posts, pages)
    touched = write_series(cats, posts)

    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts/gen_sitemap.py")],
                       cwd=ROOT, capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode:
        sys.stderr.write(r.stderr)

    print("已重写 blog/index.html（%d 篇，%d 个分区）、llms.txt" % (len(posts), len(cats)))
    if notes:
        print("已刷新笔记板块：%s" % "、".join(notes))
    if touched:
        print("已刷新系列导航：%s" % "、".join(touched))

    warn = check(cats, posts, groups, pages)
    if warn:
        print("\n还有下面几处要处理：")
        for w in warn:
            print("  ! " + w)
        return 1
    print("各处内容齐了，没有遗漏。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
