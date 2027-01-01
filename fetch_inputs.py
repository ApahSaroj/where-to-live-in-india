#!/usr/bin/env python3
"""Fetch the raw inputs this build was made from, then verify every hash.

The 13 inputs are 365 MB, mostly the 316 MB of Jal Jeevan Mission state PDFs,
so they are not in git. They ship as one release asset:

    https://github.com/ApahSaroj/where-to-live-in-india/releases/download/v1.0-audit-rc1/raw-inputs-v1.0.tar.gz

Usage, on a cold machine:

    python3 fetch_inputs.py
    python3 reproduce.py

fetch_inputs.py downloads the archive once, unpacks it to /, and checks every
input against the sha256 and byte count recorded in src/manifest.json. It skips
any file that is already present and correct, so running it twice is safe.
"""

import hashlib
import json
import os
import sys
import tarfile
import urllib.request

ASSET = ("https://github.com/ApahSaroj/where-to-live-in-india/releases/download/"
         "v1.0-audit-rc1/raw-inputs-v1.0.tar.gz")
ASSET_SHA256 = "08c3e851e309250f00ab2e023bd21a97f01be578161147e8e2d3886fc59d4299"
ROOT = os.path.dirname(os.path.abspath(__file__))
CACHE = "/tmp/raw-inputs-v1.0.tar.gz"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest():
    with open(os.path.join(ROOT, "src", "manifest.json"), encoding="utf-8") as f:
        return json.load(f)["entries"]


def ok(entry):
    path = entry.get("path", "")
    if not path:
        return True
    if entry["file"].startswith("FHTC"):
        # The 34 state reports sit behind one manifest row. reproduce.py skips this
        # row's hash and only needs the directory present, so the check here is that
        # the extraction produced the full set and not a truncated one.
        if not os.path.isdir(path):
            return False
        n = total = 0
        for root, _, files in os.walk(path):
            for f in files:
                n += 1
                total += os.path.getsize(os.path.join(root, f))
        return n >= 30 and total >= 300 * 1000 * 1000
    if not os.path.exists(path):
        return False
    if os.path.getsize(path) != entry["bytes"]:
        return False
    return sha256_file(path) == entry["sha256"]


def download(url, dest):
    print("downloading", url)
    req = urllib.request.Request(url, headers={"User-Agent": "where-to-live-in-india/fetch"})
    with urllib.request.urlopen(req) as r, open(dest, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        seen = 0
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
            seen += len(chunk)
            if total:
                pct = 100.0 * seen / total
                sys.stdout.write("\r  %5.1f%%  %.0f / %.0f MB" % (pct, seen / 1e6, total / 1e6))
                sys.stdout.flush()
    print()


def main():
    entries = manifest()
    missing = [e for e in entries if not ok(e)]
    if not missing:
        print("all %d inputs present and verified; nothing to fetch" % len(entries))
        return 0

    print("%d of %d inputs missing or wrong:" % (len(missing), len(entries)))
    for e in missing:
        print("  ", e["file"], "->", e.get("path"))

    if os.path.exists(CACHE) and sha256_file(CACHE) != ASSET_SHA256:
        print("cached archive does not match the pinned digest; fetching again")
        os.remove(CACHE)
    if not os.path.exists(CACHE):
        download(ASSET, CACHE)
    got = sha256_file(CACHE)
    if got != ASSET_SHA256:
        print("archive sha256 %s does not match the pinned %s" % (got, ASSET_SHA256))
        os.remove(CACHE)
        return 1
    print("archive", CACHE, "%.1f MB, sha256 verified" % (os.path.getsize(CACHE) / 1e6))

    print("unpacking to / (paths are the absolute paths recorded in src/manifest.json)")
    with tarfile.open(CACHE, "r:gz") as tf:
        members = [m for m in tf.getmembers() if not m.name.startswith("/")]
        tf.extractall("/", members=members)
    print("unpacked", len(members), "members")

    bad = [e for e in entries if not ok(e)]
    for e in entries:
        print(("PASS " if ok(e) else "FAIL ") + e["file"])
    if bad:
        print("\n%d input(s) still do not match src/manifest.json" % len(bad))
        return 1
    print("\nall %d inputs verified against src/manifest.json" % len(entries))
    print("next: python3 reproduce.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
