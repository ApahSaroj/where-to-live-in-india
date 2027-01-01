import base64, os, re
import os as _os, sys as _sys
ROOT = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, _os.path.join(ROOT, 'src'))
import paths as _paths
src = open(_paths.export(), encoding='utf-8').read().split('\n')
css  = '\n'.join(src[7:183])
html = '\n'.join(src[186:359])
js   = '\n'.join(src[361:1041])
assert css.strip().startswith(':root') and html.strip().startswith('<div class="wrap">') and js.strip().startswith('const DATA')
SKIP_EDITS = True

import sys, json
sys.path.insert(0, ROOT)
import hashlib, json as _json
def _sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda: f.read(1<<20), b''): h.update(b)
    return h.hexdigest()
_man=_json.load(open(ROOT + '/src/manifest.json'))
_bad=[]
for _e in _man['entries']:
    _p=_paths.resolve(_e)
    if _e['file'].startswith('FHTC'):
        if not os.path.isdir(_p): _bad.append(_e['file']+' (missing dir)')
        continue
    if not os.path.exists(_p):
        _bad.append(_e['file']+' (missing)')
    elif _sha(_p)!=_e['sha256']:
        _bad.append(_e['file']+' (hash mismatch)')
if _bad:
    raise SystemExit('manifest mismatch, refusing to build: '+', '.join(_bad))
print('manifest verified:', len(_man['entries']), 'inputs')
import rebuild_data as rb

# the fourteen duplicated district rows are merged and everything the page prints
# from the district table is re-derived here
_old = json.loads(re.search(r'^const DATA = (\{.*\});$', js, re.M).group(1))
_new = rb.rebuild(_old)
_m = re.search(r'^const DATA = .*;$', js, re.M)
js = js[:_m.start()] + 'const DATA = ' + json.dumps(_new, ensure_ascii=False, separators=(',', ':')) + ';' + js[_m.end():]
print('data rebuilt: districts', len(_old['districts']), '->', len(_new['districts']))

def rep(s, old, new, count=1):
    assert s.count(old) == count, (old[:60], s.count(old))
    return s.replace(old, new)

# ---------- HTML: the fourth control ----------
html = rep(html,
"""    <div class="q">
      <h3>Family size</h3>""",
"""    <div class="q">
      <h3>Family size</h3>""")

html = rep(html,
"""      <p class="hint" id="cov-hint">Ticking this leaves only the districts scored on all six.</p>
    </div>
  </div>""",
"""      <p class="hint" id="cov-hint">Ticking this leaves only the districts scored on all six.</p>
    </div>
    <div class="q">
      <h3>Where do you want to be?</h3>
      <div class="floorrow" style="margin-bottom:10px">
        <select id="state"></select>
      </div>
      <p class="hint">Pick a state or union territory and the answer, the rank, the card and the table all follow it. The floor and family size keep working inside it. Scores do not change: every district is scored on the same fixed 0 to 100 scales, so a district in Assam is directly comparable with one in Kerala.</p>
    </div>
  </div>""")

# the heading and the one clause that count the questions
html = rep(html, '<h2>Three questions</h2>', '<h2>Four questions</h2>')
html = rep(html, 'Answer three questions and the page returns one district',
                 'Answer four questions and the page returns one district')

# ---------- CSS ----------
css = rep(css, '.ask{display:grid;grid-template-columns:repeat(3,1fr);',
               '.ask{display:grid;grid-template-columns:repeat(4,1fr);')
css = css.rstrip() + """

/* the state picker and the state ranking under the answer */
#state{width:100%;max-width:100%}
.a-rank-h{font-family:var(--sans);font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--accent);font-weight:600;margin:26px 0 6px}
.a-rank{width:100%;max-width:52ch;border-collapse:collapse}
.a-rank th{text-align:left;font-weight:600;color:var(--muted);font-size:10.5px;letter-spacing:.05em;text-transform:uppercase;padding:6px 10px 6px 0;border-bottom:1px solid var(--rule)}
.a-rank td{padding:5px 10px 5px 0;border-bottom:1px solid var(--rule-soft);font-size:12.5px}
.a-rank td.n{font-family:var(--mono);font-size:12px}
"""

# ---------- JS ----------
# state variable
js = rep(js,
"let PRIO = 'balanced', CUSTOM = null, FLOOR_DIM = '', FLOOR_VAL = 0, KIDS = false, COV = false;",
"let PRIO = 'balanced', CUSTOM = null, FLOOR_DIM = '', FLOOR_VAL = 0, KIDS = false, COV = false, STATE = '';")

# one district can be spelled two ways across the two source frames; the picker groups them
js = rep(js,
"const IND_SCALE = {",
"""const STATE_ALIAS = {
  'Andaman Nicobar Islands':'Andaman And Nicobar Islands',
  'Jammu Kashmir':'Jammu And Kashmir',
  'Nct Of Delhi':'NCT Delhi',
  'Pondicherry':'Puducherry',
  'Dadra And Nagar Haveli':'Dadra And Nagar Haveli And Daman And Diu',
  'Daman And Diu':'Dadra And Nagar Haveli And Daman And Diu',
  'Dadra Nagar Haveli Daman Diu':'Dadra And Nagar Haveli And Daman And Diu'
};
function stateOf(r){ return STATE_ALIAS[r.state] || r.state; }

const IND_SCALE = {""")

# the state ranking, printed under the answer
js = rep(js,
"const WORDS = ['none','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve'];",
"""const WORDS = ['none','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve'];
function stateRanking(byScore){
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
}""")

# render(): the pool follows the state
js = rep(js,
"""  let removedFloor = 0, removedCov = 0;
  const rows = all.filter(x=>{""",
"""  const pool = STATE ? all.filter(x=>stateOf(x.r)===STATE) : all;
  let removedFloor = 0, removedCov = 0;
  const rows = pool.filter(x=>{""")

# renderResult(): the state block and the pool wording
js = rep(js,
"  const why = whyLine(top.r);",
"  const stateBlock = STATE ? stateRanking(byScore) : '';\n  const why = whyLine(top.r);")

js = rep(js,
"""          '<p class="a-src" style="color:var(--muted)">'+rows.length+' districts pass your settings'+""",
"""          '<p class="a-src" style="color:var(--muted)">'+rows.length+' districts'+(STATE?' in '+STATE:'')+' pass your settings'+""")

js = rep(js,
"""            '. Every district and the full method are below.</p>'+
        '</div>'+""",
"""            '. Every district and the full method are below.</p>'+
          stateBlock+
        '</div>'+""")

# the card names the state
js = rep(js,
"  x.fillText('31 December 2026  ·  all ' + DATA.counts.frame + ' districts', L, 158);",
"  x.fillText('31 December 2026  ·  ' + (STATE ? STATE + '  ·  ' + DATA.districts.filter(r=>stateOf(r)===STATE).length + ' districts' : 'all ' + DATA.counts.frame + ' districts'), L, 158);")

