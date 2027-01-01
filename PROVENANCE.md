# Provenance of the page source

The page is not written as a template. It is built, and this file says how, so that an auditor can see every step between the data and the words on the screen.

## The chain

1. `src/standalone_export.html` (545 KB) is the original standalone build of the app. It is the only record of the runtime, and two scripts read it: `make_source.py` takes its stylesheet (lines 7 to 183), its markup (186 to 359) and its script (361 to 1041), and `reproduce.py` takes the same script slice to recover the `const DATA` the rebuild starts from. A committed copy lives at `src/standalone_export.html`, which is the path the manifest pins and the one `paths.resolve` falls back to; the manifest keeps the original file name in its `file` label.
2. `src/base_v35.html` (72 KB) is the working template the markup is replaced with. It carries about 50,000 characters of prose, roughly 85 per cent of what the finished page says.
3. `make_source.py` assembles the page: it stamps the manifest digest and the seal, splices in the explain blocks, applies `render_patch.js` for the map, and then runs the editorial chain.
4. The editorial chain is a sequence of ordered find-and-replace modules, applied in this order: `src/editorial.py` (93 KB, the largest), `src/rewrites.py`, `rewrites2.py`, `rewrites3.py`, `rewrites4.py`, `src/repair_blocks.py`, `src/bmad_section.py`, `src/rewrites5.py`, `fixes46.py`, and finally `copyedit.py`. Each replacement asserts that it matches exactly once, so a text edit that does not match stops the build rather than being skipped silently, and nothing can apply twice.
5. `src/appData.ts`, `src/appRuntime.ts` and `src/app.css` are the outputs of the chain. `src/main.tsx` is the fourth source: it installs the error handler, decodes the markup into `#root` and calls `bootApp()`.
6. `docs/main.js` is the build output of those sources, not a hand-maintained file. It is produced by `npx esbuild src/main.tsx --bundle --format=iife --target=es2020 --outfile=docs/main.js`. esbuild is pinned exactly in `package.json` and `package-lock.json` (0.24.2 at the time of writing), and `node_modules/` is ignored by git. Build it with `npm ci && npx esbuild ...` and it reproduces.

## Why the bundle must never be hand-patched again

Until 1 January 2027 `docs/main.js` was edited by hand. Each edit replaced the markup blob and the runtime strings and left the `const DATA` literal alone, so the published page kept the original export's scores while the markup it printed carried a seal spliced in from the rebuilt manifest. The page printed a fingerprint for data it was not running, and 621 of 709 district scores disagreed with `data/data_709.json`. The seal check could not catch it, because the seal is a literal string in the markup rather than a digest of the script's own data.

Two rules follow, and they are not optional:

- Never edit `docs/main.js`. Edit `src/` and rebuild.
- Every deploy compares the rendered text of each row against `data/data_709.json`, district by district, all 709, before the seal string, the row count or anything cosmetic is checked. Not `window.__rows[i].r.score`, which is the payload copied into the row and therefore the payload compared with itself: the number the reader sees. That comparison is the one that would have caught it, and on 1 January 2027 it caught the same fault a second time, when the page printed a runtime score the seal did not cover for 621 districts. `COMPOSITE-RULE.md` records that fault and its fix.

## What this means for editing

There is no prose file to edit in one place. A sentence is changed by adding or amending a replacement in the module that owns that passage, then rebuilding, then running the gates. The replacement modules are the prompts in the sense that matters: they are the instructions that produced the words, in order, with the original text on one side and the new text on the other.

That is a known weakness, not a design. Replacing the chain with templates and Markdown content is scoped as the v1.1 refactor and is not done here.

## The tests that guard it

- `tests/test_pmo_audit_gates.js` runs the source gates over the assembled page and the data, including the prose claims that must match the numbers.
- `tests/test_dom_gates.py` runs 8 whole-document gates against a served copy in headless Chrome.

Both are described in `README.md`, and both pass on the committed build.

How each publisher was reached, and what stopped the routes that did not work, is recorded in [SOURCE-ACCESS.md](SOURCE-ACCESS.md).
