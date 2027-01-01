#!/usr/bin/env python3
"""Assign a state to each parsed PGI-D row, and verify the result two independent ways.

The PDF prints state labels in a narrow left column, centred on each block, but a
centring recursion drifts after a few blocks, so it is used only as a check. The
assignment itself comes from the LGD register: each district name is looked up in the
register, which carries its state. Rows whose name is not in the register (new
districts, renames) inherit the state of their neighbours, which is sound because the
report prints one contiguous block per state. The result must then satisfy three
checks: every state forms exactly one block, every block contains its printed label,
and no row is left unassigned.
"""
import json, re, collections

def norm(s):
    s = s.lower().replace('&', ' and ')
    s = re.sub(r'[^a-z ]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

reg = json.load(open('scratch/lgd_fixture.json'))['rows']
by_name = collections.defaultdict(set)
for r in reg:
    by_name[norm(r['name'])].add(r['state'])
STATE_TITLE = {s.upper(): s for s in {r['state'] for r in reg}}

d = json.load(open('scratch/pgid_rows.json'))
rows, labels = d['rows'], d['labels']

for r in rows:
    cands = by_name.get(norm(r['district']), set())
    r['reg_states'] = sorted(cands)
    r['state'] = cands.pop() if len(cands) == 1 else None

# monotone inheritance for rows whose name is not in the register
changed = True
while changed:
    changed = False
    for i, r in enumerate(rows):
        if r['state']: continue
        prev = next((rows[j]['state'] for j in range(i - 1, -1, -1) if rows[j]['state']), None)
        nxt = next((rows[j]['state'] for j in range(i + 1, len(rows)) if rows[j]['state']), None)
        if prev and prev == nxt:
            r['state'] = prev; changed = True
        elif prev and not nxt:
            r['state'] = prev; changed = True
        elif nxt and not prev:
            r['state'] = nxt; changed = True

unassigned = [r for r in rows if not r['state']]
print('rows', len(rows), '| unassigned', len(unassigned))
for r in unassigned: print('   UNASSIGNED', r['page'], r['district'])

# check 1: one contiguous block per state
seen, prev_state, breaks = [], None, []
for r in rows:
    if r['state'] != prev_state:
        if r['state'] in seen: breaks.append((r['state'], r['district']))
        seen.append(r['state']); prev_state = r['state']
print('states', len(seen), '| non-contiguous re-entries', len(breaks), breaks[:5])

# check 2: each block contains its printed label's y
bounds = collections.OrderedDict()
for i, r in enumerate(rows):
    bounds.setdefault(r['state'], [i, i])
    bounds[r['state']][1] = i
lab_by_state = {l['state']: l for l in labels}
misses = []
for st, (a, b) in bounds.items():
    l = lab_by_state.get(st)
    if not l:
        misses.append((st, 'no printed label')); continue
    first, last = rows[a], rows[b]
    if not (first['page'] <= l['page'] <= last['page']):
        misses.append((st, 'label page outside block', l['page'], first['page'], last['page']))
    elif first['page'] == last['page'] and not (first['y'] - 12 <= l['y'] <= last['y'] + 2):
        misses.append((st, 'label y outside block', l['y'], first['y'], last['y']))
print('label checks failed', len(misses), misses[:6])
print('block sizes', {st[:18]: b - a + 1 for st, (a, b) in bounds.items()})
json.dump(d, open('scratch/pgid_rows.json', 'w'), indent=1)
