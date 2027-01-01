#!/usr/bin/env python3
"""v1.1.1 Visual, Mobile Overflow, Peer Table & Gate 38 Accounting Fix.

Run on branch `feat/v1.1-ux-editorial` (touches ZERO data or manifest files;
data seal 05b04ba82896de86225d2d85b88b8a2f89022cacddb57a7e444d5fda22782418 unchanged).
"""
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

FIX_CSS = '\n/* ============================================================================\n   v1.1.1 Visual & Mobile Overflow Fixes (preserves all data & seal)\n   1. Prevent sticky #idx from occluding Decision Card top / score digits\n   2. Fix 478px horizontal overflow at 390px viewport (hashes, .cov, grid min-w)\n   3. Keep Band-1 .peer-tbl horizontally scrollable on mobile (~340px vs 4587px)\n   ============================================================================ */\n\n/* 1. Non-sticky jump bar: never clips Decision Card score or Band pills */\n#idx {\n  position: static !important;\n  top: auto !important;\n  z-index: auto !important;\n  margin: 0 0 8px;\n}\n\n.dc-card {\n  padding: 30px 30px 26px;\n  scroll-margin-top: 20px;\n  max-width: 100%;\n  overflow-x: clip;\n}\n.dc-top {\n  padding-top: 2px;\n}\n.dc-top > * {\n  min-width: 0;\n  max-width: 100%;\n}\n.dc-scorebox .a-score {\n  margin: 0;\n  padding-top: 2px;\n}\n.dc-scorebox .a-score b {\n  display: inline-block;\n  line-height: 1.15;\n  padding-top: 2px;\n}\n\n/* 2. Kill every 390px horizontal overflow culprit (64-char hashes, nowrap, grid items) */\nhtml, body, #root, .wrap {\n  max-width: 100%;\n}\n.wrap > *, section, .dc-body > *, .dc-aside, .dc-peers, .row > *, .ask > * {\n  min-width: 0;\n  max-width: 100%;\n}\n.decl td.n,\n#hashes td,\n#manifest-table td,\nfooter code,\n.hash,\nsection code {\n  white-space: normal !important;\n  overflow-wrap: anywhere !important;\n  word-break: break-all !important;\n}\n.cov, .p10 {\n  white-space: normal !important;\n  overflow-wrap: anywhere;\n}\n.dbar-raw {\n  overflow-wrap: anywhere;\n}\n.table-scroll {\n  display: block;\n  width: 100%;\n  max-width: 100%;\n  overflow-x: auto;\n  -webkit-overflow-scrolling: touch;\n}\n\n/* 3. Keep Band-1 .peer-tbl compact & horizontally scrollable on mobile (never 4,587px vertical stack) */\n@media (max-width: 780px) {\n  .dc-card {\n    padding: 20px 14px;\n  }\n  .dc-scorebox {\n    min-width: 0;\n    width: 100%;\n    text-align: left;\n  }\n  .dc-scorebox .a-score b {\n    font-size: 42px;\n  }\n  .search-bar input {\n    min-width: 0;\n    width: 100%;\n    max-width: 100%;\n  }\n  .dbar {\n    grid-template-columns: 72px minmax(0, 1fr) 58px;\n    gap: 6px 8px;\n  }\n  th {\n    white-space: normal;\n  }\n  /* Override legacy docs/app.css mobile table hacks + stackWideTables() for .peer-tbl */\n  .table-scroll table.peer-tbl {\n    display: table !important;\n    width: max-content !important;\n    min-width: 100% !important;\n    max-width: none !important;\n    overflow: visible !important;\n    border-collapse: collapse;\n  }\n  .table-scroll table.peer-tbl thead {\n    display: table-header-group !important;\n    width: auto !important;\n  }\n  .table-scroll table.peer-tbl tbody {\n    display: table-row-group !important;\n    width: auto !important;\n  }\n  .table-scroll table.peer-tbl tr {\n    display: table-row !important;\n    border-top: 0 !important;\n    padding: 0 !important;\n  }\n  .table-scroll table.peer-tbl th,\n  .table-scroll table.peer-tbl td {\n    display: table-cell !important;\n    width: auto !important;\n    max-width: none !important;\n    white-space: nowrap !important;\n    padding: 7px 8px 7px 0 !important;\n    border-bottom: 1px solid var(--rule-soft) !important;\n    font-size: 12px !important;\n    vertical-align: middle !important;\n  }\n  .table-scroll table.peer-tbl td:before {\n    content: none !important;\n    display: none !important;\n  }\n  .table-scroll table.peer-tbl th:first-child,\n  .table-scroll table.peer-tbl td:first-child {\n    position: sticky;\n    left: 0;\n    z-index: 2;\n    background: var(--surface);\n    padding-right: 10px !important;\n    box-shadow: 2px 0 6px -2px rgba(24, 22, 17, 0.08);\n  }\n  .table-scroll table.peer-tbl tr.is-anchor td:first-child {\n    background: var(--surface-alt);\n  }\n  /* Ensure non-stacked 2-3 column tables also fit 390px cleanly */\n  table:not(.peer-tbl):not([data-stack]) {\n    width: 100% !important;\n    max-width: 100% !important;\n    table-layout: auto;\n  }\n  table:not(.peer-tbl):not([data-stack]) td,\n  table:not(.peer-tbl):not([data-stack]) th {\n    overflow-wrap: anywhere;\n    word-break: break-word;\n  }\n}\n'


