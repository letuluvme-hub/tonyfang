#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 git 的最后提交时间重新生成 sitemap.xml。

手写的 lastmod 很容易忘记更新（改了正文却还写着上个月的日期），爬虫会据此判断
「没必要回访」。改完内容后跑一次：

    python3 scripts/gen_sitemap.py

URL 用无后缀 clean URL，与站点实际路由（.html 会 308 跳到无后缀）保持一致。
"""
import os
import subprocess
import sys

BASE = "https://fangtuo.top"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (源文件, 线上路径, changefreq, priority)
PAGES = [
    ("index.html", "/", "weekly", "1.0"),
    ("tutoring.html", "/tutoring", "monthly", "0.9"),
    ("thesis.html", "/thesis", "monthly", "0.9"),
    ("website.html", "/website", "monthly", "0.9"),
    ("research.html", "/research", "monthly", "0.9"),
    ("blog/index.html", "/blog/", "weekly", "0.8"),
    ("blog/shanghai-sixiao-overview.html", "/blog/shanghai-sixiao-overview", "monthly", "0.7"),
    ("blog/shanghai-bada-jingang.html", "/blog/shanghai-bada-jingang", "monthly", "0.7"),
    ("blog/shanghai-fenxiao-wuhu.html", "/blog/shanghai-fenxiao-wuhu", "monthly", "0.7"),
    ("blog/shanghai-zhongkao-2026-zhenti.html", "/blog/shanghai-zhongkao-2026-zhenti", "monthly", "0.7"),
    ("blog/zhongkao-2026-math-questions.html", "/blog/zhongkao-2026-math-questions", "monthly", "0.7"),
    ("blog/zhongkao-2026-science-questions.html", "/blog/zhongkao-2026-science-questions", "monthly", "0.7"),
    ("blog/zhongkao-2026-physics-questions.html", "/blog/zhongkao-2026-physics-questions", "monthly", "0.7"),
    ("blog/zhongkao-2026-chemistry-questions.html", "/blog/zhongkao-2026-chemistry-questions", "monthly", "0.7"),
    ("blog/zhongkao-2026-crosssubject-questions.html", "/blog/zhongkao-2026-crosssubject-questions", "monthly", "0.7"),
    ("blog/thesis-proposal-rejections.html", "/blog/thesis-proposal-rejections", "monthly", "0.7"),
    ("blog/thesis-literature-review.html", "/blog/thesis-literature-review", "monthly", "0.7"),
    ("blog/thesis-blind-review-checklist.html", "/blog/thesis-blind-review-checklist", "monthly", "0.7"),
    ("blog/website-landing-page-difference.html", "/blog/website-landing-page-difference", "monthly", "0.7"),
    ("blog/xiaohongshu-competitor-tracking.html", "/blog/xiaohongshu-competitor-tracking", "monthly", "0.7"),
    ("blog/grade9-chemistry-prep.html", "/blog/grade9-chemistry-prep", "monthly", "0.7"),
    ("blog/shanghai-zhongkao-minge-fenpei.html", "/blog/shanghai-zhongkao-minge-fenpei", "monthly", "0.7"),
    ("blog/thesis-proposal-summer-prep.html", "/blog/thesis-proposal-summer-prep", "monthly", "0.7"),
    ("blog/xiaohongshu-data-cleaning.html", "/blog/xiaohongshu-data-cleaning", "monthly", "0.7"),
    ("blog/english-vocab-forgetting.html", "/blog/english-vocab-forgetting", "monthly", "0.7"),
    ("blog/shanghai-zhongkao-fudan-fuzhong.html", "/blog/shanghai-zhongkao-fudan-fuzhong", "monthly", "0.7"),
    ("blog/advisor-communication.html", "/blog/advisor-communication", "monthly", "0.7"),
    ("blog/junior-physics-habits.html", "/blog/junior-physics-habits", "monthly", "0.7"),
    ("blog/website-cost-breakdown.html", "/blog/website-cost-breakdown", "monthly", "0.7"),
    ("blog/thesis-topic-mistakes.html", "/blog/thesis-topic-mistakes", "monthly", "0.7"),
    ("blog/zhongkao-2026-science-review.html", "/blog/zhongkao-2026-science-review", "monthly", "0.7"),
    ("blog/zhongkao-2026-english-review.html", "/blog/zhongkao-2026-english-review", "monthly", "0.7"),
    ("blog/zhongkao-2026-math-review.html", "/blog/zhongkao-2026-math-review", "monthly", "0.7"),
    ("blog/math-careless-mistakes.html", "/blog/math-careless-mistakes", "monthly", "0.7"),
    ("blog/zhongkao-2026-chinese-review.html", "/blog/zhongkao-2026-chinese-review", "monthly", "0.7"),
    ("blog/junior-high-summer.html", "/blog/junior-high-summer", "monthly", "0.7"),
    ("blog/xiaohongshu-data-collection.html", "/blog/xiaohongshu-data-collection", "monthly", "0.7"),
    ("blog/landing-page-five-checks.html", "/blog/landing-page-five-checks", "monthly", "0.7"),
    ("blog/xiaohongshu-topic-data.html", "/blog/xiaohongshu-topic-data", "monthly", "0.7"),
    ("blog/thesis-review-comments.html", "/blog/thesis-review-comments", "monthly", "0.7"),
    ("blog/why-small-business-website.html", "/blog/why-small-business-website", "monthly", "0.7"),
]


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
    for src, url, freq, prio in PAGES:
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
