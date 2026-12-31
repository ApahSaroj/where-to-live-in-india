#!/usr/bin/env python3
"""Builds scratch/lgd_fixture.json from the LGD boundary parquet: LGD code, name,
state and the year_stat field that says when the boundary was last changed.
Read-only; nothing outside scratch/ is written."""
import json, os
import pyarrow.parquet as pq

t = pq.read_table('/downloads/LGD_Districts.parquet')
cols = {n: t.column(n).to_pylist() for n in ['dtname', 'stname', 'dist_lgd', 'state_lgd', 'year_stat']}
rows = []
for i in range(len(cols['dtname'])):
    rows.append({
        'name': cols['dtname'][i],
        'state': cols['stname'][i],
        'lgd': cols['dist_lgd'][i],
        'state_lgd': cols['state_lgd'][i],
        'year_stat': (cols['year_stat'][i] or '').strip(),
    })
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lgd_fixture.json')
json.dump({'source': '/downloads/LGD_Districts.parquet', 'count': len(rows), 'rows': rows}, open(out, 'w'))
print('wrote', out, 'rows', len(rows))
from collections import Counter
print('year_stat:', Counter(r['year_stat'] for r in rows).most_common())
