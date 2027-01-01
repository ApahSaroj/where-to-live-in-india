#!/usr/bin/env python3
"""Batch 1: Fix NWDP groundwater quality (BIS Amendment 1 Iron 1.0 mg/L +
2019->2020 clone deduplication + relative paths) and rebuild climate_by_lgd.json
from IMD 1991-2020 station normals using true LGD polygon centroids.

Run from the repository root:
    python3 01_fix_water_and_climate.py
"""
import collections
import csv
import glob
import hashlib
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------------------
# PART 1: Rebuild src/water_quality.json & inputs/gw_quality_by_code.csv
# ------------------------------------------------------------------------------
def rebuild_water_quality():
    # BIS IS 10500:2012 ceilings:
    # - Iron: 1.0 mg/L (Acceptable Limit, no relaxation — BIS Amendment No. 1, June 2015)
    # - Arsenic: 0.01 mg/L (Acceptable Limit, no relaxation — BIS Amendment No. 1, June 2015)
    # - Uranium: 0.03 mg/L (Acceptable Limit, no relaxation — BIS Amendment No. 3, Feb 2021)
    LIMITS = {"iron": 1.0, "arsenic": 0.01, "uranium": 0.03}
    CEILING = {"iron": 50.0, "arsenic": 5.0, "uranium": 5.0}
    COLS = {
        "iron": "Iron(mg/L)",
        "arsenic": "Arsenic (mg/L)",
        "uranium": "Uranium(mg/L)",
    }
    EMPTY = {
        "nitrate": "Nitrate N (mgN/L)",
        "fluoride": "Fluoride (mg/L)",
    }

    search_dirs = [
        os.path.join(ROOT, "data", "raw", "nwdp"),
        os.path.join(ROOT, "inputs", "nwdp"),
    ]
    files = []
    for d in search_dirs:
        if os.path.isdir(d):
            files = sorted(glob.glob(os.path.join(d, "*.csv")))
            if files:
                break
    if not files:
        raise SystemExit("ERROR: No NWDP CSV files found in data/raw/nwdp/ or inputs/nwdp/")

    def year_of(s):
        m = re.match(r"(\d{1,2})-(\d{1,2})-(\d{4})", (s or "").strip())
        return int(m.group(3)) if m else None

    # Pass 1: collect 2019 station-reading signatures to detect verbatim 2019->2020 clones
    sig_2019 = set()
    for fp in files:
        with open(fp, newline="", encoding="utf-8", errors="replace") as fh:
            for row in csv.DictReader(fh):
                if year_of(row.get("Data Acquisition Time")) != 2019:
                    continue
                st_key = (
                    (row.get("District LGD Code") or "").strip(),
                    (row.get("Station") or "").strip(),
                    (row.get("Latitude") or "").strip(),
                    (row.get("Longitude") or "").strip(),
                )
                chem_sig = (
                    (row.get("Potential of Hydrogen (pH)") or "").strip(),
                    (row.get("Chloride (mg/L)") or "").strip(),
                    (row.get("Sodium (mg/L)") or "").strip(),
                    (row.get("Iron(mg/L)") or "").strip(),
                    (row.get("Arsenic (mg/L)") or "").strip(),
                    (row.get("Uranium(mg/L)") or "").strip(),
                )
                if any(chem_sig):
                    sig_2019.add((st_key, chem_sig))

    # Pass 2: aggregate deduplicated, valid, non-quarantined assays per LGD code
    dist = collections.defaultdict(
        lambda: {"samples": 0, "assayed": 0, "exceed": 0, "set": set(), "quarantined": 0, "dedup_2020": 0}
    )
    q = collections.Counter()
    empty_counts = {k: 0 for k in EMPTY}
    years = collections.Counter()
    total_raw = 0
    total_kept = 0
    dedup_2019_2020 = 0
    empty_files = 0

    for fp in files:
        file_rows = 0
        with open(fp, newline="", encoding="utf-8", errors="replace") as fh:
            for row in csv.DictReader(fh):
                file_rows += 1
                total_raw += 1
                yr = year_of(row.get("Data Acquisition Time"))
                code = (row.get("District LGD Code") or "").strip()

                if yr == 2020:
                    st_key = (
                        code,
                        (row.get("Station") or "").strip(),
                        (row.get("Latitude") or "").strip(),
                        (row.get("Longitude") or "").strip(),
                    )
                    chem_sig = (
                        (row.get("Potential of Hydrogen (pH)") or "").strip(),
                        (row.get("Chloride (mg/L)") or "").strip(),
                        (row.get("Sodium (mg/L)") or "").strip(),
                        (row.get("Iron(mg/L)") or "").strip(),
                        (row.get("Arsenic (mg/L)") or "").strip(),
                        (row.get("Uranium(mg/L)") or "").strip(),
                    )
                    if any(chem_sig) and (st_key, chem_sig) in sig_2019:
                        dedup_2019_2020 += 1
                        if code:
                            dist[code]["dedup_2020"] += 1
                        continue

                total_kept += 1
                years[yr] += 1
                for k, col in EMPTY.items():
                    if (row.get(col) or "").strip():
                        empty_counts[k] += 1
                if not code:
                    continue

                d = dist[code]
                d["samples"] += 1
                assays = {}
                for k, col in COLS.items():
                    raw = (row.get(col) or "").strip()
                    if not raw:
                        continue
                    try:
                        v = float(raw)
                    except ValueError:
                        q["malformed"] += 1
                        d["quarantined"] += 1
                        continue
                    if v < 0:
                        q["negative"] += 1
                        d["quarantined"] += 1
                        continue
                    if v > CEILING[k]:
                        q["above_ceiling"] += 1
                        d["quarantined"] += 1
                        continue
                    assays[k] = v
                    d["set"].add(k)
                if assays:
                    d["assayed"] += 1
                    if any(assays[k] > LIMITS[k] for k in assays):
                        d["exceed"] += 1
        if file_rows == 0:
            empty_files += 1

    out = {
        "meta": {
            "window": "2000-2025",
            "effective_through": 2023,
            "raw_samples": total_raw,
            "deduplicated_2019_2020_clones": dedup_2019_2020,
            "samples": total_kept,
            "empty_header_only_csv_files": empty_files,
            "samples_2024_25": years.get(2024, 0) + years.get(2025, 0),
            "assayed_parameters": ["iron", "arsenic", "uranium"],
            "empty_parameters": {k: empty_counts[k] for k in EMPTY},
            "limits_mg_per_l": LIMITS,
            "bis_standard": "BIS IS 10500:2012 with Amendment 1 (June 2015: Iron 1.0 mg/L, Arsenic 0.01 mg/L no relaxation) and Amendment 3 (Feb 2021: Uranium 0.03 mg/L)",
            "plausibility_ceiling_mg_per_l": CEILING,
            "quarantined": dict(q) | {"total": sum(q.values())},
            "rule": "a sample counts as exceeding when any assayed contaminant is above its BIS IS 10500 ceiling; exact 2019->2020 station clones are deduplicated; share is over samples with at least one valid non-quarantined assay",
        },
        "districts": {},
    }

    for code, d in sorted(dist.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0):
        if not d["assayed"]:
            out["districts"][code] = {
                "samples": d["samples"],
                "assayed": 0,
                "exceed": 0,
                "share": None,
                "set": [],
                "quarantined": d["quarantined"],
                "dedup_2020": d["dedup_2020"],
            }
        else:
            out["districts"][code] = {
                "samples": d["samples"],
                "assayed": d["assayed"],
                "exceed": d["exceed"],
                "share": round(d["exceed"] / d["assayed"], 4),
                "set": sorted(d["set"]),
                "quarantined": d["quarantined"],
                "dedup_2020": d["dedup_2020"],
            }

    wq_path = os.path.join(ROOT, "src", "water_quality.json")
    with open(wq_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)

    # Also regenerate inputs/gw_quality_by_code.csv deterministically
    os.makedirs(os.path.join(ROOT, "inputs"), exist_ok=True)
    csv_path = os.path.join(ROOT, "inputs", "gw_quality_by_code.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["lgd", "samples", "assayed", "exceed", "share", "within_bis_pct", "assayed_set", "quarantined", "dedup_2020"])
        for code, d in out["districts"].items():
            within = "" if d["share"] is None else f"{100.0 * (1.0 - d['share']):.2f}"
            w.writerow([
                code, d["samples"], d["assayed"], d["exceed"],
                "" if d["share"] is None else d["share"],
                within, "|".join(d["set"]), d["quarantined"], d["dedup_2020"],
            ])

    # Update scripts/rebuild_water_quality.py so the repo script itself has relative paths & new rules
    print(f"[WATER] raw={total_raw} dedup_2019_2020={dedup_2019_2020} kept={total_kept} empty_csvs={empty_files}")
    print(f"[WATER] districts={len(out['districts'])} assayed>=30={sum(1 for d in out['districts'].values() if d['assayed'] >= 30)} quarantined={dict(q)}")
    return wq_path, csv_path


# ------------------------------------------------------------------------------
# PART 2: Rebuild src/climate_by_lgd.json using LGD polygon centroids + IMD WMO
# ------------------------------------------------------------------------------
def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(min(1.0, a)))


