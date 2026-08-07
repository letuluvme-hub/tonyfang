#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 data/posts.json 重新生成博客的各处派生列表，并检查有没有漏更新的地方。

新增一篇文章的流程：
  1. 写 blog/<slug>.html 正文
  2. 在 data/posts.json 的 posts 里加一条
  3. 跑 python3 scripts/gen_blog.py
  4. 按提示把 llms-full.txt 的全文摘要补上（这块是长文，脚本只提醒不代写）

脚本负责重写这几处「派生内容」，不要再手改：
  - blog/index.html  分类筛选条 + 文章卡片列表（posts:start/end 之间）
  - blog/index.html  head 里的 Blog JSON-LD
  - llms.txt         「## 实操笔记（博客）」整节
  - sitemap.xml      调 gen_sitemap.py 重新生成

之所以要有这个脚本：一篇文章要出现在 6 个地方，手工同步漏过一次
（三篇择校文只进了列表页和 sitemap，llms.txt / llms-full.txt / 辅导页 全漏了）。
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

START = "    <!-- posts:start 由 scripts/gen_blog.py 生成，勿手改 -->"
END = "    <!-- posts:end -->"


def read(p):
    return io.open(p, encoding="utf-8").read()


def write(p, s):
    io.open(p, "w", encoding="utf-8").write(s)


def load():
    reg = json.loads(read(REG))
    posts = sorted(reg["posts"], key=lambda p: (p["date"], -p.get("seriesIndex", 0)), reverse=True)
    return reg["categories"], posts


def series_totals(posts):
    """系列篇数由注册表里的实际条目数算出，不用手写 total。"""
    t = {}
    for p in posts:
        if p.get("series"):
            t[p["series"]] = t.get(p["series"], 0) + 1
    return t


def label_of(p, totals):
    """卡片左上角的分类标签：中考 · 择校 1/3"""
    s = "%s · %s" % (p["catName"], p["topic"])
    if p.get("series"):
        s += " %d/%d" % (p["seriesIndex"], totals[p["series"]])
    return s


def build_cards(cats, posts):
    color = {c["slug"]: c["color"] for c in cats}
    totals = series_totals(posts)
    counts = {}
    for p in posts:
        counts[p["cat"]] = counts.get(p["cat"], 0) + 1

    chips = []
    row = [("all", "全部", len(posts))] + [
        (c["slug"], c["name"], counts.get(c["slug"], 0)) for c in cats
    ]
    for slug, name, n in row:
        on = slug == "all"
        chips.append(
            '      <button type="button" data-filter="%s" data-label="%s" aria-pressed="%s" '
            'style="font-family:inherit;font-size:12px;line-height:1.4;background:%s;color:%s;'
            "border:1px solid %s;border-radius:999px;padding:5px 11px;cursor:pointer;"
            '-webkit-appearance:none;appearance:none;">%s %d</button>'
            % (slug, name, "true" if on else "false",
               "#26251F" if on else "#F3F1EA",
               "#FAF9F6" if on else "#6E6A62",
               "#26251F" if on else "#E6E2D8", name, n)
        )

    out = [START]
    out.append('    <div id="blog-filter" style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:18px;">')
    out += chips
    out.append("    </div>")
    for p in posts:
        out.append(
            '    <a href="/blog/%s" data-cat="%s" style="display:block;background:#FFFFFF;'
            'border:1px solid #ECE8DF;border-radius:12px;padding:16px 18px;margin-bottom:12px;">' % (p["slug"], p["cat"]))
        out.append('      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px;">')
        out.append('        <span style="font-family:monospace;font-size:10.5px;color:%s;letter-spacing:1px;">%s</span>'
                   % (color[p["cat"]], label_of(p, totals)))
        out.append('        <span style="font-family:monospace;font-size:11px;color:#B0A99B;">%s</span>' % p["date"])
        out.append("      </div>")
        out.append('      <div style="font-family:\'Noto Serif SC\',\'Songti SC\',\'SimSun\',serif;font-size:17px;'
                   'font-weight:700;line-height:1.5;margin-bottom:4px;">%s</div>' % p["title"])
        out.append('      <div style="font-size:13px;color:#8B8578;">%s</div>' % p["excerpt"])
        out.append("    </a>")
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
        lines.append("- [%s](%s/blog/%s)：%s" % (p["title"], BASE, p["slug"], p["summary"]))
    return "\n".join(lines) + "\n"


def splice(text, start, end, new):
    i, j = text.index(start), text.index(end) + len(end)
    return text[:i] + new + text[j:]


SER_START = "<!-- series:start 由 scripts/gen_blog.py 生成，勿手改 -->"
SER_END = "<!-- series:end -->"


