#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把「错题录入 / 本周重练」issue 表单的内容写进 data/students/<编号>.json。

由 .github/workflows/student-intake.yml 调用，不用手动跑。设计意图见
docs/practice-app-redesign.md：录入必须是线上动作，不落到本地表格里。

用法（工作流里就是这么调的）：
    python3 scripts/apply_intake.py 错题录入 body.md

约定：GitHub issue 表单提交后的正文形如
    ### 学生编号

    demo

    ### 来自哪张卷子

    2026-09-14 校内月考
未填的可选项会是 `_No response_`，按空处理。

成功时把给 issue 的回复写到标准输出（工作流原样贴回去），退出码 0；
校验失败同样输出说明，退出码 2 —— 工作局据此把 issue 留开不关闭。
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SDIR = os.path.join(ROOT, "data", "students")

MODULES = ["数与运算", "方程与代数", "函数与分析", "图形与几何", "数据整理与概率统计"]
CAUSES = {"concept", "method", "calc", "reading"}


def parse_form(body):
    """### 标题 + 空行 + 正文 → dict。表单未填项是 _No response_。"""
    fields, key, buf = {}, None, []

    def flush():
        if key is not None:
            val = "\n".join(buf).strip()
            if val in ("_No response_", "_无回应_"):
                val = ""
            fields[key] = val

    for line in body.replace("\r\n", "\n").split("\n"):
        m = re.match(r"^###\s+(.+?)\s*$", line)
        if m:
            flush()
            key, buf = m.group(1), []
        elif key is not None:
            buf.append(line)
    flush()
    return fields


def student_path(sid):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", sid or ""):
        return None
    return os.path.join(SDIR, sid + ".json")


def load_student(sid):
    p = student_path(sid)
    if not p or not os.path.exists(p):
        names = sorted(os.path.splitext(f)[0] for f in os.listdir(SDIR)
                       if f.endswith(".json"))
        raise SystemExit2("找不到学生编号 `%s`。现有的编号：%s。\n"
                          "新学生请先在 `data/students/` 建一个 JSON（可照抄 demo.json）。"
                          % (sid, "、".join("`%s`" % n for n in names) or "（还没有）"))
    return json.load(io.open(p, encoding="utf-8"))


def save_student(stu):
    p = student_path(stu["id"])
    io.open(p, "w", encoding="utf-8").write(
        json.dumps(stu, ensure_ascii=False, indent=1) + "\n")


class SystemExit2(Exception):
    """校验失败：把原因回给 issue，并且不关闭它。"""


def next_wrong_id(stu):
    n = 0
    for w in stu.get("wrong", []):
        m = re.match(r"w-(\d+)$", w.get("id", ""))
        if m:
            n = max(n, int(m.group(1)))
    return "w-%04d" % (n + 1)


def do_wrong(f):
    sid = f.get("学生编号", "").strip()
    stu = load_student(sid)

    module = f.get("考纲模块", "").strip()
    if module not in MODULES:
        raise SystemExit2("考纲模块「%s」不在五大模块里。" % module)

    cause = re.split(r"[（(]", f.get("错因", "").strip())[0].strip()
    if cause not in CAUSES:
        raise SystemExit2("错因「%s」无法识别，应为 concept / method / calc / reading 之一。"
                          % f.get("错因", ""))

    diff = re.match(r"\s*(\d)", f.get("难度", "1") or "1")
    tags = [t.strip() for t in re.split(r"[,，]", f.get("知识点", "")) if t.strip()]
    if not tags:
        raise SystemExit2("知识点不能为空——薄弱点图谱要靠它聚合。")

    stem = f.get("题干", "").strip()
    if not stem:
        raise SystemExit2("题干不能为空。")

    steps = [s.strip() for s in f.get("解题步骤", "").split("\n") if s.strip()]

    item = {
        "id": next_wrong_id(stu),
        "from": f.get("来自哪张卷子", "").strip(),
        "module": module,
        "tags": tags,
        "cause": cause,
        "stem": stem,
        "answer": f.get("正确答案", "").strip(),
        "analysis": steps,
        "comment": f.get("给孩子的点评", "").strip(),
        "passed": [],
    }
    stu.setdefault("wrong", []).append(item)

    # 卷子清单顺带维护，学生页「收到的卷子」那一栏读它
    papers = stu.setdefault("papers", [])
    name = item["from"]
    date = (re.match(r"\s*(\d{4}-\d{2}-\d{2})", name) or [None, ""])[1]
    label = name[len(date):].strip(" 　·-") if date else name
    for p in papers:
        if p.get("name") == label and p.get("date") == date:
            p["wrong"] = p.get("wrong", 0) + 1
            break
    else:
        papers.insert(0, {"date": date, "name": label or name, "wrong": 1})

    save_student(stu)
    return stu, ("已收录 **%s**（%s · %s），现在这个学生共 %d 道错题。\n\n"
                 "- 来自：%s\n- 知识点：%s\n- 错因：%s"
                 % (item["id"], module, "、".join(tags), len(stu["wrong"]),
                    item["from"], "、".join(tags), cause))


def do_week(f):
    sid = f.get("学生编号", "").strip()
    stu = load_student(sid)
    ids = [x.strip() for x in re.split(r"[,，\s]+", f.get("这周练哪几道", "")) if x.strip()]
    known = {w["id"] for w in stu.get("wrong", [])}
    bad = [i for i in ids if i not in known]
    if bad:
        raise SystemExit2("这些编号在该学生的错题里找不到：%s。" % "、".join("`%s`" % b for b in bad))
    if not ids:
        raise SystemExit2("至少要选一道。")
    if len(ids) > 6:
        raise SystemExit2("选了 %d 道——每周 3~5 道就够，任务要小到不可能失败。" % len(ids))

    stu["week"] = {
        "of": "",
        "assigned": ids,
        "note": f.get("给孩子的一句话", "").strip(),
    }
    save_student(stu)
    return stu, "本周重练已更新为 %d 道：%s" % (len(ids), "、".join("`%s`" % i for i in ids))


def main():
    if len(sys.argv) < 3:
        print("用法：apply_intake.py <错题录入|本周重练> <issue 正文文件>")
        return 2
    kind, path = sys.argv[1], sys.argv[2]
    fields = parse_form(io.open(path, encoding="utf-8").read())
    try:
        stu, msg = do_wrong(fields) if kind == "错题录入" else do_week(fields)
    except SystemExit2 as e:
        print("❌ 没能录进去：%s\n\n改好后编辑这条 issue 再提交一次即可（编辑会重新触发）。" % e)
        return 2

    print("%s\n\n学生页：https://fangtuo.top/s/%s/\n\n（页面会在部署完成后一两分钟内更新）"
          % (msg, stu["token"]))
    io.open(os.path.join(ROOT, ".intake-student"), "w", encoding="utf-8").write(stu["id"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
