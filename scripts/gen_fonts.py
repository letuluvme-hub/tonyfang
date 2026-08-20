#!/usr/bin/env python3
"""按全站实际用到的字，子集化标题字体并生成 @font-face。

    python3 scripts/gen_fonts.py

背景：原来标题字体是从 fonts.googleapis.com 外链的。访客几乎全在国内，而那个域名
在国内基本不通 —— 等于每个页面都发一次注定失败的请求，多数人看到的一直是系统
宋体的兜底。自托管之后所有人都能看到本来设计的字。

全字库单个字重 15 MB，直接自托管不现实。这个脚本只挑全站真正用到的字：

  1. 扫所有页面，找出跑在标题字体（--font-display / 'Noto Serif SC'）里的文字
  2. 按这个字符集把 TTF 子集化成 woff2
  3. 把 @font-face 写进 assets/fonts.css，由 gen_css.py 内联进各页

用的是可变字体，一个文件覆盖 wght 200–900。原先外链只请求 600/700/900 三个静态
字重，而 /ku/ 的正文声明的是 300/400，一直在拿最近的字重顶替；可变字体没这问题。

**新增内容之后要重跑**：新文章标题里若有子集里没有的字，那个字会掉回宋体，
一行标题里两种字体很显眼。脚本跑完会报告字符数变化，多出来的字就是这次新增的。
为了给日常改文案留余量，字符集在实际用字之外还并进了 CHARS_EXTRA。

源字体不进仓库（24 MB）。要重新子集化得先下载，地址见 SOURCE。
本地没有源文件时脚本只做字符集统计和自查，不动 woff2。
"""
import hashlib
import html.parser
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "assets" / "fonts"
OUT_CSS = ROOT / "assets" / "fonts.css"
DISPLAY = "noto serif sc"

# 源字体：noto-cjk 仓库的可变版（wght 200–900 一个文件）。24 MB，不进仓库。
# 要重新子集化，先下到 assets/fonts/src/ 下：
#   curl -Lo assets/fonts/src/NotoSerifSC-VF.ttf <SOURCE>
# Google Fonts 的 css2 接口只发静态实例，拿不到可变版，所以走 GitHub。
SOURCE = "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Serif/Variable/TTF/Subset/NotoSerifSC-VF.ttf"
SRC_NAME = "NotoSerifSC-VF.ttf"

# 实际用字之外的余量：标点、数字、常用量词单位。改一句文案就要重跑脚本太麻烦，
# 这些字符先备着。纯 ASCII 和常见标点体积可以忽略。
CHARS_EXTRA = (
    "０１２３４５６７８９"
    "　、。〈〉《》「」『』【】〔〕！＃＄％＆（）＊＋，－．／：；＜＝＞？＠［］＿｛｜｝～"
    "①②③④⑤⑥⑦⑧⑨⑩"
    "年月日时分秒周天次个人元万千百十零一二三四五六七八九"
    "第共约起至到从和与及或者的了是不有在为把被给"
)


