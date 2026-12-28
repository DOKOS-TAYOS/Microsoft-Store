"""Stage exact upstream notice candidates for CP314.11, not a release bundle.

Input must be the previously restored reference collection. Only the five
reviewed reference components are staged; no inference of frozen inclusion,
and no claim that the selection is complete. Other runtime notices remain
pending in runtime-notice-plan.json. Does not read an app or build a package.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
EXPECTED = {"Tcl", "Tk", "OpenSSL", "Expat", "zlib-ng"}


def safe_join(root: Path, name: str) -> Path:
    part = PurePosixPath(name)
    if (
        not part.parts
        or part.is_absolute()
        or ".." in part.parts
        or "\\" in name
        or ":" in name
    ):
        raise ValueError("unsafe reference path")
    path = root.joinpath(*part.parts)
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("linked/outside reference path")
    return path


def stage(reference: Path, output: Path, plan: dict, manifest: dict) -> int:
    if output.exists():
        raise FileExistsError("choose a new output directory")
    if plan["python_reference"] != "3.14.11 conventional Windows x64":
        raise ValueError("unexpected runtime reference")
    records = {r["reference_path"]: r for r in manifest["files"]}
    selected = plan["confirmed_reference_candidates"]
    if {r["component"] for r in selected} != EXPECTED or len(selected) != len(EXPECTED):
        raise ValueError("unexpected baseline selection")
    material = []
    destinations = set()
    for rec in selected:
        manifest_rec = records[rec["reference_path"]]
        for field in ("bytes", "sha256"):
            if rec[field] != manifest_rec[field]:
                raise ValueError("plan and manifest disagree")
        if rec["reference_version"] != manifest_rec["version"]:
            raise ValueError("plan and version disagree")
        source = safe_join(reference, rec["reference_path"])
        if not source.is_file() or source.stat().st_size != rec["bytes"]:
            raise ValueError("incorrect notice file size")
        data = source.read_bytes()
        if hashlib.sha256(data).hexdigest() != rec["sha256"]:
            raise ValueError("incorrect notice hash")
        dest = rec["destination"]
        if dest.casefold() in destinations or dest.casefold() == "preview_only.json":
            raise ValueError("duplicate or reserved destination")
        destinations.add(dest.casefold())
        material.append((dest, data))
    with tempfile.TemporaryDirectory(
        prefix=".rl-dl-notice-", dir=output.parent
    ) as temp:
        out = Path(temp) / "preview"
        out.mkdir()
        for dest, data in material:
            path = safe_join(out, dest)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(data)
        (out / "PREVIEW_ONLY.json").write_text(
            json.dumps(
                {
                    "status": "NOT_APPROVED_FOR_BUILD",
                    "scope": plan["scope"],
                    "python_reference": plan["python_reference"],
                    "staged": selected,
                    "remaining": plan["additional_review"],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        if output.exists():
            raise FileExistsError("output appeared while staging")
        out.rename(output)
    return len(material)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "reference",
        type=Path,
        help="directory created by restore_runtime_notice_references.py",
    )
    p.add_argument("output", type=Path, help="new preview directory; not an app recipe")
    a = p.parse_args()
    plan = json.loads((ROOT / "runtime-notice-plan.json").read_text(encoding="utf-8"))
    manifest = json.loads(
        (ROOT / "runtime-notice-reference/manifest.json").read_text(encoding="utf-8")
    )
    print(
        f"Staged {stage(a.reference, a.output, plan, manifest)} reference notices; NOT APPROVED FOR BUILD."
    )


if __name__ == "__main__":
    main()
