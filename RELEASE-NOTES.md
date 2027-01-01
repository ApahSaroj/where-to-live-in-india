# v1.0

The first release. It is the audited tree, cut as it stands: no code, data or seal moved to make this tag, and both audit suites pass on it unchanged (`03_verify_all_fixes.py` 27 of 27, `tests/test_pmo_audit_gates.js` 31 of 31).

## Hashes

```
payload sha256: b75aaae6ed258ac42e6209de2a51e43728c4611220e2c2210947df92daf7bdba
manifest seal: 05b04ba82896de86225d2d85b88b8a2f89022cacddb57a7e444d5fda22782418
input manifest, canonical entries: 2c4d4db0981479c6e8d3b1d158e6079a9570bf9a193e603824c19eac14d43a0e
input manifest, hashed as bytes:   3d43e3a05c6c82ed8af852a32daee11b3ff4a47a7a84350549a56f57665b6967
raw-input archive: 926491a7885430399c6b6e5fad3fb65b6d8462ae7dd1292c7ebc914e245c9235
```

`raw-inputs-v1.0.tar.gz`, 358,387,067 bytes, 81 members, on this release. The payload and the seal are the ones rc3 could not have printed: the climate and ranking work below moved both.

## What the release contains, over rc3

1. **Real station coordinates.** Every one of the 405 IMD stations carries the coordinates printed in the Climatological Tables 1991-2020, and the circular fallback that had been filling gaps is deleted. A station that loses its coordinates now fails the build instead of being approximated (`bd9c2b1`, `2773aee`).
2. **The published ranking follows the page.** `data/published_ranking_709.csv` bands exactly the 638 rows at coverage 6 or above and none of the 69 below, and `DATA['parents']` carries the two undivided outlines, Warangal and Jaintia Hills (`c1e8e57`).
3. **A gate that could pass on nothing.** Gate 38 could pass on a click that changed no state; it cannot now (`9af0bb8`).

## What this release changed in the packaging

1. **The raw-input archive is re-cut as `v1.0`.** The `v1.0-audit-rc1` archive carries the pre-dedup `gw_quality_by_code.csv` (15,442 bytes, `8007c0db…`), so a cold clone downloaded it over the deduped file the manifest pins (`4fac8d01…`) and `fetch_inputs.py` reported a mismatch that no rebuild could clear. The v1.0 archive carries the deduped file (23,355 bytes, `4fac8d01…`) and is otherwise the same 78 files as rc1.
2. **`src/wmo.json` byte count.** `src/manifest.json` recorded 253,125 bytes for a file that has always been 253,022. Its SHA-256 was right, so nothing was ever read wrong and no score moved; the byte count alone made `fetch_inputs.py` print FAIL on a file that already matched. Corrected to the size on disk. The seal does not move, because `reproduce.py` seals the size it finds on disk; the input manifest digest the page prints does move, from `99753c00…` to `2c4d4db0…`, and the page is rebuilt for it.
3. **One-off scripts.** `02_patch_pipeline_and_runtime.py`, which applied the audit's pipeline patches once, is removed from the root. `01_fix_water_and_climate.py` (the climate join step in the rebuild chain) and `03_verify_all_fixes.py` (the audit suite) stay.

## Cold reproduction

```
python3 fetch_inputs.py
python3 reproduce.py
python3 make_source.py
```

On a fresh clone of this tag: `fetch_inputs.py` verifies the archive and all 19 manifest entries with no FAIL line, `reproduce.py` prints the payload and seal above, and `make_source.py` prints `version block: 2c4d4db0981479c6`.

# v1.0-audit-rc3

The release candidate that removed the midpoint stand-in. Supersedes `v1.0-audit-rc2` and `v1.0-audit-rc1`; those tags stay on their own commits for historical verification, and the hashes printed on them are theirs, not this build's.

## Hashes

