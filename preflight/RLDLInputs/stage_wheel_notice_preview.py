"""Stage exact wheel notice candidates without installing wheels or building apps.

Runtime and tool notices are separated intentionally. The preview is never a
final SBOM, source-material kit, rights determination or build authorization.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import tempfile
from email.parser import BytesParser
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

GROUPS = ("rl", "dl", "tools")
SOURCE_SUFFIXES = {".py", ".pyi", ".pyc"}
NOTICE_NAME = re.compile(
    r"license|licence|copying|copyright|notice|authors|credits|attribution|ofl|ftl",
    re.IGNORECASE,
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_path(root: Path, name: str) -> Path:
    p = PurePosixPath(name)
    if (
        not p.parts
        or p.is_absolute()
        or ".." in p.parts
        or "\\" in name
        or ":" in name
        or any(part.endswith((" ", ".")) for part in p.parts)
    ):
        raise ValueError(f"unsafe path: {name}")
    result = root.joinpath(*p.parts)
    if result.is_symlink() or not result.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"unsafe linked path: {name}")
    return result


def inspect_wheel(
    wheel: Path, rec: dict, evidence: dict
) -> tuple[dict, list[tuple[str, bytes]]]:
    data = wheel.read_bytes()
    if len(data) != rec["bytes"] or sha256(data) != rec["sha256"]:
        raise ValueError(f"unexpected wheel bytes: {wheel.name}")
    if (
        evidence["wheel_sha256"] != rec["sha256"]
        or evidence["version"] != rec["version"]
    ):
        raise ValueError("wheel evidence differs")
    expected = {n["member"]: n for n in evidence["notices"]}
    candidates = rec["notice_member_candidates"]
    if (
        set(expected) != set(candidates)
        or len(expected) != len(evidence["notices"])
        or len(candidates) != len(expected)
    ):
        raise ValueError("notice candidate inventories disagree")
    material = []
    skipped = []
    declarations = []
    with ZipFile(BytesIO(data)) as archive:
        members = archive.namelist()
        if len(set(members)) != len(members):
            raise ValueError("duplicate wheel member")
        md_files = [
            n
            for n in members
            if n.endswith(".dist-info/METADATA") and n.count("/") == 1
        ]
        if len(md_files) != 1:
            raise ValueError("unexpected wheel metadata")
        md = BytesParser().parsebytes(archive.read(md_files[0]))
        if md["Version"] != rec["version"]:
            raise ValueError("wheel version mismatch")
        if re.sub(r"[-_.]+", "-", md["Name"]).lower() != rec["name"]:
            raise ValueError("wheel name mismatch")
        declared = md.get_all("License-File", [])
        if declared != rec["license_file_fields"]:
            raise ValueError("declared License-File differs")
        prefix = md_files[0].removesuffix("METADATA")
        for item in declared:
            matches = [
                p for p in (prefix + "licenses/" + item, prefix + item) if p in expected
            ]
            if len(matches) != 1:
                raise ValueError(f"unresolved or ambiguous License-File: {item}")
            declarations.append({"declared": item, "member": matches[0]})
        for n in members:
            path = PurePosixPath(n)
            if (
                not n.endswith("/")
                and NOTICE_NAME.search(path.name)
                and path.suffix.lower() not in SOURCE_SUFFIXES | {".pyd", ".dll", ".so"}
                and n not in expected
            ):
                raise ValueError(f"new notice-like member needs review: {n}")
        for member in sorted(expected):
            raw = archive.read(member)
            row = expected[member]
            if len(raw) != row["bytes"] or sha256(raw) != row["sha256"]:
                raise ValueError(f"notice hash mismatch: {member}")
            if PurePosixPath(member).suffix.lower() in SOURCE_SUFFIXES:
                if member in {d["member"] for d in declarations}:
                    raise ValueError(
                        "declared notice is a source member; manual review needed"
                    )
                skipped.append(
                    {
                        "member": member,
                        "sha256": row["sha256"],
                        "reason": "source-code filename matched broad candidate search",
                    }
                )
                continue
            material.append((member, raw))
    if not material:
        raise ValueError("no text notice candidates")
    return {
        "name": rec["name"],
        "version": rec["version"],
        "wheel": rec["filename"],
        "wheel_sha256": rec["sha256"],
        "declared": declarations,
        "staged": [
            {"member": member, "bytes": len(raw), "sha256": sha256(raw)}
            for member, raw in material
        ],
        "not_staged_source_candidates": skipped,
    }, material


def stage(reference: Path, wheel_root: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError("choose a new output directory")
    result = {"status": "NOT_APPROVED_FOR_BUILD", "scope": __doc__, "groups": {}}
    with tempfile.TemporaryDirectory(
        prefix=".rl-dl-wheel-notice-", dir=output.parent
    ) as temp:
        target = Path(temp) / "preview"
        target.mkdir()
        for group in GROUPS:
            inv = json.loads(
                (reference / f"{group}-evidence/wheel-inventory.json").read_text(
                    encoding="utf-8"
                )
            )
            meta = json.loads(
                (reference / f"{group}-evidence/inspection-metadata.json").read_text(
                    encoding="utf-8"
                )
            )
            if (
                inv["requirements_sha256"] != meta["requirements_sha256"]
                or sha256((reference / f"{group}.in").read_bytes())
                != meta["requirements_sha256"]
                or sha256(
                    (reference / f"{group}-evidence/requirements.lock.txt").read_bytes()
                )
                != meta["lock_sha256"]
            ):
                raise ValueError("requirements or lock evidence mismatch")
            records = {w["name"]: w for w in meta["wheels"]}
            if set(records) != {w["name"] for w in inv["wheels"]} or len(
                records
            ) != len(inv["wheels"]):
                raise ValueError("wheel roster mismatch")
            rows = []
            destinations = set()
            for rec in inv["wheels"]:
                wheel = safe_path(wheel_root / group, rec["filename"])
                report, material = inspect_wheel(wheel, rec, records[rec["name"]])
                for name, raw in material:
                    relative = f"{group}/{rec['name']}/{name}"
                    if relative.casefold() in destinations:
                        raise ValueError("case-insensitive destination collision")
                    destinations.add(relative.casefold())
                    path = safe_path(target, relative)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("xb") as stream:
                        stream.write(raw)
                rows.append(report)
            result["groups"][group] = rows
        (target / "PREVIEW_ONLY.json").write_bytes(
            (json.dumps(result, indent=2, sort_keys=True) + "\n").encode("utf-8")
        )
        if output.exists():
            raise FileExistsError("output appeared while staging")
        target.rename(output)
    return result


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reference", type=Path, default=Path(__file__).resolve().parent)
    p.add_argument("--wheel-root", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    result = stage(a.reference, a.wheel_root, a.output)
    for group, rows in result["groups"].items():
        print(
            group,
            "wheels",
            len(rows),
            "staged",
            sum(len(r["staged"]) for r in rows),
            "declared",
            sum(len(r["declared"]) for r in rows),
        )
    print(
        "NOT APPROVED FOR BUILD; native/source/rights and actual frozen closure remain separate."
    )


if __name__ == "__main__":
    main()
