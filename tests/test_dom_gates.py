"""Gates 33-40 for generation 46. Run with the preview URL as argv[1].

33  no stale prose anywhere in the assembled page (closed folds included)
34  uncertainty anchor equals the answer anchor on the default load
35  uncertainty anchor equals the answer anchor under Bihar + all-eight
36  Mizoram + Air floor 80: no exception, no undefined/NaN, lede not stale
37  no chip text overflow at 1440, 1280, 1024 or 390
38  the map legend accounts for all 707 active districts in all three settings
39  the data seal is unchanged
40  the 30 source gates still pass
"""
import base64, json, re, subprocess, sys, time
sys.path.insert(0, "/downloads/audit45")
from cdp import CDP

ROOT = "/downloads/wtl-app"
PREV = sys.argv[1] if len(sys.argv) > 1 else open("/tmp/prev46.txt").read().strip()
ONLY = set(int(x) for x in sys.argv[2].split(",")) if len(sys.argv) > 2 else None

def want(n):
    return ONLY is None or n in ONLY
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
             "python3 build.py"]
hits = {f: page.count(f) for f in forbidden if page.count(f)}
if want(33): gate(33, not hits, json.dumps(hits))

import hashlib
_man = json.load(open(ROOT + "/data_manifest.json"))
_body = {k: v for k, v in _man.items() if k != "seal"}
_got = hashlib.sha256(json.dumps(_body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
_stored = _man.get("seal", "")
_footer = re.search(r"Data seal <code>([0-9a-f]{64})</code>", html)
if want(39): gate(39, _got == _stored and bool(_footer) and _footer.group(1) == _stored, "recomputed %s stored %s footer %s" % (_got[:16], _stored[:16], (_footer.group(1)[:16] if _footer else "none")))

c = CDP()
try:
    # ---------- 34 ----------
    load(c)
    a = anchors(c)
    lo = re.search(r"interval ([0-9.]+) to", a["span"] or "")
    if want(34): gate(34, a["lede"] and a["lede"][0] == a["name"] == "Ernakulam" and a["lede"][1].rstrip(".") == (lo.group(1) if lo else ""),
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
    if want(35): gate(35, a["lede"] and a["lede"][0] == a["name"] == "Patna" and a["lede"][1].rstrip(".") == (lo.group(1) if lo else ""),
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
    if want(36): gate(36, exc == 0 and st["undef"] == 0 and st["pre"] == 0 and "No district survives" in st["lede"],
         "exceptions=%d undefined=%d pre=%d lede=%r" % (exc, st["undef"], st["pre"], st["lede"][:60]))

    # ---------- 37 ----------
    CHECK = """(()=>{function R(e){const b=e.getBoundingClientRect();return {l:b.left,t:b.top,r:b.right,b:b.bottom};}
      function hit(a,b){return a.l < b.r-1 && b.l < a.r-1 && a.t < b.b-1 && b.t < a.b-1;}
      const rows=Array.from(document.querySelectorAll('#rowlist .row'));let badRows=0, worst='';
      rows.forEach((row,ri)=>{
        const chips=Array.from(row.querySelectorAll('.chip'));
        const inner=Array.from(row.querySelectorAll('.chip .k,.chip .v,.chip .b'));
        let bad=false, why='';
        for(let i=0;i<chips.length;i++)for(let j=i+1;j<chips.length;j++){
          if(hit(R(chips[i]),R(chips[j]))){bad=true;why='chip '+i+' x chip '+j;}
        }
        for(let i=0;i<inner.length;i++){
          const owner=inner[i].closest('.chip'); const box=R(owner); const r=R(inner[i]);
          if(r.l < box.l-1 || r.r > box.r+1){bad=true;why=why||('overflow out of chip: '+inner[i].className);}
          for(let j=i+1;j<inner.length;j++){
            if(inner[i].closest('.chip')===inner[j].closest('.chip'))continue;
            if(hit(r,R(inner[j]))){bad=true;why=why||('text '+inner[i].className+' x '+inner[j].className);}
          }
        }
        if(bad){badRows++; if(!worst) worst='row '+ri+' '+row.querySelector('.place').textContent.trim()+': '+why;}
      });
      return JSON.stringify({rows:rows.length,bad:badRows,worst:worst});})()"""
    worst = {}
    if want(37):
        for w, h, mob in [(1440, 900, False), (1280, 800, False), (1024, 768, False), (390, 844, True)]:
            load(c, w, h, mob)
            c.ev("document.getElementById('allsum').parentElement.open=true; 1")
            time.sleep(0.9)
            worst[w] = json.loads(c.ev(CHECK))
        # the Aizawl row on its own, at 1440
        load(c)
        c.ev("""(()=>{const s=document.getElementById('state');s.value='Mizoram';s.dispatchEvent(new Event('change',{bubbles:true}));})()""")
        time.sleep(1.2)
        c.ev("document.getElementById('allsum').parentElement.open=true; 1")
        time.sleep(0.9)
        aiz = json.loads(c.ev("""(()=>{const row=Array.from(document.querySelectorAll('#rowlist .row')).filter(r=>r.querySelector('.place').textContent.trim().startsWith('Aizawl'))[0];
          if(!row) return '{"rows":0,"bad":1,"worst":"Aizawl row not found"}';
          const chips=Array.from(row.querySelectorAll('.chip'));const inner=Array.from(row.querySelectorAll('.chip .k,.chip .v,.chip .b'));
          function R(e){const b=e.getBoundingClientRect();return {l:b.left,t:b.top,r:b.right,b:b.bottom};}
          function hit(a,b){return a.l < b.r-1 && b.l < a.r-1 && a.t < b.b-1 && b.t < a.b-1;}
          let bad=0,why='';
          for(let i=0;i<chips.length;i++)for(let j=i+1;j<chips.length;j++){if(hit(R(chips[i]),R(chips[j]))){bad++;why='chip x chip';}}
          for(let i=0;i<inner.length;i++){const box=R(inner[i].closest('.chip')),r=R(inner[i]);
            if(r.l<box.l-1||r.r>box.r+1){bad++;why=why||('overflow: '+inner[i].className);}
            for(let j=i+1;j<inner.length;j++){if(inner[i].closest('.chip')===inner[j].closest('.chip'))continue;if(hit(r,R(inner[j]))){bad++;why=why||('text x text: '+inner[i].className);}}}
          return JSON.stringify({rows:1,bad:bad,worst:why,chips:chips.length});})()"""))
        ok37 = all(v["bad"] == 0 and v["rows"] > 0 for v in worst.values()) and aiz["bad"] == 0
    if want(37): gate(37, ok37, json.dumps(worst) + " aizawl=" + json.dumps(aiz))

    # ---------- 38 ----------
    # Parts accounting AND the printed total AND the exact all-eight count.
    # A null for shaded, pale or printed fails the gate; it is never read as zero.
    def legend(c):
        return json.loads(c.ev("""(()=>{const t=document.getElementById('maplegend').innerText.replace(/\\n/g,' ');
          const mShaded=t.match(/(\\d+)\\s+districts shaded in bands/);
          const mPale=t.match(/(\\d+)\\s+districts stay pale/);
          const mNoPoly=t.match(/(\\d+)\\s+lack a boundary polygon/);
          const mTotal=t.match(/Total active frame:\\s*(\\d+)\\s*districts/);
          const shaded=mShaded?+mShaded[1]:null;
          const pale=mPale?+mPale[1]:null;
          const nopoly=mNoPoly?+mNoPoly[1]:0;
          const printed=mTotal?+mTotal[1]:null;
          const partsSum=(shaded!==null&&pale!==null)?(shaded+pale+nopoly):null;
          return JSON.stringify({shaded:shaded,pale:pale,nopoly:nopoly,printed:printed,partsSum:partsSum,
            sum:(partsSum!==null&&printed!==null&&partsSum===printed)?partsSum:null});})()"""))
    rec = {}; toggled = {}; hit = ""
    if want(38):
        load(c); rec["default"] = legend(c)
        load(c)
        c.ev("document.getElementById('allsum').parentElement.open=true; 1")
        time.sleep(0.9)
        r = rect(c, "#cov")
        hit = c.ev("""(()=>{const e=document.elementFromPoint(%f,%f);return e?e.tagName+'#'+e.id:'';})()""" % (r["vx"] + r["w"] / 2, r["vy"] + r["h"] / 2))
        click_xy(c, r["vx"] + r["w"] / 2, r["vy"] + r["h"] / 2); time.sleep(1.5)
        rec["all_eight"] = legend(c)
        toggled["all_eight"] = bool(json.loads(c.ev("JSON.stringify({checked:document.getElementById('cov').checked})"))["checked"]) and hit == "INPUT#cov"
        for dim in ("air", "water"):
            load(c)
            c.ev("""(()=>{const f=document.getElementById('fdim');f.value='%s';f.dispatchEvent(new Event('change',{bubbles:true}));})()""" % dim)
            time.sleep(0.6)
            r = rect(c, "#fval"); click_xy(c, r["vx"] + r["w"] * 0.99, r["vy"] + r["h"] / 2); time.sleep(1.6)
            rec[dim + "_80"] = legend(c)
    def parts_ok(v):
        return (v is not None and v.get("shaded") is not None and v.get("pale") is not None
                and v.get("printed") is not None
                and v["shaded"] + v["pale"] + v["nopoly"] == 707
                and v["shaded"] + v["pale"] + v["nopoly"] == v["printed"])
    ok38 = (len(rec) == 4 and all(parts_ok(v) for v in rec.values())
            and rec["default"]["shaded"] == 638
            and rec["all_eight"]["shaded"] == 77
            and toggled["all_eight"]
            and hit == "INPUT#cov")
    if want(38):
        gate(38, ok38, json.dumps(rec) + " toggled=" + json.dumps(toggled) + " hit=" + hit)
finally:
    c.close()

# ---------- 40 ----------
out = subprocess.run(["node", "tests/test_pmo_audit_gates.js"], cwd=ROOT, capture_output=True, text=True).stdout
m = re.search(r"(\d+) of (\d+) checks pass", out)
if want(40): gate(40, bool(m) and m.group(1) == m.group(2), m.group(0) if m else out[-120:])

bad = [n for n, ok, _ in RESULTS if not ok]
print("\n%d of %d gates pass" % (len(RESULTS) - len(bad), len(RESULTS)))
sys.exit(1 if bad else 0)
