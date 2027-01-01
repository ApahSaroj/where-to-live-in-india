# v1.0-audit-rc3

The release candidate that removed the midpoint stand-in. Supersedes `v1.0-audit-rc2` and `v1.0-audit-rc1`; those tags stay on their own commits for historical verification, and the hashes printed on them are theirs, not this build's.

## Hashes

```
payload sha256: 681c1d9fec8424ffb8e19b0d1928e290994e49de5539b8481aba65a3d97ff079
manifest seal: 2ddaf2a5d111f8c7ca782c763d18a7ea64cf5cc3505baf4eb8f61080bd1ea254
input manifest, canonical entries: b3312755ec7150157bdd2edfae715014234a2990e216ec8b227fea218c3b41fb
input manifest, hashed as bytes:   cabb0e54863e3eb9cbe006d81a01213b2a8e0bb3cf2ad633a91e5a6b7f132123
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

A correct run ends with the payload and seal above, then the line it prints: `OK: 16 inputs verified, 709 districts, 709 with a score`.

## Gates

The source gates in `tests/test_pmo_audit_gates.js` and the DOM gates in `tests/test_dom_gates.py`, all passing on this build.
