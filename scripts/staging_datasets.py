#!/usr/bin/env python3
"""Staging checks on the three bucket-2 datasets. Scratch only: reads the
downloaded PDFs and the water-quality cache, writes scratch/staging.json.
No live table or app file is touched."""
import csv, glob, json, os, re, unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIT = '/downloads/audit'
OUT = {}

# ---------------------------------------------------------------- PLFS
import openpyxl
wb = openpyxl.load_workbook(os.path.join(AUDIT, 'plfs_annex.xlsx'), read_only=True, data_only=True)
ws = wb[wb.sheetnames[0]]
rows = list(ws.iter_rows(min_row=5, values_only=True))
recs = []
for r in rows:
    if not r or not r[3]:
        continue
    sector, gender, state, dist = r[0], r[1], r[2], str(r[3])
    if not state:
        continue
    recs.append({'sector': sector, 'gender': gender, 'state': state, 'district_raw': dist,
                 'pooled': ',' in dist,
                 'district': dist.replace('#', '').strip(), 'small_sample': '#' in dist,
                 'fsu': r[4], 'hh': r[5], 'persons': r[6], 'values': [str(x) for x in r[7:21] if x is not None]})
districts = {}
for r in recs:
    key = (r['state'], r['district'])
    districts.setdefault(key, {'state': r['state'], 'district': r['district'], 'small': False, 'star': False, 'sectors': set()})
    districts[key]['sectors'].add(r['sector'])
    if r['small_sample']:
        districts[key]['small'] = True
    if any('*' in v for v in r['values']):
        districts[key]['star'] = True
by_state = Counter(d['state'] for d in districts.values())
uts = [s for s in by_state if re.search(r'Islands|Chandigarh|Dadra|Lakshadweep|Puducherry|Ladakh|Delhi', s)]
OUT['plfs'] = {
    'sheet_rows': len(recs),
    'unique_districts': len(districts),
    'states_covered': len(by_state),
    'districts_per_state': dict(sorted(by_state.items())),
    'districts_marked_small_sample': sum(1 for d in districts.values() if d['small']),
    'districts_with_high_rse': sum(1 for d in districts.values() if d['star']),
    'ut_like_states': {s: by_state[s] for s in uts},
    'district_names': sorted(f"{d['state']}|{d['district']}" for d in districts.values()),
}

# ---------------------------------------------------------------- PGI-D
txt = open(os.path.join(AUDIT, 'pgid.txt'), encoding='utf-8', errors='replace').read().split('\n')
start = max(i for i, l in enumerate(txt) if 'Annexure-1' in l)
end = max(i for i, l in enumerate(txt) if 'Annexure-2' in l)
GRADE = re.compile(r'^(Utkarsh|Ati-?Uttam|Uttam|Prachesta|Akanshi|Akanshi-\d|Uttam-\d|Prachesta-\d|Utkarsh-\d|Ati-?Uttam-\d)', re.I)
pg = []
buf = ''
for line in txt[start:end]:
    s = line.rstrip()
    if not s.strip():
        continue
    nums = re.findall(r'\d+', s)
    trailing = re.search(r'((?:\s+\d+){6,7})\s*$', s)
    if not trailing:
        # a wrapped name line, keep for the next row
        if re.search(r'[A-Za-z]{3,}', s) and not re.search(r'\d{2,}', s):
            buf = (buf + ' ' + s.strip()).strip()
        continue
    name_part = s[:trailing.start(1)]
    tokens = [t.strip() for t in re.split(r'\s{2,}', name_part.strip()) if t.strip()]
    tokens = [t for t in tokens if not GRADE.match(t)]
    name = tokens[-1] if tokens else ''
    if buf:
        name = (buf + ' ' + name).strip()
        buf = ''
    if name:
        pg.append({'name': name, 'state_token': tokens[0] if len(tokens) > 1 else '', 'scores': trailing.group(1).split()})
seen = {}
for r in pg:
    seen.setdefault(r['name'].lower(), r)
