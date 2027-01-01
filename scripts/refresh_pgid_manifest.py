#!/usr/bin/env python3
"""Keep the two PGI-D manifest entries in step with the bytes on disk."""
import json, hashlib
m = json.load(open('src/manifest.json'))
for e in m['entries']:
    if e['file'] == 'pgid.pdf':
        b = open('/downloads/audit/pgid.pdf', 'rb').read()
    elif e['file'] == 'src/pgid.json':
        b = open('src/pgid.json', 'rb').read()
    else:
        continue
    e['bytes'] = len(b); e['sha256'] = hashlib.sha256(b).hexdigest()
json.dump(m, open('src/manifest.json', 'w'), indent=1)
for e in m['entries']:
    if e['file'] in ('pgid.pdf', 'src/pgid.json'):
        print(e['file'], e['bytes'], e['sha256'][:16])
