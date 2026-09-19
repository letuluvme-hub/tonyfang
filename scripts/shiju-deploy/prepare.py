#!/usr/bin/env python3
"""Lossless one-time import of the reviewed Shiju page; only site integration changes."""
from pathlib import Path
import base64, hashlib, html, json, lzma, re
ROOT = Path(__file__).resolve().parents[2]
STAGE = Path(__file__).resolve().parent
META = json.loads((STAGE / 'ready.json').read_text())
payload = ''.join((STAGE/'payload'/f'{i:02}.b64').read_text().strip() for i in range(META['parts']))
raw = lzma.decompress(base64.b64decode(payload, validate=True))
assert len(raw) == META['bytes'], 'Source byte count mismatch'
assert hashlib.sha256(raw).hexdigest() == META['sha256'], 'Reviewed source checksum mismatch'
src = raw.decode('utf-8')
data = json.JSONDecoder().raw_decode(src.split('window.SHIJU_DATA=', 1)[1])[0]
assert len(data) == 56 and len({a['id'] for a in data}) == 56

def once(text, old, new):
    assert text.count(old) == 1, f'Integration anchor missing or ambiguous: {old[:90]}'
    return text.replace(old, new, 1)

source_dir = ROOT/'scripts'/'shiju-source'
source_dir.mkdir(parents=True, exist_ok=True)
(source_dir/'reviewed-source.txt').write_bytes(raw)
(source_dir/'manifest.json').write_text(json.dumps(META, indent=2)+'\n')
meta = '''<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="canonical" href="https://fangtuo.top/yuwen/">
<meta property="og:url" content="https://fangtuo.top/yuwen/">
<meta property="og:title" content="拾句｜上海八年级语文">
<meta property="og:description" content="古诗文理解、提示背诵、逐字默写和错题复习。学习记录保存在本机。">
<meta name="shiju-release" content="reviewed-20260919">
'''
src = once(src, '</head>', meta+'</head>')
src = once(src, '<div class="topbar-right">', '<div class="topbar-right"><a class="site-return" href="/lianxi/">练习材料</a>')
css = '''
/* Host-site integration: use local system fonts, no new font downloads. */
.site-return{font:12px/1.5 var(--sans);white-space:nowrap;text-decoration:none;padding:6px 0}
.no-js-reader{max-width:900px;margin:0 auto;padding:24px;font-family:system-ui,sans-serif;overflow-wrap:anywhere}
.no-js-reader article{margin:28px 0;border-top:1px solid #ccd6ce;padding-top:20px}
.no-js-reader p{margin:12px 0}
@media(max-width:380px){.topbar-right{gap:5px}.topbar{padding:0 12px}.site-return{font-size:11px}}
'''
src = once(src, '</style>', css+'</style>')
items = []
for a in data:
    title = html.escape(a['title']); author = html.escape(a['author'])
    text = ''.join('<p>'+html.escape(l['text'])+'</p><p class="muted">'+html.escape(l.get('meaning',''))+'</p>' for l in a['lines'])
    if not text:
        text = '<p>本篇是理解卡。启用 JavaScript 后可以阅读讲解，并粘贴老师指定的背诵段落。</p>'
    items.append(f'<article id="text-{html.escape(a["id"])}"><h2>{title}</h2><p>{author}</p>{text}</article>')
