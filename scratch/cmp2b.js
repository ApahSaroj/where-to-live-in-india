const {loadApp}=require('/downloads/wtl-app/scratch/h.js');
const a=loadApp(); a.render();
const rows=a.__ctx.window.__rows;
const arr=rows.map(x=>({k:x.r.state+'|'+x.r.district, d:x.r.district, st:x.r.state,
  edu:a.dimScore(x.r,'edu'), score:x.score, band:x.band, comp:x.score}));
// schools-first preset ranking
a.setPrio('edu'); a.render();
const eduRows=a.__ctx.window.__rows.slice(0,15).map(x=>x.r.district+':'+x.score.toFixed(1));
a.setPrio('balanced'); a.render();
const cov=a.__ctx.window.__rows.filter(x=>x.r.edu).length;
require('fs').writeFileSync(process.env.OUT, JSON.stringify({arr, eduTop:eduRows, cov}));
