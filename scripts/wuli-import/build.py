#!/usr/bin/env python3
"""Materialize the reviewed attachment; never change its course data or app script."""
import base64
import hashlib
import html
import json
import lzma
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
manifest = json.loads((HERE / 'manifest.json').read_text())
parts = []
for i, expected in enumerate(manifest['parts']):
    data = (HERE / f'part{i:02d}.b64').read_bytes()
    actual = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
    assert actual == expected, f'Corrupted source part {i}: {actual}'
    parts.append(data)
source = lzma.decompress(base64.b64decode(b''.join(parts), validate=True))
assert len(source) == manifest['bytes']
assert hashlib.sha256(source).hexdigest() == manifest['sha256']
text = source.decode('utf-8')
DATA, _ = json.JSONDecoder().raw_decode(text.split('const DATA = ', 1)[1])
assert len(DATA['lessons']) == 20 and len(DATA['questions']) == 160
app_script = re.search(r'<script>(.*?)</script>', text, re.S).group(1)
assert "const KEY='sh_physics_studio_v1'" in text
out = ROOT / 'wuli'
assert not out.exists(), '/wuli/ already exists: stop rather than overwrite'
out.mkdir()
meta = ('<link rel="canonical" href="https://fangtuo.top/wuli/">'
        '<meta name="physics-source-sha256" content="' + manifest['sha256'] + '">')
text = text.replace('<title>', meta + '<title>', 1)
anchor = '<div class="nav-label">'
assert anchor in text
links = ('<div class="site-links" style="display:flex;flex-wrap:wrap;gap:12px;padding:0 12px 14px;font-size:12px">'
         '<a href="/">全站首页</a><a href="/lianxi/">其他练习</a>'
         '<a href="/wuli/notes">只读讲义</a></div>')
text = text.replace(anchor, links + anchor, 1)
fallback = ('<noscript><style>.sidebar,.topbar,.mob-overlay{display:none!important}'
            '.shell{margin-left:0!important}</style><section style="max-width:760px;margin:32px auto;padding:20px">'
            '<h1>物理有迹 · 八年级物理学习</h1><p>20课知识讲解与分步例题。'
            '互动练习需要启用 JavaScript；也可以直接阅读不需要脚本的完整讲义。</p>'
            '<p><a href="/wuli/notes">阅读20课讲义</a> · <a href="/">全站首页</a></p>'
            '<h2>从测量开始</h2><p>先辨认量程与分度值，再读起点和终点的示数。'
            '长度等于两次示数之差，记录结果时不要漏写单位。</p></section></noscript>')
text, count = re.subn(r'<noscript>.*?</noscript>', lambda m: fallback, text, count=1, flags=re.S)
assert count == 1
assert re.search(r'<script>(.*?)</script>', text, re.S).group(1) == app_script
(out / 'index.html').write_text(text, encoding='utf-8')
Path('/tmp/wuli-app.js').write_text(app_script, encoding='utf-8')
esc = lambda value: html.escape(str(value))
notes = ['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">',
 '<meta name="viewport" content="width=device-width,initial-scale=1">',
 '<title>物理有迹 · 20课只读讲义</title><link rel="canonical" href="https://fangtuo.top/wuli/notes">',
 '<meta name="description" content="八年级物理20课知识讲解与分步例题，可直接阅读或打印。">',
 '<style>*{box-sizing:border-box}body{margin:0;background:#f5f6f2;color:#182e32;font:16px/1.9 system-ui,-apple-system,"Microsoft YaHei",sans-serif}main{max-width:860px;margin:auto;padding:24px 20px}a{color:#27654f}nav{display:flex;flex-wrap:wrap;gap:8px 18px}section{background:white;padding:24px;margin:24px 0;border:1px solid #e2e8e2;border-radius:14px;overflow-wrap:anywhere}h1{font-size:28px}h2{font-size:23px}h3{font-size:18px}p{margin:10px 0}li{margin:5px 0}.formula{background:#eaf2e9;padding:12px}section{scroll-margin-top:16px}@media print{body{background:white}nav{display:none}section{border:0;padding:0;break-before:page}section:first-of-type{break-before:auto}}</style></head><body><main>',
 '<nav><a href="/wuli/">返回互动学习</a><a href="/">全站首页</a></nav>',
 '<h1>物理有迹 · 20课只读讲义</h1><p>前14课用于入门，后6课按学校进度选学。这里保留知识讲解与例题；分层练习、错题本和互动实验请到互动版使用。</p><nav aria-label="讲义目录">']
for lesson in DATA['lessons']:
    notes.append(f'<a href="#lesson-{lesson["id"]}">第{lesson["id"]}课</a>')
notes.append('</nav>')
for lesson in DATA['lessons']:
    notes.append(f'<section id="lesson-{lesson["id"]}"><h2>第{lesson["id"]}课 · {esc(lesson["title"])}</h2><p>{esc(lesson["brief"])}</p>')
    for title, body in lesson['cards']:
        notes.append(f'<h3>{esc(title)}</h3><p>{esc(body)}</p>')
    notes.append(f'<p class="formula">{esc(lesson["formula"])}</p><h3>分步例题</h3><p>{esc(lesson["example"])}</p><ol>')
    notes.extend('<li>' + esc(step) + '</li>' for step in lesson['steps'])
    notes.append('</ol><p><strong>' + esc(lesson['answer']) + '</strong></p><p>容易出错：' + esc(lesson['pitfall']) + '</p></section>')
notes.append('<p><a href="/wuli/">进入互动学习与练习</a></p></main></body></html>')
(out / 'notes.html').write_text('\n'.join(notes), encoding='utf-8')
index = ROOT / 'index.html'
home = index.read_text(encoding='utf-8')
assert 'id="wuli-entry"' not in home
assert home.count('<!-- practice:start') == 1
card = '''<a id="wuli-entry" href="/wuli/" style="display:block;margin:0 0 18px;padding:18px 20px;border:1px solid var(--line,#e2e8e2);border-radius:12px;background:var(--paper,#fff);color:inherit;text-decoration:none;font-family:system-ui,-apple-system,'Microsoft YaHei',sans-serif;overflow-wrap:anywhere">
  <strong style="display:block;font-size:18px;margin-bottom:6px">八年级物理 · 从入门开始</strong>
  <span style="display:block;font-size:13px;line-height:1.8">先读知识、跟做例题，再做分层练习。20课讲解，160道题，6个互动实验，支持错题复习和学习记录备份。</span>
  <span style="display:block;margin-top:10px;font-size:13px;color:var(--accent,#27654f)">打开物理学习网页 →</span>
</a>
  '''
index.write_text(home.replace('<!-- practice:start', card + '<!-- practice:start', 1), encoding='utf-8')
sitemap = ROOT / 'scripts/gen_sitemap.py'
code = sitemap.read_text(encoding='utf-8')
assert '"/wuli/"' not in code and "'/wuli/'" not in code
assert code.count('PAGES = [') == 1
code = code.replace('PAGES = [', 'PAGES = [\n    ("wuli/index.html", "/wuli/", "monthly", "0.8"),\n    ("wuli/notes.html", "/wuli/notes", "monthly", "0.6"),', 1)
sitemap.write_text(code, encoding='utf-8')
print('SOURCE VERIFIED:', manifest['sha256'])
print('APP SCRIPT UNCHANGED:', hashlib.sha256(app_script.encode()).hexdigest())
print('COUNTS:', len(DATA['lessons']), 'lessons;', len(DATA['questions']), 'questions')
print('GENERATED:', len(text.encode()), 'bytes interactive HTML')
