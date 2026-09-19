"""Check the published study attachment, learning navigation and narrow layouts."""
from pathlib import Path
import functools, hashlib, http.server, json, os, re, shutil, sys, threading, time, urllib.request
from playwright.sync_api import sync_playwright

# The custom domain adds one empty Cloudflare analytics script immediately before
# </body>. The immutable pages.dev deployment serves the original bytes. Remove
# only this observed injection for comparison; every other byte must still match.
CF_BEACON = re.compile(
    rb'<script type="module" src="https://static\.cloudflareinsights\.com/beacon\.min\.js/[A-Za-z0-9]+" '
    rb'integrity="sha512-[A-Za-z0-9+/=]+" data-cf-beacon=\'[^\']+\' crossorigin="anonymous"></script>\n(?=</body>)'
)

def release_bytes(body):
    matches = list(CF_BEACON.finditer(body))
    if len(matches) != 1:
        return body, False
    match = matches[0]
    return body[:match.start()] + body[match.end():], True

# Regression checks: the known injection is removable; page changes, arbitrary
# scripts, and duplicate injections must remain detectable by the full hash.
_sample = b'<html><body>study</body></html>'
_beacon = b'<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js/v123" integrity="sha512-YWJj" data-cf-beacon=\'{"version":"test"}\' crossorigin="anonymous"></script>\n'
_injected = _sample.replace(b'</body>', _beacon+b'</body>')
assert release_bytes(_sample) == (_sample, False)
assert release_bytes(_injected) == (_sample, True)
assert release_bytes(_injected.replace(b'study',b'changed'))[0] != _sample
assert release_bytes(_sample.replace(b'</body>',b'<script>alert(1)</script></body>'))[0] != _sample
assert release_bytes(_sample.replace(b'</body>',_beacon+_beacon+b'</body>'))[0] != _sample

ROOT = Path.cwd()
page_file = ROOT / 'daoyou/study/index.html'
expected = hashlib.sha256(page_file.read_bytes()).hexdigest()
url = sys.argv[1] if len(sys.argv) > 1 else None
verification = {'mode':'local','sourceSha256':expected}
if url:
    for attempt in range(24):
        try:
            req = urllib.request.Request(url+'?release='+expected[:12], headers={'Cache-Control':'no-cache'})
            with urllib.request.urlopen(req, timeout=25) as r:
                status, body = r.status, r.read()
            raw_hash = hashlib.sha256(body).hexdigest()
            normalized, beacon_removed = release_bytes(body)
            got = hashlib.sha256(normalized).hexdigest()
            if status == 200 and got == expected:
                verification = {'mode':'live','httpStatus':status,'responseSha256':raw_hash,'sourceSha256':expected,'cloudflareBeaconExcluded':beacon_removed}
                print('LIVE_HTTP_200_AND_RELEASE_BYTES_MATCH', json.dumps(verification), flush=True)
                break
            print('Waiting for deployment:', status, raw_hash, 'normalized:', got, flush=True)
        except Exception as exc:
            print('Waiting for deployment:', type(exc).__name__, flush=True)
        time.sleep(15)
    else:
        raise RuntimeError('Production did not serve this version within the verification window')
else:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/daoyou/study/'

checks = []
def passed(name):
    checks.append(name)
    print('PASS', name, flush=True)

def click(page, action, extra=''):
    page.locator(f'[data-act="{action}"]'+extra).first.click()

def answer_current(page, wrong=False):
    q = page.evaluate('() => Q[P.ids[P.index]]')
    picks = [(q['answer'][0]+1)%len(q['options'])] if wrong else q['answer']
    for index in picks:
        click(page, 'pick', f'[data-i="{index}"]')
    click(page, 'submit-answer')
    assert page.locator('.feedback').count() > 0

def check_width(page, name):
    metrics = page.evaluate('() => ({w:innerWidth,doc:document.documentElement.scrollWidth})')
    assert metrics['doc'] <= metrics['w']+1, (name, metrics)

def all_widths(page, name):
    for width in (320,375,768,1280):
        page.set_viewport_size({'width':width,'height':900})
        check_width(page, name)

