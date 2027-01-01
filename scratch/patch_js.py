#!/usr/bin/env python3
"""Replace a block of the app's own JavaScript inside src/editorial.py.

The js lives inside a single-quoted Python string there, so quotes and newlines
are escaped. This helper takes plain JavaScript, checks it appears exactly once
in the built src/appRuntime.ts, converts it to the escaped form and swaps it in.
Run: python3 scratch/patch_js.py <specfile.json>
"""
import json, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def escape(js):
    return js.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n')

def main(spec_path):
    spec = json.load(open(spec_path))
    app = open(os.path.join(ROOT, 'src/appRuntime.ts'), encoding='utf-8').read()
    ed = open(os.path.join(ROOT, 'src/editorial.py'), encoding='utf-8').read()
    for item in spec:
        old, new = item['old'], item['new']
        if app.count(old) != 1:
            raise SystemExit('old text appears %d times in appRuntime.ts: %r' % (app.count(old), old[:80]))
        esc_old, esc_new = escape(old), escape(new)
        if ed.count(esc_old) != 1:
            raise SystemExit('escaped old appears %d times in editorial.py: %r' % (ed.count(esc_old), old[:80]))
        ed = ed.replace(esc_old, esc_new)
        print('replaced:', old.split('\n')[0][:70])
    open(os.path.join(ROOT, 'src/editorial.py'), 'w', encoding='utf-8').write(ed)

if __name__ == '__main__':
    main(sys.argv[1])
