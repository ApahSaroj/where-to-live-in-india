#!/usr/bin/env python3
"""Renders src/map_paths.json the way renderMap() does, to check the border and
the new parent outlines with eyes rather than assertions. Scratch only."""
import json, math, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath

HERE = os.path.dirname(os.path.abspath(__file__))
mp = json.load(open(os.path.join(HERE, '..', 'src', 'map_paths.json')))
paths, kinds = mp['paths'], mp.get('kinds', {})
VB = mp['viewBox']

def to_path(d):
    verts, codes = [], []
    for seg in d.split('Z'):
        if not seg.strip():
            continue
        parts = [p for p in seg.replace('M', 'L').split('L') if p.strip()]
        for i, p in enumerate(parts):
            x, y = p.split()
            verts.append((float(x), float(y)))
            codes.append(MPath.MOVETO if i == 0 else MPath.LINETO)
        verts.append(verts[-1])
        codes.append(MPath.CLOSEPOLY)
    return MPath(verts, codes)

def draw(ax, keys, colour_map):
    for k in keys:
        ax.add_patch(PathPatch(to_path(paths[k]), facecolor=colour_map(k), edgecolor='#ffffff',
                               linewidth=0.2 if kinds.get(k) != 'parent' else 0.9,
                               linestyle='--' if kinds.get(k) == 'parent' else 'solid', zorder=2 if kinds.get(k) != 'parent' else 3))

data = json.loads(__import__('re').search(r'^const DATA = (\{.*\});$',
       open(os.path.join(HERE, '..', 'src', 'appRuntime.ts'), encoding='utf-8').read(), __import__('re').M).group(1))
keys_with_data = {str(d['mapkey']) for d in data['districts'] if d.get('mapkey') is not None}

def colour(k):
    if kinds.get(k) == 'parent':
        return 'none'
    if k not in keys_with_data:
        return '#f6d5c8'      # stands in for "no public survey coverage"
    return '#a8b9a0'

def frame(ax, xlim=None, ylim=None, title=''):
    ax.set_aspect('equal'); ax.set_xlim(xlim or (0, VB[2])); ax.set_ylim(ylim or (VB[3], 0))
    ax.axis('off'); ax.set_title(title, fontsize=9)

allkeys = list(paths)
# 1. the whole country
fig, ax = plt.subplots(figsize=(7, 7.9), dpi=150)
draw(ax, allkeys, colour); frame(ax, title='all %d polygons' % len(allkeys))
fig.tight_layout(); fig.savefig('/downloads/wtl-app/report/map_full.png'); plt.close(fig)

# 2. Jammu and Kashmir, Ladakh, and the two code-0 polygons
kx = [k for k in allkeys if k.startswith('X-')]
fig, ax = plt.subplots(figsize=(7, 5), dpi=150)
draw(ax, allkeys, colour); frame(ax, xlim=(130, 340), ylim=(250, 20), title='Jammu and Kashmir, Ladakh; the two code-0 polygons in orange')
for k in kx:
    d = paths[k]
    xs = [float(p.split()[0]) for seg in d.split('Z') if seg.strip() for p in seg.replace('M', 'L').split('L') if p.strip()]
    ys = [float(p.split()[1]) for seg in d.split('Z') if seg.strip() for p in seg.replace('M', 'L').split('L') if p.strip()]
    ax.annotate(k, (sum(xs) / len(xs), sum(ys) / len(ys)), fontsize=8, ha='center', color='#8a2b12', weight='bold')
fig.tight_layout(); fig.savefig('/downloads/wtl-app/report/map_jk.png'); plt.close(fig)

# 3. the two parent outlines
fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
draw(ax, allkeys, colour)
for k in kinds:
    d = paths[k]
    xs = [float(p.split()[0]) for seg in d.split('Z') if seg.strip() for p in seg.replace('M', 'L').split('L') if p.strip()]
    ys = [float(p.split()[1]) for seg in d.split('Z') if seg.strip() for p in seg.replace('M', 'L').split('L') if p.strip()]
    ax.annotate(k, (sum(xs) / len(xs), sum(ys) / len(ys)), fontsize=7, ha='center', color='#3a3a3a')
frame(ax, title='parent outlines (dashed) among their successors')
fig.tight_layout(); fig.savefig('/downloads/wtl-app/report/map_parents.png'); plt.close(fig)
print('wrote report/map_full.png, report/map_jk.png, report/map_parents.png')
print('polygons', len(allkeys), 'with data', len([k for k in allkeys if k in keys_with_data]),
      'uncovered', len([k for k in allkeys if k not in keys_with_data and not kinds.get(k)]), 'parents', len(kinds))
