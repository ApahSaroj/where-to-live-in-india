#!/usr/bin/env python3
"""Batch 2: build the js replacement spec and apply it to src/editorial.py."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, 'src', 'appRuntime.ts')
ED = os.path.join(ROOT, 'src', 'editorial.py')

app = open(APP, encoding='utf-8').read()

def fn(name):
    m = re.search(r'^function %s\(.*?^\}\n' % re.escape(name), app, re.S | re.M)
    if not m:
        raise SystemExit('function not found: ' + name)
    return m.group(0)

def escape(js):
    return js.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n')

reps = []

# 0. bounds, canonical key, seed: inserted before posteriorTop
anchor = 'function posteriorTop(rows){'
block = """// ---- missing dimensions, intervals and equivalence bands ----
// A dimension that carries weight and has no measurement is carried at the
// middle of that dimension's measured range, and the interval below lets it
// roam across the measured 5th to 95th percentile. Weights always sum to one:
// nothing is renormalised when a dimension is missing, so a district with no
// air figure is not scored as though air did not count.
const MISS_BOUNDS = {};
DIMS.forEach(function(d){
  const v = DATA.districts.map(function(r){ return dimScore(r, d.k, 0); })
    .filter(function(s){ return s !== null; }).sort(function(a,b){ return a-b; });
  MISS_BOUNDS[d.k] = v.length
    ? { lo: v[Math.floor(v.length*0.05)], hi: v[Math.floor(v.length*0.95)] }
    : { lo: 0, hi: 100 };
});
function canonicalKey(r){
  if(r.mapkey != null) return String(r.mapkey);
  if(r.lgd != null) return String(r.lgd);
  return r.state + '|' + r.district;
}
function districtSeed(r){ return hashStr('wtl-v2|' + canonicalKey(r)); }
function intervalOf(r, w){
  const b = bootstrap(r, 0, w);
  return { lo: (b.lo===null?0:b.lo), hi: (b.hi===null?100:b.hi) };
}
// bands: the anchor is the eligible district with the highest lower bound; its
// band is every district whose upper bound reaches that lower bound. Bands never
// overlap, and inside a band the order is alphabetical, because the data does
// not separate those districts.
function bandRows(rows){
  const pool0 = rows.slice().sort(function(a,b){ return (b.lo-a.lo) || a.r.district.localeCompare(b.r.district); });
  const out = []; let n = 0; let pool = pool0;
  while(pool.length){
    n++;
    const anchor = pool[0];
    const members = pool.filter(function(o){ return o.hi >= anchor.lo; });
    members.forEach(function(o){ o.band = n; o.anchor = (o === anchor); });
    members.sort(function(a,b){ return a.r.district.localeCompare(b.r.district); });
    members.forEach(function(o){ out.push(o); });
    pool = pool.filter(function(o){ return o.hi < anchor.lo; });
  }
  return { rows: out, bands: n };
}
""" + anchor
reps.append((anchor, block))

# 1. posteriorTop: no renormalisation, missing dims roam inside their bounds
reps.append((fn('posteriorTop'), """function posteriorTop(rows){
  const D = 120, probs = new Array(rows.length).fill(0);
  const seeds = rows.map(x=>districtSeed(x.r));
  const J = {health:2.5,edu:2.0,air:15.0,climate:1.0,shelter:0,livelihood:3.0,power:1.0,water:5.0};
  for(let d=0; d<D; d++){
    const vals = new Array(rows.length);
    for(let i=0;i<rows.length;i++){
      _seed = (seeds[i] ^ Math.imul(d+1, 2654435761)) >>> 0;
      let num=0;
      DIMS.forEach(dd=>{ const wd=W[dd.k]||0; if(!wd) return;
        const s=dimScore(rows[i].r, dd.k, gauss()*J[dd.k]);
        if(s===null){ const b=MISS_BOUNDS[dd.k]; num += wd*(b.lo + (b.hi-b.lo)*rnd()); }
        else num += wd*s; });
      vals[i] = num;
    }
    const sorted = vals.slice().sort((a,b)=>a-b);
    const thr = sorted[Math.max(0,Math.floor(sorted.length*0.9)-1)];
    for(let i=0;i<vals.length;i++) if(vals[i] >= thr) probs[i]++;
  }
  return probs.map(p=>p/D);
}
"""))

# 2. composite
reps.append((fn('composite'), """function composite(r,w,jitter){
  let num=0, used=0; const missing=[];
  DIMS.forEach(d=>{ const wd=w[d.k]||0;
    const s=dimScore(r,d.k,jitter);
    if(s===null){
      if(wd>0){ missing.push(d.k); const b=MISS_BOUNDS[d.k]; num += wd*((b.lo+b.hi)/2); }
      return;
    }
    used++;
    if(wd>0) num += wd*s;
  });
  return {score:(used?num:null), cov:used, missing:missing};
}
"""))

# 3. bootstrap
reps.append((fn('bootstrap'), """function bootstrap(r,draws,warg){
  const WX = warg || W;
  _seed = districtSeed(r);
  const out=[]; const J={health:2.5,edu:2.0,air:15.0,climate:1.0,shelter:0,livelihood:3.0,power:1.0,water:5.0};
  for(let i=0;i<DRAWS;i++){
    let num=0;
    DIMS.forEach(d=>{ const wd=WX[d.k]||0; if(!wd) return;
      const s=dimScore(r,d.k, gauss()*J[d.k]);
      if(s===null){ const b=MISS_BOUNDS[d.k]; num += wd*(b.lo + (b.hi-b.lo)*rnd()); }
      else num += wd*s; });
    out.push(num);
  }
  out.sort((a,b)=>a-b);
  return out.length ? {lo:out[Math.floor(out.length*0.05)], hi:out[Math.floor(out.length*0.95)]} : {lo:null,hi:null};
}
"""))

# 4. answerUnder: anchor by lower bound, return the inseparable set
reps.append((fn('answerUnder'), """function answerUnder(rows, w){
  const scored = rows.map(x=>({x, c:composite(x.r,w)})).filter(o=>o.c.score!==null)
    .sort((a,b)=>(b.c.score-a.c.score)).slice(0,80);
  if(!scored.length) return null;
  const iv = scored.map(o=>{ const b=bootstrap(o.x.r,0,w); return {x:o.x, lo:(b.lo===null?0:b.lo), hi:(b.hi===null?100:b.hi), score:o.c.score}; });
  iv.sort((a,b)=> (b.lo-a.lo) || a.x.r.district.localeCompare(b.x.r.district));
  const anchor = iv[0];
  const set = iv.filter(o=> o.hi >= anchor.lo);
  return {district: anchor.x.r.district, lo: anchor.lo,
          hi: Math.max.apply(null, set.map(o=>o.hi)),
          peers: set.filter(o=>o!==anchor).map(o=>o.x.r.district).sort(),
          size: set.length};
}
"""))

# 5. render: band the pool instead of sorting by posterior then score
old_sort = """  const post = posteriorTop(rows);
  rows.forEach((x,i)=>{ x.p = post[i]; });
  rows.sort((a,b)=> (b.p-a.p) || (b.score-a.score));

  window.__rows = rows;"""
new_sort = """  const post = posteriorTop(rows);
  rows.forEach((x,i)=>{ x.p = post[i]; });
  const ivs = rows.map(x=>{ const b=bootstrap(x.r); return {r:x.r, x:x, score:x.score, cov:x.cov, missing:x.missing, p:x.p, lo:(b.lo===null?0:b.lo), hi:(b.hi===null?100:b.hi)}; });
  const banded = bandRows(ivs);
  rows.length = 0;
  banded.rows.forEach(o=>{ o.x.band = o.band; o.x.anchor = o.anchor; o.x.lo = o.lo; o.x.hi = o.hi; rows.push(o.x); });
  window.__bands = banded.bands;
  window.__rows = rows;"""
reps.append((old_sort, new_sort))

# rows carry the missing list from composite
reps.append(("""    const c = composite(r,W);
    return {r, score:c.score, cov:c.cov};""",
             """    const c = composite(r,W);
    return {r, score:c.score, cov:c.cov, missing:c.missing};"""))

# 6. rowHtml: band label instead of an ordinal rank, plus unmeasured badge
reps.append(("""    '<span class="rk num">'+(i+1)+'</span>'+""",
             """    '<span class="rk num">B'+x.band+'</span>'+"""))
reps.append(("""      '<span class="cov">'+x.cov+' of '+DATA.counts.ndims+' measured'+(x.r.livelihood?'<span class="dag">†</span>':'')+'</span></span>'+""",
             """      '<span class="cov">'+x.cov+' of '+DATA.counts.ndims+' measured'+(x.r.livelihood?'<span class="dag">†</span>':'')+
        ((x.missing&&x.missing.length)?' · <b class="unv">unmeasured: '+x.missing.map(dimLabel).join(', ')+'</b>':'')+'</span></span>'+"""))

# 7. renderResult: the answer is the anchor of the first band
old_res = """  const byScore = rows.slice().sort((a,b)=>b.score-a.score);
  const iv = byScore.slice(0,40).map(x=>{ const b=bootstrap(x.r); return {x, lo:(b.lo===null?x.score:b.lo), hi:(b.hi===null?x.score:b.hi)}; });
  const lead = iv[0];
  const band = iv.filter(o=> o.lo <= lead.hi && o.hi >= lead.lo);
  // the answer is the best-covered district inside the leading band, not simply the highest score:
  // a district scored on three dimensions is measured on a different basket from one scored on six.
  const chosen = band.slice().sort((a,b)=> (b.x.cov-a.x.cov) || (b.x.score-a.x.score))[0];
  const top = chosen.x;
  const level = band.filter(o=>o!==chosen).map(o=>o.x.r.district);
  const myRank = byScore.findIndex(o=>o===top)+1;
  const bandNote = band.length>1 ? (band.length+' districts are level on the intervals. The one shown is the best-covered of them, on '+top.cov+' of '+DATA.counts.ndims+' dimensions.') : '';"""
new_res = """  const byScore = rows.slice();
  const band = rows.filter(x=>x.band===1);
  const top = band.filter(x=>x.anchor)[0] || band[0];
  const chosen = {lo: top.lo, hi: Math.max.apply(null, band.map(x=>x.hi))};
  const level = band.filter(x=>x!==top).map(x=>x.r.district);
  const bandNote = band.length>1 ? (band.length+' districts are inseparable on the intervals: none of them can be put above another. They are listed alphabetically; the one shown is the anchor, the district with the highest lower bound in the band.') : '';"""
reps.append((old_res, new_res))

reps.append(("""Score '+top.score.toFixed(1)+' of 100 · 90 per cent interval '+chosen.lo.toFixed(1)+' to '+chosen.hi.toFixed(1)+' · ranked '+myRank+' of '+rows.length+' on that score</span></div>'+""",
             """Score '+top.score.toFixed(1)+' of 100 · 90 per cent interval '+chosen.lo.toFixed(1)+' to '+chosen.hi.toFixed(1)+' · band 1 of '+window.__bands+', '+band.length+' districts in it</span></div>'+"""))

