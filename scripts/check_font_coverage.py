#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查页面上跑在标题字体里的字，有没有落在当前子集之外。

    python3 scripts/check_font_coverage.py

背景：标题字体是自托管的子集（缘由见 scripts/gen_fonts.py），只包含全站实际用到的字。
子集之外的字会掉回系统宋体，一行标题里两种字体很显眼。

正常做法是新增标题后跑 `gen_fonts.py` 重新子集化。但源字体 24 MB、不进仓库，
本地没有 `assets/fonts/src/NotoSerifSC-VF.ttf` 时 gen_fonts.py 动不了 woff2。
这种时候用本脚本先确认有没有缺字：

  - 没有缺字，直接上线
  - 有缺字，两条路选一条：把源字体下下来重跑 gen_fonts.py，或者改写标题绕开那几个字

判断「哪些字跑在标题字体里」直接复用 gen_fonts.py 的 DisplayText 解析器，它逐标签
跟踪 font-family 的继承。不要照着注册表的 title / navTitle 字段猜：navTitle 在首页
课程表里是普通 span，继承的是正文无衬线体，按字段猜会报出一堆并不存在的缺字。
正文同理，正文里出现 Δ、℃ 这类字符不用管。

退出码：有缺字返回 1，没有返回 0。
"""
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_fonts  # noqa: E402  复用它的 ROOT、DisplayText 和整页收字规则

ROOT = gen_fonts.ROOT
CSS = ROOT / "assets" / "fonts.css"


def covered_codepoints():
    """把 fonts.css 里所有 unicode-range 展开成一个码点集合。"""
    out = set()
    css = io.open(CSS, encoding="utf-8").read()
    for rng in re.findall(r"unicode-range:([^;]*)", css):
        for part in rng.split(","):
            part = part.strip()
            if not part.startswith("U+"):
                continue
            body = part[2:]
            if "-" in body:
                a, b = body.split("-")
                out.update(range(int(a, 16), int(b, 16) + 1))
            else:
                out.add(int(body, 16))
    return out


def main():
    if not CSS.exists():
        sys.exit("找不到 %s，先跑 scripts/gen_fonts.py" % CSS)

    covered = covered_codepoints()
    # gen_fonts.collect() 已经把 core / ext 两段分好，并处理了 class 驱动的科普页
    core, ext, n_pages, n_class = gen_fonts.collect()
    need = core | ext

    missing = sorted({c for c in need if ord(c) not in covered})
    print("扫了 %d 个页面（其中 %d 个 class 驱动整页收字），标题字体用到 %d 个字，"
          "当前子集覆盖 %d 个码点" % (n_pages, n_class, len(need), len(covered)))

    if not missing:
        print("没有缺字，可以上线。")
        return 0

    print("\n下面这些字跑在标题字体里，但不在当前子集内，会掉回宋体：")
    for ch in missing:
        print("  「%s」 U+%04X" % (ch, ord(ch)))
    print("\n两条路选一条：")
    print("  1. 下载源字体到 assets/fonts/src/ 后跑 python3 scripts/gen_fonts.py 重新子集化")
    print("  2. 改写标题绕开这几个字（正文不受影响，只有标题要避）")
    return 1


if __name__ == "__main__":
    sys.exit(main())