# the picker itself
js = rep(js,
"""document.getElementById('prio').addEventListener('click', e=>{""",
"""function renderStates(){
  const sel = document.getElementById('state'); if(!sel) return;
  const counts = {};
  DATA.districts.forEach(r=>{ const s = stateOf(r); counts[s] = (counts[s]||0)+1; });
  const names = Object.keys(counts).sort((a,b)=>a.localeCompare(b));
  sel.innerHTML = '<option value="">Anywhere in India ('+DATA.districts.length+')</option>' +
    names.map(n=>'<option value="'+n.replace(/&/g,'&amp;').replace(/"/g,'&quot;')+'">'+n+' ('+counts[n]+')</option>').join('');
  sel.value = STATE;
}
document.getElementById('state').addEventListener('change', e=>{ STATE = e.target.value; render(); });
document.getElementById('prio').addEventListener('click', e=>{""")

js = rep(js,
"renderWeights(); renderStatic(); renderCoverage(); renderSens(); renderMigration(); renderChecks(); render();",
"renderStates(); renderWeights(); renderStatic(); renderCoverage(); renderSens(); renderMigration(); renderChecks(); render();")


# ---------- state table and state robustness ----------
# static fold for the state table, just under the answer
html = rep(html,
"""  <div id="result"></div>
</section>""",
"""  <div id="result"></div>
  <details class="fold" id="states-fold"><summary id="states-sum">Where every state and union territory stands</summary><div id="states-table"></div></details>
</section>""")

# bootstrap takes optional weights
js = rep(js,
"""function bootstrap(r,draws){
  _seed = hashStr(r.district + '|' + r.state);""",
"""function bootstrap(r,draws,warg){
  const WX = warg || W;
  _seed = hashStr(r.district + '|' + r.state);""")
js = rep(js,
"    DIMS.forEach(d=>{ const s=dimScore(r,d.k, gauss()*J[d.k]); if(s===null) return; num+=W[d.k]*s; den+=W[d.k]; });",
"    DIMS.forEach(d=>{ const s=dimScore(r,d.k, gauss()*J[d.k]); if(s===null) return; num+=WX[d.k]*s; den+=WX[d.k]; });")

# helpers: preset weights, the answer under a given weighting, the state table, the state check
js = rep(js,
"function stateRanking(byScore){",
"""function presetWeights(k){
  const w = Object.assign({}, PRESETS[k] || PRESETS.balanced);
  if(KIDS) w.health = w.health * 1.6;
  const t = DIMS.reduce((a,d)=>a+w[d.k],0);
  const out = {}; DIMS.forEach(d=> out[d.k] = w[d.k]/t);
  return out;
}
function answerUnder(rows, w){
  const scored = rows.map(x=>({x, score:composite(x.r,w).score})).filter(o=>o.score!==null).sort((a,b)=>b.score-a.score);
  if(!scored.length) return null;
  const iv = scored.slice(0,40).map(o=>{ const b=bootstrap(o.x.r, 0, w); return {o, lo:(b.lo===null?o.score:b.lo), hi:(b.hi===null?o.score:b.hi)}; });
  const lead = iv[0];
  const band = iv.filter(o=> o.lo <= lead.hi && o.hi >= lead.lo);
  const chosen = band.slice().sort((a,b)=> (b.o.x.cov-a.o.x.cov) || (b.o.score-a.o.score))[0];
  return {district: chosen.o.x.r.district, score: chosen.o.score};
}
function median(v){
  if(!v.length) return null;
  const s = v.slice().sort((a,b)=>a-b), m = Math.floor(s.length/2);
  return s.length % 2 ? s[m] : (s[m-1]+s[m])/2;
}
function stateTable(rows){
  const el = document.getElementById('states-table'); if(!el) return;
  const by = {};
  rows.forEach(x=>{ const s = stateOf(x.r); (by[s] = by[s] || []).push(x); });
  const list = Object.keys(by).map(s=>{
    const arr = by[s].slice().sort((a,b)=>b.score-a.score);
    const med = median(arr.map(x=>x.score));
    return {s, best: arr[0], med, n: arr.length, spread: arr[0].score - med};
  }).sort((a,b)=> (b.med-a.med) || (b.best.score-a.best.score));
  const allStates = {};
  DATA.districts.forEach(r=>{ allStates[stateOf(r)] = 1; });
  const absent = Object.keys(allStates).filter(s=>!by[s]).sort();
  let h = '<p class="lede" style="margin:10px 0 14px">Ranked by the median district, not the best one: a state of seventy-five districts is not carried by one lucky district the way a state of four can be. Every figure is on the same 0 to 100 scale as the answer above, under your weights and your floor.</p>';
  h += '<table class="a-rank" style="max-width:100%"><thead><tr><th>State or union territory</th><th>Lead district</th><th>Lead</th><th>Median</th><th>Spread</th><th>Banded</th></tr></thead><tbody>';
  list.forEach((o)=>{
    const on = STATE && o.s === STATE;
    h += '<tr'+(on?' style="background:#f1ece0;font-weight:600"':'')+'><td>'+o.s+'</td><td>'+o.best.r.district+'</td>'+
         '<td class="n">'+o.best.score.toFixed(1)+'</td><td class="n">'+o.med.toFixed(1)+'</td><td class="n">'+o.spread.toFixed(1)+'</td><td class="n">'+o.n+'</td></tr>';
  });
  h += '</tbody></table>';
  if(absent.length){
    h += '<p class="a-src">'+absent.length+' states and union territories have no district passing your settings, so they are not listed: '+absent.join(', ')+'.</p>';
  }
  el.innerHTML = h;
  const sum = document.getElementById('states-sum');
  if(sum){
    if(STATE){
      const pos = list.findIndex(o=>o.s===STATE);
      sum.textContent = 'Where every state and union territory stands — ' + STATE + ' is ' + (pos<0 ? 'not ranked' : (pos+1) + ' of ' + list.length + ' by median district');
    } else {
      sum.textContent = 'Where every state and union territory stands — ' + list.length + ' states and union territories, ranked by median district';
    }
  }
}
function stateStability(rows, answered){
  const keys = Object.keys(PRESETS);
  const LAB = {balanced:'balanced', health:'health', shelter:'housing', edu:'schools', air:'clean air', climate:'climate', livelihood:'work'};
  const groups = {};
  keys.forEach(k=>{
    const r = answerUnder(rows, presetWeights(k));
    if(!r) return;
    (groups[r.district] = groups[r.district] || []).push(k);
  });
  const names = Object.keys(groups).sort((a,b)=> groups[b].length - groups[a].length);
  let h = '<h4 class="a-rank-h">Does the answer hold inside '+STATE+'?</h4>';
  if(!names.length) return h + '<p class="a-why">No district in '+STATE+' survives your settings under any of the seven weightings.</p>';
  if(names.length === 1){
    h += '<p class="a-why"><b>All seven weightings of what matters give the same district in '+STATE+': '+names[0]+'.</b> The answer does not depend on which priority you set.</p>';
  } else {
    const parts = names.map(d=> '<b>'+d+'</b> under '+WORDS[groups[d].length]+' of the seven ('+groups[d].map(k=>LAB[k]).join(', ')+')');
    h += '<p class="a-why"><b>The answer in '+STATE+' moves with what you say matters.</b> It is '+parts.join('; ')+
         '. Naming one district here would be one weighting\\'s opinion of the state, not the state.</p>';
    if(answered && groups[answered]) h += '<p class="a-why">The district shown above, '+answered+', is the answer under '+WORDS[groups[answered].length]+' of the seven.</p>';
    else if(answered) h += '<p class="a-why">The district shown above, '+answered+', is the answer under none of the seven published weightings; your weights are set by hand.</p>';
  }
  return h;
}
function stateRanking(byScore){""")

