# Build path, as of generation 43

make_source.py builds the page. Read this before editing anything.

## Where the markup comes from

The markup is src/base_v35.html, the exact markup of generation 35. SKIP_EDITS defaults to True.
With SKIP_EDITS on, the html half of src/editorial.py is bypassed; only its js entries still run.
That chain is what broke during the readability pass, so it is kept out of the path.

## What runs after it

1. src/repair_blocks.py restores blocks the old chain used to produce.
2. src/rewrites.py, rewrites2.py, rewrites3.py, rewrites4.py, rewrites5.py apply the prose
   rewrites. Each asserts it matches exactly once, so a miss stops the build.
3. The layout pass labels and stacks tables with more than three columns, and appends the
   style block.
4. The fold pass puts the method statement and the method appendix behind summary lines.
5. src/intro_block.py adds the introduction and the beta notice, and the section order is
   rebuilt from an explicit list: ask, s1, mapsec, s2 to s8, econ, s9, limits, reading,
   methodstatement, bmad, declarations.
6. src/bmad_section.py holds the appendix. It is generated from the published page, not typed,
   so regenerate it if the tickets change.
7. The runtime gets MAP_PATHS, MANIFEST and the stackWideTables helper with a mutation
   observer, so tables built at render time are labelled too.

## Verification

Workspace box: /tmp/bmad_tests.js is the seventeen-ticket suite, /tmp/t17_stack.js the wide
table test, /tmp/measure.py the sentence length and Flesch measurement, /tmp/vcheck.js the
harness that runs them signed out, /tmp/vshot6.js and /tmp/vshot8.js element screenshots.

Rule in force: no claim of passing without running the suite against the revision being
described, in the same message as the claim.

## Batch 1 on fix/pmo-audit-gates

- `src/make_map.py` keys polygons by LGD code where it is greater than zero and by
  `X-<state>-<name>` where it is zero, so the two code-0 districts no longer collide.
  It also adds `PARENT-522-686` and `PARENT-275-657`, the union outlines of the two
  undivided districts, listed in `src/map_paths.json` under `kinds`.
- `src/lgd_codes.json` carries the alias entries for Warangal Urban (686) and Warangal
  Rural (522) and a `parent` list for the two undivided rows.
- `rebuild_data.py` writes `mapkey` and `parent_of` on every row and keeps parents out
  of the code dedup.
- `src/editorial.py` holds the renderMap change: parent outlines dashed, uncovered
  polygons titled, legend counts the uncovered.
- Changing `src/lgd_codes.json` or `src/map_paths.json` requires updating their hashes
  in `src/manifest.json`, or the build refuses with a manifest mismatch.

## Batch 2 on fix/pmo-audit-gates

- The bootstrap seed is the canonical map key, not the display name: `districtSeed()`
  hashes `wtl-v2|<mapkey>`, so renaming a district no longer moves its interval.
  `East Jantia Hills` is corrected to `East Jaintia Hills` in `rebuild_data.py`.
- `composite()` never renormalises. A weighted dimension with no measurement is
  carried at the middle of its measured range, and `rebuild_data.py` writes the
  measured 5th and 95th percentiles into `DATA.missBounds`, which the page uses, so
  both sides compute the same number.
- `bootstrap()` lets a missing dimension roam across those bounds inside each draw,
  which widens the interval instead of dropping the dimension.
- `floorClass()` grades a floor three ways on the dimension's own interval: pass when
  the whole interval clears it, borderline when it straddles, unverified when the
  dimension was never measured. Unverified and failing districts are both removed.
- `bandRows()` partitions the pool into equivalence bands, alphabetical inside, and
  `render()` uses it instead of sorting by score. Ordinal ranks are gone from the row
  list, the answer, the state table and the map card.

## Bucket 2A on fix/pmo-audit-gates

- `scratch/rebuild_water_quality.py` rebuilds `src/water_quality.json` from the 63
  NWDP state files: 174,635 samples, years 2000 to 2025, effective through 2023.
  Only iron, arsenic and uranium carry assays. Nitrate (as NO3-N) and fluoride are
  empty on every row.
- A cell is quarantined as invalid, never parsed or coerced: 259 above the physical
  ceiling (iron 50, arsenic 5, uranium 5 mg/L), 8 negative, 1 malformed (`0.030.05`).
  268 cells in total, counted by column and reason in the file's `meta.quarantined`.