fallback = '<noscript><main class="no-js-reader"><a href="/lianxi/">返回练习材料</a><h1>拾句 · 上海八年级语文</h1><p>当前显示静态阅读版。启用 JavaScript 后可以使用背诵提示、默写批改、错题本和学习备份。篇目与字形请以学校使用的课本为准。</p>'+''.join(items)+'</main></noscript>'
src, count = re.subn(r'<noscript>.*?</noscript>', lambda _:fallback, src, count=1, flags=re.S)
assert count == 1
out = ROOT/'yuwen';out.mkdir(exist_ok=True)
(out/'index.html').write_text(src, encoding='utf-8')
entry = '''
<!-- shiju-entry:start -->
<aside id="shiju-entry" aria-label="八年级语文学习" style="margin:22px 0;padding:20px;border:1px solid #d8e3db;border-radius:12px;background:#edf3ec;font-family:system-ui,-apple-system,'Microsoft YaHei',sans-serif;box-sizing:border-box;max-width:100%;overflow-wrap:anywhere">
<a href="/yuwen/" style="display:block;font-family:system-ui,-apple-system,'Microsoft YaHei',sans-serif;color:#245447;text-decoration:none;font-size:20px;line-height:1.5;font-weight:600">八年级语文 · 拾句</a>
<p style="margin:9px 0 14px;font-size:14px;line-height:1.8;color:#526157">古诗文理解、提示背诵、逐字默写与错题复习。可以加入老师指定的背诵段落。</p>
<a href="/yuwen/" style="display:inline-block;padding:9px 14px;border-radius:7px;background:#2b6658;color:#fff;font-size:14px;line-height:1.5;text-decoration:none">开始语文学习 →</a>
</aside>
<!-- shiju-entry:end -->
'''
for path in ['index.html', 'lianxi/index.html']:
    p = ROOT/path; content = p.read_text()
    if '<!-- shiju-entry:start -->' in content:
        content = re.sub(r'\n?<!-- shiju-entry:start -->.*?<!-- shiju-entry:end -->\n?', '\n', content, flags=re.S)
    if path == 'index.html':
        content = once(content, '<!-- practice:end -->', '<!-- practice:end -->'+entry)
    else:
        main = re.search(r'<main\b[^>]*>', content)
        assert main, 'Practice hub main element missing'
        heading = re.search(r'</h1\s*>', content[main.end():], re.I)
        at = main.end()+heading.end() if heading else main.end()
        content = content[:at]+entry+content[at:]
    p.write_text(content)
p = ROOT/'scripts/gen_sitemap.py'; content = p.read_text()
if '"yuwen/index.html"' not in content and "'yuwen/index.html'" not in content:
    m = re.search(r'^\s*\([\"\']lianxi/index\.html[\"\'][^\n]*\n', content, re.M)
    assert m, 'Sitemap registration anchor missing'
    content = content[:m.end()]+'    ("yuwen/index.html", "/yuwen/", "weekly", "0.8"),\n'+content[m.end():]
    p.write_text(content)
(ROOT/'docs').mkdir(exist_ok=True)
(ROOT/'docs/shiju-deployment.md').write_text('''# 拾句：八年级语文学习

入口：`/yuwen/`，页面源码：`yuwen/index.html`。首页的练习栏目、`/lianxi/` 练习材料页均提供入口。没有修改原有题库数量，也没有替换其他学科内容。

## 版本与内容

基于已复查的单文件 HTML（240917 字节）。原稿 SHA-256：`'''+META['sha256']+'''`。原稿保留于 `scripts/shiju-source/reviewed-source.txt`，便于核对；发布页只增加站内返回链接、SEO 元信息和无脚本阅读版。

内置 56 篇：17 篇文言文、31 篇古诗词、8 篇重点文章。部分现代文只有理解卡，背诵段落应从学校课本粘贴。本站是学习练习库，不是学校统一必背清单。

## 学习记录

沿用 `shiju.grade8.v1` 本地存储键，不上传默写内容，不自动跨设备同步。从本地 HTML 转到网站时，请先在旧文件导出备份，再在网站的“设置与资料”导入。未提交的默写草稿只在本次打开期间保留。

## 维护与检验

日常修改 `yuwen/index.html` 后运行 `python scripts/gen_sitemap.py` 和 `python scripts/check_font_coverage.py`。新增入口放在 `practice:end` 之后，不会被练习材料生成器覆盖。语文页面使用系统字体，不依赖站点标题字体子集。

部署冒烟测试见 `scripts/test_shiju_deploy.py`，结果见 `docs/shiju-tests.json`。测试使用 HTTP 服务和 Chromium 原生 localStorage；不把其他浏览器或真实手机描述为已测试。
''', encoding='utf-8')
print('Reviewed source checksum verified; 56 lessons integrated at /yuwen/.')