# 8. mapOpen: band instead of rank
reps.append(("""  const rank=(sc===null)?'':'rank '+((rows.filter(x=>x.score>sc).length)+1)+' of '+rows.length;""",
             """  const bandNo=(rows.filter(x=>x.r===r)[0]||{}).band;
  const rank=(sc===null||!bandNo)?'':'band '+bandNo+' of '+(window.__bands||rows.length);"""))

# 9. updateUncertainty: bands, no ordinal positions
old_unc = """  const iv = rows.map(x=>{ const b=bootstrap(x.r); return {x, lo:(b.lo===null?x.score:b.lo), hi:(b.hi===null?x.score:b.hi)}; });
  const top = iv[0];
  const overlap = iv.filter(o=> o.lo <= top.hi && o.hi >= top.lo);
  document.getElementById('uncertainty-lede').innerHTML =
    'The leader on score is <b>'+top.x.r.district+'</b> at '+top.x.score.toFixed(1)+', with a 90 per cent interval of '+
    top.lo.toFixed(1)+' to '+top.hi.toFixed(1)+'. <b>'+overlap.length+' of '+rows.length+
    '</b> districts have an interval that overlaps the leader\\'s. Among those, this data does not establish an order. '+
    (overlap.length<rows.length ? 'The remaining '+(rows.length-overlap.length)+' are separated from the leader. ' : '')+
    'The answer at the top of the page is the best-covered district inside that overlapping group, not simply the highest score.';
  let t = '<table><thead><tr><th>Place</th><th>District</th><th>Score</th><th>90% interval</th><th>Separated from the leader?</th></tr></thead><tbody>';
  iv.slice(0,12).forEach((o,i)=>{
    const sep = (o.lo > top.hi) ? 'Yes, above' : ((o.hi < top.lo) ? 'Yes, below' : 'No');
    t += '<tr><td class="n">'+(i+1)+'</td><td>'+o.x.r.district+'</td><td class="n">'+o.x.score.toFixed(1)+
         '</td><td class="n">'+o.lo.toFixed(1)+' to '+o.hi.toFixed(1)+'</td><td>'+sep+'</td></tr>';
  });"""
