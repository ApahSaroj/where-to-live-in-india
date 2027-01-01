"""Generation 46 fixes: runtime guards, the uncertainty anchor, chip layout,
the water chip, the map card heading and the selected-polygon outline.

Applied to the assembled html/js/css at the end of make_source.py, so every
replacement is exact-match and fails the build if the text moves.
"""

JS = []
HTML = []
CSS = []

# ---------- 1. no raw error banner with a CDN lease URL ----------
# ---------- 47. outline map of the selected district inside the answer card ----------
JS.append((
"""function renderResult(rows, removedFloor, removedCov){""",
"""function cardMap(r){
  if(typeof MAP_PATHS==='undefined' || !MAP_PATHS.paths) return '';
  const paths=MAP_PATHS.paths;
  const key=String(r.mapkey!=null?r.mapkey:(r.lgd!=null?r.lgd:''));
  const d=paths[key];
  if(!d) return '';
  const nums=String(d).match(/-?\d+(?:\.\d+)?/g)||[];
  if(nums.length<6) return '';
  let x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity;
  for(let i=0;i+1<nums.length;i+=2){
    const px=parseFloat(nums[i]), py=parseFloat(nums[i+1]);
    if(px<x0) x0=px; if(px>x1) x1=px;
    if(py<y0) y0=py; if(py>y1) y1=py;
  }
  if(!(x1>x0) || !(y1>y0)) return '';
  const pad=Math.max(x1-x0, y1-y0)*0.08 + 2;
  const vb=(x0-pad).toFixed(1)+' '+(y0-pad).toFixed(1)+' '+((x1-x0)+2*pad).toFixed(1)+' '+((y1-y0)+2*pad).toFixed(1);
  let ctx='';
  DATA.districts.forEach(function(x){
    if(stateOf(x)!==r.state) return;
    const k=String(x.mapkey!=null?x.mapkey:(x.lgd!=null?x.lgd:''));
    if(k===key || !paths[k]) return;
    ctx+='<path d="'+paths[k]+'" fill="none" stroke="#cfc7b4" stroke-width="1" vector-effect="non-scaling-stroke"/>';
  });
  return '<div class="a-map"><svg viewBox="'+vb+'" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Outline of '+r.district+' inside '+r.state+'" style="width:210px;height:150px;display:block;margin:8px 0 2px">'
    + ctx
    + '<path d="'+d+'" fill="#6d2f27" stroke="#16150f" stroke-width="1" vector-effect="non-scaling-stroke"/>'
    + '</svg></div>';
}
function renderResult(rows, removedFloor, removedCov){"""))

JS.append((
"""'<div class="a-state">'+top.r.state+'</div>'+""",
"""'<div class="a-state">'+top.r.state+'</div>'+cardMap(top.r)+"""))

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
""".chips{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:8px 12px}
.chip{flex:none;min-width:0;padding:0}"""))
CSS.append((
""".chip .v{font-family:var(--mono);font-size:11.5px;display:block;margin-top:1px;white-space:nowrap}""",
""".chip .v{font-family:var(--mono);font-size:11.5px;display:block;margin-top:1px;white-space:normal;overflow-wrap:break-word}"""))

CSS.append((
""".chip{min-width:64px;flex:1 1 30%}""",
""".chip{min-width:0;flex:none}"""))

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

# ---------- 5c. the legend accounts for all 709 rows ----------
JS.append((
"""  const nScored=Object.keys(scored).length;""",
"""  const nScored=Object.keys(scored).length;
  const parentUnscored=DATA.districts.filter(r=>r.parent_of).filter(r=>{const k=_mk(r); return !(k&&scored[k]!==undefined);}).length;"""))

JS.append((
"""   +'<p class="lede">'+nScored+' districts shaded under the current settings. '+pale.length+' have no score here and stay pale. '
   +noPoly.length+' have no polygon in the boundary file and are not drawn. '+noCov.length+' polygons carry no public survey coverage and are left unfilled.</p>';""",
"""   +'<p class="lede">'+nScored+' districts shaded under the current settings. '+pale.length+' have no score here and stay pale. '
   +parentUnscored+' '+(parentUnscored===1?'is':'are')+' drawn as '+(parentUnscored===1?'its':'their')+' parent outline rather than '+(parentUnscored===1?'its':'their')+' own polygon. '
   +noPoly.length+' have no polygon in the boundary file and are not drawn. '+noCov.length+' polygons carry no public survey coverage and are left unfilled. '
   +'Together that accounts for all '+DATA.districts.length+' rows in the frame.</p>';"""))

# ---------- 12a. visible dagger note under the ranked list ----------
JS.append((
"""  if(tail) tail.innerHTML =""",
"""  if(tail) tail.innerHTML = '<p class="lede" style="margin:10px 0 0;font-size:12.5px">&#8225; School score covers the district as drawn today; districts created after this frame are not folded in. The same note is on the schooling chip in each row, and it is printed here because a touch screen cannot open a title tooltip.</p>' +"""))

