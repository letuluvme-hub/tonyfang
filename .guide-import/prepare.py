"""Import the byte-verified study attachment. Run only on the staging branch."""
from pathlib import Path
import base64, hashlib, html, json, lzma, re, sys

ROOT = Path.cwd()
parts = ROOT / '.guide-import' / 'parts'
order = [f'{i:02}.b64' for i in range(14)] + [f'{i}-{j}.b64' for i in (14,15) for j in range(3)] + ['16.b64']
raw = lzma.decompress(base64.b64decode(''.join((parts / n).read_text().strip() for n in order), validate=True))
expected = '831af085d8e904a3df983480030d73efb04ffd519e90d1079a67bf66791ff296'
assert len(raw) == 612460 and hashlib.sha256(raw).hexdigest() == expected, 'Attachment integrity check failed'
text = raw.decode('utf-8')
pattern = r'(<script id="app-data" type="application/json">)(.*?)(</script>)'
m = re.search(pattern, text, re.S)
assert m, 'Missing study data'
data = json.loads(m[2])
assert (len(data['lessons']), len(data['questions']), len(data['oral'])) == (55,577,44)
original_content = {k: data[k] for k in ('lessons','questions','oral')}
data['sources']['upload'] = {
    'title': '2026年全国导游资格考试笔试大纲（官方在线版）',
    'url': 'https://zwgk.mct.gov.cn/zfxxgkml/scgl/202607/t20260730_966721.html',
    'note': '文化和旅游部发布页，页面底部附笔试大纲PDF。讲义与练习仍保留扩充学习版内容。'
}
serialized = json.dumps(data, ensure_ascii=False, separators=(',',':')).replace('</','<\/')
text = text[:m.start(2)] + serialized + text[m.end(2):]
meta = '''<link rel="canonical" href="https://fangtuo.top/daoyou/study/">
<link rel="icon" href="/favicon.ico">
<meta property="og:title" content="上海英语导游备考2026 · 章节学习">
<meta property="og:url" content="https://fangtuo.top/daoyou/study/">
<meta property="og:description" content="55章讲义、577道配套练习和44张英语口述卡，完成本章练习后继续学习下一章。">
<meta name="guide-release" content="2026-r3-online-1">
<style>.study-home-link{white-space:nowrap}.study-static{max-width:920px;margin:24px auto;padding:24px;background:#fff}.study-static summary{font-size:18px}.study-static p{line-height:1.9}@media(max-width:380px){.top-actions{gap:5px}.top-actions .btn{padding:6px 7px}.topbar{padding-left:12px;padding-right:12px}.crumb{letter-spacing:0}.mobile-brand{font-size:13px}}</style>
'''
text = text.replace('</head>', meta + '</head>', 1)
needle = '<div class="top-actions">'
assert text.count(needle) == 1
text = text.replace(needle, needle + '<a class="btn secondary small study-home-link" href="/daoyou/">导游专区</a>', 1)
text = text.replace('离线学习 · 英语方向', '章节学习 · 英语方向')
e = html.escape
fallback = ['<noscript><style>.shell{display:none}</style><main class="study-static"><a href="/daoyou/">返回导游专区</a><h1>上海英语导游备考2026</h1><p>以下是55章讲义。启用JavaScript后可做题、查看解析并保存进度。</p>']
for lesson in data['lessons']:
    fallback.append('<details><summary>'+e(lesson['id']+' · '+lesson['title'])+'</summary>')
    fallback += ['<p>'+e(p)+'</p>' for p in lesson['paras']]
    for section in lesson['sections']:
        fallback.append('<h2>'+e(section['title'])+'</h2>')
        fallback += ['<p>'+e(p)+'</p>' for p in section['paragraphs']]
    fallback.append('</details>')
fallback.append('</main></noscript>')
text = text.replace('<body>', '<body>'+''.join(fallback), 1)
output = ROOT / 'daoyou/study/index.html'
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(text, encoding='utf-8')
check = json.loads(re.search(pattern, text, re.S)[2])
assert all(check[k] == v for k,v in original_content.items()), 'Study material changed'
print('Attachment verified:', expected)
print('Deployed HTML SHA256:', hashlib.sha256(output.read_bytes()).hexdigest())
print('Knowledge preserved: 55 lessons / 577 questions / 44 oral cards')
if '--assemble-only' in sys.argv:
    sys.exit(0)

def replace_once(path, old, new):
    p = ROOT / path
    s = p.read_text(encoding='utf-8')
    assert s.count(old) == 1, f'Unexpected generator structure: {path}'
    p.write_text(s.replace(old,new,1), encoding='utf-8')

replace_once('scripts/gen_daoyou.py',
    '    ("luxian", "学习路线", "/daoyou/"),',
    '    ("luxian", "学习路线", "/daoyou/"),\n    ("study", "章节学习", "/daoyou/study/"),')
replace_once('scripts/gen_sitemap.py',
    'out = [("daoyou/index.html", "/daoyou/", "weekly", "0.9"),',
    'out = [("daoyou/index.html", "/daoyou/", "weekly", "0.9"),\n           ("daoyou/study/index.html", "/daoyou/study/", "weekly", "0.8"),')
(ROOT / 'docs/guide-study-2026.md').write_text('''# 上海英语导游章节学习\n\n线上路径 `/daoyou/study/`。页面源文件 `daoyou/study/index.html` 独立维护，不由 `gen_daoyou.py` 生成。该生成器仅负责在原导游专区导航中加入“章节学习”入口。\n\n导入的扩充学习版为55章、577题、44张口述卡。原附件SHA256为 `'''+expected+'''`。部署仅增加站内返回链接、页面元数据、无脚本阅读模式，并把原来的本地PDF链接改为文化和旅游部官方发布页。讲义、题干、答案、解析及口述卡的数据已逐项比较，未改动。\n\n原导游专区和新学习页的进度分别保存在浏览器中。此前下载到电脑上的HTML记录不会自动出现在网站上；先在本地HTML导出JSON，再在网站“大纲与资料”中导入。备份不包含录音。\n\n更新此页后运行 `python3 scripts/check_guide_study.py`，需要Playwright与Chromium。生产推送后的工作流还会核对线上HTML哈希，并复测第一章到第二章的学习流程。\n''', encoding='utf-8')
