/* Physics lab models v1.2.0 | 2026-09-19
 * Coordinate convention: screen y and buoyancy depth positive downward;
 * lever angle positive clockwise (right end down). SI units in integrators.
 * This file changes labs only; lesson/question data and storage are untouched.
 */
(function (root) {
'use strict';
const G0=9.8, LIMIT=Math.PI/10, INERTIA=0.25, ROT_DRAG=0.18, DEPTH=0.30;
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function leverStart(){return {theta:0,omega:0,time:0,phase:'held'};}
function leverForces(p,q){
 const l=p.leftL*Math.cos(q.theta),r=p.rightL*Math.cos(q.theta);
 const left=p.leftF*l,right=p.rightF*r,tau=right-left;
 const damping=q.phase==='held'?0:-ROT_DRAG*q.omega;
 const reaction=(q.phase==='held'||q.phase==='limit')?-tau:0;
 return {leftArm:l,rightArm:r,left,right,tau,damping,reaction,net:tau+damping+reaction};
}
function leverRelease(p,q){if(q.phase==='held')q.phase=Math.abs(leverForces(p,q).tau)<1e-10?'balanced':'released';return q;}
function leverStep(p,q,dt){
 if(q.phase!=='released')return q;
 const steps=Math.max(1,Math.ceil(dt*240)),h=dt/steps;
 for(let i=0;i<steps;i++){
  const f=leverForces(p,q);q.omega+=f.net/INERTIA*h;q.theta+=q.omega*h;q.time+=h;
  if(Math.abs(q.theta)>=LIMIT){q.theta=Math.sign(q.theta)*LIMIT;q.omega=0;q.phase='limit';break;}
 }
 return q;
}
function buoyStart(){return {z:0.14,v:0,time:0,phase:'held'};}
function buoyForces(p,q){
 const volume=p.volume*1e-6,height=Math.cbrt(volume),mass=p.rhoObj*volume;
 const fraction=clamp((q.z+height/2)/height,0,1),displaced=volume*fraction;
 const buoy=p.rhoLiq*G0*displaced,weight=mass*G0;
 // Phenomenological linear water drag. It vanishes outside water and at rest.
 const drag=-2*Math.sqrt(mass*p.rhoLiq*G0*height*height)*Math.sqrt(fraction)*q.v;
 const hold=q.phase==='held'?buoy-weight:0; // signed downward
 const normal=q.phase==='bottom'?Math.max(0,weight-buoy):0;
 const net=weight-buoy+drag+hold-normal;
 return {volume,height,mass,fraction,displaced,buoy,weight,drag,hold,normal,net,accel:net/mass};
}
function buoyRelease(p,q){if(q.phase==='held')q.phase=p.rhoObj===p.rhoLiq?'suspended':'released';return q;}
function buoyStep(p,q,dt){
 if(q.phase!=='released')return q;
 const steps=Math.max(1,Math.ceil(dt*240)),h=dt/steps;
 for(let i=0;i<steps;i++){
  const f=buoyForces(p,q);q.v+=f.accel*h;q.z+=q.v*h;q.time+=h;
  if(q.z+f.height/2>=DEPTH&&q.v>=0){
   q.z=DEPTH-f.height/2;q.v=0;
   if(p.rhoObj>=p.rhoLiq){q.phase='bottom';break;}
  }
  if(p.rhoObj<p.rhoLiq){
   const equilibrium=(p.rhoObj/p.rhoLiq-0.5)*f.height;
   if(Math.abs(q.z-equilibrium)<f.height*1e-5&&Math.abs(q.v)<1e-5){
    q.z=equilibrium;q.v=0;q.phase='floating';break;
   }
  }
 }
 return q;
}
function lensModel(u){
 const f=10,v=u===f?null:f*u/(u-f),m=v===null?null:-v/u;
 const scale=Math.min(5,205/Math.max(u,v===null?20:Math.abs(v),20));
 return {u,f,v,m,scale,objectHeight:3,kind:v===null?'focus':v>0?'real':'virtual'};
}
const model={version:'1.2.0',G0,LIMIT,INERTIA,DEPTH,leverStart,leverForces,leverRelease,leverStep,buoyStart,buoyForces,buoyRelease,buoyStep,lensModel};
if(typeof module!=='undefined'&&module.exports)module.exports=model;
root.WuliPhysics=model;
if(typeof document==='undefined')return;
const baseDraw=root.drawLab,basePage=root.labPage,baseRender=root.render,baseGuide=root.guide;
const runtime={lever:leverStart(),buoyancy:buoyStart()};
let raf=0,playing=false,active=null,lastStamp=0,accum=0;
const dynamic=id=>id==='lever'||id==='buoyancy';
const find=id=>LABS.find(l=>l.id===id);
Object.assign(find('lever'),{
 name:'杠杆与力矩天平',brief:'从水平位置释放，观察哪一侧下落，并比较真正的力臂。',
 task:'先试 6 N × 0.2 m 与 4 N × 0.3 m，再只把右侧力改成 5 N。点击释放，观察右侧是否下落。',
 note:'均匀杆的支点在重心，两侧施加恒定竖直向下的力。滑块设定沿杆距离，只有水平时才等于力臂；倾斜后力臂取支点到竖直作用线的垂直距离。支点反力及杆重对O的力矩为零，图中省略。转动含惯性与阻尼，±18°有实物限位。',
 controls:[['leftF','左侧竖直向下的力',1,10,1,'N'],['leftL','左加载点到支点（沿杆）',0.1,0.5,0.1,'m'],['rightF','右侧竖直向下的力',1,10,1,'N'],['rightL','右加载点到支点（沿杆）',0.1,0.5,0.1,'m']]
});
Object.assign(find('buoyancy'),{
 brief:'释放浸没的物体，看它上浮、悬浮或下沉，追踪实际排水体积。',
 task:'体积保持 200 cm³，液体密度保持 1000 kg/m³。试 600、1000、1500 kg/m³ 三种物体，每次从完全浸没处释放。',
 note:'不变形的均匀立方体，g=9.8 N/kg；宽水槽液面近似不变。阻力随速度改变，静止时为零。底部为透水支架，液体能到达物体下表面，忽略支架接触面积。待释放时固定力使物体静止。同一组参数的箭长比例不变，调整参数后按标注重新定标。'
});
find('lens').note='近轴薄透镜模型，f=10 cm，物高固定为3 cm。整张图同比缩放以容纳像的位置；跨画面比较大小请看放大倍数。光线经过实像后继续传播；虚线只表示反向延长线。';
find('circuit').controls[0][2]=0;
const style=document.createElement('style');style.textContent=`
.lab-playbar{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:14px}
.lab-playbar button{min-height:42px}.lab-playbar .lab-clock{font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}
.lab-preset-row{display:flex;flex-wrap:wrap;gap:7px;margin:12px 0}.lab-preset-row button{font-size:12px;min-height:36px;padding:6px 10px;border:1px solid var(--line);border-radius:8px}
.lab-v12-tip{font-size:12px;line-height:1.8;margin:10px 0;color:var(--muted)}
#labCanvas svg{width:100%;height:auto;display:block}.lab-values{grid-template-columns:repeat(auto-fit,minmax(120px,1fr))}
@media(max-width:420px){.lab-values{grid-template-columns:repeat(2,minmax(0,1fr))}.lab-playbar .lab-clock{flex-basis:100%}}
`;document.head.appendChild(style);
function pause(){if(raf)cancelAnimationFrame(raf);raf=0;playing=false;lastStamp=0;accum=0;updateButtons();}
function updateButtons(){
 const b=document.getElementById('labPlay');if(b&&runtime[view.lab]){const q=runtime[view.lab];b.textContent=playing?'暂停':q.phase==='held'?'从静止释放':q.phase==='released'?'继续播放':'重新释放';b.setAttribute('aria-pressed',String(playing));}
 const c=document.getElementById('labClock');if(c&&runtime[view.lab])c.textContent=`模型时间 ${fmt(runtime[view.lab].time,2)} s · 0.5倍慢放`;
}
function write(svg,values,conclusion){
 document.getElementById('labCanvas').innerHTML=svg;
 document.getElementById('labValues').innerHTML=valueCards(values);
 const c=document.getElementById('labConclusion');if(c.textContent!==conclusion)c.textContent=conclusion;
 c.setAttribute('aria-live',playing?'off':'polite');
 const l=find(view.lab),s=labState[view.lab];
 for(const [k,,,,,unit]of l.controls){const out=document.getElementById('out_'+k);if(out)out.textContent=`${fmt(s[k])} ${unit}`;}
 labSummary='实验模型 v1.2；'+(dynamic(view.lab)?`模型时间 ${fmt(runtime[view.lab].time,2)} s；状态 ${document.querySelector('#labCanvas svg').getAttribute('aria-label')}；`:'')+l.controls.map(([k,label,,,,unit])=>`${label} ${fmt(s[k])} ${unit}`).join('；')+' → '+values.map(([label,v,u])=>`${label} ${v} ${u}`).join('；');
 updateButtons();
}
function forceArrow(x,y,delta,color,id){
 if(Math.abs(delta)<1e-7)return `<circle id="${id}" cx="${x}" cy="${y}" r="2" fill="${color}"/>`;
 const sign=Math.sign(delta),tip=y+delta,head=Math.min(7,Math.abs(delta)*.5),half=Math.min(4,head*.65);
 return `<g id="${id}" data-force-pixels="${delta}">${line(x,y,x,tip-sign*head,color,'stroke-width="2.5"')}<path d="M${x} ${tip} L${x-half} ${tip-sign*head} L${x+half} ${tip-sign*head}Z" fill="${color}"/></g>`;
}
function tick(stamp){
 if(!playing||view.page!=='lab'||view.lab!==active){pause();return;}
 if(!lastStamp)lastStamp=stamp;
 const dt=Math.min(.06,Math.max(0,(stamp-lastStamp)/1000))*.5;lastStamp=stamp;accum+=dt;
 const id=active,q=runtime[id],p=labState[id];
 if(id==='lever')leverStep(p,q,dt);else buoyStep(p,q,dt);
 if(accum>=1/30||q.phase!=='released'){root.drawLab();accum=0;}
 if(q.phase!=='released'||q.time>30){pause();root.drawLab();return;}
 raf=requestAnimationFrame(tick);
}
root.toggleLabAnimation=function(){
 if(!dynamic(view.lab))return;
 if(playing){pause();root.drawLab();return;}
 const id=view.lab;
 if(!['held','released'].includes(runtime[id].phase))runtime[id]=id==='lever'?leverStart():buoyStart();
 if(id==='lever')leverRelease(labState[id],runtime[id]);else buoyRelease(labState[id],runtime[id]);
 active=id;playing=runtime[id].phase==='released';root.drawLab();
 if(playing)raf=requestAnimationFrame(tick);
};
root.rewindLab=function(){if(!dynamic(view.lab))return;pause();runtime[view.lab]=view.lab==='lever'?leverStart():buoyStart();root.drawLab();};
root.stepLabAnimation=function(){
 if(!dynamic(view.lab))return;pause();const id=view.lab,q=runtime[id],p=labState[id];
 if(id==='lever'){leverRelease(p,q);leverStep(p,q,.1);}else{buoyRelease(p,q);buoyStep(p,q,.1);}root.drawLab();
};
root.labPreset=function(kind){
 pause();const id=view.lab;if(id==='lever')Object.assign(labState[id],{leftF:6,leftL:.2,rightF:kind==='left'?3:kind==='right'?5:4,rightL:.3});
 else if(id==='buoyancy')Object.assign(labState[id],{rhoObj:kind==='float'?600:kind==='sink'?1500:1000,rhoLiq:1000,volume:200});
 for(const [k]of find(id).controls)document.getElementById('range_'+k).value=labState[id][k];
 root.rewindLab();
};
root.labPage=function(){
 let html=basePage();if(!dynamic(view.lab))return html;
 const controls=`<div class="lab-playbar"><button type="button" class="btn primary" id="labPlay" onclick="toggleLabAnimation()" aria-pressed="false">从静止释放</button><button type="button" class="btn secondary" onclick="stepLabAnimation()">前进0.1秒</button><button type="button" class="btn secondary" onclick="rewindLab()">回到起点</button><span class="lab-clock" id="labClock"></span></div>`;
 const presets=view.lab==='lever'? [['balanced','力矩相等'],['left','左侧力矩大'],['right','右侧力矩大']]:[['float','600 · 上浮'],['equal','1000 · 悬浮'],['sink','1500 · 下沉']];
 const row=`<div class="lab-preset-row">${presets.map(([k,n])=>`<button type="button" onclick="labPreset('${k}')">${n}</button>`).join('')}</div><p class="lab-v12-tip">改变参数会暂停并回到起点，便于比较同一初始条件。暂停只是冻结画面，不代表物体已达到平衡。</p>`;
 return html.replace('<div class="lab-canvas" id="labCanvas">',controls+'<div class="lab-canvas" id="labCanvas">').replace('<h3>改变一个条件</h3>','<h3>改变一个条件</h3>'+row);
};
root.setLabValue=function(key,value){
 const l=find(view.lab),c=l.controls.find(x=>x[0]===key),n=Number(value);if(!c||!Number.isFinite(n))return;
 pause();const snapped=c[2]+Math.round((n-c[2])/c[4])*c[4];labState[view.lab][key]=Number(clamp(snapped,c[2],c[3]).toFixed(8));const input=document.getElementById('range_'+key);if(input)input.value=labState[view.lab][key];
 if(dynamic(view.lab))runtime[view.lab]=view.lab==='lever'?leverStart():buoyStart();root.drawLab();
};
root.resetLab=function(){pause();const l=find(view.lab);labState[l.id]={...l.defaults};for(const [k]of l.controls)document.getElementById('range_'+k).value=l.defaults[k];if(dynamic(view.lab))runtime[view.lab]=view.lab==='lever'?leverStart():buoyStart();root.drawLab();};
root.render=function(){pause();return baseRender();};
window.addEventListener('pagehide',pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause();});
function drawLever(){
 const p=labState.lever,q=runtime.lever,f=leverForces(p,q),cx=235,cy=170,scale=310,c=Math.cos(q.theta),s=Math.sin(q.theta);
 const x1=cx-p.leftL*scale*c,y1=cy-p.leftL*scale*s,x2=cx+p.rightL*scale*c,y2=cy+p.rightL*scale*s;
 const ex=.55*scale*c,ey=.55*scale*s,sx=.55*scale*Math.cos(LIMIT),sy=.55*scale*Math.sin(LIMIT);
 const balanced=Math.abs(f.tau)<1e-10;
 const status=q.phase==='held'?'水平固定 · 点击释放':q.phase==='limit'?'已碰限位 · 不是两侧力矩相等':q.phase==='balanced'?'水平平衡 · 两侧力矩相等':q.theta<0?'左侧下落 · 逆时针转动':'右侧下落 · 顺时针转动';
 let body=`${txt(235,28,status,'#365f47',14)}${line(45,cy,425,cy,'#becbbb','stroke-dasharray="4 4"')}`;
 body+=`<path d="M235 170 215 208h40Z" fill="#d5e4c9" stroke="#779768"/>${[-1,1].map(sign=>line(cx+sign*sx,cy+sy+3,cx+sign*sx,248,'#9caa96','stroke-width="7"')+line(cx+sign*sx-14,248,cx+sign*sx+14,248,'#9caa96','stroke-width="3"')).join('')}`;
 body+=line(cx-ex,cy-ey,cx+ex,cy+ey,'#386a50','stroke-width="6" id="leverBeam"');
 body+=Array.from({length:11},(_,i)=>{const r=(i-5)*.1*scale;return line(cx+r*c+4*s,cy+r*s-4*c,cx+r*c-4*s,cy+r*s+4*c,'#dcebd5','stroke-width="1"');}).join('');
 body+=`<circle cx="235" cy="170" r="5" fill="#fafcf5" stroke="#386a50"/>${txt(235,223,'支点 O','#6a8162',12)}`;
 body+=line(x1,65,cx,65,'#327358')+line(cx,65,x2,65,'#b38231');
 body+=[x1,cx,x2].map(x=>line(x,60,x,71,'#8a9d81','stroke-width="1"')).join('');
 body+=line(x1,72,x1,y1,'#8cab7e','stroke-dasharray="3 4" stroke-width="1"')+line(x2,72,x2,y2,'#bba16a','stroke-dasharray="3 4" stroke-width="1"');
 body+=txt((x1+cx)/2,54,'l左','#327358',11)+txt((x2+cx)/2,54,'l右','#b38231',11);
 body+=forceArrow(x1,y1,p.leftF*7,'#327358','leverLeftForce')+forceArrow(x2,y2,p.rightF*7,'#b38231','leverRightForce');
 body+=txt(x1-9,y1+p.leftF*7+13,`${p.leftF} N`,'#327358',12,'end')+txt(x2+9,y2+p.rightF*7+13,`${p.rightF} N`,'#b38231',12,'start');
 body+=txt(235,298,`转角 ${fmt(Math.abs(q.theta)*180/Math.PI,1)}° · 力始终竖直向下`,'#5e7769',12)+txt(235,325,'上方横线为力臂；两端灰色支架在18°时挡住杆','#73876c',10);
 if(q.phase==='held')body+=`<rect x="226" y="153" width="18" height="11" rx="2" fill="#b5bfac"/>`;
 const values=[['左侧当前力臂',fmt(f.leftArm,3),'m'],['右侧当前力臂',fmt(f.rightArm,3),'m'],['左侧力矩',fmt(f.left,3),'N·m'],['右侧力矩',fmt(f.right,3),'N·m'],['两侧力矩差（右−左）',fmt(f.tau,3),'N·m'],['状态',q.phase==='limit'?'限位挡住':q.phase==='held'?'待释放':balanced?'平衡':'转动中','']];
 let explanation=`当前两侧力矩分别为 ${fmt(f.left,3)}、${fmt(f.right,3)} N·m。`;
 if(q.phase==='held')explanation+=balanced?'松开固定后，两侧力矩相等，仍保持水平。':`现在有固定装置；松开后${f.tau>0?'右':'左'}侧先下落。`;
 else if(q.phase==='limit')explanation+=`限位提供了 ${fmt(Math.abs(f.reaction),3)} N·m 的反向力矩，杆才停止；两侧施力本身没有平衡。`;
 else explanation+=balanced?'由静止释放后保持水平。':'力矩较大的一侧向下转；两侧力仍竖直，力臂随倾角一起缩短。';
 explanation+=' 横线表示支点到力的作用线的垂直距离，不把沿杆长度直接当作倾斜后的力臂。';
 write(svgFrame(body,status),values,explanation);
}
function drawBuoy(){
 const p=labState.buoyancy,q=runtime.buoyancy,f=buoyForces(p,q),surface=98,scale=550,side=f.height*scale,x=145,y=surface+q.z*scale,floor=surface+DEPTH*scale,reference=Math.max(f.weight,p.rhoLiq*G0*f.volume),forceScale=78/reference;
 const atRest=q.phase==='floating'||q.phase==='suspended'||q.phase==='bottom';
 const status={held:'完全浸没 · 固定中，等待释放',floating:'静止漂浮 · 浮力等于重力',suspended:'悬浮 · 完全浸没且浮力等于重力',bottom:'落在透水支架上 · 三力平衡'}[q.phase]||(Math.abs(q.v)<1e-9?(q.time===0?'刚释放 · '+(f.accel<0?'先向上加速':'先向下加速'):'瞬时速度为零'):q.v<0?'正在上浮':'正在下沉');
 let body=`${txt(235,25,status,'#365f47',14)}<path d="M34 64v218h222V64" fill="#f6faf6" stroke="#86a7a1" stroke-width="2"/><rect x="35" y="${surface}" width="220" height="183" fill="#dfedeb"/>${line(35,surface,255,surface,'#8ab1aa')}${txt(53,87,'液面','#6d938a',11,'start')}`;
 body+=`<rect id="buoyObject" x="${x-side/2}" y="${y-side/2}" width="${side}" height="${side}" fill="#ead5a8" stroke="#ac8540"/>`;
 if(f.fraction>0)body+=`<rect id="buoySubmerged" x="${x-side/2}" y="${Math.max(surface,y-side/2)}" width="${side}" height="${f.fraction*side}" fill="#b6cbc0" fill-opacity=".65"/>`;
 body+=`<circle cx="${x}" cy="${y}" r="2" fill="#846a34"/>${line(44,floor,246,floor,'#7d9584','stroke-width="3" stroke-dasharray="7 7"')}${line(65,floor,65,280,'#7d9584')}${line(225,floor,225,280,'#7d9584')}${txt(145,308,'底部透水支架','#6d8271',11)}`;
 if(q.phase==='held')body+=line(x,y-side/2,x,52,'#9177a0','stroke-dasharray="4 3"')+txt(x,46,'固定装置','#9177a0',10);
 body+=txt(369,60,'受力图 · 统一比例','#567466',12)+txt(369,77,`箭长基准 ${fmt(reference,3)} N`,'#718575',10);
 const special=q.phase==='held'?{name:'固定力',force:f.hold}:q.phase==='bottom'?{name:'支持力',force:-f.normal}:{name:'其他力',force:0};
 const forces=[['F浮',-f.buoy,'#327358'],['G',f.weight,'#b38231'],['阻力',f.drag,'#517897'],[special.name,special.force,'#9177a0']];
 forces.forEach(([name,value,color],i)=>{const fx=297+i*43;body+=forceArrow(fx,175,value*forceScale,color,'buoyForce'+i)+txt(fx,288,name,color,11)+txt(fx,307,fmt(Math.abs(value),3),color,10);});
 body+=txt(367,324,'数值单位 N；零力不画方向箭头','#73876c',10);
 const values=[['当前浮力',fmt(f.buoy,3),'N'],['物体重力',fmt(f.weight,3),'N'],['实际排水体积',fmt(f.displaced*1e6,2),'cm³'],['浸入比例',fmt(f.fraction*100,2),'%'],['支持力',fmt(f.normal,3),'N'],['合力（向下为正）',fmt(f.net,3),'N']];
 let text=`F浮=ρ液gV排=${fmt(f.buoy,3)} N；G=${fmt(f.weight,3)} N。`;
 if(q.phase==='held')text+=`固定力 ${fmt(Math.abs(f.hold),3)} N ${f.hold>0?'向下':f.hold<0?'向上':'（无需固定力）'}，现在合力为零。撤去固定力后，${p.rhoObj<p.rhoLiq?'先向上加速':p.rhoObj>p.rhoLiq?'先向下加速':'从静止保持悬浮'}。`;
 else if(q.phase==='floating')text+=`最终排水体积为 ${fmt(p.rhoObj/p.rhoLiq*p.volume,2)} cm³，浸入 ${fmt(p.rhoObj/p.rhoLiq*100,2)}%。此时不能再用整个物体体积计算浮力。`;
 else if(q.phase==='suspended')text+='物体与液体密度相同，完全浸没、由静止释放，停留在原来的深度。';
 else if(q.phase==='bottom')text+=`支持力 N=G−F浮=${fmt(f.normal,3)} N。现在 F浮+N=G；虽有 G>F浮，物体不再向下加速。`;
 else text+=`${Math.abs(q.v)<1e-9?'物体此刻速度为零':q.v<0?'物体向上运动':'物体向下运动'}，${f.fraction<1?'已部分露出水面，浮力按实际浸入体积变化。':'仍完全浸没，浮力不随深度变化。'}阻力与速度方向相反；运动方向看速度，加速方向看合力。`;
 if(!atRest&&q.phase!=='held')text+=` 速度 ${fmt(Math.abs(q.v),3)} m/s；加速度 ${fmt(Math.abs(f.accel),3)} m/s²${Math.abs(f.accel)<1e-6?'':f.accel>0?'向下':'向上'}。`;
 write(svgFrame(body,status),values,text);
}
function drawLens(){
 const a=lensModel(labState.lens.u),{u,f,v,m,scale}=a,cx=235,cy=174,ox=cx-u*scale,h=a.objectHeight*scale,oy=cy-h,ix=v===null?null:cx+v*scale,iy=v===null?null:cy-m*h;
 const angle=h/(f*scale),central=h/(u*scale),dx=Math.min(212,(285-oy)/angle,(285-cy)/central);
 let body=line(14,cy,456,cy,'#a3b49b','stroke-dasharray="5 5"')+`<path d="M235 65Q250 174 235 283Q220 174 235 65Z" fill="#dce9d6" fill-opacity=".7" stroke="#8caf7c"/>`;
 body+=[-2,-1,1,2].map(k=>line(cx+k*f*scale,cy-4,cx+k*f*scale,cy+4,'#8ca37e')+txt(cx+k*f*scale,cy+20,Math.abs(k)===1?'F':'2F','#6e8266',10)).join('');
 body+=line(ox,oy,cx,oy,'#b38231','id="lensParallelIn"')+line(cx,oy,cx+dx,oy+dx*angle,'#b38231','id="lensParallelOut" marker-end="url(#arrA)"');
 body+=line(ox,oy,cx,cy,'#327358','id="lensCentralIn"')+line(cx,cy,cx+dx,cy+dx*central,'#327358','id="lensCentralOut" marker-end="url(#arrG)"');
 if(a.kind==='virtual')body+=line(cx,oy,ix,iy,'#b38231','stroke-dasharray="5 4" id="lensVirtual1"')+line(cx,cy,ix,iy,'#327358','stroke-dasharray="5 4" id="lensVirtual2"');
 body+=forceArrow(ox,cy,-h,'#327358','lensObject')+txt(ox,oy-13,'物体','#327358',11);
 if(v!==null)body+=forceArrow(ix,cy,iy-cy,'#b38231','lensImage').replace('<g id=',`<g ${v<0?'stroke-dasharray="4 3"':''} id=`)+txt(ix,iy>cy?iy+17:iy-13,v<0?'虚像':'实像','#b38231',11);
 const nature=u>20?'倒立、缩小、实像':u===20?'倒立、等大、实像':u>10?'倒立、放大、实像':u===10?'焦点位置 · 无有限远清晰像':'正立、放大、虚像';
 body+=txt(235,28,nature,'#365a43',14)+txt(235,313,'物高固定3 cm；整图同比缩放，大小比较看倍数','#73876c',11);
 const values=[['焦距',f,'cm'],['物距',u,'cm'],['像距大小',v===null?'无有限像距':fmt(Math.abs(v)),''],['像高 / 物高',m===null?'—':fmt(Math.abs(m)),m===null?'':'倍']];if(v!==null)values[2][2]='cm';
 const text=v===null?'物体在焦点处。由同一物点发出的两条出射光线平行，有限距离的光屏接不到清晰像。':`${nature}。像在透镜${v>0?'另一侧':'物体同侧'} ${fmt(Math.abs(v))} cm 处，像高是物高的 ${fmt(Math.abs(m))} 倍。${v>0?'光线在实像处会聚后继续传播，不会在像的位置终止。':'虚线是出射光线的反向延长线，真实光并未在虚像处相交，不能用光屏承接。'}`;
 write(svgFrame(body,nature),values,text);
}
root.drawLab=function(){
 if(!find(view.lab))return;
 if(view.lab==='lever')drawLever();else if(view.lab==='buoyancy')drawBuoy();else if(view.lab==='lens')drawLens();else{
  baseDraw();
  if(view.lab==='circuit'&&labState.circuit.voltage===0){document.querySelector('#labCanvas line[marker-end]')?.remove();document.getElementById('labConclusion').textContent='U=0 V，I=0 A，P=0 W。电路中没有电流，图中不显示电流方向箭头。';}
  if(view.lab==='reflection'&&labState.reflection.angle===0){
   const group=document.querySelector('#labCanvas svg > g');
   group.insertAdjacentHTML('beforeend',line(235,145,235,182,'#b38231','marker-end="url(#arrA)"')+line(235,128,235,94,'#327358','marker-end="url(#arrG)"'));
  }
 }
};
root.guide=function(){return baseGuide().replace('本次修订 · v1.1','实验模型修订 · v1.2').replace('补足滑轮与功的题设条件，修正数值输入歧义、开放题自查和帮助记录，修复搜索与浏览器返回问题，并校验导入记录。原有 20 课、160 题及 6 个模型均保留。','杠杆加入从静止释放、转动方向、真实力臂与限位反力矩。浮力按实际浸入体积计算，并显示固定力、阻力和底部支持力；支持播放、暂停和逐步观察。透镜保持物高不变，光线在实像后继续传播。20课与160题未改动。').replace('本文件为复查修订版 v1.1。','实验模型为修订版 v1.2，核对日期2026-09-19。');};
// Test hooks expose only model state, never learning records or personal notes.
root.WuliLabDebug={snapshot:()=>({id:view.lab,playing,state:dynamic(view.lab)?{...runtime[view.lab]}:null,params:{...labState[view.lab]}}),advance:dt=>{pause();const id=view.lab;if(!dynamic(id))return;const p=labState[id],q=runtime[id];if(id==='lever'){leverRelease(p,q);leverStep(p,q,dt);}else{buoyRelease(p,q);buoyStep(p,q,dt);}root.drawLab();}};
root.render();
})(typeof window!=='undefined'?window:globalThis);
