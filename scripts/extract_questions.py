#!/usr/bin/env python3
"""一次性抽取脚本：把 blog/math-practice-*.html 里的例题解析成 data/questions/<topic>.json。

只跑一次，跑完题库以 data/questions/ 为准，之后改题直接改 JSON，别再回头改博客帖。
抽取规则依赖现有练习帖的固定写法：<h2> 分节 → 例题卡片（例题 N + 题干）→ <details> 解析。
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "questions"

# slug -> (考纲模块, 题库标题, 简介, id 前缀)
TOPICS = {
    "real-numbers": ("数与运算", "平方根、立方根与实数", "平方根与立方根、实数的分类与运算、数轴上的实数", "real"),
    "radicals": ("数与运算", "二次根式", "二次根式的意义、化简、混合运算与分母有理化", "rad"),
    "polynomials": ("方程与代数", "整式、因式分解与分式", "整式运算、因式分解的四种方法、分式化简与方程", "poly"),
    "algebra": ("方程与代数", "代数与方程", "一元二次方程、根的判别式、韦达定理与方程应用", "alg"),
    "equation-applications": ("方程与代数", "方程组与列方程解应用题", "二元一次方程组、分式方程与各类应用题建模", "eqap"),
    "functions": ("函数与分析", "函数", "一次函数、反比例函数、二次函数与函数综合", "func"),
    "geometry": ("图形与几何", "几何", "三角形、四边形、圆的基本性质与证明", "geo"),
    "similarity": ("图形与几何", "相似三角形与平面向量", "相似的判定与性质、比例线段、平面向量", "sim"),
    "trigonometry": ("图形与几何", "勾股定理与锐角三角比", "勾股定理、锐角三角比、解直角三角形与实际应用", "tri"),
    "transformations": ("图形与几何", "图形运动（平移 · 旋转 · 翻折）", "平移、旋转、翻折三种图形运动及其综合", "trans"),
    "statistics": ("数据整理与概率统计", "统计与概率", "平均数中位数众数、方差、频数分布与概率计算", "stat"),
}

CARD_RE = re.compile(
    r'<div style="background:#FFFFFF;[^"]*">\s*'
    r'<div style="font-family:monospace;[^"]*">例题\s*(\d+)</div>\s*'
    r'<div style="font-size:14\.5px;[^"]*">(.*?)</div>\s*</div>\s*'
    r'<details.*?<div style="background:#F5EDE2;[^"]*">(.*?)</div>\s*</details>',
    re.S,
)
H2_RE = re.compile(r'<h2[^>]*>(.*?)</h2>', re.S)
SECTION_NUM_RE = re.compile(r'^[一二三四五六七八九十]+、')


def clean_inline(s):
    """题干/解析里保留 <br> <b> <sub> <sup>，其余标签去掉。"""
    s = re.sub(r'<span[^>]*>|</span>', '', s)
    s = re.sub(r'\s*\n\s*', ' ', s)
    return s.strip()


def strip_tags(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).replace('\xa0', ' ').strip()


def parse_steps(analysis_html):
    """解析块有两种写法：函数篇用 <p> 分步，其余篇用 <br><br> 分段。两种都要支持。"""
    steps = []
    ps = re.findall(r'<p[^>]*>(.*?)</p>', analysis_html, re.S)
    if len(ps) > 1:
        chunks = ps
    else:
        # 去掉可能存在的单层 <p> 包裹后按空行（连续两个 <br>）切
        inner = ps[0] if ps else analysis_html
        chunks = re.split(r'(?:<br\s*/?>\s*){2,}', inner)
    for c in chunks:
        txt = clean_inline(c)
        txt = re.sub(r'^(?:<br\s*/?>\s*)+|(?:<br\s*/?>\s*)+$', '', txt).strip()
        if strip_tags(txt):
            steps.append(txt)
    return steps or [clean_inline(analysis_html)]


# 干净短答案：只含数字、字母、常见数学符号，不含中文叙述
CLEAN_ANSWER_RE = re.compile(
    r'^[-+*()（）\[\]0-9a-zA-Z√π°∠△∽≌⊥∥ⁿ⁰¹²³½¼≠\s=≈,，.．/·×÷:：|<>≤≥^\'′±₁₂]+$')

# 末尾的「易错提醒 / 验算」这类块不是结论，跳过
SKIP_STEP_RE = re.compile(r'易错提醒|验算|检验|注意|提醒|小结|方法总结|一句话')

# 自动规则判不出、但原文已明确写出结论的题：照抄原文结论，不做任何推导。
# 格式：id -> (标准答案, 额外可接受写法)
MANUAL_ANSWERS = {
    "alg-002": ("x = -3", ["-3"]),
    "alg-004": ("x₁ = 3，x₂ = 1/2", ["x1=3,x2=1/2", "3，1/2", "3,1/2"]),
    "alg-006": ("无解", ["原方程无解", "增根，无解"]),
    "alg-008": ("1 < x ≤ 3，整数解 x = 2、3", ["1<x≤3", "x=2、3", "2、3", "2,3"]),
    "eqap-003": ("x = 2，y = 3 或 x = 3，y = 2", ["(2,3)或(3,2)", "2,3或3,2"]),
    "eqap-005": ("40 千米/时", ["40"]),
    "eqap-006": ("10%", ["0.1", "10"]),
    "func-004": ("6", []),
    "poly-006": ("2", []),
    "trans-004": ("150°", ["150"]),
    "tri-006": ("36.1 米", ["36.1"]),
}


def final_answer(steps):
    """从末尾往前找结论：跳过易错提醒/验算块，优先含「∴」或「答」的一条。"""
    cands = []
    for step in steps:
        plain = strip_tags(step)
        if not plain or SKIP_STEP_RE.search(plain):
            continue
        cands.append(plain)
    pick = next((p for p in reversed(cands) if '∴' in p or p.startswith('答')), None)
    if pick is None:
        pick = cands[-1] if cands else ''
    if not pick:
        return ""
    pick = re.sub(r'【[^】]*】', '', pick).strip()
    m = re.search(r'[∴故]\s*(.+)$', pick)
    if m:
        pick = m.group(1)
    pick = pick.strip().rstrip('。．.').strip()
    # 「解析式为 y = 2x + 1」→「y = 2x + 1」
    m = re.match(r'^[^=]*?(?:为|是|等于|：|:)\s*(.+)$', pick)
    if m and CLEAN_ANSWER_RE.match(m.group(1).strip()):
        pick = m.group(1).strip()
    return re.sub(r'（[^）]*）$', '', pick).strip()


# 题干问了多个量（求 A 和 B），单个填空框装不下，一律走解答题自评
DEMOTE_TO_SOLVE = {"func-005", "trans-005"}


def classify(qid, stem_plain, steps):
    """多问题（含（1）（2））一律 solve；结论是干净短答案的作 fill；其余 solve。"""
    ans = final_answer(steps)
    if qid in DEMOTE_TO_SOLVE:
        return 'solve', ans, []
    if qid in MANUAL_ANSWERS:
        std, extra = MANUAL_ANSWERS[qid]
        accept = {std, std.replace(' ', '')} | set(extra)
        return 'fill', std, sorted(a for a in accept if a)
    if '（1）' in stem_plain or '(1)' in stem_plain:
        return 'solve', ans, []
    if not ans or len(ans) > 24 or not CLEAN_ANSWER_RE.match(ans):
        return 'solve', ans, []
    accept = {ans, ans.replace(' ', '')}
    # 「x = 7」也接受只写 7；「y = 2x + 1」也接受 2x+1
    if '=' in ans and ans.count('=') == 1:
        rhs = ans.split('=', 1)[1].strip()
        if rhs:
            accept |= {rhs, rhs.replace(' ', '')}
    return 'fill', ans, sorted(a for a in accept if a)


def difficulty_of(index, total):
    """按题在本知识点内的位置粗分三档；录入后需人工复核（见 README 说明）。"""
    if index < max(1, round(total * 0.4)):
        return 1
    if index < max(2, round(total * 0.8)):
        return 2
    return 3


def extract(slug):
    module, title, desc, prefix = TOPICS[slug]
    src = (ROOT / "blog" / f"math-practice-{slug}.html").read_text(encoding="utf-8")
    body = src.split('<article', 1)[1]

    # 记录每个 <h2> 的位置，用来给题目打 tag
    sections = [(m.start(), SECTION_NUM_RE.sub('', strip_tags(m.group(1))).strip())
                for m in H2_RE.finditer(body)]

    cards = list(CARD_RE.finditer(body))
    questions = []
    for i, m in enumerate(cards):
        stem = clean_inline(m.group(2))
        steps = parse_steps(m.group(3))
        tag = ''
        for pos, name in sections:
            if pos < m.start():
                tag = name
        qid = f"{prefix}-{i + 1:03d}"
        qtype, answer, accept = classify(qid, strip_tags(stem), steps)
        q = {
            "id": qid,
            "type": qtype,
            "difficulty": difficulty_of(i, len(cards)),
            "stem": stem,
            "analysis": steps,
            "tags": [t for t in [tag] if t],
        }
        if qtype == 'fill':
            q["answer"] = answer
            q["accept"] = accept
        else:
            q["answer"] = answer  # solve 用作「参考结论」，练习器只在解析末尾展示
        questions.append(q)

    return {
        "topic": slug,
        "module": module,
        "title": title,
        "desc": desc,
        "questions": questions,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for slug in TOPICS:
        data = extract(slug)
        n = len(data["questions"])
        total += n
        types = {}
        for q in data["questions"]:
            types[q["type"]] = types.get(q["type"], 0) + 1
        (OUT / f"{slug}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{slug:24s} {n:3d} 题  {types}")
    print(f"\n合计 {total} 题 → {OUT}")


if __name__ == "__main__":
    main()
