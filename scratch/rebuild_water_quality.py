#!/usr/bin/env python3
"""Rebuild src/water_quality.json from the cached NWDP files, Bucket 2A rules.

Changes from the shipped file:
  * only the three contaminants that carry data are used: iron, arsenic, uranium.
    The nitrate and fluoride columns exist and are empty on all 174,635 rows, so
    they are reported as unmeasured rather than silently contributing nothing.
  * the denominator is the samples where at least one of the three has a valid
    assay, not every sample. A sample with no assay is not evidence of clean water.
  * cells that do not parse, negative values and values above a conservative
    physical ceiling are quarantined and counted, never coerced.
  * each district records which of the three it actually assayed, so the page can
    say "uranium only" instead of printing a bare percentage.
"""
import csv, glob, json, re, collections

LIMITS = {'iron': 0.3, 'arsenic': 0.01, 'uranium': 0.03}          # mg/L, BIS ceilings
CEILING = {'iron': 50.0, 'arsenic': 5.0, 'uranium': 5.0}          # mg/L, physical plausibility
COLS = {'iron': 'Iron(mg/L)', 'arsenic': 'Arsenic (mg/L)', 'uranium': 'Uranium(mg/L)'}
EMPTY = {'nitrate': 'Nitrate N (mgN/L)', 'fluoride': 'Fluoride (mg/L)'}

def year_of(s):
    m = re.match(r'(\d{1,2})-(\d{1,2})-(\d{4})', (s or '').strip())
    return int(m.group(3)) if m else None

files = sorted(glob.glob('/downloads/nwdp/*.csv'))
dist = collections.defaultdict(lambda: {'samples': 0, 'assayed': 0, 'exceed': 0,
                                        'set': set(), 'quarantined': 0})
q = collections.Counter()
empty_counts = {k: 0 for k in EMPTY}
years = collections.Counter()
total = 0
for f in files:
    with open(f, newline='', encoding='utf-8', errors='replace') as fh:
        for row in csv.DictReader(fh):
            total += 1
            years[year_of(row.get('Data Acquisition Time'))] += 1
            for k, col in EMPTY.items():
                if (row.get(col) or '').strip():
                    empty_counts[k] += 1
            code = (row.get('District LGD Code') or '').strip()
            if not code:
                continue
            d = dist[code]
            d['samples'] += 1
            assays = {}
            for k, col in COLS.items():
                raw = (row.get(col) or '').strip()
                if not raw:
                    continue
                try:
                    v = float(raw)
                except ValueError:
                    q['malformed'] += 1; d['quarantined'] += 1
                    continue
                if v < 0:
                    q['negative'] += 1; d['quarantined'] += 1
                    continue
                if v > CEILING[k]:
                    q['above_ceiling'] += 1; d['quarantined'] += 1
                    continue
                assays[k] = v
                d['set'].add(k)
            if assays:
                d['assayed'] += 1
                if any(assays[k] > LIMITS[k] for k in assays):
                    d['exceed'] += 1

out = {'meta': {
        'window': '2000-2025',
        'effective_through': 2023,
        'samples': total,
        'samples_2024_25': years.get(2024, 0) + years.get(2025, 0),
        'assayed_parameters': ['iron', 'arsenic', 'uranium'],
        'empty_parameters': {k: empty_counts[k] for k in EMPTY},
        'limits_mg_per_l': LIMITS,
        'plausibility_ceiling_mg_per_l': CEILING,
        'quarantined': dict(q) | {'total': sum(q.values())},
        'rule': 'a sample counts as exceeding when any assayed contaminant is above its BIS IS 10500 ceiling; the share is over samples with at least one valid assay',
       },
       'districts': {}}
for code, d in sorted(dist.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0):
    if not d['assayed']:
        out['districts'][code] = {'samples': d['samples'], 'assayed': 0, 'exceed': 0,
                                  'share': None, 'set': [], 'quarantined': d['quarantined']}
        continue
    out['districts'][code] = {'samples': d['samples'], 'assayed': d['assayed'], 'exceed': d['exceed'],
                              'share': round(d['exceed'] / d['assayed'], 4),
                              'set': sorted(d['set']), 'quarantined': d['quarantined']}
json.dump(out, open('/downloads/wtl-app/src/water_quality.json', 'w'), indent=1)
print('samples', total, 'districts', len(out['districts']))
print('quarantined', dict(q), 'total', sum(q.values()))
print('empty columns', empty_counts)
print('years 2024+2025', years.get(2024, 0) + years.get(2025, 0))
print('districts with zero assays', sum(1 for d in out['districts'].values() if not d['assayed']))
print('districts with >=30 assays', sum(1 for d in out['districts'].values() if d['assayed'] >= 30))
sets = collections.Counter(tuple(d['set']) for d in out['districts'].values() if d['assayed'])
print('assayed-set combinations:', sets.most_common())