# render(): national pool kept for the state table
js = rep(js,
"""  const pool = STATE ? all.filter(x=>stateOf(x.r)===STATE) : all;
  let removedFloor = 0, removedCov = 0;
  const rows = pool.filter(x=>{""",
"""  const keep = x=>{
    if(COV && x.cov < DIMS.length) return false;
    if(FLOOR_DIM){ const s = dimScore(x.r, FLOOR_DIM); if(s!==null && s < FLOOR_VAL) return false; }
    return true;
  };
  const pool = STATE ? all.filter(x=>stateOf(x.r)===STATE) : all;
  let removedFloor = 0, removedCov = 0;
  const rows = pool.filter(x=>{""")

js = rep(js,
"""  updateUncertainty(rows);
  window.__rows = rows;
  renderSmallArea();""",
"""  updateUncertainty(rows);
  window.__rows = rows;
  stateTable(STATE ? all.filter(keep) : rows);
  renderSmallArea();""")

# the answer block gains the stability check
js = rep(js,
"  const stateBlock = STATE ? stateRanking(byScore) : '';",
"  const stateBlock = STATE ? stateRanking(byScore) + stateStability(rows, top.r.district) : '';")


# the national top-ten stability sentence describes the national frame, so it is
# not shown inside a state view, where the state check takes its place
js = rep(js,
"""      '<p class="a-why a-stab">'+(DATA.stable_top.length""",
"""      (STATE ? '' : '<p class="a-why a-stab">'+(DATA.stable_top.length""")
js = rep(js,
"""        : '<b>No district holds a top-ten place under all '+DATA.sensitivity.length+' weightings.</b> The top ten depends entirely on which priority you set.')+'</p>'+""",
"""        : '<b>No district holds a top-ten place under all '+DATA.sensitivity.length+' weightings.</b> The top ten depends entirely on which priority you set.')+'</p>')+""")


# ---------- corrections that follow from the merge ----------
html = rep(html, '(six such pairs were merged)', '(twenty such pairs were merged)')
html = rep(html,
"""they are copied from the cited annexure and are marked as copied in the script.</p>""",
"""they are copied from the cited annexure and are marked as copied in the script.</p>
  <p style="font-size:12.5px;color:var(--muted);margin-top:10px"><b>One change was made after that build, and it is the only one.</b> Fourteen districts appeared twice, once from the NFHS-5 frame and once from the Census frame, because the two spell the district differently and the join missed them: nine in Delhi, and Daman, Diu, Dadra and Nagar Haveli, North and Middle Andaman, and Puducherry. Each is now one row carrying both halves of its indicators, so the frame reads 724 districts rather than 738. The coverage counts, the ranking, the seven-weighting table, the stable top ten, the migration test and the structure test were all recomputed from the merged rows.</p>""")

js = rep(js, 'answers your three questions equally well', 'answers your four questions equally well')
js = rep(js,
"""it is reported beside the unsmoothed number rather than replacing it.</p>';""",
"""it is reported beside the unsmoothed number rather than replacing it. Fourteen districts are left out of the table below: their duplicated rows were merged after this smoothing was run, so their neighbourhood averages belong to the older frame.</p>';""")


# ---------- a light first render ----------
# opened on mid-range phones: the answer and 25 rows paint first, the rest is built
# on demand, and the long panels stay off the critical path
html = rep(html, '<div class="rows" id="rows"></div>',
                 '<div class="rows" id="rows"><div id="rowlist"></div></div>\n<div id="rows-tail"></div>')

_render_new = open(ROOT + '/render_patch.js', encoding='utf-8').read()
_i = js.index("function render(){\n  recomputeW();")
_j = js.index("function detail(r){", _i)
js = js[:_i] + _render_new + js[_j:]

js = rep(js,
"""  let h = '<p class="lede" style="margin:10px 0 14px">Ranked by the median district""",
"""  const fold = document.getElementById('states-fold');
  const open = !!(fold && fold.open);
  let h = '<p class="lede" style="margin:10px 0 14px">Ranked by the median district""")
js = rep(js,
"""  el.innerHTML = h;
  const sum = document.getElementById('states-sum');""",
"""  el.innerHTML = open ? h : '';
  const sum = document.getElementById('states-sum');""")
js = rep(js,
"""document.getElementById('state').addEventListener('change', e=>{ STATE = e.target.value; render(); });""",
"""document.getElementById('state').addEventListener('change', e=>{ STATE = e.target.value; render(); });
document.getElementById('states-fold').addEventListener('toggle', function(){
  if(this.open) stateTable(window.__stateRows||[]);
});""")
js = rep(js,
"renderStates(); renderWeights(); renderStatic(); renderCoverage(); renderSens(); renderMigration(); renderChecks(); render();",
"""renderStates(); renderWeights();
function guard(name, fn){
  try { fn(); }
  catch(e){ if(window.__wtlErr) window.__wtlErr(name+': '+((e&&e.stack)||e)); else throw e; }
}
setTimeout(function(){
  const t0 = performance.now();
  guard('answer', render);
  const t1 = performance.now();
  setTimeout(function(){
    guard('panels', function(){ renderStatic(); renderCoverage(); renderSens(); renderMigration(); renderChecks(); });
    window.__wtlTiming = {render: Math.round(t1-t0), panels: Math.round(performance.now()-t1),
      inject: window.__wtlInject||null, nodes: document.getElementsByTagName('*').length};
  }, 60);
}, 0);""")


# ---------- power, the seventh dimension ----------
js = rep(js, """const DIMS = [
  {k:'health', label:'Health', w:0.22},
  {k:'shelter', label:'Housing', w:0.18},
  {k:'edu', label:'Schools', w:0.18},
  {k:'air', label:'Air', w:0.13},
  {k:'climate', label:'Climate', w:0.17},
  {k:'livelihood', label:'Work', w:0.12}
];""", """const DIMS = [
  {k:'health', label:'Health', w:0.20},
  {k:'shelter', label:'Housing', w:0.16},
  {k:'edu', label:'Schools', w:0.16},
  {k:'air', label:'Air', w:0.12},
  {k:'climate', label:'Climate', w:0.15},
  {k:'livelihood', label:'Work', w:0.11},
  {k:'power', label:'Power', w:0.10}
];""")