class DisplayText(html.parser.HTMLParser):
    """跟踪 font-family 的继承，收集跑在标题字体里的文字。

    全站用的是内联 style，所以只要维护一个字体栈：进标签时若 style 指定了
    font-family 就压新值，否则沿用父级；出标签时弹出。
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = [""]
        self.chars = set()
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
            return
        if tag in ("br", "img", "meta", "link", "input", "hr", "source"):
            return
        style = dict(attrs).get("style") or ""
        m = re.search(r"font-family\s*:\s*([^;]+)", style, re.I)
        font = m.group(1).strip().lower() if m else self.stack[-1]
        # var(--font-display) 也算标题字体
        if "var(--font-display)" in font:
            font = DISPLAY
        self.stack.append(font)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
            return
        if tag in ("br", "img", "meta", "link", "input", "hr", "source"):
            return
        if len(self.stack) > 1:
            self.stack.pop()

    def handle_data(self, data):
        if self.skip or DISPLAY not in self.stack[-1]:
            return
        for ch in data:
            if ch.isprintable() and not ch.isspace():
                self.chars.add(ch)


def every_char(src):
    """文件里出现过的所有可打印字符，脚本字面量也算。

    /ku/ 有一部分文字是 JS 在运行时生成的（SVG 里的标注），静态解析 DOM 拿不到，
    只能连脚本一起扫。多收几个字形，好过标题里蹦出一个宋体字。
    """
    import html as _html

    return {c for c in _html.unescape(src) if c.isprintable() and not c.isspace()}


def collect():
    """分两段收字，对应两个 woff2。

    core —— 主站 43 个页面标题里的字。这些页面是内联 style，逐标签跟踪 font-family
            的继承就能精确提取，量小，几乎每个页面都要用。
    ext  —— 只在 /ku/、/cycle/、/glueball/ 三个科普页出现的字。那三页是 class 驱动
            的，字体规则在 <style> 里，而且 /ku/ 还有 JS 生成的文字，静态解析跟不到，
            所以整页（连脚本）一起收。

    拆成两段是因为中文字库大：合成一个文件要 552 KB，每个访客都得吞下科普页那
    一千多个冷僻字。拆开之后 @font-face 各带各的 unicode-range，浏览器只下载本页
    真正用到的那段 —— 绝大多数人只会拿到 core。
    """
    pages = sorted(
        p
        for p in ROOT.rglob("*.html")
        if not {".agents", ".claude", ".design-chan", ".design-tiku-kanban"} & set(p.parts)
    )
    core = set(CHARS_EXTRA)
    ext = set()
    n_class = 0
    for p in pages:
        src = p.read_text(encoding="utf-8")
        styles = "\n".join(re.findall(r"<style\b.*?</style>", src, flags=re.S | re.I))
        # 判据：页面自己的样式里提到了标题字体。生成块（css:start…css:end）每页都有
        # --font-display，会把所有页面都误判成 class 驱动，所以先把它剪掉。
        own = re.sub(r"/\* css:start.*?/\* css:end \*/", "", styles, flags=re.S)
        if re.search(r"noto\s+serif\s+sc", own, re.I):
            # 整页收字之前先把生成块剪掉。那一段是 gen_css.py 内联进来的共享样式，
            # 里面给维护者写的中文注释一个字也不会显示在页面上，收进来白白撑大子集
            # （给 FAQ 图标补一段注释，ext 就凭空多了「展 盒 矩 绰」四个字）。
            ext |= every_char(re.sub(r"/\* css:start.*?/\* css:end \*/", "", src, flags=re.S))
            n_class += 1
        else:
            parser = DisplayText()
            parser.feed(src)
            core |= parser.chars
    ext -= core
    return core, ext, len(pages), n_class


def unicode_range(chars):
    """把字符集压成 CSS 的 unicode-range 写法（连续码位合并成区间）。"""
    pts = sorted(ord(c) for c in chars)
    out, start, prev = [], pts[0], pts[0]
    for cp in pts[1:] + [None]:
        if cp is not None and cp == prev + 1:
            prev = cp
            continue
        out.append(f"U+{start:X}" if start == prev else f"U+{start:X}-{prev:X}")
        if cp is not None:
            start = prev = cp
    return ",".join(out)


def subset(name, chars):
    """子集化成 woff2，文件名带内容哈希。

    加哈希是因为 _headers 给 /assets/fonts/* 配了 max-age=1年 + immutable。
    文件名固定的话，重新子集化之后已经缓存过的访客一年内都拿不到新字形 ——
    新文章标题里的生字会一直掉回宋体。名字随内容变，这个问题就没有了。
    """
    src = FONT_DIR / "src" / SRC_NAME
    if not src.exists():
        return None
    tmp = FONT_DIR / f".{name}.tmp.woff2"
    subprocess.run(
        [
            sys.executable, "-m", "fontTools.subset", str(src),
            f"--text={''.join(sorted(chars))}",
            "--flavor=woff2",
            f"--output-file={tmp}",
            "--layout-features=",       # 中文标题用不到连字与字形替换
            "--no-hinting",
            "--desubroutinize",
            "--drop-tables+=DSIG",
            "--name-IDs=1,2,3,4,6",
        ],
        check=True,
    )
    digest = hashlib.sha256(tmp.read_bytes()).hexdigest()[:8]
    out = FONT_DIR / f"noto-serif-sc-{name}.{digest}.woff2"
    # 同名同内容就不动，避免每次跑都产生无谓的 git 改动
    if out.exists():
        tmp.unlink()
    else:
        tmp.replace(out)
    # 清掉这一段的旧哈希版本
    for old in FONT_DIR.glob(f"noto-serif-sc-{name}.*.woff2"):
        if old != out:
            old.unlink()
    return out


def write_css(parts):
    lines = [
        "/* 方拓工作室 · 标题字体（唯一真源，由 scripts/gen_fonts.py 生成，勿手改）",
        " *",
        " * 可变字体，一个文件覆盖 wght 200–900。按 unicode-range 拆成两段：core 是主站",
        " * 标题用字，ext 只有三个科普页才用到的冷僻字 —— 浏览器只下载本页真正需要的那段。",
        " * 改完内容跑 gen_fonts.py 重新子集化，再跑 gen_css.py 内联进各页。",
        " */",
    ]
    for name, out, chars in parts:
        lines += [
            "@font-face {",
            "  font-family: 'Noto Serif SC';",
            "  font-style: normal;",
            "  font-weight: 200 900;",
            # swap：字体没到之前先用系统宋体显示，不留白。中文首屏不能等字体。
            "  font-display: swap;",
            f"  src: url('/assets/fonts/{out.name}') format('woff2-variations');",
            f"  unicode-range: {unicode_range(chars)};",
            "}",
        ]
    OUT_CSS.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    core, ext, n_pages, n_class = collect()
    print(f"扫了 {n_pages} 个页面（{n_class} 个 class 驱动的按整页收字）")
    print(f"  core {len(core)} 字（含 {len(set(CHARS_EXTRA))} 个余量字符） · ext {len(ext)} 字")

    parts = []
    for name, chars in (("core", core), ("ext", ext)):
        if not chars:
            continue
        out = subset(name, chars)
        if out is None:
            print(f"  跳过：缺 {(FONT_DIR / 'src' / SRC_NAME).relative_to(ROOT)}，下载地址见脚本顶部 SOURCE")
            print("字符集统计已完成，woff2 未改动。")
            return 0
        parts.append((name, out, chars))

    write_css(parts)
    total = 0
    for name, out, chars in parts:
        size = out.stat().st_size
        total += size
        print(f"  {out.relative_to(ROOT)}  {size / 1024:.1f} KB  ({len(chars)} 字)")
    print(f"合计 {total / 1024:.1f} KB，已写入 {OUT_CSS.relative_to(ROOT)}")
    print("接着跑 python3 scripts/gen_css.py 把 @font-face 内联进各页。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
