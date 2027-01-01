const {loadApp}=require('/downloads/wtl-app/scratch/h.js');
const a=loadApp(); a.render();
const rows=a.__ctx.window.__rows;
const out={rows:rows.map(x=>({k:x.r.state+'|'+x.r.district,d:x.r.district,edu:a.dimScore(x.r,'edu'),band:x.band,comp:x.score})),
  band1:rows.filter(x=>x.band===1).map(x=>x.r.district),
  bands:Object.fromEntries([1,2,3,4,5,6,7].map(n=>[n,rows.filter(x=>x.band===n).length]))};
require('fs').writeFileSync(process.env.OUT, JSON.stringify(out));
