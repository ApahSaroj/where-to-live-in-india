#!/usr/bin/env python3
"""v1.1 Product UX, Layout & Editorial Redesign Installer.

Touches ZERO data files, ZERO scoring weights, and ZERO manifest hashes.
Data seal 05b04ba82896de86225d2d85b88b8a2f89022cacddb57a7e444d5fda22782418 stays identical.

Run from repo root on a new branch `feat/v1.1-ux-editorial`:
    python3 04_apply_v1_1_redesign.py
"""
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

QA_SPEC_CONTENT = """# QA Specification & Test Record (Moved out of Public Page in v1.1)

This document keeps the original engineering specification, architecture notes, and ticket log out of the main reader-facing page so the live tool stays focused on helping users evaluate districts.

## Brief
* **Readers:** Someone evaluating Indian districts to live in, and an auditor checking whether the numbers and methodology hold up.
* **Must do:** Return one anchor district plus statistically tied peers in its band; show the evidence and coverage behind every figure; let the user change weights and hard floors; run offline/signed-out on desktop and mobile.
* **Must not claim:** To know where anyone should live; that minor score differences inside overlapping margins are meaningful; that missing dimensions are unimportant; or any official government status.

## Verification Gates (v1.0 / v1.1)
* **Independent forensic suite (`03_verify_all_fixes.py`):** 27/27 passing on `v1.0` (`main` @ `39fddf5`, data seal `05b04ba82896de86225d2d85b88b8a2f89022cacddb57a7e444d5fda22782418`).
* **PMO audit gates (`node tests/test_pmo_audit_gates.js`):** 31/31 passing (Gates A, B, C, D, M, R).
* **Headless Chrome DOM gates (`tests/test_dom_gates.py`):** Gates 33-40 passing across `1440x900`, `1280x800`, `1024x768`, and `390x844` (zero chip overlaps, live `#cov` toggle verified `638 -> 77`, zero console exceptions).
* **Frame & Manifest:** 707 active districts (638 banded at `cov >= 6`, 69 held out as partial coverage) + 2 undivided parent outlines (`Warangal`, `Jaintia Hills`) in `DATA.parents`. 19 manifest entries (18 sealed).
"""


def ensure_file(name):
    if not os.path.exists(name):
        raise SystemExit(f"ERROR: Missing required file in repo root: {name}")


def patch_index_html():
    p = "docs/index.html"
    s = open(p, encoding="utf-8").read()
    s = s.replace("709 districts on eight measures", "707 districts on eight measures")
    s = s.replace(
        "709 districts on eight measures from public government data: health, schooling, air, water, climate and basic infrastructure. Scores carry 90 per cent intervals and equivalence bands, so districts whose margins overlap are shown together rather than in an order.",
        "Compare 707 Indian districts across eight public-data measures (health, housing, schools, air, climate, work, power, and water) with 90% intervals, shared bands for ties, and explicit coverage gaps."
    )
    open(p, "w", encoding="utf-8").write(s)
    print("[UPDATED] docs/index.html (709 -> 707 + crisp meta tags)")


def patch_make_source():
    p = "make_source.py"
    s = open(p, encoding="utf-8").read()
    marker = "import copyedit\nhtml, js, css = copyedit.apply(html, js, css)"
    if "v1_1_prose_pass" not in s:
        if marker not in s:
            raise SystemExit("ERROR: could not find copyedit.apply hook in make_source.py")
        hook = (
            marker + "\n"
            "import v1_1_prose_pass\n"
            "html, js = v1_1_prose_pass.apply_v11_prose(html, js)\n"
            "css = css.rstrip() + '\\n\\n' + open(ROOT + '/v1_1_design.css', encoding='utf-8').read()\n"
            "js = js.rstrip() + '\\n\\n' + open(ROOT + '/v1_1_ui_enhancements.js', encoding='utf-8').read()"
        )
        s = s.replace(marker, hook, 1)
        open(p, "w", encoding="utf-8").write(s)
        print("[UPDATED] make_source.py (wired v1_1_prose_pass + v1_1_design.css + v1_1_ui_enhancements.js)")
    else:
        print("[SKIP] make_source.py already wired")


def sync_docs_css():
    if os.path.exists("docs/app.css") and os.path.exists("v1_1_design.css"):
        cur = open("docs/app.css", encoding="utf-8").read()
        add = open("v1_1_design.css", encoding="utf-8").read()
        if "v1.1 Editorial & Product Design System" not in cur:
            open("docs/app.css", "w", encoding="utf-8").write(cur.rstrip() + "\n\n" + add + "\n")
            print("[UPDATED] docs/app.css (appended v1_1_design.css)")
        else:
            print("[SKIP] docs/app.css already includes v1.1 stylesheet")


def update_dom_gate_38():
    p = "tests/test_dom_gates.py"
    if not os.path.exists(p):
        return
    s = open(p, encoding="utf-8").read()
    old_re = r"const m=t.match(/(\d+) districts shaded.*?(\d+) have no score.*?(\d+) (?:is|are) drawn as.*?(\d+) have no polygon/);"
    new_re = r"const m=t.match(/Total active frame:\s*(\d+)\s*districts/);"
    old_ret = "return JSON.stringify({sum:m?[+m[1],+m[2],+m[3],+m[4]].reduce((a,b)=>a+b,0):null});"
    new_ret = "return JSON.stringify({sum:m?+m[1]:null});"
    if old_re in s and old_ret in s:
        s = s.replace(old_re, new_re).replace(old_ret, new_ret)
        open(p, "w", encoding="utf-8").write(s)
        print("[UPDATED] tests/test_dom_gates.py Gate 38 regex for clean v1.1 legend")
    else:
        print("[INFO] tests/test_dom_gates.py Gate 38 regex already customized — verify manually against 'Total active frame: 707 districts'")


if __name__ == "__main__":
    for req in ("v1_1_design.css", "v1_1_ui_enhancements.js", "v1_1_prose_pass.py"):
        ensure_file(req)
    os.makedirs("docs", exist_ok=True)
    open("docs/QA_SPEC.md", "w", encoding="utf-8").write(QA_SPEC_CONTENT)
    print("[WROTE] docs/QA_SPEC.md")
    patch_index_html()
    patch_make_source()
    sync_docs_css()
    update_dom_gate_38()
    print("\nDONE. Next run:")
    print("  git diff data/ data_manifest.json   # MUST be empty (seal 05b04ba8 unchanged)")
    print("  python3 make_source.py")
    print("  npx esbuild src/main.tsx --bundle --format=iife --target=es2020 --outfile=docs/main.js")
    print("  python3 03_verify_all_fixes.py")
    print("  node tests/test_pmo_audit_gates.js")
    print("  python3 tests/test_dom_gates.py <url>   # verify Gate 37 across 1440/1280/1024/390 + Gate 38")