```
payload sha256: decf8ac92a2f254aa87d64d14ca9a0ec7dbf6c2b5af6b904c430442297b2dfca
manifest seal: 01de96684a9ba4bae9de94055343848b9662a370cf491c35952ace83a0164420
input manifest, canonical entries: bbcf38690421212e8e5cecf7f4e1ed3d5dfe770981b28de30f7308c7a70546b4
input manifest, hashed as bytes:   333a29babbbf5da9bcae5835e43c4138990483053a6a99e78943305764095ca5
raw-input archive: 08c3e851e309250f00ab2e023bd21a97f01be578161147e8e2d3886fc59d4299
```

## What changed from rc2

1. **No midpoint stand-in.** A dimension a district does not have now contributes nothing to its score. Before, it contributed the midpoint of that dimension's 5th to 95th percentile band at full weight, which credited every unmonitored district with air better than the measured air of Ghaziabad, Patna and Faridabad. The composite is now the weighted mean over measured dimensions, renormalised over their weights, and the 200 bootstrap draws use the same rule, so a point score always sits inside its own interval. Checked across all 709 districts.
2. **Air prose matches the data.** Four districts carry a 2024 figure: Chennai, Kolkata, Pune and Surat. Seventy-six carry a 2021 figure. The parliamentary answer names eight urban agglomerations; only three of those eight are in this extract, so the page now says so instead of implying eight.
3. **Bengaluru's water zero is explained where it appears.** Water measures groundwater extraction and rural tap surveys. Bengaluru draws 177 per cent of its annual extractable groundwater and has no assayed samples and no rural tap survey in this frame, so its water score is the pressure part alone.
4. **Framing.** A hero line saying what the index measures and what it does not. A Census 2011 note on housing and work. Economics relabelled from "Fails" to "Not measured in this build", naming the district-level series that exist and were not obtained.
5. **Packaging.** Every input listed in `src/manifest.json`, pinned with repo-relative paths, including `src/power.json`, which until now lived only in a temporary directory. Every input resolves inside the clone, and `fetch_inputs.py` unpacks into `./inputs` rather than writing to the filesystem root.

## The composite rule

The page printed a composite built by carrying a missing dimension at the midpoint of its 5th to 95th percentile band, while the scored data and this note both renormalise the weights over the dimensions a district actually has. The runtime now uses the renormalising rule in the composite, the bootstrap and the interval draws, so the score a reader sees is the sealed score: 0 mismatches across 709 districts, where 621 disagreed before. 619 displayed scores move, the median by 1.68 points, the largest by 9.59 (Punch, from 36.9 to 27.3), and the equivalence bands go from 8 to 11. `COMPOSITE-RULE.md` records the fault, how it was found and what closed it.

## Health correction

Eight districts carried a neighbour's NFHS-5 health figures, because the 2011 frame and the 2019-21 factsheets are joined by district name and six Delhi districts in two three-cycles plus Uttar Pradesh's Mahoba and Mahrajganj landed one row off. Delhi North, North East, North West, South, South East and South West, Mahoba and Mahrajganj now read their own factsheet: scores move from 59.2 to 62.1, 60.4 to 59.0, 61.4 to 60.1, 66.9 to 64.8, 59.0 to 60.2, 59.1 to 60.0, 29.0 to 29.4 and 33.2 to 32.8. The other 701 district records are unchanged except for rank and the spatial smoother, which follow from these eight. The correction is applied in `rebuild_data.py` as `NFHS_FIX` so a rerun keeps it, and the payload and seal move because of it.

## Cold reproduction

```
python3 fetch_inputs.py
python3 reproduce.py
python3 make_source.py
```

A correct run ends with the payload and seal above, then the line it prints: `OK: 18 inputs verified, 707 districts, 707 with a score`.

## Gates

The source gates in `tests/test_pmo_audit_gates.js` and the DOM gates in `tests/test_dom_gates.py`, all passing on this build.
