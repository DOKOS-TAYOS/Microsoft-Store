"""Private TNE candidate assembly: independent projection, then exact-tree check.

No freezing, MakeAppx, signing, installation, network or Store action. A
projection without the exact SDK and installed-license files is incomplete.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

from derive_tne import require, safe_path, sha, file_sha, row, inventory_digest, load_plan, predict
from collect_tne_notices import git_text, material


SUPPLEMENT = "licenses/runtime/cp314-native-supplement"
NOTICE_ROWS = (
    ("OpenBLAS-ILP64-0.3.34.237.2/LICENSE.txt", 46462,
     "7317b3a9eb806cc83a0cc6b1c7c2fbe6018eed556daa9996e6e3a727a2a5bfbe"),
    ("libdivsufsort-lite/NOTICE.txt", 1188,
     "578c8473e2e87f518685f8a1ef647a92e3933f0daf15a4aa7e9476aecfb1b662"),
    ("xxHash/NOTICE.txt", 398,
     "568b93918150d15c819edf317bc248a949723dcf1f7d1c7e1c38635d8813a135"),
)


# CPython 3.14.11 compiles HACL* generated code into python314.dll.
# Opt in for the next candidate only; historical projections stay immutable.
HACL_NOTICE_ROW = (
    "HACL-star/LICENSE.generated-MIT.txt", 1207,
    "998ce04fb8ad9dedb0bc1b44938f8c3dcf1089780fa105ce1c8c30fb5554d78c",
)


def extra_material(hub: Path, *, include_hacl: bool = False) -> dict[str, bytes]:
    selected = NOTICE_ROWS + ((HACL_NOTICE_ROW,) if include_hacl else ())
    return {f"{SUPPLEMENT}/{path}": git_text(hub, f"{SUPPLEMENT}/{path}", h, n)
            for path, n, h in selected}


def project(hub, raw_zip, sdk_notice=None, base_license=None, base_license_sha=None,
            *, include_hacl: bool = False):
    plan = load_plan(hub)
    _, native = predict(raw_zip, plan)
    notices = material(hub, raw_zip, sdk_notice)
    notices.update(extra_material(hub, include_hacl=include_hacl))
    require((base_license is None) == (base_license_sha is None),
            "Installed license and independently reviewed SHA-256 must be supplied together")
    if base_license is not None:
        b = base_license.read_bytes()
        require(0 < len(b) <= 2 * 1024**2 and sha(b) == base_license_sha,
                "Actual installed CPython LICENSE.txt identity differs")
        notices["licenses/runtime/CPython-3.14.11/installed-LICENSE.txt"] = b
    expected = dict(native)
    seen = {n.casefold() for n in native}
    for path, data in notices.items():
        require(safe_path(path) == path and path.startswith("licenses/")
                and path.casefold() not in seen, "Notice destination collision")
        expected[path] = row(path, data)
        seen.add(path.casefold())
    return native, notices, expected


def link(path):
    return path.is_symlink() or getattr(path, "is_junction", lambda:False)()


def verify(root, expected):
    require(root.is_dir() and not link(root), "Invalid private payload")
    actual = {}
    seen = set()
    for path in root.rglob("*"):
        require(not link(path), "Unexpected symlink/junction")
        name = safe_path(path.relative_to(root).as_posix())
        require(name.casefold() not in seen, "Case-insensitive path collision")
        seen.add(name.casefold())
        if path.is_dir():
            continue
        require(path.is_file() and name in expected, "Unexpected file")
        actual[name] = {"path":name,"bytes":path.stat().st_size,"sha256":file_sha(path)}
    require(actual == expected, "Private payload does not equal independent projection")


def assemble(hub, native_payload, output, native, notices, expected):
    require(not link(native_payload), "Unsafe native payload")
    native_payload = native_payload.resolve(strict=True)
    require(not output.exists() and not link(output), "Choose new private output")
    output = output.parent.resolve(strict=True)/output.name
    require(not output.is_relative_to(hub) and not output.is_relative_to(native_payload)
            and not native_payload.is_relative_to(output), "Output must be separate")
    verify(native_payload, native)
    output.mkdir()
    dest = output/"payload"
    shutil.copytree(native_payload, dest, symlinks=True)
    verify(dest, native)
    for name,data in sorted(notices.items()):
        path = dest/name
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:
            f.write(data)
    verify(dest, expected)
    # Check preservation, not just the new copy.
    verify(native_payload, native)
    b = (json.dumps(sorted(expected.values(),key=lambda r:r["path"]),indent=2)+"\n").encode()
    (output/"final-inventory.json").write_bytes(b)
    report = {"scope":"Private material assembly only; no rights clearance or pack authorization.",
              "count":len(expected),"bytes":sum(r["bytes"] for r in expected.values()),
              "inventory_file_sha256":sha(b),"canonical_inventory_sha256":inventory_digest(expected),
              "native_inventory_sha256":inventory_digest(native),"additional_notice_files":len(notices)}
    (output/"assembly-result.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8",newline="\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("hub","raw-zip"):
        parser.add_argument("--"+name,type=Path,required=True)
    for name in ("sdk-notice","base-license","native-payload","output"):
        parser.add_argument("--"+name,type=Path)
    parser.add_argument("--base-license-sha256")
    parser.add_argument("--include-hacl-notice", action="store_true")
    parser.add_argument("--confirm-private-assembly",action="store_true")
    args = parser.parse_args()
    hub = args.hub.resolve(strict=True)
    native,notices,expected = project(hub,args.raw_zip,args.sdk_notice,args.base_license,args.base_license_sha256,
                                     include_hacl=args.include_hacl_notice)
    if args.confirm_private_assembly:
        require(all((args.sdk_notice,args.base_license,args.native_payload,args.output)),
                "Complete exact material inputs and explicit private assembly confirmation required")
        result = assemble(hub,args.native_payload,args.output,native,notices,expected)
    else:
        require(args.native_payload is None and args.output is None,"Explicit private assembly confirmation required")
        result = {"scope":"Prediction only, no materialization or rights approval.",
                  "complete_notice_input_files":args.sdk_notice is not None and args.base_license is not None,
                  "count":len(expected),"bytes":sum(r["bytes"] for r in expected.values()),
                  "native_inventory_sha256":inventory_digest(native),
                  "canonical_inventory_sha256":inventory_digest(expected),"additional_notice_files":len(notices)}
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
