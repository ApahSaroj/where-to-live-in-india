# Overnight verification report

Branch `audit/overnight-verification` (repo had no git history; `git init` then branch). Read-only night: no scoring code, pipeline data, UI component, build or publish was touched. Page still generation 43.

Run the suite: `node tests/test_pmo_audit_gates.js` (21 checks: 6 pass, 15 fail). Raw output in `scratch/test_output.txt`.

## 1. Map border check

**No third-party tiles.** `renderMap()` draws only our own polygons: `src/appRuntime.ts:1113-1131` loops `MAP_PATHS.paths` and emits one `<path>` per district. `src/base_v35.html` contains 0 external `<script|img|iframe>` sources, `src/app.css` and `src/style.css` contain no `url(http…)`, and no leaflet, mapbox, maptiler, carto or OSM reference exists anywhere in the repo. `ramSeraph/india_boundary_corrector` is a raster-tile corrector; it has nothing to correct here.

**Provenance.** `src/make_map.py:2-14` builds every path from `/downloads/LGD_Districts.parquet`, ramSeraph's build of the Local Government Directory boundaries. That repo's README points at Survey of India as the standard and does not claim to be SoI, so our line work is OSM-derived, not SoI-derived.

**Extent follows the official claim, not the de-facto line.** Sum of district areas 3,289,920 km² against India's official 3,287,263 km² (ratio 1.001). Jammu and Kashmir includes Muzaffarabad and Mirpur; Ladakh reaches 37.09°N and 80.35°E, covering Gilgit-Baltistan and Aksai Chin; Arunachal reaches 97.41°E.

**One defect, found by test D5.** Both Pakistan-administered districts carry `dist_lgd = 0`, and `src/make_map.py:14` keys polygons by that code, so 785 boundary rows collapse to 784 map paths. Mirpur overwrites Muzaffarabad and the 4,814 km² Muzaffarabad polygon is never drawn, which cuts the national outline along the LoC there. That is the one border fault an auditor could see.

**Not verified:** line-for-line agreement with SoI. No machine-readable SoI boundary set was found; ramSeraph's SOI page links only topographic map scans.

## 2. Gates on the current build

| Check | Verdict | Cause |
|---|---|---|
| A1 no ordinal rank printed | FAIL | `<span class="rk num">` at `appRuntime.ts:647` |
| A2 overlapping intervals not ordered by score | FAIL | sort at `appRuntime.ts:601`; 52 of 59 adjacent top-60 pairs overlap and are ordered by decimal score |
| A3 answer not chosen by score in the band | FAIL | `appRuntime.ts:305` sorts the band by coverage then score; picks Siang from a 7-district band |
| B1/B2 floors exclude unmeasured districts | FAIL | `appRuntime.ts:586,593` skip the floor when `dimScore` is null; 629 air-less and 44 water-less districts pass a floor of 50 |
| B3 unmeasured flagged, not shown clean | FAIL | no flag; Siang shows 81.0 with no air figure |
| B4 missing dimension not rewarded | FAIL | `appRuntime.ts:219` renormalises by remaining weight |
| C1 six provenance fields | FAIL | 11 of 11 manifest entries lack table ID, reference period and spatial grain/join rule |
| C3 air series has a manifest entry | FAIL | no entry for the PM2.5 series at all |
| C4 air chip labelled correctly | FAIL | `appRuntime.ts:244` labels every air row CPCB; 76 districts are 2021 CSE |
| C5 JJM labelled rural only | FAIL | the JJM row never says rural |
| C7 BIS limit class named | FAIL | water rows say permissible, never acceptable |
| C8 water row year range | FAIL | prints "1961 to 2025"; cache runs 2000 to 2025 |
| D1 every district has a live LGD code | FAIL | Jaintia Hills, Warangal Rural, Warangal Urban have none |
| D5 no two polygons on one key | FAIL | Muzaffarabad and Mirpur, both code 0 |

Passing: B0 (counts: 629 of 709 districts have no air figure), C2 (hashes 64-hex, dates ISO), C6 (power rows say tariff, never outage), D2 (no code crosses a state line; 96 differ by spelling or rename), D3 (73 districts have a post-2011 boundary, 10 carry Census 2011 figures), D4 (no duplicated Census rows).

## 3. Staging counts for the three bucket-2 datasets

**PGI-D 2025-26.** 784 district rows parsed from the annexure, matching the report's own count. 730 distinct names recovered; 662 match our register exactly, 29 after spelling normalisation, 39 fail by name: Ahilyanagar, Angul, Asr, Aurangabad (Bihar), Balasore, Bengaluru U North, Bengaluru U South, Bichom, Capital Complex Itanagar, Chennai (Ext. Gcc), Chhatrapati Sambhajinagar, Dahod, Dangs, Dharashiv, Gourela Pendra Marvahi, Kadapa, Kamrup-Rural, Kawardha, Keonjhar, Keyi Panyor, Khandwa, Lahul & Spiti, Maihar, Mohla-Manpur-Chowki, Nagar Haveli, Nellore, Pandhurna, Raigarh (Maharashtra), Siaha, Siliguri, Sribhumi, Tumakuru Madhugiri, Uttara Kannada Sirsi, plus 5 layout artefacts from the PDF parse. Most are renames or new districts our frame lacks. Caveat from the report's own disclaimer: districts self-report, and newly formed districts take the PRS score of the parent district.

**PLFS 2025 district snapshot.** Appendix A is not in the PDF; it is a linked Excel (`mospi.gov.in/uploads/documents/documents/1789722874113-All_Districts_Annexure.xlsx`, 5,214 rows). 585 distinct districts across 30 states. 423 rows pool several districts into one cell (47 distinct pooled groups, e.g. "Alluri Sitharama Raju, Anakapalli, Dr. BR Ambedkar Konaseema, Parvathipuram Manyam"), so those districts have no independent estimate. The six small UTs have no district rows at all; their stratum is the NSS region. 480 districts are marked `#` (fewer than 250 households surveyed) and 569 have at least one estimate marked `*` (RSE 40% or above). Against our frame: 554 exact, 38 spelling variants, 109 unmatched.

**NWDP water.** 174,635 samples, 2000 to 2025, 30,016 of them from 2019 on. In our 709-district frame, filtering to 2019-2025: **180 districts have zero samples, 105 have 1 to 9, 421 have 10 or more** (3 districts have no LGD code). Exceedances across the whole cache: iron 5,917, uranium 1,915, arsenic 57. From 2019 on: uranium 1,915, iron 80, arsenic 15, so every uranium exceedance is recent, which is why the recent rate is higher.

## 4. Not done

No fixes, no rebuild, no publish, no change to any app file. `scratch/` and `tests/` are new files only.
