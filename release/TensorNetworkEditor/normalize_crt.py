"""Scope the existing app-local CRT normalization to the reviewed TNE x64 build.

No MSIX or entitlement assertion. The workflow verifies signatures before this
script and verifies them again in the final native inventory.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from evidence import write_json
from native_review import dynamic_refs, sha

EXPECTED_OLD = {
    "_internal/numpy.libs/msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll":
        "a4c2229bdc2a2a630acdc095b4d86008e5c3e3bc7773174354f3da4f5beb9cde",
    "_internal/VCRUNTIME140.dll":
        "052ad6a20d375957e82aa6a3c441ea548d89be0981516ca7eb306e063d5027f4",
    "_internal/VCRUNTIME140_1.dll":
        "6a99bc0128e0c7d6cbbf615fcc26909565e17d4ca3451b97f8987f9c6acbc6c8",
}
EXPECTED_CONSUMERS = {
    "_internal/numpy/_core/_multiarray_umath.cp312-win_amd64.pyd":
        "50fee2706de28b9bc1d10f8bdbd198668f5a0ddfa8830a4074e7638db8fcccd2",
    "_internal/numpy/fft/_pocketfft_umath.cp312-win_amd64.pyd":
        "940cdb765d44d03e2c6d590381cf74a9eb48fa30afb4474e09ea436d36268fae",
}
EXPECTED_REDIST = {
    "msvcp140.dll": "0f885b509a685d2bbfa652fed26b5fb31d88fbdab0a978c641d1c7b8aa460aa9",
    "vcruntime140.dll": "d5e4d9a3e835fa679450145d6a7d94e36573a509317111904d9b3712c30d9066",
    "vcruntime140_1.dll": "1f2d41c4aa5db0bc33ebf7b66d72943a817d7ce6cbe880502a9403823633093f",
}


def main(root: Path, redist: Path, output: Path, hub: Path) -> None:
    sys.path.insert(0, str(hub / "scripts"))
    from probe_win32_runtime import normalize
    from runtime_review import modification_notice

    provenance = json.loads((output / "openblas-crt-review.json").read_text(encoding="utf-8"))
    if not provenance["reference_exact_matches"]:
        raise RuntimeError("OpenBLAS exact reference match is required.")
    blas = provenance["frozen_openblas"]
    if {r["path"]: r["sha256"] for r in provenance["bundled_crt"]} != EXPECTED_OLD:
        raise RuntimeError("Unexpected CRT inputs; review again.")
    for name, digest in {**EXPECTED_OLD, **EXPECTED_CONSUMERS}.items():
        if sha(root / name) != digest:
            raise RuntimeError(f"Unreviewed CRT or consumer bytes: {name}")
    if redist.name != "Microsoft.VC143.CRT" or redist.parent.parent.name != "14.44.35112":
        raise RuntimeError("Unexpected REDIST toolset directory.")
    for name, digest in EXPECTED_REDIST.items():
        if sha(redist / name) != digest:
            raise RuntimeError(f"Unreviewed REDIST bytes: {name}")
    aliases = {Path(name).name.lower() for name in EXPECTED_OLD
               if "-" in Path(name).name}
    if dynamic_refs(output, aliases):
        raise RuntimeError("Unexpected runtime Python reference to a CRT alias.")
    normalized = normalize(root, redist)
    if {r["path"]: r["before"] for r in normalized["edited_consumers"]} != EXPECTED_CONSUMERS:
        raise RuntimeError("Unexpected consumers modified.")
    if {r["name"].lower(): r["sha256"] for r in normalized["runtime"]} != EXPECTED_REDIST:
        raise RuntimeError("Unexpected app-local CRT closure.")
    if sha(root / blas["path"]) != blas["sha256"]:
        raise RuntimeError("OpenBLAS bytes changed.")
    target = output / "licenses" / "THIRD_PARTY_BINARY_MODIFICATIONS.txt"
    target.write_bytes(modification_notice(normalized))
    write_json(output / "crt-normalization.json", {
        **normalized, "openblas_unchanged": True, "toolset": "14.44.35112",
        "scope": "Unpackaged TNE x64; import names only in two unsigned NumPy consumers. "
                 "No redistribution entitlement, installed acceptance or MSIX identity.",
    })
    print("::notice title=App-local CRT normalization::Two import-name-only consumer edits, "
          "three exact stable REDIST files and unchanged OpenBLAS verified.")


if __name__ == "__main__":
    main(*(Path(value).resolve(strict=True) for value in sys.argv[1:5]))
