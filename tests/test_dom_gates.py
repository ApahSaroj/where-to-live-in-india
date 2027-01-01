"""Gates 33-40 for generation 46. Run with the preview URL as argv[1].

33  no stale prose anywhere in the assembled page (closed folds included)
34  uncertainty anchor equals the answer anchor on the default load
35  uncertainty anchor equals the answer anchor under Bihar + all-eight
36  Mizoram + Air floor 80: no exception, no undefined/NaN, lede not stale
37  no chip text overflow at 1440, 1280, 1024 or 390
38  the map legend accounts for all 709 rows in all three settings
39  the data seal is unchanged
40  the 30 source gates still pass
"""
import base64, json, re, subprocess, sys, time
sys.path.insert(0, "/downloads/audit45")
from cdp import CDP

ROOT = "/downloads/wtl-app"
PREV = sys.argv[1] if len(sys.argv) > 1 else open("/tmp/prev46.txt").read().strip()
RESULTS = []


def gate(n, ok, detail=""):
    RESULTS.append((n, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + "gate %d %s" % (n, detail), flush=True)


def click_xy(c, x, y):
    c.cmd("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y, button="none")
    time.sleep(0.06)
    c.cmd("Input.dispatchMouseEvent", type="mousePressed", x=x, y=y, button="left", clickCount=1)
    c.cmd("Input.dispatchMouseEvent", type="mouseReleased", x=x, y=y, button="left", clickCount=1)


def rect(c, sel):
    return json.loads(c.ev("""(()=>{const e=document.querySelector(%s);if(!e)return '{"none":1}';
      e.scrollIntoView({block:'center'});const b=e.getBoundingClientRect();
      return JSON.stringify({vx:b.x,vy:b.y,w:b.width,h:b.height});})()""" % json.dumps(sel)))


def load(c, w=1440, h=900, mob=False):
    c.viewport(w, h, mobile=mob)
    c.goto(PREV)
    s = c.ev("(document.querySelector('iframe')||{}).src || ''")
    c.goto(s, settle=3.0)
    c.wait_for("document.querySelectorAll('#rowlist .row').length>0", 30, "rows")


def anchors(c):
    return json.loads(c.ev("""JSON.stringify({
      lede:(document.getElementById('uncertainty-lede').innerText.match(/Its anchor is ([^,]+), the district with the highest lower bound, at ([0-9.]+)/)||[]).slice(1),
      name:(document.querySelector('#result .a-name')||{}).innerText||'',
      span:((document.querySelector('#result .a-score span')||{}).innerText||'')})"""))


# ---------- 33 and 39: file-level ----------
html = base64.b64decode(re.search(r"export const APP_HTML_B64 =\n'([^']+)'", open(ROOT + "/src/appData.ts").read()).group(1)).decode("utf-8")
js = open(ROOT + "/src/appRuntime.ts").read()
page = html + js
forbidden = ["120 times", "seeded from the district name", "NFHS-5 women with 10", "schools NFHS-5",
             "Mumbai and Shahdara", "61 report rows", "seven dimensions", "No composite headline score",
             "Weights renormalise over the dimensions", "python3 build.py"]
hits = {f: page.count(f) for f in forbidden if page.count(f)}
gate(33, not hits, json.dumps(hits))

import hashlib
_man = json.load(open(ROOT + "/data_manifest.json"))
_body = {k: v for k, v in _man.items() if k != "seal"}
_got = hashlib.sha256(json.dumps(_body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
gate(39, _got == "c839ac9c929b411ebf9786c6835136d2e4b00f925f3f7197c40302d23b2ea069", "seal " + _got[:16])

c = CDP()
try:
    # ---------- 34 ----------
    load(c)
    a = anchors(c)
    lo = re.search(r"interval ([0-9.]+) to", a["span"] or "")
    gate(34, a["lede"] and a["lede"][0] == a["name"] == "Ernakulam" and a["lede"][1].rstrip(".") == (lo.group(1) if lo else ""),
         json.dumps(a["lede"]) + " vs result " + a["name"])

    # ---------- 35 ----------
    load(c)
    c.ev("""(()=>{const s=document.getElementById('state');s.value='Bihar';s.dispatchEvent(new Event('change',{bubbles:true}));})()""")
    time.sleep(1.2)
    r = rect(c, "#cov")
    click_xy(c, r["vx"] + r["w"] / 2, r["vy"] + r["h"] / 2)
    time.sleep(1.5)
    a = anchors(c)
    lo = re.search(r"interval ([0-9.]+) to", a["span"] or "")
    gate(35, a["lede"] and a["lede"][0] == a["name"] == "Patna" and a["lede"][1].rstrip(".") == (lo.group(1) if lo else ""),
         json.dumps(a["lede"]) + " vs result " + a["name"])

    # ---------- 36 ----------
    load(c)
    c.clear_events()
    c.ev("""(()=>{const s=document.getElementById('state');s.value='Mizoram';s.dispatchEvent(new Event('change',{bubbles:true}));})()""")
    time.sleep(1.0)
    c.ev("""(()=>{const f=document.getElementById('fdim');f.value='air';f.dispatchEvent(new Event('change',{bubbles:true}));})()""")
    time.sleep(0.6)
    r = rect(c, "#fval")
    click_xy(c, r["vx"] + r["w"] * 0.99, r["vy"] + r["h"] / 2)
    time.sleep(1.8)
    c.drain()
    exc = len([m for m in c.events if m.get("method") == "Runtime.exceptionThrown"])
    st = json.loads(c.ev("""JSON.stringify({undef:(document.body.innerText.match(/NaN|undefined/g)||[]).length,
        lede:document.getElementById('uncertainty-lede').innerText.slice(0,90),
        pre:document.querySelectorAll('pre').length,
        answer:(document.querySelector('#result .a-name')||{}).innerText||''})"""))
    gate(36, exc == 0 and st["undef"] == 0 and st["pre"] == 0 and "No district survives" in st["lede"],
         "exceptions=%d undefined=%d pre=%d lede=%r" % (exc, st["undef"], st["pre"], st["lede"][:60]))

    # ---------- 37 ----------
    worst = {}
    for w, h, mob in [(1440, 900, False), (1280, 800, False), (1024, 768, False), (390, 844, True)]:
        load(c, w, h, mob)
        c.ev("document.getElementById('allsum').parentElement.open=true; 1")
        time.sleep(0.9)
        worst[w] = json.loads(c.ev("""(()=>{const rows=Array.from(document.querySelectorAll('#rowlist .row'));let bad=0;
          rows.forEach(r=>{if(Array.from(r.querySelectorAll('.chip')).some(ch=>ch.scrollWidth>ch.clientWidth+1))bad++;});
          return JSON.stringify({rows:rows.length,bad:bad});})()"""))
    gate(37, all(v["bad"] == 0 and v["rows"] > 0 for v in worst.values()), json.dumps(worst))

    # ---------- 38 ----------
    def legend(c):
        return json.loads(c.ev("""(()=>{const t=document.getElementById('maplegend').innerText.replace(/\\n/g,' ');
          const m=t.match(/(\\d+) districts shaded.*?(\\d+) have no score.*?(\\d+) (?:is|are) drawn as.*?(\\d+) have no polygon/);
          return JSON.stringify({sum:m?[+m[1],+m[2],+m[3],+m[4]].reduce((a,b)=>a+b,0):null});})()"""))
    sums = {}
    load(c); sums["default"] = legend(c)["sum"]
    load(c)
    c.ev("document.getElementById('allsum').parentElement.open=true; 1")
    r = rect(c, "#cov"); click_xy(c, r["vx"] + r["w"] / 2, r["vy"] + r["h"] / 2); time.sleep(1.5)
    sums["all_eight"] = legend(c)["sum"]
    for dim in ("air", "water"):
        load(c)
        c.ev("""(()=>{const f=document.getElementById('fdim');f.value='%s';f.dispatchEvent(new Event('change',{bubbles:true}));})()""" % dim)
        time.sleep(0.6)
        r = rect(c, "#fval"); click_xy(c, r["vx"] + r["w"] * 0.99, r["vy"] + r["h"] / 2); time.sleep(1.6)
        sums[dim + "_80"] = legend(c)["sum"]
    gate(38, all(v == 709 for v in sums.values()), json.dumps(sums))
finally:
    c.close()

# ---------- 40 ----------
out = subprocess.run(["node", "tests/test_pmo_audit_gates.js"], cwd=ROOT, capture_output=True, text=True).stdout
m = re.search(r"(\d+) of (\d+) checks pass", out)
gate(40, bool(m) and m.group(1) == m.group(2), m.group(0) if m else out[-120:])

bad = [n for n, ok, _ in RESULTS if not ok]
print("\n%d of %d gates pass" % (len(RESULTS) - len(bad), len(RESULTS)))
sys.exit(1 if bad else 0)
