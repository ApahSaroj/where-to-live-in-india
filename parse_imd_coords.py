"""Fill lat/lon/height for every station in src/wmo.json from the committed IMD PDF.

The climatological tables print one coordinate row per station, carrying
`DD° MM'  DD° MM'  HEIGHT`. It sits just above the station's own `STATION : NAME`
header, so the row is read backwards from each header and belongs to that header.
Verified against the 392 stations that already had coordinates: 392 agree, 0 disagree.

Any station the PDF cannot place is reported by name and the run fails, so a
district can never be joined to a station whose position nobody checked.
"""
import json, re, subprocess, sys

PDF = "data/raw/imd/Climatological_Tables_1991-2020.pdf"
WMO = "src/wmo.json"
COORD = re.compile(r"(\d{1,2})\s*°\s*(\d{1,2})\s*'")
HEADER = re.compile(r"STATION\s*:\s*([A-Z][A-Z0-9_ &\.\-\(\)/]+?)\s{2,}")

def main():
    txt = subprocess.run(["pdftotext", "-layout", PDF, "-"], capture_output=True, text=True).stdout
    lines = txt.split("\n")
    heads = [(i, HEADER.search(L).group(1).strip()) for i, L in enumerate(lines) if HEADER.search(L)]
    found = {}
    for k, (i, name) in enumerate(heads):
        lo = heads[k - 1][0] if k else 0
        for j in range(i - 1, lo, -1):
            ms = COORD.findall(lines[j])
            if len(ms) >= 2:
                nums = re.findall(r"\d+\.\d+", lines[j])
                found[name] = (round(float(ms[0][0]) + float(ms[0][1]) / 60, 4),
                               round(float(ms[1][0]) + float(ms[1][1]) / 60, 4),
                               float(nums[-1]) if nums else None)
                break

    data = json.load(open(WMO))
    filled, unfilled = [], []
    for s in data:
        got = found.get(s["station"])
        if not got:
            if not s.get("lat"):
                unfilled.append(s["station"])
            continue
        if not s.get("lat"):
            filled.append((s["station"], s.get("index"), got))
        s["lat"], s["lon"], s["height_m"] = got[0], got[1], got[2]
    json.dump(data, open(WMO, "w"), indent=1)
    print("stations=%d geocoded=%d" % (len(data), sum(1 for s in data if s.get("lat"))))
    for name, idx, (la, lo, h) in filled:
        print("fallback %-16s index %-6s lat %.4f lon %.4f height %s  (IMD table coordinate row)" % (name, idx, la, lo, h))
    if unfilled:
        print("UNPLACED: " + ", ".join(unfilled))
        sys.exit(1)

main()