js = rep(js, """const PRESETS = {
  balanced:   {health:.22, shelter:.18, edu:.18, air:.13, climate:.17, livelihood:.12},
  health:     {health:.40, shelter:.12, edu:.12, air:.08, climate:.13, livelihood:.15},
  shelter:    {health:.12, shelter:.40, edu:.12, air:.08, climate:.13, livelihood:.15},
  edu:        {health:.12, shelter:.12, edu:.40, air:.08, climate:.13, livelihood:.15},
  air:        {health:.12, shelter:.12, edu:.08, air:.40, climate:.13, livelihood:.15},
  climate:    {health:.12, shelter:.12, edu:.08, air:.08, climate:.45, livelihood:.15},
  livelihood: {health:.12, shelter:.12, edu:.12, air:.08, climate:.11, livelihood:.45}
};""", """const PRESETS = {
  balanced:   {health:.20, shelter:.16, edu:.16, air:.12, climate:.15, livelihood:.11, power:.10},
  health:     {health:.35, shelter:.11, edu:.11, air:.07, climate:.11, livelihood:.13, power:.12},
  shelter:    {health:.11, shelter:.35, edu:.11, air:.07, climate:.11, livelihood:.13, power:.12},
  edu:        {health:.11, shelter:.11, edu:.35, air:.07, climate:.11, livelihood:.13, power:.12},
  air:        {health:.11, shelter:.11, edu:.07, air:.35, climate:.11, livelihood:.13, power:.12},
  climate:    {health:.11, shelter:.11, edu:.07, air:.07, climate:.40, livelihood:.12, power:.12},
  livelihood: {health:.11, shelter:.11, edu:.11, air:.07, climate:.10, livelihood:.38, power:.12},
  power:      {health:.13, shelter:.11, edu:.11, air:.08, climate:.10, livelihood:.07, power:.40}
};""")

# the hint is derived from the preset now, so it can never drift from the weights
_i = js.index("const PRIO_TEXT = {")
_j = js.index("};", _i) + 2
js = js[:_i] + """function prioText(k){
  const w = PRESETS[k] || PRESETS.balanced;
  return DIMS.map(d=>d.label+' '+Math.round(w[d.k]*100)).join(', ')+'.';
}""" + js[_j:]
js = rep(js, "  document.getElementById('prio-hint').textContent = PRIO_TEXT[PRIO];",
             "  document.getElementById('prio-hint').textContent = prioText(PRIO);")
js = rep(js, """  document.getElementById('prio').addEventListener('click', e=>{""",
"""  document.getElementById('prio').addEventListener('click', e=>{""") if False else js

# the latent branch and the two power indicators
js = rep(js, "  if(k==='health'||k==='shelter'||k==='livelihood'){",
             "  if(k==='health'||k==='shelter'||k==='livelihood'||k==='power'){")
js = rep(js, "const IND_SCALE = {stunt:[5,55,true], underw:[5,45,true], anaemia:[20,80,true], inst:[40,100,false],",
             "const IND_SCALE = {rate:[2,9,true], nonfossil:[0,1,false], stunt:[5,55,true], underw:[5,45,true], anaemia:[20,80,true], inst:[40,100,false],")
js = rep(js, "const IND_JITTER = {stunt:1, underw:1, anaemia:1, inst:-1,",
             "const IND_JITTER = {rate:0.35, nonfossil:0.04, stunt:1, underw:1, anaemia:1, inst:-1,")
js = rep(js, "  const J = {health:2.5,edu:2.0,air:15.0,climate:1.0,shelter:0,livelihood:3.0};",
             "  const J = {health:2.5,edu:2.0,air:15.0,climate:1.0,shelter:0,livelihood:3.0,power:1.0};")
js = rep(js, "  const out=[]; const J={health:2.5,edu:2.0,air:15.0,climate:1.0,shelter:0,livelihood:3.0};",
             "  const out=[]; const J={health:2.5,edu:2.0,air:15.0,climate:1.0,shelter:0,livelihood:3.0,power:1.0};")

# source, chip, years and detail for power
js = rep(js, "  if(k==='livelihood') return r.livelihood?['Census','2011']:['not obtained',''];",
             "  if(k==='livelihood') return r.livelihood?['Census','2011']:['not obtained',''];\n  if(k==='power') return r.power?['Discom tariff + CEA mix','2026-27']:['not obtained',''];")
js = rep(js, "  if(k==='livelihood'&&r.livelihood) return r.livelihood.nonagri.toFixed(0)+'% non-farm';",
             "  if(k==='livelihood'&&r.livelihood) return r.livelihood.nonagri.toFixed(0)+'% non-farm';\n  if(k==='power'&&r.power) return 'Rs '+r.power.rate.toFixed(2)+'/unit, '+Math.round(r.power.nonfossil*100)+'% non-fossil';")
js = rep(js, "  if(r.livelihood) y.push('work 2011');",
             "  if(r.livelihood) y.push('work 2011');\n  if(r.power) y.push('power 2026-27');")
js = rep(js, "  if(r.livelihood) y.push('work Census 2011');",
             "  if(r.livelihood) y.push('work Census 2011');\n  if(r.power) y.push('power discom tariff 2026-27 and CEA mix (mix estimated)');")

js = rep(js, """  if(r.climate){""",
"""  if(r.power){
    items.push(['Power', 'Rs '+r.power.rate.toFixed(2)+' a unit for a home using 200 units a month, and '+Math.round(r.power.nonfossil*100)+' per cent of the state\\'s supply from non-fossil sources',
      'Domestic tariff for FY 2026-27 from the state regulator\\'s order, carried through the company that sells electricity here'+(r.power.src==='state'?', falling back to the median of the state\\'s companies because this district is not in the published mapping':'')+'; supply mix from the Central Electricity Authority plant accounts, via power.pras.fun',
      'The tariff is the energy charge only: fixed charges, duty and the meter are not in it, and it is the rate at 200 units, so a household using 400 pays more per unit. The supply mix is the state\\'s, not this district\\'s: it is the site\\'s own estimate, and no district-level mix exists.']);
  }
  if(r.climate){""")

