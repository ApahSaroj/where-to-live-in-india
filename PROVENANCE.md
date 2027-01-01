# Provenance of the page source

The page is not written as a template. It is built, and this file says how, so that an auditor can see every step between the data and the words on the screen.

## The chain

1. `src/standalone_export.html` (545 KB) is the original standalone build of the app. It is the only record of the runtime, and two scripts read it: `make_source.py` takes its stylesheet (lines 7 to 183), its markup (186 to 359) and its script (361 to 1041), and `reproduce.py` takes the same script slice to recover the `const DATA` the rebuild starts from. A committed copy lives at `src/standalone_export.html`; the build reads `inputs/where-to-live-d65cb912.html`, which is the same bytes and is hash-pinned in the manifest.
2. `src/base_v35.html` (72 KB) is the working template the markup is replaced with. It carries about 50,000 characters of prose, roughly 85 per cent of what the finished page says.
3. `make_source.py` assembles the page: it stamps the manifest digest and the seal, splices in the explain blocks, applies `render_patch.js` for the map, and then runs the editorial chain.
4. The editorial chain is a sequence of ordered find-and-replace modules, applied in this order: `src/editorial.py` (93 KB, the largest), `src/rewrites.py`, `rewrites2.py`, `rewrites3.py`, `rewrites4.py`, `src/repair_blocks.py`, `src/bmad_section.py`, `src/rewrites5.py`, `fixes46.py`, and finally `copyedit.py`. Each replacement asserts that it matches exactly once, so a text edit that does not match stops the build rather than being skipped silently, and nothing can apply twice.
5. `src/appData.ts`, `src/appRuntime.ts` and `src/app.css` are the outputs, and `docs/main.js` is the published bundle.

## What this means for editing

There is no prose file to edit in one place. A sentence is changed by adding or amending a replacement in the module that owns that passage, then rebuilding, then running the gates. The replacement modules are the prompts in the sense that matters: they are the instructions that produced the words, in order, with the original text on one side and the new text on the other.

That is a known weakness, not a design. Replacing the chain with templates and Markdown content is scoped as the v1.1 refactor and is not done here.

## The tests that guard it

- `tests/test_pmo_audit_gates.js` runs 30 source gates over the assembled page and the data, including the prose claims that must match the numbers.
- `tests/test_dom_gates.py` runs 8 whole-document gates against a served copy in headless Chrome.

Both are described in `README.md`, and both pass on the committed build.