# ---------- 12b. nav pills open the fold they point into ----------
JS.append((
"""    const el=document.getElementById(a.getAttribute('data-t')); if(!el) return;
    e.preventDefault();""",
"""    const el=document.getElementById(a.getAttribute('data-t')); if(!el) return;
    let _d=el; while(_d){ if(_d.tagName==='DETAILS') _d.open=true; _d=_d.parentElement; }
    e.preventDefault();"""))

# ---------- 12c. section numbers run in order ----------
JS.append((
"""renderManifest(); initNav();""",
"""renderManifest(); initNav();
(function(){ let n=0; document.querySelectorAll('.snum').forEach(function(el){ n+=1; el.textContent=(n<10?'0':'')+n; }); })();"""))

# ---------- 9d. report rows ----------
JS.append((
"""the 61 report rows for districts created after this frame are not folded in""",
"""the 53 report rows for districts created after this frame are not folded in"""))

# ---------- 6. the appendix stops contradicting the build ----------
HTML.append((
"""It reads seven data files and one template, and it hashes itself alongside them.""",
"""It reads thirteen data files and one template, and it hashes every one of them alongside itself."""))

HTML.append((
"""Each district is drawn 120 times""",
"""Each district is drawn 200 times"""))

HTML.append((
"""The generator is seeded from the district name. The same district therefore gets the same interval on every load.""",
"""The generator is seeded from the district's register code, not its name. The same district therefore gets the same interval on every load, and a correction to its spelling cannot move it."""))

HTML.append((
"""Regenerate with <span class="hash">python3 build.py</span>, which reads the eight files above and rewrites this page.""",
"""Regenerate with <span class="hash">python3 reproduce.py</span>, which verifies the thirteen inputs above and rewrites the scored data, then <span class="hash">python3 make_source.py</span> to rebuild this page."""))

# ---------- 11. the eight agglomerations against the frame ----------
HTML.append((
"""Delhi's figure there is for the whole National Capital Territory. The rest use""",
"""Delhi's figure there is for the whole National Capital Territory. Those eight agglomerations are 4 district rows in this 709-district frame; 76 rows carry the 2021 CSE compilation, 80 rows in all. The rest use"""))

# ---------- 12d. mobile keeps every column ----------
CSS.append((
"""  #s1 table th:nth-child(5),#s1 table td:nth-child(5){display:none}""",
"""  #s1 table th:nth-child(5),#s1 table td:nth-child(5){display:table-cell}"""))
CSS.append((
"""  #validity table th:nth-child(4),#validity table td:nth-child(4){display:none}""",
"""  #validity table th:nth-child(4),#validity table td:nth-child(4){display:table-cell}"""))

JS.append((
"""and it carries all seven dimensions, so nothing is left out of the arithmetic below.""",
"""and it carries all eight dimensions, so nothing is left out of the arithmetic below."""))


# ---------- 47: one Band row, true water sources, section numbering, appendix evidence ----------
HTML.append((
"""<tr><td>Band</td><td>The group of districts whose intervals overlap the leader's; the answer at the top is the best-covered district in that band, not simply the highest score.</td></tr>""",
""""""))

HTML.append((
"""<td data-l="Evidence">Thiruvananthapuram, 77.5, interval shown</td>""",
"""<td data-l="Evidence">Ernakulam, 76.9, interval 74.7 to 78.7</td>"""))

HTML.append((
"""<td data-l="Evidence">706 shaded, three named</td>""",
"""<td data-l="Evidence">709 shaded, no district left without a polygon</td>"""))

HTML.append((
"""<td data-l="Evidence">11 rows, 11 hashes</td>""",
"""<td data-l="Evidence">13 rows, 13 hashes</td>"""))

JS.append((
"""  if(r.water) y.push('water CGWB extraction stage 2025 and Census tap 2011');""",
"""  if(r.water) y.push('water CGWB extraction stage 2025, CGWB NWDP assays and JJM rural tap 2024');"""))

JS.append((
"""Those limits are set out in sections 05 to 07.""",
"""Those limits are set out in sections 09 to 14."""))

# ---------- 47: the chips get their own row so nothing paints over the coverage line ----------
CSS.append((
""".row{display:grid;grid-template-columns:34px minmax(170px,1fr) 124px 1.3fr;gap:16px;""",
""".row{display:grid;grid-template-columns:34px minmax(170px,1fr) 124px 1.3fr;gap:16px;"""))
CSS.append((
""".chip .v{font-family:var(--mono);font-size:11.5px;display:block;margin-top:1px;white-space:normal;overflow-wrap:break-word}""",
""".chip .v{font-family:var(--mono);font-size:11.5px;display:block;margin-top:1px;white-space:normal;overflow-wrap:break-word}
@media(min-width:861px){.row .scorecell{grid-column:3/-1}.row .chips{grid-column:2/-1;margin-top:8px}}"""))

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
