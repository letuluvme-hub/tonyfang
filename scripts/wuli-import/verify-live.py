#!/usr/bin/env python3
"""Read-only production checks. No credentials are sent to the public website."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import time
import urllib.request
from playwright.sync_api import sync_playwright

BASE = 'https://fangtuo.top'
COMMIT = '8ef5fa4d6bc0f674868a62bbfbbc3a0f7fd2fc6f'
SOURCE = 'c0b5f994fc7380b2f1c9a28ec5300fe31b7f8f3107ba32d43aa066cfe1901855'
SCRIPT = 'd73a461a5d8b5b3d02a71ecdfd32f95d52794fc5f6e8291c667abc3abd97e5f7'
OUT = Path('/tmp/physics-live-test')
OUT.mkdir(exist_ok=True)
report = {'commit':COMMIT, 'checks':[], 'errors':[]}
def check(condition, description):
    assert condition, description
    report['checks'].append(description)
    print('PASS:', description, flush=True)
def fetch(path):
    req = urllib.request.Request(BASE+path, headers={'User-Agent':'PhysicsDeploymentCheck/1.0', 'Cache-Control':'no-cache'})
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode('utf-8')
        print('HTTP', r.status, r.url, len(text.encode()), 'bytes', flush=True)
        assert r.status == 200
        return text

for attempt in range(12):
    try:
        text = fetch('/wuli/?deployment-check='+COMMIT)
        assert SOURCE in text
        break
    except Exception as exc:
        print('Waiting for production deployment:', type(exc).__name__, str(exc), flush=True)
        if attempt == 11:
            raise
        time.sleep(10)
check(SOURCE in text, 'production serves the reviewed source version')
script = re.search(r'<script>(.*?)</script>', text, re.S).group(1)
check(hashlib.sha256(script.encode()).hexdigest() == SCRIPT, 'live JavaScript is byte-identical to reviewed application')
data, _ = json.JSONDecoder().raw_decode(text.split('const DATA = ',1)[1])
check(len(data['lessons']) == 20 and len(data['questions']) == 160, 'live page contains 20 lessons and 160 questions')
notes = fetch('/wuli/notes')
check(len(re.findall(r'<section id="lesson-\d+"', notes)) == 20, 'all 20 static lessons accessible at extensionless notes URL')
home = fetch('/?deployment-check='+COMMIT)
check('id="wuli-entry" href="/wuli/"' in home, 'homepage practice tab links to physics learning')
sitemap = fetch('/sitemap.xml?deployment-check='+COMMIT)
check('<loc>https://fangtuo.top/wuli/</loc>' in sitemap and '<loc>https://fangtuo.top/wuli/notes</loc>' in sitemap, 'both physics URLs present in live sitemap')

with sync_playwright() as p:
    executable = shutil.which('google-chrome') or shutil.which('chromium') or shutil.which('chromium-browser')
    assert executable, 'Runner needs an installed Chrome/Chromium browser'
    browser = p.chromium.launch(executable_path=executable, headless=True, args=['--no-sandbox'])
    ctx = browser.new_context(viewport={'width':1366,'height':900})
    page = ctx.new_page()
    page.on('pageerror', lambda error: report['errors'].append(str(error)))
    response = page.goto(BASE+'/wuli/', wait_until='networkidle', timeout=60000)
    check(response.status == 200, 'interactive page loads in real Chrome over HTTPS')
    check(page.evaluate('DATA.lessons.length===20 && DATA.questions.length===160'), 'application initializes on production origin')
    for width in [320,375,768,1366]:
        page.set_viewport_size({'width':width,'height':900})
        for destination in ['home','learn','bank','lab','review','progress','guide']:
            page.evaluate('(name)=>nav(name)', destination)
            page.wait_for_timeout(50)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), (width,destination)
    check(True, 'seven main sections fit four viewport widths without document overflow')
    page.set_viewport_size({'width':1366,'height':900})
    for lesson in range(1,21):
        for tab in ['concept','example','practice']:
            page.evaluate('([id,tab])=>nav("learn",id,tab)',[lesson,tab])
            page.wait_for_timeout(20)
            assert len(page.locator('#main').inner_text())>50
    check(True, 'all 20 lessons render in all three learning tabs')
    for lab in ['reflection','lens','motion','lever','buoyancy','circuit']:
        page.evaluate('(id)=>openLab(id)', lab)
        assert page.locator('#labCanvas svg').count()>0
        for slider in page.locator('input[type=range]').all():
            slider.evaluate('(e)=>{e.value=e.max;e.dispatchEvent(new Event("input",{bubbles:true}));}')
        assert 'NaN' not in page.locator('#labValues').inner_text()
    check(True, 'all six lab models render and update their slider values')
    page.evaluate('nav("learn",1,"practice")')
    page.wait_for_timeout(50)
    ids=[]
    for kind in ['choice','number','multi']:
        q=page.evaluate('(kind)=>DATA.questions.find(q=>q.kind===kind)',kind)
        ids.append(q['id'])
        page.evaluate('(id)=>startOne(id)',q['id'])
        page.wait_for_timeout(50)
        if kind=='choice':
            page.get_by_role('radio').nth(q['answer']).click()
        elif kind=='number':
            page.locator('#numAnswer').fill(str(q['answer']))
        else:
            for i,part in enumerate(q['parts']):
                page.locator(f'#part{i}').fill(str(part[1]))
        page.evaluate('submitAnswer()')
        assert page.evaluate('session.results[0].correct')
        assert page.locator('.feedback').count()>0
        page.get_by_role('button',name='关闭练习',exact=True).click()
    check(True, 'choice, numeric and multipart questions accept correct answers and show feedback')
    page.reload(wait_until='networkidle')
    check(page.evaluate('(ids)=>ids.every(id=>state.records[id]?.independent)',ids), 'answer records persist after a real production-origin reload')
    saved = ctx.storage_state()
    check(any(o['origin']==BASE and any(v['name']=='sh_physics_studio_v1' for v in o['localStorage']) for o in saved['origins']), 'reviewed localStorage key unchanged on production')
    page.evaluate('nav("home")')
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT/'desktop.png'),full_page=True)
    page.set_viewport_size({'width':375,'height':812})
    page.evaluate('openLab("circuit")')
    page.wait_for_timeout(500)
    page.screenshot(path=str(OUT/'mobile-circuit.png'),full_page=True)
    check(page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), 'mobile circuit page fits 375px')
    ctx.close()
    nojs = browser.new_context(java_script_enabled=False,viewport={'width':320,'height':800})
    pg=nojs.new_page()
    pg.goto(BASE+'/wuli/')
    check(pg.get_by_role('link',name='阅读20课讲义').is_visible(), 'JavaScript-disabled visitor sees static lesson link')
    pg.get_by_role('link',name='阅读20课讲义').click()
    check(pg.locator('section').count()==20 and pg.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), 'static notes link works and fits 320px without JavaScript')
    browser.close()
check(not report['errors'], 'no unhandled application JavaScript errors observed')
report['status']='passed'
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
