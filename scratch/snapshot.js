// Dumps the numbers Batch 4 must not move: anchor, band 1, Siang, every row's
// score, interval and probability. Usage: node scratch/snapshot.js <path-to-appRuntime.ts> <out.json>
const fs=require('fs'), vm=require('vm'), path=require('path');
const target=process.argv[2], out=process.argv[3];
let h=fs.readFileSync(path.join(__dirname,'..','tests','harness.js'),'utf8');
h=h.replace("path.join(ROOT, 'src/appRuntime.ts')", JSON.stringify(target));
h=h.replace("module.exports = { loadApp, ROOT };","module.exports={loadApp};");
fs.writeFileSync('/tmp/_h.js', h);
const {loadApp}=require('/tmp/_h.js');
const a=loadApp();
const t0=Date.now(); a.render(); const ms=Date.now()-t0;
const rows=a.__ctx.window.__rows;
const ans=a.answerUnder(rows.map(x=>({r:x.r})), a.W);
const snap={
  ms,
  anchor:{district:ans.district, lo:+ans.lo.toFixed(4), hi:+ans.hi.toFixed(4), size:ans.size, peers:ans.peers},
  band1: rows.filter(x=>x.band===1).map(x=>x.r.district),
  siang: (()=>{const s=rows.filter(x=>x.r.district==='Siang')[0]; return {score:+s.score.toFixed(4), lo:+s.lo.toFixed(4), hi:+s.hi.toFixed(4), cov:s.cov, band:s.band};})(),
  rows: rows.map(x=>({d:x.r.district, s:+x.score.toFixed(4), lo:+x.lo.toFixed(4), hi:+x.hi.toFixed(4), p:+(x.p||0).toFixed(4), b:x.band}))
};
fs.writeFileSync(out, JSON.stringify(snap));
console.log('wrote', out, 'render ms', ms, 'rows', snap.rows.length);
