#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 git 的最后提交时间重新生成 sitemap.xml。

手写的 lastmod 很容易忘记更新（改了正文却还写着上个月的日期），爬虫会据此判断
「没必要回访」。改完内容后跑一次：

    python3 scripts/gen_sitemap.py

博客文章不在这里列，从 data/posts.json 读——注册表是文章的唯一出处，
少一处手工同步就少一次漏更新。动过博客直接跑 scripts/gen_blog.py，它会调本脚本。

URL 用无后缀 clean URL，与站点实际路由（.html 会 308 跳到无后缀）保持一致。
"""
import io
import json
import os
import subprocess
import sys

BASE = "https://fangtuo.top"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (源文件, 线上路径, changefreq, priority) —— 只列固定页面
PAGES = [
    ("wuli/index.html", "/wuli/", "monthly", "0.8"),
    ("wuli/notes.html", "/wuli/notes", "monthly", "0.6"),
    ("index.html", "/", "weekly", "1.0"),
    ("tutoring.html", "/tutoring", "monthly", "0.9"),
    ("zhongkao.html", "/zhongkao", "weekly", "0.8"),
    ("thesis.html", "/thesis", "monthly", "0.9"),
    ("website.html", "/website", "monthly", "0.9"),
    ("research.html", "/research", "monthly", "0.9"),
    # 关于页。2026-08-21 从首页搬下来的个人介绍（学历、中考成绩、证书、合作方式），
    # 首页只留一张「我是谁」入口卡，这里是它的落点。
    ("about.html", "/about", "monthly", "0.6"),
    ("app/index.html", "/app/", "monthly", "0.5"),
    ("blog/index.html", "/blog/", "weekly", "0.8"),
    # 44 份练习材料的落地页。2026-08-20 从网站首页搬过来，
    # 「上海中考练习材料」这个搜索意图现在落在这里，权重仅次于首页。
    ("lianxi/index.html", "/lianxi/", "weekly", "0.9"),
    ("huaxue/index.html", "/huaxue/", "monthly", "0.8"),
    ("yuwen/index.html", "/yuwen/", "weekly", "0.8"),
]


def blog_pages():
    """博客文章读 data/posts.json，新增文章不用再改本文件。"""
    reg = json.loads(io.open(os.path.join(ROOT, "data/posts.json"), encoding="utf-8").read())
    return [("blog/%s.html" % p["slug"], "/blog/%s" % p["slug"], "monthly", "0.7")
            for p in reg["posts"]]


def practice_pages():
    """练习材料读 data/practice.json，同样不用改本文件。改完跑 gen_practice.py。"""
    path = os.path.join(ROOT, "data/practice.json")
    if not os.path.exists(path):
        return []
    reg = json.loads(io.open(path, encoding="utf-8").read())
    return [("lianxi/%s.html" % i["slug"], "/lianxi/%s" % i["slug"], "monthly", "0.7")
            for i in reg["items"]]


def math_pages():
    """数学题库读 data/questions/*.json，加题不用改本文件。

    这些页面本来就返回 200，也是 11 篇博客数学帖 canonical 指向的规范页，
    只是一直没进 sitemap，等于做好了没提交。/math/review/ 是 noindex 的
    错题本，不进。
    """
    import glob
    qdir = os.path.join(ROOT, "data/questions")
    if not os.path.isdir(qdir):
        return []
    out = [("math/index.html", "/math/", "weekly", "0.9"),
           ("math/diagnostic/index.html", "/math/diagnostic/", "monthly", "0.8")]
    for path in sorted(glob.glob(os.path.join(qdir, "*.json"))):
        t = json.loads(io.open(path, encoding="utf-8").read())
        out.append(("math/%s/index.html" % t["topic"],
                    "/math/%s/" % t["topic"], "monthly", "0.7"))
    return out


def daoyou_pages():
    """导游证子站读 data/daoyou/，加科目或加讲解词都不用改本文件。改完跑 gen_daoyou.py。

    /daoyou/cuoti/ 是读 localStorage 的错题本，页面自己带 noindex，不进 sitemap。
    """
    import glob
    ddir = os.path.join(ROOT, "data/daoyou")
    if not os.path.isdir(ddir):
        return []
    out = [("daoyou/index.html", "/daoyou/", "weekly", "0.9"),
           ("daoyou/study/index.html", "/daoyou/study/", "weekly", "0.8"),
           ("daoyou/english/index.html", "/daoyou/english/", "weekly", "0.9"),
           ("daoyou/moni/index.html", "/daoyou/moni/", "monthly", "0.8"),
           ("daoyou/english/gaikuang/index.html", "/daoyou/english/gaikuang/", "monthly", "0.8"),
           ("daoyou/english/kouyi/index.html", "/daoyou/english/kouyi/", "monthly", "0.8"),
           ("daoyou/oral/index.html", "/daoyou/oral/", "monthly", "0.8")]
    for path in sorted(glob.glob(os.path.join(ddir, "subjects/*.json"))):
        d = json.loads(io.open(path, encoding="utf-8").read())
        out.append(("daoyou/%s/index.html" % d["slug"],
                    "/daoyou/%s/" % d["slug"], "monthly", "0.8"))
        for p in d["points"]:
            out.append(("daoyou/%s/%s/index.html" % (d["slug"], p["slug"]),
                        "/daoyou/%s/%s/" % (d["slug"], p["slug"]), "monthly", "0.7"))
    for path in sorted(glob.glob(os.path.join(ddir, "spots/*.json"))):
        d = json.loads(io.open(path, encoding="utf-8").read())
        out.append(("daoyou/english/%s/index.html" % d["slug"],
                    "/daoyou/english/%s/" % d["slug"], "monthly", "0.7"))
    for path in sorted(glob.glob(os.path.join(ddir, "overview/*.json"))):
        d = json.loads(io.open(path, encoding="utf-8").read())
        out.append(("daoyou/english/gaikuang/%s/index.html" % d["slug"],
                    "/daoyou/english/gaikuang/%s/" % d["slug"], "monthly", "0.7"))
    return out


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


def say(msg):
    """打印，管道断了就算了。生成工作已经做完，不该因为 head 截断而中断。"""
    try:
        print(msg)
        sys.stdout.flush()
    except (BrokenPipeError, ValueError, OSError):
        pass


def main():
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    missing = []
    for src, url, freq, prio in (PAGES + blog_pages() + practice_pages()
                                 + math_pages() + daoyou_pages()):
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

    say("已写入 sitemap.xml，共 %d 条" % (len(lines) - 3))
    if missing:
        say("警告：以下文件不存在，已跳过：%s" % ", ".join(missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
