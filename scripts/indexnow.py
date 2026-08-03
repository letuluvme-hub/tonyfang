#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 sitemap.xml 里的 URL 提交给 IndexNow（Bing / Yandex / Seznam 等共用一个接口）。

为什么要做：AI 搜索（ChatGPT、Copilot、以及不少国内产品）的实时检索建立在传统搜索
引擎索引之上，其中 Bing 索引是最主要的一层。IndexNow 让新页面/改动页面不必等爬虫
自然回访，推送后通常几小时内进入抓取队列，是新站最划算的一步。

由 .github/workflows/indexnow.yml 在每次推送生产分支后调用。
key 文件必须能在 https://<host>/<key>.txt 访问到，否则接口返回 403。
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

KEY = "d3b0ba86f1400a1397cb2dbb0cbd9f22"
HOST = "fangtuo.top"
ENDPOINT = "https://api.indexnow.org/indexnow"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITEMAP = os.path.join(ROOT, "sitemap.xml")


def urls_from_sitemap():
    with open(SITEMAP, encoding="utf-8") as f:
        return re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", f.read())


def main():
    urls = urls_from_sitemap()
    if not urls:
        print("sitemap.xml 里没有 URL，跳过")
        return 0

    payload = {
        "host": HOST,
        "key": KEY,
        "keyLocation": "https://%s/%s.txt" % (HOST, KEY),
        "urlList": urls,
    }
    req = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8",
                 "User-Agent": "fangtuo-indexnow"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("IndexNow 已提交 %d 个 URL，返回 %s" % (len(urls), r.status))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        # 202 = 已接收待验证；422 常见于 URL 与 host 不匹配
        print("IndexNow 返回 %s: %s" % (e.code, body))
        if e.code not in (200, 202):
            return 1
    except Exception as e:
        print("IndexNow 提交失败（不阻断部署）：%s" % e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
