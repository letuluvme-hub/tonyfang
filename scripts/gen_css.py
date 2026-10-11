#!/usr/bin/env python3
"""把共享样式内联进每个页面的 <style> 块。

真源是两份文件，改完跑这一条：

    python3 scripts/gen_css.py

  assets/tokens.css   设计 token（:root 变量）。全部 46 个页面都要。
  assets/fonts.css    自托管标题字体的 @font-face（由 gen_fonts.py 生成）。除要自包含的
                      页面外都要，见下面的 SELF_CONTAINED。
  assets/base.css     基础样式、语义标签、焦点环、动效偏好、数字对齐。全部页面都要。
  assets/shell.css    .shell 版心与断点。只给用 .shell 外壳的页面。
  assets/practice.css 生词卡、生词表、例题解答块。只给 lianxi/ 下的练习页。

写入位置在页面 <style> 块里的 css:start / css:end 之间，这段勿手改。标记之外的
规则是各页专属的（首页的 pulse-cta、博客的 .chip/.post-card 等），脚本不碰。

为什么内联而不是外链：全站用内联 style 属性，颜色写成 var(--color-*)。token 走
外链的话，请求一旦失败所有颜色同时失效，整页变白底黑字。内联没有这个失败模式。
详见 assets/tokens.css 顶部。

/cycle/、/glueball/、/ku/ 三个科普页有自己的深色 :root 和版心体系，所以不注入
shell.css。但 base.css 它们照样要 —— 无障碍规则跟版心无关。这两份原本是一个
文件，只发给 .shell 页面，结果那三页既没有焦点环也没有动效偏好。
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
START = "/* css:start 由 scripts/gen_css.py 生成，勿手改 —— 改 assets/tokens.css 或 assets/base.css */"
END = "/* css:end */"

# 迁移到 base.css 之前，这些规则散在各页 <style> 里。留着会和共享块重复，
# 每次跑都清一遍（已经清干净的页面是空操作）。
LEGACY = [
    "html{scroll-behavior:smooth;}",
    "body{margin:0;background:var(--color-canvas);-webkit-font-smoothing:antialiased;"
    "-webkit-text-size-adjust:100%;text-size-adjust:100%;}",
    "a{color:var(--color-ink);text-decoration:none;}",
    "a{text-decoration:none;}",
    "a:hover{color:var(--color-brand);}",
    "@media(min-width:480px){body{padding:0;}body>div:first-of-type{min-height:100vh;"
    "box-shadow:0 12px 48px rgba(38,37,31,0.14);}}",
    "@media(min-width:480px){body{padding:0;}body>div:first-of-type{"
    "box-shadow:0 12px 48px rgba(38,37,31,0.14);}}",
]

# 要自包含的页面，不注入 @font-face。标题字体是自托管的 woff2，@font-face 里写的是
# /assets/fonts/... 这样的绝对路径；这些页面会被单独发出去（发成 Artifact、或者扔到
# 别的静态托管），那个路径在那边不存在，浏览器白发两个 404，标题再静默掉回宋体。
# 与其发一次注定失败的请求，不如一开始就走 'Songti SC','SimSun',serif 兜底。
# 缘由见 scripts/gen_demo.py 开头「不外链字体」那句。
SELF_CONTAINED = {"demo/index.html"}

# 自带整套样式、不注入共享块的页面（前缀匹配，目录以 / 结尾）
OWN_STYLESHEET = (
    "daoyou/study/index.html",
    "zuowen/",          # 作文：题型地图、引导页、手册、范文逐篇讲（gen_fanwen.py 生成）
    "wuli/",            # 物理有迹
    "yuwen/",           # 语文古诗文
    "huaxue/",
    "ai-trainer/",
    "cv/",
    "erlang-c/",        # Erlang C 坐席计算器，跟 cv/ 同一套配色
)

# 原来外链的桌面样式表，规则已并入 base.css
LEGACY_LINK = '<link rel="stylesheet" href="/assets/desktop.css">\n'

# 原来外链的 Google Fonts。国内基本不通，字体已改自托管（见 gen_fonts.py）。
LEGACY_FONT = re.compile(
    r'[ \t]*<(?:link|noscript)[^>]*fonts\.(?:googleapis|gstatic)\.com.*?(?:</noscript>|>)\n?',
    re.S,
)


def strip_header(css):
    """去掉源文件顶部给维护者看的大段注释，不必发 43 份。"""
    return re.sub(r"\A\s*/\*.*?\*/\s*", "", css, count=1, flags=re.DOTALL).strip()


def build_block(tokens, fonts, base, shell, practice, tabbar, with_shell, with_practice, with_fonts, with_tabbar):
    parts = [START, tokens] + ([fonts] if with_fonts else []) + [base]
    if with_shell:
        parts.append(shell)
    if with_practice:
        parts.append(practice)
    if with_tabbar:
        parts.append(tabbar)
    parts.append(END)
    return "\n".join(parts)


def say(msg):
    """打印，管道断了就算了。生成工作已经做完，不该因为 head 截断而中断。"""
    try:
        print(msg)
        sys.stdout.flush()
    except (BrokenPipeError, ValueError, OSError):
        pass


def main():
    tokens = strip_header((ROOT / "assets" / "tokens.css").read_text(encoding="utf-8"))
    base = strip_header((ROOT / "assets" / "base.css").read_text(encoding="utf-8"))
    shell = strip_header((ROOT / "assets" / "shell.css").read_text(encoding="utf-8"))
    practice = strip_header((ROOT / "assets" / "practice.css").read_text(encoding="utf-8"))
    tabbar = strip_header((ROOT / "assets" / "tabbar.css").read_text(encoding="utf-8"))
    fonts_path = ROOT / "assets" / "fonts.css"
    fonts = strip_header(fonts_path.read_text(encoding="utf-8")) if fonts_path.exists() else ""

    files = sorted(
        p
        for p in ROOT.rglob("*.html")
        if not {".agents", ".claude", ".design-chan", ".design-tiku-kanban",
                ".design-home-app", ".design-daoyou"} & set(p.parts)
    )

    # 这些页面自带整套样式（自己的 :root、版心和配色），从来没注入过共享块。
    # 注入进去会被全站 token 和 base.css 覆盖，字体外链也会被 LEGACY_LINK 清掉。
    # 2026-10-03 跑 gen_practice.py 连带本脚本，一次改坏了下面二十多个页面，
    # 所以按目录挡掉。新加一个自带样式的页面或目录，记得登记在这里。
    files = [p for p in files if not p.relative_to(ROOT).as_posix().startswith(OWN_STYLESHEET)]

    report = []
    written = skipped = 0
    problems = []
    for path in files:
        text = original = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT)

        if "<style>" not in text:
            problems.append(f"{rel}：没有 <style> 块，跳过")
            continue

        # .shell 外壳的页面才需要 shell.css（版心与断点）；base.css 人人有份
        # 认 class 列表里的 shell，不是认字面量 'class="shell"'：首页 2026-08-21
        # 起写成 class="shell shell-tabbed"（底部标签栏要给正文垫出高度），
        # 字面量比对当场判它不需要 shell.css，整页版心和断点一起消失，
        # 而脚本照样打印「写入成功」。\b 挡住 shell-tabbed 这类前缀撞名。
        with_shell = re.search(r'class="[^"]*\bshell\b', text) is not None
        # 生词卡、词表、解答块只有练习页用得上，不发给其余四十多个页面
        with_practice = rel.parts[0] == "lianxi"
        # 底部标签栏眼下只有首页有，跟 practice.css 一样按需发。
        # 判据认的是 .tabbar-inner 不是 .tabbar：/lianxitai/ 那个练习台原型自己
        # 就有一个 class="tabbar"（结构不一样，没有内层），按 .tabbar 判会把
        # 这份样式发过去，把它那条静态的 tab 条变成 position:fixed 且穿透点击。
        # 内层是本站这套标签栏独有的标记，原型没有。
        with_tabbar = re.search(r'class="[^"]*\btabbar-inner\b', text) is not None
        with_fonts = rel.as_posix() not in SELF_CONTAINED
        block = build_block(tokens, fonts, base, shell, practice, tabbar,
                            with_shell, with_practice, with_fonts, with_tabbar)

        if START in text:
            # 已有标记：整段换掉
            text = re.sub(
                re.escape(START) + r".*?" + re.escape(END),
                lambda _: block,
                text,
                count=1,
                flags=re.DOTALL,
            )
        else:
            # 首次注入：放在 <style> 开头，页面专属规则留在后面
            text = text.replace("<style>", "<style>\n" + block, 1)

        # 历史遗留清理。放在分支外面每次都跑 —— 只在首次注入时清的话，页面已经有
        # 标记之后再新增的清理项（比如后来才改自托管的字体外链）就永远轮不到执行。
        for rule in LEGACY:
            text = text.replace(rule + "\n", "").replace(rule, "")
        text = text.replace(LEGACY_LINK, "")
        text = LEGACY_FONT.sub("", text)

        # 清理连续空行
        text = re.sub(r"\n{3,}", "\n\n", text)

        if text != original:
            path.write_text(text, encoding="utf-8")
            written += 1
            tag = "+shell" if with_shell else "base only"
            if with_tabbar:
                tag += " +tabbar"
            if with_practice:
                tag += " +practice"
            report.append(f"  {str(rel):50} {tag}")
        else:
            skipped += 1

    # 攒着最后一起打。边写盘边打的话，命令行上一个 `| head` 会在循环中间把进程
    # SIGPIPE 掉，剩下的页面就没注入样式，退出码看着还像正常。2026-08-22 栽过一次。
    for line in report:
        say(line)
    say(f"\n写入 {written} 个页面，{skipped} 个无变化")

    # 自查
    stale = [
        str(p.relative_to(ROOT))
        for p in files
        if "var(--color-" in p.read_text(encoding="utf-8")
        and START not in p.read_text(encoding="utf-8")
    ]
    if stale:
        problems.append("这些页面用了 var(--color-*) 但没有 token 块：" + ", ".join(stale))

    if (ROOT / "assets" / "desktop.css").exists():
        problems.append("assets/desktop.css 还在，规则已并入 base.css，可以删了")

    # <meta> 的 content 不是 CSS，var() 在那里不求值，会被浏览器当无效值丢掉。
    # theme-color 写成 var(--color-paper) 的话手机地址栏就没有主题色了 ——
    # 全站色值迁移时正是这么误伤过一次，留个自查免得再犯。
    for path in files:
        for m in re.finditer(r"<meta[^>]*content=\"[^\"]*var\(--[^\"]*\"", path.read_text(encoding="utf-8")):
            problems.append(
                f"{path.relative_to(ROOT)}：<meta> 里出现 var()，meta 不解析 CSS，"
                f"要写成具体色值 —— {m.group(0)[:70]}"
            )

    if problems:
        say("\n有问题：")
        for p in problems:
            say("  · " + p)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
