#!/usr/bin/env python3
"""Deployment regression tests: real HTTP origin and native browser localStorage."""
import functools, hashlib, http.server, json, os, random, re, sys, threading, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'docs'; OUT.mkdir(exist_ok=True)
SHOTS = ROOT/'shiju-test-artifacts'; SHOTS.mkdir(exist_ok=True)
KEY = 'shiju.grade8.v1'
results, errors = [], []
def check(name, ok, detail=None):
    results.append({'test':name,'passed':bool(ok),'detail':detail})
    print(('PASS ' if ok else 'FAIL ')+name, '' if ok else detail, flush=True)
def act(p, action, **kw):
    sel = f'[data-action="{action}"]'+''.join(f'[data-{k}="{v}"]' for k,v in kw.items())
    p.locator(sel).first.evaluate('(e)=>e.click()')
def open_lesson(p, id, tab='read'):
    p.evaluate('''({id,tab})=>{const b=document.createElement('button');b.dataset.action='open';b.dataset.id=id;b.dataset.tab=tab;document.body.append(b);b.click();b.remove()}''', {'id':id,'tab':tab})
def lev(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nxt=[i]
        for j,y in enumerate(b,1):nxt.append(min(row[j]+1,nxt[-1]+1,row[j-1]+(x!=y)))
        row=nxt
    return row[-1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
BASE=f'http://127.0.0.1:{server.server_port}'
try:
    original=(ROOT/'scripts/shiju-source/reviewed-source.txt').read_bytes()
    check('reviewed original SHA-256',hashlib.sha256(original).hexdigest()=='31c450d7530dc1b3a5c0e3f9ac4e116494615ea2f29e7d7e5601d2a14682ac7b')
    data=json.JSONDecoder().raw_decode(original.decode().split('window.SHIJU_DATA=',1)[1])[0]
    published=(ROOT/'yuwen/index.html').read_text()
    actual=json.JSONDecoder().raw_decode(published.split('window.SHIJU_DATA=',1)[1])[0]
    check('all reviewed lesson data unchanged',actual==data)
    check('56 lessons: 17 classical / 31 poetry / 8 modern',len(data)==56 and sum(a['kind']=='文言文' for a in data)==17 and sum(a['kind']=='古诗词' for a in data)==31)
    check('canonical and sitemap registered','https://fangtuo.top/yuwen/' in (ROOT/'sitemap.xml').read_text() and '<link rel="canonical" href="https://fangtuo.top/yuwen/">' in published)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        version=browser.version
        context=browser.new_context(viewport={'width':1440,'height':1000},accept_downloads=True)
        context.route('**/*',lambda route:route.continue_() if route.request.url.startswith(BASE) else route.abort())
        p=context.new_page(); p.set_default_timeout(6000)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('dialog',lambda d:d.accept())
        response=p.goto(BASE+'/yuwen/');p.wait_for_function('!!window.__shiju')
        check('HTTP 200 and reviewed release marker',response.status==200 and p.locator('meta[name=shiju-release]').get_attribute('content')=='reviewed-20260919')
        check('host navigation link',p.locator('.site-return').get_attribute('href')=='/lianxi/')
        check('native localStorage not mocked',p.evaluate('localStorage instanceof Storage'))
        for a in data:
            for tab in ['read','understand','recite','dictation']:
                open_lesson(p,a['id'],tab)
                assert p.locator('.lesson-header h1').inner_text()==a['title']
        check('56 lessons × 4 tabs render via normal event handler',True)
        sample=p.evaluate("__shiju.compare('甲'.repeat(300),'甲'.repeat(299)+'乙')")
        check('one error in 300 characters: 99.7%, not 100%',sample['score']==99.7 and sample['distance']==1)
        rng=random.Random(919); pairs=[[''.join(rng.choices('甲乙丙丁',k=rng.randrange(25))),''.join(rng.choices('甲乙丙丁',k=rng.randrange(25)))] for _ in range(300)]
        scores=p.evaluate('xs=>xs.map(x=>__shiju.compare(...x))',pairs)
        check('300 random diff cases vs independent Python DP',all(r['distance']==lev(a,b) and ''.join(o['expected'] for o in r['ops'])==a and ''.join(o['actual'] for o in r['ops'])==b and (r['score']==100)==(a==b) for (a,b),r in zip(pairs,scores)))
        expected=data[0]['lines'][0]['text']
        open_lesson(p,'sanxia','dictation');p.locator('#exam-answer').fill(expected);act(p,'exam-check')
        check('correct dictation returns 100%',p.locator('.score').inner_text()=='100%')
        p.locator('#exam-answer').fill('错字');check('editing answer clears old score',p.locator('.score').count()==0)
        act(p,'exam-mode',value='whole');act(p,'exam-mode',value='section')
        check('switching modes preserves draft',p.locator('#exam-answer').input_value()=='错字')
        act(p,'exam-check');check('incorrect answer enters wrong book',p.evaluate('__shiju.getStore().wrong.length')>0)
        p.locator('#exam-answer').fill(expected);act(p,'exam-check')
        check('feedback retry remains assisted',p.evaluate('__shiju.getState().exam.resultAssisted'))
        act(p,'tab',tab='recite');act(p,'recite-level',value='hidden')
        check('recitation full masking',p.locator('.mask-char').count()>0)
        act(p,'recite-line',index='0');check('recitation line reveal',p.locator('.recite-line.revealed').count()==1)
        act(p,'recite-line',index='0');check('recitation remasking',p.locator('.recite-line.revealed').count()==0)
        act(p,'rate',value='2')
        check('review interval recorded',bool(p.evaluate('__shiju.getStore().progress.sanxia.nextReview')))
        saved=p.evaluate('localStorage.getItem("'+KEY+'")')
        check('study results written to native storage',bool(saved) and json.loads(saved)['progress']['sanxia']['level']==2)
        p.reload();p.wait_for_function('!!window.__shiju')
        check('native storage survives HTTP page reload',p.evaluate('__shiju.getStore().progress.sanxia.level')==2)
        act(p,'nav',view='settings')
        with p.expect_download() as download:act(p,'export')
        dst=SHOTS/'backup-test.json';download.value.save_as(dst);backup=json.loads(dst.read_text())
        check('backup export contains study progress',backup['progress']['sanxia']['level']==2)
        old=p.evaluate('JSON.stringify(__shiju.getStore())')
        p.locator('#backup-input').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"version":1,"progress":"bad"}'})
        p.wait_for_timeout(100)
        check('malformed backup cannot replace study data',p.evaluate('JSON.stringify(__shiju.getStore())')==old)
        p.locator('#backup-input').set_input_files({'name':'good.json','mimeType':'application/json','buffer':dst.read_bytes()})
        p.wait_for_timeout(100)
        check('valid backup imports on HTTP origin',p.evaluate('__shiju.getStore().progress.sanxia.level')==2)
        open_lesson(p,'caisangzi','dictation');act(p,'exam-mode',value='context');p.locator('#exam-answer').fill('无风水面琉璃滑');act(p,'exam-check')
        check('corrected Caisangzi answer accepted',p.locator('.score').inner_text()=='100%')
        open_lesson(p,'tengye','dictation');p.keyboard.press('Control+Enter')
        check('comprehension-only article empty-input safe',p.locator('#exam-answer').count()==0)
        layouts=[]
        for width in [320,375,768,1440]:
            p.set_viewport_size({'width':width,'height':950})
            for view in ['home','library','settings']:
                act(p,'nav',view=view)
                layouts.append([width,view,p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')])
            for tab in ['read','understand','recite','dictation']:
                open_lesson(p,'sanxia',tab)
                layouts.append([width,tab,p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')])
            if width<=375:
                check(f'{width}px closed sidebar excluded from keyboard focus',p.locator('.sidebar').evaluate('(e)=>e.inert'))
                p.locator('[data-action=mobile]').click()
                check(f'{width}px mobile menu opens by real click',not p.locator('.sidebar').evaluate('(e)=>e.inert'))
                p.locator('[data-action=mobile-close]').click(position={'x':width-10,'y':20})
            if width in [375,1440]:
                act(p,'nav',view='home');p.screenshot(path=str(SHOTS/f'yuwen-{width}.png'),full_page=True)
        check('320/375/768/1440 responsive pages without horizontal overflow',all(row[2] for row in layouts),layouts)
        check('no uncaught JS errors on study pages',not errors,errors)
        for path in ['/','/lianxi/']:
            r=p.goto(BASE+path)
            check(f'{path} entry present and unique',r.status==200 and p.locator('#shiju-entry').count()==1 and p.locator('#shiju-entry a[href="/yuwen/"]').count()==2)
        p.goto(BASE+'/lianxi/');p.locator('#shiju-entry a').first.click();p.wait_for_function('!!window.__shiju')
        check('practice hub link opens working application',p.url==BASE+'/yuwen/')
        nj=browser.new_context(java_script_enabled=False,viewport={'width':375,'height':950})
        n=nj.new_page();n.goto(BASE+'/yuwen/')
        check('JavaScript disabled: 56 readable entries',n.locator('.no-js-reader article').count()==56 and '自三峡七百里中' in n.locator('#text-sanxia').inner_text())
        check('JavaScript disabled: no horizontal overflow',n.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
        nj.close();browser.close()
except Exception as e:
    check('test execution completed',False,str(e));traceback.print_exc()
finally:
    server.shutdown()
    report={'environment':'Chromium over real HTTP; native localStorage; simulated viewport widths (not physical-device testing)','browser':locals().get('version'),'passed':sum(x['passed'] for x in results),'failed':sum(not x['passed'] for x in results),'results':results,'uncaught_errors':errors}
    (OUT/'shiju-tests.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'passed':report['passed'],'failed':report['failed'],'uncaught_errors':errors},ensure_ascii=False),flush=True)
    sys.exit(1 if report['failed'] else 0)
