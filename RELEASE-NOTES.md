# v1.0-audit-rc3

The release candidate that removed the midpoint stand-in. Supersedes `v1.0-audit-rc2` and `v1.0-audit-rc1`; those tags stay on their own commits for historical verification, and the hashes printed on them are theirs, not this build's.

## Hashes

```
payload sha256: 88750a424d718437011a525b9dc15117afcca496788c9043abebb5c5a3d00820
manifest seal: fccd7d253729470b3f183a57b8771d8b1766c2605b2df08e18edcf9072adffaf
input manifest, canonical entries: 26d75fd7fdc7e36d29c7283ec884df38c2f6bbadfc392d3043ce3b3e4a9ebedf
input manifest, hashed as bytes:   2e3a3e300fe6ca2b73aeaf540aa91d1d4a5951dda97694a5ed756962bdf383b8
raw-input archive: 08c3e851e309250f00ab2e023bd21a97f01be578161147e8e2d3886fc59d4299
```

## What changed from rc2

1. **No midpoint stand-in.** A dimension a district does not have now contributes nothing to its score. Before, it contributed the midpoint of that dimension's 5th to 95th percentile band at full weight, which credited every unmonitored district with air better than the measured air of Ghaziabad, Patna and Faridabad. The composite is now the weighted mean over measured dimensions, renormalised over their weights, and the 200 bootstrap draws use the same rule, so a point score always sits inside its own interval. Checked across all 709 districts.
2. **Air prose matches the data.** Four districts carry a 2024 figure: Chennai, Kolkata, Pune and Surat. Seventy-six carry a 2021 figure. The parliamentary answer names eight urban agglomerations; only three of those eight are in this extract, so the page now says so instead of implying eight.
3. **Bengaluru's water zero is explained where it appears.** Water measures groundwater extraction and rural tap surveys. Bengaluru draws 177 per cent of its annual extractable groundwater and has no assayed samples and no rural tap survey in this frame, so its water score is the pressure part alone.
4. **Framing.** A hero line saying what the index measures and what it does not. A Census 2011 note on housing and work. Economics relabelled from "Fails" to "Not measured in this build", naming the district-level series that exist and were not obtained.
5. **Packaging.** Every input listed in `src/manifest.json`, pinned with repo-relative paths, including `src/power.json`, which until now lived only in a temporary directory. Every input resolves inside the clone, and `fetch_inputs.py` unpacks into `./inputs` rather than writing to the filesystem root.

## Cold reproduction

```
python3 fetch_inputs.py
python3 reproduce.py
python3 make_source.py
```

A correct run ends with the payload and seal above, then the line it prints: `OK: 13 inputs verified, 709 districts, 709 with a score`.

## Gates

The source gates in `tests/test_pmo_audit_gates.js` and the DOM gates in `tests/test_dom_gates.py`, all passing on this build.