- The per-district rate is a share of samples with at least one valid non-quarantined
  assay, and only where the district has at least 30 such samples. 584 districts carry
  a record: 117 with no assay, 129 with 1 to 29, 338 with 30 or more. Districts below
  the minimum get `share: null`, and the page prints no rate instead of 0 per cent.
- At row level, 338 of the 709 rows carry a safety rate, 329 carry none, and 42 have
  no water object at all. The `n` field on a row is now the assayed denominator, not
  the raw sample count.
- `tests/test_pmo_audit_gates.js`: C9 scans `src/explain.html` as well as the assembled
  page, C11 asserts the three-contaminant truth (assayed set, empty fluoride and
  nitrate, BIS limit classes), C12 asserts that a zero-assay district shows no rate.
- `tests/harness.js` exposes `detail` so the runtime's own detail text can be asserted.

## Bucket 2B on fix/pmo-audit-gates

- `scratch/parse_pgid.py` reads Annexure-1 of the PGI-D 2025-26 report from the PDF's
  word coordinates, not a text dump: 784 district rows, each carrying seven integers,
  and the six category scores sum to the printed overall on all 784. The 36 state
  labels assemble into contiguous blocks with no state re-entering.
- `scratch/pgid_map.json` holds every PGI-D name that is not an exact match: 62
  spelling aliases, 19 rollups, 4 exclusions. Each entry carries the LGD code and the
  state, and the five renames cite their notification.
- `scratch/join_pgid.py` joins on the LGD code and writes `src/pgid.json`: 719 report
  rows into 705 districts, 61 post-frame districts held out, 4 excluded, and the
  accounting must balance to 784 or the script fails.
- A parent's score is the unweighted mean of every report row that maps to it, its own
  row included, with the child spread kept. `src/pgid.json` records the rows, the
  minimum, the maximum and which children were rolled up.
- `rebuild_data.py` replaces the NFHS-5 attainment proxy with the PGI-D overall score
  and exports `DATA.pgid` (the 215 and 433 point bounds, the row counts, the held-out
  count), which the page reads instead of recomputing them.
- The dimension table, the limitations table, the method row, the sources table, the
  district card and the dimension key all stop describing an attainment proxy.
- Gates C13 (manifest completeness and hash), C14 (the Ministry's voluntary-upload
  caveat on the source row, in the method note and on the card) and C15 (rollup
  integrity and the row accounting) are new.

## Bucket 2B clarity pass and footprint flag

- The dimension is labelled "Schooling (MoE PGI-D)" on the card, in the dimension table and in the dimension key; the chip label is "Schooling". The card explains what the index scores and why it diverges from the NFHS-5 attainment figure the page used before.
- `rebuild_data.py` sets `school_footprint` on every row: `folded_children` where verified children are averaged in, `residual_current_boundary` where the state has report rows for districts created after this frame that are not folded in, and `current` otherwise. The row list marks those rows and the card names the count.
- Rajasthan's eight new districts are folded into their published parents: Balotra and Phalodi into Jodhpur, Didwana-Kuchaman and Beawar into Ajmer, Deeg into Bharatpur, Khairthal-Tijara and Kotputli-Behror into Jaipur, Salumbar into Udaipur. Five parents move and no band changes.
- Mumbai II is mapped to Mumbai (LGD 482): the report names its other Mumbai row Mumbai (Suburban) in full, and the pairing makes Maharashtra 36 report rows to 36 frame rows. Mumbai now carries a school score.
- Held out falls from 61 to 53, joined rises to 728, and the accounting still balances to 784.

## Bucket 3 on fix/pmo-audit-gates

- `reproduce.py` verifies the SHA-256 of every cached input against `src/manifest.json`,
  rebuilds the district table from those cached files with the seeds pinned to the
  register code, writes the canonical payload to `data/data_709.json`, and writes
  `data_manifest.json` with a top-level SHA-256 seal over everything else in it.
  Nothing in it carries a timestamp, so two cold runs produce identical bytes.
- The seal is printed in the Version table and in the page footer, and the paragraph
  under the Version table states the command and its boundary: it reproduces the
  scored tables, the intervals, the sensitivity table and the bands, not the compiled
  page.
- Gate R1 runs the command twice, compares both files byte for byte, checks the payload
  hash against the manifest, and checks that the built page body carries that seal and
  no unfilled placeholder.
- The footer names the Ministry of Education PGI-D 2025-26 among the sources.
- `pgid.pdf` carries its upstream URL and the result of the byte comparison against it.