OUT['pgid'] = {'parsed_rows': len(pg), 'unique_names': len(seen), 'sample': [r['name'] for r in pg[:5]], 'rows': pg}

# ---------------------------------------------------------------- NWDP water
def year_of(s):
    m = re.match(r'(\d{2})-(\d{2})-(\d{4})', s or '')
    return int(m.group(3)) if m else None

per_district = Counter()
per_district_recent = Counter()
years = Counter()
total = 0
LIMITS = {'Nitrate N (mgN/L)': 10.0, 'Fluoride (mg/L)': 1.5, 'Arsenic (mg/L)': 0.01, 'Iron(mg/L)': 1.0, 'Uranium(mg/L)': 0.03}
exc_all = Counter()
exc_recent = Counter()
rows_recent = 0
for f in sorted(glob.glob('/downloads/nwdp/*.csv')):
    with open(f, newline='', encoding='utf-8', errors='replace') as fh:
        for row in csv.DictReader(fh):
            y = year_of(row.get('Data Acquisition Time'))
            code = (row.get('District LGD Code') or '').strip()
            if not code:
                continue
            total += 1
            years[y] += 1
            per_district[code] += 1
            if y and y >= 2019:
                per_district_recent[code] += 1
                rows_recent += 1
            for col, lim in LIMITS.items():
                v = (row.get(col) or '').strip()
                try:
                    v = float(v)
                except Exception:
                    continue
                if v > lim:
                    exc_all[col] += 1
                    if y and y >= 2019:
                        exc_recent[col] += 1
ys = sorted(y for y in years if y)
OUT['water'] = {
    'files': len(glob.glob('/downloads/nwdp/*.csv')),
    'rows': total,
    'year_min': ys[0] if ys else None,
    'year_max': ys[-1] if ys else None,
    'rows_2019_on': rows_recent,
    'districts_with_samples': len(per_district),
    'exceedances_all': dict(exc_all),
    'exceedances_2019_on': dict(exc_recent),
    'per_district_recent': dict(per_district_recent),
    'per_district_all': dict(per_district),
}

# ---------------------------------------------------------------- join checks
import json as _json

def norm(x):
    x = unicodedata.normalize('NFKD', str(x)).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z]', '', x.lower())

src = open(os.path.join(HERE, '..', 'src', 'appRuntime.ts'), encoding='utf-8').read()
m = re.search(r'const DATA = (\{.*?\});\n', src, re.S)
DATA = _json.loads(m.group(1))
app_districts = DATA['districts']
fixture = _json.load(open(os.path.join(HERE, 'lgd_fixture.json')))
fixture_states = [r['state'] for r in fixture['rows']]
lgd_rows = fixture['rows']

# PGI-D names against the app frame and the LGD register
app_names = {norm(d['district']) for d in app_districts}
lgd_names = {norm(r['name']) for r in lgd_rows}
all_names = app_names | lgd_names
STATE_TOKENS = sorted({norm(x) for x in set(list(fixture_states) + [r['state'] for r in lgd_rows])}, key=len, reverse=True)

def lev(a, b):
    if abs(len(a) - len(b)) > 4:
        return 99
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]

def strip_state(name):
    n = norm(name)
    for st in STATE_TOKENS:
        if st and n.startswith(st) and len(n) > len(st) + 3:
            return name[len(st):].strip() if norm(name).startswith(st) else re.sub(r'^\S+\s+', '', name)
    return name

pg_clean = {}
for r in pg:
    name = strip_state(r['name'])
    for part in re.split(r'\s*,\s*', name):
        n = norm(part)
        if not n or re.search(r'\d', part) or len(n) < 3:
            continue
        pg_clean.setdefault(n, part.strip())
exact = [n for n in pg_clean if n in all_names]
unmatched = [n for n in pg_clean if n not in all_names]
fuzzy, still = [], []
for n in unmatched:
    cand = [c for c in all_names if c[:1] == n[:1]]
    best = min(cand, key=lambda c: lev(n, c)) if cand else ''
    if best and lev(n, best) <= 2 and len(n) > 5:
        fuzzy.append((pg_clean[n], best))
    else:
        still.append(pg_clean[n])
