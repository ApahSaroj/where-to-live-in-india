# QA Specification & Test Record (Moved out of Public Page in v1.1)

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