def build_series_nav(members, current, color):
    """正文末尾的系列导航：整个系列列出来，当前篇标出，其余可点。"""
    n = len(members)
    out = [SER_START,
           '<div style="background:#FFFFFF;border:1px solid #ECE8DF;border-radius:12px;padding:16px 18px;margin:26px 0 4px;">',
           '<div style="font-family:monospace;font-size:11px;color:%s;letter-spacing:2px;margin-bottom:10px;">%s · 共 %d 篇</div>'
           % (color, current["series"], n)]
    for k, p in enumerate(members):
        top = "border-top:1px solid #F0EDE4;" if k else ""
        num = ('<span style="flex-shrink:0;width:19px;height:19px;line-height:19px;text-align:center;'
               'border-radius:50%%;background:%s;color:%s;font-family:monospace;font-size:11px;">%d</span>'
               % (("%s" % color, "#FAF9F6", p["seriesIndex"]) if p is current else ("#F5EDE2", color, p["seriesIndex"])))
        title = p.get("navTitle") or p["title"]
        if p is current:
            out.append('<div style="display:flex;gap:10px;align-items:baseline;padding:8px 0;%s">%s'
                       '<span style="flex:1;font-size:14px;font-weight:700;color:#26251F;">%s</span>'
                       '<span style="flex-shrink:0;font-size:11.5px;color:#A9A296;">当前</span></div>'
                       % (top, num, title))
        else:
            out.append('<a href="/blog/%s" style="display:flex;gap:10px;align-items:baseline;padding:8px 0;%s">%s'
                       '<span style="flex:1;font-size:14px;color:#4A473F;">%s</span>'
                       '<span style="flex-shrink:0;color:#B0A99B;font-size:13px;">→</span></a>'
                       % (p["slug"], top, num, title))
    out += ["</div>", SER_END]
    return "\n".join(out)


def write_series(cats, posts):
    """把系列导航写进每篇系列文章；首次运行时替换掉原来手写的「相关阅读」一行。"""
    color = {c["slug"]: c["color"] for c in cats}
    groups = {}
    for p in posts:
        if p.get("series"):
            groups.setdefault(p["series"], []).append(p)
    touched = []
    for name, members in groups.items():
        members.sort(key=lambda p: p["seriesIndex"])
        for p in members:
            f = os.path.join(ROOT, "blog/%s.html" % p["slug"])
            if not os.path.exists(f):
                continue
            s = read(f)
            nav = build_series_nav(members, p, color[p["cat"]])
            if SER_START in s:
                s = splice(s, SER_START, SER_END, nav)
            else:
                m = re.search(r'<p style="[^"]*">相关阅读：.*?</p>\n', s, re.S)
                if not m:
                    continue
                s = s[: m.start()] + nav + "\n" + s[m.end():]
            write(f, s)
            touched.append(p["slug"])
    return touched


def main():
    cats, posts = load()

    # 1) blog/index.html：卡片列表 + JSON-LD
    idx = read(INDEX)
    if START.strip() not in idx:
        # 首次运行：把现存的筛选条 + 卡片整段替换成带标记的生成块
        i = idx.index('    <div id="blog-filter"')
        j = idx.rindex("    </a>\n") + len("    </a>\n")
        idx = idx[:i] + build_cards(cats, posts) + "\n" + idx[j:]
    else:
        idx = splice(idx, START, END, build_cards(cats, posts))
    old_ld = re.search(r'<script type="application/ld\+json">\{"@context"[^<]*?"@type":"Blog".*?</script>', idx, re.S)
    if not old_ld:
        sys.exit("blog/index.html 里找不到 Blog JSON-LD")
    idx = idx[: old_ld.start()] + build_jsonld(posts) + idx[old_ld.end():]
    write(INDEX, idx)

    # 2) llms.txt：整节替换
    llms = read(LLMS)
    m = re.search(r"## 实操笔记（博客）.*?(?=\n## |\Z)", llms, re.S)
    if not m:
        sys.exit("llms.txt 里找不到「## 实操笔记（博客）」小节")
    write(LLMS, llms[: m.start()] + build_llms(posts) + llms[m.end():])

    # 3) 系列文章正文末尾的系列导航
    touched = write_series(cats, posts)

    # 4) sitemap.xml
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts/gen_sitemap.py")],
                       cwd=ROOT, capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode:
        sys.stderr.write(r.stderr)

    print("已重写 blog/index.html（%d 篇）、llms.txt" % len(posts))
    if touched:
        print("已刷新系列导航：%s" % "、".join(touched))

    # 4) 检查漏更新
    warn = []
    full = read(LLMS_FULL)
    for p in posts:
        f = os.path.join(ROOT, "blog/%s.html" % p["slug"])
        if not os.path.exists(f):
            warn.append("缺正文文件 blog/%s.html" % p["slug"])
        else:
            s = read(f)
            # 正文里的 h1 和 BlogPosting.headline 应与注册表标题一致，
            # 否则同一篇文章会对外给出两个不同的标题
            h1 = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S)
            if h1 and h1.group(1).strip() != p["title"]:
                warn.append("blog/%s.html 的 h1 与注册表标题不一致：\n      h1  = %s\n      注册表 = %s"
                            % (p["slug"], h1.group(1).strip(), p["title"]))
            hl = re.search(r'"headline":"(.*?)"', s)
            if hl and hl.group(1) != p["title"]:
                warn.append("blog/%s.html 的 JSON-LD headline 与注册表标题不一致：\n      headline = %s\n      注册表   = %s"
                            % (p["slug"], hl.group(1), p["title"]))
        if "/blog/%s" % p["slug"] not in full:
            warn.append("llms-full.txt 缺《%s》的全文摘要（需手写）" % p["title"])
    # 系列完整性
    ser = {}
    for p in posts:
        if p.get("series"):
            ser.setdefault(p["series"], []).append(p["seriesIndex"])
    for name, ix in ser.items():
        if sorted(ix) != list(range(1, len(ix) + 1)):
            warn.append("系列「%s」序号不连续：%s" % (name, sorted(ix)))

    if warn:
        print("\n还有下面几处要处理：")
        for w in warn:
            print("  ! " + w)
        return 1
    print("各处内容齐了，没有遗漏。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
