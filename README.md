# Where to live in India, measured honestly

A district-level composite for India built from public government series, with 90 per cent intervals, equivalence bands, and deterministic SHA-256 reproduction. 709 districts, eight dimensions, no imputed cells.

Live page: https://apahsaroj.github.io/where-to-live-in-india/

The page answers one question: where in India should you live? It returns one district, plus the districts the data cannot tell apart from it. It does not tell you where to live. It shows what the data supports, what it cannot separate, and what it never measured.

## The frozen build

| | |
|---|---|
| Generation | 47, release candidate 1 |
| Git tag | `v1.0-audit-rc1` |
| Hosted revision (Instinct) | `filerevision-01MB7M7ZF47PCDBNCXYQV16AJP` |
| Input manifest digest (`src/manifest.json`) | `790bda2970832b0f7f5ac663922d998f02c7fdca23b11cf543c4f1df33729491` |
| Scored data payload (`data/data_709.json`) | `e3c560c9aadd481f0f7ecb4455c5471b3a2013dcab46562dd95daea0ac8902f8` |
| Data seal (`data_manifest.json`) | `dbe3eddfeabd1cd5494af5236deacd95432bbd5aaa4e5e82a6c6fd9841841fe4` |

The seal is the SHA-256 of the body of `data_manifest.json`, which is the manifest without its own `seal` field, serialised with sorted keys and no whitespace. The page prints it in the footer and in the Version table. If your rebuild prints a different seal, the rebuild is not this build.

## Cold reproduction

Three commands on a machine with Python 3 and nothing else installed:

```
python3 fetch_inputs.py
python3 reproduce.py
python3 make_source.py
```

`fetch_inputs.py` downloads the 365 MB raw-input archive from this repository's `v1.0-audit-rc1` release, unpacks it to the absolute paths recorded in `src/manifest.json`, and verifies all 13 inputs by SHA-256 and byte count. `reproduce.py` rebuilds the scored data from those inputs, verifies the same 13 hashes, writes `data/data_709.json` and `data_manifest.json`, and prints the payload hash and the seal. `make_source.py` rebuilds the page source from the scored data and the manifest.

A correct cold run ends with:

```
OK: 13 inputs verified, 709 districts, 709 with a score
payload sha256: e3c560c9aadd481f0f7ecb4455c5471b3a2013dcab46562dd95daea0ac8902f8
manifest seal: dbe3eddfeabd1cd5494af5236deacd95432bbd5aaa4e5e82a6c6fd9841841fe4
```

## The audit gates

Two suites, both runnable offline once the inputs are in place.

```
node tests/test_pmo_audit_gates.js        # 30 source gates over the assembled page and the data
python3 tests/test_dom_gates.py <url>     # 8 whole-DOM gates against a served copy, headless Chrome
```

The source gates cover the input manifest, the district frame, the scoring arithmetic, the interval draws, the coverage counts, the prose claims that must match the data, and the seal. The DOM gates cover the whole assembled document, including closed folds: no stale prose strings anywhere, the uncertainty anchor agreeing with the answer block, the empty-state behaviour when no district survives a filter, zero chip text collisions across four viewport widths, the map legend accounting for all 709 rows, and the seal matching the footer.

## What the index does not measure

- Rent, wages, safety, and a family network. None is measured at district level in India, and none is in the score.
- Water safety beyond iron, arsenic and uranium. Fluoride and nitrate are empty on all 174,635 sampled rows, so fluoride belts and nitrate plumes sit outside the water dimension.
- Anything after 2011 in housing, and anything after 2021 in most survey series. Each figure carries its year on the row.
- The quality of the school system as children experience it. The schooling dimension is the Ministry of Education's own district index, which districts upload themselves.
- Where a person will be happy. That is not a district-level measurement.

## Licence and provenance

Code: MIT, copyright 2027 ApahSaroj and Gunngun Studio. See `LICENSE`.

Data provenance, in full: government open data under GODL-India (NFHS-5, Census 2011, CGWB, IMD, CPCB, Ministry of Education, Jal Jeevan Mission); district boundaries from Datameet and ramSeraph under CC0; water safety thresholds from BIS IS 10500:2012.
