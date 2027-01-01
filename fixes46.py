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


def apply(html, js, css):
    for old, new in JS:
        assert js.count(old) == 1, ('fix46 js miss', old[:70], js.count(old))
        js = js.replace(old, new)
    for old, new in HTML:
        assert html.count(old) == 1, ('fix46 html miss', old[:70], html.count(old))
        html = html.replace(old, new)
    for old, new in CSS:
        assert css.count(old) == 1, ('fix46 css miss', old[:70], css.count(old))
        css = css.replace(old, new)
    print('fixes46 applied: js %d, html %d, css %d' % (len(JS), len(HTML), len(CSS)))
    return html, js, css
