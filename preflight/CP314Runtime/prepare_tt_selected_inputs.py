"""Prepare the independently selected step-42 native inputs, not a package or rights clearance."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import stat
import zipfile

from derive_tne import require, file_sha, sha, safe_path
from stage_tt_retained_native import link, read_pinned, verify_inputs

PLAN = "docs/evidence/tt-cp314-native-selection-step42.json"
PLAN_SHA = "7b4095656cf26e8c378b5082b56131cc76dccfff51bfc51720fd0180457dcdca"
INDEX = "docs/evidence/tt-lp64-reviewed-material-index-step42.json"
ZIP_SHA = {
    "step34b": "efce5e4fc51bd734bc00124d05d9fe46efb254e8d6e7cdb6382200b18bc9727d",
    "step39b": "ae2856f1c4e47d6d427d8c6a6b81d3b51cab0d14c7e430d832198ae2ec5437bc",
    "step41": "f0b29d3abc6269dde22d228a78cff01c2e459924cc7f9154108565062e363d21",
}
BINARY = {
    "sndfile": "libsndfile/work/candidate-libsndfile_x64.dll",
    "lp64": "openblas/source/libscipy_openblas.dll",
    "soxr": "soxr/run-root/baseline/build/cp312-abi3-win_amd64/Release/soxr_ext.pyd",
}
REVIEW = {
    "sndfile": ("step34b", "libsndfile/pe-compatibility.json"),
    "lp64": ("step41", "TransTools-OpenBLAS/abi-review.json"),
    "soxr": ("step34b", "soxr/comparison.json"),
}
MATERIAL = {"sndfile": "libsndfile-materials-manifest.json", "soxr": "soxr-materials-manifest.json"}


def safe_file(root, name):
    p = root/safe_path(name)
    for q in (p, *[a for a in p.parents if a.is_relative_to(root)]):
        info = q.lstat()
        require(not link(q) and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                "Unexpected reparse member")
    require(p.is_file(), "Missing selected file: " + name)
    return p


def check_zip(path, expected):
    require(path.is_file() and not link(path) and file_sha(path) == expected, "Evidence ZIP identity differs")
    with zipfile.ZipFile(path) as z:
        require(len(z.namelist()) == len(set(z.namelist())) and z.testzip() is None, "Invalid evidence ZIP")


def get_member(path, name, expected):
    with zipfile.ZipFile(path) as z:
        require(z.namelist().count(name) == 1, "Missing or duplicate evidence member")
        b = z.read(name)
    require(sha(b) == expected, "Evidence member differs: " + name)
    return b


def prepare(hub, retained, archive_paths, output):
    require(not output.exists() and not link(output) and not link(retained), "New distinct private output required")
    hub, retained = hub.resolve(strict=True), retained.resolve(strict=True)
    output = output.parent.resolve(strict=True)/output.name
    require(all(not output.is_relative_to(p) and not p.is_relative_to(output) for p in (hub, retained)),
            "Output must be disjoint")
    plan = read_pinned(hub/PLAN, PLAN_SHA)
    for name in ZIP_SHA:
        check_zip(archive_paths[name], ZIP_SHA[name])
    idx_hash = plan["replacement_inputs"]["lp64"]["material_manifest_sha256"]
    index = read_pinned(hub/INDEX, idx_hash)
    get_member(archive_paths["step39b"], index["prebuild_material_manifest"]["member"],
               index["prebuild_material_manifest"]["sha256"])
    get_member(archive_paths["step41"], index["completed_build_evidence_manifest"]["member"],
               index["completed_build_evidence_manifest"]["sha256"])
    for row in index["build_evidence"]:
        get_member(archive_paths["step41"], "TransTools-OpenBLAS/"+row["path"], row["sha256"])
    # The independent material index does not claim complete postbuild-object retention.
    items = {}
    for component, item in plan["replacement_inputs"].items():
        src = safe_file(retained, BINARY[component])
        require(src.stat().st_size == item["after"]["bytes"] and file_sha(src) == item["after"]["sha256"],
                "Selected binary differs: " + component)
        archive, member = REVIEW[component]
        review = get_member(archive_paths[archive], member, item["native_review_sha256"])
        material = ((hub/INDEX).read_bytes() if component == "lp64" else
                    get_member(archive_paths["step34b"], MATERIAL[component], item["material_manifest_sha256"]))
        require(sha(material) == item["material_manifest_sha256"], "Material reference differs")
        items[component] = (src, review, material)
    output.mkdir()
    for c, (src, review, material) in items.items():
        dest = output/c
        dest.mkdir()
        target = dest/Path(plan["replacement_inputs"][c]["after"]["path"]).name
        with src.open("rb") as f, target.open("xb") as out:
            shutil.copyfileobj(f, out)
        (dest/"native-review.json").write_bytes(review)
        (dest/"material-manifest.json").write_bytes(material)
    verify_inputs(output, plan)
    print(json.dumps({"scope": "Private selection inputs only; no full source/relink or rights clearance",
                      "plan_sha256": PLAN_SHA, "selected_inputs": len(items),
                      "native_inventory_sha256": plan["expected_native_inventory_sha256"]}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("hub", "retained", "step34b", "step39b", "step41", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--confirm-private-input-preparation", action="store_true")
    args = parser.parse_args()
    require(args.confirm_private_input_preparation, "Explicit private preparation required")
    prepare(args.hub, args.retained, {name:getattr(args,name) for name in ZIP_SHA}, args.output)


if __name__ == "__main__":
    main()
