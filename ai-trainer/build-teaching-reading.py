"""Add the current beginner explanations to the existing six-notebook teaching pack.

Only Markdown changes. All code cells, source data, lab functions and saved outputs
must remain byte-equivalent or structurally equal to the supplied original pack.
"""
from pathlib import Path
import json
import sys
import zipfile

root = Path(__file__).resolve().parent
source = Path(sys.argv[1]) if len(sys.argv) > 1 else root / 'practice-pack-v3.2.zip'
output = root / 'practice-pack-v3.2.zip'
guides = json.loads((root / 'clarity-practical.json').read_text())
with zipfile.ZipFile(source) as z:
    entries = {name: z.read(name) for name in z.namelist()}
prefix = 'AI-trainer-teaching-v3.2/'
for task_id, guide in guides.items():
    name = prefix + 'notebooks/' + guide['notebook']
    notebook = json.loads(entries[name])
    before_code = [c['source'] for c in notebook['cells'] if c['cell_type'] == 'code']
    intro = '# ' + task_id + ' · ' + guide['summary'] + '\n\n' + guide['background']
    intro += '\n\n## 先认清这些词\n\n' + '\n\n'.join('**' + t + '**　' + d for t, d in guide['terms'])
    intro += '\n\n## 运行方式\n\n先从上到下运行三个代码单元格。第一格准备环境，第二格定义完整函数，第三格调用函数。定义函数时还没有执行任务。函数调用后，会运行完整流程并写出结果文件。\n\n下方讲解按五个阶段解释这个完整流程。无需为每个阶段重复执行整份任务。教学数据和原考试素材分别核对，结果不能混用。\n'
    notebook['cells'][0]['source'] = intro.splitlines(keepends=True)
    explanation = '## 运行前，先看完整过程\n'
    for i, step in enumerate(guide['steps'], 1):
        x = step['example']
        explanation += f'\n### {i}. {step["title"]}\n\n{step["why"]}\n\n{x["given"]}\n\n'
        explanation += '\n'.join(f'{n}. {text}' for n, text in enumerate(x['steps'], 1))
        explanation += '\n\n**结果含义**　' + x['result'] + '\n'
        if step.get('code'):
            explanation += '\n' + step['codeContext'] + '\n\n```python\n' + step['code'] + '\n```\n\n' + '\n\n'.join(step['codeNotes']) + '\n'
        explanation += '\n**运行后核对**　' + step['expect'] + '\n\n**结果不一致时**　' + step['trouble'] + '\n'
    explanation += '\n## 完整函数\n\n下面保留实训函数。接着运行调用单元格，查看实际结果。\n'
    notebook['cells'][2]['source'] = explanation.splitlines(keepends=True)
    end = '## 核对本次输出\n\n' + guide['check'] + '\n\n结果目录为 `' + guide['output'] + '`。重新打开文件并检查修改时间，确认它们来自本次运行。\n\n可以将输入、处理规则、实际结果与待查问题写入报告练习册。原题指定的交卷文件名与教学输出不同时，按原题要求另行整理。\n'
    notebook['cells'][5]['source'] = end.splitlines(keepends=True)
    assert before_code == [c['source'] for c in notebook['cells'] if c['cell_type'] == 'code']
    entries[name] = (json.dumps(notebook, ensure_ascii=False, indent=1) + '\n').encode()
entries[prefix + '从这里开始.md'] = ('# 实训阅读指南\n\n这份材料的六个 Notebook 已补充任务背景、术语和完整例子。先读说明，再运行代码。每份 Notebook 有三个执行单元格，分别准备环境、定义完整函数和调用函数。运行一次就完成整个流程，五个讲解阶段用于理解和核对。\n\n首次使用先打开网站的环境准备页，或阅读 README.md。`labs.py` 与 Notebook 的计算代码保持一致；修改 Notebook 不会自动修改 `labs.py`。\n\n网页地址 https://fangtuo.top/ai-trainer/\n').encode()
with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for name, content in entries.items():
        z.writestr(name, content)
print(f'Updated six notebook explanations: {output.name}')
