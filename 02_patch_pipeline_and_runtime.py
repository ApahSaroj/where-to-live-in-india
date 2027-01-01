#!/usr/bin/env python3
"""Batch 2: Apply all audited P0, P1, and P2 fixes across rebuild_data.py,
reproduce.py, make_source.py, src/editorial.py, fixes46.py, src/explain.js,
src/base_v35.html, package.json, and tests/test_pmo_audit_gates.js.

Fail-closed: every replacement asserts exact match counts so nothing is silently
skipped. Run from repository root AFTER 01_fix_water_and_climate.py:
    python3 02_patch_pipeline_and_runtime.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)


def replace_exact(path, old, new, count=1, label=""):
    text = open(path, encoding="utf-8").read()
    if new in text and old not in text:
        print(f"[SKIP already applied] {path}: {label or old[:50]}")
        return
    n = text.count(old)
    if n != count:
        if os.environ.get("FORENSIC_TOLERANT") == "1":
            print(f"[UNMATCHED - MANUAL] {path}: {label} (expected {count}, found {n})")
            return
        raise SystemExit(f"PATCH FAILED in {path} ({label}): expected {count} match(es), found {n} for:\n{old[:140]!r}")
    text = text.replace(old, new)
    open(path, "w", encoding="utf-8").write(text)
    print(f"[PATCHED] {path}: {label or old[:50]}")


# ------------------------------------------------------------------------------
# 1. rebuild_data.py
#    - Load 20 J&K NFHS-5 districts from src/nfhs_districts.json
#    - Apply src/climate_by_lgd.json strictly by LGD code (fixes 5 homonyms)
#    - Fix water object creation (preserve tap-only, never emit empty dict, merge water)
#    - Separate undivided parent rows (Warangal, Jaintia Hills) into DATA['parents']
#    - Recompute latent PCA weights (health, shelter, livelihood, power) on clean frame
#    - Key rankmap() and migration join by (state, district) instead of district alone
#    - Raise rankable coverage floor to cov >= 6 (separating 4-5 dim split districts)
# ------------------------------------------------------------------------------
def patch_rebuild_data():
    p = "rebuild_data.py"

    # 1a. After NFHS_FIX block, load any missing NFHS-5 districts (e.g. 20 J&K districts) from src/nfhs_districts.json
    replace_exact(
        p,
        """    if report:
        print('nfhs fix applied:', fixed)""",
        """    if report:
        print('nfhs fix applied:', fixed)

    # ---- load missing NFHS-5 districts (including all 20 J&K districts) from src/nfhs_districts.json
    nfhs_path = os.path.join(ROOT, 'src', 'nfhs_districts.json')
    if os.path.exists(nfhs_path):
        nfhs_raw = json.load(open(nfhs_path, encoding='utf-8'))
        nfhs_items = nfhs_raw.get('districts', nfhs_raw) if isinstance(nfhs_raw, dict) else nfhs_raw
        nfhs_by_key = {}
        if isinstance(nfhs_items, dict):
            for kk, vv in nfhs_items.items():
                if isinstance(vv, dict) and vv.get('state') and vv.get('district'):
                    nfhs_by_key[(canon_state(vv['state']), norm(vv['district']))] = vv
                elif '|' in str(kk) and isinstance(vv, dict):
                    s0, d0 = str(kk).split('|', 1)
                    nfhs_by_key[(canon_state(s0), norm(d0))] = vv
        elif isinstance(nfhs_items, list):
            for vv in nfhs_items:
                if isinstance(vv, dict) and vv.get('state') and vv.get('district'):
                    nfhs_by_key[(canon_state(vv['state']), norm(vv['district']))] = vv
        jk_loaded = 0
        for r in merged:
            if r.get('health') is not None:
                continue
            cand = nfhs_by_key.get((canon_state(r['state']), norm(r['district'])))
            if not cand:
                continue
            # Extract the 4 indicators if all present
            vals = {}
            for k_out, aliases in (
                ('stunt', ('stunt', 'stunting', '73')),
                ('underw', ('underw', 'underweight', '76')),
                ('anaemia', ('anaemia', 'anemia', '84')),
                ('inst', ('inst', 'inst_births', 'institutional_births', '42')),
            ):
                for ak in aliases:
                    if cand.get(ak) is not None:
                        vals[k_out] = float(cand[ak])
                        break
            if len(vals) == 4:
                r['health'] = vals
                jk_loaded += 1
        if report:
            print('nfhs missing rows populated from src/nfhs_districts.json:', jk_loaded)""",
        1,
        "load 20 J&K NFHS-5 districts from src/nfhs_districts.json",
    )

    # 1b. Fix water object construction: preserve tap-only, never emit empty dict
    replace_exact(
        p,
        """        if st is None and q is None:
            r['water'] = None
        else:
            # safety needs 30 samples that were actually assayed for at least one
            # of iron, arsenic or uranium; a sample with no assay is not evidence
            r['water'] = {'stage': (round(float(st), 2) if st is not None else None),
                          'safety': (round(100*(1-q['share']), 1) if (q and q['assayed'] >= 30 and q['share'] is not None) else None),
                          'n': (q['assayed'] if q else None),
                          'assayed': (q['set'] if q else []),
                          'tap': (TAP.get(str(_c)) if _c is not None else None),
                          'src': 'cgwb'}; wsrc += 1""",
        """        safety_val = (
            round(100 * (1 - q['share']), 1)
            if (q and q['assayed'] >= 30 and q['share'] is not None)
            else None
        )
        tap_val = TAP.get(str(_c)) if _c is not None else None
        if st is None and safety_val is None and tap_val is None:
            r['water'] = None
        else:
            # Only populate r['water'] when at least one of pressure, safety (>=30 assays),
            # or JJM rural tap functionality is actually measured (zero empty water dicts).
            r['water'] = {
                'stage': (round(float(st), 2) if st is not None else None),
                'safety': safety_val,
                'n': (q['assayed'] if q else None),
                'assayed': (q['set'] if q else []),
                'tap': tap_val,
                'src': 'cgwb' if (st is not None or safety_val is not None) else 'jjm',
            }
            wsrc += 1""",
        1,
        "fix empty water dicts and preserve tap-only rows",
    )

    # 1c. Include 'water' in both dedup merge loops
    replace_exact(
        p,
        "for f in ['health','edu','shelter','livelihood','air','climate','mig','pop','change']:",
        "for f in ['health','edu','shelter','livelihood','air','climate','water','mig','pop','change']:",
        2,
        "include water in dedup merge loops",
    )

    # 1d. Move undivided parent rows (Warangal, Jaintia Hills) out of active scored districts into DATA['parents'],
    #     and apply src/climate_by_lgd.json strictly by LGD code!
    replace_exact(
        p,
        """    for r in merged:
        r['state'] = canon_state(r['state'])""",
        """    for r in merged:
        r['state'] = canon_state(r['state'])

    # ---- separate undivided parent rows (Warangal, Jaintia Hills) from active districts
    # They remain available in DATA['parents'] for dashed map reference overlays, but are
    # never scored, banded, or allowed to collide with successor LGD codes (e.g. LGD 522).
    parent_rows = [r for r in merged if r.get('parent_of')]
    for pr in parent_rows:
        pr['lgd'] = None
        pr['score'] = None
        pr['rank'] = None
    merged = [r for r in merged if not r.get('parent_of')]

    # ---- climate: apply LGD-centroid matched IMD normals (fixes all 5 cross-state homonym collisions)
    clim_path = os.path.join(ROOT, 'src', 'climate_by_lgd.json')
    if os.path.exists(clim_path):
        clim_map = json.load(open(clim_path, encoding='utf-8')).get('districts', {})
        for r in merged:
            c_rec = clim_map.get(str(r.get('lgd')))
            if c_rec:
                r['climate'] = dict(c_rec)""",
        1,
        "separate undivided parents and apply LGD-keyed climate normals",
    )

    # 1e. Recompute latent PCA weights for health, shelter, livelihood, AND power on clean merged frame
    replace_exact(
        p,
        """    # the two indicators inside power, weighted by their loading on its first factor
    import numpy as np
    pv = [[r['power']['rate'], r['power']['nonfossil']] for r in merged if r.get('power')]
    if len(pv) > 2:
        A = np.array(pv, dtype=float)
        Z = (A - A.mean(0)) / A.std(0, ddof=0)
        C = np.corrcoef(Z, rowvar=False)
        ev, evec = np.linalg.eigh(C)
        o = np.argsort(ev)[::-1]; ev = ev[o]; evec = evec[:, o]
        v0 = np.abs(evec[:, 0]); w0 = v0 / v0.sum()
        DATA['latent']['power'] = {'weights': {'rate': round(float(w0[0]), 3), 'nonfossil': round(float(w0[1]), 3)},
                                   'pc1_share': round(float(ev[0] / ev.sum() * 100), 1), 'n': int(A.shape[0])}""",
        """    # Recompute PCA factor loadings for all multi-indicator dimensions on the clean merged frame
    import numpy as np
    for dim_k, keys in (
        ('health', ['stunt', 'underw', 'anaemia', 'inst']),
        ('shelter', ['latrine', 'tap', 'water_in', 'elec']),
        ('livelihood', ['wpr', 'nonagri']),
        ('power', ['rate', 'nonfossil']),
    ):
        rows_v = []
        for r in merged:
            g = r.get(dim_k)
            if not g or any(g.get(ik) is None for ik in keys):
                continue
            rows_v.append([scale(g[ik], *IND_SCALE[ik]) for ik in keys])
        if len(rows_v) > 2:
            A = np.array(rows_v, dtype=float)
            Z = (A - A.mean(0)) / A.std(0, ddof=0)
            C = np.corrcoef(Z, rowvar=False)
            ev, evec = np.linalg.eigh(C)
            o = np.argsort(ev)[::-1]; ev = ev[o]; evec = evec[:, o]
            v0 = np.abs(evec[:, 0]); w0 = v0 / v0.sum()
            DATA['latent'][dim_k] = {
                'weights': {ik: round(float(w0[idx]), 3) for idx, ik in enumerate(keys)},
                'pc1_share': round(float(ev[0] / ev.sum() * 100), 1),
                'n': int(A.shape[0]),
            }
    dim_score, composite, set_bounds = make_scorers(DATA['latent'], merged)
    _BOUNDS = set_bounds(merged)""",
        1,
        "recompute all latent PCA weights on clean merged frame",
    )

    # 1f. Raise coverage floor for national ranking/banding from cov >= 3 to cov >= 6
    replace_exact(
        p,
        """    rankable=[r for r in merged if r['cov']>=3]
    rankable.sort(key=lambda r:-r['score'])
    for i,r in enumerate(rankable): r['rank']=i+1
    for r in merged:
        if r['cov']<3: r['rank']=None""",
        """    MIN_COV = 6
    rankable=[r for r in merged if r['cov']>=MIN_COV]
    rankable.sort(key=lambda r:-r['score'])
    for i,r in enumerate(rankable): r['rank']=i+1
    for r in merged:
        if r['cov']<MIN_COV: r['rank']=None""",
        1,
        "raise national rankable threshold to cov >= 6",
    )

    replace_exact(
        p,
        "c['rankable']=sum(1 for r in merged if r['cov']>=3)",
        "c['rankable']=sum(1 for r in merged if r['cov']>=6)\n    c['partial_under6']=sum(1 for r in merged if r['cov']<6)",
        1,
        "update rankable count to cov >= 6",
    )

    # 1g. Fix homonym overwrite bug in rankmap(), stable10, and migration falsification test
    replace_exact(
        p,
        """    def rankmap(w):
        out=[(composite(r,w)[0], r['district']) for r in merged if composite(r,w)[1]>=3]
        out.sort(key=lambda t:-t[0])
        return {n:i+1 for i,(s,n) in enumerate(out)}, [n for s,n in out[:5]], out
    bmap, btop, border = rankmap(BASE)
    sens=[]; tops=[]
    for key,label in SENS:
        m,t5,order = rankmap(PRESETS[key])
        common=set(bmap)&set(m)
        tau=kendall_tau_b({k:bmap[k] for k in common}, {k:m[k] for k in common})
        ms=max(abs(bmap[k]-m[k]) for k in common)
        sens.append({'label':label,'tau':round(tau,3),'max_shift':ms,'top':t5})
        tops.append(set(t5))
    stable=[n for n in btop if all(n in t for t in tops)]
    # the page defines it over the top TEN, not the top five
    def top10(w):
        out=[(composite(r,w)[0], r['district']) for r in merged if composite(r,w)[1]>=3]
        out.sort(key=lambda t:-t[0]); return {n for s,n in out[:10]}
    t10=[top10(PRESETS[k]) for k,_ in SENS]
    stable10=[r['district'] for s,r in sorted([(composite(r,BASE)[0], r) for r in merged if composite(r,BASE)[1]>=3], key=lambda t:-t[0])[:10] if all(r['district'] in s for s in t10)]

    # ---- migration
    mig={}
    joined=[(r['mig']['rate'], bmap[r['district']], r) for r in merged if r.get('mig') and r['district'] in bmap]""",
        """    def dkey(r):
        return (r['state'], r['district'])
    def rankmap(w):
        out=[(composite(r,w)[0], dkey(r), r['district']) for r in merged if composite(r,w)[1]>=6]
        out.sort(key=lambda t:-t[0])
        return {k:i+1 for i,(s,k,n) in enumerate(out)}, [n for s,k,n in out[:5]], out
    bmap, btop, border = rankmap(BASE)
    sens=[]; tops=[]
    for key,label in SENS:
        m,t5,order = rankmap(PRESETS[key])
        common=set(bmap)&set(m)
        tau=kendall_tau_b({k:bmap[k] for k in common}, {k:m[k] for k in common})
        ms=max(abs(bmap[k]-m[k]) for k in common)
        sens.append({'label':label,'tau':round(tau,3),'max_shift':ms,'top':t5})
        tops.append(set(t5))
    stable=[n for n in btop if all(n in t for t in tops)]
    # the page defines it over the top TEN, not the top five
    def top10(w):
        out=[(composite(r,w)[0], dkey(r)) for r in merged if composite(r,w)[1]>=6]
        out.sort(key=lambda t:-t[0]); return {k for s,k in out[:10]}
    t10=[top10(PRESETS[k]) for k,_ in SENS]
    stable10=[r['district'] for s,r in sorted([(composite(r,BASE)[0], r) for r in merged if composite(r,BASE)[1]>=6], key=lambda t:-t[0])[:10] if all(dkey(r) in s for s in t10)]

    # ---- migration (keyed by (state, district) so homonyms never collide)
    mig={}
    joined=[(r['mig']['rate'], bmap[dkey(r)], r) for r in merged if r.get('mig') and dkey(r) in bmap]""",
        1,
        "fix homonym overwrite in sensitivity and migration + enforce cov >= 6",
    )

    # 1h. Export parent_rows into out['parents']
    replace_exact(
        p,
        "    out['districts']=merged",
        "    out['districts']=merged\n    out['parents']=parent_rows",
        1,
        "store undivided parent outlines in out['parents']",
    )


# ------------------------------------------------------------------------------
# 2. reproduce.py
#    - Seal src/power.json and src/climate_by_lgd.json (stop skipping power.json)
#    - Auto-regenerate data/districts_709.csv (with separated Census/JJM tap columns
#      and accurately named ind_water_within_bis_pct) on every reproduce run
# ------------------------------------------------------------------------------
def patch_reproduce():
    p = "reproduce.py"

    replace_exact(
        p,
        """    if e['file'] == 'src/power.json':
        # Verified above like every other entry, but kept out of the sealed input
        # list: data_manifest.json already sealed without it, and adding it would
        # move the seal this release published.
        continue""",
        """    # Every verified input (including src/power.json and src/climate_by_lgd.json) is sealed.""",
        1,
        "seal src/power.json in data_manifest.json",
    )

    replace_exact(
        p,
        """payload = json.dumps(out, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
os.makedirs('data', exist_ok=True)
open('data/data_709.json', 'wb').write(payload)
payload_sha = sha256_bytes(payload)""",
        """payload = json.dumps(out, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
os.makedirs('data', exist_ok=True)
open('data/data_709.json', 'wb').write(payload)
payload_sha = sha256_bytes(payload)

# ---- 3b. regenerate flat CSV mirror deterministically so it can never drift from data_709.json
import csv as _csv
csv_cols = [
    'lgd', 'state', 'district', 'score_default', 'score_smoothed', 'rank_default',
    'dimensions_measured', 'population_2011', 'school_footprint',
    'dim_health', 'dim_shelter', 'dim_edu', 'dim_air', 'dim_climate',
    'dim_livelihood', 'dim_power', 'dim_water',
    'ind_stunt', 'ind_underw', 'ind_anaemia', 'ind_inst',
    'ind_latrine', 'ind_tap_census2011', 'ind_water_in', 'ind_elec',
    'ind_wpr', 'ind_nonagri', 'ind_rate', 'ind_nonfossil',
    'ind_stage', 'ind_water_within_bis_pct', 'ind_tap_jjm2024', 'water_source',
]
def _v(x):
    return '' if x is None else x
with open('data/districts_709.csv', 'w', encoding='utf-8', newline='') as _fh:
    _w = _csv.writer(_fh)
    _w.writerow(csv_cols)
    for r in sorted(out['districts'], key=lambda x: (x['state'], x['district'])):
        h = r.get('health') or {}
        sh = r.get('shelter') or {}
        lv = r.get('livelihood') or {}
        pw = r.get('power') or {}
        wt = r.get('water') or {}
        dm = r.get('dims') or {}
        _w.writerow([
            _v(r.get('lgd')), r['state'], r['district'], _v(r.get('score')), _v(r.get('smooth')), _v(r.get('rank')),
            _v(r.get('cov')), _v(r.get('pop')), _v(r.get('school_footprint')),
            _v(dm.get('health')), _v(dm.get('shelter')), _v(dm.get('edu')), _v(dm.get('air')),
            _v(dm.get('climate')), _v(dm.get('livelihood')), _v(dm.get('power')), _v(dm.get('water')),
            _v(h.get('stunt')), _v(h.get('underw')), _v(h.get('anaemia')), _v(h.get('inst')),
            _v(sh.get('latrine')), _v(sh.get('tap')), _v(sh.get('water_in')), _v(sh.get('elec')),
            _v(lv.get('wpr')), _v(lv.get('nonagri')), _v(pw.get('rate')), _v(pw.get('nonfossil')),
            _v(wt.get('stage')), _v(wt.get('safety')), _v(wt.get('tap')), _v(wt.get('src')),
        ])""",
        1,
        "regenerate data/districts_709.csv deterministically inside reproduce.py",
    )