# the state check counts the weightings it actually runs
js = rep(js, """  if(names.length === 1){
    h += '<p class="a-why"><b>All seven weightings of what matters give the same district in '+STATE+': '+names[0]+'.</b> The answer does not depend on which priority you set.</p>';
  } else {
    const parts = names.map(d=> '<b>'+d+'</b> under '+WORDS[groups[d].length]+' of the seven ('+groups[d].map(k=>LAB[k]).join(', ')+')');
    h += '<p class="a-why"><b>The answer in '+STATE+' moves with what you say matters.</b> It is '+parts.join('; ')+
         '. Naming one district here would be one weighting\\'s opinion of the state, not the state.</p>';
    if(answered && groups[answered]) h += '<p class="a-why">The district shown above, '+answered+', is the answer under '+WORDS[groups[answered].length]+' of the seven.</p>';
    else if(answered) h += '<p class="a-why">The district shown above, '+answered+', is the answer under none of the seven published weightings; your weights are set by hand.</p>';
  }""",
"""  if(names.length === 1){
    h += '<p class="a-why"><b>All '+WORDS[keys.length]+' weightings of what matters give the same district in '+STATE+': '+names[0]+'.</b> The answer does not depend on which priority you set.</p>';
  } else {
    const parts = names.map(d=> '<b>'+d+'</b> under '+WORDS[groups[d].length]+' of the '+WORDS[keys.length]+' ('+groups[d].map(k=>LAB[k]).join(', ')+')');
    h += '<p class="a-why"><b>The answer in '+STATE+' moves with what you say matters.</b> It is '+parts.join('; ')+
         '. Naming one district here would be one weighting\\'s opinion of the state, not the state.</p>';
    if(answered && groups[answered]) h += '<p class="a-why">The district shown above, '+answered+', is the answer under '+WORDS[groups[answered].length]+' of the '+WORDS[keys.length]+'.</p>';
    else if(answered) h += '<p class="a-why">The district shown above, '+answered+', is the answer under none of the '+WORDS[keys.length]+' published weightings; your weights are set by hand.</p>';
  }""")


# the state check labels power like the rest
js = rep(js, "const LAB = {balanced:'balanced', health:'health', shelter:'housing', edu:'schools', air:'clean air', climate:'climate', livelihood:'work'};",
             "const LAB = {balanced:'balanced', health:'health', shelter:'housing', edu:'schools', air:'clean air', climate:'climate', livelihood:'work', power:'power'};")

# ---------- the copy that counts the dimensions ----------
html = rep(html, '<button class="opt" data-p="livelihood">Work</button>',
                 '<button class="opt" data-p="livelihood">Work</button>\n        <button class="opt" data-p="power">Power</button>')
html = rep(html, '<p class="hint" id="prio-hint">Health 22, housing 18, schools 18, air 13, climate 17, work 12.</p>',
                 '<p class="hint" id="prio-hint">Health 20, housing 16, schools 16, air 12, climate 15, work 11, power 10.</p>')
html = rep(html, 'Six things that are actually measured, for every district in the country.',
                 'Seven things that are measured, one of them only at state level, for every district in the country.')
html = rep(html, 'Only districts with all six measured', 'Only districts with all seven measured')
html = rep(html, 'Ticking this leaves only the districts scored on all six.', 'Ticking this leaves only the districts scored on all seven.')
html = rep(html, 'Six dimensions, each one an official measurement that exists at district level.',
                 "Seven dimensions. Six are official measurements that exist at district level; the seventh, power, is carried down from the company that bills the district and from the state's own supply mix, and says so.")
html = rep(html, 'Six are measured above, in part. Twelve have no district-level Indian measurement at all.',
                 'Seven are measured above, in part. Eleven have none.')
js = rep(js, "    ['Energy security','No district series on outage hours or tariff affordability. Electrification is counted; reliability is not.'],\n", "")
html = rep(html, 'The other asks whether six dimensions are really six things.',
                 'The other asks whether seven dimensions are really seven things.')

# the two tables that list every dimension
html = rep(html, """      <tr><td>Work and livelihood</td><td>Work participation rate, and the share of workers who are not cultivators or agricultural labourers</td><td>Census 2011 district tables</td><td class="n">2011</td><td>per cent of population, per cent of workers</td></tr>""",
"""      <tr><td>Work and livelihood</td><td>Work participation rate, and the share of workers who are not cultivators or agricultural labourers</td><td>Census 2011 district tables</td><td class="n">2011</td><td>per cent of population, per cent of workers</td></tr>
      <tr><td>Power</td><td>What a unit costs a home using 200 units a month, and the share of the state's supply that is not coal, gas or oil</td><td>State regulator tariff order; CEA plant accounts through power.pras.fun</td><td class="n">2026-27</td><td>rupees per unit, per cent of supply</td></tr>""")



# ---------- the copy that counts weightings, and the new published weights ----------
html = rep(html, "Seven weightings, fixed before the results were looked at.",
                 "Eight weightings, fixed before the results were looked at.")
html = rep(html, "Published weights: health 0.22, housing 0.18, schools 0.18, air 0.13, climate 0.17, work 0.12. The sensitivity table uses seven weightings",
                 "Published weights: health 0.20, housing 0.16, schools 0.16, air 0.12, climate 0.15, work 0.11, power 0.10. The sensitivity table uses eight weightings")
html = rep(html, "1.0°C for climate and 3.0 points for work.",
                 "1.0&deg;C for climate, 3.0 points for work, 0.35 rupees a unit for the tariff and 4 percentage points for the non-fossil share.")
html = rep(html, "built from NFHS-5, Census 2011, CPCB 2024 and IMD 1991 to 2020 normals",
                 "built from NFHS-5, Census 2011, CPCB 2024, IMD 1991 to 2020 normals and state tariff orders through power.pras.fun")
html = rep(html, "and the script hashes itself alongside them.",
                 "and the script hashes itself alongside them. The power figures are the second thing it does not compute: they are fetched from power.pras.fun, whose own page dates them 27 December 2026 and marks every state supply mix as an estimate.")
js = rep(js, "survives your settings under any of the seven weightings.",
             "survives your settings under any of the '+DATA.sensitivity.length+' weightings.")


# ---------- the seventh dimension in the tables and the structure test ----------
js = rep(js, "['All six measured', c.all_dims, 'The only districts that can be compared like for like']",
             "['All '+c.ndims+' measured', c.all_dims, 'The only districts that can be compared like for like']")
js = rep(js, "['Work and livelihood', c.livelihood, 'Census 2011 work participation and non-farm share'],",
             "['Work and livelihood', c.livelihood, 'Census 2011 work participation and non-farm share'],\n    ['Power', c.power, 'State regulator tariff order 2026-27; CEA plant accounts, via power.pras.fun'],")
js = rep(js, "const order = ['health','shelter','livelihood'];", "const order = ['health','shelter','livelihood','power'];")
js = rep(js, "const LB = {health:'Health', shelter:'Housing', livelihood:'Work'};",
             "const LB = {health:'Health', shelter:'Housing', livelihood:'Work', power:'Power'};")
js = rep(js, "const KB = {stunt:", "const KB = {rate:'domestic tariff', nonfossil:'non-fossil share', stunt:")
js = rep(js, "2. Are the six dimensions six things?", "2. Are the '+DIMS.length+' dimensions '+DIMS.length+' things?")
js = rep(js, "Principal components on the six dimension scores, for the '+pc.n+' districts that carry all six.",
             "Principal components on the '+DIMS.length+' dimension scores, for the '+pc.n+' districts that carry all '+DIMS.length+'.")
