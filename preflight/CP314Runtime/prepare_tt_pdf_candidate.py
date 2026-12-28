"""Private PDF-only candidate projection, retaining the exact step-61 native payload."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

from derive_tne import inventory_digest, require, row, sha
from prepare_tt_updated_candidate import (
    APP, BASE_ZIP, archive_names, imports, reconcile_eol, scan, zip_members,
)
from prepare_tt_exact_source_archives import git, tree_rows, write_archive
from preview_tt_reportlab_font_exclusion import safe_root
from stage_tt_retained_native import inventory, read_pinned, verify_tree

SOURCE = "abcdc027bc306eb1e3a0f09365674914a6030d02"
SOURCE_TREE = "fc2abcc6960c0e8043104f3e7390e4a1ab34a214"
OLD_RAW_DIGEST = "517f123c640e7d744c23450fc22e27e239d46c9cce42af53ac7c8b1aa1864be2"
OLD_CANONICAL_DIGEST = "18d3c9284f8e60b9e5424f900f22ed127518c3a2820e349b97d097e2f9a71837"
BASE_FILE_SHA = "927c7433c9ef58a0d42c957ee08fb7cdb701ba84193550c16b0484bde85e0ae6"
BASE_DIGEST = "d12642f73b0595c7c4dee2b533b76684721316c78858d76e1a77977f9421a415"
BASE_EXE = "9cf3ef155fd445a41de36dc6023e063f0c902c1bb09653e6e8b77b341c30fac3"
EXPECTED_MODULE = "core.exporters"
STEP74_EXE = "758f69207d1ac1bd401668eb0e92c14b1340a4df6c399669ec773ed48387dc30"
LOGO = "images/TransTools_logo.png"
LOGO_BLOB = "62e570d9fda25bbe0c31aaa06b561d4a39c4fda2"
LOGO_ROW = {
    "path": LOGO,
    "bytes": 148066,
    "sha256": "af2e4f1bb7958da47e05099be63bf5be7282946212d5ca45ce594adaf5f13bd1",
}
SOURCE_ROSTER = "dbe31f650555c1791ec34acf4cfc44253b9ca6f57b2e3a1c3b7a2a5501ba9a47"


def source_rows(root: Path) -> list:
    require(git(root, "rev-parse", "HEAD").decode().strip() == SOURCE, "Source HEAD differs")
    require(not git(root, "status", "--porcelain", "--untracked-files=all"), "Source checkout is dirty")
    rows, links = tree_rows(root, SOURCE, SOURCE_TREE)
    roster = sha(b"".join(f"{oid}\t{name}\n".encode() for name, oid, _ in rows))
    require(not links and len(rows) == 147 and roster == SOURCE_ROSTER, "Source roster differs")
    return rows


def reconcile_omitted_logo(old: dict, new: dict, baseline: dict, source_logo: bytes) -> dict:
    """Step74 only: retain the reviewed root logo without editing either raw."""
    require(set(old) - set(new) == {LOGO} and not set(new) - set(old),
            "Unexpected raw path roster; only the step74 logo omission is reviewed")
    require(old.get(LOGO) == LOGO_ROW and baseline.get(LOGO) == LOGO_ROW
            and row(LOGO, source_logo) == LOGO_ROW,
            "Logo does not match old raw, baseline and pinned source bytes")
    return {**new, LOGO: baseline[LOGO]}


def select(old: dict, new: dict, baseline: dict) -> tuple[dict, list[str]]:
    """Only EXE and byte-equivalent base ZIP repackaging may change."""
    require(set(old) == set(new), "Raw path roster changed; review before reuse")
    delta = {name for name in old if old[name] != new[name]}
    require(APP in delta and delta <= {APP, BASE_ZIP},
            "Unexpected PDF-only raw delta: " + str(sorted(delta)))
    result = dict(baseline)
    for name in delta:
        require(baseline.get(name) == old[name],
                "PDF update would overwrite an independently reviewed file: " + name)
        result[name] = new[name]
    return result, sorted(delta)


def compare_archives(old_path: Path, new_path: Path) -> list[str]:
    """Passive inspection only; compare all outer data and marshalled PYZ bytes."""
    from PyInstaller.archive.readers import CArchiveReader

    require(archive_names(old_path) == archive_names(new_path), "Archive names differ")
    old, new = CArchiveReader(str(old_path)), CArchiveReader(str(new_path))
    require(old.options == new.options, "Runtime archive options differ")
    for name in old.toc:
        # The last CArchive TOC element is its type code.
        require(old.toc[name][-1] == new.toc[name][-1],
                "CArchive entry type differs: " + name)
        if name != "PYZ.pyz":
            require(old.extract(name) == new.extract(name),
                    "Unexpected CArchive content change: " + name)
    old_pyz = old.open_embedded_archive("PYZ.pyz")
    new_pyz = new.open_embedded_archive("PYZ.pyz")
    delta = set()
    for name in old_pyz.toc:
        require(old_pyz.toc[name][0] == new_pyz.toc[name][0],
                "PYZ entry type differs: " + name)
        if old_pyz.extract(name, raw=True) != new_pyz.extract(name, raw=True):
            delta.add(name)
    require(delta == {EXPECTED_MODULE}, "Unexpected PYZ content delta: " + str(sorted(delta)))
    return sorted(delta)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("old-raw", "new-raw", "baseline-inventory", "baseline-payload", "source-git", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    require(sys.platform == "win32" and sys.version_info[:3] == (3, 14, 11)
            and sys.maxsize > 2**32, "Use retained CP314 Windows x64 freeze environment")
    old_root, new_root, base_root = [
        safe_root(p, existing=True) for p in (args.old_raw, args.new_raw, args.baseline_payload)
    ]
    source_root = safe_root(args.source_git, existing=True)
    rows = source_rows(source_root)
    dst = safe_root(args.output, existing=False)
    hub = Path(__file__).resolve().parents[2]
    require(all(not dst.is_relative_to(root) and not root.is_relative_to(dst)
                for root in (old_root, new_root, base_root, source_root, hub)), "Output must be disjoint")
    base = inventory(read_pinned(args.baseline_inventory, BASE_FILE_SHA))
    require(len(base) == 1529 and inventory_digest(base) == BASE_DIGEST
            and base[APP]["sha256"] == BASE_EXE, "Wrong step-61 candidate")
    verify_tree(base_root, base)
    old_raw = scan(old_root)
    require(inventory_digest(old_raw) == OLD_RAW_DIGEST, "Wrong step-56d raw")
    old, _ = reconcile_eol(base, old_raw, old_root)
    require(inventory_digest(old) == OLD_CANONICAL_DIGEST, "Wrong canonical old raw")
    new_raw = scan(new_root)
    require(new_raw.get(APP) == {"path": APP, "bytes": 29580434, "sha256": STEP74_EXE},
            "Wrong step74 EXE")
    new, _ = reconcile_eol(base, new_raw, new_root)
    require(any(name == LOGO and oid == LOGO_BLOB for name, oid, _ in rows),
            "Pinned source logo blob differs")
    reconciled = reconcile_omitted_logo(old, new, base, git(source_root, "cat-file", "blob", LOGO_BLOB))
    result, delta = select(old, reconciled, base)
    require(imports(old_root / APP) == imports(new_root / APP), "EXE native imports changed")
    module_delta = compare_archives(old_root / APP, new_root / APP)
    require(zip_members(old_root / BASE_ZIP) == zip_members(new_root / BASE_ZIP),
            "Base ZIP member contents changed")
    dst.mkdir()
    payload = dst / "payload"
    payload.mkdir()
    for name in sorted(result):
        source = (new_root if name in delta else base_root) / name
        target = payload / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with source.open("rb") as inp, target.open("xb") as out:
            shutil.copyfileobj(inp, out, length=1024 * 1024)
    verify_tree(payload, result)
    source_record = write_archive(source_root, rows, dst / "transtools-source.tar")
    require(source_record["unpacked_bytes"] == 1428718
            and source_record["source_member_manifest_sha256"] == SOURCE_ROSTER,
            "Source archive roster differs")
    output = (json.dumps(sorted(result.values(), key=lambda r: r["path"]), indent=2) + "\n").encode()
    (dst / "candidate-inventory.json").write_bytes(output)
    report = {
        "scope": "Private projection; no launch, packaging or redistribution approval",
        "source_commit": SOURCE, "source_tree": SOURCE_TREE,
        "source_archive": source_record,
        "baseline_digest": BASE_DIGEST, "old_raw_digest": OLD_RAW_DIGEST,
        "new_raw_digest": inventory_digest(new_raw),
        "canonical_raw_digest": inventory_digest(new),
        "reconciled_projection_input_digest": inventory_digest(reconciled),
        "retained_raw_omission": {"row": LOGO_ROW, "source_git_blob": LOGO_BLOB,
                                  "copied_from": "verified step61 baseline, not modified raw"},
        "changed_raw_paths": delta, "changed_pyz_modules": module_delta,
        "retained_native_files": len(result),
        "candidate_digest": inventory_digest(result),
        "candidate_inventory_sha256": sha(output), "new_exe_sha256": new[APP]["sha256"],
        "exe_imports_equal": True, "base_zip_members_equal": True,
        "optional_reportlab_fonts_removed": 48, "redistribution_approved": False,
    }
    (dst / "candidate-result.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
