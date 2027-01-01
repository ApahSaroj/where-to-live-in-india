import pyarrow.parquet as pq, shapely.wkb as swkb, json, math, sys, re
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union
TOL=float(sys.argv[1]) if len(sys.argv)>1 else 0.012
t=pq.read_table('/downloads/LGD_Districts.parquet')
geoms=t.column('geometry').to_pylist(); lgds=t.column('dist_lgd').to_pylist()
names=t.column('dtname').to_pylist(); stcodes=t.column('state_lgd').to_pylist()

def slug(s):
    return re.sub(r'[^a-z0-9]+','-',str(s).lower()).strip('-')

# Every row gets its own key. A register code is used where it is a real code;
# rows that carry 0 (the two Pakistan-administered districts) get a stable
# identifier built from the state code and the name, so no row can overwrite
# another. Before this, both code-0 rows landed on key "0" and Muzaffarabad was
# silently dropped from the map.
shapes={}
keys={}
for g,l,n,sc in zip(geoms,lgds,names,stcodes):
    if g is None or l is None: continue
    try: geom=swkb.loads(g)
    except Exception: continue
    if geom.is_empty: continue
    key = str(int(l)) if int(l)>0 else 'X-%s-%s' % (sc, slug(n))
    if key in shapes:
        key = key + '-' + slug(n)
    shapes[key]=geom.simplify(TOL, preserve_topology=True)
    keys[key]={'name':n,'lgd':int(l)}

# Undivided parents: the register holds only the successor districts, so the
# parent's outline is the union of its children. These are drawn as an outline,
# never filled, and they carry no score of their own.
PARENTS=[('PARENT-522-686',[522,686]),('PARENT-275-657',[275,657])]
kinds={}
for pkey,children in PARENTS:
    parts=[shapes[str(c)] for c in children if str(c) in shapes]
    if len(parts)!=len(children):
        raise SystemExit('parent %s: missing child geometry' % pkey)
    shapes[pkey]=unary_union(parts).simplify(TOL, preserve_topology=True)
    kinds[pkey]='parent'

LAT0=22.0; K=math.cos(math.radians(LAT0))
def proj(lon,lat): return (lon*K, -lat)
xs=[];ys=[]
pts={}
for l,g in shapes.items():
    polys=list(g.geoms) if isinstance(g,MultiPolygon) else [g]
    keep=[p for p in polys if p.area>=0.004] or polys
    rings=[]
    for p in keep:
        for ring in [p.exterior]+list(p.interiors):
            c=[proj(x,y) for x,y in ring.coords]
            rings.append(c)
            for x,y in c: xs.append(x); ys.append(y)
    pts[l]=rings
minx,maxx=min(xs),max(xs); miny,maxy=min(ys),max(ys)
W=1000.0; H=W*(maxy-miny)/(maxx-minx)
sc=W/(maxx-minx)
def fmt(v): return ('%.1f'%v).rstrip('0').rstrip('.')
paths={}
for l,rings in pts.items():
    d=[]
    for c in rings:
        seg=[]
        for i,(x,y) in enumerate(c):
            X=fmt((x-minx)*sc); Y=fmt((y-miny)*sc)
            seg.append(('M' if i==0 else 'L')+X+' '+Y)
        d.append(''.join(seg)+'Z')
    paths[l]=''.join(d)
json.dump({'viewBox':[0,0,round(W,1),round(H,1)],'tol':TOL,'kinds':kinds,'paths':paths},
          open('src/map_paths.json','w'), separators=(',',':'))
import os
print('keys', len(paths), 'of which parent outlines', len(kinds), 'bytes', os.path.getsize('src/map_paths.json'), 'viewBox', round(W), round(H))
