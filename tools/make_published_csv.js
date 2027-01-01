const {loadApp}=require(require('path').join(__dirname,'..','tests','harness.js'));
const app=loadApp();
app.setFloor('',0);app.setState('');app.setKids(false);app.setPrio('balanced');
app.setCov(false); app.render();
const ranked=(app.__ctx.window.__rows||[]).slice();
const bands=app.__ctx.window.__bands;
const key=x=>app.canonicalKey(x.r);
const seen=new Set(ranked.map(key));
// every active district the ranked view leaves out, scored and drawn the same way
const rest=app.DATA.districts.filter(r=>!seen.has(app.canonicalKey(r)))
  .map(r=>{const b=app.bootstrap(r,0,app.W); const c=app.composite(r,app.W);
           return {r, cov:c.cov, score:c.score, lo:(b.lo===null?0:b.lo), hi:(b.hi===null?100:b.hi), p:0};})
  .sort((a,b)=>(b.score-a.score));
const all=ranked.concat(rest);
const num=(v,dp)=>{const r=Math.round(v*Math.pow(10,dp))/Math.pow(10,dp); return String(r);};
const out=['display_order,lgd,state,district,score_default,interval_low,interval_high,band,top_tenth_probability,dimensions_measured,anchor_district'];
all.forEach((x,i)=>{
  const banded=(x.cov>=6 && x.band!=null)?'B'+x.band:'';
  out.push([i+1,x.r.lgd,x.r.state,x.r.district,String(x.r.score),num(x.lo,4),num(x.hi,4),banded,num(x.p,3),x.cov,(banded&&x.anchor)?'True':'False'].join(','));
});
require('fs').writeFileSync(require('path').join(__dirname,'..','data','published_ranking_709.csv'), out.join('\r\n')+'\r\n');
console.log('rows',all.length,'ranked',ranked.length,'rest',rest.length,'bands',bands);
