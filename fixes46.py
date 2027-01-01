"""Generation 46 fixes: runtime guards, the uncertainty anchor, chip layout,
the water chip, the map card heading and the selected-polygon outline.

Applied to the assembled html/js/css at the end of make_source.py, so every
replacement is exact-match and fails the build if the text moves.
"""

JS = []
HTML = []
CSS = []

# ---------- 1. no raw error banner with a CDN lease URL ----------
JS.append((
"""  catch(e){ if(window.__wtlErr) window.__wtlErr(name+': '+((e&&e.stack)||e)); else throw e; }""",
"""  catch(e){ if(window.__wtlErr) window.__wtlErr(name); else throw e; }"""))

# ---------- 2. empty pool: no crash, no stale band text; true anchor ----------
JS.append((
"""function updateUncertainty(rows){
  const iv = rows.map(x=>({x, lo:x.lo, hi:x.hi}));
  const top = iv[0];
  const first = rows.filter(x=>x.band===1);
  document.getElementById('uncertainty-lede').innerHTML =
    'The first band holds <b>'+first.length+' of '+rows.length+
    '</b> districts. Its anchor is <b>'+top.x.r.district+'</b>, the district with the highest lower bound, at '+
    top.lo.toFixed(1)+'. Every district in the band reaches that lower bound with its own upper bound, so the data does not put any of them above another. '+
    'The remaining '+(rows.length-first.length)+' districts fall into later bands, each separated from the one before.';""",
"""function updateUncertainty(rows){
  const lede=document.getElementById('uncertainty-lede');
  const bandBox=document.getElementById('band-table');
  if(!rows.length){
    if(lede) lede.innerHTML='No district survives these settings, so there is no band to describe. Loosen the floor, the coverage filter or the state and the bands return.';
    if(bandBox) bandBox.innerHTML='';
    return;
  }
  const iv = rows.map(x=>({x, lo:x.lo, hi:x.hi}));
  const first = rows.filter(x=>x.band===1);
  const band1 = iv.filter(o=>o.x.band===1);
  const top = (band1.length?band1:iv).slice().sort((a,b)=>(b.lo-a.lo)||(b.x.score-a.x.score))[0];
  if(lede) lede.innerHTML =
    'The first band holds <b>'+first.length+' of '+rows.length+
    '</b> districts. Its anchor is <b>'+top.x.r.district+'</b>, the district with the highest lower bound, at '+
    top.lo.toFixed(1)+'. Every district in the band reaches that lower bound with its own upper bound, so the data does not put any of them above another. '+
    'The remaining '+(rows.length-first.length)+' districts fall into later bands, each separated from the one before.';"""))

# ---------- 4a. the water chip shows the measured figure ----------
JS.append((
"""  if(k==='power') return r.power?['Discom tariff + CEA mix','2026-27']:['not obtained',''];
  return ['',''];""",
"""  if(k==='power') return r.power?['Discom tariff + CEA mix','2026-27']:['not obtained',''];
  if(k==='water') return r.water?['CGWB extraction stage','2025']:['not obtained',''];
  return ['',''];"""))

JS.append((
"""  if(k==='power'&&r.power) return 'Rs '+r.power.rate.toFixed(2)+'/unit, '+Math.round(r.power.nonfossil*100)+'% non-fossil';
  return 'n/a';""",
"""  if(k==='power'&&r.power) return 'Rs '+r.power.rate.toFixed(2)+'/unit, '+Math.round(r.power.nonfossil*100)+'% non-fossil';
  if(k==='water'&&r.water){
    if(r.water.stage!==null&&r.water.stage!==undefined) return 'stage '+r.water.stage.toFixed(1)+'%';
    if(r.water.tap!==null&&r.water.tap!==undefined) return r.water.tap.toFixed(0)+'% tap';
  }
  return 'n/a';"""))

# ---------- 5a. map card heading separator ----------
JS.append((
"""  box.innerHTML='<div class="mhead"><h3>'+r.district+'<span>'+r.state+'</span></h3>'""",
"""  box.innerHTML='<div class="mhead"><h3>'+r.district+'<span> &middot; '+r.state+'</span></h3>'"""))

