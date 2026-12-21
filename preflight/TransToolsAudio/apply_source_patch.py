"""Apply exactly one reviewed MAT4 input-validation adaptation to an archived tree.

Only for the isolated diagnostic. The pinned checkout remains unchanged; the
tracked unified diff is the corresponding-source patch, not a license clearance.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
from pathlib import Path

SOURCE_BLOB = "0a34704f294f0fad6ab86241e0518a9484e4ad2a"
SOURCE_SHA = "59a4327f63401d17e65d0e4d883a428e9f3043fc2b346a092b7abc0749d7aeec"
PATCH_SHA = "3094f954b46ff48d3c63c9bd277e24e5442856e582c9767cd2ab80d5778a6e29"
PATCHED_SHA = "2cb978a3062f7bbf05b81fdd64b458fe40b351882e9d119e45682b659c128d24"
PATCHED_BLOB = "3d8ac3f23633802e6ea876d618226aace8e5b30b"
RELATIVE = "src/mat4.c"
PATCH_NAME = "mat4-negative-frames.patch"
BEFORE = b"\tpsf->sf.channels\t= rows ;\n\tpsf->sf.frames\t\t= cols ;\n"
ADDITION = (
    b"\t/* Modified 2026-12-21: adapt upstream b2fc0c9deec0 negative-dimension\n"
    b"\t** validation while retaining c3faa5b payload-size hardening. */\n"
    b"\tif (cols < 0)\n"
    b'\t{\tpsf_log_printf (psf, "*** Error : negative frame count %d.\\n", cols) ;\n'
    b"\t\treturn SFE_CHANNEL_COUNT_BAD ;\n"
    b"\t\t} ;\n\n"
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def newline_form(data: bytes) -> tuple[bytes, str]:
    """Preserve LF or uniform CRLF. Never silently normalize mixed input."""
    canonical = data.replace(b"\r\n", b"\n")
    require(b"\r" not in canonical and data.endswith(b"\n"), "Unexpected source line endings")
    if data == canonical:
        return canonical, "LF"
    require(data == canonical.replace(b"\n", b"\r\n"), "Mixed source line endings")
    return canonical, "CRLF"


def replace_guard(source: bytes) -> bytes:
    require(source.count(BEFORE) == 1, "Expected one exact MAT4 guard insertion point")
    return source.replace(BEFORE, ADDITION + BEFORE, 1)


def exact_patch(source: bytes, patch: bytes) -> tuple[bytes, dict]:
    canonical, form = newline_form(source)
    patch_lf, patch_form = newline_form(patch)
    require(sha(canonical) == SOURCE_SHA and blob(canonical) == SOURCE_BLOB,
            "Unexpected original MAT4 source blob")
    require(sha(patch_lf) == PATCH_SHA, "Unexpected tracked MAT4 patch")
    patched = replace_guard(canonical)
    generated = b"".join(difflib.diff_bytes(
        difflib.unified_diff, canonical.splitlines(keepends=True), patched.splitlines(keepends=True),
        fromfile=b"a/src/mat4.c", tofile=b"b/src/mat4.c", n=3,
    ))
    require(generated == patch_lf, "Tracked diff does not describe the exact source transformation")
    require(sha(patched) == PATCHED_SHA and blob(patched) == PATCHED_BLOB,
            "Unexpected patched MAT4 source blob")
    output = patched if form == "LF" else patched.replace(b"\n", b"\r\n")
    return output, {
        "scope": "isolated diagnostic, one source file only; not security or redistribution clearance",
        "date": "2026-12-21", "source_path": RELATIVE, "patch_path": PATCH_NAME,
        "upstream_reference": "b2fc0c9deec009849386ca6c0619ffca78ec3e81",
        "retained_hardening": "c3faa5bbebd39d58966620e67814af89f6698f31",
        "source_blob_lf": SOURCE_BLOB, "source_sha256_lf": SOURCE_SHA,
        "source_sha256_actual_before": sha(source), "source_sha256_actual_after": sha(output),
        "source_line_endings": form, "patch_line_endings": patch_form,
        "patch_sha256_lf": PATCH_SHA, "patch_sha256_actual": sha(patch),
        "patched_blob_lf": PATCHED_BLOB, "patched_sha256_lf": PATCHED_SHA,
    }


def apply(root: Path, evidence: Path) -> dict:
    root = root.resolve(strict=True)
    target = root / RELATIVE
    require(target.is_file() and not target.is_symlink() and target.resolve() == target,
            "Unexpected archived source path")
    require(not evidence.exists(), "Source patch evidence already exists")
    patch = Path(__file__).with_name(PATCH_NAME).read_bytes()
    output, report = exact_patch(target.read_bytes(), patch)
    target.write_bytes(output)
    require(sha(target.read_bytes()) == report["source_sha256_actual_after"], "Patch output changed")
    with evidence.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    apply(args.root, args.evidence)


if __name__ == "__main__":
    main()