# ------------------------------------------------------------------------------
# 3. make_source.py: fail closed if a manifest file is missing
# ------------------------------------------------------------------------------
def patch_make_source():
    p = "make_source.py"
    replace_exact(
        p,
        """for _e in _man['entries']:
    _p=_e.get('path','')
    if _p and os.path.exists(_p) and _e['file'].startswith('FHTC'): continue
    if _p and os.path.exists(_p):
        if _sha(_p)!=_e['sha256']: _bad.append(_e['file'])""",
        """for _e in _man['entries']:
    _p=_paths.resolve(_e)
    if _e['file'].startswith('FHTC'):
        if not os.path.isdir(_p): _bad.append(_e['file']+' (missing dir)')
        continue
    if not os.path.exists(_p):
        _bad.append(_e['file']+' (missing)')
    elif _sha(_p)!=_e['sha256']:
        _bad.append(_e['file']+' (hash mismatch)')""",
        1,
        "fail closed on missing manifest inputs in make_source.py",
    )

    # Also raise rankable floor in render_patch.js from cov<3 to cov<6
    rp = "render_patch.js"
    replace_exact(
        rp,
        """  const thin = rows.filter(x=>x.cov<3);
  const ranked = rows.filter(x=>x.cov>=3);""",
        """  const thin = rows.filter(x=>x.cov<6);
  const ranked = rows.filter(x=>x.cov>=6);""",
        1,
        "enforce cov >= 6 for national bands in render_patch.js",
    )
    replace_exact(
        rp,
        """    (thin.length ? '<p class="lede" style="margin:14px 0 0">Not ranked, fewer than three of the '+DATA.counts.ndims+' dimensions measured: <b>' +
      thin.map(x=>x.r.district+' ('+x.cov+')').join(', ') + '</b>. A district with one or two dimensions cannot be placed against one with four.</p>' : '');""",
        """    (thin.length ? '<p class="lede" style="margin:14px 0 0">Not banded nationally (partial coverage, fewer than 6 of '+DATA.counts.ndims+' dimensions measured, mostly post-2011 split districts missing Census 2011 housing and work): <b>' +
      thin.map(x=>x.r.district+', '+x.r.state+' ('+x.cov+'/8, '+x.score.toFixed(1)+')').join('; ') + '</b>.</p>' : '');""",
        1,
        "label <6 dim partial-coverage districts transparently",
    )