OUT['pgid'].update({
    'clean_unique': len(pg_clean),
    'matched_exact': len(exact),
    'matched_fuzzy': len(fuzzy),
    'unmatched': sorted(still),
    'fuzzy_examples': fuzzy[:12],
})

# water buckets across the app frame
recent = {str(k): v for k, v in per_district_recent.items()}
buckets = {'none': 0, 'one_to_nine': 0, 'ten_plus': 0}
missing_code = 0
for d in app_districts:
    code = d.get('lgd')
    if code is None:
        missing_code += 1
        continue
    n = recent.get(str(code), 0)
    if n == 0:
        buckets['none'] += 1
    elif n < 10:
        buckets['one_to_nine'] += 1
    else:
        buckets['ten_plus'] += 1
OUT['water']['app_frame_buckets_2019_on'] = buckets
OUT['water']['app_frame_without_lgd_code'] = missing_code
OUT['water']['app_frame_districts'] = len(app_districts)

# PLFS names against the app frame
plfs_names = [n.split('|')[1] for n in OUT['plfs']['district_names']]
OUT['plfs']['pooled_cells'] = sum(1 for r in recs if r['pooled'])
OUT['plfs']['single_cells'] = sum(1 for r in recs if not r['pooled'])
OUT['plfs']['pooled_distinct_cells'] = len({(r['state'], r['district_raw'].replace('#','')) for r in recs if r['pooled']})
OUT['plfs']['pooled_examples'] = sorted({r['district_raw'] for r in recs if r['pooled']})[:8]
split_names = set()
for x in plfs_names:
    for part in re.split(r'\s*,\s*', x):
        if part.strip():
            split_names.add(part.strip())
pn = {norm(x): x for x in split_names}
plfs_exact = [n for n in pn if n in app_names]
plfs_var, plfs_no = [], []
for n in pn:
    if n in app_names:
        continue
    cand = [c for c in app_names if c[:1] == n[:1]]
    best = min(cand, key=lambda c: lev(n, c)) if cand else ''
    if best and lev(n, best) <= 2 and len(n) > 5:
        plfs_var.append((pn[n], best))
    else:
        plfs_no.append(pn[n])
OUT['plfs']['matched_app_frame_exact'] = len(plfs_exact)
OUT['plfs']['matched_app_frame_variant'] = len(plfs_var)
OUT['plfs']['variant_examples'] = plfs_var[:12]
OUT['plfs']['unmatched_examples'] = sorted(plfs_no)[:20]
OUT['plfs']['unmatched_count'] = len(plfs_no)
json.dump(OUT, open(os.path.join(HERE, 'staging.json'), 'w'), indent=1)
print('pgid clean', OUT['pgid']['clean_unique'], 'exact', OUT['pgid']['matched_exact'], 'fuzzy', OUT['pgid']['matched_fuzzy'], 'unmatched', len(OUT['pgid']['unmatched']))
print('pgid unmatched:', OUT['pgid']['unmatched'][:20])
print('water buckets', buckets, 'no code', missing_code)
print('plfs matched', OUT['plfs']['matched_app_frame_exact'], 'unmatched', OUT['plfs']['unmatched_count'], OUT['plfs']['unmatched_examples'][:8])

print('plfs districts', OUT['plfs']['unique_districts'], 'states', OUT['plfs']['states_covered'],
      'small', OUT['plfs']['districts_marked_small_sample'], 'highRSE', OUT['plfs']['districts_with_high_rse'])
print('pgid rows', OUT['pgid']['parsed_rows'], 'unique', OUT['pgid']['unique_names'])
print('water rows', total, 'years', ys[0], ys[-1], 'recent', rows_recent, 'districts', len(per_district))
print('wrote', os.path.join(HERE, 'staging.json'))
