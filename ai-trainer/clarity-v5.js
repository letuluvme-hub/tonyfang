// v5. Chinese teaching adapts STE principles; it does not claim English STE conformance.
// CLARITY_GUIDES and TASK_GUIDES are embedded by build-clarity.py.
function v51Icon(path){return '<svg class="v51-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+path+'</svg>';}
NAV.splice(0,NAV.length,
 ['home',v51Icon('<path d="m3 10 9-7 9 7v10H3Z"/><path d="M9 20v-7h6v7"/>'),'学习起点'],
 ['learn',v51Icon('<path d="M3 4h6a4 4 0 0 1 3 1 4 4 0 0 1 3-1h6v16h-6a4 4 0 0 0-3 1 4 4 0 0 0-3-1H3Z"/><path d="M12 5v16M6 9h3m6 0h3M6 13h3m6 0h3"/>'),'理论学习'],
 ['practical',v51Icon('<rect x="3" y="4" width="18" height="14" rx="2"/><path d="m7 8 3 3-3 3m6 0h4M9 21h6m-3-3v3"/>'),'实操训练'],
 ['train-hub',v51Icon('<path d="M14 4H5v17h14v-9M9 13l1-4 8-8 3 3-8 8Zm-3 4h7"/>'),'练习考试'],
 ['notebook',v51Icon('<path d="M5 3h14v19l-7-4-7 4Z"/><path d="M9 7h6M9 11h6"/>'),'复习与资料']);
Object.assign(PRIMARY_AREA,{learn:'learn',lesson:'learn',chapter:'learn','chapter-result':'learn','section-check':'learn',resources:'notebook',outline:'notebook',lab:'notebook',search:'notebook',setup:'practical'});
const v5OriginalLesson=lessonPage,v5OriginalPractical=practicalPage,v5OriginalCase=casePage,v5OriginalCode=codeGuidePage,v5OriginalResources=resourcesPage;
function v5SectionIds(lid,part){return DATA.questions.filter(q=>q.source==='chapter'&&q.lesson===lid&&q.section===part).map(q=>q.id);}
function v5SectionStatus(lid,part){const ids=v5SectionIds(lid,part);return {answered:ids.filter(id=>S.answers[id]).length,correct:ids.filter(id=>S.answers[id]?.correct).length,total:ids.length};}
function v5Check(key,label,sub=''){return `<label class="v5-check"><input type="checkbox" data-check="${esc(key)}" ${S.checks[key]?'checked':''}><span>${esc(label)}${sub?'<small>'+esc(sub)+'</small>':''}</span></label>`;}
function v5Note(key,label){return `<div class="field v5-note"><label for="note_${esc(key)}">${esc(label)} · 自动保存</label><textarea id="note_${esc(key)}" data-note="${esc(key)}" rows="4" maxlength="20000" placeholder="写下操作、实际结果和仍不清楚的地方。">${esc(S.notes[key]||'')}</textarea></div>`;}
function v5TaskDone(id){const g=TASK_GUIDES[id];return g?g.steps.filter((_,i)=>S.checks['v5_step_'+id+'_'+i]).length:0;}
function v5TaskLink(id,part,label,cls='btn'){return slink(label,'case',id+'/'+part,cls);}
function v5TaskTabs(p,active){return `<nav class="st-subnav" aria-label="任务学习步骤">${[['prepare','1 准备材料'],['step-0',TASK_GUIDES[p.id]?'2 按步骤做':'2 拆解任务'],['verify','3 核对与交付'],['reference','原题与参考']].map(([v,t])=>v5TaskLink(p.id,v,t,'st-subtab '+(active===v||active.startsWith('step-')&&v==='step-0'?'active':''))).join('')}</nav>`;}
contextNav=function(){
 const area=PRIMARY_AREA[U.view]||'home',current=NAV.find(n=>n[0]===area)||NAV[0];
 if(['lesson','chapter','chapter-result','section-check'].includes(U.view)){const lid=U.id.split('.')[0],l=L.get(lid),stage=l&&LESSON_STAGE.get(lid);return `<nav class="st-breadcrumb" aria-label="当前位置">${slink('理论学习','learn')}<span>›</span>${stage?slink(stage.name,'learn',stage.id):''}<span>›</span><span>${l?esc(l.title):'小节练习'}</span></nav>`;}
 if(U.view==='case'||U.view==='setup')return `<nav class="st-breadcrumb" aria-label="当前位置">${slink('实操训练','practical')}<span>›</span><span>${U.view==='setup'?'环境准备':esc(U.id+' '+P.get(U.id)?.title)}</span></nav>`;
 const menus={'train-hub':[['train-hub','选择练习'],['code-guide','编程带练'],['practice','自由刷题'],['completion','原题精解'],['exam','理论模考']],notebook:[['notebook','错题与笔记'],['resources','资料与设置'],['lab','概念实验与术语'],['outline','考点索引']]};
 return menus[area]?`<nav class="st-subnav" aria-label="${esc(current[2])}子导航">${menus[area].map(([v,t])=>slink(t,v,'','st-subtab '+(U.view===v?'active':''))).join('')}</nav>`:'';
};
homePage=function(){
 const next=courseNext(),stats=answerStats(),first=DATA.lessons[0],resume=!!S.lastLesson;
 return `<header class="v5-intro v51-home-head"><div><span class="v5-label">人工智能训练师 · 三级</span><h1>理论学清楚，<br><span>实操做出来。</span></h1><p>每次学一个知识点，用三道题检查理解。动手时跟着一个步骤做，再核对实际结果。</p></div><aside class="v51-overview" aria-label="学习内容概览"><p>从理解到独立完成</p><dl><div><dt>知识小节</dt><dd>104</dd></div><div><dt>分步实训</dt><dd>06</dd></div><div><dt>编程带练</dt><dd>14</dd></div></dl></aside></header>
 <section class="v5-resume"><div><strong>${resume?'继续上次的学习':'第一次来，从入门开始'}</strong><p>${resume?esc(next.sub):'先分清样本、特征和目标，再读数据处理与模型课程。'}</p></div>${btn(resume?next.text:'开始第一节','course-continue','','btn-primary')}</section>
 <div class="v5-paths"><article class="v5-path"><span class="v51-path-index" aria-hidden="true">01</span><span class="v5-label">理解概念与判断题目</span><h2>理论学习</h2><p>26 章按六阶段排列。每小节先讲清概念，再给小例子和对应练习。</p><p class="small">读要点 → 想例子 → 做本节 3 题 → 进入下一节</p>${slink('进入理论课程','learn','','btn btn-primary')}</article>
 <article class="v5-path"><span class="v51-path-index" aria-hidden="true">02</span><span class="v5-label">运行代码与完成交付</span><h2>实操训练</h2><p>6 套教学实训逐步带做。每步列出操作、预期结果和出错后的检查方法。</p><p class="small">准备材料 → 按步骤做 → 核对结果 → 检查交付文件</p>${slink('进入实操任务','practical','','btn btn-primary')}</article></div>
 <section class="v5-small-grid"><article class="card"><h3>已经学过，直接练</h3><p>选择编程填空、原题练习或限时模考。</p>${slink('选择练习','train-hub')}</article><article class="card"><h3>查看薄弱处</h3><p>${stats.wrong} 道错题待复习；${completedChapters()} / 26 章完成整章题组。</p>${slink('打开我的复习','notebook')}</article><article class="card"><h3>查术语或备份进度</h3><p>学习记录保存在当前浏览器，换设备前请导出。</p>${slink('资料与设置','resources')}</article></section>`;
};
learnPage=function(){
 const selected=STAGES.find(s=>s.id===U.id),active=selected||LESSON_STAGE.get(courseNext().id),stages=selected?[selected]:STAGES;
 return title('理论学习','先学一节，再用三道题检查','读要点、看例子、自己判断。学完四节后，可用整章12题再检查一次。')+
 `<nav class="st-stage-tabs" aria-label="学习阶段">${slink('全部阶段','learn','','st-subtab '+(!selected?'active':''))}${STAGES.map((s,i)=>slink('0'+(i+1)+' '+s.name,'learn',s.id,'st-subtab '+(s===selected?'active':''))).join('')}</nav>`+
 stages.map(s=>`<details class="st-module" ${s===active||selected?'open':''}><summary><span class="st-number">0${STAGES.indexOf(s)+1}</span><span><strong>${esc(s.name)}</strong><small>${esc(s.goal)}</small></span><span class="st-module-count">${stageCount(s)}/${stageLessons(s).length}章</span></summary><div class="st-module-body">${s.groups.map(([label,ids])=>`<h2 class="st-group-heading">${esc(label)}</h2>${ids.map(id=>courseRow(L.get(id))).join('')}`).join('')}<div class="st-stage-check"><h3>这一阶段用在哪里</h3><p>${esc(s.check)}</p><div class="actions">${s.cases.map(id=>v5TaskLink(id,'prepare','练 '+DATA.labKit.labs.find(l=>l.id===id).title)).join('')}</div></div></div></details>`).join('');
};
sectionMarkup=function(l,s,i){
 const g=CLARITY_GUIDES[l.id][i],status=v5SectionStatus(l.id,i);
 const terms=DATA.glossary.filter(t=>(g.core+' '+s.text).includes(t.term.split(/[／ /]/)[0])).slice(0,4);
 return `<section class="knowledge-part" id="knowledge-${i}" tabindex="-1"><div class="part-heading"><span class="part-number">${String(i+1).padStart(2,'0')}</span><h2>${esc(s.title)}</h2></div>
 <div class="v5-section-lead"><span class="v5-label">本节要点</span><p>${esc(g.core)}</p></div>
 <div class="v5-example"><h3>用一个小例子理解</h3><p>${esc(g.try)}</p><details><summary>先自己想，再展开核对</summary><p>${esc(g.check)}</p></details></div>
 ${s.code?`<div class="code-header"><span>对照本节代码</span>${btn('复制代码','copy-part',l.id+'.'+i,'btn-small')}</div><pre class="codebox"><code>${esc(s.code)}</code></pre>${s.output?`<div class="example-output"><div class="micro-label">预期输出</div><pre>${esc(s.output)}</pre></div>`:''}`:''}
 <details class="v5-detail"><summary>完整解释${s.table?'与对照表':''}</summary><div class="v51-detail-body">${paragraphHtml(s.text)}${s.example?`<div class="worked-example">${paragraphHtml(s.example)}</div>`:''}${lessonTable(s.table)}${!s.code&&s.output?`<pre class="codebox">${esc(s.output)}</pre>`:''}</div></details>
 ${terms.length?`<details class="v5-terms"><summary>本节术语</summary><dl>${terms.map(t=>`<dt>${esc(t.term)}</dt><dd>${esc(t.text)}</dd>`).join('')}</dl></details>`:''}
 <div class="v5-next"><div><strong>现在用三道题检查理解</strong><p>${status.answered?'已保存 '+status.answered+'/3 题，其中 '+status.correct+' 题答对。':'提交后显示解析；做完可直接进入下一节。'}</p></div>${slink('做本节 3 题','section-check',l.id+'.'+i,'btn btn-primary')}</div></section>`;
};
lessonPage=function(){
 if(U.lessonTab!=='read')return v5OriginalLesson();
 const l=L.get(U.id),stage=LESSON_STAGE.get(l.id),i=Math.max(0,Math.min(3,U.lessonPart||0));
 return title('理论学习 · 阶段0'+(STAGES.indexOf(stage)+1),l.title,l.extension.goal)+
 `<nav class="st-subnav" aria-label="本章内容">${slink('小节学习','section',l.id+'.'+i,'st-subtab active')}${slink('整章练习与编程','lesson-drill',l.id,'st-subtab')}${slink('补充与来源','lesson-reference',l.id,'st-subtab')}</nav>
 <div class="st-lesson-layout"><aside class="st-lesson-toc"><h2>本章四个小节</h2><nav aria-label="本章小节">${l.extension.sections.map((s,n)=>{const st=v5SectionStatus(l.id,n);return `<a href="#section/${l.id}.${n}" class="st-lesson-part ${n===i?'active':''}" ${n===i?'aria-current="step"':''}>${n+1}. ${esc(s.title)}<span class="v5-status">${st.answered?'已答 '+st.answered+'/3 · 答对 '+st.correct:'本节 3 题待练习'}</span></a>`;}).join('')}</nav><details class="v5-terms"><summary>需要的前置知识</summary>${(PREREQUISITES[l.id]||[]).map(id=>`<p>${slink(L.get(id).title,'lesson',id,'st-textlink')}</p>`).join('')||'<p>无需前置课程。</p>'}</details></aside>
 <article class="card reading st-focus-reading"><p class="v5-step-count">小节 ${i+1} / 4 · 先理解，再练习</p>${sectionMarkup(l,l.extension.sections[i],i)}<div class="st-next-actions">${i?slink('上一小节','section',l.id+'.'+(i-1)):slink('阶段目录','learn',stage.id)}${i<3?slink('继续读下一小节','section',l.id+'.'+(i+1)):slink('本章练习与编程','lesson-drill',l.id)}</div></article></div>`;
};
function v5SectionCheckPage(){
 const [lid,partRaw]=U.id.split('.'),part=Number(partRaw),l=L.get(lid),ids=v5SectionIds(lid,part),st=v5SectionStatus(lid,part);
 return title('本节练习',l.extension.sections[part].title,'只练对应的三道教学题。逐题提交后看解释；这里的作答记录与整章题组完成记录分别统计。')+
 `<div class="v5-quiz"><div class="v5-next"><div><strong>已保存 ${st.answered} / 3 题</strong><p>已保存的答案中有 ${st.correct} 题正确。可修改选项后重新提交。</p></div>${slink('回看本节','section',U.id)}</div>
 ${ids.map((id,index)=>{const q=Q.get(id),sel=draftFor(q),saved=S.answers[id],shown=!!saved&&equal(sel,saved.selected);return `<article class="card question-card"><div class="tagrow">${tag('第 '+(index+1)+' / 3 题') }${tag(TYPE[q.type])}</div><h2>${esc(q.stem)}</h2><div class="options" role="group" aria-label="第${index+1}题选项">${q.options.map(o=>`<button class="option ${sel.includes(o.key)?'selected':''}" data-action="st-section-select" data-id="${id}" data-key="${o.key}" aria-pressed="${sel.includes(o.key)}"><span class="letter">${o.key}</span><span>${esc(o.text)}</span></button>`).join('')}</div>${btn(shown?'重新提交':'提交这一题','st-section-submit',id,'btn-primary')}${shown?`<div class="answer-box ${saved.correct?'':'wrong'}" role="status"><h3>${saved.correct?'这题答对了':'回看这条规则'}</h3><p>教学参考答案 ${formatAnswer(q,q.answer)}</p><p>${esc(q.explanation)}</p>${slink('返回对应讲解','section',U.id,'btn btn-small')}</div>`:''}</article>`;}).join('')}
 <section class="card"><h2>${st.answered===3?'本节三题已完成':'还剩 '+(3-st.answered)+' 题未提交'}</h2><p>${st.answered===3?(st.correct===3?'可以进入下一节。':'先回看错题解析，再继续下一节。'):'可以继续作答，或先回到讲解。'}</p><div class="actions">${slink('回看本节','section',U.id)}${part<3?slink('学习下一小节','section',lid+'.'+(part+1),'btn btn-primary'):slink('进入本章整合练习','lesson-drill',lid,'btn btn-primary')}</div></section></div>`;
}
function v5SetupPage(){
 return title('实操准备','先跑通第一个任务','使用 Python 3.12 可对齐实训包记录的验证环境。安装依赖需要网络，教学数据已在包内。')+
 `<div class="card v5-setup"><h2>1. 下载完整材料</h2><p>下载后解压整个文件夹。保留 data、notebooks 和 outputs 的目录关系。</p><a class="btn btn-primary" href="./practice-pack-v3.2.zip" download>下载教学实训包</a>
 <h2>2. 在项目文件夹打开终端</h2><p>进入 AI-trainer-teaching-v3.2 文件夹。此处应能看到 labs.py 和 requirements-tested.txt。</p>
 <h2>3. 创建独立运行环境</h2><p>Windows 可在命令提示符或 PowerShell 中逐行执行。第二行可能需要几分钟。</p><pre class="codebox"><code>python -m venv .venv
.venv\\Scripts\\python.exe -m pip install -r requirements-tested.txt</code></pre>
 <details><summary>macOS / Linux 命令</summary><pre class="codebox"><code>python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-tested.txt</code></pre></details>
 <h2>4. 运行患者统计</h2><pre class="codebox"><code>.venv\\Scripts\\python.exe labs.py patient</code></pre><p>macOS / Linux 使用 <code>.venv/bin/python labs.py patient</code>。</p>
 <h2>5. 核对实际结果</h2><p>打开 outputs/01_patient/summary.json。应看到 total 为 12、known 为 11、high 为 5、unknown 为 1。</p>
 <details class="v5-recovery"><summary>没有运行成功，先检查这里</summary><p>找不到 python 时，先确认 Python 已安装且终端能运行 python --version。找不到 labs.py 时，检查终端当前目录。提示缺少库时，用上面的虚拟环境解释器重新安装依赖。不要只复制一个 Notebook 到别处。</p></details>
 <p class="source-line">运行会更新包内教学输出。页面只记录学习与自查，不在浏览器执行 Python。需要逐格运行时，用 JupyterLab 或 VS Code 打开对应 Notebook。</p><div class="actions">${v5TaskLink('1.1.1','step-0','开始患者统计带练','btn btn-primary')}${slink('返回实操目录','practical')}</div></div>`;
}
practicalPage=function(){
 const tab=['tasks','exam'].includes(U.id)?U.id:'guided';
 if(tab!=='guided')return v5OriginalPractical();
 const ids=['1.1.1','2.1.1','2.2.1','3.1.1','3.2.1','4.2.1'];
 const active=S.activeSkill?`<div class="card section"><h2>${S.activeSkill.finished?'上次操作演练':'操作演练计时中'}</h2><div id="skillTimer" class="timer">--:--</div><div class="actions">${S.activeSkill.ids.map(id=>v5TaskLink(id,'prepare',id)).join('')}${!S.activeSkill.finished?btn('结束计时','finish-skill'):''}</div></div>`:'';
 return title('实操训练','每次做一步，完成后核对结果','先准备运行环境，再做六套教学任务。每项任务分为准备、操作和交付检查。')+
 `<nav class="st-subnav" aria-label="实操训练">${slink('6 套分步实训','practical','','st-subtab active')}${slink('40 项原任务','practical','tasks','st-subtab')}${slink('限时操作演练','practical','exam','st-subtab')}</nav>${active}
 <section class="v5-resume"><div><strong>还没有运行过 Python？</strong><p>先按准备页下载材料、安装依赖，再运行患者统计。手机上可以读讲解和自查，实际运行请用电脑。</p></div>${slink('准备环境与材料','setup','','btn')}</section>
 <div class="st-practical-grid">${ids.map((id,i)=>{const g=TASK_GUIDES[id],stage=STAGES.find(s=>s.cases.includes(id));return `<article class="card"><span class="v5-label">实训 0${i+1} · ${v5TaskDone(id)}/5 步已自查</span><h2>${esc(DATA.labKit.labs.find(l=>l.id===id).title)}</h2><p>${esc(g.summary)}</p><p class="small muted">先学 ${esc(stage.name)}</p><div class="actions">${v5TaskLink(id,'prepare','开始这项任务','btn btn-primary')}${slink('补相关理论','learn',stage.id,'btn btn-small')}</div></article>`;}).join('')}</div><p class="source-line">六套使用合成或公共数据，图像任务使用教学颜色模型。原考试素材与教学材料分别列示，结果不能混用。</p>`;
};
function v5TaskHeader(p,tab){return title('实操任务 '+p.id,p.title,TASK_GUIDES[p.id]?.summary||p.unitGuide.text)+v5TaskTabs(p,tab);}
function v5TaskReference(p){
 return `<section class="card"><h2>原题要求与资料</h2><p class="source-line">以下保留上传资料的原文与原参考。新增步骤属于教学指导。</p><details class="v5-detail"><summary>原题完整任务单</summary><div class="v51-detail-body"><div class="v5-original">${esc(p.task)}</div></div></details>
 ${p.guide?.pitfalls?`<div class="notice small">${esc(p.guide.pitfalls)}</div>`:''}
 <details class="v5-detail"><summary>${p.answer?'附件参考答案':'本任务未附完整参考答案'}</summary><div class="v51-detail-body">${p.answer?`<p>参考文字按附件保留，不能当作本次实际运行结果。</p><pre class="raw-answer">${esc(p.answer)}</pre><div class="actions">${btn('复制参考文字','copy-answer',p.id,'btn-small')}${btn('保存参考文字','download-answer',p.id,'btn-small')}</div>`:`<p>${esc(p.unitGuide.text)}</p><div class="actions">${p.unitGuide.lessons.map(id=>slink(L.get(id).title,'lesson',id,'btn btn-small')).join('')}</div>`}</div></details>
 ${p.guide?`<details class="v5-detail"><summary>原版分步提示与关键字填空</summary><div class="v51-detail-body">${v5TaskLink(p.id,'legacy','打开原版填空练习')}</div></details>`:''}</section>`;
}
casePage=function(){
 const p=P.get(U.id),g=TASK_GUIDES[U.id];if(!p)return '<p>任务不存在。</p>';
 // Old action routes remain usable for bookmarks, saved exercises, and the v4 test suite.
 if(['guide','original','answer','materials'].includes(U.caseTab))return v5OriginalCase();
 const tab=U.caseTab||'prepare';
 if(tab==='legacy'){const prev=U.caseTab;U.caseTab=p.guide?'guide':'original';const h=v5OriginalCase();U.caseTab=prev;return h;}
 let h=v5TaskHeader(p,tab);
 if(tab==='prepare'){
 const files=[...new Set((p.task.match(/[A-Za-z0-9][A-Za-z0-9_.-]*\.(?:csv|xlsx|ipynb|onnx|jpg|png|txt|docx|pkl|html)/gi)||[]))];
 h+=`<section class="card v5-operation"><h2>先确认本次要做什么</h2><p>${esc(g?.summary||p.unitGuide.text)}</p><div class="v5-contract"><div><h3>输入材料</h3><p class="v5-files">${g?esc(g.input):'按原题核对数据、模型或答题模板。'}</p>${g?`<p class="small">逐格运行文件 <code>notebooks/${esc(g.notebook)}</code></p>`:`<p class="small v5-files">题目提到的文件 ${esc(files.join('、')||'请查看原题要求')}</p>`}</div><div><h3>做完后检查</h3><p>${esc(g?.check||'逐项对照原题评分要求，保留能证明完成情况的文件和记录。')}</p>${g?`<p class="small v5-files">教学结果目录 <code>${esc(g.output)}</code></p>`:''}</div></div>
 <div class="v5-checks">${v5Check('v5_ready_'+p.id+'_files','材料已准备好',g?'已完整解压教学包，能找到上述输入。':'原题素材需要另行取得，任务文字不等于已提供素材。')}${v5Check('v5_ready_'+p.id+'_goal','能说明输入与交付要求','这些勾选是自查记录，不代表程序已经运行。')}</div>
 <h3>先补这些理论</h3><div class="actions">${(p.guide?.lessons||p.unitGuide.lessons).map(id=>slink(L.get(id).title,'lesson',id,'btn btn-small')).join('')}</div>
 ${g?`<h3>先运行完整示例，确认环境</h3><pre class="codebox"><code>.venv\\Scripts\\python.exe labs.py ${g.slug}</code></pre><p class="small">在解压后的项目文件夹执行。macOS / Linux 使用 <code>.venv/bin/python labs.py ${g.slug}</code>。随后打开 Notebook 按步骤理解和修改。</p>`:`<details class="v5-detail" open><summary>本题工作任务</summary><div class="v51-detail-body"><div class="v5-original">${esc(p.task.split(/2[.．、]\s*工作任务/)[1]?.split(/3[.．、]\s*技能要求/)[0]||p.task)}</div></div></details>`}
 <div class="v5-next"><div><strong>${g?'材料备齐后开始操作':'先把任务拆成可检查的动作'}</strong><p>${g?'每一步都有预期结果和排错提示。':'本题保留原要求与评分表，完整素材需自行准备。'}</p></div>${v5TaskLink(p.id,'step-0',g?'进入第 1 步':'拆解本题要求','btn btn-primary')}</div><div class="actions section">${g?slink('查看环境准备','setup'):''}${v5TaskLink(p.id,'reference','查看原题与参考')}</div></section>`;
 }else if(tab.startsWith('step-')){
 if(g){
 const i=Math.max(0,Math.min(g.steps.length-1,Number(tab.slice(5))||0)),step=g.steps[i];
 h+=`<div class="v5-task-layout"><nav class="v5-stepnav" aria-label="操作步骤">${g.steps.map((s,n)=>`<a href="#case/${p.id}/step-${n}" ${n===i?'aria-current="step"':''}>${n+1}. ${esc(s.title)}<span class="v5-status">${S.checks['v5_step_'+p.id+'_'+n]?'已自查':'待核对'}</span></a>`).join('')}</nav><article class="card v5-operation"><p class="v5-step-count">步骤 ${i+1} / ${g.steps.length} · ${esc(g.notebook)}</p><h2>${esc(step.title)}</h2><h3>执行操作</h3><ol>${step.actions.map(t=>'<li>'+esc(t)+'</li>').join('')}</ol><div class="v5-result"><h3>应该看到什么</h3><p>${esc(step.expect)}</p></div><details class="v5-recovery"><summary>结果不一致，检查这里</summary><p>${esc(step.trouble)}</p></details><div class="v5-checks">${v5Check('v5_step_'+p.id+'_'+i,'我已执行并核对这一步','请先在本机检查实际输出，再勾选。')}</div>${v5Note('v5_result_'+p.id+'_'+i,'记下本步实际结果')}<div class="st-next-actions">${v5TaskLink(p.id,i?'step-'+(i-1):'prepare',i?'上一步':'返回准备')}${v5TaskLink(p.id,i<g.steps.length-1?'step-'+(i+1):'verify',i<g.steps.length-1?'下一步':'核对交付文件','btn btn-primary')}</div></article></div>`;
 }else{
 h+=`<section class="card v5-operation"><h2>把评分要求转换成操作清单</h2><p>先读原题，再为每项要求写下操作和检查证据。本题尚未配独立的可运行教学数据，使用原素材时按题目规则执行。</p><ol>${(p.mockRubric||p.rubric).map(r=>`<li>${esc(r.text)}</li>`).join('')}</ol>${v5Note('v5_plan_'+p.id,'我的执行顺序与检查结果')}<div class="v5-next"><p>对每项要求说明使用的文件、操作和完成证据。</p>${v5TaskLink(p.id,'verify','进入交付检查','btn btn-primary')}</div></section>`;
 }
 }else if(tab==='verify'){
 const rs=p.mockRubric||p.rubric;
 h+=`<section class="card v5-operation"><h2>先核对文件，再做评分自查</h2>${g?`<div class="v5-result"><h3>教学结果</h3><p>${esc(g.check)}</p><p class="v5-files">在 <code>${esc(g.output)}</code> 中查看本次输出。</p></div><p class="v5-task-progress">五步中有 ${v5TaskDone(p.id)} 步已勾选自查。勾选只记录你的核对情况。</p>`:''}
 <h3>原题交付清单</h3><p>原题文件名与教学包输出可能不同。用于考试演练时，按题目要求整理。</p><div class="v5-checks">${p.guide?p.guide.deliver.map((f,i)=>v5Check('v5_file_'+p.id+'_'+i,f,'文件能重新打开，内容与要求一致。')).join(''):v5Check('v5_file_'+p.id+'_all','已按原题逐项核对文件','在原题要求中确认文件名、格式和保存位置。')}</div>
 <h3>评分点自查</h3><p class="small">勾选只计算自查分，代码、报告和截图仍需人工核对。</p><p class="v5-rubric-score">自查分 <span id="selfScore">${selfScore(p)}</span> / ${p.score}</p><div class="v5-checks">${rs.map(r=>v5Check(p.id+'_'+r.id,r.id+' · '+r.score+' 分',r.text)).join('')}</div>
 ${v5Note('case_'+p.id,'我的答题草稿与交付记录')}<div class="actions">${btn('保存我的笔记','download-note','case_'+p.id)}${v5TaskLink(p.id,'reference','核对原题与参考') }${slink('返回任务目录','practical','','btn btn-primary')}</div></section>`;
 }else h+=v5TaskReference(p);
 return h;
};
codeGuidePage=function(){
 const m=CODE_GUIDES.find(x=>x.id===U.id);if(!m)return v5OriginalCode();
 const i=CODE_GUIDES.indexOf(m),draft=codeState.drafts[m.id]||'',checked=codeState.checkedDrafts[m.id]!==undefined&&codeState.checkedDrafts[m.id]===draft,correct=checked&&[m.answer,...(m.aliases||[])].some(x=>codeNorm(x)===codeNorm(draft)),revealed=!!codeState.revealed[m.id];
 return title('编程带练 · '+(i+1)+' / 14',m.title,'先读输入，判断应该怎样处理，再填写关键代码。网页只核对示例写法，不执行输入的代码。')+
 `<article class="card v5-operation"><h2>要完成什么</h2><p>${esc(m.task)}</p><pre class="code-guide-sample">${esc(m.sample)}</pre><h3>按顺序想清楚</h3><ol>${m.steps.map(s=>'<li>'+esc(s)+'</li>').join('')}</ol>
 <section class="code-guide-try"><h2>自己填关键一步</h2><pre class="code-guide-template">${esc(m.template)}</pre><label for="codeAnswer">只填空白处</label><div class="code-guide-entry"><input id="codeAnswer" data-code-input="${m.id}" maxlength="200" autocomplete="off" spellcheck="false" value="${esc(draft)}" placeholder="在此写代码或参数"><button class="btn btn-primary" data-code-action="check">检查这一空</button></div><div class="actions"><button class="btn" data-code-action="hint">看提示</button><button class="btn" data-code-action="reveal">查看参考答案</button></div>
 ${checked?`<p class="code-guide-feedback ${correct?'good':''}" role="status">${correct?'这一空写对了。再核对整段代码的输出。':!codeNorm(draft)?'请先填写空白处，再检查答案。':'本次填写未匹配示例写法。核对关键字、括号和边界；其他等价写法可对照参考自行判断。'}</p>`:''}
 ${U.codeHint===m.id?`<p class="code-guide-hint">${esc(m.hint)}</p>`:''}${revealed||correct?`<div class="code-guide-explain"><p>参考写法 <code>${esc(m.answer)}</code></p><p>${esc(m.explain)}</p></div>`:''}</section>
 <details class="v5-detail"><summary>完整代码与预期输出</summary><div class="v51-detail-body"><pre class="codebox"><code>${esc(m.code)}</code></pre><h3>预期输出</h3><pre class="code-guide-sample">${esc(m.output)}</pre></div></details>
 <div class="v5-next"><div><strong>把这一行放回完整任务</strong><p>${esc(m.transfer)}</p></div>${m.caseId?v5TaskLink(m.caseId,'prepare','进入相关实操'):slink('返回本章练习','lesson-drill',m.lesson)}</div>
 <div class="st-next-actions">${slink('返回相关理论','lesson',m.lesson)}${i<CODE_GUIDES.length-1?slink('下一项编程带练','code-guide',CODE_GUIDES[i+1].id):slink('完成，返回练习目录','train-hub')}</div>
 <p class="source-line">示例为教学编写。技术依据 ${m.refs.map(([label,url])=>`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>`).join(' · ')}</p></article>`;
};
resourcesPage=function(){return v5OriginalResources()+`<details class="card section"><summary>内容如何组织</summary><p>中文课程参考 ASD-STE100 的写作原则，统一术语，缩短句子，把操作按先后拆开，并给出检查结果。英文标准的词表与单词计数规则不直接套用于中文，本页不宣称获得 STE 合规认证。</p><a href="https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf" target="_blank" rel="noopener noreferrer">ASD-STE100 Issue 9 原文</a></details>`;};
footer=function(){return `<footer class="footer">人工智能训练师三级 · v5.1 · 理论与实操分步学习<br>原题与原答案按资料保留。教学例子单独说明。${slink('备份进度','resources','backup','st-inline-link')} · ${slink('资料来源','resources','sources','st-inline-link')}</footer>`;};
const v5PreviousRoute=route;
route=function(){
 const raw=location.hash.slice(1).split('/'),view=raw[0]||'home';if(view==='main'){Object.assign(U,{view:'home',id:''});render();document.getElementById('main').focus();return;}let id='';try{id=decodeURIComponent(raw.slice(1).join('/'));}catch(e){}
 if(view==='section-check'){
 const m=/^([a-z]+)\.([0-3])$/.exec(id);
 if(!m||!L.has(m[1])){Object.assign(U,{view:'learn',id:''});}else{Object.assign(U,{view,id});S.lastLesson=m[1];S.reading[m[1]]=Number(m[2]);save();}
 render();window.scrollTo(0,0);return;
 }
 if(view==='case'){
 const [pid,sub]=id.split('/');
 if(P.has(pid)){Object.assign(U,{view:'case',id:pid,caseTab:['prepare','verify','reference','legacy'].includes(sub)?sub:/^step-[0-4]$/.test(sub||'')?sub:'prepare'});render();window.scrollTo(0,0);return;}
 }
 v5PreviousRoute();
};
const v5PreviousRender=render;
render=function(preserve=false){
 if(!['section-check','setup'].includes(U.view)){v5PreviousRender(preserve);return;}
 let focused=null;if(preserve){const e=document.activeElement;if(e?.id)focused=e.id;}
 const area=PRIMARY_AREA[U.view];document.getElementById('nav').innerHTML=NAV.map(([v,ico,t])=>`<button class="navbtn ${v===area?'active':''}" data-action="nav" data-id="${v}" ${v===area?'aria-current="page"':''}><span class="navicon" aria-hidden="true">${ico}</span>${t}</button>`).join('');
 document.getElementById('main').innerHTML=contextNav()+(U.view==='setup'?v5SetupPage():v5SectionCheckPage())+footer();updateStorage();updateTimers();if(focused)document.getElementById(focused)?.focus({preventScroll:true});
};
document.addEventListener('click',event=>{
 const e=event.target.closest('[data-action]');if(!e)return;
 const {action,id,key}=e.dataset;
 if(!['st-section-select','st-section-submit'].includes(action)||U.view!=='section-check')return;
 const [lid,part]=U.id.split('.');if(!v5SectionIds(lid,Number(part)).includes(id))return;
 const q=Q.get(id);
 if(action==='st-section-select'){if(!q.options.some(o=>o.key===key))return;let selected=[...draftFor(q)];U.drafts[id]=q.type==='multi'?(selected.includes(key)?selected.filter(k=>k!==key):[...selected,key]):[key];render(true);}
 else{const selected=draftFor(q);if(!selected.length){toast('请先选择答案。');return;}recordAnswer(q,selected);save();render(true);}
});


function v51UpdateTables(){
 document.querySelectorAll('.lesson-table').forEach(box=>{
  box.setAttribute('tabindex','0');box.setAttribute('role','region');box.setAttribute('aria-label','知识对照表，可左右滚动');
  const tip=box.nextElementSibling?.classList.contains('v51-scroll-caption')?box.nextElementSibling:null;
  if(box.scrollWidth>box.clientWidth+2&&!tip){
   const tip=document.createElement('span');tip.className='v51-scroll-caption';tip.textContent='左右滑动查看完整表格';box.after(tip);
  }else if(box.scrollWidth<=box.clientWidth+2&&tip)tip.remove();
 });
}
const v51ContentRender=render;
render=function(preserve=false){
 v51ContentRender(preserve);
 const main=document.getElementById('main');
 main.setAttribute('tabindex','-1');
 if(!preserve)main.classList.add('v51-main-ready');
 v51UpdateTables();
 if(!preserve)document.querySelectorAll('.st-lesson-toc nav,.v5-stepnav').forEach(nav=>{
  const current=nav.querySelector('[aria-current="step"]');
  if(current&&nav.scrollWidth>nav.clientWidth+2)nav.scrollLeft=Math.max(0,current.offsetLeft-nav.offsetLeft-4);
 });
};
window.addEventListener('resize',v51UpdateTables);
document.addEventListener('toggle',v51UpdateTables,true);
document.addEventListener('click',event=>{
 if(!event.target.closest('.v51-skip'))return;
 event.preventDefault();const main=document.getElementById('main');main.focus();main.scrollIntoView({block:'start'});
});
