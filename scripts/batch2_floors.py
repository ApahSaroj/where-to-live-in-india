#!/usr/bin/env python3
"""Batch 2, part two: strict floors on intervals and nulls."""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, 'src', 'appRuntime.ts')
ED = os.path.join(ROOT, 'src', 'editorial.py')
app = open(APP, encoding='utf-8').read()
reps = []

# per-dimension interval and the three-way floor verdict
anchor = 'function render(){'
block = """const DIM_JITTER = {health:2.5,edu:2.0,air:15.0,climate:1.0,shelter:0,livelihood:3.0,power:1.0,water:5.0};
// A dimension's own interval, from the same error widths the composite interval
// uses. Census counts carry no sampling error, so their interval is the value.
function dimInterval(r,k){
  const s0 = dimScore(r,k,0);
  if(s0===null) return null;
  const J = DIM_JITTER[k] || 0;
  if(!J) return {lo:s0, hi:s0};
  _seed = (districtSeed(r) ^ hashStr('dim|'+k)) >>> 0;
  const out=[];
  for(let i=0;i<80;i++){ const s=dimScore(r,k,gauss()*J); if(s!==null) out.push(s); }
  if(!out.length) return {lo:s0, hi:s0};
  out.sort((a,b)=>a-b);
  return {lo:out[Math.floor(out.length*0.05)], hi:out[Math.floor(out.length*0.95)]};
}
// A hard floor is a claim about the measurement, not the point estimate:
// pass only when the whole interval clears it; borderline when the interval
// straddles it; unverified when the dimension was never measured, which is not
// the same as clean.
function floorClass(r,k,T){
  const iv = dimInterval(r,k);
  if(!iv) return 'unverified';
  if(iv.lo >= T) return 'pass';
  if(iv.hi >= T) return 'borderline';
  return 'fail';
}
""" + anchor
reps.append((anchor, block))

old_pool = """  const keep = x=>{
    if(COV && x.cov < DIMS.length) return false;
    if(FLOOR_DIM){ const s = dimScore(x.r, FLOOR_DIM); if(s!==null && s < FLOOR_VAL) return false; }
    return true;
  };
  const pool = STATE ? all.filter(x=>stateOf(x.r)===STATE) : all;
  let removedFloor = 0, removedCov = 0;
  const rows = pool.filter(x=>{
    if(COV && x.cov < DIMS.length){ removedCov++; return false; }
    if(FLOOR_DIM){ const s = dimScore(x.r, FLOOR_DIM); if(s!==null && s < FLOOR_VAL){ removedFloor++; return false; } }
    return true;
  });"""
new_pool = """  const pool = STATE ? all.filter(x=>stateOf(x.r)===STATE) : all;
  let removedFloor = 0, removedCov = 0, unverifiedFloor = 0, borderlineFloor = 0;
  const keep = x=>{
    if(COV && x.cov < DIMS.length) return false;
    if(FLOOR_DIM){ const c = floorClass(x.r, FLOOR_DIM, FLOOR_VAL); if(c==='unverified' || c==='fail') return false; }
    return true;
  };
  const rows = pool.filter(x=>{
    if(COV && x.cov < DIMS.length){ removedCov++; return false; }
    if(FLOOR_DIM){
      const c = floorClass(x.r, FLOOR_DIM, FLOOR_VAL);
      x.floor = c;
      if(c==='unverified'){ unverifiedFloor++; removedFloor++; return false; }
      if(c==='fail'){ removedFloor++; return false; }
      if(c==='borderline') borderlineFloor++;
    }
    return true;
  });
  window.__floor = {dim: FLOOR_DIM, val: FLOOR_VAL, unverified: unverifiedFloor, borderline: borderlineFloor};"""
reps.append((old_pool, new_pool))

reps.append(("""(removedFloor?' · '+removedFloor+' removed by the floor':'')+(removedCov?' · '+removedCov+' removed by coverage':'')+""",
             """(removedFloor?' · '+removedFloor+' removed by the floor'+(window.__floor&&window.__floor.unverified?' ('+window.__floor.unverified+' of them carry no measurement of '+dimLabel(window.__floor.dim)+', so nothing shows they clear it)':''):'')+
            (window.__floor&&window.__floor.borderline?' · '+window.__floor.borderline+' borderline on the floor, their interval straddles it':'')+
            (removedCov?' · '+removedCov+' removed by coverage':'')+"""))

# the bootstrap cache key follows the canonical key, not the display name
reps.append(("""  const k = x.r.district + '|' + x.r.state;""",
             """  const k = canonicalKey(x.r);"""))

# borderline rows say so
reps.append(("""    '<span class="rk num">B'+x.band+'</span>'+""",
             """    '<span class="rk num">B'+x.band+(x.floor==='borderline'?'<i class="bd" title="The interval straddles the floor">*</i>':'')+'</span>'+"""))

for old, new in reps:
    if app.count(old) != 1:
        raise SystemExit('old appears %d times: %r' % (app.count(old), old[:80]))
ed = open(ED, encoding='utf-8').read().rstrip()
assert ed.endswith(']')
entries = ''.join('("js", %r,\n         %r, 1),\n' % (o, n) for o, n in reps)
open(ED, 'w', encoding='utf-8').write(ed[:-1] + entries + ']\n')
print('appended %d js edits' % len(reps))