# ---------- 5b. selected polygon outline ----------
JS.append((
"""function mapOpen(code){""",
"""function markSelected(code){
  const svg=document.getElementById('mapsvg'); if(!svg) return;
  window.__selKey=String(code);
  svg.querySelectorAll('path.sel').forEach(p=>p.classList.remove('sel'));
  const p=svg.querySelector('path[data-c="'+String(code).replace(/"/g,'')+'"]');
  if(p) p.classList.add('sel');
}
function mapOpen(code){"""))

JS.append((
"""    h+='<path d="'+paths[code]+'" fill="'+mapFill(sc0)+'" stroke="#ffffff" stroke-width="0.35" data-c="'+code+'" data-k="'+(sc0===undefined?'nocoverage':'district')+'">'""",
"""    h+='<path d="'+paths[code]+'" fill="'+mapFill(sc0)+'" stroke="#ffffff" stroke-width="0.35" data-c="'+code+'" data-k="'+(sc0===undefined?'nocoverage':'district')+'"'+(window.__selKey===String(code)?' class="sel"':'')+'>'"""))

JS.append((
"""    if(p&&p.getAttribute('data-c')) mapOpen(p.getAttribute('data-c'));""",
"""    if(p&&p.getAttribute('data-c')){ markSelected(p.getAttribute('data-c')); mapOpen(p.getAttribute('data-c')); }"""))

# ---------- 3. chip layout: content width, wrap, never squeeze ----------
CSS.append((
""".chips{display:flex;gap:0;flex-wrap:wrap}
.chip{flex:1 1 0;min-width:62px;padding:0 8px 0 0}""",
""".chips{display:flex;gap:0 10px;flex-wrap:wrap}
.chip{flex:0 1 auto;min-width:max-content;padding:0}"""))

CSS.append((
""".chip{min-width:64px;flex:1 1 30%}""",
""".chip{min-width:max-content;flex:0 1 auto}"""))

HTML.append((
"""#mapsvg path:hover{stroke:#111;stroke-width:0.9}""",
"""#mapsvg path:hover{stroke:#111;stroke-width:0.9}
#mapsvg path.sel{stroke:#111;stroke-width:1.2;paint-order:stroke fill}"""))


# ---------- 9/10/7/8: prose that contradicted the data or the code ----------
HTML.extend([
 ('<h2>Every district, ranked</h2>', '<h2>Every district, by band</h2>'),
 ('<span>No composite headline score. No imputed cells.</span>',
  '<span>No ordinal district ranking. No imputed cells.</span>'),
 ('706 of the 709 rows carry a school score. Mumbai and Shahdara have no district row in the 2025-26 report, and the Jaintia Hills row in this frame has no register code and no report row, so those three carry no school score',
  '707 of the 709 rows carry a school score. Shahdara and the Jaintia Hills row have no district row in the 2025-26 report, so those two carry no school score'),
 ('<tr><td>Rank</td><td>Its place among the districts in the frame when they are sorted by score, 1 being the highest.</td></tr>',
  '<tr><td>Band</td><td>The group of districts whose 90 per cent intervals overlap, printed as B1, B2 and so on. No ordinal place is printed anywhere on the page.</td></tr>'),
 ('The seven dimension scores are combined with your weights, divided by the weights of the dimensions the district has:</p>\n  <p class="formula">score = &Sigma; (weight<sub>d</sub> &times; score<sub>d</sub>) &divide; &Sigma; weight<sub>d</sub></p>',
  'The eight dimension scores are combined with your weights. A district is never renormalised around a missing dimension: the midpoint of that dimension\'s 5th to 95th percentile band across the measured districts stands in for it, so the weight is kept and the score stays on the same 0 to 100 scale:</p> <p class="formula">score = &Sigma; (weight<sub>d</sub> &times; score<sub>d</sub>)</p>'),
 ('The weighted average of the dimensions a district has, divided by the weights it has, so a missing dimension is left out rather than counted as zero.',
  'The weighted sum of the eight dimension scores at your weights. Where a district has no figure for a weighted dimension, the midpoint of that dimension\'s 5th to 95th percentile band stands in for it, so the weight is kept and the score stays comparable.'),
 ('Weights renormalise over the dimensions a district has. ',
  'A missing dimension is carried at the midpoint of its 5th to 95th percentile band, never dropped and never counted as zero. '),
 ('whether seven dimensions are really seven things',
  'whether eight dimensions are really eight things'),
 ("Safety is the share of a district's own samples above the BIS limit for nitrate, fluoride, arsenic, iron or uranium. Those samples are the Board's analyses on the National Water Data Portal: 174,635 station samples across 580 districts.",
  "Safety is the share of a district's own samples above the BIS limit for iron, arsenic or uranium, the three contaminants this extract assays. Those samples are the Board's analyses on the National Water Data Portal: 174,635 station samples across 584 districts."),
 ('BIS 10500 for the water contaminants, including the nitrate, fluoride, arsenic, iron and uranium limits the safety part counts against',
  'BIS 10500 for the water contaminants, including the iron, arsenic and uranium limits the safety part counts against'),
 ('the share exceeding the BIS 10500 limit for nitrate, fluoride, arsenic, iron or uranium becomes the safety part',
  'the share exceeding the BIS 10500 limit for iron, arsenic or uranium becomes the safety part'),
 ('CPCB: 2024 for eight urban agglomerations, 2021 elsewhere (CSE analysis of CPCB realtime data)',
  'CPCB: 2024 for eight urban agglomerations, 2021 elsewhere (CSE analysis of CPCB realtime data). The eight agglomerations map to 4 district rows in this 709-district frame; 76 rows carry the 2021 CSE compilation, 80 rows in all'),
])

