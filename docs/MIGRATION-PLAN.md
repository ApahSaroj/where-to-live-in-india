# Migration plan: make the repo self-contained

Frozen things that must not move: the tag `v1.0-audit-rc1` (commit d29147d), payload `88750a42…`, seal `fccd7d25…`. The seal is computed over the body of `data_manifest.json`, so prose, paths and new files cannot change it. Only editing `data/data_709.json` or `data_manifest.json` can.

Manifest digest `790bda29…` is the SHA-256 of `src/manifest.json`. It changes only if that file is edited.

## Item 1. METHODOLOGY.md

Write from the code, not from memory: `rebuild_data.py` for the arithmetic, `src/manifest.json` for the sources, sections 02 to 14 of the built page for the caveats.

Covers, per dimension: the indicators, the government table and year, the normalisation endpoints, the weight, the coverage count and what is excluded. Then: the bootstrap interval widths and seeds, the equivalence-band rule, the Fay-Herriot specification that was not run and what ran instead, the BIS IS 10500 thresholds, and the full exclusion list.

Effort: half a day. Risk: low. Seal: no change. Digest: no change.

## Item 2. data/ browseable

- Commit `data/data_709.json` (already tracked, 677 KB).
- Generate `data/districts_709.csv` from it: one row per district, one column per dimension score, interval bounds, band, coverage flag.
- `data/data_dictionary.md`: every column, its type, its unit, its source and its null meaning.

Effort: one to two hours, mostly the dictionary. Risk: low. Seal: no change, the CSV is derived and read-only. Digest: no change.

## Item 3. data/inputs/

Commit what is small and clean: `gw_quality_by_code.csv` (15 KB), the LGD crosswalk (`src/lgd_codes.json`, 112 KB, and `lgd_neighbours.json`, 28 KB), `LGD_Districts.parquet` (34.5 MB, under GitHub's 50 MB warning line but over the 100 MB hard limit? no, under both), `pgid.pdf` (3 MB).

Keep in the release: `jjm/` (316 MB, 34 PDFs), `cgwb2025.pdf` (11 MB, and it is a scanned-style PDF), `nwdp/` (38 MB of raw state CSVs).

`data/README.md` states which file is where and why, with the archive hash.

Effort: one hour. Risk: low. Seal: no change. Digest: no change unless `src/manifest.json` is edited to match new paths.

## Item 4. Relative paths

Three edits:
- `fetch_inputs.py`: extract into `./downloads` beside the script, not into `/`.
- `reproduce.py`: `ROOT = os.path.dirname(os.path.abspath(__file__))`, and resolve each manifest entry by its file name inside that directory rather than by the recorded absolute path.
- `make_source.py` and `rebuild_data.py`: same treatment for the standalone export.

Leave `src/manifest.json` exactly as it is. The absolute `/downloads/...` values are a record of where the files were on the build machine; code should resolve by file name and fall back to the recorded path only if it exists. That keeps the digest `790bda29…` and every published hash intact.

Effort: two to three hours including a genuine cold test in a directory where `/downloads` does not exist. Risk: medium, because it is the path the README promises. Seal: no change. Digest: no change if the manifest is left alone.

## Item 5. Clean source separation

This is the large one and the root cause of the drift.

Today the page is built by `make_source.py` from `src/base_v35.html` (72 KB, carrying 50,415 characters of prose, about 85 per cent of the final text), then rewritten by `src/editorial.py` (93 KB) and five `rewrites*.py` modules plus `repair_blocks.py`, `bmad_section.py` and `fixes46.py`, all of which are ordered find-and-replace pairs. The app's original CSS, markup and script are sliced out of `where-to-live-d65cb912.html` by hardcoded line ranges (7:183, 186:359, 361:1041). Any edit to that export shifts every slice.

The replacements fail closed: each asserts exactly one match, so a second run cannot double-apply. The build is deterministic apart from one clock stamp, the "Build date" row in the Version table, which changes by the minute.

Proposed shape: `src/templates/` holding the markup with named slots, `src/content/` holding the prose as Markdown per section, and a build that renders rather than patches. The app's own CSS and script move into `src/app/` as real files instead of line slices.

Effort: two to three days, and it rewrites the text pipeline that produced the approved page. Risk: high. Seal: no change. Digest: no change. Page bytes: change, so the DOM prose gates would need re-baselining.

Recommendation: do items 1 to 4 now, ship them, and treat item 5 as its own project with the gates re-baselined first.
