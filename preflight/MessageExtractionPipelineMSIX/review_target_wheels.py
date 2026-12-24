"""Review a retained, locked regular Windows x64 CPython wheel closure.

Read-only: no pip resolver, installation, binary execution, or legal clearance.
Requires packaging (already part of the freezer closure). Explicit target
markers prevent the review host's OS/Python from deciding Windows dependencies.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import re
import sys
from email import policy
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile

from packaging import __version__ as packaging_version
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.tags import compatible_tags, cpython_tags
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "TransToolsMSIX"))
try:
    from record_wheelhouse import record
finally:
    sys.path.pop(0)


def target_environment(
    python: str, windows_release: str, windows_build: str
) -> dict[str, str]:
    if not re.fullmatch(r"3\.[0-9]+\.[0-9]+", python):
        raise ValueError("Supply exact regular CPython version, e.g. 3.14.11")
    if not re.fullmatch(r"[0-9]+", windows_release) or not re.fullmatch(
        r"10\.0\.[0-9]+", windows_build
    ):
        raise ValueError("Supply explicit target Windows release and build")
    return {
        "implementation_name": "cpython",
        "implementation_version": python,
        "os_name": "nt",
        "platform_machine": "AMD64",
        "platform_release": windows_release,
        "platform_system": "Windows",
        "platform_version": windows_build,
        "platform_python_implementation": "CPython",
        "python_full_version": python,
        "python_version": ".".join(python.split(".")[:2]),
        "sys_platform": "win32",
        "extra": "",
    }


def active_requirements(lines: list[str], env: dict[str, str]) -> list[Requirement]:
    result = []
    for line in lines:
        if not (line := line.split("#", 1)[0].strip()):
            continue
        req = Requirement(line)
        if req.url:
            raise ValueError("Requirements with direct URLs need separate review")
        if req.marker and not req.marker.evaluate(env):
            continue
        if req.extras:
            raise ValueError("Active requirement extras need separate review")
        result.append(req)
    return result


def verify_record(archive: ZipFile, metadata: str) -> int:
    record_name = metadata.rsplit("/", 1)[0] + "/RECORD"
    expected = {entry.filename for entry in archive.infolist() if not entry.is_dir()}
    seen = set()
    for name, value, size in csv.reader(
        io.StringIO(archive.read(record_name).decode("utf-8"))
    ):
        if name in seen or name not in expected:
            raise ValueError("Duplicate or unknown RECORD member")
        seen.add(name)
        if name == record_name:
            if value or size:
                raise ValueError("Unexpected hash/size on RECORD itself")
            continue
        if not value.startswith("sha256=") or not size.isdecimal():
            raise ValueError("Expected SHA-256 and size for every other wheel member")
        with archive.open(name) as stream:
            digest = hashlib.file_digest(stream, "sha256").digest()
        actual = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
        if value != "sha256=" + actual or int(size) != archive.getinfo(name).file_size:
            raise ValueError(f"RECORD digest/size differs: {name}")
    if seen != expected:
        raise ValueError("RECORD does not cover every regular wheel member")
    return len(seen)


def review(
    wheelhouse: Path,
    requirements: Path,
    constraints: Path,
    lock: Path,
    *,
    python: str,
    windows_release: str,
    windows_build: str,
    freezer: str,
) -> dict:
    env = target_environment(python, windows_release, windows_build)
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", freezer):
        raise ValueError("Supply exact stable PyInstaller version")
    generated, inventory = record(wheelhouse, requirements)
    if lock.read_bytes() != generated.encode("utf-8"):
        raise ValueError("Retained wheelhouse does not match exact lock")
    version_pair = tuple(map(int, env["python_version"].split(".")))
    abi = "cp" + "".join(map(str, version_pair))
    platforms = ["win_amd64"]
    tags = set(cpython_tags(version_pair, [abi], platforms)) | set(
        compatible_tags(version_pair, abi, platforms)
    )
    by_name = {}
    for item in inventory["wheels"]:
        name, version, _, wheel_tags = parse_wheel_filename(item["filename"])
        if (
            name != item["name"]
            or version != Version(item["version"])
            or not tags.intersection(wheel_tags)
        ):
            raise ValueError(
                f"Unexpected wheel identity or target tags: {item['filename']}"
            )
        with ZipFile(wheelhouse / item["filename"]) as archive:
            metadata = next(
                n
                for n in archive.namelist()
                if re.fullmatch(r"[^/]+\.dist-info/METADATA", n)
            )
            msg = BytesParser(policy=policy.default).parsebytes(archive.read(metadata))
            if not SpecifierSet(str(msg.get("Requires-Python", ""))).contains(python):
                raise ValueError(f"Python version not supported by {name}")
            members = verify_record(archive, metadata)
        deps = active_requirements(item["requires_dist"], env)
        by_name[name] = (version, deps, members, item)

    roots = active_requirements(
        requirements.read_text(encoding="utf-8").splitlines(), env
    )
    roots.append(Requirement("PyInstaller==" + freezer))
    limits = active_requirements(
        constraints.read_text(encoding="utf-8").splitlines(), env
    )
    queue = list(roots)
    seen = set()
    edges = []
    while queue:
        requirement = queue.pop()
        name = canonicalize_name(requirement.name)
        if name not in by_name:
            raise ValueError(f"Missing target dependency: {requirement}")
        version, deps, _, _ = by_name[name]
        if not requirement.specifier.contains(version):
            raise ValueError(f"Target version {version} does not meet {requirement}")
        if name in seen:
            continue
        seen.add(name)
        for dep in deps:
            queue.append(dep)
            edges.append({"from": name, "requires": str(dep)})
    for limit in limits:
        name = canonicalize_name(limit.name)
        if name in seen and not limit.specifier.contains(by_name[name][0]):
            raise ValueError(f"Target version does not meet constraint: {limit}")
    if unused := sorted(by_name.keys() - seen):
        raise ValueError(
            f"Unused target wheels (not runtime/freezer dependencies): {', '.join(unused)}"
        )

    return {
        "scope": "passive target wheel closure only; no installation, freeze or redistribution clearance",
        "target": env,
        "requirements_sha256": inventory["requirements_sha256"],
        "constraints_sha256": hashlib.sha256(constraints.read_bytes()).hexdigest(),
        "lock_sha256": hashlib.sha256(lock.read_bytes()).hexdigest(),
        "packaging_version": packaging_version,
        "roots": sorted(str(r) for r in roots),
        "dependency_edges": sorted(edges, key=lambda x: (x["from"], x["requires"])),
        "wheels": [
            {
                "name": name,
                "version": str(version),
                "filename": item["filename"],
                "sha256": item["sha256"],
                "record_members_verified": members,
                "requires_python": item["requires_python"],
                "license_expression": item["license_expression"],
                "notice_member_candidates": item["notice_member_candidates"],
                "native_member_candidates": item["native_member_candidates"],
            }
            for name, (version, _, members, item) in sorted(by_name.items())
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheelhouse", type=Path)
    parser.add_argument("requirements", type=Path)
    parser.add_argument("constraints", type=Path)
    parser.add_argument("lock", type=Path)
    parser.add_argument("report", type=Path, help="Fresh report outside wheelhouse")
    parser.add_argument("--python", required=True)
    parser.add_argument("--windows-release", required=True)
    parser.add_argument("--windows-build", required=True)
    parser.add_argument("--freezer", required=True)
    args = parser.parse_args()
    if args.wheelhouse.resolve() in args.report.resolve().parents:
        parser.error("Report must be outside wheelhouse")
    result = review(
        args.wheelhouse,
        args.requirements,
        args.constraints,
        args.lock,
        python=args.python,
        windows_release=args.windows_release,
        windows_build=args.windows_build,
        freezer=args.freezer,
    )
    with args.report.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(
        f"Verified {len(result['wheels'])} exact target wheels; passive evidence only."
    )


if __name__ == "__main__":
    main()
