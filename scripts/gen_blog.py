#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 data/posts.json 重新生成博客的各处派生列表，并检查有没有漏更新的地方。

新增一篇文章的流程：
  1. 写 blog/<slug>.html 正文
  2. 在 data/posts.json 的 posts 里加一条（放在你想让它出现的位置，顺序即列表顺序）
  3. 跑 python3 scripts/gen_blog.py
  4. 按提示把 llms-full.txt 的全文摘要补上（长文，脚本只提醒不代写）

脚本负责重写这几处「派生内容」，不要再手改：
  - blog/index.html  篇数、分类筛选条、文章卡片列表（posts:start/end 之间）
  - blog/index.html  head 里的 Blog JSON-LD
  - blog/<slug>.html 系列文章正文末尾的系列导航（series:start/end 之间）
  - llms.txt         「## 实操笔记（博客）」整节
  - index.html       首页的「站上还有什么」（篇数变了要刷新，转调 gen_practice.py）
  - sitemap.xml      调 gen_sitemap.py 重新生成

之所以要有这个脚本：一篇文章要出现在 6 个地方，手工同步漏过一次
（三篇择校文只进了列表页和 sitemap，llms.txt / llms-full.txt / 辅导页 全漏了；
更早还漏过一整个分支——文章合进了不部署的默认分支，线上一直没有）。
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

START = "  <!-- posts:start 由 scripts/gen_blog.py 生成，勿手改 -->"
END = "  <!-- posts:end -->"
SER_START = "<!-- series:start 由 scripts/gen_blog.py 生成，勿手改 -->"
SER_END = "<!-- series:end -->"


def read(p):
    return io.open(p, encoding="utf-8").read()


def write(p, s):
    io.open(p, "w", encoding="utf-8").write(s)


def load():
    reg = json.loads(read(REG))
    return reg["categories"], reg["posts"], reg.get("groups", [])


def group_card(g, members, cats, color):
    """系列卡：一张卡代表一整组文章，把原本被压平的父子关系显式画出来。

    组里第一篇是入口（lead），其余按 groupSection 分小节列出。
    列表项少了，层级却看得见——10 张等重卡片摊在时间流里是读不出结构的。
    """
    name = next(c["name"] for c in cats if c["slug"] == g["cat"])
    # lead 是真·总览篇时，标题点进总览、它不再重复出现在子篇里；
    # 否则（如择校三部曲，第一篇只是第一篇）标题不做链接，成员全部列出
    has_overview = g.get("leadKind") == "overview"
    lead = next((m for m in members if m["slug"] == g["lead"]), members[0])
    rest = [m for m in members if m is not lead] if has_overview else list(members)
    c = color[g["cat"]]

    out = ['    <div class="post-card series-card" data-cat="%s" data-n="%d" style="border-left-color:%s;">'
           % (g["cat"], len(members), c)]
    out.append('      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:7px;">')
    out.append('        <span style="font-family:monospace;font-size:10.5px;color:%s;letter-spacing:1px;">%s · 系列</span>'
               % (c, name))
    out.append('        <span style="font-family:monospace;font-size:11px;color:var(--color-muted-5);">%d 篇</span>' % len(members))
    out.append("      </div>")
    open_t = ('<a href="/blog/%s" style="display:block;">' % lead["slug"]) if has_overview else "<div>"
    out.append("      " + open_t)
    out.append("        <div style=\"font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:17px;"
               'font-weight:700;line-height:1.5;margin-bottom:4px;">%s</div>' % g["name"])
    out.append('        <div style="font-size:13px;color:var(--color-muted-2);">%s</div>' % g["blurb"])
    out.append("      " + ("</a>" if has_overview else "</div>"))

    sections = g.get("sectionOrder") or []
    buckets = [(s, [m for m in rest if m.get("groupSection") == s]) for s in sections]
    loose = [m for m in rest if not m.get("groupSection")]
    if loose:
        buckets.insert(0, (None, loose))

    for label, items in buckets:
        if not items:
            continue
        out.append('      <div style="border-top:1px solid var(--color-paper-3);margin-top:10px;padding-top:8px;">')
        if label:
            out.append('        <div style="font-family:monospace;font-size:10px;color:var(--color-muted-3);'
                       'letter-spacing:1px;margin-bottom:2px;">%s</div>' % label)
        for m in items:
            out.append('        <a href="/blog/%s" style="display:flex;gap:8px;align-items:baseline;padding:5px 0;">'
                       '<span style="color:%s;flex-shrink:0;font-size:11px;">◦</span>'
                       '<span style="flex:1;font-size:13.5px;color:var(--color-ink-3);">%s</span>'
                       '<span style="flex-shrink:0;font-family:monospace;font-size:10.5px;color:var(--color-border-7);">%s</span></a>'
                       % (m["slug"], c, m.get("navTitle") or m["title"], m["mmdd"]))
        out.append("      </div>")
    out.append("    </div>")
    return "\n".join(out)


