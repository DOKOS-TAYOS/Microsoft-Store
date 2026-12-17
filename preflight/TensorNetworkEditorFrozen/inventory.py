"""Inspect the actual frozen directory without uploading any binary payload."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

EXCLUDED = {"torch", "tensorflow", "tensornetwork", "quimb", "tensorkrowch",
            "cefpython3", "pyqt5", "pyqt6", "pyside2", "pyside6"}


def main() -> None:
    root = Path(sys.argv[1]).resolve(strict=True)
    files = sorted(path for path in root.rglob("*") if path.is_file())
    if not (root / "TensorNetworkEditorProbe.exe").is_file():
        raise RuntimeError("Missing frozen prototype executable.")
    inventory = []
    native = []
    notices = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        parts = [part.lower() for part in path.relative_to(root).parts]
        if any(part in EXCLUDED or any(
            part.startswith(name + "-") and part.endswith(".dist-info")
            for name in EXCLUDED
        ) for part in parts):
            raise RuntimeError(f"Unexpected excluded package: {relative}")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        record = {"path": relative, "bytes": path.stat().st_size, "sha256": digest}
        inventory.append(record)
        if path.suffix.lower() in {".dll", ".pyd", ".exe"}:
            native.append(record)
        if any(word in path.name.lower() for word in ("license", "notice", "copying")):
            notices.append(record)
    assets = root / "_internal" / "tensor_network_editor" / "app" / "static"
    for relative in ("index.html", "app.css", "js/main.js", "vendor/cytoscape.min.js", "favicon.ico"):
        if not (assets / relative).is_file():
            raise RuntimeError(f"Missing static asset: {relative}")
    total = sum(row["bytes"] for row in inventory)
    print(json.dumps({"files": len(inventory), "bytes": total,
                      "inventory_sha256": hashlib.sha256(
                          json.dumps(inventory, sort_keys=True).encode()
                      ).hexdigest(),
                      "native_files": native, "notice_files": notices}, indent=2))
    print(f"::notice title=Frozen inventory::{len(inventory)} files; {total} bytes; "
          f"{len(native)} native files; {len(notices)} notice files")
    print("Inventory is diagnostic; no distribution or license clearance inferred.")


if __name__ == "__main__":
    main()
