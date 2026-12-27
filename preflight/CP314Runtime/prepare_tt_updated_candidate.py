"""Project a new source-only TT freeze onto the verified step-42 native payload.

Private test copy only. Fail closed on any unexpected raw delta; never build,
launch, pack, modify an input, or grant redistribution approval.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys
import zipfile

from derive_tne import file_sha, inventory_digest, require, safe_path, sha
from preview_tt_reportlab_font_exclusion import BASE_FILE_SHA, project, safe_root
from stage_tt_retained_native import inventory, link, read_pinned, verify_tree

RAW_FILE_SHA = "c540f77bd54c4577f8927f47ade2859dbda175e3cb4ea6e56e76d64162af543a"
RAW_DIGEST = "85425eafe62fe94ce53cb2b1f68c8f2121b761308a3c61f1c712fddc721ab82d"
SOURCE = "1ad6f3bf7ee9428460eb898bdae897a2c81497fa"
SOURCE_TREE = "fb63e43b650c8746695d740d9227e514a6d5d698"
APP = "TransTools.exe"
BASE_ZIP = "_internal/base_library.zip"
LOCALES = {
    "_internal/locales/en.json": "bc78e1be87e5e0df14c37bcd4b8f69341d26186067f0095f0984812f83dc35c6",
    "_internal/locales/es.json": "a2f7be9630fe0ed9809935ef0c49965064202a1ced7dead1a9b550c4d9649122",
}
ALLOWED = {APP, BASE_ZIP, *LOCALES}


def scan(root):
    p = safe_root(root, existing=True)
    rows = []
    for child in p.rglob("*"):
        require(not link(child), "Linked raw item")
        if child.is_file():
            name = safe_path(child.relative_to(p).as_posix())
            rows.append({"path": name, "bytes": child.stat().st_size, "sha256": file_sha(child)})
        else:
            require(child.is_dir(), "Unexpected raw item")
    return inventory(rows)


def selected(old, new, native):
    require(len(old) == 1630 and inventory_digest(old) == RAW_DIGEST, "Wrong old raw")
    _, kept = project(native)
    require(set(old) == set(new), "Raw path roster changed; review before reuse")
    delta = {n for n in old if old[n] != new[n]}
    require(delta <= ALLOWED, "Unreviewed raw changes: " + str(sorted(delta - ALLOWED)))
    require({APP, *LOCALES} <= delta, "Source update not present in every expected artifact")
    for n, digest in LOCALES.items():
        require(new[n]["sha256"] == digest, "Locale differs from pinned source: " + n)
    for n in delta:
        require(kept.get(n) == old[n], "Updated source would overwrite a reviewed native change")
        kept[n] = new[n]
    return kept, sorted(delta)


def zip_members(path):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "Duplicate base ZIP names")
        return {name: sha(archive.read(name)) for name in names}


def imports(path):
    import pefile

    with pefile.PE(str(path)) as pe:
        require(pe.FILE_HEADER.Machine == 0x8664, "Not x64 PE")
        return sorted(
            (kind, entry.dll.lower(), sorted((item.name or b"", item.ordinal or 0) for item in entry.imports))
            for kind in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT")
            for entry in getattr(pe, kind, [])
        )


def archive_names(path):
    from PyInstaller.archive.readers import CArchiveReader

    outer = CArchiveReader(str(path))
    names = set(outer.toc)
    require("PYZ.pyz" in names, "Missing PYZ")
    inner = outer.open_embedded_archive("PYZ.pyz")
    modules = set(inner.toc)
    require("store_portaudio_hook" in names and "store_portaudio" in modules, "Store hooks absent")
    for forbidden in ("PIL.ImageMath", "PIL._imagingmath"):
        require(forbidden not in (names | modules), "Forbidden Pillow module")
    return names, modules


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("old-manifest", "old-raw", "new-raw", "native-inventory", "native-payload", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    require(sys.platform == "win32" and sys.version_info[:3] == (3, 14, 11) and sys.maxsize > 2**32,
            "Use reviewed CP314 Windows x64 freeze environment")
    roots = [safe_root(p, existing=True) for p in (args.old_raw, args.new_raw, args.native_payload)]
    old_root, new_root, native_root = roots
    dst = safe_root(args.output, existing=False)
    hub = Path(__file__).resolve().parents[2]
    require(all(not dst.is_relative_to(root) and not root.is_relative_to(dst) for root in (*roots, hub)),
            "Output must be disjoint from all inputs and hub")
    old = inventory(read_pinned(args.old_manifest, RAW_FILE_SHA)["files"])
    native = inventory(read_pinned(args.native_inventory, BASE_FILE_SHA))
    verify_tree(old_root, old)
    verify_tree(native_root, native)
    new = scan(new_root)
    result, delta = selected(old, new, native)
    require(imports(old_root / APP) == imports(new_root / APP), "EXE native imports changed")
    require(archive_names(old_root / APP) == archive_names(new_root / APP), "Executable archive module names changed")
    if BASE_ZIP in delta:
        require(zip_members(old_root / BASE_ZIP) == zip_members(new_root / BASE_ZIP), "Base ZIP member contents changed")
    dst.mkdir()
    payload = dst / "payload"
    payload.mkdir()
    for name in sorted(result):
        source = (new_root if name in delta else native_root) / name
        target = payload / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with source.open("rb") as inp, target.open("xb") as out:
            shutil.copyfileobj(inp, out, length=1024 * 1024)
    verify_tree(payload, result)
    output = (json.dumps(sorted(result.values(), key=lambda r: r["path"]), indent=2) + "\n").encode()
    (dst / "candidate-inventory.json").write_bytes(output)
    report = {"scope": "Private test copy only", "source_commit": SOURCE, "source_tree": SOURCE_TREE,
              "old_raw_digest": RAW_DIGEST, "new_raw_digest": inventory_digest(new),
              "changed_raw_paths": delta, "retained_native_files": len(result),
              "candidate_digest": inventory_digest(result), "candidate_inventory_sha256": sha(output),
              "new_exe_sha256": new[APP]["sha256"], "optional_reportlab_fonts_removed": 48,
              "exe_imports_equal": True, "archive_names_equal": True,
              "base_zip_members_equal": True, "redistribution_approved": False}
    (dst / "candidate-result.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