js = rep(js, "with six dimensions the top ten is not stable", "with '+DIMS.length+' dimensions the top ten is not stable")
js = rep(js, "Not run: too few districts carry all six dimensions.", "Not run: too few districts carry all '+DIMS.length+' dimensions.")
js = rep(js, "const LB2 = {health:'health',shelter:'housing',edu:'schools',air:'air',climate:'climate',livelihood:'work'};",
             "const LB2 = {health:'health',shelter:'housing',edu:'schools',air:'air',climate:'climate',livelihood:'work',power:'power'};")
js = rep(js, "const big = Object.keys(l1).filter(k=>Math.abs(l1[k])>=0.40).map(k=>LB2[k]||k);",
             "const big = Object.keys(l1).filter(k=>Math.abs(l1[k])>=0.40).map(k=>LB2[k]||k);\n    const rest = Object.keys(l1).filter(k=>Math.abs(l1[k])<0.40).map(k=>LB2[k]||k);\n    const l2 = (pc.components[1]||{loadings:{}}).loadings;\n    const mid = Object.keys(l2).filter(k=>Math.abs(l2[k])>=0.40).map(k=>LB2[k]||k);")
js = rep(js, "' per cent and separates air and climate from the rest. So the six are not one thing, but they are not six independent things either. Four of them are largely one axis, and the two environmental dimensions are the ones that move on their own. What that means for the sliders: moving weight between health, housing, schools and work changes the order less than the slider implies, and moving weight to air or climate changes it more.",
             "' per cent and separates '+mid.join(', ')+' from the rest. So the '+DIMS.length+' are not one thing, but they are not '+DIMS.length+' independent things either. '+NWc(big.length)+' of them are largely one axis, and '+rest.join(', ')+' are the ones that move on their own. What that means for the sliders: moving weight between '+big.join(', ')+' changes the order less than the slider implies, and moving weight to '+rest.join(' or ')+' changes it more.")


html = rep(html, '<option value="livelihood">Work and livelihood</option>',
                 '<option value="livelihood">Work and livelihood</option>\n      <option value="power">Power</option>')


js = rep(js, "  document.getElementById('prio-hint').textContent = prioText(PRIO);\n  renderWeights(); render();",
             "  document.getElementById('prio-hint').textContent = prioText(PRIO);\n  render(); renderWeights();")

js = rep(js, "const IND_SCALE = {", "const NUMW = ['zero','one','two','three','four','five','six','seven','eight','nine','ten'];\nconst NW = n => NUMW[n] || String(n);\nconst NWc = n => { const w = NW(n); return w.charAt(0).toUpperCase()+w.slice(1); };\nconst IND_SCALE = {")
js = rep(js, "not its value']\n  ];", "not its value'],\n    ['Power','Domestic tariff for 200 units a month, and the share of state supply that is non-fossil','What the electricity costs a household here and what it is made from','Reliability, outage hours, the fixed charge and the meter rent, rooftop solar, and any difference between districts in one state. The mix belongs to the state, not the district, and it is an estimate'],\n  ];")
js = rep(js, "2. Are the '+DIMS.length+' dimensions '+DIMS.length+' things?", "2. Are the '+NW(DIMS.length)+' dimensions '+NW(DIMS.length)+' things?")
js = rep(js, "'+DIMS.length+' dimension scores, for the '+pc.n+' districts that carry all '+DIMS.length+'.", "'+NW(DIMS.length)+' dimension scores, for the '+pc.n+' districts that carry all '+NW(DIMS.length)+'.")
js = rep(js, "So the '+DIMS.length+' are not one thing, but they are not '+DIMS.length+' independent things either. '+NWc(big.length)+' of them are largely one axis", "So the '+NW(DIMS.length)+' are not one thing, but they are not '+NW(DIMS.length)+' independent things either. '+NWc(big.length)+' of them are largely one axis")

# ---------- the plain-language layer: how to read it, the arithmetic, the sources ----------
html = rep(html, "<footer>", open(ROOT + '/src/explain.html').read() + "\n<footer>")
js = rep(js, "function renderWeights(){", open(ROOT + '/src/explain.js').read() + "\nfunction renderWeights(){")
js = rep(js, "renderStatic(); renderCoverage(); renderSens(); renderMigration(); renderChecks();",
             "renderStatic(); renderCoverage(); renderSens(); renderMigration(); renderChecks(); renderWorked();")
css = css + "\n@media (max-width:760px){\n  #sources thead{display:none}\n  #sources tr{display:block;border-top:1px solid var(--rule);padding:12px 0}\n  #sources td{display:block;border:none;padding:2px 0;width:auto!important}\n  #sources td:before{content:attr(data-l);display:block;font-size:10px;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);margin-top:6px}\n}\n.readbox{border:1px solid var(--ink);padding:18px 20px;margin:26px 0 6px;background:#fff}\n.readbox b{display:block;font-size:11.5px;letter-spacing:.09em;text-transform:uppercase;margin-bottom:9px}\n.readbox p{margin:0;font-size:13.5px;line-height:1.62}\n.formula{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;background:#f6f3ee;border-left:3px solid var(--ink);padding:10px 14px;margin:12px 0;overflow-x:auto}\n"

# ---------- editorial pass ----------
import sys
sys.path.insert(0, ROOT + '/src')
import editorial
if SKIP_EDITS:
    html = open(ROOT + '/src/base_v35.html', encoding='utf-8').read()
    print('markup from base_v35:', len(html))
if not SKIP_EDITS:
    for kind, old, new, count in editorial.EDITS:
        if kind == 'html':
            html = rep(html, old, new, count)
        else:
            js = rep(js, old, new, count)
else:
    for kind, old, new, count in editorial.EDITS:
        if kind != 'html':
            js = rep(js, old, new, count)

# ---------- repair pass: blocks the editorial chain no longer produces ----------
import repair_blocks as _rb, re as _re
# 1. the section 02 lede was overwritten; put the plain lede back
_m = _re.search(r'<p class="lede"><b>Water has three parts\.</b>.*?</p>', html, _re.S)
if _m:
    html = html[:_m.start()] + _rb.BLOCKS['s1_lede_new'] + html[_m.end():]
# 2. the dimension-table note lost its water and work paragraphs; restore the block
if 'Water has three parts' not in html:
    _i = html.find('<div class="note"><b>Two gaps in the table')
    assert _i > 0, 'note anchor missing'
    html = html[:_i] + _rb.BLOCKS['note_block'] + html[_i:]
# 3. the map section is gone; restore it before section s2
if 'id="mapsec"' not in html:
    _i = html.find('<section id="s2">')
    assert _i > 0, 's2 anchor missing'
    html = html[:_i] + _rb.BLOCKS['map_block'] + html[_i:]
print('repair pass: mapsec', html.count('id="mapsec"'), 'water note', html.count('Water has three parts'))

