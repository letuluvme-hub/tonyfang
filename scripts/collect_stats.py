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
  "referrers": {"weixin.qq.com": 5, ...},     # 来源域名（pv 事件）
  "sources": {"ai:ChatGPT": 3, "direct": 9},  # 归一化来源（pv 事件）
  "ai": {"ChatGPT": 3, "Perplexity": 1}       # 仅 AI 搜索来源，便于单独看
}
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
# 新增事件必须同步加进来，否则会被当成未知事件直接丢弃
KNOWN = {"pv", "cta_click", "wechat_view", "wechat_copy", "article_read",
         "service_click", "blog_click",
         "wechat_open", "tel_click", "qr_press", "share_click",
         "scroll_50", "scroll_90",
         # 练习页（/lianxi/）的使用信号，由 assets/practice.js 上报。
         # 这几个比 pv 更能说明材料有没有真的被用起来：点开生词、盖住释义
         # 自测、展开解答、做小题，都是读者动了手才会有的事件。
         "word_tap", "gloss_hide", "answer_reveal", "variant_open", "quiz_submit",
         # 例题填答案后判对错（assets/practice.js 的 initCheck），
         # label 是 slug:right / slug:wrong。比 answer_reveal 更进一步：
         # answer_reveal 只说明读者点开了解答，这个说明他真的动手写了答案。
         "problem_check",
         # 英语朗读（assets/tts.js），label 区分 passage / sentence / vocab / vocab_example
         "tts_play",
         # 数学题库（/math/）那条线。q_answer 的 label 带知识点、难度和对错
         # （functions:2:no），是全站信息量最大的一条做题事件；这四个原先
         # 漏在 KNOWN 外面，聚合时被整条丢掉，服务端一条数学数据都没留下。
         "q_answer", "topic_done", "diag_start", "diag_done",
         # 装到手机上（/app/）。app_download 是点了下载安卓包，
         # pwa_install 的 label 是 prompt（弹了安装框）/ accepted（真装了）
         "app_download", "pwa_install"}

# 老版本 analytics.js 不带 s 字段（浏览器缓存里可能还留着），这里按 referrer 兜底判一次，
# 规则与 assets/analytics.js 保持一致。
AI_HOSTS = [
    ("chatgpt.com", "ChatGPT"), ("openai.com", "ChatGPT"), ("perplexity.ai", "Perplexity"),
    ("claude.ai", "Claude"), ("gemini.google.com", "Gemini"), ("bard.google.com", "Gemini"),
    ("copilot.microsoft.com", "Copilot"), ("doubao.com", "豆包"), ("kimi.com", "Kimi"),
    ("moonshot.cn", "Kimi"), ("yuanbao.tencent.com", "腾讯元宝"), ("metaso.cn", "秘塔搜索"),
    ("chatglm.cn", "智谱清言"), ("bigmodel.cn", "智谱清言"), ("tongyi.aliyun.com", "通义"),
    ("yiyan.baidu.com", "文心一言"), ("chat.baidu.com", "文心一言"), ("deepseek.com", "DeepSeek"),
    ("tiangong.cn", "天工"), ("n.cn", "纳米搜索"), ("felo.ai", "其他AI"), ("devv.ai", "其他AI"),
    ("you.com", "其他AI"), ("poe.com", "其他AI"), ("phind.com", "其他AI"), ("monica.im", "其他AI"),
    ("grok.com", "其他AI"), ("meta.ai", "其他AI"),
]
# 结尾带点的（google. / yandex.）按前缀匹配，覆盖 google.co.jp 这类多国后缀；其余按域名精确/子域匹配
SEARCH_HOSTS = [("google.", "Google"), ("bing.com", "Bing"), ("baidu.com", "百度"),
                ("sogou.com", "搜狗"), ("so.com", "360"), ("sm.cn", "神马"),
                ("duckduckgo.com", "DuckDuckGo"), ("yandex.", "Yandex")]


def _is_host(host, needle):
    """域名匹配：完全相等或是其子域。避免用子串匹配把 notchatgpt.com 认成 chatgpt.com。"""
    if needle.endswith("."):
        return host.startswith(needle) or ("." + needle) in host
    return host == needle or host.endswith("." + needle)
SOCIAL_HOSTS = [("weixin110.qq.com", "微信"), ("weixin.qq.com", "微信"), ("qq.com", "微信"),
                ("xiaohongshu.com", "小红书"), ("xhslink.com", "小红书"),
                ("douyin.com", "抖音"), ("goofish.com", "闲鱼"), ("idlefish.com", "闲鱼"),
                ("zhihu.com", "知乎"), ("weibo.com", "微博"), ("bilibili.com", "B站")]
SITE_HOSTS = {"fangtuo.top", "www.fangtuo.top", "letuluvme-hub.github.io"}


def classify(ref):
    """没有 s 字段时，按 referrer 域名兜底归类。"""
    host = (ref or "").lower()
    if not host:
        return "direct"
    for needle, name in AI_HOSTS:
        if _is_host(host, needle):
            return "ai:" + name
    for needle, name in SEARCH_HOSTS:
        if _is_host(host, needle):
            return "search:" + name
    for needle, name in SOCIAL_HOSTS:
        if _is_host(host, needle):
            return "social:" + name
    if host in SITE_HOSTS:
        return "internal"
    return "ref:" + host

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
    st.setdefault("ai", {})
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
                # 来源归类：优先用埋点算好的 s，老事件用 referrer 兜底
                src = str(ev.get("s", ""))[:60] or classify(ref)
                st["sources"][src] = st["sources"].get(src, 0) + 1
                if src.startswith("ai:"):
                    name = src[3:]
                    st["ai"][name] = st["ai"].get(name, 0) + 1
                    st["days"][day]["ai_pv"] = st["days"][day].get("ai_pv", 0) + 1
                # 会话维度：只在会话第一页（n=1）计一次，
                # 否则一个人翻三页会被算成三个会话
                if ev.get("n"):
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
