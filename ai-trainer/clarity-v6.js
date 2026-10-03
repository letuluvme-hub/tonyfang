// v6: teach the background before the exercise; one submitted answer has one progress record.
// Original source material, IDs and storage keys remain available for existing backups.
function v6Terms(terms){return `<dl class="v6-definitions">${terms.map(([term,meaning])=>`<div><dt>${esc(term)}</dt><dd>${esc(meaning)}</dd></div>`).join('')}</dl>`;}
function v6Example(x,label='跟着看一遍'){return `<section class="v6-worked"><div class="v6-caption">教学示例 · 已给出完整过程</div><h3>${esc(label)}</h3><p class="v6-given">${esc(x.given)}</p><ol class="v6-walkthrough">${x.steps.map(s=>`<li>${esc(s)}</li>`).join('')}</ol><div class="v6-meaning"><h4>这个结果说明什么</h4><p>${esc(x.result)}</p></div></section>`;}
function v6Saved(id){
 if(S.answers[id])return S.answers[id];
 const q=Q.get(id);if(!q)return null;
 const records=[S.chapters[q.lesson],...(S.chapterHistory[q.lesson]||[])].filter(c=>c?.submitted[id]&&c.selections[id]?.length).sort((a,b)=>(b.finished||b.started)-(a.finished||a.started));
 if(!records.length)return null;
 const selected=records[0].selections[id];return {selected,correct:equal(selected,q.answer),time:records[0].finished||records[0].started,attempts:1};
}
const v6LegacyStatus=chapterStatus,v6LegacyStart=startChapter;
chapterStatus=function(id){const old=v6LegacyStatus(id),ids=chapterIds(id),answered=ids.filter(v6Saved),correct=answered.filter(x=>v6Saved(x).correct);return {...old,complete:answered.length===ids.length,best:Math.max(old.best||0,correct.length),answered:answered.length,correct:correct.length,total:ids.length,missing:ids.filter(x=>!v6Saved(x)),wrong:answered.filter(x=>!v6Saved(x).correct)};};
v5SectionStatus=function(id,part){const ids=v5SectionIds(id,part);return {answered:ids.filter(v6Saved).length,correct:ids.filter(x=>v6Saved(x)?.correct).length,total:ids.length};};
startChapter=function(id,mode='resume'){
 if(!L.has(id))return;
 if(mode==='restart'){v6LegacyStart(id,'restart');return;}
 const st=chapterStatus(id),ids=mode==='wrong'?st.wrong:st.missing;
 if(!ids.length){S.lastLesson=id;save();go('chapter-result',id);return;}
 const old=S.chapters[id],selections={};for(const qid of ids)if(old?.selections[qid])selections[qid]=[...old.selections[qid]];
 S.chapters[id]={mode:ids.length===12?'full':'wrong',ids:[...ids],index:0,selections,submitted:{},started:Date.now(),finished:null};S.lastLesson=id;save();go('chapter',id);
};
resumeMissing=function(id){startChapter(id,'resume');};
courseNext=function(){
 const id=L.has(S.lastLesson)?S.lastLesson:DATA.lessons.find(l=>!chapterStatus(l.id).complete)?.id||DATA.lessons[0].id;
 const st=chapterStatus(id),next=nextLesson(id);
 if(st.complete&&next)return {id:next.id,view:'lesson',text:'学习下一章',sub:next.title};
 if(st.complete)return {id,view:'chapter-result',text:'查看学习结果',sub:L.get(id).title};
 return {id,view:'lesson',text:S.lastLesson?'继续上次的小节':'开始第一节',sub:L.get(id).title};
};
chapterButton=function(id,cls='btn-primary'){const st=chapterStatus(id);return st.missing.length?btn('只补未答 '+st.missing.length+' 题','chapter-start',id,cls):slink('查看章节结果','chapter-result',id,'btn '+cls);};
function v6Next(id,part){const next=nextLesson(id);return part<3?slink('学习下一小节','section',id+'.'+(part+1),'btn btn-primary'):next?slink('学习下一章','section',next.id+'.0','btn btn-primary'):slink('回到课程目录','learn','','btn btn-primary');}
function v6Explanation(q){const g=CLARITY_GUIDES[q.lesson]?.[q.section];return `<div class="v6-answer-reading"><h3>答案与判断过程</h3><p class="v6-answer-text">${q.answer.map(key=>{const o=q.options.find(x=>x.key===key);return esc(key+' · '+o.text);}).join('<br>')}</p><p>${esc(q.explanation)}</p>${g?`<p class="small">本节规则 · ${esc(g.core)}</p>${slink('回看完整示例','section',q.lesson+'.'+q.section,'btn btn-small')}`:''}</div>`;}
sectionMarkup=function(l,s,i){
 const g=CLARITY_GUIDES[l.id][i],st=v5SectionStatus(l.id,i);
 return `<section class="knowledge-part v6-lesson" id="knowledge-${i}" tabindex="-1"><div class="part-heading"><span class="part-number">${String(i+1).padStart(2,'0')}</span><h2>${esc(s.title)}</h2></div><section class="v6-background"><h3>先了解这件事</h3><p>${esc(g.background)}</p></section><section class="v6-vocabulary"><h3>这里的几个词</h3>${v6Terms(g.terms)}</section>${v6Example(g.example)}${g.table?lessonTable(g.table):''}
 ${s.code?`<section class="v6-code-reading"><h3>把讲解对应到代码</h3><p>下面保留本节代码及给定输出。先按前面的概念找出输入与动作，再对照结果。</p><div class="code-header"><span>本节代码</span>${btn('复制代码','copy-part',l.id+'.'+i,'btn-small')}</div><pre class="codebox"><code>${esc(s.code)}</code></pre>${s.output?`<h4>给定输入对应的输出</h4><pre class="code-guide-sample">${esc(s.output)}</pre>`:''}${(g.codeNotes||[]).map(t=>`<p>${esc(t)}</p>`).join('')}</section>`:''}
 <div class="v5-next v6-exercise-entry"><div><strong>${st.answered===3?'本节练习已完成':'理解后，检查本节内容'}</strong><p>${st.answered===3?'已答 3 题，答对 '+st.correct+' 题。记录已计入章节，可直接继续学习。':st.answered?'还有 '+(3-st.answered)+' 题未答。已提交的题目保留，不要求重做。':'这三题对应本节主题。可以现在练，也可以先继续阅读。'}</p></div>${slink(st.answered===3?'查看已答题与解析':st.answered?'继续未答题':'做本节 3 题','section-check',l.id+'.'+i,'btn '+(st.answered===3?'':'btn-primary'))}</div></section>`;
};
const v6PreviousLesson=lessonPage;
lessonPage=function(){
 const l=L.get(U.id),i=Math.max(0,Math.min(3,U.lessonPart||0)),stage=LESSON_STAGE.get(l.id);
 if(U.lessonTab==='reference')return v6PreviousLesson()+`<section class="card section"><h2>原版扩展讲解</h2><p>保留原资料便于对照。当前学习顺序以小节正文为准，已答小节题计入章节。</p>${l.extension.sections.map(s=>`<details class="v5-detail"><summary>${esc(s.title)}</summary><div class="v51-detail-body">${paragraphHtml(s.text)}${s.example?paragraphHtml(s.example):''}${lessonTable(s.table)}</div></details>`).join('')}</section>`;
 const nav=`<nav class="st-subnav" aria-label="本章内容">${slink('小节学习','section',l.id+'.'+i,'st-subtab '+(U.lessonTab==='read'?'active':''))}${slink('章节进度与可选带练','lesson-drill',l.id,'st-subtab '+(U.lessonTab==='drill'?'active':''))}${slink('补充与来源','lesson-reference',l.id,'st-subtab')}</nav>`;
 if(U.lessonTab==='drill'){
  const st=chapterStatus(l.id),mods=guideModules(l.id);
  return title('理论学习',l.title,'小节练习与章节练习共用同一份记录。已答题无需再做一轮。')+nav+v6ChapterSummary(l)+`${mods.length?`<section class="section"><h2>可选 · 把知识对应到代码</h2><p>先看完整示范。需要检查自己能否写出关键代码时，再展开填空。</p><div class="grid-2">${mods.map(m=>`<article class="card"><span class="v6-caption">${codeState.solved[m.id]?'已有完成记录':'代码示范与可选填空'}</span><h3>${esc(m.title)}</h3><p>${esc(m.task)}</p>${slink('阅读代码示范','code-guide',m.id)}</article>`).join('')}</div></section>`:''}<div class="st-next-actions">${slink('回看本章讲解','section',l.id+'.'+i)}${v6Next(l.id,3)}</div>`;
 }
 return title('理论学习 · 阶段0'+(STAGES.indexOf(stage)+1),l.title,'从背景开始读。术语和完整示例都在正文中，练习放在讲解之后。')+nav+`<div class="st-lesson-layout"><aside class="st-lesson-toc"><h2>本章四个小节</h2><nav aria-label="本章小节">${l.extension.sections.map((s,n)=>{const st=v5SectionStatus(l.id,n);return `<a href="#section/${l.id}.${n}" class="st-lesson-part ${n===i?'active':''}" ${n===i?'aria-current="step"':''}>${n+1}. ${esc(s.title)}<span class="v5-status">${st.answered?'已答 '+st.answered+'/3 · 答对 '+st.correct:'先读讲解，再练习'}</span></a>`;}).join('')}</nav><details class="v6-prereqs"><summary>需要时补基础</summary><p>本节先解释直接用到的词。想从头学习相关内容，可打开下面课程。</p>${(PREREQUISITES[l.id]||[]).map(id=>slink(L.get(id).title,'lesson',id,'st-textlink')).join('')||'<p>这一章从入门概念开始。</p>'}</details></aside><article class="card reading st-focus-reading"><p class="v5-step-count">小节 ${i+1} / 4 · 背景 → 术语 → 完整示例</p>${sectionMarkup(l,l.extension.sections[i],i)}<div class="st-next-actions">${i?slink('上一小节','section',l.id+'.'+(i-1)):slink('阶段目录','learn',stage.id)}${v6Next(l.id,i)}</div></article></div>`;
};
function v6ChapterSummary(l){const st=chapterStatus(l.id);return `<section class="card v6-progress-card"><span class="v6-caption">小节与章节共用进度</span><h2>${st.complete?'本章练习已完成':'本章已答 '+st.answered+' / '+st.total+' 题'}</h2><p>已答 ${st.answered} / ${st.total} 题，其中 ${st.correct} 题答对。${st.complete?'可以直接学习下一章。':'下方入口只会出未答题。'}</p><div class="actions">${st.missing.length?chapterButton(l.id):''}${st.wrong.length?btn('可选 · 复习 '+st.wrong.length+' 道错题','chapter-wrong',l.id):''}${slink('查看分节进度','chapter-result',l.id)}</div></section>`;}
v5SectionCheckPage=function(){
 const [id,partText]=U.id.split('.'),part=Number(partText),l=L.get(id),ids=v5SectionIds(id,part),st=v5SectionStatus(id,part);
 return title('本节练习',l.extension.sections[part].title,'提交一次就计入章节进度。完成后直接学下一节；错题可按需要复习。')+`<div class="v5-quiz"><div class="v5-next"><div><strong>已答 ${st.answered} / 3 题 · 答对 ${st.correct} 题</strong><p>${st.answered===3?'本节三题已完成，无需再做整章同一组题。':'下面保留已答记录，只需完成未答题。'}</p></div>${slink('回看本节','section',U.id)}</div>${ids.map((qid,n)=>{
  const q=Q.get(qid),saved=v6Saved(qid),edit=U.v6Editing===qid,sel=U.drafts[qid]||saved?.selected||[];
  if(saved&&!edit)return `<article class="card question-card v6-saved-question"><div class="tagrow">${tag('第 '+(n+1)+' / 3 题')}${tag(saved.correct?'已答对':'已作答 · 建议回看',saved.correct?'green':'amber')}</div><h2>${esc(q.stem)}</h2><p class="small">你的选择 ${esc(saved.selected.join('、'))} · 已计入章节</p><details class="v5-detail" ${!saved.correct||U.v6JustAnswered===qid?'open':''}><summary>查看这一题的解析</summary><div class="v51-detail-body">${v6Explanation(q)}${btn('可选 · 修改这题答案','v6-edit-answer',qid,'btn-small')}</div></details></article>`;
  return `<article class="card question-card"><div class="tagrow">${tag('第 '+(n+1)+' / 3 题')}${tag(TYPE[q.type])}</div><h2>${esc(q.stem)}</h2><p class="small">${q.type==='multi'?'请选择全部正确项。':'请选择一个答案。'}</p><div class="options" role="group" aria-label="第${n+1}题选项">${q.options.map(o=>`<button id="v6_option_${qid}_${o.key}" class="option ${sel.includes(o.key)?'selected':''}" data-action="st-section-select" data-id="${qid}" data-key="${o.key}" aria-pressed="${sel.includes(o.key)}"><span class="letter">${o.key}</span><span>${esc(o.text)}</span></button>`).join('')}</div>${btn('提交这一题','st-section-submit',qid,'btn-primary')}</article>`;
 }).join('')}<section class="card"><h2>${st.answered===3?'本节三题已完成':'还剩 '+(3-st.answered)+' 题未答'}</h2><p>${st.answered===3?'作答已计入本章 12 题。可以继续学习，复习错题由你决定。':'学习下一节不会清空当前记录，未答题可以稍后补齐。'}</p><div class="actions">${v6Next(id,part)}${slink('查看章节进度','chapter-result',id)}</div></section></div>`;
};
const v6Record=recordAnswer;
recordAnswer=function(q,a){v6Record(q,a);U.v6JustAnswered=q.id;if(U.v6Editing===q.id)U.v6Editing=null;};
document.addEventListener('click',event=>{const e=event.target.closest('[data-action]');if(e?.dataset.action!=='v6-edit-answer'||U.view!=='section-check')return;const [id,p]=U.id.split('.'),qid=e.dataset.id;if(!v5SectionIds(id,Number(p)).includes(qid))return;U.v6Editing=qid;U.drafts[qid]=[...(v6Saved(qid)?.selected||[])];render(true);});
const v6OldChapterQuestion=chapterQuestionPage;
chapterQuestionPage=function(){
 const c=S.chapters[U.id];if(!c||c.finished!==null)return chapterResultPage();
 const q=Q.get(c.ids[c.index]),sent=c.submitted[q.id];
 let html=v6OldChapterQuestion();
 html=html.replace('错题复习不替代整章12题完成记录','作答统一计入章节').replaceAll('错题复习','本轮练习').replace('本轮固定'+c.ids.length+'题。答案提交后即可看解析；查看本章结果后，可以直接进入下一章。','本轮 '+c.ids.length+' 题。已保存的小节答案计入章节，不需要额外重做。');
 if(sent)html=html.replace(`<p>${esc(q.explanation)}</p>`,v6Explanation(q));
 return html;
};
chapterResultPage=function(){
 const l=L.get(U.id),st=chapterStatus(l.id);
 return title('章节学习结果',l.title,'这里合并展示本章小节与章节练习的记录。完成代表已经作答，答对题数另行显示。')+v6ChapterSummary(l)+`<div class="st-next-actions">${slink('返回讲解','lesson',l.id)}${v6Next(l.id,3)}</div><section class="section"><h2>按小节查看</h2><div class="grid-2 chapter-breakdown">${l.extension.sections.map((s,i)=>{const part=v5SectionStatus(l.id,i);return `<article class="card"><span class="v6-caption">小节 ${i+1} · 已答 ${part.answered}/3 · 答对 ${part.correct}</span><h3>${esc(s.title)}</h3><div class="actions">${slink('回看讲解','section',l.id+'.'+i)}${slink(part.answered===3?'查看已答题':'补本节未答题','section-check',l.id+'.'+i)}</div></article>`;}).join('')}</div></section><details class="card section v6-optional"><summary>可选 · 重新检查整章</summary><p>这会开启一次新的 12 题练习。已有学习记录继续保留，日常学习无需使用。</p>${btn('主动重做本章 12 题','chapter-restart',l.id,'btn-small')}</details>`;
};
const v6OldLearn=learnPage,v6OldHome=homePage,v6OldTraining=trainingPage;
learnPage=function(){return v6OldLearn().replace('先学一节，再用三道题检查','先弄懂背景，再看完整例子').replace('读要点、看例子、自己判断。学完四节后，可用整章12题再检查一次。','每节先解释背景和术语，再展示已知数据、处理过程与结果。小节题计入章节，完成后直接继续。');};
homePage=function(){return v6OldHome().replace('每次学一个知识点，用三道题检查理解。动手时跟着一个步骤做，再核对实际结果。','从背景和术语开始，看清一个例子怎样得到结果，再用对应练习检查理解。已答题自动计入章节。').replace('读要点 → 想例子 → 做本节 3 题 → 进入下一节','读背景 → 看完整示例 → 按需练习 → 继续下一节').replace('再给小例子和对应练习','展示完整推导与对应练习').replace('章完成整章题组','章已完成练习');};
trainingPage=function(){return v6OldTraining().replace('按四个小节做固定12题，结果页指出需要回看的小节。','小节作答直接计入章节，只补未答题，错题可选复习。');};
courseRow=function(l){const st=chapterStatus(l.id);return `<article class="st-course"><div class="st-course-main"><span class="st-course-number">${String(DATA.lessons.indexOf(l)+1).padStart(2,'0')}</span><div class="st-course-copy"><h3>${slink(l.title,'lesson',l.id,'st-textlink')}</h3><p>${esc(CLARITY_GUIDES[l.id][0].background)}</p><div class="small muted">4 小节 · 已答 ${st.answered}/12 · 答对 ${st.correct}${st.complete?' · 练习已完成':''}</div></div>${slink('学习','lesson',l.id)}</div><details class="st-topic-list"><summary>查看本章四个小节</summary><ol>${l.extension.sections.map((s,i)=>`<li>${slink(s.title,'section',l.id+'.'+i,'st-textlink')}</li>`).join('')}</ol></details></article>`;};
v5TaskTabs=function(p,active){return `<nav class="st-subnav" aria-label="任务学习步骤">${[['prepare','1 理解任务与准备'],['step-0','2 看示范与操作'],['verify','3 核对与交付'],['reference','原题与参考']].map(([v,t])=>v5TaskLink(p.id,v,t,'st-subtab '+(active===v||active.startsWith('step-')&&v==='step-0'?'active':''))).join('')}</nav>`;};
const v6PreviousCase=casePage;
casePage=function(){
 const p=P.get(U.id);if(!p)return '<p>任务不存在。</p>';
 const g=TASK_GUIDES[p.id],unit=CASE_READERS.units[p.unit],brief=CASE_READERS.tasks[p.id],tab=U.caseTab||'prepare';
 if(!['prepare','step-0','step-1','step-2','step-3','step-4'].includes(tab))return v6PreviousCase();
 const header=title('实操任务 '+p.id,p.title,g?'先读懂这个任务，再运行完整示例，最后分步核对。':'先用教学例子理解方法，再对照本题材料与交付要求。')+v5TaskTabs(p,tab);
 if(tab==='prepare'){
  const files=[...new Set((p.task.match(/[A-Za-z0-9][A-Za-z0-9_.-]*\.(?:csv|xlsx|ipynb|onnx|jpg|png|txt|docx|pkl|html)/gi)||[]))];
  return header+`<article class="card v5-operation v6-case-reading"><h2>这项任务在做什么</h2><p>${esc(g?.background||brief?.background||unit.background)}</p><h3>先认清材料里的词</h3>${v6Terms(g?.terms||unit.terms)}<div class="v5-contract"><section><h3>输入材料</h3><p class="v5-files">${g?esc(g.input):esc(files.join('、')||'按原题取得数据文件或答题模板')}</p></section><section><h3>最终要得到什么</h3><p>${esc(g?.check||unit.background)}</p>${g?`<p class="v5-files">结果保存到 <code>${esc(g.output)}</code></p>`:''}</section></div>
  ${g?`<section class="v6-run-guide"><h3>怎样运行这份教学示例</h3><p>首次使用先打开环境准备页。网页负责讲解与记录，Python 在你的电脑上运行。</p><p>下载并完整解压实训包后，在包含 <code>labs.py</code> 的文件夹执行下面命令。它会完成整个任务并写出结果；无需为每个讲解步骤重复执行。</p><pre class="codebox"><code>.venv\\Scripts\\python.exe labs.py ${g.slug}</code></pre><p>macOS / Linux 对应命令为 <code>.venv/bin/python labs.py ${g.slug}</code>。</p><p>也可打开 <code>notebooks/${esc(g.notebook)}</code>。Notebook 是把说明、代码和输出放在一起的文件。本包依次运行三个代码单元格，分别准备环境、定义完整函数、调用函数。定义函数时尚未执行任务，运行 <code>result = ${g.slug==='onnx'?'onnx_demo':g.slug}()</code> 后才会生成结果。</p><div class="actions"><a class="btn btn-primary" href="./practice-pack-v3.2.zip" download>下载带完整讲解的实训包</a>${slink('查看环境准备','setup')}</div></section>`:`<section class="v6-run-guide"><h3>本题怎么展开</h3><ol class="v6-walkthrough">${(brief?.steps||[]).map(s=>`<li>${esc(s)}</li>`).join('')}</ol><p>当前保留了原题任务文字与评分表，原数据、模型或模板需另行取得。下一页先用同类小例子解释方法，不把示例数字当作本题运行结果。</p></section>`}
  <div class="v5-next"><div><strong>接下来先看完整示范</strong><p>${g?'每一步先解释原因与结果，再核对代码和实际输出。':'示例会完整给出输入、处理过程与结果含义。'}</p></div>${v5TaskLink(p.id,'step-0','进入讲解与操作','btn btn-primary')}</div><div class="actions">${v5TaskLink(p.id,'reference','查看原题要求与参考')}</div></article>`;
 }
 if(!g)return header+`<article class="card v5-operation v6-case-reading"><h2>先把方法看懂</h2><p>${esc(unit.background)}</p>${v6Terms(unit.terms)}${v6Example(unit.example,'一个同类任务的完整示例')}<h3>回到本题，按这个顺序做</h3><ol class="v6-walkthrough">${(brief?.steps||[]).map(s=>`<li>${esc(s)}</li>`).join('')}</ol><p class="source-line">上面的数字属于教学示意。本题实际结果需要取得原材料后运行或撰写。</p>${v5Note('v5_plan_'+p.id,'记录本题输入、实际处理和结果')}<div class="actions">${v5TaskLink(p.id,'reference','对照原题与评分要求')}${v5TaskLink(p.id,'verify','进入交付检查','btn btn-primary')}</div></article>`;
 const i=Math.max(0,Math.min(4,Number(tab.slice(5))||0)),s=g.steps[i];
 return header+`<div class="v5-task-layout"><nav class="v5-stepnav" aria-label="操作步骤">${g.steps.map((step,n)=>`<a href="#case/${p.id}/step-${n}" ${n===i?'aria-current="step"':''}>${n+1}. ${esc(step.title)}<span class="v5-status">${S.checks['v5_step_'+p.id+'_'+n]?'已核对实际结果':'讲解与结果核对'}</span></a>`).join('')}</nav><article class="card v5-operation v6-case-reading"><p class="v5-step-count">步骤 ${i+1} / 5 · ${esc(g.notebook)}</p><h2>${esc(s.title)}</h2><section class="v6-background"><h3>这一步为什么要做</h3><p>${esc(s.why)}</p></section>${v6Example(s.example,'先看清处理过程')}${s.code?`<section class="v6-code-reading"><h3>在实训代码中对应哪里</h3><p>${esc(s.codeContext)}</p><pre class="codebox"><code>${esc(s.code)}</code></pre>${s.codeNotes.map(t=>`<p>${esc(t)}</p>`).join('')}</section>`:''}<h3>现在核对自己的结果</h3><ol>${s.actions.map(t=>`<li>${esc(t)}</li>`).join('')}</ol><div class="v5-result"><h3>应该看到什么</h3><p>${esc(s.expect)}</p></div><section class="v6-recovery"><h3>结果不一致时</h3><p>${esc(s.trouble)}</p></section>${v5Check('v5_step_'+p.id+'_'+i,'我已运行并核对实际结果','看完讲解无需勾选。这里仅记录你在电脑上的自查。')}${v5Note('v5_result_'+p.id+'_'+i,'本步实际结果与待查问题')}<div class="st-next-actions">${v5TaskLink(p.id,i?'step-'+(i-1):'prepare',i?'上一步':'返回准备')}${v5TaskLink(p.id,i<4?'step-'+(i+1):'verify',i<4?'下一步':'核对交付文件','btn btn-primary')}</div></article></div>`;
};
const v6CodePart={syntax:1,table:0,mask:2,clean:1,group:0,bins:1,patient:1,labels:0,split:1,fit:0,metrics:0,smote:1,image:1,topk:2};
const v6PreviousCode=codeGuidePage;
codeGuidePage=function(){
 const m=CODE_GUIDES.find(x=>x.id===U.id);if(!m)return v6PreviousCode();
 const g=CLARITY_GUIDES[m.lesson][v6CodePart[m.id]],draft=codeState.drafts[m.id]||'',checked=codeState.checkedDrafts[m.id]!==undefined&&codeState.checkedDrafts[m.id]===draft,correct=checked&&[m.answer,...(m.aliases||[])].some(x=>codeNorm(x)===codeNorm(draft)),revealed=!!codeState.revealed[m.id];
 return title('编程示范与可选练习',m.title,'先读完整代码与解释。需要检查自己能否写出关键一行时，再展开填空。网页不执行 Python。')+`<article class="card v5-operation v6-code-guide"><h2>这段代码用来做什么</h2><p>${esc(g.background)}</p>${v6Terms(g.terms)}<h3>给定输入与目标</h3><p>${esc(m.task)}</p><pre class="code-guide-sample">${esc(m.sample)}</pre><h3>处理过程</h3><ol class="v6-walkthrough">${m.steps.map(s=>`<li>${esc(s)}</li>`).join('')}</ol><h3>完整示范代码</h3><pre class="codebox"><code>${esc(m.code)}</code></pre><h3>为什么得到这个结果</h3><p>${esc(m.explain)}</p><pre class="code-guide-sample">${esc(m.output)}</pre>${slink('回看这部分的完整概念示例','section',m.lesson+'.'+v6CodePart[m.id])}
 <details class="v5-detail v6-optional" ${draft||revealed||checked?'open':''}><summary>${codeState.solved[m.id]?'已有答对记录 · 可选再检查':'可选 · 自己写关键一行'}</summary><div class="v51-detail-body"><p>这一项为可选代码练习。读完示范可以直接继续，不影响章节进度。</p><pre class="code-guide-template">${esc(m.template)}</pre><label for="codeAnswer">只填空白处</label><div class="code-guide-entry"><input id="codeAnswer" data-code-input="${m.id}" maxlength="200" autocomplete="off" spellcheck="false" value="${esc(draft)}" placeholder="在此写代码或参数"><button class="btn btn-primary" data-code-action="check">检查这一空</button></div><div class="actions"><button class="btn" data-code-action="hint">看提示</button><button class="btn" data-code-action="reveal">查看参考答案</button></div>${checked?`<p class="code-guide-feedback ${correct?'good':''}" role="status">${correct?'这一空写对了。可以继续学习。':!codeNorm(draft)?'请先填写空白处，再检查答案。':'本次填写未匹配示例写法。请对照上面的完整代码和解释。其他等价写法可自行核对。'}</p>`:''}${U.codeHint===m.id?`<p>${esc(m.hint)}</p>`:''}${revealed||correct?`<p>参考写法 <code>${esc(m.answer)}</code></p>`:''}</div></details><div class="v5-next"><div><strong>在完整任务中使用</strong><p>${esc(m.transfer)}</p></div>${m.caseId?v5TaskLink(m.caseId,'prepare','查看相关实操'):slink('返回章节','lesson-drill',m.lesson)}</div><p class="source-line">教学代码依据 ${m.refs.map(([name,url])=>`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(name)}</a>`).join(' · ')}</p></article>`;
};
const v6PreviousSetup=v5SetupPage;
v5SetupPage=function(){return v6PreviousSetup().replace('<h2>1. 下载完整材料</h2>','<section class="v6-background"><h2>先分清网页与运行环境</h2><p>这个网页展示讲解并保存学习记录。运行实训代码需要电脑上的 Python，安装库后才能读取表格和执行模型。</p><p>终端是输入命令的窗口。虚拟环境是这个项目单独使用的 Python 与依赖目录。Notebook 是包含说明、代码单元格和输出的 .ipynb 文件；不使用 Notebook 时，也能用下面命令执行同一套完整代码。</p></section><h2>1. 下载完整材料</h2>').replace('需要逐格运行时，用 JupyterLab 或 VS Code 打开对应 Notebook。','使用 Notebook 时，从上到下运行三个代码单元格。第二个单元格只定义函数，第三个调用函数后才执行完整任务。配套讲解解释每个处理阶段。');};
footer=function(){return `<footer class="footer">人工智能训练师三级 · v6.0 · 从背景到完整示例<br>小节作答直接计入章节。学习记录保存在当前浏览器。${slink('备份进度','resources','backup','st-inline-link')} · ${slink('资料来源','resources','sources','st-inline-link')}</footer>`;};