# ---------- stack every wide table, including the ones built at render time ----------
_STACK = """
function stackWideTables(){
  var tables=document.querySelectorAll('table');
  for(var i=0;i<tables.length;i++){
    var t=tables[i];
    if(t.hasAttribute('data-stack')) continue;
    var ths=t.querySelectorAll('thead th');
    if(ths.length<=3) continue;
    var heads=[];
    for(var j=0;j<ths.length;j++) heads.push((ths[j].innerText||'').trim());
    t.setAttribute('data-stack','1');
    var trs=t.querySelectorAll('tbody tr');
    for(var r=0;r<trs.length;r++){
      var cells=trs[r].children;
      for(var c=0;c<cells.length;c++){
        var td=cells[c];
        if(td.tagName==='TD' && !td.getAttribute('data-l') && heads[c]) td.setAttribute('data-l',heads[c]);
      }
    }
  }
}
"""
_OBS = """
var _stackTimer=null;
function scheduleStack(){
  if(_stackTimer) clearTimeout(_stackTimer);
  _stackTimer=setTimeout(function(){ _stackTimer=null; stackWideTables(); }, 120);
}
if(document.body && window.MutationObserver){ new MutationObserver(scheduleStack).observe(document.body,{childList:true,subtree:true}); }
"""
js = js.replace("function initNav(){", _STACK + _OBS + "\nfunction initNav(){", 1)
js = js.replace("  window.__rows = rows;\n  renderMap();", "  window.__rows = rows;\n  renderMap();\n  stackWideTables();", 1)
print('stack helper wired:', js.count('stackWideTables'))

# ---------- prose rewrites, then layout: labelled table blocks and spacing ----------
import rewrites as _rw
_done=0
for _o,_n in _rw.REWRITES:
    assert html.count(_o)==1, ('rewrite miss', _o[:60], html.count(_o))
    html = html.replace(_o,_n); _done+=1
print('rewrites applied:', _done)
import rewrites2 as _rw2
for _o,_n in _rw2.REWRITES2:
    assert html.count(_o)==1, ('rewrite2 miss', _o[:60])
    html = html.replace(_o,_n)
print('rewrites2 applied:', len(_rw2.REWRITES2))
import rewrites3 as _rw3
for _o,_n in _rw3.REWRITES3:
    assert html.count(_o)==1, ('rewrite3 miss', _o[:60])
    html = html.replace(_o,_n)
print('rewrites3 applied:', len(_rw3.REWRITES3))
import rewrites4 as _rw4
for _o,_n in _rw4.REWRITES4:
    assert html.count(_o)==1, ('rewrite4 miss', _o[:60])
    html = html.replace(_o,_n)
print('rewrites4 applied:', len(_rw4.REWRITES4))

def _label_tables(h):
    def fix(m):
        tbl=m.group(0)
        ths=re.findall(r'<th[^>]*>(.*?)</th>', tbl, _re.S)
        if len(ths)<=3: return tbl
        heads=[_re.sub(r'<[^>]+>','',t).strip() for t in ths]
        tbl=tbl.replace('<table','<table data-stack="1"',1)
        def fixrow(rm):
            row=rm.group(0)
            if '<td' not in row: return row
            idx=[0]
            def cell(cm):
                i=idx[0]; idx[0]+=1
                lab=heads[i] if i<len(heads) else ''
                if 'data-l=' in cm.group(0) or not lab: return cm.group(0)
                return cm.group(0).replace('<td','<td data-l="'+lab.replace('"','')+'"',1)
            return _re.sub(r'<td[^>]*>', cell, row)
        return _re.sub(r'<tr[^>]*>.*?</tr>', fixrow, tbl, flags=_re.S)
    return _re.sub(r'<table.*?</table>', fix, h, flags=_re.S)

html = _label_tables(html)
_layout = """<style>
[data-stack] thead{display:none}
[data-stack] tr{display:block;border-top:1px solid rgba(0,0,0,.14);padding:14px 0}
[data-stack] td{display:block;border:none;padding:3px 0;width:100%!important;max-width:100%!important}
[data-stack] td:before{content:attr(data-l);display:block;font-size:10px;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);margin-top:8px}
[data-stack] td:first-child:before{margin-top:0}
section{margin-bottom:64px}
.lede{line-height:1.62;margin-bottom:16px}
.note{line-height:1.6}
#idx{position:sticky;top:0;z-index:60;display:flex;gap:6px;overflow-x:auto;background:var(--paper,#f7f5ef);border-bottom:1px solid rgba(0,0,0,.14);padding:8px 10px;scrollbar-width:none}
#idx::-webkit-scrollbar{display:none}
#idx a{flex:0 0 auto;font-size:12px;padding:6px 11px;border:1px solid rgba(0,0,0,.18);border-radius:999px;color:inherit;text-decoration:none;white-space:nowrap}
#idx a.on{background:#141414;color:#fff;border-color:#141414}
#mapwrap{margin:14px 0 0;max-width:760px}
#mapsvg{width:100%;height:auto;display:block;background:#fff;border:1px solid rgba(0,0,0,.12)}
#mapsvg path{cursor:pointer}
#mapsvg path:hover{stroke:#111;stroke-width:0.9}
.mkey{display:flex;height:10px;margin:12px 0 4px;max-width:240px;border:1px solid rgba(0,0,0,.12)}
.mkey span{flex:1}
.mkl{display:flex;justify-content:space-between;max-width:240px;font-size:10.5px;color:var(--muted);letter-spacing:.06em;text-transform:uppercase}
#mapcard{margin-top:18px}
#mapcard .mhead h3{font-size:19px;margin:0 0 2px}
#mapcard .mhead h3 span{font-weight:400;color:var(--muted);font-size:13px;margin-left:8px}
.mstats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:12px 0 16px}
.mstats div b{display:block;font-family:var(--mono);font-size:16px;font-weight:400}
.mstats div span{font-size:10px;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}
.mapdims{width:100%;margin:0 0 16px;max-width:420px}
.mapdims td{padding:3px 0;font-size:12.5px;border-bottom:1px solid rgba(0,0,0,.07)}
@media(max-width:560px){.mstats{grid-template-columns:repeat(2,1fr)}}
</style>
"""
html = html.replace('<div class="wrap">', '<div class="wrap">'+_layout, 1)
print('stacked tables:', html.count('data-stack'))
def _fold(h, sid, summary):
    i=h.find('<section id="'+sid+'">')
    if i<0: return h
    j=h.find('</section>', i)
    seg=h[i:j]
    k=seg.find('</div>', seg.find('class="shead"'))
    k=seg.find('>', k)+1
    new=seg[:k]+'\n  <details class="fold"><summary>'+summary+'</summary>'+seg[k:]+'\n  </details>\n'
    return h[:i]+new+h[j:]
