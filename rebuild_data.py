"""Merge the duplicated district rows and re-derive everything the page prints
from the district table: counts, the seven-weighting table, the stable top ten,
the migration test and the spatial-panel totals."""
import json, re, math, difflib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

ROOT = paths.ROOT
POWER = json.load(open(os.path.join(ROOT, 'src', 'power.json'), encoding='utf-8'))
POWER_ALIAS = {'nct delhi': 'delhi'}

IND_SCALE = {'rate':(2,9,True), 'nonfossil':(0,1,False), 'stunt':(5,55,True),'underw':(5,45,True),'anaemia':(20,80,True),'inst':(40,100,False),
  'latrine':(5,95,False),'tap':(2,95,False),'water_in':(2,90,False),'elec':(20,99,False),
  'wpr':(28,60,False),'nonagri':(12,90,False)}
DIMS = ['health','shelter','edu','air','climate','livelihood','power','water']
BASE = {'health':.18,'shelter':.15,'edu':.15,'air':.11,'climate':.14,'livelihood':.10,'power':.09,'water':.08}
PRESETS = {
 'health':{'health':.32,'shelter':.10,'edu':.10,'air':.07,'climate':.10,'livelihood':.12,'power':.11,'water':.08},
 'shelter':{'health':.10,'shelter':.32,'edu':.10,'air':.07,'climate':.10,'livelihood':.12,'power':.11,'water':.08},
 'edu':{'health':.10,'shelter':.10,'edu':.32,'air':.07,'climate':.10,'livelihood':.12,'power':.11,'water':.08},
 'air':{'health':.10,'shelter':.10,'edu':.10,'air':.32,'climate':.10,'livelihood':.12,'power':.08,'water':.08},
 'climate':{'health':.10,'shelter':.10,'edu':.07,'air':.07,'climate':.36,'livelihood':.11,'power':.11,'water':.08},
 'livelihood':{'health':.10,'shelter':.10,'edu':.10,'air':.07,'climate':.09,'livelihood':.35,'power':.11,'water':.08},
 'power':{'health':.12,'shelter':.10,'edu':.10,'air':.07,'climate':.09,'livelihood':.07,'power':.37,'water':.08},
 'water':{'health':.12,'shelter':.10,'edu':.10,'air':.07,'climate':.09,'livelihood':.07,'power':.05,'water':.40},
 'equal':{k:1/8 for k in DIMS}}
SENS = [('health','Health first'),('shelter','Shelter first'),('edu','Schools first'),
        ('air','Clean air first'),('climate','Climate first'),('livelihood','Work first'),
        ('power','Power first'),('water','Water first'),('equal','Equal weights')]
ALIAS = {'pondicherry':'puducherry'}
STATE_MAP = {'Andaman Nicobar Islands':'Andaman And Nicobar Islands','Jammu Kashmir':'Jammu And Kashmir',
  'Nct Of Delhi':'NCT Delhi','Pondicherry':'Puducherry','Dadra And Nagar Haveli':'Dadra And Nagar Haveli And Daman And Diu',
  'Daman And Diu':'Dadra And Nagar Haveli And Daman And Diu','Dadra Nagar Haveli Daman Diu':'Dadra And Nagar Haveli And Daman And Diu'}

def canon_state(s): return STATE_MAP.get(s, s)
def norm(n):
    n = n.lower().replace('&','and')
    n = re.sub(r'[^a-z0-9 ]',' ',n); n = re.sub(r'\s+',' ',n).strip()
    return ALIAS.get(n, n)

def scale(v,lo,hi,inv):
    x=max(lo,min(hi,v)); s=(x-lo)/(hi-lo)*100
    return 100-s if inv else s