JS.extend([
 ("  if(r.edu) y.push('schools NFHS-5 2019-21 (proxy)');",
  "  if(r.edu) y.push('schools MoE PGI-D 2025-26');"),
 ("  if(r.power) y.push('power discom tariff 2026-27 and CEA mix (mix estimated)');",
  "  if(r.power) y.push('power discom tariff 2026-27 and CEA mix (mix estimated)');\n  if(r.water) y.push('water CGWB extraction stage 2025 and Census tap 2011');"),
 ("groups[d].map(k=>LAB[k]).join(', ')", "groups[d].map(k=>LAB[k]).filter(Boolean).join(', ')"),
 ("    ['Education (proxy)', c.edu, 'NFHS-5 women with 10 or more years of schooling'],",
  "    ['Schooling (MoE PGI-D)', c.edu, 'Ministry of Education PGI-D 2025-26, Annexure-1'],"),
 ("<th>Rank here</th>", "<th>Band, score and interval</th>", 2),
 ("m.disagree.forEach(d=>{ h += '<tr><td>'+d.district+' <span style=\"color:var(--muted)\">'+d.state+'</span></td><td class=\"n\">'+d.rank+'</td>",
  "m.disagree.forEach(d=>{ const xr=(window.__rows||[]).filter(x=>x.r.district===d.district&&x.r.state===d.state)[0]; h += '<tr><td>'+d.district+' <span style=\"color:var(--muted)\">'+d.state+'</span></td><td class=\"n\">'+(xr?('B'+xr.band+' · '+xr.score.toFixed(1)+' · '+xr.lo.toFixed(1)+' to '+xr.hi.toFixed(1)):String(d.rank))+'</td>"),
 ("m.near.forEach(n=>{ h += '<tr><td>'+n.district+' <span style=\"color:var(--muted)\">'+n.state+'</span></td><td class=\"n\">'+n.rank+'</td>",
  "m.near.forEach(n=>{ const xr=(window.__rows||[]).filter(x=>x.r.district===n.district&&x.r.state===n.state)[0]; h += '<tr><td>'+n.district+' <span style=\"color:var(--muted)\">'+n.state+'</span></td><td class=\"n\">'+(xr?('B'+xr.band+' · '+xr.score.toFixed(1)+' · '+xr.lo.toFixed(1)+' to '+xr.hi.toFixed(1)):String(n.rank))+'</td>"),
])

def apply(html, js, css):
    for ent in JS:
        old, new = ent[0], ent[1]; want = ent[2] if len(ent) > 2 else 1
        assert js.count(old) == want, ('fix46 js miss', old[:70], js.count(old))
        js = js.replace(old, new)
    for ent in HTML:
        old, new = ent[0], ent[1]; want = ent[2] if len(ent) > 2 else 1
        assert html.count(old) == want, ('fix46 html miss', old[:70], html.count(old))
        html = html.replace(old, new)
    for ent in CSS:
        old, new = ent[0], ent[1]; want = ent[2] if len(ent) > 2 else 1
        assert css.count(old) == want, ('fix46 css miss', old[:70], css.count(old))
        css = css.replace(old, new)
    print('fixes46 applied: js %d, html %d, css %d' % (len(JS), len(HTML), len(CSS)))
    return html, js, css
