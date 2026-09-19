'use strict';
const assert=require('node:assert/strict');
const m=require(process.argv[2]||'./lab-models-v1.2.js');
let checks=0,leverCases=0,buoyCases=0;
const eq=(a,b,e=1e-8)=>{checks++;assert.ok(Number.isFinite(a)&&Math.abs(a-b)<=e,`${a} != ${b}`);};
const ok=(condition,message)=>{checks++;assert.ok(condition,message);};
for(let lf=1;lf<=10;lf++)for(let ll=1;ll<=5;ll++)for(let rf=1;rf<=10;rf++)for(let rl=1;rl<=5;rl++){
 const p={leftF:lf,leftL:ll/10,rightF:rf,rightL:rl/10},q=m.leverStart(),expected=(rf*rl-lf*ll)/10;
 eq(m.leverForces(p,q).net,0);m.leverRelease(p,q);m.leverStep(p,q,.05);
 if(Math.abs(expected)<1e-9){eq(q.theta,0);eq(q.omega,0);ok(q.phase==='balanced','equal moments must stay level');}
 else {ok(Math.sign(q.theta)===Math.sign(expected),'wrong tilt');m.leverStep(p,q,15);eq(Math.abs(q.theta),m.LIMIT);ok(q.phase==='limit','unequal moments require stop');const f=m.leverForces(p,q);eq(f.net,0);ok(Math.abs(f.tau)>0,'stop is not equal moments');eq(f.leftArm,p.leftL*Math.cos(q.theta));eq(f.rightArm,p.rightL*Math.cos(q.theta));}
 leverCases++;
}
let minTop=Infinity,maxBottom=-Infinity,maxSettle=0;
for(let ro=200;ro<=2000;ro+=100)for(let rl=800;rl<=1200;rl+=100)for(let volume=100;volume<=600;volume+=50){
 const p={rhoObj:ro,rhoLiq:rl,volume},q=m.buoyStart();let f=m.buoyForces(p,q);
 eq(f.fraction,1);eq(f.net,0);eq(f.buoy,rl*9.8*volume/1e6);eq(f.weight,ro*9.8*volume/1e6);
 m.buoyRelease(p,q);f=m.buoyForces(p,q);eq(f.hold,0);
 if(ro!==rl)ok(Math.sign(f.accel)===Math.sign(ro-rl),'release acceleration sign');
 for(let step=0;step<1500&&q.phase==='released';step++){
  m.buoyStep(p,q,.02);f=m.buoyForces(p,q);
  ok(f.displaced>=0&&f.displaced<=f.volume+1e-14,'invalid displacement');
  eq(f.buoy,rl*9.8*f.volume*f.fraction);eq(f.weight,ro*9.8*volume/1e6);
  ok(q.z+f.height/2<=m.DEPTH+1e-9,'penetrated support');ok(f.drag*q.v<=1e-12,'drag adds energy');
  if(f.fraction===1)eq(f.buoy,rl*9.8*volume/1e6);
  minTop=Math.min(minTop,q.z-f.height/2);maxBottom=Math.max(maxBottom,q.z+f.height/2);
 }
 maxSettle=Math.max(maxSettle,q.time);f=m.buoyForces(p,q);
 if(ro<rl){ok(q.phase==='floating',`did not settle ${ro}/${rl}/${volume}: ${JSON.stringify(q)}`);eq(f.buoy,f.weight);eq(f.fraction,ro/rl);eq(f.normal,0);eq(f.displaced,volume/1e6*ro/rl);}
 else if(ro===rl){ok(q.phase==='suspended','neutral object not suspended');eq(q.z,.14);eq(q.v,0);eq(f.fraction,1);}
 else {ok(q.phase==='bottom','heavy object not supported');eq(f.buoy+f.normal,f.weight);ok(f.normal>0,'support missing');eq(f.fraction,1);}
 eq(f.net,0);eq(q.v,0);buoyCases++;
}
// Independent reference cases requested by the learner.
for(const [rho,expectedF,expectedV,expectedN]of [[600,1.176,120,0],[1000,1.96,200,0],[1500,1.96,200,.98]]){
 const p={rhoObj:rho,rhoLiq:1000,volume:200},q=m.buoyRelease(p,m.buoyStart());m.buoyStep(p,q,20);const f=m.buoyForces(p,q);
 eq(f.buoy,expectedF);eq(f.displaced*1e6,expectedV);eq(f.normal,expectedN);
}
// Thin-lens results and geometric ray intersections, including u=f.
for(let u=5;u<=40;u++){
 const a=m.lensModel(u);eq(a.objectHeight,3);
 if(u===10){ok(a.v===null&&a.m===null,'focus must not produce finite image');continue;}
 eq(1/u+1/a.v,1/10);eq(a.m,-a.v/u);ok((a.kind==='virtual')===(u<10),'image type');
 const h=a.objectHeight*a.scale,iy=-a.m*h,parallelY=-h+(a.v*a.scale)*h/(10*a.scale),centralY=(a.v*a.scale)*h/(u*a.scale);
 eq(parallelY,iy);eq(centralY,iy);
}
console.log(JSON.stringify({version:m.version,status:'passed',leverCases,buoyCases,lensCases:36,checks,maxSettleSeconds:maxSettle,minObjectTopMetres:minTop,maxObjectBottomMetres:maxBottom},null,2));
