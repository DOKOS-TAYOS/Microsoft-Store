"""Passively bind the TNE pure-Python wheel to its independently reviewed Git tree."""

from __future__ import annotations

import argparse
import ast
import base64
import configparser
import csv
import hashlib
import io
import json
import re
import stat
import subprocess
import tomllib
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

PACKAGE = "tensor_network_editor"
PREFIX = "src/" + PACKAGE + "/"
NOTICES = ("LICENSE", "THIRD_PARTY_LICENSES")
MAX_BYTES = 64 * 1024**2


def git(repo: Path, *args: str) -> bytes:
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(repo), *args],
        stderr=subprocess.DEVNULL,
    )


def source_tree(repo: Path, tree: str) -> tuple[dict[str, str], dict]:
    """Use Git objects, not a mutable checkout, and never run an application module."""
    if (
        not re.fullmatch(r"[a-f0-9]{40}", tree)
        or git(repo, "cat-file", "-t", tree) != b"tree\n"
    ):
        raise ValueError("Expected an independently reviewed full Git tree SHA-1")
    rows = git(repo, "ls-tree", "-r", "-z", tree, "--", PREFIX, *NOTICES)
    files = {}
    for row in rows.rstrip(b"\0").split(b"\0"):
        fields, path_raw = row.split(b"\t", 1)
        mode, kind, digest = fields.decode("ascii").split()
        path = path_raw.decode("utf-8")
        if mode not in {"100644", "100755"} or kind != "blob":
            raise ValueError("Unexpected nonregular Git source object")
        files[path] = digest
    if (
        not all(name in files for name in NOTICES)
        or PREFIX + "_version.py" not in files
    ):
        raise ValueError("Expected package and two source notices")
    project = tomllib.loads(
        git(repo, "cat-file", "-p", tree + ":pyproject.toml").decode("utf-8")
    )["project"]
    return files, project