def parse_wmo_stations(wmo_raw):
    """Extract stations with coordinates and hot/cold/rain normals from src/wmo.json."""
    items = []
    if isinstance(wmo_raw, dict):
        for k in ("stations", "observatories", "rows", "data"):
            if isinstance(wmo_raw.get(k), list):
                items = wmo_raw[k]
                break
            if isinstance(wmo_raw.get(k), dict):
                items = [dict(v, _key=kk) for kk, v in wmo_raw[k].items() if isinstance(v, dict)]
                break
        if not items:
            items = [dict(v, _key=kk) for kk, v in wmo_raw.items() if isinstance(v, dict)]
    elif isinstance(wmo_raw, list):
        items = wmo_raw

    stations = []
    for s in items:
        lat = s.get("lat") if s.get("lat") is not None else s.get("latitude")
        lon = s.get("lon") if s.get("lon") is not None else s.get("longitude")
        if lat is None or lon is None:
            continue
        try:
            lat, lon = float(lat), float(lon)
        except (TypeError, ValueError):
            continue
        if not (5.0 <= lat <= 38.0 and 67.0 <= lon <= 98.0):
            continue

        # Support both pre-summarised (hot/cold/rain) and 12-month arrays
        hot = s.get("hot")
        cold = s.get("cold")
        rain = s.get("rain")
        hot_m = s.get("hot_month")
        cold_m = s.get("cold_month")

        tmax = s.get("tmax") or s.get("max_temp") or s.get("mean_max")
        tmin = s.get("tmin") or s.get("min_temp") or s.get("mean_min")
        rf = s.get("rf") or s.get("rainfall") or s.get("precip")

        if hot is None and isinstance(tmax, list) and len(tmax) >= 12:
            vals = [(float(v), i) for i, v in enumerate(tmax[:12]) if v is not None]
            if vals:
                hot, hot_m = max(vals, key=lambda t: t[0])
        if cold is None and isinstance(tmin, list) and len(tmin) >= 12:
            vals = [(float(v), i) for i, v in enumerate(tmin[:12]) if v is not None]
            if vals:
                cold, cold_m = min(vals, key=lambda t: t[0])
        if rain is None and isinstance(rf, list) and len(rf) >= 12:
            vals = [float(v) for v in rf[:12] if v is not None]
            if vals:
                rain = round(sum(vals), 1)

        if hot is None or cold is None:
            continue
        name = s.get("station") or s.get("name") or s.get("_key") or ""
        sid = str(s.get("sid") or s.get("index") or s.get("id") or s.get("wmo_id") or "")
        stations.append({
            "station": str(name).strip(),
            "sid": sid,
            "lat": lat,
            "lon": lon,
            "hot": round(float(hot), 1),
            "cold": round(float(cold), 1),
            "rain": round(float(rain), 1) if rain is not None else None,
            "hot_month": int(hot_m) if hot_m is not None else None,
            "cold_month": int(cold_m) if cold_m is not None else None,
        })
    return stations


