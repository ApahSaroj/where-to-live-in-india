"""Resolve every input from inside the repository, not from a machine path.

src/manifest.json records where each file sat on the machine that built this
release. That record is kept as provenance, but code never depends on it: each
input is looked up by file name inside the clone, first in inputs/ and then at
its recorded path if that path happens to exist.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUTS = os.path.join(ROOT, "inputs")


def manifest():
    with open(os.path.join(ROOT, "src", "manifest.json"), encoding="utf-8") as f:
        return json.load(f)["entries"]


def is_tracked(entry):
    """The seven manifest rows that point at files already in the repo."""
    return entry["file"].startswith("src/")


def resolve(entry):
    """Where this entry's file lives in this clone."""
    name = entry["file"]
    if is_tracked(entry):
        return os.path.join(ROOT, name)
    if name.startswith("FHTC"):
        return os.path.join(INPUTS, "jjm")
    local = os.path.join(INPUTS, os.path.basename(name))
    if os.path.exists(local):
        return local
    recorded = entry.get("path", "")
    if recorded and os.path.exists(recorded):
        return recorded
    return local


def export():
    """The standalone app export, which carries the app's markup and script."""
    local = os.path.join(INPUTS, "where-to-live-d65cb912.html")
    if os.path.exists(local):
        return local
    recorded = "/downloads/where-to-live-d65cb912.html"
    return recorded if os.path.exists(recorded) else local
