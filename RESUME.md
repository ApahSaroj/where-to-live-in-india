# Resume here

Branch `fix/forensic-audit-v1`. `main` is untouched at `6db6392` and must stay there
until the user signs off on the final stdout.

## State

All four approved items are done, each in its own commit:

| # | item | commit |
|---|------|--------|
| 1 | real IMD coordinates in `src/wmo.json` for all 405 stations (392 parsed inline, 13 from the coordinate row above each header), circular fallback deleted, `climate_by_lgd.json` rebuilt, `data_709.json` rebuilt from it, manifest refreshed | `bd9c2b1`, `2773aee` |
| 2 | `data/published_ranking_709.csv` regenerated from the runtime's own render, bands only at cov >= 6 | `c1e8e57` |
| 3 | `DATA['parents']` = 2 (Warangal, Jaintia Hills) | `c1e8e57` |
| 4 | gate 38 can no longer pass on a click that does nothing | `9af0bb8` |

Suites on the current tree: `03_verify_all_fixes.py` 27/27, `tests/test_pmo_audit_gates.js`
31/31, DOM gates 33-40 all pass. Raw stdout is in `VERIFY_ALL_STDOUT.txt`.

If a station ever loses its coordinates, `parse_imd_coords.py` fails and names it, and
P0-20 fails if `data_709.json` ever disagrees with `climate_by_lgd.json` on a station
or a distance.

## Exact next step

1. Publish this branch (push, then rebuild `docs/` if anything under `src/` changes) and
   compare the rendered district scores against `data/data_709.json` record-to-record
   before anything cosmetic.
2. Hand the stdout and the page to the user. Do not merge to `main` until he signs off.
3. After sign-off: `git checkout main && git merge --ff-only fix/forensic-audit-v1 &&
   git push origin main`, then confirm the live page's seal matches
   `05b04ba82896de86225d2d85b88b8a2f89022cacddb57a7e444d5fda22782418`.

## If a rebuild is needed

`python3 parse_imd_coords.py && python3 01_fix_water_and_climate.py && python3 reproduce.py && python3 make_source.py && npx esbuild src/main.tsx --bundle --format=iife --target=es2020 --outfile=docs/main.js && node tools/make_published_csv.js`.
Never hand-patch `docs/main.js`.
