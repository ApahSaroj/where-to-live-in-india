#!/usr/bin/env python3
"""Decompose the 2A water-score movement into quarantine, denominator and fallback parts.

Reconstructs the pre-2A rule from the same cached files so the decomposition is
anchored on the shipped numbers, not on a guess about what the old code did.
"""
import csv, glob, json, re, collections

LIMITS = {'iron': 0.3, 'arsenic': 0.01, 'uranium': 0.03}
CEILING = {'iron': 50.0, 'arsenic': 5.0, 'uranium': 5.0}
COLS = {'iron': 'Iron(mg/L)', 'arsenic': 'Arsenic (mg/L)', 'uranium': 'Uranium(mg/L)'}
ALSO = {'nitrate': ('Nitrate N (mgN/L)', 10.0), 'fluoride': ('Fluoride (mg/L)', 1.5)}

d = collections.defaultdict(lambda: dict(rows=0, anyv=0, ass_old=0, exc_old=0, ass_new=0, exc_new=0))
for f in sorted(glob.glob('/downloads/nwdp/*.csv')):
    for row in csv.DictReader(open(f, newline='', encoding='utf-8', errors='replace')):
        code = (row.get('District LGD Code') or '').strip()
        if not code: continue
        x = d[code]; x['rows'] += 1
        vals = {}
        for k, col in list(COLS.items()) + [(k, c) for k, (c, _) in ALSO.items()]:
            raw = (row.get(col) or '').strip()
            if raw:
                try: vals[k] = float(raw)
                except ValueError: vals[k] = 'bad'
        if vals: x['anyv'] += 1
        # old rule: every parsed value counts, no quarantine, denominator = samples with any value
        if vals:
            x['ass_old'] += 1
            if any((v is not None and v != 'bad') and v > (LIMITS.get(k) or ALSO.get(k, (None, 0))[1]) for k, v in vals.items()):
                x['exc_old'] += 1
        # new rule: valid non-quarantined assay only
        good = {k: v for k, v in vals.items() if k in COLS and v != 'bad' and 0 <= v <= CEILING[k]}
        if good:
            x['ass_new'] += 1
            if any(good[k] > LIMITS[k] for k in good): x['exc_new'] += 1

old = json.load(open('/dev/stdin')) if False else None
old = json.load(open('scratch/old_wq.json'))
new = json.load(open('src/water_quality.json'))['districts']

# validate the reconstruction against the shipped pre-2A file
import math
def test(den_key):
    bad = []
    for code, o in old.items():
        x = d.get(code)
        if not x: bad.append((code,'missing')); continue
        den = x[den_key]
        if not den:
            bad.append((code,'zero-den',o)); continue
        if abs(o['share'] - round(x['exc_old']/den, 4)) > 0.0003 or o['n'] != den:
            bad.append((code, o['n'], den, o['share'], round(x['exc_old']/den,4)))
    print(f'  denominator={den_key}: mismatches {len(bad)} of {len(old)}')
    for b in bad[:4]: print('    ', b)
for k in ('rows','anyv','ass_old'):
    test(k)

# ---- three-way decomposition of the water subscore ----
rows_w = {}
s = open('src/appRuntime.ts').read()
for m in re.finditer(r'\{"state":"([^"]*)","district":"([^"]*)"', s):
    seg = s[m.start():m.start()+4000]
    wm = re.search(r'"water":\{"stage":([^,]*),"safety":([^,]*),"n":([^,]*),"assayed":(\[[^\]]*\]),"tap":([^,]*),', seg)
    lm = re.search(r'"lgd":(\d+)', seg)
    if not (wm and lm): continue
    f = lambda v: None if v == 'null' else float(v)
    rows_w[lm.group(1)] = dict(name=m.group(2), stage=f(wm.group(1)), tap=f(wm.group(5)))

def scale_stage(v): return max(0, min(100, 100 - v / 150 * 100))
def sub(w, safety):
    parts = []
    if w['stage'] is not None: parts.append([scale_stage(w['stage']), 0.5])
    if safety is not None:     parts.append([max(0, min(100, safety)), 0.3])
    if w['tap'] is not None:   parts.append([max(0, min(100, w['tap'])), 0.2])
    if not parts: return None
    return sum(p[0]*p[1] for p in parts) / sum(p[1] for p in parts)

print('\n%-30s %7s %7s %7s %7s %7s   %s' % ('district','s_old','s_quar','s_both','n_old','n_new','parts'))
out = {}
for code in ('304','303','346','211','525','568','560','600','555'):
    x = d[code]; w = rows_w.get(code)
    s_old = 100*(1 - x['exc_old']/x['rows']) if x['rows'] else None
    s_quar = 100*(1 - x['exc_new']/x['rows']) if x['rows'] else None
    s_both = 100*(1 - x['exc_new']/x['ass_new']) if x['ass_new'] else None
    use = s_both if (x['ass_new'] >= 30) else None
    v_old, v_quar, v_both, v_used = sub(w, s_old), sub(w, s_quar), sub(w, s_both), sub(w, use)
    out[code] = dict(name=w['name'], s_old=s_old, s_quar=s_quar, s_both=s_both, used=use,
                     v_old=v_old, v_quar=v_quar, v_both=v_both, v_used=v_used,
                     exc_old=x['exc_old'], rows=x['rows'], exc_new=x['exc_new'], ass_new=x['ass_new'])
    f1 = lambda v: '  n/a' if v is None else '%7.1f' % v
    print('%-30s %s %s %s %7d %7d   score %s -> %s -> %s -> %s (used)'
          % (w['name'], f1(s_old), f1(s_quar), f1(s_both), x['rows'], x['ass_new'],
             f1(v_old).strip(), f1(v_quar).strip(), f1(v_both).strip(), f1(v_used).strip()))
    print('%-30s   exceed old %d/%d, exceed new %d/%d' % ('', x['exc_old'], x['rows'], x['exc_new'], x['ass_new']))
print()
for code, o in out.items():
    q = o['v_quar'] - o['v_old']
    dn = o['v_both'] - o['v_quar']
    fb = o['v_used'] - o['v_both']
    print('%-30s quarantine %+7.1f  denominator %+7.1f  fallback %+7.1f  net %+7.1f'
          % (o['name'], q, dn, fb, o['v_used'] - o['v_old']))

# whole-frame sign tally
import statistics
tal = dict(q_up=0, q_down=0, q_flat=0, d_up=0, d_down=0, d_flat=0, f_up=0, f_down=0, f_flat=0)
for code, x in d.items():
    w = rows_w.get(code)
    if not w or not x['rows']: continue
    s_old = 100*(1 - x['exc_old']/x['rows'])
    s_quar = 100*(1 - x['exc_new']/x['rows'])
    s_both = 100*(1 - x['exc_new']/x['ass_new']) if x['ass_new'] else None
    v_old, v_quar = sub(w, s_old), sub(w, s_quar)
    if v_old is None or v_quar is None: continue
    dv = v_quar - v_old
    tal['q_up' if dv > 0.05 else 'q_down' if dv < -0.05 else 'q_flat'] += 1
    if s_both is None: continue
    v_both = sub(w, s_both)
    dd = v_both - v_quar
    tal['d_up' if dd > 0.05 else 'd_down' if dd < -0.05 else 'd_flat'] += 1
print('\nframe-wide sign tally:', tal)