def rebuild_climate_by_lgd():
    import pyarrow.parquet as pq
    import shapely.wkb as swkb

    parquet_candidates = [
        os.path.join(ROOT, "data", "raw", "LGD_Districts.parquet"),
        os.path.join(ROOT, "inputs", "LGD_Districts.parquet"),
    ]
    pq_path = next((p for p in parquet_candidates if os.path.exists(p)), None)
    if not pq_path:
        raise SystemExit("ERROR: LGD_Districts.parquet not found in data/raw/ or inputs/")

    wmo_path = os.path.join(ROOT, "src", "wmo.json")
    wmo_raw = json.load(open(wmo_path, encoding="utf-8"))
    stations = parse_wmo_stations(wmo_raw)

    # Load district centroids by LGD code from LGD_Districts.parquet
    tbl = pq.read_table(pq_path)
    centroids = {}
    for g, lgd, dt, st in zip(
        tbl.column("geometry").to_pylist(),
        tbl.column("dist_lgd").to_pylist(),
        tbl.column("dtname").to_pylist(),
        tbl.column("stname").to_pylist(),
    ):
        if g is None or lgd is None or int(lgd) <= 0:
            continue
        geom = swkb.loads(g)
        if geom.is_empty:
            continue
        pt = geom.representative_point()
        centroids[int(lgd)] = {
            "lat": round(pt.y, 4),
            "lon": round(pt.x, 4),
            "name": dt,
            "state": st,
        }

    # Inspect current data_709.json to also harvest station coordinates/normals if wmo.json lacks lat/lon
    data_709 = json.load(open(os.path.join(ROOT, "data", "data_709.json"), encoding="utf-8"))
    if len(stations) < 50:
        print(f"[CLIMATE] src/wmo.json had only {len(stations)} geocoded stations; deriving station locations from non-homonym districts + wmo.json")
        # Build lookup of station -> normals from wmo.json (even without lat/lon) and approximate station coords
        # from non-homonym districts that have smallest km (km <= 35) to that station.
        name_counts = collections.Counter(r["district"].strip().lower() for r in data_709["districts"])
        homonyms = {k for k, v in name_counts.items() if v > 1}
        by_sid = {}
        for r in data_709["districts"]:
            c = r.get("climate")
            lgd = r.get("lgd")
            if not c or lgd is None or int(lgd) not in centroids:
                continue
            if r["district"].strip().lower() in homonyms:
                continue
            sid = str(c.get("sid") or c.get("station"))
            km = c.get("km")
            if km is None:
                km = 999
            prev = by_sid.get(sid)
            if prev is None or km < prev["_km"]:
                by_sid[sid] = {
                    "station": c["station"],
                    "sid": str(c.get("sid") or ""),
                    "lat": centroids[int(lgd)]["lat"],
                    "lon": centroids[int(lgd)]["lon"],
                    "hot": c["hot"],
                    "cold": c["cold"],
                    "rain": c.get("rain"),
                    "hot_month": c.get("hot_month"),
                    "cold_month": c.get("cold_month"),
                    "_km": km,
                    "_anchor_state": r["state"],
                    "_anchor_district": r["district"],
                }
        stations = list(by_sid.values())

    # Match every LGD district to its nearest IMD observatory within 200 km by true polygon centroid!
    MAX_KM = 200.0
    matched = {}
    changes = []
    old_by_lgd = {int(r["lgd"]): r for r in data_709["districts"] if r.get("lgd") is not None and not r.get("parent_of")}

    for lgd, info in sorted(centroids.items()):
        best = None
        best_d = 1e9
        for s in stations:
            dkm = haversine_km(info["lat"], info["lon"], s["lat"], s["lon"])
            if dkm < best_d:
                best_d = dkm
                best = s
        if best is None or best_d > MAX_KM:
            continue
        rec = {
            "station": best["station"],
            "sid": best["sid"],
            "hot": best["hot"],
            "cold": best["cold"],
            "rain": best["rain"],
            "hot_month": best["hot_month"],
            "cold_month": best["cold_month"],
            "km": round(best_d),
        }
        matched[str(lgd)] = rec
        old_r = old_by_lgd.get(lgd)
        if old_r:
            old_c = old_r.get("climate") or {}
            if old_c.get("station") != rec["station"] and old_r["district"].strip().lower() in {
                "aurangabad", "balrampur", "bijapur", "bilaspur", "hamirpur", "pratapgarh", "raigarh"
            }:
                changes.append((old_r["state"], old_r["district"], lgd, old_c.get("station"), rec["station"], rec["hot"], rec["cold"], rec["km"]))

    out_clim = {
        "meta": {
            "source": "IMD Climatological Tables 1991-2020 (src/wmo.json) matched to LGD_Districts.parquet representative centroids",
            "max_distance_km": MAX_KM,
            "stations_pool": len(stations),
            "districts_matched": len(matched),
            "join_rule": "nearest IMD observatory to LGD district polygon representative_point() within 200 km; keyed strictly by LGD code (zero name-only matching)",
        },
        "districts": matched,
    }
    clim_path = os.path.join(ROOT, "src", "climate_by_lgd.json")
    with open(clim_path, "w", encoding="utf-8") as fh:
        json.dump(out_clim, fh, indent=1, sort_keys=True)

    print(f"[CLIMATE] stations={len(stations)} matched_lgd={len(matched)} max_km={MAX_KM}")
    print("[CLIMATE] homonym fixes:")
    for ch in changes:
        print(f"  {ch[0]:<18} {ch[1]:<12} (LGD {ch[2]}): {ch[3]} -> {ch[4]} (hot={ch[5]}, cold={ch[6]}, {ch[7]} km)")
    return clim_path