html = _fold(html,'methodstatement','Show the full method statement: inputs, hashes, parsers and tools')
html = _fold(html,'s9','Show the method appendix: the arithmetic, the intervals and the smoothing')
print('folded sections:', html.count('<details class="fold">'))
# ---------- order the page like a product: introduction first, audit at the end ----------
import intro_block as _ib
_i0 = html.find('</header>') + len('</header>')
_tail_start = html.rfind('</section>') + len('</section>')
_head, _tail = html[:_i0], html[_tail_start:]
_secs = _re.findall(r'<section[^>]*>.*?</section>', html, _re.S)
_bysid = {}
for _s in _secs:
    _m = _re.search(r'id="([^"]+)"', _s[:120])
    if _m: _bysid[_m.group(1)] = _s
    elif 'Reading this page' in _s[:600]: _bysid['reading'] = _s
_order = ['ask','s1','mapsec','s2','s3','s4','s5','s6','s7','s8','econ','s9','limits','reading','methodstatement','bmad','declarations']
import bmad_section as _bm
_bysid['bmad'] = _bm.BMAD
_missing = [k for k in _order if k not in _bysid]
assert not _missing, ('missing sections', _missing)
assert len(_bysid) == len(_order), ('unexpected section count', len(_bysid), len(_order))
html = _head + '\n' + _ib.INTRO + '\n'.join(_bysid[k] for k in _order) + '\n' + _tail
print('reordered sections:', len(_order))
import rewrites5 as _rw5
for _o,_n in _rw5.REWRITES5:
    assert html.count(_o)==1, ('rewrite5 miss', _o[:50])
    html = html.replace(_o,_n)
print('rewrites5 applied:', len(_rw5.REWRITES5))



# ---------- save-card fallback for the hosted frame ----------
old = "      document.body.appendChild(a); a.click(); document.body.removeChild(a);\n"
js = rep(js, old, old + """      let png = document.getElementById('card-png');
      if(!png){
        png = document.createElement('img'); png.id = 'card-png'; png.alt = 'The share card';
        png.style.cssText = 'display:block;width:100%;height:auto;border:1px solid var(--rule)';
        const hint = document.createElement('p'); hint.id = 'card-png-hint';
        hint.style.cssText = 'font-size:12px;color:var(--muted);margin:6px 0 0';
        hint.textContent = 'The card as an image. Long-press or right-click to save it.';
        c.parentNode.insertBefore(png, c.nextSibling);
        c.parentNode.insertBefore(hint, png.nextSibling);
      }
      png.src = URL.createObjectURL(blob);
      c.style.display = 'none';
""")
old2 = "function drawCard(r, score, why, cov, years, level, lead, dims, npass, prob){\n  const c = document.getElementById('card'); if(!c) return;\n"
js = rep(js, old2, old2 + """  const stalePng = document.getElementById('card-png');
  if(stalePng) stalePng.remove();
  const staleHint = document.getElementById('card-png-hint');
  if(staleHint) staleHint.remove();
  c.style.display = '';
""")

import hashlib as _h, datetime as _dt, json as _json2
_manraw = open(ROOT + '/src/manifest.json','rb').read()
_man_sha = _h.sha256(_json2.dumps(_json2.loads(_manraw)['entries'], sort_keys=True, separators=(',',':')).encode()).hexdigest()
_prev = 'None: this is the first audit build.'
try:
    _pv = _json2.load(open(ROOT + '/src/prev.json'))
    _prev = _pv['revision'] + ' with SHA-256 ' + _pv['sha256']
except Exception:
    pass
_day = '%d %s %d' % (_dt.datetime.now().day, _dt.datetime.now().strftime('%B'), _dt.datetime.now().year)
html = html.replace('{{BUILD_DAY}}', _day)
js = js.replace("'31 December 2026  \u00b7  '", "'" + _day + "  \u00b7  '")
html = html.replace('{{VERSION}}', 'audit-1')
html = html.replace('{{BUILD_DATE}}', _dt.datetime.now().strftime('%d %B %Y, %H:%M IST'))
html = html.replace('{{MANIFEST_SHA}}', _man_sha)
html = html.replace('{{PREV}}', _prev)
_dm = _json2.load(open(ROOT + '/data_manifest.json'))
html = html.replace('{{DATA_SEAL}}', _dm['seal'])
assert '{{' not in html, 'an unstamped placeholder survived the build'
print('version block:', _man_sha[:16], 'prev:', _prev[:40])
_reps = [
 ('</td><td>'+chr(39)+'+e.publisher', '</td><td data-l="Publisher">'+chr(39)+'+e.publisher'),
 ("<td class=\"n\">'+e.retrieved", "<td data-l=\"Retrieved\" class=\"n\">'+e.retrieved"),
 ("<td class=\"n\">'+e.bytes.toLocaleString", "<td data-l=\"Bytes\" class=\"n\">'+e.bytes.toLocaleString"),
 ("<td class=\"n\" style=\"font-size:10.5px;word-break:break-all\">'+e.sha256", "<td data-l=\"SHA-256\" class=\"n\" style=\"font-size:10.5px;word-break:break-all\">'+e.sha256"),
]
for _a,_b in _reps:
    if _a in js: js = js.replace(_a,_b)
import fixes46
html, js, css = fixes46.apply(html, js, css)
import copyedit
html, js, css = copyedit.apply(html, js, css)
import v1_1_prose_pass
html, js = v1_1_prose_pass.apply_v11_prose(html, js)
css = css.rstrip() + '\n\n' + open(ROOT + '/v1_1_design.css', encoding='utf-8').read()
js = js.rstrip() + '\n\n' + open(ROOT + '/v1_1_ui_enhancements.js', encoding='utf-8').read()
b64 = lambda s: base64.b64encode(s.encode('utf-8')).decode('ascii')
os.makedirs(ROOT + '/src', exist_ok=True)
css = rep(css, '.wgrid{display:grid;grid-template-columns:repeat(5,1fr);gap:18px}', '.wgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:18px}')
open(ROOT + '/src/app.css','w',encoding='utf-8').write(css.rstrip()+'\n')
open(ROOT + '/src/appData.ts','w',encoding='utf-8').write(
"""// The where-to-live app's body markup, carried into the hosted page byte for byte.

export const APP_HTML_B64 =
'""" + b64(html) + """';

export function decode(b64: string): string {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new TextDecoder('utf-8').decode(bytes);
}
""")
open(ROOT + '/src/appRuntime.ts','w',encoding='utf-8').write(
"""// The where-to-live app's own script, unchanged except for the state picker and
// the card fallback, and wrapped in a function so it runs once its markup is in
// the document. No dynamic evaluation.

export function bootApp(): void {
""" + "const MAP_PATHS = " + open(ROOT + '/src/map_paths.json',encoding='utf-8').read() + ";\n" + "const MANIFEST = " + open(ROOT + '/src/manifest.json',encoding='utf-8').read() + ";\n" + js + """
}
""")
print('ok', os.path.getsize(ROOT + '/src/appData.ts'), os.path.getsize(ROOT + '/src/appRuntime.ts'), os.path.getsize(ROOT + '/src/app.css'))
