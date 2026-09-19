#!/usr/bin/env python3
"""One-time checksum-verified import. Removed after the HTML is committed."""
from pathlib import Path
import base64
import hashlib
import json
import lzma
import re

SOURCE_SHA = 'b84b2e957d81970a8d80501a8c70d877dfc687cf80e222a24380479e9f98739b'
CARD = '''  <!-- chemistry-studio:entry; outside the generated practice block -->
  <a href="/huaxue/" data-cta="chemistry-studio" style="display:block;margin:0 0 14px;padding:15px 17px;border:1px solid var(--color-border-2);border-radius:12px;background:var(--color-white);text-decoration:none;font-family:var(--font-sans, sans-serif);">
    <strong style="display:block;font-size:15px;line-height:1.6;color:var(--color-ink);">上海中考化学学习站 →</strong>
    <span style="display:block;margin-top:4px;font-size:12px;line-height:1.8;color:var(--color-muted);">适合八年级预习巩固，12 个专题、144 道详解练习，含起点诊断和互动实验。</span>
  </a>
'''

def prepare_html(original):
    assert hashlib.sha256(original).hexdigest() == SOURCE_SHA, 'Source checksum mismatch'
    text = original.decode('utf-8')
    match = re.search(r'<script id="app-data" type="application/json">(.*?)</script>', text, re.S)
    assert match, 'Missing embedded question data'
    data = json.loads(match.group(1))
    assert data['version'] == '1.1.0'
    assert len(data['chapters']) == 12 and len(data['questions']) == 144
    assert len({q['id'] for q in data['questions']}) == 144
    assert sum(q['type'] != 'short' for q in data['questions']) == 129
    assert "const KEY='chemistry-studio-sh-v1';" in text
    head = '<link rel="canonical" href="https://fangtuo.top/huaxue/">\n<link rel="icon" href="/favicon.ico">\n<meta name="chemistry-release" content="1.1.0-reviewed-20260919">\n'
    assert text.count('</head>') == 1
    text = text.replace('</head>', head + '</head>', 1)
    back = '<a class="icon-btn" href="/" aria-label="返回全科学习首页" title="返回全科学习首页"><svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1Z"/></svg></a>'
    assert text.count('<div class="top-tools">') == 1
    text = text.replace('<div class="top-tools">', '<div class="top-tools">' + back, 1)
    fallback = '<noscript><article class="card lesson-main"><h1>上海中考化学学习站</h1><p>答题、测验和学习记录需要启用 JavaScript。下方可直接阅读各专题的知识讲解。</p>'
    for c in data['chapters']:
        fallback += '<section class="lesson-section"><h2>' + str(c['id']) + '. ' + c['title'] + '</h2>'
        for section in c['sections']:
            fallback += '<h3>' + section['title'] + '</h3>' + section['body']
        fallback += '</section>'
    fallback += '<p><a href="/">返回全科学习首页</a></p></article></noscript>'
    main = '<main class="main" id="main" tabindex="-1"></main>'
    assert text.count(main) == 1
    text = text.replace(main, '<main class="main" id="main" tabindex="-1">' + fallback + '</main>', 1)
    assert json.loads(re.search(r'<script id="app-data" type="application/json">(.*?)</script>', text, re.S).group(1)) == data
    scripts = re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>', text, re.S)
    js = [s for s in scripts if s.lstrip().startswith("'use strict';")]
    assert len(js) == 1
    Path('/tmp/chemistry-inline.js').write_text(js[0], encoding='utf-8')
    return text, data

def main():
    root = Path(__file__).resolve().parents[1]
    transport = root / '.deploy-chemistry'
    manifest = json.loads((transport / 'ready.json').read_text())
    assert manifest['source_sha256'] == SOURCE_SHA
    chunks = []
    for part in manifest['parts']:
        assert re.fullmatch(r'part-\d\d\.txt', part['name'])
        chunk = (transport / part['name']).read_bytes()
        assert len(chunk) == part['bytes'], part['name'] + ': size mismatch'
        assert hashlib.sha256(chunk).hexdigest() == part['sha256'], part['name'] + ': checksum mismatch'
        chunks.append(chunk)
    original = lzma.decompress(base64.b64decode(b''.join(chunks), validate=True))
    assert len(original) == manifest['source_bytes']
    text, data = prepare_html(original)
    out = root / 'huaxue'
    assert not (out / 'index.html').exists(), 'Refusing to overwrite an existing chemistry page'
    out.mkdir(exist_ok=True)
    (out / 'index.html').write_text(text, encoding='utf-8')
    release = {'version': data['version'], 'source_sha256': SOURCE_SHA, 'published_sha256': hashlib.sha256(text.encode()).hexdigest(), 'chapters': 12, 'questions': 144, 'auto_graded': 129, 'self_assessed': 15, 'local_storage_key': 'chemistry-studio-sh-v1', 'url': 'https://fangtuo.top/huaxue/'}
    (out / 'release.json').write_text(json.dumps(release, indent=2) + '\n')
    (out / 'README.md').write_text('''# 上海中考化学学习站

线上入口为 https://fangtuo.top/huaxue/ 。

本页来自用户确认的复核修订版 v1.1（内容版本 1.1.0），包含 12 个专题、24 道例题、144 道练习。129 道自动判分，15 道简答自评。题库、样式和脚本全部内嵌，不依赖在线题库服务。

部署仅添加 canonical、站点图标、返回首页入口，以及关闭 JavaScript 时可阅读的知识讲解；原有题干、答案、解析和判分代码保持不变。原文件 SHA-256 和发布文件 SHA-256 见 release.json。

学习记录使用当前浏览器的 localStorage，键名为 `chemistry-studio-sh-v1`，与原复核版相同。下载文件与 HTTPS 网页不是同一存储来源；从本地版迁移时，先在旧版导出 JSON，再在网页版的使用说明里导入。不自动同步到站点的其他学科看板，也不向服务器上传作答记录。

首页入口在 `practice:start` 标记之前，不会被练习材料生成脚本覆盖。固定页登记在 `scripts/gen_sitemap.py` 的 PAGES 中。修改固定页面后运行 `python3 scripts/gen_sitemap.py`。
''', encoding='utf-8')
    home_path = root / 'index.html'
    home = home_path.read_text(encoding='utf-8')
    marker = '  <!-- practice:start 由 scripts/gen_practice.py 生成，勿手改 -->'
    assert home.count(marker) == 1 and 'chemistry-studio:entry' not in home
    home_path.write_text(home.replace(marker, CARD + marker, 1), encoding='utf-8')
    site_path = root / 'scripts/gen_sitemap.py'
    site = site_path.read_text(encoding='utf-8')
    anchor = '    ("lianxi/index.html", "/lianxi/", "weekly", "0.9"),'
    assert site.count(anchor) == 1 and '"huaxue/index.html"' not in site
    site_path.write_text(site.replace(anchor, anchor + '\n    ("huaxue/index.html", "/huaxue/", "monthly", "0.8"),', 1), encoding='utf-8')
    print(json.dumps(release, indent=2))

if __name__ == '__main__':
    main()
