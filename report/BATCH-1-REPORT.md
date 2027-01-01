# Batch 1: map polygon keys and the three missing LGD codes

Branch `fix/pmo-audit-gates`. Scoring (`appRuntime.ts:219`), ranking (`:305`, `:601`, `:647`) and Gate C provenance are untouched. Frame stays at 709 districts; no row was added or removed.

## What changed

**1. Polygon keys.** `src/make_map.py` keyed every polygon by `dist_lgd`, and the two Pakistan-administered districts both carry 0, so Mirpur overwrote Muzaffarabad. Keys are now the register code where it is greater than zero, and `X-<state code>-<name>` where it is zero. Result: 785 register polygons, 787 paths in all, no two rows on one key.

**2. Both code-0 polygons render.** Muzaffarabad (4,814 km²) is drawn again. Both it and Mirpur are unfilled, carry a `No public survey coverage` title and `data-k="nocoverage"`, and the legend now counts the polygons left unfilled (78: the two of them plus 76 register districts with no row in the frame).

**3. Undivided parents.** A row whose figures describe a district that has since split has no single register code. Two such rows exist and both are now drawn as a dashed outline over their successors, never filled, with `parent_of` in the data:

- `Warangal` (2011 population 3,512,576) is the undivided district, not the current 522. Key `PARENT-522-686`, over 522 Warangal and 686 Hanumakonda.
- `Jaintia Hills` (2011 population 395,124) is the undivided district, not one of the children. Key `PARENT-275-657`, over 275 West Jaintia Hills and 657 East Jaintia Hills. No child figures were invented; the row keeps its own 2011 figures.

**4. The three missing codes, checked against the register.**

- Warangal Urban → **686**, which the register calls Hanumakonda, centroid 79.53E 18.06N. That is the urban successor.
- Warangal Rural → **522**, which the register calls Warangal, centroid 79.75E 17.87N.
- **Correction to the brief: 685 is not Warangal, it is Kamareddy** (centroid 78.06E 18.33N). Using 685 would have put Warangal's figures on the wrong district.
- Jaintia Hills: the register holds only 275 (West, centroid 92.29E 25.48N) and 657 (East, 92.47E 25.26N), so there is no code for the parent and none was invented.

All three rows are recorded in `src/lgd_codes.json` with their `how` note; the two parents sit in a new `parent` list with the reason.

## Consequence the author should see before Batch 2

Fixing Warangal Rural's code lets the CGWB water series join to it (district 522, 555 samples, safety 99.8). That changes its data, not the formula:

| District | Score | Dimensions | Rank |
|---|---|---|---|
| Warangal Rural | 47.4 → 53.9 | 4 → 5 | 365 → 235 |
| Warangal Urban | 57.5 (unchanged) | 4 (unchanged) | 167 (unchanged) |

Because one row moved up 130 places, 130 other districts shift by exactly one rank. `counts` moves water 665 → 667, five-dimension rows 74 → 75, four-dimension rows 18 → 17. Nothing else in the frame changed: the DATA comparison over all 709 rows shows exactly two rows with substantive edits, and `latent` and `stable_top` are byte-identical.

If that rank movement is not wanted in this batch, the alternative is to leave Warangal Rural without a code, which puts Gate D1 back to failing.

## Verification

`node tests/test_pmo_audit_gates.js`: **9 of 22 pass** (was 6 of 21; the 22nd check is the new map gate).

- Gate D: 5 of 5. D1 every district resolves to a polygon through an explicit key; D5 no two polygons share a key.
- Gate M (new): 1 of 1. 787 polygons drawn, 2 parent outlines, 78 marked as no public survey coverage.
- Gates A, B, C unchanged and still failing exactly as before: A 0/3, B 1/4, C 2/6.

Rendered area: 785 register polygons covering **3,289,920 km²** (unchanged from the audit), now including Muzaffarabad's 4,814 km² and Mirpur's 3,634 km². The two parent outlines overlay their children (3,426 km² and 3,829 km²) and add no new area.

Visual checks, from the regenerated polygons:

- `report/map_jk.png`: Jammu and Kashmir and Ladakh, both code-0 polygons drawn and labelled, the external outline continuous with no cutout along the Line of Control.
- `report/map_full.png`: all 787 polygons, the official claim extent intact.
- `report/map_parents_zoom.png`: both parent outlines sitting exactly over 522+686 and 275+657, neither swapped.

## Not done, on purpose

- `East Jantia Hills` is still misspelled. The district name seeds the bootstrap, so renaming it changes that district's interval. That belongs in a batch that is allowed to touch ranking.
- No publish. The page is still generation 43 until the author says otherwise.
