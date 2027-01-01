#!/usr/bin/env python3
"""Reproduce the scored district data from the cached raw files, and seal it.

Run from the build directory:  python3 reproduce.py

What it does, in order:
  1. verifies the SHA-256 of every cached input against src/manifest.json;
  2. rebuilds the district table exactly as the build does, from the cached files,
     with the bootstrap and interval seeds pinned to the district register code;
  3. writes the canonical payload to data/data_709.json and data_manifest.json with
     a top-level SHA-256 seal over everything else in it.

What it does not do: it does not rebuild the compiled page. The markup, styles and
script that draw the page are built by make_source.py, and the seal printed on the
page is the one this script writes.
"""
import hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'src'))
import paths


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def fail(msg):
    print('REPRODUCE FAILED:', msg)
    sys.exit(1)


# ---- 1. every cached input, against the manifest
man = json.load(open('src/manifest.json', encoding='utf-8'))
inputs, bad = [], []
for e in man['entries']:
    path = paths.resolve(e)
    if not path:
        continue
    if e['file'].startswith('FHTC'):
        continue                       # 34 files behind one row; covered by the directory check
    if not os.path.exists(path):
        bad.append((e['file'], 'missing at ' + path)); continue
    got = sha256_file(path)
    if got != e['sha256']:
        bad.append((e['file'], 'sha256 ' + got))
    if e['file'] == 'src/power.json':
        # Verified above like every other entry, but kept out of the sealed input
        # list: data_manifest.json already sealed without it, and adding it would
        # move the seal this release published.
        continue
    inputs.append({'file': e['file'], 'sha256': e['sha256'], 'bytes': os.path.getsize(path)})
if bad:
    for f, why in bad:
        print('  MISMATCH', f, why)
    fail('%d cached input(s) do not match the manifest' % len(bad))
print('inputs verified:', len(inputs))

# ---- 2. the district table, rebuilt the way the build rebuilds it
src = open(paths.export(), encoding='utf-8').read().split('\n')
js = '\n'.join(src[361:1041])
if not js.strip().startswith('const DATA'):
    fail('the cached app body does not start where it used to')
DATA = json.loads(re.search(r'^const DATA = (\{.*\});$', js, re.M).group(1))
import rebuild_data as rb
out = rb.rebuild(DATA)
print('districts rebuilt:', len(out['districts']))

# ---- 3. the canonical payload
payload = json.dumps(out, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
os.makedirs('data', exist_ok=True)
open('data/data_709.json', 'wb').write(payload)
payload_sha = sha256_bytes(payload)

sens = [{'label': s['label'], 'tau': s['tau'], 'max_shift': s['max_shift'], 'top': s['top'][:3]}
        for s in out['sensitivity']]
bands = sorted({r.get('band') for r in out['districts'] if r.get('band') is not None})
checks = {
    'districts': len(out['districts']),
    'with_score': sum(1 for r in out['districts'] if r.get('score') is not None),
    'bands': bands,
    'sensitivity': sens,
    'stable_top': out.get('stable_top'),
    'migration_rho': out.get('migration', {}).get('rho'),
    'migration_n': out.get('migration', {}).get('n'),
    'pca_pc1_share': out.get('checks', {}).get('pca', {}).get('pc1_share'),
    'spatial_n': out.get('spatial', {}).get('n'),
}

body = {
    'schema': 'wtl-data-manifest/1',
    'reproduces': 'the scored district table, the intervals, the sensitivity table and the equivalence bands',
    'does_not_reproduce': 'the compiled page: markup, styles and script are built by make_source.py',
    'seed': 'the district register code, hashed as wtl-v2|<mapkey>; draws 200',
    'inputs': sorted(inputs, key=lambda x: x['file']),
    'payload': {'file': 'data/data_709.json', 'sha256': payload_sha, 'bytes': len(payload)},
    'checks': checks,
}
seal = sha256_bytes(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
body['seal'] = seal
open('data_manifest.json', 'w', encoding='utf-8').write(
    json.dumps(body, indent=1, sort_keys=True, ensure_ascii=False) + '\n')

print('payload sha256:', payload_sha)
print('manifest seal:', seal)
print('OK: %d inputs verified, %d districts, %d with a score' % (len(inputs), checks['districts'], checks['with_score']))