new_unc = """  const iv = rows.map(x=>({x, lo:x.lo, hi:x.hi}));
  const top = iv[0];
  const first = rows.filter(x=>x.band===1);
  document.getElementById('uncertainty-lede').innerHTML =
    'The first band holds <b>'+first.length+' of '+rows.length+
    '</b> districts. Its anchor is <b>'+top.x.r.district+'</b>, the district with the highest lower bound, at '+
    top.lo.toFixed(1)+'. Every district in the band reaches that lower bound with its own upper bound, so the data does not put any of them above another. '+
    'The remaining '+(rows.length-first.length)+' districts fall into later bands, each separated from the one before.';
  let t = '<table><thead><tr><th>Band</th><th>District</th><th>Score</th><th>90% interval</th><th>Separated from the band before?</th></tr></thead><tbody>';
  iv.slice(0,12).forEach((o)=>{
    const prev = iv.filter(p=>p.x.band===o.x.band-1)[0];
    const sep = !prev ? 'First band' : ((o.lo > prev.hi) ? 'Yes, above' : 'Yes, below');
    t += '<tr><td class="n">B'+o.x.band+'</td><td>'+o.x.r.district+'</td><td class="n">'+o.x.score.toFixed(1)+
         '</td><td class="n">'+o.lo.toFixed(1)+' to '+o.hi.toFixed(1)+'</td><td>'+sep+'</td></tr>';
  });"""