with sync_playwright() as p:
    executable = os.environ.get('CHROMIUM_PATH') or shutil.which('chromium') or shutil.which('chromium-browser')
    opts = {'headless':True, 'args':['--no-sandbox']}
    if executable:
        opts['executable_path'] = executable
    browser = p.chromium.launch(**opts)
    context = browser.new_context(viewport={'width':1280,'height':900})
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('dialog', lambda d:d.accept())
    page.goto(url, wait_until='networkidle')
    page.wait_for_selector('#app h1')
    assert page.evaluate('() => [DATA.lessons.length,DATA.questions.length,DATA.oral.length]') == [55,577,44]
    assert page.evaluate('() => new Set(DATA.questions.map(q=>q.id)).size') == 577
    assert page.evaluate('() => DATA.questions.every(q=>L[q.lesson]&&q.why&&q.answer.length&&q.answer.every(i=>Number.isInteger(i)&&i>=0&&i<q.options.length))')
    assert page.locator('.study-home-link').get_attribute('href') == '/daoyou/'
    passed('data integrity, answer bounds, explanations, return link')
    all_widths(page, 'home')
    passed('home fits 320/375/768/1280 pixels')
    page.evaluate("() => openLesson('A01')")
    assert page.locator('.knowledge-section').count() == 4
    assert page.locator('#A01-S1, #A01-S2, #A01-S3').count() == 3
    all_widths(page,'lesson')
    click(page,'lesson-quiz','[data-id="A01"]')
    answer_current(page, wrong=True)
    all_widths(page,'question')
    passed('lesson and question fit 320/375/768/1280 pixels')
    first = page.evaluate('() => ({id:P.ids[0],picks:P.picks[P.ids[0]]})')
    click(page,'read-related')
    assert page.evaluate('() => UI.view') == 'lesson'
    click(page,'return-activity')
    assert page.evaluate('() => P.picks[P.ids[0]]') == first['picks']
    passed('question explanation returns to knowledge and back without losing answer')
    click(page,'practice-summary')
    assert page.locator('[data-act="continue-pending"]').count() == 1
    assert page.locator('[data-act="next-lesson"]').count() == 0
    assert not page.evaluate("() => chapterComplete('A01')")
    click(page,'continue-pending')
    page.reload(wait_until='networkidle')
    assert page.evaluate('() => P.submitted[P.ids[0]]')
    click(page,'resume-practice')
    total = page.evaluate('() => P.ids.length')
    for i in range(1,total):
        page.evaluate('(i)=>{P.index=i;P.screen="question";render();}', i)
        answer_current(page)
    click(page,'practice-summary')
    assert page.evaluate("() => chapterComplete('A01')")
    assert page.locator('[data-act="next-lesson"]').get_attribute('data-id') == 'A02'
    assert page.locator('[data-act="redo-wrong"]').count() == 1
    all_widths(page,'result')
    click(page,'next-lesson')
    assert page.evaluate('() => [UI.view,UI.lesson,P]') == ['lesson','A02',None]
    passed('full chapter with an incorrect answer leads to next chapter reading')
    passed('pending questions and reload persistence; result fits narrow screens')
    click(page,'section-quiz','[data-section="A02-S1"]')
    for i in range(2):
        page.evaluate('(i)=>{P.index=i;render();}',i)
        answer_current(page)
    click(page,'practice-summary')
    assert page.locator('[data-act="section-return"]').get_attribute('data-section') == 'A02-S2'
    click(page,'section-return')
    assert page.evaluate('() => [UI.view,UI.lesson]') == ['lesson','A02']
    assert not page.evaluate("() => chapterComplete('A02')")
    passed('section quiz continues next section without completing whole chapter')
    sequence = page.evaluate('() => chapterSequence().map(l=>l.id)')
    assert len(sequence) == 55
    for i, lesson in enumerate(sequence):
        next_id = page.evaluate('(id)=>adjacentLesson(id)?.id||null',lesson)
        assert next_id == (sequence[i+1] if i+1<len(sequence) else None)
    passed('all 55 chapter transitions including subject boundaries')
    assert not errors, errors
    passed('no JavaScript runtime errors')
    static = browser.new_context(java_script_enabled=False, viewport={'width':375,'height':800})
    noscript = static.new_page()
    noscript.goto(url)
    assert noscript.locator('.study-static details').count() == 55
    check_width(noscript,'no-script')
    passed('all 55 chapters remain readable without JavaScript')
    browser.close()
report = {'url':url,'sha256':expected,'responseVerification':verification,'passed':checks,'javascriptErrors':errors}
(ROOT/'guide-study-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('GUIDE_STUDY_CHECKS_SUCCESS', json.dumps(report,ensure_ascii=False),flush=True)
