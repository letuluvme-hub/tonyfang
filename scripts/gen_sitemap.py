#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 git 的最后提交时间重新生成 sitemap.xml。

手写的 lastmod 很容易忘记更新（改了正文却还写着上个月的日期），爬虫会据此判断
「没必要回访」。改完内容后跑一次：

    python3 scripts/gen_sitemap.py

博客文章不在这里列，从 data/posts.json 读——注册表是文章的唯一出处，
少一处手工同步就少一次漏更新。通常直接跑 scripts/gen_blog.py 即可，它会调本脚本。

URL 用无后缀 clean URL，与站点实际路由（.html 会 308 跳到无后缀）保持一致。
"""
import glob
import io
import json
import os
import subprocess
import sys

BASE = "https://fangtuo.top"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (源文件, 线上路径, changefreq, priority) —— 只列固定页面
PAGES = [
    ("index.html", "/", "weekly", "1.0"),
    ("tutoring.html", "/tutoring", "monthly", "0.9"),
    ("thesis.html", "/thesis", "monthly", "0.9"),
    ("website.html", "/website", "monthly", "0.9"),
    ("research.html", "/research", "monthly", "0.9"),
    ("blog/index.html", "/blog/", "weekly", "0.8"),
]


def math_pages():
    """/math/ 练习页由 data/questions/*.json 决定，新增知识点不用改本文件。

    /math/review/ 是个人错题本、/s/<token>/ 是订户私有页，都不进 sitemap。
    """
    out = [("math/index.html", "/math/", "weekly", "0.9"),
           ("math/diagnostic/index.html", "/math/diagnostic/", "monthly", "0.8")]
    for p in sorted(glob.glob(os.path.join(ROOT, "data/questions/*.json"))):
        slug = os.path.splitext(os.path.basename(p))[0]
        out.append(("math/%s/index.html" % slug, "/math/%s/" % slug, "monthly", "0.8"))
    return out


def blog_pages():
    """博客文章来自 data/posts.json，新增文章不用再改本文件。"""
    reg = json.loads(io.open(os.path.join(ROOT, "data/posts.json"), encoding="utf-8").read())
    posts = sorted(reg["posts"], key=lambda p: (p["date"], -p.get("seriesIndex", 0)), reverse=True)
    return [("blog/%s.html" % p["slug"], "/blog/%s" % p["slug"], "monthly", "0.7") for p in posts]


def lastmod(path):
    """取该文件最后一次提交的日期；拿不到（新文件未提交）就用文件 mtime。"""
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%cd", "--date=format:%Y-%m-%d", "--", path],
            cwd=ROOT, capture_output=True, text=True, timeout=15,
        )
        d = out.stdout.strip()
        if d:
            return d
    except Exception:
        pass
    import datetime
    ts = os.path.getmtime(os.path.join(ROOT, path))
    return datetime.date.fromtimestamp(ts).isoformat()


def main():
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    missing = []
    for src, url, freq, prio in PAGES + math_pages() + blog_pages():
        if not os.path.exists(os.path.join(ROOT, src)):
            missing.append(src)
            continue
        lines.append(
            "  <url><loc>%s%s</loc><lastmod>%s</lastmod>"
            "<changefreq>%s</changefreq><priority>%s</priority></url>"
            % (BASE, url, lastmod(src), freq, prio)
        )
    lines.append("</urlset>")

    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("已写入 sitemap.xml，共 %d 条" % (len(lines) - 3))
    if missing:
        print("警告：以下文件不存在，已跳过：%s" % ", ".join(missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
