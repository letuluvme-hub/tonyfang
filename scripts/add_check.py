#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一次性脚本：给 data/practice/*.json 里能判的题补上 check 填空。

跑过一次就不用再跑，之后新增题目直接在数据里写 check。

只给「答案是确定的量」的题加填空。证明题、实验现象描述、要讲道理的问答
不加 —— 那种题机器判不了，硬判只会把答对的判成错的，还不如让读者对着
解答自己看。没有 check 的题保持原来的「点开看解答」。

每条答案都照抄材料里 answer 字段已经写明的结论，不做任何推导。
accept 里第一个是标准写法，后面是同一个答案的其它常见写法。

    python3 scripts/add_check.py
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDIR = os.path.join(ROOT, "data", "practice")

# slug -> {题号(从1数): [ {label, accept}, ... ]}
CHECKS = {
    "math-circle-tangent": {
        1: [{"label": "PB", "accept": ["4"]}],
        2: [{"label": "半径 r", "accept": ["4"]},
            {"label": "S△PAB", "accept": ["12√3", "12倍√3"]}],
        3: [{"label": "BC", "accept": ["5√3", "5倍√3"]},
            {"label": "CD", "accept": ["5√3", "5倍√3"]}],
    },
    "math-similar-triangles": {
        1: [{"label": "BC", "accept": ["10"]}],
        2: [{"label": "AC", "accept": ["7.5", "15/2"]}],
        3: [{"label": "CE", "accept": ["4/3"]}],
    },
    "math-quadratic-max": {
        1: [{"label": "PQ 最大值", "accept": ["4"]},
            {"label": "此时 x", "accept": ["2"]}],
        2: [{"label": "PD 最大值", "accept": ["9/4", "2.25"]},
            {"label": "此时 x", "accept": ["3/2", "1.5"]}],
        3: [{"label": "面积最大值", "accept": ["27/8", "3.375"]},
            {"label": "此时 P 的横坐标", "accept": ["3/2", "1.5"]},
            {"label": "此时 P 的纵坐标", "accept": ["15/4", "3.75"]}],
    },
    # math-congruent-tri 三道全是证明题，判不了，不加

    "phy-lever-pulley": {
        1: [{"label": "F", "accept": ["9", "9N"]}],
        2: [{"label": "拉力 F", "accept": ["220", "220N"]},
            {"label": "自由端移动距离 s", "accept": ["6", "6m"]},
            {"label": "机械效率 η", "accept": ["90.9%", "90.9", "0.909"]}],
        3: [{"label": "F", "accept": ["12", "12N"]}],
    },
    "phy-electric-power": {
        1: [{"label": "额定电压", "accept": ["220", "220V"]},
            {"label": "额定功率", "accept": ["40", "40W"]},
            {"label": "正常发光时电流 I", "accept": ["0.18", "0.18A"]},
            {"label": "正常发光时电阻 R", "accept": ["1210", "1210Ω"]}],
        2: [{"label": "电阻 R", "accept": ["12", "12Ω"]},
            {"label": "实际功率 P实", "accept": ["0.75", "0.75W"]}],
        3: [{"label": "消耗电能 W", "accept": ["3.3×10⁵", "3.3*10^5", "3.3e5", "330000"]},
            {"label": "水吸收热量 Q吸", "accept": ["2.94×10⁵", "2.94*10^5", "2.94e5", "294000"]},
            {"label": "效率 η", "accept": ["89.1%", "89.1", "0.891"]}],
    },
    "phy-heat-capacity": {
        1: [{"label": "Q吸", "accept": ["4.2×10⁵", "4.2*10^5", "4.2e5", "420000"]},
            {"label": "煤油升温", "accept": ["100", "100℃", "100度"]}],
        2: [{"label": "热量之比", "accept": ["1:1", "1"]},
            {"label": "c_A", "accept": ["2.1×10³", "2.1*10^3", "2.1e3", "2100"]}],
        3: [{"label": "混合后水温", "accept": ["50", "50℃", "50度"]},
            {"label": "热水放出 Q放", "accept": ["1.68×10⁵", "1.68*10^5", "1.68e5", "168000"]}],
    },
    "phy-sound-mirror": {
        1: [{"label": "第 1 问距离", "accept": ["340", "340m"]},
            {"label": "海底深度", "accept": ["3000", "3000m"]}],
        2: [{"label": "入射角", "accept": ["60°", "60", "60度"]},
            {"label": "反射光线与入射光线夹角", "accept": ["120°", "120", "120度"]},
            {"label": "增大 10° 后的夹角", "accept": ["140°", "140", "140度"]}],
        3: [{"label": "像高", "accept": ["1.6", "1.6m"]},
            {"label": "人与像相距", "accept": ["4", "4m"]},
            {"label": "走近后相距", "accept": ["2", "2m"]}],
    },
    "phy-pressure-buoyancy": {
        2: [{"label": "浸入深度", "accept": ["6", "6cm"]},
            {"label": "容器底压强增加", "accept": ["300", "300Pa"]}],
        3: [{"label": "手对木块的压力", "accept": ["4", "4N"]},
            {"label": "压强又增加", "accept": ["200", "200Pa"]}],
    },
    "phy-dynamic-circuit": {
        3: [{"label": "电源电压", "accept": ["6", "6V"]},
            {"label": "R2", "accept": ["30", "30Ω"]}],
    },
    "phy-lens-imaging": {
        2: [{"label": "等大实像时的像距 v", "accept": ["20", "20cm"]}],
    },
    "chem-mass-conservation": {
        1: [{"label": "参加反应的氧气质量", "accept": ["3.2", "3.2g"]}],
        2: [{"label": "生成二氧化碳", "accept": ["8.8", "8.8g"]}],
        3: [{"label": "反应后甲的质量", "accept": ["8", "8g"]}],
    },
    "chem-solution-concentration": {
        1: [{"label": "需要葡萄糖", "accept": ["8", "8g"]},
            {"label": "需要水", "accept": ["42", "42g"]}],
        2: [{"label": "需要加水", "accept": ["100", "100g"]}],
        3: [{"label": "稀盐酸溶质质量分数", "accept": ["7.3%", "7.3", "0.073"]},
            {"label": "反应后溶液溶质质量分数", "accept": ["10.5%", "10.5", "0.105"]}],
    },
    "chem-formula-calculation": {
        3: [{"label": "相对分子质量", "accept": ["60"]},
            {"label": "氮的质量分数", "accept": ["46.7%", "46.7", "0.467"]},
            {"label": "100 kg 尿素含氮", "accept": ["46.7", "46.7kg"]},
            {"label": "约需硝酸铵", "accept": ["133.4", "133.4kg"]}],
    },
}

# 单位提示：这些学科答案带单位，读者写不写都算对
TIPS = {
    "phy": "写数值就行，单位可写可不写",
    "chem": "写数值就行，单位可写可不写",
    "math": "写最简形式，分数写成 3/2 这样",
}


def main():
    total = 0
    for slug, per in sorted(CHECKS.items()):
        path = os.path.join(PDIR, slug + ".json")
        if not os.path.exists(path):
            print("跳过（没有这份材料）：" + slug)
            continue
        data = json.load(io.open(path, encoding="utf-8"))
        probs = data.get("problems") or []
        tip = TIPS.get(slug.split("-")[0], "")
        n = 0
        for idx, blanks in per.items():
            if idx > len(probs):
                print("⚠ %s 没有第 %d 题" % (slug, idx))
                continue
            p = probs[idx - 1]
            p["check"] = blanks
            if tip:
                p["checkTip"] = tip
            n += 1
            total += len(blanks)
        io.open(path, "w", encoding="utf-8").write(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        print("%-30s %d 道题加了填空" % (slug, n))
    print("\n共 %d 个填空。证明题、现象描述题没有加，那类判不了。" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
