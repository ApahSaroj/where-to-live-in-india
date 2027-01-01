import hashlib, json, os, glob, datetime
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda: f.read(1<<20), b''): h.update(b)
    return h.hexdigest()
def mt(p): return datetime.date.fromtimestamp(os.path.getmtime(p)).isoformat()
entries=[]
def add(path, publisher, retrieved, note=''):
    if not os.path.exists(path): return
    entries.append({'file':os.path.basename(path),'path':path,'publisher':publisher,
                    'retrieved':retrieved,'bytes':os.path.getsize(path),'sha256':sha(path),'note':note})
add('/downloads/cgwb2025.pdf','Central Ground Water Board, National Compilation on Dynamic Ground Water Resources of India 2025', mt('/downloads/cgwb2025.pdf'),'Stage of extraction, Annexure II')
add('/downloads/gw_quality_by_code.csv','Derived from the National Water Data Portal CGWB water-quality collection (62 state files)', mt('/downloads/gw_quality_by_code.csv'),'Per-district sample counts and exceedance shares')
add('/downloads/LGD_Districts.parquet','Local Government Directory district boundaries, published by ramSeraph, CC0, attribute Datameet', mt('/downloads/LGD_Districts.parquet'),'District polygons, simplified for the map')
jjm=sorted(glob.glob('/downloads/jjm/FHTC*.pdf'))
if jjm:
    h=hashlib.sha256()
    for p in jjm: h.update(sha(p).encode())
    entries.append({'file':'FHTC state reports (%d files)'%len(jjm),'path':'/downloads/jjm/','publisher':'Department of Drinking Water and Sanitation, Ministry of Jal Shakti, Jal Jeevan Mission',
                    'retrieved':mt(jjm[0]),'bytes':sum(os.path.getsize(p) for p in jjm),'sha256':h.hexdigest(),'note':'Combined hash over the sorted per-file hashes'})
add('/downloads/where-to-live-d65cb912.html',"The user's own build of the app", mt('/downloads/where-to-live-d65cb912.html'),'Base markup and script')
for f,note in [('src/water.json','Derived from cgwb2025.pdf'),('src/water_quality.json','Derived from gw_quality_by_code.csv'),
               ('src/jjm_tap.json','Derived from the FHTC state reports'),('src/lgd_codes.json','District to LGD code match'),
               ('src/lgd_neighbours.json','Adjacency from the LGD boundaries'),('src/map_paths.json','Simplified polygons')]:
    p=os.path.join('/downloads/wtl-app',f)
    if os.path.exists(p): entries.append({'file':f,'path':p,'publisher':'Derived in this build','retrieved':mt(p),'bytes':os.path.getsize(p),'sha256':sha(p),'note':note})
json.dump({'generated':datetime.datetime.now().isoformat(timespec='seconds'),'entries':entries}, open('/downloads/wtl-app/src/manifest.json','w'), indent=1)
print('manifest entries', len(entries))
