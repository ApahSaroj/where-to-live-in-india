#!/usr/bin/env python3
"""Join the 784 parsed PGI-D rows to our 709-row frame and write src/pgid.json.

Rules, in this order, and nothing else:
  1. an exact name match to the app frame or the LGD register, where that name maps
     to exactly one LGD code;
  2. where the name maps to more than one code, the candidate whose state matches the
     row's state block;
  3. the explicit alias table in scratch/pgid_map.json, which also carries the state;
  4. the explicit rollup table for districts created after our frame and for Delhi's
     UDISE blocks;
  5. anything left is excluded and listed, never guessed.

A parent row's score is the unweighted mean of every PGI-D row that maps to it, its
own row included when PGI-D prints one, and the child spread is kept.
"""
import json, re, hashlib, collections

def norm(s):
    s = s.lower().replace('&', ' and ')
    s = re.sub(r'[^a-z ]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

app = json.load(open('scratch/app_frame.json'))            # [lgd, state, district]
app_by_lgd = {int(l): (st, dt) for l, st, dt in app if l is not None}
print('frame rows without an LGD code:', sum(1 for l, _, _ in app if l is None), [dt for l, _, dt in app if l is None])
reg = json.load(open('scratch/lgd_fixture.json'))['rows']
mp = json.load(open('scratch/pgid_map.json'))
rows = json.load(open('scratch/pgid_rows.json'))['rows']

idx = collections.defaultdict(set)
for lgd, st, dt in app:
    if lgd is not None: idx[norm(dt)].add(int(lgd))
for r in reg:
    idx[norm(r['name'])].add(int(r['lgd']))
STATE_OF = {}
for lgd, st, dt in app:
    if lgd is not None: STATE_OF[int(lgd)] = st
for r in reg: STATE_OF.setdefault(int(r['lgd']), r['state'].title())

alias = {norm(a['pgid']): a for a in mp['aliases']}
roll  = {norm(a['pgid']): a for a in mp['rollups']}
excl  = {norm(a['pgid']): a for a in mp['excluded']}

# pass 1: unique exact names carry the state block
for r in rows:
    c = idx.get(norm(r['district']), set())
    r['state'] = STATE_OF[list(c)[0]] if len(c) == 1 else None
    r['lgd'] = list(c)[0] if len(c) == 1 else None
    r['via'] = 'exact' if r['lgd'] else None
# pass 2: fill states from neighbours, then from the table
last = None
for r in rows:
    if r['state']: last = r['state']
    else: r['state'] = last
nxt = None
for r in reversed(rows):
    if r['state'] and r['district'] and (idx.get(norm(r['district'])) or norm(r['district']) in alias or norm(r['district']) in roll):
        nxt = r['state']
    elif r['state'] and r.get('lgd'): nxt = r['state']
for r in rows:
    if not r['state']:
        t = alias.get(norm(r['district'])) or roll.get(norm(r['district'])) or excl.get(norm(r['district']))
        r['state'] = t['state'] if t else nxt

# pass 3: resolve the rest
unresolved = []
for r in rows:
    n = norm(r['district'])
    c = idx.get(n, set())
    if r['lgd'] and r['lgd'] not in app_by_lgd and n in roll:
        t = roll[n]                       # a district the register knows but our frame lacks
        r['lgd'] = t.get('parent_lgd'); r['frame_name'] = t.get('frame_name')
        r['via'] = t['kind']; continue
    if r['lgd']: r['via'] = 'exact'; continue
    if len(c) > 1:                                  # same name in two states
        i = rows.index(r)
        near = [x['state'] for x in rows[max(0, i - 3):i] + rows[i + 1:i + 4] if x.get('state')]
        pick = [l for l in c if STATE_OF[l] in near] or [l for l in c if STATE_OF[l] == r['state']]
        if len(pick) == 1:
            r['lgd'] = pick[0]; r['state'] = STATE_OF[pick[0]]
            r['via'] = 'state-disambiguated'; continue
    if n in alias:
        r['lgd'] = alias[n]['lgd']; r['via'] = alias[n]['kind']; continue
    if n in roll:
        r['lgd'] = roll[n].get('parent_lgd'); r['frame_name'] = roll[n].get('frame_name')
        r['via'] = roll[n]['kind']; continue
    if n in excl:
        r['via'] = 'excluded'; unresolved.append(r); continue
    r['via'] = 'unresolved'; unresolved.append(r)

for r in rows:                      # rollups that target a frame row with no LGD code
    t = roll.get(norm(r['district']))
    if t and t.get('frame_name'):
        r['frame_name'] = t['frame_name']; r['via'] = t['kind']
print('rows', len(rows))
print('via:', collections.Counter(r['via'] for r in rows))
print('unresolved', len(unresolved), [r['district'] for r in unresolved])
held = [r for r in rows if r['lgd'] and r['lgd'] not in app_by_lgd]
print('rows whose district has no row in the frame (post-frame districts):', len(held))
import collections as _c
print('   by state:', dict(_c.Counter(r['state'] for r in held)))

# contiguity check on the state sequence
seen, prev, breaks = [], None, []
for r in rows:
    if r['state'] != prev:
        if r['state'] in seen: breaks.append((r['state'], r['district']))
        seen.append(r['state']); prev = r['state']
print('states', len(seen), '| re-entries', len(breaks), breaks[:4])

# roll up to the app frame
per = collections.defaultdict(list)
for r in rows:
    if r['lgd'] and r['lgd'] in app_by_lgd:
        per[r['lgd']].append(r)
out = {'meta': {
    'source': 'Ministry of Education, Department of School Education and Literacy, Performance Grading Index for Districts (PGI-D) 2025-26, Annexure-1',
    'document': 'PGI-D report for 2025-26, printed pages 15 to 34',
    'rows_parsed': len(rows),
    'rows_joined': sum(len(v) for v in per.values()),
    'districts_covered': len(per),
    'frame_rows': len(app),
    'categories_max': {'outcome': 290, 'ect': 90, 'ifse': 51, 'sscp': 35, 'dl': 50, 'gp': 84, 'overall': 600},
    'rule': 'a district score is the unweighted mean of every PGI-D row that maps to it; rolled-up children and blocks are listed with their own scores',
    'aliases': len(alias), 'rolled_up_rows': sum(1 for r in rows if r['via'] in ('child', 'block')),
    'held_out': [{'name': r['district'], 'state': r['state'], 'score': r['overall']}
                 for r in rows if r['lgd'] and r['lgd'] not in app_by_lgd and not r.get('frame_name')],
    'excluded': [{'name': r['district'], 'state': r['state'], 'reason': excl[norm(r['district'])]['reason']}
                 for r in rows if r['via'] == 'excluded'],
    'lo': 215, 'hi': 433,
   }, 'districts': {}}
by_name = collections.defaultdict(list)
for r in rows:
    if r.get('frame_name'): by_name[r['frame_name']].append(r)
for nm, rs in by_name.items():
    vals = [r['overall'] for r in rs]
    out['districts']['name:' + nm] = {
        'score': round(sum(vals) / len(vals), 2),
        'rows': [{'name': r['district'], 'score': r['overall'], 'via': r['via']} for r in rs],
        'min': min(vals), 'max': max(vals), 'n_rows': len(rs),
        'rolled_up': [r['district'] for r in rs]}
for lgd, rs in per.items():
    vals = [r['overall'] for r in rs]
    out['districts'][str(lgd)] = {
        'score': round(sum(vals) / len(vals), 2),
        'rows': [{'name': r['district'], 'score': r['overall'], 'grade': r['grade'] if 'grade' in r else None,
                  'via': r['via']} for r in rs],
        'min': min(vals), 'max': max(vals),
        'n_rows': len(rs),
        'rolled_up': [r['district'] for r in rs if r['via'] in ('child', 'block')],
    }
out['meta']['rows_joined'] = sum(len(v) for v in per.values()) + sum(len(v) for v in by_name.values())
out['meta']['held_out_count'] = len(out['meta']['held_out'])
out['meta']['districts_covered'] = len(out['districts'])
assert (out['meta']['rows_joined'] + out['meta']['held_out_count']
        + len(out['meta']['excluded'])) == out['meta']['rows_parsed'], 'row accounting does not balance'
json.dump(out, open('src/pgid.json', 'w'), indent=1)
json.dump(rows, open('scratch/pgid_joined.json', 'w'), indent=1)
for r in rows:
    if norm(r['district']) in ('raigarh', 'mumbai', 'mumbai ii', 'shahdara', 'jaintia hills'):
        print('  CHECK %-18s lgd=%s state=%s via=%s' % (r['district'], r.get('lgd'), r.get('state'), r.get('via')))
vals = sorted(r['overall'] for r in rows)
import statistics
def pct(p): return vals[int(p / 100 * (len(vals) - 1))]
print('overall distribution: min %d p2 %d p10 %d median %d p90 %d p98 %d max %d' % (
    vals[0], pct(2), pct(10), statistics.median(vals), pct(90), pct(98), vals[-1]))
print('districts covered', len(per) + len(by_name), 'of', len(app), '| rolled up', sum(1 for d in out['districts'].values() if d['rolled_up']))
missing = sorted((dt, st) for l, st, dt in app if (l is None or l not in per) and ('name:' + dt) not in out['districts'])
print('frame rows with no PGI-D score:', len(missing))
for dt, st in missing: print('   ', st, '|', dt)
print('rows not landing in the frame', len(rows) - sum(len(v) for v in per.values()))
