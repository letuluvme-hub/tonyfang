#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 ntfy.sh 通道拉取埋点事件，聚合到 data/stats.json。

由 .github/workflows/collect-stats.yml 每 6 小时调用（ntfy 消息缓存 12 小时）。
数据结构：
{
  "lastPoll": 1784497739,                    # 已处理到的最新消息时间戳
  "updatedAt": "2026-07-19 20:00",           # 北京时间
  "totals": {"pv": 10, "cta_click": 3, ...},
  "days":   {"2026-07-19": {"pv": 10, ...}},
  "pages":  {"/tonyfang/": 8, ...},           # 各页面 pv
  "referrers": {"weixin.qq.com": 5, ...},     # 来源域名原始值（pv 事件，历史字段）
  "sources": {"app-wechat": 5, ...},          # 归因后的来源，按「会话」计（只数每次会话的第一页）
  "visits":  {"total": 30, "new": 20, "ret": 10},   # 会话数与新老访客
  "devices": {"m": 25, "d": 5}                # 会话的设备构成
}

来源（sources）取值：渠道标记（?s=xxx / ?utm_source=xxx）> app-*（App 内置浏览器）
> se-*（搜索引擎）> 外部域名 > direct（直接访问/扫码/无 referrer）。
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

TOPIC = "ftuo-fbfbf64b0a186b1b"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATS = os.path.join(ROOT, "data", "stats.json")
CST = timezone(timedelta(hours=8))
KNOWN = {"pv", "cta_click", "wechat_view", "wechat_copy", "article_read",
         "service_click", "blog_click"}

def load():
    try:
        with open(STATS, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def main():
    st = load()
    st.setdefault("lastPoll", 0)
    st.setdefault("seenIds", [])   # lastPoll 同一秒内已处理的消息 ID（时间戳仅精确到秒）
    st.setdefault("totals", {})
    st.setdefault("days", {})
    st.setdefault("pages", {})
    st.setdefault("referrers", {})
    st.setdefault("sources", {})
    st.setdefault("visits", {"total": 0, "new": 0, "ret": 0})
    st.setdefault("devices", {})

    prev_last = st["lastPoll"]
    seen = set(st["seenIds"])
    url = f"https://ntfy.sh/{TOPIC}/json?poll=1&since={prev_last or '12h'}"
    req = urllib.request.Request(url, headers={"User-Agent": "stats-collector"})
    with urllib.request.urlopen(req, timeout=30) as r:
        lines = r.read().decode("utf-8", "replace").splitlines()

    new = 0
    max_ts = prev_last
    max_ids = set(st["seenIds"])
    for line in lines:
        try:
            msg = json.loads(line)
            if msg.get("event") != "message":
                continue
            ts = int(msg.get("time", 0))
            mid = msg.get("id", "")
            if ts < prev_last or (ts == prev_last and mid in seen):
                continue
            if ts > max_ts:
                max_ts, max_ids = ts, set()
            if ts == max_ts:
                max_ids.add(mid)
            ev = json.loads(msg.get("message", "{}"))
            e = ev.get("e")
            if e not in KNOWN:
                continue
            day = datetime.fromtimestamp(ts, CST).strftime("%Y-%m-%d")
            st["totals"][e] = st["totals"].get(e, 0) + 1
            st["days"].setdefault(day, {})
            st["days"][day][e] = st["days"][day].get(e, 0) + 1
            if e == "pv":
                p = str(ev.get("p", ""))[:120]
                if p:
                    st["pages"][p] = st["pages"].get(p, 0) + 1
                ref = str(ev.get("r", ""))[:80]
                if ref:
                    st["referrers"][ref] = st["referrers"].get(ref, 0) + 1
                # 来源/新老/设备只在会话的第一页（n=1）计一次，
                # 否则同一个人翻三页就会被算成三个来源。
                if ev.get("n"):
                    src = str(ev.get("s", "") or "direct")[:40]
                    st["sources"][src] = st["sources"].get(src, 0) + 1
                    st["visits"]["total"] = st["visits"].get("total", 0) + 1
                    vt = "new" if ev.get("v") == "new" else "ret"
                    st["visits"][vt] = st["visits"].get(vt, 0) + 1
                    dev = "m" if ev.get("d") == "m" else "d"
                    st["devices"][dev] = st["devices"].get(dev, 0) + 1
            new += 1
        except Exception:
            continue
    st["lastPoll"] = max_ts
    st["seenIds"] = sorted(max_ids)[:500]

    # 只保留最近 90 天的按日明细
    if len(st["days"]) > 90:
        for k in sorted(st["days"])[:-90]:
            del st["days"][k]

    st["updatedAt"] = datetime.now(CST).strftime("%Y-%m-%d %H:%M")
    os.makedirs(os.path.dirname(STATS), exist_ok=True)
    with open(STATS, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"新事件 {new} 条，lastPoll={st['lastPoll']}")

if __name__ == "__main__":
    sys.exit(main())