reps.append((old_unc, new_unc))

# 10. stateRanking: band membership instead of an ordinal place
old_sr = """function stateRanking(byScore){
  const total = DATA.districts.filter(r=>stateOf(r)===STATE).length;
  const n = Math.min(6, byScore.length);
  let h = '<h4 class="a-rank-h">'+STATE+', ranked</h4>';
  h += '<table class="a-rank"><thead><tr><th>In '+STATE+'</th><th>District</th><th>Score</th><th>Measured</th></tr></thead><tbody>';
  byScore.slice(0,n).forEach((x,i)=>{
    h += '<tr><td class="n">'+(i+1)+'</td><td>'+x.r.district+'</td><td class="n">'+x.score.toFixed(1)+'</td><td class="n">'+x.cov+' of '+DATA.counts.ndims+'</td></tr>';
  });
  h += '</tbody></table>';
  h += '<p class="a-src">The top '+WORDS[n]+' of '+byScore.length+' ranked in '+STATE+', out of '+total+' districts there. '+
       'Every district is scored on the same fixed 0 to 100 scales whether or not a state is chosen, so these scores compare across states as well as inside one.</p>';
  return h;
}"""
new_sr = """function stateRanking(byScore){
  const total = DATA.districts.filter(r=>stateOf(r)===STATE).length;
  const inState = byScore.filter(x=>stateOf(x.r)===STATE);
  const n = Math.min(6, inState.length);
  let h = '<h4 class="a-rank-h">'+STATE+', by band</h4>';
  h += '<table class="a-rank"><thead><tr><th>Band</th><th>District</th><th>Score</th><th>Measured</th></tr></thead><tbody>';
  inState.slice(0,n).forEach((x)=>{
    h += '<tr><td class="n">B'+x.band+'</td><td>'+x.r.district+'</td><td class="n">'+x.score.toFixed(1)+'</td><td class="n">'+x.cov+' of '+DATA.counts.ndims+'</td></tr>';
  });
  h += '</tbody></table>';
  h += '<p class="a-src">The first '+WORDS[n]+' of '+inState.length+' districts in '+STATE+', out of '+total+' there, listed by band and then alphabetically inside each band. '+
       'Every district is scored on the same fixed 0 to 100 scales whether or not a state is chosen, so these scores compare across states as well as inside one.</p>';
  return h;
}"""
reps.append((old_sr, new_sr))

# 11. the worked example uses the anchor of the published-weight answer
reps.append(("""  const ranked = DATA.districts.map(function(r){ const c=composite(r,w); return {r:r, s:c.score, cov:c.cov}; })
    .filter(function(x){ return x.s!==null && x.cov===DIMS.length; }).sort(function(a,b){ return b.s-a.s; });
  if(!ranked.length){ el.innerHTML=''; return; }
  const r = ranked[0].r;""",
             """  const ans = answerUnder(DATA.districts.map(function(r){ return {r:r}; }), w);
  if(!ans){ el.innerHTML=''; return; }
  const r = DATA.districts.filter(function(d){ return d.district===ans.district; })[0];"""))

# apply: append new js edits to editorial.EDITS
ed = open(ED, encoding='utf-8').read()
for old, new in reps:
    if app.count(old) != 1:
        raise SystemExit('old appears %d times in the built runtime: %r' % (app.count(old), old[:90]))
entries = []
for old, new in reps:
    entries.append('("js", %r,\n         %r, 1),\n' % (old, new))
marker = '\n]\n'
if not ed.rstrip().endswith(']'):
    raise SystemExit('editorial.py does not end with the EDITS list')
head = ed.rstrip()
assert head.endswith(']')
head = head[:-1]
if not head.endswith('\n'):
    head += '\n'
open(ED, 'w', encoding='utf-8').write(head + ''.join(entries) + ']\n')
print('appended %d js edits' % len(entries))