def git_blob(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def source_version(data: bytes) -> str:
    tree = ast.parse(data)
    values = [
        node.value.value
        for node in tree.body
        if isinstance(node, ast.AnnAssign)
        and isinstance(node.target, ast.Name)
        and node.target.id == "__version__"
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    ]
    if len(values) != 1 or not re.fullmatch(r"\d+\.\d+\.\d+", values[0]):
        raise ValueError("Unexpected source version declaration")
    return values[0]


def expected_requirements(project: dict) -> set[Requirement]:
    expected = {Requirement(text) for text in project["dependencies"]}
    for extra, requirements in project["optional-dependencies"].items():
        for text in requirements:
            requirement = Requirement(text)
            if requirement.marker is not None:
                raise ValueError(
                    "Review source extra with its own marker before using this gate"
                )
            expected.add(Requirement(f'{text}; extra == "{extra}"'))
    return expected


def validate_metadata(archive: ZipFile, dist: str, project: dict, version: str) -> None:
    metadata = BytesParser().parsebytes(archive.read(dist + "METADATA"))
    tags = BytesParser().parsebytes(archive.read(dist + "WHEEL"))
    if (
        canonicalize_name(metadata["Name"]) != "tensor-network-editor"
        or metadata["Version"] != version
        or metadata["License-Expression"] != "MIT"
        or project["license"] != "MIT"
        or project["name"] != "tensor-network-editor"
        or metadata["Requires-Python"] != project["requires-python"]
        or sorted(metadata.get_all("License-File", [])) != sorted(NOTICES)
        or sorted(project["license-files"]) != sorted(NOTICES)
        or tags["Root-Is-Purelib"] != "true"
        or tags.get_all("Tag") != ["py3-none-any"]
    ):
        raise ValueError(
            "Unexpected wheel name, version, license, Python requirement or tag"
        )
    extras = metadata.get_all("Provides-Extra", [])
    requires = [Requirement(text) for text in metadata.get_all("Requires-Dist", [])]
    if (
        sorted(extras) != sorted(project["optional-dependencies"])
        or len(requires) != len(set(requires))
        or set(requires) != expected_requirements(project)
    ):
        raise ValueError(
            "Wheel dependency or extra metadata differs from source declarations"
        )
    entry = configparser.ConfigParser(interpolation=None)
    entry.read_string(archive.read(dist + "entry_points.txt").decode("utf-8"))
    if (
        entry.defaults()
        or entry.sections() != ["console_scripts"]
        or dict(entry["console_scripts"]) != project["scripts"]
    ):
        raise ValueError("Wheel entry points differ from source declarations")
    if archive.read(dist + "top_level.txt").splitlines() != [PACKAGE.encode("ascii")]:
        raise ValueError("Unexpected wheel top-level package")


def verify_record(archive: ZipFile, members: set[str], record: str) -> None:
    seen: set[str] = set()
    for row in csv.reader(io.StringIO(archive.read(record).decode("utf-8"))):
        if len(row) != 3 or row[0] not in members or row[0] in seen:
            raise ValueError("Malformed, duplicate or unknown RECORD row")
        name, digest, size = row
        seen.add(name)
        if name == record:
            if digest or size:
                raise ValueError("Unexpected RECORD self-hash")
        else:
            raw = archive.read(name)
            encoded = (
                base64.urlsafe_b64encode(hashlib.sha256(raw).digest())
                .decode("ascii")
                .rstrip("=")
            )
            if digest != "sha256=" + encoded or size != str(len(raw)):
                raise ValueError("Wheel RECORD mismatch")
    if seen != members:
        raise ValueError("Incomplete wheel RECORD")


def verify(repo: Path, tree: str, wheel: Path, expected_sha: str) -> dict:
    expected, project = source_tree(repo, tree)
    with wheel.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES or hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError("Wheel does not match independently reviewed SHA-256")
    version_raw = git(repo, "cat-file", "-p", expected[PREFIX + "_version.py"])
    if (
        len(version_raw) > 1024 * 1024
        or git_blob(version_raw) != expected[PREFIX + "_version.py"]
    ):
        raise ValueError("Invalid source version blob")
    version = source_version(version_raw)
    with ZipFile(io.BytesIO(raw)) as archive:
        if wheel.name != f"{PACKAGE}-{version}-py3-none-any.whl":
            raise ValueError("Unexpected TNE wheel filename")
        dist = f"{PACKAGE}-{version}.dist-info/"
        mapping = {
            path.removeprefix("src/")
            if path.startswith(PREFIX)
            else dist + "licenses/" + path: digest
            for path, digest in expected.items()
        }
        allowed = set(mapping) | {
            dist + name
            for name in (
                "METADATA",
                "WHEEL",
                "entry_points.txt",
                "top_level.txt",
                "RECORD",
            )
        }
        dirs = {
            "/".join(name.split("/")[:i]) + "/"
            for name in allowed
            for i in range(1, len(name.split("/")))
        }
        seen: set[str] = set()
        members: set[str] = set()
        total = 0
        for info in archive.infolist():
            name = info.orig_filename
            if (
                name != info.filename
                or name.rstrip("/").casefold() in seen
                or name not in (dirs if info.is_dir() else allowed)
                or stat.S_IFMT(info.external_attr >> 16)
                not in {0, stat.S_IFDIR if info.is_dir() else stat.S_IFREG}
            ):
                raise ValueError("Unexpected, ambiguous or nonregular wheel member")
            seen.add(name.rstrip("/").casefold())
            total += info.file_size
            if total > MAX_BYTES or (info.is_dir() and info.file_size):
                raise ValueError("Unexpected wheel member size")
            if not info.is_dir():
                members.add(name)
        if members != allowed:
            raise ValueError("Missing or extra wheel members")
        for name, digest in mapping.items():
            if git_blob(archive.read(name)) != digest:
                raise ValueError(f"Wheel bytes differ from reviewed Git blob: {name}")
        validate_metadata(archive, dist, project, version)
        verify_record(archive, members, dist + "RECORD")
    return {
        "schema": "tne-source-wheel-binding-v1",
        "source_tree": tree,
        "wheel_sha256": expected_sha,
        "version": version,
        "matched_source_members": len(mapping),
        "package_members": len(mapping) - len(NOTICES),
        "license_members": list(NOTICES),
        "generated_metadata_members": len(members) - len(mapping),
        "scope": "Exact source-member bytes, pure wheel metadata and RECORD; no causal build, installed-payload, security, rights or release clearance.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_repo", type=Path)
    parser.add_argument(
        "source_tree", help="Independently reviewed exact full tree SHA-1"
    )
    parser.add_argument("wheel", type=Path)
    parser.add_argument(
        "wheel_sha256", help="Independently reviewed exact wheel SHA-256"
    )
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = verify(args.source_repo, args.source_tree, args.wheel, args.wheel_sha256)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
