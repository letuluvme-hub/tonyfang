"""Bundle the v5 teaching layer into the existing offline HTML without changing source data."""
from pathlib import Path
import re
import json
import html as html_module

root = Path(__file__).resolve().parent
path = root / 'index.html'
html = path.read_text()
curriculum = json.loads((root / 'clarity-curriculum.json').read_text())
tasks = json.loads((root / 'clarity-practical.json').read_text())
payload = json.loads(re.search(r'<script id="payload" type="application/json">(.*?)</script>', html, re.S)[1])
assert len(curriculum) == 26 and all(len(v) == 4 for v in curriculum.values())
assert set(curriculum) == {l['id'] for l in payload['lessons']}
for kind, filename, anchor in [('style', 'clarity-v5.css', '</head>'), ('code', 'clarity-v5.js', "window.addEventListener('hashchange',route);")]:
    content = (root / filename).read_text().strip()
    if kind == 'style':
        content += '\n' + (root / 'quality-v5.1.css').read_text().strip()
    if kind == 'code':
        content = 'const CLARITY_GUIDES=' + json.dumps(curriculum, ensure_ascii=False) + ';\nconst TASK_GUIDES=' + json.dumps(tasks, ensure_ascii=False) + ';\n' + content
    start, end = f'/* clarity-v5-{kind}:start */', f'/* clarity-v5-{kind}:end */'
    block = start + '\n' + content + '\n' + end
    if start in html:
        html = re.sub(re.escape(start) + r'[\s\S]*?' + re.escape(end), lambda m: block, html)
    else:
        if kind == 'style': block = '<style>\n' + block + '\n</style>\n'
        html = html.replace(anchor, block + '\n' + anchor, 1)
html = re.sub(r'<meta name="study-content-version" content="[^"]+">', '<meta name="study-content-version" content="5.1-quality-20261003">', html)
if 'class="v51-skip"' not in html:
    html = html.replace('<body>', '<body>\n<a class="v51-skip" href="#main">跳到学习内容</a>', 1)
html = html.replace('<main class="main" id="main">', '<main class="main" id="main" tabindex="-1">')
html = html.replace('人工智能训练师三级 · 六阶段学习与实操', '人工智能训练师三级 · 理论学清楚，实操做出来')
escape = html_module.escape
fallback = '<!-- clarity-static:start --><noscript><style>.app-shell,.v51-skip{display:none}</style><main class="v5-static"><h1>人工智能训练师三级</h1><p>当前浏览器未启用 JavaScript。可阅读下面的要点和例子；启用 JavaScript 后可以做题和保存进度。</p><h2>理论课程</h2>'
for lesson_id, sections in curriculum.items():
    lesson = next(l for l in payload['lessons'] if l['id'] == lesson_id)
    fallback += '<details><summary>' + escape(lesson['title']) + '</summary>'
    for i, guide in enumerate(sections):
        fallback += '<h3>' + escape(lesson['extension']['sections'][i]['title']) + '</h3><p>' + escape(guide['core']) + '</p><p>' + escape(guide['try']) + '</p><p>' + escape(guide['check']) + '</p>'
    fallback += '</details>'
fallback += '<h2>实操材料</h2><a href="./practice-pack-v3.2.zip" download>下载六套教学实训包</a><p>完整解压后，先读 README.md，按对应 Notebook 逐格运行。</p>'
for task_id, task in tasks.items():
    fallback += '<h3>' + escape(task_id + ' ' + task['summary']) + '</h3><p>' + escape(task['check']) + '</p>'
fallback += '</main></noscript><!-- clarity-static:end -->'
if '<!-- clarity-static:start -->' in html:
    html = re.sub(r'<!-- clarity-static:start -->[\s\S]*?<!-- clarity-static:end -->', lambda m: fallback, html)
else:
    html = html.replace('<body>', '<body>\n' + fallback, 1)
path.write_text(html)
print('Bundled clarity-v5 into ai-trainer/index.html')