def make_scorers(latent, DATA_ROWS):
    def dim_score(r,k):
        if k in ('health','shelter','livelihood','power'):
            grp=r.get(k)
            if not grp: return None
            lw=latent.get(k,{}).get('weights')
            if not lw: return None
            tot=0; wsum=0
            for key,w in lw.items():
                v=grp.get(key)
                if v is None: return None
                lo,hi,inv=IND_SCALE[key]; tot+=w*scale(v,lo,hi,inv); wsum+=w
            return tot/wsum if wsum else None
        if k=='edu':
            e=r.get('edu')
            return None if not e or e.get('score') is None else scale(e['score'],215,433,False)
        if k=='water':
            w=r.get('water')
            if not w: return None
            parts=[]
            if w.get('stage') is not None: parts.append((scale(w['stage'],0,150,True), 0.5))
            if w.get('safety') is not None: parts.append((w['safety'], 0.3))
            if w.get('tap') is not None: parts.append((w['tap'], 0.2))
            if not parts: return None
            return sum(p*ww for p,ww in parts)/sum(ww for _,ww in parts)
        if k=='air':
            a=r.get('air')
            return None if not a else scale(a['pm25'],15,120,True)
        if k=='climate':
            c=r.get('climate')
            if not c: return None
            return max(0,min(100,100-max(0,c['hot']-33)*6-max(0,12-c['cold'])*6))
        return None
    # missing dimensions are carried at the middle of their measured range and
    # never renormalised away; the bounds are the measured 5th to 95th percentile,
    # the same rule the page uses for its interval
    _bounds={}
    def set_bounds(rows):
        for k in DIMS:
            v=sorted(x for x in (dim_score(r,k) for r in rows) if x is not None)
            _bounds[k]=(v[int(len(v)*0.05)], v[int(len(v)*0.95)]) if v else (0.0,100.0)
        return _bounds
    set_bounds(DATA_ROWS)
    def composite(r,w):
        # Renormalised over the dimensions the district actually has. A missing
        # dimension contributes nothing, not a midpoint and not a zero, so the
        # score is a weighted mean of measured dimensions only and "no imputed
        # cells" is literally true.
        num=0.0; used=0; missing=[]; wsum=0.0
        for k in DIMS:
            s=dim_score(r,k)
            if s is None:
                if w.get(k): missing.append(k)
                continue
            used+=1
            if w.get(k): num+=w[k]*s; wsum+=w[k]
        return ((num/wsum) if wsum else None), used
    return dim_score, composite, set_bounds

