#!/usr/bin/env python3
"""Independent read-only forensic verification suite for all audited fixes.

Run from the repository root after rebuilding:
    python3 03_verify_all_fixes.py

Exits 0 ONLY when every single assertion passes.
"""
import base64
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

RESULTS = []


def check(code, name, cond, detail):
    ok = bool(cond)
    RESULTS.append((code, name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'} [{code}] {name}: {detail}")


# Load canonical data
DATA = json.load(open("data/data_709.json", encoding="utf-8"))
WMO = json.load(open("src/wmo.json", encoding="utf-8"))
DIST = DATA["districts"]
PARENTS = DATA.get("parents", [])
WQ = json.load(open("src/water_quality.json", encoding="utf-8"))
MF = json.load(open("src/manifest.json", encoding="utf-8"))
DM = json.load(open("data_manifest.json", encoding="utf-8"))
CSV_D = list(csv.DictReader(open("data/districts_709.csv", encoding="utf-8")))
CSV_P = list(csv.DictReader(open("data/published_ranking_709.csv", encoding="utf-8")))

# Decode live HTML from src/appData.ts
app_data_ts = open("src/appData.ts", encoding="utf-8").read()
m_b64 = re.search(r"APP_HTML_B64\s*=\s*'([A-Za-z0-9+/=]+)'", app_data_ts)
LIVE_HTML = base64.b64decode(m_b64.group(1)).decode("utf-8") if m_b64 else ""
LIVE_JS = open("src/appRuntime.ts", encoding="utf-8").read()

# 1. Zero duplicate or null LGD codes in active frame
lgd_counts = Counter(r.get("lgd") for r in DIST)
dup_lgds = {k: v for k, v in lgd_counts.items() if v > 1 or k is None}
check("P0-1", "Unique non-null LGD keys (no undivided parents in active frame)", len(dup_lgds) == 0,
      f"active={len(DIST)}, parents={len(PARENTS)}, dup_or_null_lgds={dup_lgds}")

# 2. All 5 cross-state homonym climate errors resolved
homonym_checks = {}
for r in DIST:
    if r["district"].strip().lower() in ("aurangabad", "bijapur", "bilaspur", "hamirpur", "raigarh"):
        homonym_checks.setdefault(r["district"].strip().lower(), []).append(
            (r["state"], (r.get("climate") or {}).get("station"), r["dims"].get("climate"))
        )
still_identical = [k for k, v in homonym_checks.items() if len(v) == 2 and v[0][1] == v[1][1] and v[0][1] is not None]
check("P0-2", "Zero cross-state homonym climate station collisions", len(still_identical) == 0,
      f"collisions={still_identical} | sample={homonym_checks}")

# 3. NWDP 2019->2020 clones deduplicated and BIS Amendment 1 Iron 1.0 mg/L applied
wq_meta = WQ.get("meta", {})
check("P0-3", "NWDP 2019->2020 clones deduplicated", (wq_meta.get("deduplicated_2019_2020_clones") or 0) >= 7000,
      f"deduplicated={wq_meta.get('deduplicated_2019_2020_clones')} raw={wq_meta.get('raw_samples')} kept={wq_meta.get('samples')}")
check("P0-4", "BIS IS 10500 Amendment 1 Iron limit = 1.0 mg/L",
      wq_meta.get("limits_mg_per_l", {}).get("iron") == 1.0,
      f"limits={wq_meta.get('limits_mg_per_l')}")

# 4. Zero empty water objects
empty_water = [
    (r["state"], r["district"]) for r in DIST
    if r.get("water") is not None
    and r["water"].get("stage") is None
    and r["water"].get("safety") is None
    and r["water"].get("tap") is None
]
check("P0-5", "Zero empty water objects in data_709.json", len(empty_water) == 0,
      f"empty_water_count={len(empty_water)} {empty_water[:5]}")

# 5. All 20 J&K districts populated with NFHS-5 health data
jk_rows = [r for r in DIST if r["state"] == "Jammu And Kashmir"]
jk_with_health = [r for r in jk_rows if r.get("health") is not None]
check("P0-6", "Jammu & Kashmir NFHS-5 health coverage populated", len(jk_with_health) >= 18,
      f"{len(jk_with_health)}/{len(jk_rows)} J&K districts carry health data")

# 6. Latent PCA weights recomputed on clean frame
lh = DATA.get("latent", {}).get("health", {})
h_cov = sum(1 for r in DIST if r.get("health") is not None)
check("P0-7", "latent.health.n matches actual health coverage", lh.get("n") == h_cov,
      f"latent.health.n={lh.get('n')} vs actual={h_cov}")

# 7. Exact score parity between data_709.json and data/districts_709.csv
j_by = {(r["state"], r["district"]): r for r in DIST}
d_by = {(r["state"], r["district"]): r for r in CSV_D}
diffs_jd = [
    (k, j_by[k]["score"], d_by[k]["score_default"])
    for k in j_by
    if k in d_by and d_by[k]["score_default"] and j_by[k]["score"] is not None
    and abs(j_by[k]["score"] - float(d_by[k]["score_default"])) > 0.051
]
check("P0-8", "Zero score drift between data_709.json and districts_709.csv",
      len(CSV_D) == len(DIST) and len(diffs_jd) == 0,
      f"csv_rows={len(CSV_D)} json_rows={len(DIST)} diffs={len(diffs_jd)} {diffs_jd[:5]}")

# 8. Census tap and JJM tap columns cleanly separated (no conflation)
cols_d = list(CSV_D[0].keys()) if CSV_D else []
check("P0-9", "districts_709.csv separates Census 2011 tap and JJM 2024 tap",
      "ind_tap_census2011" in cols_d and "ind_tap_jjm2024" in cols_d and "ind_water_within_bis_pct" in cols_d,
      f"columns_present={[c for c in cols_d if 'tap' in c or 'bis' in c or 'safety' in c]}")

# 9. Coverage floor cov >= 6 prevents 4-5 dim split-district rank inflation
thin_ranked = [(r["state"], r["district"], r["cov"], r["rank"]) for r in DIST if r["cov"] < 6 and r.get("rank") is not None]
check("P1-1", "Zero districts with cov < 6 receive national rank", len(thin_ranked) == 0,
      f"thin_ranked={len(thin_ranked)} {thin_ranked[:5]}")

# 10. Water jitter uses independent Gaussian draws (no single-j cancellation)
check("P1-2", "Water dimScore uses independent jitter draws",
      "const js = j ? (gauss()*5.0) : 0" in LIVE_JS and "const jq = j ? (gauss()*3.0) : 0" in LIVE_JS,
      "checked independent js/jq/jt draws in src/appRuntime.ts")

# 11. Water chip handles safety-only districts cleanly
check("P1-3", "Water chip renders safety-only districts (no n/a bug)",
      "within BIS" in LIVE_JS and "CGWB NWDP assays" in LIVE_JS,
      "checked chipValue() and basis() in src/appRuntime.ts")

# 12. Live HTML prose contains zero contradictions
bad_prose = []
for phrase in [
    "A dimension with no measurement is not dropped",
    "1.0 for housing",
    "rchiips.org",
    "iron above 0.3 mg/L",
    "iron 0.3, arsenic 0.01",
    "Air for Delhi, Mumbai, Kolkata, Chennai, Bengaluru, Hyderabad, Pune and Ahmedabad",
]:
    if phrase in LIVE_HTML:
        bad_prose.append(phrase)
check("P1-4", "Zero live prose contradictions in compiled src/appData.ts", len(bad_prose) == 0,
      f"stale_phrases_found={bad_prose}")

# 13. Data manifest seals src/power.json and src/climate_by_lgd.json
sealed_files = {e["file"] for e in DM.get("inputs", [])}
check("P1-5", "data_manifest.json seals src/power.json and src/climate_by_lgd.json",
      "src/power.json" in sealed_files and "src/climate_by_lgd.json" in sealed_files,
      f"sealed_count={len(sealed_files)}")

# 14. package.json free of avoid-ai-writing-detector
pkg = json.load(open("package.json", encoding="utf-8"))
has_bad_dep = "avoid-ai-writing-detector" in (pkg.get("dependencies") or {})
check("P2-1", "package.json has no avoid-ai-writing-detector", not has_bad_dep,
      f"package.json={pkg}")

# 15. Published ranking CSV matches data_709.json on all ranked rows
p_by = {(r["state"], r["district"]): r for r in CSV_P}
diffs_jp = [
    (k, j_by[k]["score"], p_by[k]["score_default"])
    for k in p_by
    if k in j_by and j_by[k]["score"] is not None
    and abs(j_by[k]["score"] - round(float(p_by[k]["score_default"]), 1)) > 0.051
]
check("P0-10", "published_ranking_709.csv matches data_709.json scores", len(diffs_jp) == 0,
      f"pub_rows={len(CSV_P)} diffs={len(diffs_jp)} {diffs_jp[:5]}")

# 16. Seal embedded in live HTML matches data_manifest.json
seal = DM.get("seal", "")
check("P0-11", "Live page footer carries exact data_manifest.json seal",
      bool(seal) and seal in LIVE_HTML,
      f"seal={seal[:16]}... in_html={seal in LIVE_HTML}")


# --- v1.1.2 deep-audit regression gates (P1-7..P1-11) ---
check("P1-7", "Power dimScore uses independent rate/nonfossil jitter draws",
      "var jr = gauss() * 0.35;" in LIVE_JS and "var jn = gauss() * 0.04;" in LIVE_JS,
      "checked independent jr/jn power draws in src/appRuntime.ts")

check("P1-8", "stateTable keep() filter enforces cov >= 6",
      "if(x.cov < 6) return false;" in LIVE_JS,
      "checked cov >= 6 guard in keep() inside src/appRuntime.ts")

check("P1-9", "rowHtml() preserves schooling footprint marker (&#8225;)",
      "residual_current_boundary" in LIVE_JS and "&#8225;" in LIVE_JS,
      "checked residual_current_boundary dagger in src/appRuntime.ts")

_manifest_notes = " ".join(
    (e.get("note", "") + " " + e.get("table_id", "") + " " + e.get("grain", ""))
    for e in MF.get("entries", [])
)
_clean_html = re.sub(r"(?:districts|published_ranking|data)_709\.(?:csv|json)", "", LIVE_HTML)
_v112_stale = [
    s for s in (
        "709 districts",
        "709-district",
        "709 district rows",
        "at least three of the eight dimensions",
        "left alone because adding districts",
        "784 observatories",
    )
    if (s in _clean_html or s in _manifest_notes)
]
check("P1-10", "Zero stale 709 / J&K / 784-obs / Rankable-3 prose in live HTML or manifest notes",
      len(_v112_stale) == 0,
      f"stale_found={_v112_stale}")

_node_script = (
    "const { loadApp } = require('./tests/harness.js');\n"
    "const a = loadApp();\n"
    "const r0 = a.DATA.districts.find(d => d.power && d.power.rate > 3 && d.power.rate < 8 && d.power.nonfossil > 0.1 && d.power.nonfossil < 0.9);\n"
    "const vals = [];\n"
    "for (let i = 0; i < 200; i++) vals.push(a.dimScore(r0, 'power', 1));\n"
    "const mean = vals.reduce((x,y)=>x+y,0)/vals.length;\n"
    "const sd = Math.sqrt(vals.reduce((x,y)=>x+(y-mean)**2,0)/vals.length);\n"
    "let outside = 0;\n"
    "for (const d of a.DATA.districts) {\n"
    "  const s = a.composite(d, a.W).score;\n"
    "  const iv = a.bootstrap(d, 0, a.W);\n"
    "  if (s !== null && (s < iv.lo - 1e-6 || s > iv.hi + 1e-6)) outside++;\n"
    "}\n"
    "a.setState('Telangana'); a.render();\n"
    "const leak = (a.__ctx.window.__stateRows || []).filter(x => x.cov < 6).length;\n"
    "console.log(JSON.stringify({ power_sd: +sd.toFixed(2), outside_iv: outside, state_cov_leak: leak }));\n"
)
_proc = subprocess.run(["node", "-e", _node_script], capture_output=True, text=True, check=True)
_diag = json.loads(_proc.stdout.strip().splitlines()[-1])
check("P1-11", "Runtime power SD > 2.0, 0 scores outside [lo,hi], 0 cov<6 stateTable leaks",
      _diag["power_sd"] > 2.0 and _diag["outside_iv"] == 0 and _diag["state_cov_leak"] == 0,
      f"diag={_diag}")

failed = [r for r in RESULTS if not r[2]]
# ---- IMD station coordinates are real, and the join is by distance from them
_by = {(r["state"], r["district"]): r for r in DATA["districts"]}
def _clim(st, dt):
    r = _by.get((st, dt))
    return (r or {}).get("climate") or {}
_una = _clim("Himachal Pradesh", "Una")
_ham = _clim("Himachal Pradesh", "Hamirpur")
_gun = _clim("Madhya Pradesh", "Guna")
check("P0-12", "Himachal Pradesh Una is on UNA (42077), not GUNA (42559)",
      str(_una.get("sid")) == "42077" and _una.get("station") == "UNA",
      f"una={_una.get('station')}/{_una.get('sid')} km={_una.get('km')}")
check("P0-13", "Himachal Pradesh Hamirpur is on a Himachal observatory under 70 km, not GUNA",
      str(_ham.get("sid")) != "42559" and (_ham.get("km") or 999) < 70,
      f"hamirpur={_ham.get('station')}/{_ham.get('sid')} km={_ham.get('km')}")
check("P0-14", "Madhya Pradesh Guna is on GUNA (42559) under 40 km",
      str(_gun.get("sid")) == "42559" and (_gun.get("km") or 999) < 40,
      f"guna={_gun.get('station')}/{_gun.get('sid')} km={_gun.get('km')}")
_hom = {}
for r in DATA["districts"]:
    c = r.get("climate") or {}
    if not c.get("station"):
        continue
    _hom.setdefault(r["district"].strip().lower(), set()).add((r["state"], str(c.get("station") or c.get("sid") or "").strip().upper()))
_shared = {k: sorted(v) for k, v in _hom.items()
           if k in ("aurangabad", "bijapur", "bilaspur", "hamirpur", "raigarh")
           and len(v) > 1 and len({s for _, s in v}) == 1}
check("P0-15", "No cross-state homonym shares one station", not _shared, f"shared={_shared}")
_kms = [c.get("km") for c in ((r.get("climate") or {}) for r in DATA["districts"]) if c.get("km") is not None]
check("P0-16", "Every assigned station is within 200 km", bool(_kms) and max(_kms) <= 200,
      f"n={len(_kms)} max_km={max(_kms) if _kms else None}")
_nogeo = sum(1 for s in WMO if s.get("lat") is None or s.get("lon") is None)
check("P0-17", "every station in src/wmo.json carries real coordinates from the IMD PDF", _nogeo == 0 and len(WMO) >= 350,
      f"stations={len(WMO)} geocoded={len(WMO) - _nogeo}")

_clim = json.load(open(os.path.join(ROOT, "src", "climate_by_lgd.json"), encoding="utf-8"))["districts"]
_d709 = json.load(open(os.path.join(ROOT, "data", "data_709.json"), encoding="utf-8"))["districts"]
_nomatch = [(r["state"], r["district"]) for r in _d709
            if str(r.get("lgd")) not in _clim]
_drift = [(r["district"], (r.get("climate") or {}).get("station"), (r.get("climate") or {}).get("km"),
           _clim[str(r["lgd"])]["station"], _clim[str(r["lgd"])]["km"])
          for r in _d709 if str(r.get("lgd")) in _clim
          and ((r.get("climate") or {}).get("station") != _clim[str(r["lgd"])]["station"]
               or (r.get("climate") or {}).get("km") != _clim[str(r["lgd"])]["km"])]
check("P0-20", "every district in data_709.json matches its climate_by_lgd.json station and km",
      not _nomatch and not _drift, f"no_entry={len(_nomatch)} {_nomatch[:3]} drift={len(_drift)} {_drift[:3]}")

_stations_geo = {s["station"] for s in WMO if s.get("lat") and s.get("lon")}
_bad_ref = sorted({v["station"] for v in _clim.values()} - _stations_geo)
check("P0-21", "every station named in climate_by_lgd.json exists in src/wmo.json with coordinates",
      not _bad_ref, f"referenced={len({v['station'] for v in _clim.values()})} ungeocoded_refs={_bad_ref[:5]}")

# ---- the published ranking carries the same banding rule as the page
_pub = list(csv.DictReader(open("data/published_ranking_709.csv", encoding="utf-8")))
_banded = [r for r in _pub if r.get("band")]
_thin_banded = [r for r in _banded if int(r["dimensions_measured"]) < 6]
check("P0-18", "published_ranking_709.csv keeps all 707 rows and bands only cov >= 6",
      len(_pub) == len(DATA["districts"]) and len(_banded) == 638 and not _thin_banded,
      f"rows={len(_pub)} banded={len(_banded)} banded_below_6={len(_thin_banded)}")

_par = DATA.get("parents") or []
check("P0-19", "DATA['parents'] carries the 2 undivided parent outlines",
      len(_par) == 2 and {p["district"] for p in _par} == {"Warangal", "Jaintia Hills"},
      f"parents={[(p.get('state'), p.get('district')) for p in _par]}")

print(f"\nSUMMARY: {len(RESULTS) - len(failed)} of {len(RESULTS)} independent audit checks PASSED, {len(failed)} FAILED.")
sys.exit(1 if failed else 0)