# ------------------------------------------------------------------------------
# 4. src/editorial.py & fixes46.py:
#    - Fix anti-correlated water jitter (use independent gauss() draws)
#    - Fix water chip basis() and chipValue() (cover safety-only and tap-only!)
#    - Fix yearsOf() empty water check
#    - Fix worked-example homonym lookup
#    - Fix updateUncertainty() exact pairwise separation (no false 'Yes, below')
#    - Remove ordinal Rank column from stateTable()
# ------------------------------------------------------------------------------
def patch_frontend_logic():
    # 4a. Independent jitter for water components in src/editorial.py
    ed = "src/editorial.py"
    replace_exact(
        ed,
        r""" if(k==='water'){ const w=r.water; if(!w) return null; const parts=[];\n   if(w.stage!==null&&w.stage!==undefined) parts.push([scale(w.stage+j,0,150,true),0.5]);\n   if(w.safety!==null&&w.safety!==undefined) parts.push([Math.max(0,Math.min(100,w.safety+j*0.6)),0.3]);\n   if(w.tap!==null&&w.tap!==undefined) parts.push([Math.max(0,Math.min(100,w.tap+j*0.6)),0.2]);\n   if(!parts.length) return null;\n   return parts.reduce((a,p)=>a+p[0]*p[1],0)/parts.reduce((a,p)=>a+p[1],0); }""",
        r""" if(k==='water'){ const w=r.water; if(!w) return null; const parts=[];\n   const js = j ? (gauss()*5.0) : 0;\n   const jq = j ? (gauss()*3.0) : 0;\n   const jt = j ? (gauss()*3.0) : 0;\n   if(w.stage!==null&&w.stage!==undefined) parts.push([scale(w.stage+js,0,150,true),0.5]);\n   if(w.safety!==null&&w.safety!==undefined) parts.push([Math.max(0,Math.min(100,w.safety+jq)),0.3]);\n   if(w.tap!==null&&w.tap!==undefined) parts.push([Math.max(0,Math.min(100,w.tap+jt)),0.2]);\n   if(!parts.length) return null;\n   return parts.reduce((a,p)=>a+p[0]*p[1],0)/parts.reduce((a,p)=>a+p[1],0); }""",
        1,
        "independent Gaussian draws for water subcomponents",
    )

    # 4b. Fix BIS Iron limit wording in src/editorial.py water detail text (0.3 -> 1.0 mg/L, Amendment 1)
    replace_exact(
        ed,
        "compared against the BIS IS 10500:2012 ceilings: iron 0.3, arsenic 0.01 and uranium 0.03 mg/L, the last from Amendment 3 of February 2021",
        "compared against the BIS IS 10500:2012 ceilings: iron 1.0 mg/L (Amendment 1, June 2015), arsenic 0.01 mg/L (no relaxation) and uranium 0.03 mg/L (Amendment 3, February 2021)",
        1,
        "update BIS Iron limit text in editorial.py",
    )

    # 4c. Fix worked example homonym lookup in src/editorial.py
    replace_exact(
        ed,
        "  const ans = answerUnder(DATA.districts.map(function(r){ return {r:r}; }), w);\\n  if(!ans){ el.innerHTML=''; return; }\\n  const r = DATA.districts.filter(function(d){ return d.district===ans.district; })[0];",
        "  const ans = answerUnder(DATA.districts.map(function(r){ return {r:r}; }), w);\\n  if(!ans){ el.innerHTML=''; return; }\\n  const r = DATA.districts.filter(function(d){ return canonicalKey(d)===ans.key; })[0] || DATA.districts.filter(function(d){ return d.district===ans.district; })[0];",
        1,
        "homonym-safe worked example lookup",
    )
    replace_exact(
        ed,
        "return {district: anchor.x.r.district, lo: anchor.lo,",
        "return {district: anchor.x.r.district, key: canonicalKey(anchor.x.r), lo: anchor.lo,",
        1,
        "include canonical key in answerUnder return",
    )

    # 4d. Fix updateUncertainty exact pairwise overlap check (never hardcode 'Yes, below')
    replace_exact(
        ed,
        "const prev = iv.filter(p=>p.x.band===o.x.band-1)[0];\\n    const sep = !prev ? \\'First band\\' : ((o.lo > prev.hi) ? \\'Yes, above\\' : \\'Yes, below\\');",
        "const prevAnchor = iv.filter(p=>p.x.band===o.x.band-1 && p.x.anchor)[0] || iv.filter(p=>p.x.band===o.x.band-1)[0];\\n    const prevMinLo = prevAnchor ? Math.min.apply(null, iv.filter(p=>p.x.band===o.x.band-1).map(p=>p.lo)) : null;\\n    const sep = !prevAnchor ? \\'First band\\' : ((o.hi < prevMinLo) ? \\'Strict below all of B\\'+(o.x.band-1) : (o.hi < prevAnchor.lo ? \\'Below B\\'+(o.x.band-1)+\\' anchor (overlaps tail)\\' : \\'Overlaps\\'));",
        1,
        "honest pairwise band separation check in updateUncertainty",
    )

    # 4e. Fix yearsOf() so empty water objects never inflate coverage
    replace_exact(
        ed,
        "if(r.water) y.push(\\'water 2024-25\\');",
        "if(r.water && (r.water.stage!=null || r.water.safety!=null || r.water.tap!=null)) y.push(\\'water 2024-25\\');",
        1,
        "yearsOf checks non-empty water parts",
    )

    # 4f. Fix water chip basis() and chipValue() in fixes46.py
    f46 = "fixes46.py"
    replace_exact(
        f46,
        """ if(k==='water') return r.water?['CGWB extraction stage','2025']:['not obtained',''];""",
        """ if(k==='water'){
   if(!r.water || (r.water.stage==null && r.water.safety==null && r.water.tap==null)) return ['not obtained',''];
   if(r.water.stage!=null) return ['CGWB stage'+(r.water.safety!=null?' + NWDP':'')+(r.water.tap!=null?' + JJM':''),'2024-25'];
   if(r.water.safety!=null) return ['CGWB NWDP assays'+(r.water.tap!=null?' + JJM':''),'2000-23'];
   return ['JJM rural tap survey','2024'];
 }""",
        1,
        "honest water chip source basis",
    )

    replace_exact(
        f46,
        """if(k==='water'&&r.water){
    if(r.water.stage!==null&&r.water.stage!==undefined) return 'stage '+r.water.stage.toFixed(1)+'%';
    if(r.water.tap!==null&&r.water.tap!==undefined) return r.water.tap.toFixed(0)+'% tap';
  }""",
        """ if(k==='water'&&r.water){
   if(r.water.stage!==null&&r.water.stage!==undefined) return 'stage '+r.water.stage.toFixed(1)+'%';
   if(r.water.safety!==null&&r.water.safety!==undefined) return r.water.safety.toFixed(0)+'% within BIS';
   if(r.water.tap!==null&&r.water.tap!==undefined) return r.water.tap.toFixed(0)+'% rural tap';
 }""",
        1,
        "water chip renders safety-only districts instead of n/a",
    )

    # 4g. Remove ordinal state Rank column in make_source.py stateTable()
    ms = "make_source.py"
    replace_exact(
        ms,
        """  h += '<table class="a-rank" style="max-width:100%"><thead><tr><th>Rank</th><th>State or union territory</th><th>Best district</th><th>Best</th><th>Median</th><th>Spread</th><th>Ranked</th></tr></thead><tbody>';
  list.forEach((o,i)=>{
    const on = STATE && o.s === STATE;
    h += '<tr'+(on?' style="background:#f1ece0;font-weight:600"':'')+'><td class="n">'+(i+1)+'</td><td>'+o.s+'</td><td>'+o.best.r.district+'</td>'+
      '<td class="n">'+o.best.score.toFixed(1)+'</td><td class="n">'+o.med.toFixed(1)+'</td><td class="n">'+o.spread.toFixed(1)+'</td><td class="n">'+o.n+'</td></tr>';
  });""",
        """  h += '<table class="a-rank" style="max-width:100%"><thead><tr><th>State or union territory</th><th>Lead district</th><th>Lead</th><th>Median</th><th>Spread</th><th>Banded</th></tr></thead><tbody>';
  list.forEach((o)=>{
    const on = STATE && o.s === STATE;
    h += '<tr'+(on?' style="background:#f1ece0;font-weight:600"':'')+'><td>'+o.s+'</td><td>'+o.best.r.district+'</td>'+
      '<td class="n">'+o.best.score.toFixed(1)+'</td><td class="n">'+o.med.toFixed(1)+'</td><td class="n">'+o.spread.toFixed(1)+'</td><td class="n">'+o.n+'</td></tr>';
  });""",
        1,
        "remove ordinal Rank column from stateTable",
    )