def patch_css():
    marker = "v1.1.1 Visual & Mobile Overflow Fixes"
    for path in ("v1_1_design.css", "docs/app.css"):
        if not os.path.exists(path):
            print(f"[SKIP missing] {path}")
            continue
        txt = open(path, encoding="utf-8").read()
        if marker in txt:
            print(f"[SKIP already applied] {path}")
            continue
        open(path, "w", encoding="utf-8").write(txt.rstrip() + "\n\n" + FIX_CSS.strip() + "\n")
        print(f"[UPDATED] {path}")


def patch_gate38_helper():
    """Print the exact Gate 38 JS extraction snippet so parts-sum AND exact-77
    are both verified against the v1.1 legend text."""
    snippet = r"""
// Drop this legend parser into Gate 38 in tests/test_dom_gates.py:
// Extracts shaded, pale, optional no-polygon, AND printed total, then verifies:
//   parts_sum === 707  AND  parts_sum === printed_total  AND  default_shaded === 638  AND  all_eight_shaded === 77
const mShaded = t.match(/(\d+)\s+districts shaded in bands/);
const mPale   = t.match(/(\d+)\s+districts stay pale/);
const mNoPoly = t.match(/(\d+)\s+lack a boundary polygon/);
const mTotal  = t.match(/Total active frame:\s*(\d+)\s*districts/);
const shaded  = mShaded ? +mShaded[1] : null;
const pale    = mPale   ? +mPale[1]   : null;
const nopoly  = mNoPoly ? +mNoPoly[1] : 0;
const printed = mTotal  ? +mTotal[1]  : null;
const partsSum = (shaded !== null && pale !== null) ? (shaded + pale + nopoly) : null;
return JSON.stringify({
  sum: (partsSum !== null && printed !== null && partsSum === printed) ? partsSum : null,
  shaded, pale, nopoly, partsSum, printed
});
"""
    print("\n=== GATE 38 STRICT PARTS-ACCOUNTING PARSER ===")
    print(snippet.strip())


if __name__ == "__main__":
    patch_css()
    patch_gate38_helper()
    print("\nDONE. Next:")
    print("  1. Update Gate 38 in tests/test_dom_gates.py with the parts-sum parser above (asserting partsSum == 707 AND partsSum == printed AND all_eight shaded == 77).")
    print("  2. Add a 390px overflow + score-visibility check: assert scrollWidth <= 390, innerWidth == 390, peer-tbl height < 600, and .a-score b top >= .dc-card top.")
    print("  3. Run: python3 make_source.py && cp src/app.css docs/app.css && npx esbuild src/main.tsx --bundle --format=iife --target=es2020 --outfile=docs/main.js")
    print("  4. Verify `git diff data/ data_manifest.json src/manifest.json` is EMPTY.")
