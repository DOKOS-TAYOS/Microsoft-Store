"""Collect exact OpenBLAS wheel and MSVC runtime evidence without modifying binaries.

Reference-wheel verification is mandatory. A non-identical DLL is reported,
not silently accepted as a provenance match. This produces no redistribution approval.
"""
from __future__ import annotations

import hashlib
import importlib.metadata as md
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath

import pefile

from evidence import write_json
from native_review import sha

WHEEL = "scipy_openblas64-0.3.34.237.2-py3-none-win_amd64.whl"
WHEEL_SHA = "a9115196d496c31db5065144b214d2906835843bd150b25ea175051993f0c44d"
CRT = re.compile(r"^(?:msvcp140|vcruntime140|concrt140)(?:[_-].*)?\.dll$", re.I)


def imports(path: Path) -> list[dict]:
    with pefile.PE(str(path), fast_load=True) as image:
        image.parse_data_directories(directories=[
            pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
            pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"],
        ])
        result = []
        for field in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
            for entry in getattr(image, field, []):
                name = entry.dll.decode("ascii")
                if CRT.fullmatch(name):
                    result.append({
                        "kind": field, "dll": name,
                        "symbols": [item.name.decode("ascii") if item.name else f"#{item.ordinal}"
                                    for item in entry.imports],
                    })
        return result


def review(root: Path, wheel: Path, output: Path, redist: Path | None) -> None:
    if wheel.name != WHEEL or sha(wheel) != WHEEL_SHA:
        raise RuntimeError("Unexpected OpenBLAS reference wheel.")
    numpy = md.distribution("numpy")
    if numpy.version != "2.5.5":
        raise RuntimeError("Unexpected NumPy version.")
    libraries = sorted((root / "_internal/numpy.libs").glob("*.dll"))
    openblas = [path for path in libraries if "openblas" in path.name.casefold()]
    if len(openblas) != 1:
        raise RuntimeError("Unexpected frozen OpenBLAS libraries.")
    actual = openblas[0]
    installed = Path(numpy.locate_file("numpy.libs/" + actual.name))
    if not installed.is_file() or sha(installed) != sha(actual):
        raise RuntimeError("Frozen OpenBLAS does not match installed NumPy.")
    notices = []
    members = []
    with zipfile.ZipFile(wheel) as archive:
        for info in archive.infolist():
            name = PurePosixPath(info.filename)
            if info.is_dir():
                continue
            if name.is_absolute() or ".." in name.parts:
                raise RuntimeError("Unexpected wheel member path.")
            if name.suffix.casefold() == ".dll":
                members.append({"path": name.as_posix(),
                                "sha256": hashlib.sha256(archive.read(info)).hexdigest(),
                                "bytes": info.file_size})
            elif any(part.casefold().startswith(("license", "copying", "notice"))
                     for part in name.parts):
                if info.file_size > 1024 * 1024:
                    raise RuntimeError("Oversized reference-wheel notice.")
                data = archive.read(info)
                if b"\0" in data:
                    raise RuntimeError("Non-text reference-wheel notice.")
                data.decode("utf-8-sig")
                target = output / "licenses" / "reference" / "scipy-openblas64" / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                notices.append({"path": name.as_posix(), "sha256": hashlib.sha256(data).hexdigest()})
    if not members or not notices:
        raise RuntimeError("Reference wheel lacks native or notice evidence.")
    binaries = sorted(path for path in root.rglob("*")
                      if path.is_file() and path.suffix.casefold() in {".dll", ".pyd", ".exe"})
    consumers = [{"path": path.relative_to(root).as_posix(), "imports": refs}
                 for path in binaries if (refs := imports(path))]
    candidates = []
    if redist is not None and redist.is_dir():
        for path in sorted(redist.glob("*/x64/Microsoft.VC*.CRT/*.dll")):
            if CRT.fullmatch(path.name):
                with pefile.PE(str(path), fast_load=True) as image:
                    machine = image.FILE_HEADER.Machine
                candidates.append({"path": path.relative_to(redist).as_posix(),
                                   "sha256": sha(path), "machine": hex(machine)})
    bundled = [{"path": path.relative_to(root).as_posix(), "sha256": sha(path)}
               for path in binaries if CRT.fullmatch(path.name)]
    digest = sha(actual)
    matches = [member["path"] for member in members if member["sha256"] == digest]
    write_json(output / "openblas-crt-review.json", {
        "numpy_version": numpy.version,
        "reference_wheel": WHEEL,
        "reference_wheel_sha256": WHEEL_SHA,
        "reference_build_configuration": "https://github.com/MacPython/openblas-libs/tree/596ed7c42625e6a85b03cd1112b019d2e4c4b350",
        "numpy_build_requirement": "https://github.com/numpy/numpy/blob/v2.5.5/requirements/ci_requirements.txt",
        "frozen_openblas": {"path": actual.relative_to(root).as_posix(), "sha256": digest},
        "installed_numpy_match": True,
        "reference_native_members": members,
        "reference_exact_matches": matches,
        "reference_notices": notices,
        "bundled_crt": bundled,
        "crt_pe_consumers": consumers,
        "runner_redist_candidates": candidates,
        "scope": "Native wheel provenance observations and static PE import evidence only. "
                 "No CRT substitution, no dynamic loading proof, no rights or release determination.",
    })
    print(f"::notice title=OpenBLAS and CRT evidence::{len(matches)} exact reference-wheel "
          f"DLL matches; {len(bundled)} CRT files, {len(consumers)} static PE consumers, "
          f"{len(candidates)} runner REDIST candidates.")
    if not matches:
        print("::warning title=OpenBLAS provenance remains open::The reference wheel DLL is "
              "not byte-identical to frozen NumPy; investigate repair/build transformations.")


if __name__ == "__main__":
    review(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]),
           Path(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] else None)