def label_of(p, cats):
    """卡片左上角：中考 / 中考 · 图 / 中考 · 择校"""
    name = next(c["name"] for c in cats if c["slug"] == p["cat"])
    return "%s · %s" % (name, p["tag"]) if p.get("tag") else name


def build_block(cats, posts, groups):
    """篇数 + 筛选条 + 卡片列表，整段生成。"""
    color = {c["slug"]: c["color"] for c in cats}
    counts = {}
    for p in posts:
        counts[p["cat"]] = counts.get(p["cat"], 0) + 1

    out = [START]
    out.append('  <div style="padding:30px 22px 4px;">')
    out.append("    <h1 style=\"margin:0 0 6px;font-family:'Noto Serif SC','Songti SC','SimSun',serif;"
               'font-size:28px;font-weight:900;letter-spacing:2px;">实操笔记</h1>')
    # 计数句不提「四个板块」：篇数由筛选 JS 改写，点了分类之后
    # 「四个板块，7 篇」就成了一句错话，板块的事交给下面的筛选条自己说
    out.append('    <p style="margin:0 0 16px;font-size:14px;color:var(--color-muted-2);">边做事，边把有用的方法写下来。'
               '下面 <span id="post-count">%d</span> 篇，标 <span style="font-family:monospace;'
               'font-size:12px;color:var(--color-muted);border:1px solid var(--color-border-3);border-radius:4px;padding:0 4px;">图</span>'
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
    gmap = {g["id"]: g for g in groups}
    members = {}
    for p in posts:
        if p.get("group"):
            members.setdefault(p["group"], []).append(p)
    emitted = set()
    for p in posts:
        gid = p.get("group")
        if gid:
            if gid in emitted:
                continue
            emitted.add(gid)
            out.append("")
            out.append(group_card(gmap[gid], members[gid], cats, color))
            continue
        out.append("")
        out.append('    <a href="/blog/%s" class="post-card" data-cat="%s" style="border-left-color:%s;">'
                   % (p["slug"], p["cat"], color[p["cat"]]))
        out.append('      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px;">')
        out.append('        <span style="font-family:monospace;font-size:10.5px;color:%s;letter-spacing:1px;">%s</span>'
                   % (color[p["cat"]], label_of(p, cats)))
        out.append('        <span style="font-family:monospace;font-size:11px;color:var(--color-muted-5);">%s</span>' % p["mmdd"])
        out.append("      </div>")
        out.append("      <div style=\"font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:17px;"
                   'font-weight:700;line-height:1.5;margin-bottom:4px;">%s</div>' % p["title"])
        out.append('      <div style="font-size:13px;color:var(--color-muted-2);">%s</div>' % p["excerpt"])
        out.append("    </a>")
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
            for p in posts
        ],
    }
    return '<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False, separators=(",", ":"))


def build_llms(posts):
    lines = ["## 实操笔记（博客）", "", "- [实操笔记（博客列表）](%s/blog/)" % BASE]
    for p in posts:
        lines.append("- [%s](%s/blog/%s)：%s" % (p["title"], BASE, p["slug"], p.get("summary", "")))
    return "\n".join(lines) + "\n"


def splice(text, start, end, new):
    i, j = text.index(start), text.index(end) + len(end)
    return text[:i] + new + text[j:]


