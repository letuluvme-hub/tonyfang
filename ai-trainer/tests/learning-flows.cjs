// Offline verification of the self-contained learning site. No browser, network or user storage.
// Usage from repository root: node ai-trainer/tests/learning-flows.cjs
// Optional: node ai-trainer/tests/learning-flows.cjs /path/to/index.html
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const file=process.argv[2]||path.join(__dirname,'..','index.html');
const html=fs.readFileSync(file,'utf8'),payload=html.match(/<script id="payload" type="application\/json">([\s\S]*?)<\/script>/)[1],source=[...html.matchAll(/<script>\s*([\s\S]*?)<\/script>/g)].at(-1)[1],original=JSON.parse(payload);
let rendered=[],checks=0;
function harness(data={},settings={}){
 const errors=[],events={},win={},clock={value:Date.now()},toasts=[];
 class ClockDate extends Date{static now(){return clock.value;}}
 const els={payload:{textContent:payload},main:{innerHTML:'',setAttribute(){},classList:{add(){},remove(){}},focus(){}},nav:{innerHTML:''},storageStatus:{textContent:''},storageWarning:{hidden:true,textContent:''},globalSearch:{value:''},toast:{textContent:'',classList:{add(){},remove(){}}}};
 const context=vm.createContext({console:{log(){},warn:(...a)=>errors.push(a.join(' ')),error:(...a)=>errors.push(a.join(' '))},URL,Date:ClockDate,document:{getElementById:id=>els[id]||null,activeElement:{},querySelectorAll:()=>[],addEventListener:(type,fn)=>(events[type]??=[]).push(fn)},window:{addEventListener:(type,fn)=>(win[type]??=[]).push(fn),scrollTo(){}},localStorage:{getItem:k=>data[k]??null,setItem:(k,v)=>{if(settings.failCodeWrites&&k==='ai_trainer_code_guide_v1')throw new Error('quota');data[k]=v;}},location:{hash:'#home'},setTimeout:()=>0,clearTimeout(){},setInterval:()=>0,clearInterval(){},requestAnimationFrame:fn=>fn(),confirm:()=>true});
 const run=s=>vm.runInContext(s,context);vm.runInContext(source,context);context.testToast=t=>toasts.push(t);run('toast=testToast');
 function flush(){for(const f of win.hashchange)f();assert(!els.main.innerHTML.includes('这一页暂时无法显示'));assert(!els.main.innerHTML.includes('undefined'));}
 function visit(hash){context.location.hash=hash;flush();rendered.push({hash,html:els.main.innerHTML});checks++;return els.main.innerHTML;}
 async function click(action,id='',key){for(const f of events.click||[])await f({target:{closest:s=>s==='[data-action]'?{dataset:{action,id,key}}:null}});flush();}
 async function code(value){els.codeAnswer={value};for(const f of events.input||[])await f({target:{id:'codeAnswer',dataset:{codeInput:run('U.id')},value}});for(const f of events.click||[])await f({target:{closest:s=>s==='[data-code-action]'?{dataset:{codeAction:'check'}}:null}});return els.main.innerHTML;}
 assert.strictEqual(win.hashchange[0],run('route'));
 return {run,visit,click,code,flush,els,data,clock,errors,events,context,toasts};
}
(async()=>{
 const a=harness(),r=a.run;
 assert.equal(r('NAV.length'),5);assert.equal(r('STAGE_IDS.length'),26);assert.equal(r('new Set(STAGE_IDS).size'),26);
 assert(r('Object.entries(PREREQUISITES).every(([id,ls])=>ls.every(x=>STAGE_IDS.indexOf(x)<STAGE_IDS.indexOf(id)))'));
 assert.equal(new Set(original.questions.map(q=>q.id)).size,2260);
 // Every section teaches context and definitions before a complete worked example.
 assert.equal(r('Object.keys(CLARITY_GUIDES).length'),26);
 for(const l of original.lessons){
  assert.equal(r(`CLARITY_GUIDES[${JSON.stringify(l.id)}].length`),4);
  for(let i=0;i<4;i++){
   const guide=r(`CLARITY_GUIDES[${JSON.stringify(l.id)}][${i}]`);
   assert(guide.background.length>30);assert(guide.terms.length>=3);assert.equal(guide.example.steps.length,3);
   const h=a.visit('#section-check/'+l.id+'.'+i);
   assert.equal((h.match(/data-action="st-section-submit"/g)||[]).length,3);
   assert(h.includes('回看本节'));
   if(i<3)assert(h.includes('学习下一小节'));else assert(h.includes('查看章节进度'));
  }
 }
 a.visit('#section-check/python.0');
 assert.equal(r('v5SectionStatus("python",0).answered'),0);
 for(const id of r('v5SectionIds("python",0)')){
  for(const key of r(`Q.get(${JSON.stringify(id)}).answer`))await a.click('st-section-select',id,key);
  await a.click('st-section-submit',id);
 }
 assert.equal(r('v5SectionStatus("python",0).correct'),3);
 assert.equal(r('chapterStatus("python").complete'),false); // Small drills must not claim a full chapter completion.
 assert(a.els.main.innerHTML.includes('本节三题已完成'));
 const miniReload=harness(a.data);miniReload.visit('#section-check/python.0');
 assert.equal(miniReload.run('v5SectionStatus("python",0).answered'),3);
 // A small drill counts immediately; the chapter entry queues only the nine missing items.
 a.run('startChapter("python")');a.flush();
 assert.equal(r('S.chapters.python.ids.length'),9);
 assert(r('S.chapters.python.ids.every(id=>!v5SectionIds("python",0).includes(id))'));
 assert.equal(r('chapterStatus("python").answered'),3);
 for(let i=0;i<9;i++){
  for(const key of r('Q.get(S.chapters.python.ids[S.chapters.python.index]).answer'))r('selectChapter(S.chapters.python.ids[S.chapters.python.index],'+JSON.stringify(key)+')');
  r('submitChapter()');if(i<8)r('moveChapter(1)');
 }
 r('finishChapter()');a.flush();assert(r('chapterStatus("python").complete'));
 assert.equal(r('chapterStatus("python").answered'),12);
 assert(a.visit('#lesson-drill/python').includes('本章练习已完成'));
 assert(!a.els.main.innerHTML.includes('data-action="chapter-start"'));
 const doneMini=a.visit('#section-check/python.0');assert(!doneMini.includes('data-action="st-section-submit"'));
 const sharedReload=harness(a.data);sharedReload.visit('#chapter-result/python');assert(sharedReload.run('chapterStatus("python").complete'));
 // Latest wrong resubmission remains visible without erasing completion or re-queuing correct items.
 r('recordAnswer(Q.get("C-python-01"),[Q.get("C-python-01").options.find(o=>!Q.get("C-python-01").answer.includes(o.key)).key]);save()');
 r('startChapter("python","wrong")');a.flush();assert.equal(r('S.chapters.python.ids.length'),1);assert.equal(r('S.chapters.python.ids[0]'),'C-python-01');
 r('S.chapters.python.selections["C-python-01"]=[...Q.get("C-python-01").answer];submitChapter();finishChapter()');a.flush();assert.equal(r('chapterStatus("python").correct'),12);
 for(const id of r('Object.keys(TASK_GUIDES)')){
  assert(a.visit('#case/'+id+'/prepare').includes('输入材料'));
  for(let i=0;i<5;i++){
   const h=a.visit('#case/'+id+'/step-'+i);
   assert(h.includes('应该看到什么'));assert(h.includes('结果不一致'));
   assert(h.includes('这一步为什么要做'));assert(h.includes('这个结果说明什么'));
   assert(h.includes('data-check="v5_step_'+id+'_'+i+'"'));
  }
  assert(a.visit('#case/'+id+'/verify').includes('自查分'));
  assert(a.visit('#case/'+id+'/reference').includes('原题完整任务单'));
 }
 a.visit('#case/1.1.1/step-2');
 for(const fn of a.events.change)fn({target:{dataset:{check:'v5_step_1.1.1_2'},checked:true}});
 for(const fn of a.events.input)fn({target:{dataset:{note:'v5_result_1.1.1_2'},value:'BMI24归入超重组'}});
 const taskReload=harness(a.data);const reloaded=taskReload.visit('#case/1.1.1/step-2');
 assert.equal(taskReload.run('U.caseTab'),'step-2');
 assert(taskReload.run('S.checks["v5_step_1.1.1_2"]'));
 assert(reloaded.includes('BMI24归入超重组'));
 assert(a.visit('#setup').includes('.venv\\Scripts\\python.exe'));
 for(const p of original.practicals.filter(p=>!p.guide)){
  for(const v of ['prepare','step-0','verify','reference'])assert(!a.visit('#case/'+p.id+'/'+v).includes('任务不存在'));
 }
 for(const p of original.practicals){const h=a.visit('#case/'+p.id+'/step-0');assert(h.includes('已给出完整过程'));}
 a.visit('#section-check/unknown.9');assert.equal(r('U.view'),'learn');
 for(const q of original.questions){assert(original.lessons.some(l=>l.id===q.lesson));assert.equal(new Set(q.options.map(o=>o.key)).size,q.options.length);if(q.answer)for(const key of q.answer)assert(q.options.some(o=>o.key===key));}
 for(const l of original.lessons){for(let i=0;i<4;i++){const h=a.visit('#section/'+l.id+'.'+i);assert.equal((h.match(/class="knowledge-part v6-lesson"/g)||[]).length,1);assert(h.includes('id="knowledge-'+i+'"'));assert(h.indexOf('先了解这件事')<h.indexOf('这里的几个词'));assert(h.indexOf('这里的几个词')<h.indexOf('跟着看一遍'));assert(!h.includes('先自己想'));assert.equal(original.questions.filter(q=>q.source==='chapter'&&q.lesson===l.id&&q.section===i).length,3);}for(const v of ['lesson','lesson-drill','lesson-reference','chapter','chapter-result'])a.visit('#'+v+'/'+l.id);}
 for(const p of original.practicals){a.visit('#case/'+p.id);if(p.guide)await a.click('case-tab',p.id?'materials':'guide');}
 for(const id of r('CODE_GUIDES.map(m=>m.id)'))a.visit('#code-guide/'+id);
 for(const v of ['home','learn','train-hub','code-guide','practice','completion','exam','practical','practical/tasks','practical/exam','notebook','resources','resources/sources','resources/rules','resources/backup','outline','lab','lab/glossary','search/分组','repair-run','repair-result'])a.visit('#'+v);
 // Reading position survives tab changes, navigation, reload and progress import.
 a.visit('#section/frame.2');a.visit('#lesson-drill/frame');assert.equal(r('U.lessonPart'),2);a.visit('#home');await a.click('course-continue');assert.equal(r('U.id'),'frame');assert.equal(r('U.lessonPart'),2);
 r('S.reading.python=2;save()');
 const b=harness(a.data);b.visit('#lesson/python');assert.equal(b.run('U.lessonPart'),2);
 // Each submitted code attempt is judged independently from historic completion.
 a.visit('#code-guide/syntax');assert((await a.code('0:2')).includes('这一空写对了'));
 assert((await a.code('0:3')).includes('本次填写未匹配'));assert(!a.els.main.innerHTML.includes('这一空写对了'));assert(r('codeState.solved.syntax'));
 assert((await a.code('')).includes('请先填写'));assert((await a.code('0:2')).includes('这一空写对了'));
 // All 26 fixed chapter sets can submit, finish, review and advance.
 for(const l of original.lessons){r(`startChapter(${JSON.stringify(l.id)},'restart')`);a.flush();for(let i=0;i<12;i++){const keys=r('Q.get(S.chapters[U.id].ids[S.chapters[U.id].index]).answer');for(const key of keys)r('selectChapter(S.chapters[U.id].ids[S.chapters[U.id].index],'+JSON.stringify(key)+')');r('submitChapter()');if(i<11)r('moveChapter(1)');}r('finishChapter()');a.flush();assert.equal(r('chapterStatus(U.id).best'),12);assert(r('chapterStatus(U.id).complete'));}
 assert.equal(r('completedChapters()'),26);
 // Old backups that contain chapter history without answer-map entries still count once.
 const historyOnly=harness(JSON.parse(JSON.stringify(a.data)));historyOnly.run('S.answers={};save()');
 assert.equal(historyOnly.run('completedChapters()'),26);
 historyOnly.run('startChapter("map")');historyOnly.flush();assert.equal(historyOnly.run('U.view'),'chapter-result');
 // Original score is 100, blanks zero, and partial multiple choice is zero for that item.
 r("startExam('original')");a.flush();assert.equal(r('S.activeExam.ids.length'),190);assert.equal(r('gradeExam(S.activeExam).total'),100);assert.equal(r('gradeExam(S.activeExam).score'),0);
 r('for(const id of S.activeExam.ids)S.activeExam.answers[id]=[...Q.get(id).answer]');assert.equal(r('gradeExam(S.activeExam).score'),100);
 r("const multi=S.activeExam.ids.find(id=>Q.get(id).type==='multi'&&Q.get(id).answer.length>1);S.activeExam.answers[multi]=Q.get(multi).answer.slice(0,1)");assert.equal(r('gradeExam(S.activeExam).score'),99);
 r("finishExam('测试交卷',false)");assert.equal(r('S.activeExam'),null);assert.equal(r('S.exams.length'),1);
 // A wrong answer is removed from review only after a correct resubmission.
 a.visit('#q/C-python-01');r("U.drafts['C-python-01']=[Q.get('C-python-01').options.find(o=>!Q.get('C-python-01').answer.includes(o.key)).key];submitAnswer('C-python-01')");assert.equal(r("S.answers['C-python-01'].correct"),false);
 r("U.drafts['C-python-01']=[...Q.get('C-python-01').answer];submitAnswer('C-python-01')");assert.equal(r("S.answers['C-python-01'].correct"),true);
 // Absolute deadline is retained across reload and produces one automatic submission.
 r("startExam('foundation')");a.flush();const deadline=r('S.activeExam.deadline'),ids=JSON.parse(r('JSON.stringify(S.activeExam.ids)'));
 const c=harness(a.data);assert.equal(c.run('S.activeExam.deadline'),deadline);assert.deepEqual(JSON.parse(c.run('JSON.stringify(S.activeExam.ids)')),ids);const oldN=c.run('S.exams.length');c.clock.value=deadline+1;c.run('updateTimers();updateTimers()');assert.equal(c.run('S.activeExam'),null);assert.equal(c.run('S.exams.length'),oldN+1);
 // Teaching-reference question set has a finite end and independent grading.
 r("startRemedial(repairedQuestions().slice(0,3).map(q=>q.id),'all')");a.flush();for(let i=0;i<3;i++){for(const key of r('Q.get(S.remedial.ids[S.remedial.index]).answer'))await a.click('repair-select','',key);await a.click('repair-submit');if(i<2)await a.click('repair-move','1');}await a.click('repair-finish');assert.equal(r('remedialGrade(S.remedial).correct'),3);assert(r('S.remedial.finished'));
 // Backup round trip includes notes, reading position and latest checked coding draft.
 r("S.notes.q_test='输入、处理、输出';S.checks['1.1.1_1']=true;S.fills['1.1.1_0']='groupby';S.plan.d2=true;downloadText=(name,text)=>globalThis.exported=text;exportProgress()");const exported=a.context.exported;a.context.restoreFile={size:exported.length,text:async()=>exported};r('S=DEFAULT();codeState=codeValidated(null)');await r('importProgress(restoreFile)');assert.equal(r('S.notes.q_test'),'输入、处理、输出');assert.equal(r('S.reading.python'),2);assert(r('codeState.solved.syntax'));assert.equal(r('codeState.checkedDrafts.syntax'),'0:2');assert.equal(r('completedChapters()'),26);
 const old=JSON.parse(exported);delete old.reading;delete old.codeGuide.checkedDrafts;a.context.oldBackup={size:JSON.stringify(old).length,text:async()=>JSON.stringify(old)};await r('importProgress(oldBackup)');assert.equal(r('Object.keys(S.reading).length'),0);assert(r('codeState.solved.syntax'));
 // Separate coding-storage failure remains visible even if the main progress write succeeds.
 const d=harness({}, {failCodeWrites:true});d.run("codeState.drafts.syntax='0:2';codeSave();save()");assert.equal(d.els.storageWarning.hidden,false);
 // Experiment tabs keep shareable URLs; filters use the intended question source.
 await a.click('lab-tab','scale');assert.equal(a.context.location.hash,'#lab/scale');assert.equal(r('U.labTab'),'scale');await a.click('st-bank','corrected');assert.equal(r('filteredQuestions().length'),44);assert.equal(r('U.view'),'practice');
 for(const h of [a,b,c,d,sharedReload,historyOnly])assert.deepEqual(h.errors,[]);
 if(process.env.AUDIT_GUIDES_OUTPUT)fs.writeFileSync(process.env.AUDIT_GUIDES_OUTPUT,r('JSON.stringify(CODE_GUIDES)'));
 if(process.env.AUDIT_RENDER_OUTPUT)fs.writeFileSync(process.env.AUDIT_RENDER_OUTPUT,JSON.stringify(rendered));
 console.log(JSON.stringify({pagesRendered:checks,chaptersCompleted:26,questionRecords:2260,beginnerSections:104,practicalExplanations:40,sharedProgress:'passed',missingOnlyQueue:'passed',optionalWrongReview:'passed',legacyChapterFallback:'passed',grading:'passed',readingResume:'passed',independentCodeFeedback:'passed',reloadAndDeadline:'passed',backupCompatibility:'passed',storageFailureNotice:'passed',runtimeErrors:0},null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
