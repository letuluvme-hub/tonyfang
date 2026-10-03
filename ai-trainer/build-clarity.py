"""Bundle the teaching layers into the offline HTML without changing original source data."""
from pathlib import Path
import re
import json
import html as html_module

root = Path(__file__).resolve().parent
path = root / 'index.html'
html = path.read_text()
curriculum = json.loads((root / 'clarity-curriculum.json').read_text())
tasks = json.loads((root / 'clarity-practical.json').read_text())
readers = json.loads((root / 'clarity-case-readers.json').read_text())
payload = json.loads(re.search(r'<script id="payload" type="application/json">(.*?)</script>', html, re.S)[1])
assert len(curriculum) == 26 and all(len(v) == 4 for v in curriculum.values())
assert set(curriculum) == {l['id'] for l in payload['lessons']}
for kind, filename, anchor in [('style', 'clarity-v5.css', '</head>'), ('code', 'clarity-v5.js', "window.addEventListener('hashchange',route);")]:
    content = (root / filename).read_text().strip()
    if kind == 'style':
        content += '\n' + (root / 'quality-v5.1.css').read_text().strip()
        content += '\n' + (root / 'clarity-v6.css').read_text().strip()
    if kind == 'code':
        content = 'const CLARITY_GUIDES=' + json.dumps(curriculum, ensure_ascii=False) + ';\nconst TASK_GUIDES=' + json.dumps(tasks, ensure_ascii=False) + ';\nconst CASE_READERS=' + json.dumps(readers, ensure_ascii=False) + ';\n' + content + '\n' + (root / 'clarity-v6.js').read_text().strip()
    start, end = f'/* clarity-v5-{kind}:start */', f'/* clarity-v5-{kind}:end */'
    block = start + '\n' + content + '\n' + end
    if start in html:
        html = re.sub(re.escape(start) + r'[\s\S]*?' + re.escape(end), lambda m: block, html)
    else:
        if kind == 'style': block = '<style>\n' + block + '\n</style>\n'
        html = html.replace(anchor, block + '\n' + anchor, 1)
html = re.sub(r'<meta name="study-content-version" content="[^"]+">', '<meta name="study-content-version" content="6.0-background-20261003">', html)
if 'class="v51-skip"' not in html:
    html = html.replace('<body>', '<body>\n<a class="v51-skip" href="#main">跳到学习内容</a>', 1)
html = html.replace('<main class="main" id="main">', '<main class="main" id="main" tabindex="-1">')
html = html.replace('人工智能训练师三级 · 六阶段学习与实操', '人工智能训练师三级 · 理论学清楚，实操做出来')
escape = html_module.escape
fallback = '<!-- clarity-static:start --><noscript><style>.app-shell,.v51-skip{display:none}</style><main class="v5-static"><h1>人工智能训练师三级</h1><p>当前浏览器未启用 JavaScript。下面保留背景、术语和完整示例。启用 JavaScript 后可以做题和保存进度。</p><h2>理论课程</h2>'
for lesson_id, sections in curriculum.items():
    lesson = next(l for l in payload['lessons'] if l['id'] == lesson_id)
    fallback += '<details><summary>' + escape(lesson['title']) + '</summary>'
    for i, guide in enumerate(sections):
        example = guide['example']
        fallback += '<h3>' + escape(lesson['extension']['sections'][i]['title']) + '</h3><p>' + escape(guide['background']) + '</p><dl>'
        fallback += ''.join('<dt>' + escape(t) + '</dt><dd>' + escape(d) + '</dd>' for t, d in guide['terms']) + '</dl>'
        fallback += '<h4>完整教学示例</h4><p>' + escape(example['given']) + '</p><ol>' + ''.join('<li>' + escape(x) + '</li>' for x in example['steps']) + '</ol><p>' + escape(example['result']) + '</p>'
        fallback += ''.join('<p>' + escape(x) + '</p>' for x in guide.get('codeNotes', []))
    fallback += '</details>'
fallback += '<h2>实操材料</h2><a href="./practice-pack-v3.2.zip" download>下载六套教学实训包</a><p>完整解压后，先读 README.md，按对应 Notebook 逐格运行。</p>'
for task_id, task in tasks.items():
    fallback += '<details><summary>' + escape(task_id + ' ' + task['summary']) + '</summary><p>' + escape(task['background']) + '</p>'
    for step in task['steps']:
        x = step['example']
        fallback += '<h4>' + escape(step['title']) + '</h4><p>' + escape(step['why']) + '</p><p>' + escape(x['given']) + '</p><ol>' + ''.join('<li>' + escape(v) + '</li>' for v in x['steps']) + '</ol><p>' + escape(x['result']) + '</p><p>' + escape(step['expect']) + '</p>'
    fallback += '</details>'
fallback += '</main></noscript><!-- clarity-static:end -->'
if '<!-- clarity-static:start -->' in html:
    html = re.sub(r'<!-- clarity-static:start -->[\s\S]*?<!-- clarity-static:end -->', lambda m: fallback, html)
else:
    html = html.replace('<body>', '<body>\n' + fallback, 1)
path.write_text(html)
print('Bundled v6 teaching into ai-trainer/index.html')