def series_nav(members, current, color):
    """正文末尾的系列导航：整个系列列出来，当前篇标出，其余可点。"""
    out = [SER_START,
           '<div style="background:var(--color-white);border:1px solid var(--color-rule);border-radius:12px;padding:16px 18px;margin:26px 0 4px;">',
           '<div style="font-family:monospace;font-size:11px;color:%s;letter-spacing:2px;margin-bottom:10px;">%s · 共 %d 篇</div>'
           % (color, current["series"], len(members))]
    for k, p in enumerate(members):
        top = "border-top:1px solid var(--color-paper-3);" if k else ""
        cur = p is current
        num = ('<span style="flex-shrink:0;width:19px;height:19px;line-height:19px;text-align:center;'
               'border-radius:50%%;background:%s;color:%s;font-family:monospace;font-size:11px;">%d</span>'
               % (color if cur else "var(--color-tutoring-tint)", "var(--color-paper)" if cur else color, p["seriesIndex"]))
        title = p.get("navTitle") or p["title"]
        if cur:
            out.append('<div style="display:flex;gap:10px;align-items:baseline;padding:8px 0;%s">%s'
                       '<span style="flex:1;font-size:14px;font-weight:700;color:var(--color-ink);">%s</span>'
                       '<span style="flex-shrink:0;font-size:11.5px;color:var(--color-muted-3);">当前</span></div>' % (top, num, title))
        else:
            out.append('<a href="/blog/%s" style="display:flex;gap:10px;align-items:baseline;padding:8px 0;%s">%s'
                       '<span style="flex:1;font-size:14px;color:var(--color-ink-3);">%s</span>'
                       '<span style="flex-shrink:0;color:var(--color-muted-5);font-size:13px;">→</span></a>'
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
            if SER_START in s:
                s = splice(s, SER_START, SER_END, nav)
            else:
                # 首次：替换掉已有的静态系列导航块
                m = re.search(r'<div style="background:var(--color-white);[^"]*">\n'
                              r'<div style="font-family:monospace;[^"]*">[^<]*· 共 \d+ 篇</div>.*?\n</div>\n',
                              s, re.S)
                if not m:
                    continue
                s = s[: m.start()] + nav + "\n" + s[m.end():]
            write(f, s)
            touched.append(p["slug"])
    return touched


def main():
    cats, posts, groups = load()

    idx = read(INDEX)
    if START not in idx:
        # 首次：把「标题段 + chips + post-list」整段换成带标记的生成块
        i = idx.index('  <div style="padding:30px 22px 4px;">')
        # 必须带换行前缀：卡片内部的 "      </div>" 也含 "  </div>" 子串
        j = idx.index("\n  </div>", idx.index('id="post-list"')) + len("\n  </div>")
        idx = idx[:i] + build_block(cats, posts, groups) + idx[j:]
    else:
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

    touched = write_series(cats, posts)

    # 首页那块「站上还有什么」写着各类文章的篇数，数字从 data/posts.json 算，
    # 但那块归 gen_practice.py 生成。改完文章只跑本脚本的话首页就会停在旧数字上，
    # 所以这里替站长把它一起跑了（gen_practice 不反过来调本脚本，不会绕回来）。
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts/gen_practice.py")],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        sys.stdout.write(r.stdout)
        sys.stderr.write(r.stderr)
        sys.exit("gen_practice.py 没跑通，首页的篇数没刷新")
    print("已顺带刷新首页的「站上还有什么」")

    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts/gen_sitemap.py")],
                       cwd=ROOT, capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode:
        sys.stderr.write(r.stderr)

    print("已重写 blog/index.html（%d 篇）、llms.txt" % len(posts))
    if touched:
        print("已刷新系列导航：%s" % "、".join(touched))

    # 检查漏更新
    warn = []
    full = read(LLMS_FULL)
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
        if p["date"][5:].replace("-", "-") != p["mmdd"]:
            warn.append("《%s》的 date(%s) 与 mmdd(%s) 对不上" % (p["title"], p["date"], p["mmdd"]))
    # 服务页的「实操笔记」板块是人工挑选的推荐位（脚本不改它），但引用要对得上：
    # slug 得存在、分类深链的 cat 得有效、「全部 N 篇」的 N 得是真实篇数
    known = {p["slug"] for p in posts}
    bycat = {}
    for p in posts:
        bycat[p["cat"]] = bycat.get(p["cat"], 0) + 1
    catslugs = {c["slug"] for c in cats}
    for page in ("index.html", "tutoring.html", "thesis.html", "website.html", "research.html"):
        f = os.path.join(ROOT, page)
        if not os.path.exists(f):
            continue
        s = read(f)
        for slug in set(re.findall(r'href="/blog/([a-z0-9-]+)"', s)):
            if slug not in known:
                warn.append("%s 引用了不存在的文章 /blog/%s" % (page, slug))
        for cat, n in re.findall(r'href="/blog/\?cat=([a-z]+)"[^>]*>全部 (\d+) 篇', s):
            if cat not in catslugs:
                warn.append("%s 的分类深链 ?cat=%s 不是有效分类" % (page, cat))
            elif int(n) != bycat.get(cat, 0):
                warn.append("%s 写着「全部 %s 篇」，但 %s 实际有 %d 篇"
                            % (page, n, cat, bycat.get(cat, 0)))

    ser = {}
    for p in posts:
        if p.get("series"):
            ser.setdefault(p["series"], []).append(p["seriesIndex"])
    for name, ix in ser.items():
        if sorted(ix) != list(range(1, len(ix) + 1)):
            warn.append("系列「%s」序号不连续：%s" % (name, sorted(ix)))

    # 英语博客的朗读标记（assets/tts.js）。这几个 data-tts 只写在正文 HTML 里，
    # 不由任何脚本生成，所以一旦有人把落后的分支合进来就会被整段覆盖掉，而且悄无
    # 声息——2026-08-15 就这么掉过一次：练习页（走 gen_practice.py 模板）好好的，
    # 5 篇博客的朗读全没了，线上过了几个小时才发现。这里盯一眼，掉了就报出来。
    for slug in sorted(p["slug"] for p in posts if p["slug"].startswith("english-")
                       and "practice" in p["slug"]):
        f = os.path.join(ROOT, "blog/%s.html" % slug)
        if not os.path.exists(f):
            continue
        html = open(f, encoding="utf-8").read()
        miss = [need for need in ('data-tts="passage"', 'data-tts="vocab"', "assets/tts.js")
                if need not in html]
        if miss:
            warn.append("blog/%s.html 掉了朗读标记 %s"
                        "（多半是把落后的分支合进来覆盖的，照 README「英语朗读」一节补回）"
                        % (slug, "、".join(miss)))

    if warn:
        print("\n还有下面几处要处理：")
        for w in warn:
            print("  ! " + w)
        return 1
    print("各处内容齐了，没有遗漏。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