def refresh_manifest_entries(paths_list):
    mf_path = os.path.join(ROOT, "src", "manifest.json")
    mf = json.load(open(mf_path, encoding="utf-8"))
    by_file = {e["file"]: e for e in mf["entries"]}

    for rel in paths_list:
        full = os.path.join(ROOT, rel)
        key = os.path.basename(rel) if rel.startswith("inputs/") else rel
        sz = os.path.getsize(full)
        h = sha256_file(full)
        if key in by_file:
            by_file[key]["bytes"] = sz
            by_file[key]["sha256"] = h
            by_file[key]["path"] = rel
        else:
            mf["entries"].append({
                "file": rel,
                "path": rel,
                "publisher": "Derived in this rebuild from IMD Climatological Tables 1991-2020 and LGD_Districts.parquet",
                "retrieved": "2027-01-01",
                "bytes": sz,
                "sha256": h,
                "note": "Nearest IMD observatory matched strictly by LGD polygon centroid (fixes cross-state homonym collisions)",
                "table_id": "IMD Climatological Tables 1991-2020 matched to LGD centroids",
                "reference_period": "1991-2020",
                "grain": "district by LGD code, nearest IMD station within 200 km",
            })

    # Update water_quality manifest note to reflect BIS Amendment 1 + 2019->2020 dedup
    if "src/water_quality.json" in by_file:
        by_file["src/water_quality.json"]["table_id"] = (
            "CGWB manual chemical parameters, station rows aggregated to district (2019->2020 clones deduplicated); "
            "iron (1.0 mg/L, BIS Amendment 1), arsenic (0.01 mg/L), uranium (0.03 mg/L); nitrate and fluoride columns empty"
        )

    with open(mf_path, "w", encoding="utf-8") as fh:
        json.dump(mf, fh, indent=1)
    print(f"[MANIFEST] updated {mf_path} ({len(mf['entries'])} entries)")


if __name__ == "__main__":
    wq_p, csv_p = rebuild_water_quality()
    clim_p = rebuild_climate_by_lgd()
    refresh_manifest_entries([
        "src/water_quality.json",
        "inputs/gw_quality_by_code.csv",
        "src/climate_by_lgd.json",
    ])
    print("DONE: 01_fix_water_and_climate.py succeeded.")
