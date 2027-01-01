"""Write docs/main.js from src, so the published bundle is a build output.

The bundle has three parts:
  1. a head that carries the base64 markup blob and the decoder,
  2. the runtime, which is src/appRuntime.ts,
  3. src/main.tsx, which installs the error handler, decodes the markup into
     #root and calls bootApp().
Part 1 exists only in the bundle and is carried here as a constant taken from the
bundle as it stood at commit 152ca67. Part 3 was missing from src entirely and
was recovered from the same bundle into src/main.tsx.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))

HEAD = '''(() => {
  // src/appData.ts
  var APP_HTML_B64 = "%s";
  function decode(b64) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new TextDecoder("utf-8").decode(bytes);
  }

  // src/appRuntime.ts
'''

TAIL = '})();\n'


def build(out_path=None):
    data = open(os.path.join(ROOT, 'src', 'appData.ts'), encoding='utf-8').read()
    m = re.search(r"'([A-Za-z0-9+/=]{2000,})'", data)
    if not m:
        raise SystemExit('build_bundle: no markup blob in src/appData.ts')
    b64 = m.group(1)
    runtime = open(os.path.join(ROOT, 'src', 'appRuntime.ts'), encoding='utf-8').read()
    main = open(os.path.join(ROOT, 'src', 'main.tsx'), encoding='utf-8').read()
    body = HEAD % b64 + runtime.rstrip('\n') + '\n\n' + main.rstrip('\n') + '\n' + TAIL
    out_path = out_path or os.path.join(ROOT, 'docs', 'main.js')
    open(out_path, 'w', encoding='utf-8').write(body)
    return out_path


if __name__ == '__main__':
    p = build(sys.argv[1] if len(sys.argv) > 1 else None)
    print('wrote', p, os.path.getsize(p), 'bytes')
