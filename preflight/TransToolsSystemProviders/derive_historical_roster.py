"""Offline-only reproducible roster derivation; no resolver or package load."""
import argparse
from pathlib import Path
import runpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--release-modules", type=Path, required=True)
parser.add_argument("--artifact", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
api = runpy.run_path(str(Path(__file__).with_name("historical_system_probe.py")))
modules = api["load_release_modules"](args.release_modules)
value = api["derive_roster"](args.artifact, modules)
raw = api["encode"](value)
assert api["ROSTER_SHA256"] == api["sha"](raw)
with args.output.open("xb") as out:
    out.write(raw)
print(len(raw), api["sha"](raw))