# ------------------------------------------------------------------------------
# 5. Fix live prose contradictions in src/base_v35.html & package.json
# ------------------------------------------------------------------------------
def patch_prose_and_pkg():
    b35 = "src/base_v35.html"

    # 5a. Fix Section 15 live contradiction (still claimed midpoint/roaming + 1.0 housing jitter)
    replace_exact(
        b35,
        "The interval comes from repeating that whole calculation 200 times. A measured dimension is nudged in each draw by a normal draw with a fixed width (2.5 points for health, 2.0 for schooling, 15 per cent for air, 1.0&deg;C for climate, 3.0 points for work, 1.0 for housing, 1.0 for power, 0.35 rupees a unit and 4 points on the supply mix). A dimension with no measurement is not dropped and its weight is not shared out among the others: in every draw it is drawn uniformly between the 5th and 95th percentile of that dimension's measured districts, which is what makes an interval widen when a district is missing data.",
        "The interval comes from repeating that whole calculation 200 times over the dimensions actually measured for the district. A measured dimension is nudged in each draw by a normal draw with a fixed width (2.5 points for health, 2.0 for schooling, 15 per cent for air, 1.0&deg;C for climate, 3.0 points for work, 0 for housing because Census 2011 is an enumeration, 1.0 for power with 0.35 rupees a unit and 4 points on the supply mix, and independent draws for water pressure, safety and rural tap functionality). A missing dimension contributes nothing and its weight is renormalised across the measured dimensions; districts with fewer than 6 of 8 measured dimensions are held out of national bands rather than inflated by missingness.",
        1,
        "align Section 15 prose with live renormalizing runtime and 0 housing jitter",
    )

    # 5b. Fix BIS Iron limit (0.3 -> 1.0 mg/L per BIS Amendment 1, June 2015) + 2019->2020 dedup note
    replace_exact(
        b35,
        "iron above 0.3 mg/L, arsenic above 0.01 mg/L and uranium above 0.03 mg/L, each the BIS IS 10500:2012 ceiling.",
        "iron above 1.0 mg/L (BIS IS 10500:2012 Amendment 1, June 2015), arsenic above 0.01 mg/L (no relaxation) and uranium above 0.03 mg/L (Amendment 3, February 2021). Exact 2019-to-2020 station duplicates in the upstream NWDP portal are removed before counting.",
        1,
        "update Section 15 BIS Iron limit to 1.0 mg/L + dedup",
    )
    replace_exact(
        b35,
        "(iron 0.3, arsenic 0.01, uranium 0.03 mg/L, the last from Amendment 3 of February 2021)",
        "(iron 1.0 mg/L per Amendment 1 of June 2015, arsenic 0.01 mg/L no relaxation, uranium 0.03 mg/L per Amendment 3 of February 2021; exact 2019-to-2020 NWDP station clones deduplicated)",
        1,
        "update Sources table BIS Iron limit to 1.0 mg/L",
    )

    # 5c. Fix dead rchiips.org link -> live DHS Program co-publisher
    replace_exact(
        b35,
        '<a href="https://rchiips.org/nfhs/districtfactsheet_NFHS-5.shtml" target="_blank" rel="noopener">rchiips.org</a>',
        '<a href="https://dhsprogram.com/pubs/pdf/OF43/" target="_blank" rel="noopener">dhsprogram.com (OF43)</a>',
        1,
        "replace dead rchiips.org link with live DHS Program URL",
    )

    # 5d. Fix CPCB 2024 source row overclaim
    replace_exact(
        b35,
        "Air for Delhi, Mumbai, Kolkata, Chennai, Bengaluru, Hyderabad, Pune and Ahmedabad",
        "Air for Chennai, Kolkata, Pune and Surat (four cities mapped from the 2024 extract; Delhi, Mumbai, Bengaluru, Hyderabad and Ahmedabad are unmonitored in this extract)",
        1,
        "fix CPCB 2024 source row to match actual data",
    )

    # 5e. Fix honest band definition in Section 15
    replace_exact(
        b35,
        "The next band is formed the same way from the districts left over, and its members all sit below the band before.",
        "The next band is formed the same way from the districts left over, so every district in a later band has its upper bound strictly below the previous band's anchor lower bound (though non-anchor tails of adjacent bands can overlap).",
        1,
        "honest anchor-based band separation wording",
    )

    # 5f. Clean package.json (remove avoid-ai-writing-detector)
    pkg_path = "package.json"
    pkg = json.load(open(pkg_path, encoding="utf-8"))
    if "dependencies" in pkg and "avoid-ai-writing-detector" in pkg["dependencies"]:
        del pkg["dependencies"]["avoid-ai-writing-detector"]
        if not pkg["dependencies"]:
            del pkg["dependencies"]
        with open(pkg_path, "w", encoding="utf-8") as fh:
            json.dump(pkg, fh, indent=2)
            fh.write("\n")
        print("[PATCHED] package.json: removed avoid-ai-writing-detector")


# ------------------------------------------------------------------------------
# 6. Update stale Gate C9 assertion in tests/test_pmo_audit_gates.js
# ------------------------------------------------------------------------------
def patch_tests():
    tpath = "tests/test_pmo_audit_gates.js"
    replace_exact(
        tpath,
        "if (!/5th and 95th percentile of that dimension's measured districts/.test(prose)) problems.push('the prose does not state the missing-dimension rule');",
        "if (!/renormalised across the measured dimensions/.test(prose)) problems.push('the prose does not state the renormalising missing-dimension rule');",
        1,
        "update Gate C9 to match renormalising composite rule",
    )


if __name__ == "__main__":
    patch_rebuild_data()
    patch_reproduce()
    patch_make_source()
    patch_frontend_logic()
    patch_prose_and_pkg()
    patch_tests()
    print("\nDONE: 02_patch_pipeline_and_runtime.py succeeded.")
    print("Next steps:")
    print("  1. python3 reproduce.py")
    print("  2. python3 make_source.py")
    print("  3. npx esbuild src/main.tsx --bundle --format=iife --target=es2020 --outfile=docs/main.js")
    print("  4. Regenerate data/published_ranking_709.csv from the rebuilt runtime")
    print("  5. python3 03_verify_all_fixes.py")
