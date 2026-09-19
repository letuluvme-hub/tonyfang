from pathlib import Path
p=Path('scripts/gen_css.py')
s=p.read_text(encoding='utf-8')
old='    report = []\n'
new='    # The standalone study attachment owns its entire stylesheet.\n    files = [p for p in files if p.relative_to(ROOT).as_posix() != "daoyou/study/index.html"]\n\n    report = []\n'
assert s.count(old)==1
p.write_text(s.replace(old,new,1),encoding='utf-8')
p=Path('scripts/check_guide_study.py')
s=p.read_text(encoding='utf-8')
old="    assert page.locator('.knowledge-section').count() == 3"
new="    assert page.locator('.knowledge-section').count() == 4\n    assert page.locator('#A01-S1, #A01-S2, #A01-S3').count() == 3"
assert s.count(old)==1
p.write_text(s.replace(old,new,1),encoding='utf-8')