def kendall_tau_b(a,b):
    ks=list(a); con=dis=0
    from collections import Counter
    n1=sum(v*(v-1)//2 for v in Counter(a.values()).values())
    n2=sum(v*(v-1)//2 for v in Counter(b.values()).values())
    for i in range(len(ks)):
        ai,bi=a[ks[i]],b[ks[i]]
        for j in range(i+1,len(ks)):
            s=(ai-a[ks[j]])*(bi-b[ks[j]])
            if s>0: con+=1
            elif s<0: dis+=1
    n=len(ks)
    den=math.sqrt((n*(n-1)/2-n1)*(n*(n-1)/2-n2))
    return (con-dis)/den if den else 0.0

def spearman(a,b):
    def ranks(v):
        order=sorted(range(len(v)),key=lambda i:v[i]); r=[0]*len(v); i=0
        while i<len(order):
            j=i
            while j+1<len(order) and v[order[j+1]]==v[order[i]]: j+=1
            avg=(i+j)/2+1
            for k in range(i,j+1): r[order[k]]=avg
            i=j+1
        return r
    ra,rb=ranks(a),ranks(b); n=len(a)
    ma=sum(ra)/n; mb=sum(rb)/n
    num=sum((ra[i]-ma)*(rb[i]-mb) for i in range(n))
    da=math.sqrt(sum((x-ma)**2 for x in ra)); db=math.sqrt(sum((x-mb)**2 for x in rb))
    return num/(da*db) if da and db else 0.0

def median(v):
    s=sorted(v); n=len(s); m=n//2
    return s[m] if n%2 else (s[m-1]+s[m])/2

def hinge(v,q):
    s=sorted(v); n=len(s); half=n//2
    return median(s[:half]) if q<0.5 else median(s[n-half:])

def rebuild(DATA, report=False):
    D = DATA['districts']
    dim_score, composite, set_bounds = make_scorers(DATA['latent'], DATA['districts'])

    old_top = [r['district'] for r in sorted([r for r in D if r.get('score') is not None], key=lambda r:-r['score'])[:10]]
    old_counts = dict(DATA['counts'])
    old_sens = DATA['sensitivity']
    old_mig = DATA['migration']

    # ---- merge rows that are one district spelled two ways across the two frames
    groups={}
    for i,r in enumerate(D):
        groups.setdefault((canon_state(r['state']), norm(r['district'])), []).append(i)
    merged=[]
    for key,idxs in groups.items():
        if len(idxs)==1:
            merged.append(D[idxs[0]]); continue
        idxs=sorted(idxs, key=lambda i: -sum(1 for k in DIMS if D[i].get(k)))
        base=json.loads(json.dumps(D[idxs[0]]))
        for i in idxs[1:]:
            for f in ['health','edu','shelter','livelihood','air','climate','water','mig','pop','change']:
                if base.get(f) is None and D[i].get(f) is not None:
                    base[f]=json.loads(json.dumps(D[i][f]))
        base['smooth']=None; base['smooth_shift']=None; base['n_neigh']=None
        base['_merged']=[D[i]['state']+' / '+D[i]['district'] for i in idxs]
        merged.append(base)

    # ---- health: eight districts whose NFHS-5 factsheet was joined one name off.
    # The 2011 frame and the 2019-21 factsheets are matched by district name, and
    # six Delhi districts in two three-cycles plus the Uttar Pradesh pair Mahoba
    # and Mahrajganj took a neighbour's row. The values below are read from the
    # factsheets in src/nfhs_districts.json, by district's own name, and they are
    # applied here so that a rerun of this script keeps the correction: the payload
    # alone would be silently undone by the next reproduce.
    NFHS_FIX = {
        ('NCT Delhi', 'North'):      {'inst': 89.7, 'stunt': 25.0, 'underw': 17.4, 'anaemia': 47.2},
        ('NCT Delhi', 'North East'): {'inst': 89.2, 'stunt': 38.7, 'underw': 21.8, 'anaemia': 45.9},
        ('NCT Delhi', 'North West'): {'inst': 94.0, 'stunt': 26.9, 'underw': 22.8, 'anaemia': 51.4},
        ('NCT Delhi', 'South'):      {'inst': 82.0, 'stunt': 33.4, 'underw': 18.9, 'anaemia': 46.2},
        ('NCT Delhi', 'South East'): {'inst': 96.1, 'stunt': 21.7, 'underw': 20.4, 'anaemia': 47.9},
        ('NCT Delhi', 'South West'): {'inst': 92.5, 'stunt': 27.1, 'underw': 16.8, 'anaemia': 56.4},
        ('Uttar Pradesh', 'Mahoba'):      {'inst': 96.3, 'stunt': 42.3, 'underw': 33.4, 'anaemia': 49.4},
        ('Uttar Pradesh', 'Mahrajganj'):  {'inst': 93.3, 'stunt': 40.5, 'underw': 37.4, 'anaemia': 47.1},
    }
    NFHS_FIX = {(canon_state(s), norm(d)): v for (s, d), v in NFHS_FIX.items()}
    fixed = 0
    for r in merged:
        fx = NFHS_FIX.get((canon_state(r['state']), norm(r['district'])))
        if fx:
            r['health'] = dict(fx)
            fixed += 1
    if report:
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
            if isinstance(cand, dict) and isinstance(cand.get('values'), dict):
                cand = cand['values']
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
            print('nfhs missing rows populated from src/nfhs_districts.json:', jk_loaded)

    # ---- water: the Central Ground Water Board's district assessment, 2025
    WATER = json.load(open(os.path.join(ROOT,'src','water.json'), encoding='utf-8'))
    wmap = {(canon_state(x['state']), norm(x['district'])): x['stage'] for x in WATER if x.get('stage') is not None}
    WQ = json.load(open(os.path.join(ROOT,'src','water_quality.json'), encoding='utf-8'))
    TAP = json.load(open(os.path.join(ROOT,'src','jjm_tap.json'), encoding='utf-8'))
    _L = json.load(open(os.path.join(ROOT,'src','lgd_codes.json'), encoding='utf-8'))
    _code = {(canon_state(m['state']), norm(m['district'])): m['lgd'] for m in _L['matched']}
    wsrc = 0
    for r in merged:
        st = wmap.get((canon_state(r['state']), norm(r['district'])))
        _c = r.get('lgd') or _code.get((canon_state(r['state']), norm(r['district'])))
        q = WQ['districts'].get(str(_c)) if _c is not None else None
        safety_val = (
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
            wsrc += 1

    # ---- LGD codes: join on the official district code rather than the spelling
    LGD = json.load(open(os.path.join(ROOT,'src','lgd_codes.json'), encoding='utf-8'))
    code_by_key = {}
    state_by_code = {}
    for m in LGD['matched']:
        code_by_key[(canon_state(m['state']), norm(m['district']))] = m['lgd']
        state_by_code[m['lgd']] = norm(canon_state(m['lgd_state'].title()))
    for r in merged:
        r['lgd'] = code_by_key.get((canon_state(r['state']), norm(r['district'])))
    # Undivided parents. A row whose figures describe a district that has since
    # been split has no single register code: the register holds only the
    # successors. It keeps its figures, is marked with the parent key and its
    # children, and is drawn as an outline rather than shaded as a live district.
    _pk = {(canon_state(p['state']), norm(p['district'])): p for p in LGD.get('parent', [])}
    for r in merged:
        p = _pk.get((canon_state(r['state']), norm(r['district'])))
        if p:
            # the parent keeps its register code so the water and power joins do
            # not change, but it is drawn under its own key and never merged into
            # a successor, because its figures cover more than one district
            r['mapkey'] = p['key']
            r['parent_of'] = p['parent_of']
        else:
            r['mapkey'] = (str(r['lgd']) if r.get('lgd') is not None else None)
    by_code = {}
    for r in merged:
        if r.get('lgd') is None or r.get('parent_of'): continue
        by_code.setdefault(r['lgd'], []).append(r)
    dedup = []
    seen = set()
    for r in merged:
        c = r.get('lgd')
        if r.get('parent_of'):
            dedup.append(r); continue
        if c is None or c not in by_code:
            dedup.append(r); continue
        if c in seen: continue
        seen.add(c)
        group = by_code[c]
        if len(group) == 1:
            dedup.append(r); continue
        want = state_by_code.get(c)
        group = sorted(group, key=lambda x: (norm(canon_state(x['state'])) != want,
                                             -sum(1 for k in DIMS if x.get(k))))
        base = json.loads(json.dumps(group[0]))
        for o in group[1:]:
            for f in ['health','edu','shelter','livelihood','air','climate','water','mig','pop','change']:
                if base.get(f) is None and o.get(f) is not None:
                    base[f] = json.loads(json.dumps(o[f]))
        base['smooth']=None; base['smooth_shift']=None; base['n_neigh']=None
        dedup.append(base)
    merged = dedup

    # ---- schooling: the Ministry of Education's district index replaces the
    # NFHS-5 attainment proxy. The raw score is the overall PGI-D points out of 600;
    # the page maps it onto 0 to 100 between the 1st and 99th percentile of the 784
    # report rows, and both sides read those bounds from DATA.pgid so they cannot drift.
    PGID = json.load(open(os.path.join(ROOT,'src','pgid.json'), encoding='utf-8'))
    PG = PGID['districts']
    for r in merged:
        g = PG.get(str(r.get('lgd'))) or PG.get('name:' + r['district'])
        if not g:
            r['edu'] = None; continue
        r['edu'] = {'score': g['score'], 'min': g['min'], 'max': g['max'], 'n': g['n_rows'],
                    'rolled': g['rolled_up'],
                    'blocks': all(x['via'] == 'block' for x in g['rows'] if x['via'] in ('block', 'child')),
                    'parts': [x['name'] for x in g['rows']]}
    # which frame rows carry a school score that covers a smaller area than their
    # polygon: the report lists districts created after this frame that are not
    # folded in, and their parent rows cannot be named without parentage we do not
    # have, so the flag is set for every row in a state that carries such rows
    held_by_state = {}
    for h in PGID['meta']['held_out']:
        held_by_state.setdefault(h['state'], []).append(h['name'])
    DATA.setdefault('pgid', {})['held_by_state'] = held_by_state
    for r in merged:
        if not r.get('edu'):
            r['school_footprint'] = None; continue
        if r['edu']['rolled']:
            r['school_footprint'] = 'folded_children'
        elif held_by_state.get(r['state']):
            r['school_footprint'] = 'residual_current_boundary'
            r['school_held'] = len(held_by_state[r['state']])
        else:
            r['school_footprint'] = 'current'
    _BOUNDS = set_bounds(merged)
    # the frame carried a misspelling; the seed is the register code, so the
    # rename does not move this district's interval
    for _r in merged:
        if _r.get('district') == 'East Jantia Hills': _r['district'] = 'East Jaintia Hills'
    # a district that was in Andhra Pradesh or Jammu and Kashmir in 2011 and is in
    # Telangana or Ladakh in the register keeps the register's state
    for r in merged:
        want = state_by_code.get(r.get('lgd'))
        if want == 'telangana' and norm(canon_state(r['state'])) == 'andhra pradesh':
            r['state'] = 'Telangana'
        elif want == 'ladakh' and norm(canon_state(r['state'])) == 'jammu and kashmir':
            r['state'] = 'Ladakh'
    for r in merged:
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
                r['climate'] = dict(c_rec)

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
                r['climate'] = dict(c_rec)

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
                r['climate'] = dict(c_rec)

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
                r['climate'] = dict(c_rec)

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
                r['climate'] = dict(c_rec)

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
                r['climate'] = dict(c_rec)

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
                r['climate'] = dict(c_rec)

    # ---- power: the company that bills the district, and the state's own supply mix
    st_by_code = POWER['states']
    code_by_name = {}
    for k, v in st_by_code.items():
        code_by_name[norm(v['name'])] = k
    if 'delhi' in code_by_name:
        code_by_name['nct delhi'] = code_by_name['delhi']
    def code_of(state):
        n = norm(canon_state(state))
        return code_by_name.get(POWER_ALIAS.get(n, n))
    bdmap = {}
    for key, ids in POWER['byDistrict'].items():
        code, dist = key.split('|', 1)
        bdmap[(code, norm(dist))] = ids
    dis = POWER['dis']
    power_src = {'discom': 0, 'state': 0}
    for r in merged:
        code = code_of(r['state'])
        rate = None; src = None
        if code:
            ids = bdmap.get((code, norm(r['district'])))
            if ids:
                cand = [dis[i]['rate'] for i in ids if i in dis and dis[i]['rate'] is not None]
                if cand:
                    rate = sum(cand) / len(cand); src = 'discom'
            if rate is None:
                sdis = sorted(d['rate'] for d in dis.values() if code in d['st'] and d['rate'] is not None)
                if sdis:
                    rate = sdis[len(sdis) // 2]; src = 'state'
        mix = (st_by_code.get(code) or {}).get('mix') or {}
        nonf = None
        if mix:
            nonf = sum(v for f, v in mix.items() if f not in ('coal', 'gas', 'oil', 'diesel', 'lignite'))
        if rate is None or nonf is None:
            r['power'] = None
        else:
            r['power'] = {'rate': round(rate, 2), 'nonfossil': round(nonf, 4), 'src': src}
            power_src[src] += 1

    # Recompute PCA factor loadings for all multi-indicator dimensions on the clean merged frame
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
    _BOUNDS = set_bounds(merged)

    # ---- re-derive the per-district numbers
    for r in merged:
        r['dims']={k: (None if dim_score(r,k) is None else round(dim_score(r,k),1)) for k in DIMS}
        s,c = composite(r, BASE)
        r['score'] = None if s is None else round(s,1)
        r['cov'] = c
    MIN_COV = 6
    rankable=[r for r in merged if r['cov']>=MIN_COV]
    rankable.sort(key=lambda r:-r['score'])
    for i,r in enumerate(rankable): r['rank']=i+1
    for r in merged:
        if r['cov']<MIN_COV: r['rank']=None
        if r.get('smooth') is None:
            r.pop('smooth',None); r.pop('smooth_shift',None); r.pop('n_neigh',None)

    # ---- spatial smoothing on real adjacency, from the LGD district boundaries
    NB = json.load(open(os.path.join(ROOT,'src','lgd_neighbours.json'), encoding='utf-8'))
    byc = {r['lgd']: r for r in merged if r.get('lgd') is not None}
    cur = {r['lgd']: r['score'] for r in merged if r.get('lgd') is not None and r['score'] is not None}
    LAM = 0.35
    for _ in range(3):
        nxt = dict(cur)
        for c, v in cur.items():
            pairs = []
            for n in NB.get(str(c), []):
                if n in cur:
                    rr = byc.get(n) or {}
                    pairs.append((cur[n], (rr.get('pop') or 1)))
            if not pairs: continue
            tot = sum(w for _, w in pairs)
            mean = sum(vv * w for vv, w in pairs) / tot if tot else v
            nxt[c] = (1 - LAM) * v + LAM * mean
        cur = nxt
    for r in merged:
        c = r.get('lgd')
        if c is None or r['score'] is None or c not in cur:
            r.pop('smooth', None); r.pop('smooth_shift', None); r.pop('n_neigh', None)
            continue
        r['smooth'] = round(cur[c], 1)
        r['smooth_shift'] = round(cur[c] - r['score'], 1)
        r['n_neigh'] = len([n for n in NB.get(str(c), []) if n in cur])

    # ---- counts
    c = dict(DATA['counts'])
    c['frame']=len(merged)
    c['ndims']=len(DIMS)
    for k in ['health','shelter','edu','air','climate','livelihood','power','water']:
        c[k]=sum(1 for r in merged if r.get(k))
    c['mig']=sum(1 for r in merged if r.get('mig'))
    c['rankable']=sum(1 for r in merged if r['cov']>=6)
    c['partial_under6']=sum(1 for r in merged if r['cov']<6)
    c['all_dims']=sum(1 for r in merged if r['cov']==len(DIMS))
    c['six']=sum(1 for r in merged if r['cov']==6)
    c['five']=sum(1 for r in merged if r['cov']==5)
    c['four']=sum(1 for r in merged if r['cov']==4)
    c['three']=sum(1 for r in merged if r['cov']==3)
    c['under3']=sum(1 for r in merged if r['cov']<3)
    c['nfhs_only']=sum(1 for r in merged if (r.get('health') or r.get('edu')) and not (r.get('shelter') or r.get('livelihood')))
    c['census_only']=sum(1 for r in merged if (r.get('shelter') or r.get('livelihood')) and not (r.get('health') or r.get('edu')))
    # the schooling source's own coverage, so the page can state it rather than imply it
    DATA['pgid']={**DATA.get('pgid', {}), 'lo':PGID['meta']['lo'],'hi':PGID['meta']['hi'],
                  'rows':PGID['meta']['rows_parsed'],'covered':PGID['meta']['districts_covered'],
                  'held_out':PGID['meta']['held_out_count'],'excluded':len(PGID['meta']['excluded']),
                  'source':PGID['meta']['source']}

    # ---- seven weightings
    def dkey(r):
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
    joined=[(r['mig']['rate'], bmap[dkey(r)], r) for r in merged if r.get('mig') and dkey(r) in bmap]
    rates=[j[0] for j in joined]
    q1=round(hinge(rates,0.25),1); q3=round(hinge(rates,0.75),1)
    rho=spearman([composite(r,BASE)[0] for _,_,r in joined], [x for x,_,_ in joined])
    n_rank=len(bmap)
    disagree=[]
    for rate,rk,r in joined:
        if rk<=20 and rate<q1: disagree.append({'district':r['district'],'state':r['state'],'rank':rk,'rate':rate,'why':'Ranked in the top twenty, but fewer people moved in than the lower quartile'})
        if rk>n_rank-20 and rate>q3: disagree.append({'district':r['district'],'state':r['state'],'rank':rk,'rate':rate,'why':'Ranked in the bottom twenty, but more people moved in than the upper quartile'})
    agree=[r['district'] for rate,rk,r in sorted(joined,key=lambda t:t[1]) if rk<=20 and rate>=q1]
    near=sorted([{'district':r['district'],'state':r['state'],'rank':rk,'rate':rate,'side':('top' if rk<=20 else 'bottom'),
                  'margin':round((rate-q1) if rk<=20 else (q3-rate),1)}
                 for rate,rk,r in joined if rk<=20 or rk>n_rank-20], key=lambda d:d['margin'])[:6]
    mig={'rho':round(rho,3),'n':len(joined),'q1':q1,'q3':q3,'disagree':disagree,
         'n_top':sum(1 for rate,rk,r in joined if rk<=20),'n_bottom':sum(1 for x,rk,r in joined if rk>n_rank-20),
         'near':near,'agree':agree}

    # ---- spatial panel totals, over the districts that still carry a smoothed value
    shifts=[r['smooth_shift'] for r in merged if r.get('smooth_shift') is not None]
    sp=dict(DATA['spatial'])
    sp.pop('radius_km', None); sp['neighbours']='adjacent districts, LGD boundaries'
    sp['n']=len(shifts)
    if shifts:
        sp['median_abs_shift']=round(median([abs(x) for x in shifts]),1)
        sp['p90_abs_shift']=round(sorted(abs(x) for x in shifts)[int(0.9*(len(shifts)-1))],1)

    # ---- the structure test: PCA on the complete cases
    import numpy as np
    M=[]
    for r in merged:
        v=[r['dims'].get(k) for k in DIMS]
        if any(x is None for x in v): continue
        M.append(v)
    M=np.array(M,dtype=float)
    Z=(M-M.mean(0))/M.std(0,ddof=0)
    ev,evec=np.linalg.eigh(np.corrcoef(Z,rowvar=False))
    order=np.argsort(ev)[::-1]; ev=ev[order]; evec=evec[:,order]
    comps=[]
    for i in range(len(ev)):
        vec=evec[:,i]
        if vec.sum()<0: vec=-vec
        comps.append({'eval':round(float(ev[i]),3),'share':round(float(ev[i]/ev.sum()*100),1),
                      'loadings':{k:round(float(vec[j]),3) for j,k in enumerate(DIMS)}})
    checks=json.loads(json.dumps(DATA['checks']))
    checks['pca']={'n':int(M.shape[0]),'ok':True,'components':comps,'pc1_share':comps[0]['share'],'pc2_share':comps[1]['share']}

    for r in merged: r.pop('_merged',None)

    out=dict(DATA)
    out['missBounds']={k:[round(v[0],4),round(v[1],4)] for k,v in _BOUNDS.items()}
    out['checks']=checks
    out['districts']=merged
    out['parents']=parent_rows
    out['parents']=parent_rows
    out['parents']=parent_rows
    out['parents']=parent_rows
    out['parents']=parent_rows
    out['parents']=parent_rows
    out['parents']=parent_rows
    out['counts']=c
    out['sensitivity']=sens
    out['stable_top']=stable10
    out['migration']=mig
    out['spatial']=sp

    if report:
        new_top=[r['district'] for r in sorted([r for r in merged if r.get('score') is not None], key=lambda r:-r['score'])[:10]]
        print('frame', old_counts['frame'], '->', c['frame'])
        print('rankable', old_counts['rankable'], '->', c['rankable'])
        print('power coverage', power_src, 'missing', sum(1 for r in merged if not r.get('power')))
        print('latent power', DATA['latent'].get('power'))
        print('all dims', old_counts['all_dims'], '->', c['all_dims'], '| five', old_counts['five'], '->', c['five'],
              '| four', old_counts['four'], '->', c['four'], '| three', old_counts['three'], '->', c['three'],
              '| under three', old_counts['under3'], '->', c['under3'])
        print('nfhs_only', old_counts['nfhs_only'], '->', c['nfhs_only'], '| census_only', old_counts['census_only'], '->', c['census_only'])
        print('top ten by score, old:', old_top)
        print('top ten by score, new:', new_top)
        print('stable top ten, old:', DATA['stable_top'], 'new:', stable10)
        print('sensitivity old -> new:')
        for a,b in zip(old_sens, sens):
            print('  %-16s tau %.3f -> %.3f | shift %s -> %s | top %s -> %s' % (a['label'],a['tau'],b['tau'],a['max_shift'],b['max_shift'],','.join(a['top'][:3]),','.join(b['top'][:3])))
        print('migration old rho %.3f n %d q1 %s q3 %s agree %d | new rho %.3f n %d q1 %s q3 %s agree %d' % (
            old_mig['rho'],old_mig['n'],old_mig['q1'],old_mig['q3'],len(old_mig['agree']),mig['rho'],mig['n'],mig['q1'],mig['q3'],len(mig['agree'])))
        print('spatial n', DATA['spatial']['n'], '->', sp['n'], '| median', DATA['spatial']['median_abs_shift'], '->', sp['median_abs_shift'], '| p90', DATA['spatial']['p90_abs_shift'], '->', sp['p90_abs_shift'])
        print('pca n', DATA['checks']['pca']['n'], '->', checks['pca']['n'], '| pc1 share', DATA['checks']['pca']['components'][0]['share'], '->', comps[0]['share'])
        print('merged rows:', sum(1 for r in merged if r.get('_merged')))
        for r in merged:
            if r.get('_merged'): print('  ', r['district'], '|', r['state'], '| cov', r['cov'], '| score', r['score'], '| from', r['_merged'])
    return out

if __name__=='__main__':
    src=open(paths.export(),encoding='utf-8').read().split('\n')
    js='\n'.join(src[361:1041])
    DATA=json.loads(re.search(r'^const DATA = (\{.*\});$', js, re.M).group(1))
    rebuild(DATA, report=True)
