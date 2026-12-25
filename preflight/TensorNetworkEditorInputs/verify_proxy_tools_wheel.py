"""Bind a privately derived proxy-tools wheel to reviewed source and install evidence.

This passive gate neither builds nor installs anything. The expected wheel digest
must come from the retained, independently reviewed hash lock; a match does not
prove the wheel was built from the sdist or establish redistribution clearance.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import importlib.metadata as md
import io
import json
import re
import stat
import sys
from email.parser import BytesParser
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

SDIST_SHA256 = "ccb3751f529c047e2d8a58440d86b205303cf0fe8146f784d1cbcd94f0a28010"
MODULE_BLOB = "ea266c8f49da949ec6199a616609637c9aab3fb8"
NOTICE_BLOB = "078411c7399fbc0454f36cbe8c8cdbaaba7ebc95"
MODULE = "proxy_tools/__init__.py"
DIST_INFO = "proxy_tools-0.1.0.dist-info/"
NAME = "proxy-tools"
VERSION = "0.1.0"


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_blob(data: bytes, expected: str, label: str) -> None:
    """Match the historical exact Git text, permitting only CRLF checkout conversion."""
    for candidate in (data, data.replace(b"\r\n", b"\n")):
        actual = hashlib.sha1(
            f"blob {len(candidate)}\0".encode("ascii") + candidate
        ).hexdigest()
        if actual == expected:
            return
    raise ValueError(f"{label} does not match the reviewed Git blob")


def canonical(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def verify_record(archive: ZipFile, members: set[str]) -> None:
    """Require one valid SHA-256 RECORD entry for each actual file except RECORD."""
    record = DIST_INFO + "RECORD"
    rows = list(csv.reader(io.StringIO(archive.read(record).decode("utf-8"))))
    seen: set[str] = set()
    for row in rows:
        if len(row) != 3:
            raise ValueError("Malformed wheel RECORD row")
        name, digest, size = row
        if name in seen or name not in members:
            raise ValueError("Duplicate or unknown wheel RECORD member")
        seen.add(name)
        if name == record:
            if digest or size:
                raise ValueError("Wheel RECORD must not hash itself")
        else:
            data = archive.read(name)
            actual = (
                base64.urlsafe_b64encode(hashlib.sha256(data).digest())
                .decode()
                .rstrip("=")
            )
            if digest != f"sha256={actual}" or size != str(len(data)):
                raise ValueError(f"Wheel RECORD mismatch: {name}")
    if seen != members:
        raise ValueError("Wheel RECORD does not cover the exact wheel files")


def verify_wheel(wheel: Path) -> list[str]:
    with ZipFile(wheel) as archive:
        seen: set[str] = set()
        members: set[str] = set()
        total = 0
        for info in archive.infolist():
            name = info.filename
            relative = PurePosixPath(name)
            if (
                relative.is_absolute()
                or ".." in relative.parts
                or "\\" in name
                or ":" in name
                or relative.as_posix() != name.rstrip("/")
                or name.rstrip("/").lower() in seen
            ):
                raise ValueError("Ambiguous, duplicate or unsafe wheel member")
            kind = stat.S_IFMT(info.external_attr >> 16)
            if kind not in {0, stat.S_IFDIR if info.is_dir() else stat.S_IFREG}:
                raise ValueError("Non-regular wheel member")
            seen.add(name.rstrip("/").lower())
            total += info.file_size
            if total > 5 * 1024 * 1024:
                raise ValueError("Unexpectedly large source-only wheel")
            if info.is_dir():
                continue
            if name != MODULE and not name.startswith(DIST_INFO):
                raise ValueError(f"Unexpected wheel payload: {name}")
            members.add(name)
        required = {
            MODULE,
            *(DIST_INFO + item for item in ("METADATA", "WHEEL", "RECORD")),
        }
        if not required <= members:
            raise ValueError("Wheel metadata or expected module is missing")
        metadata = BytesParser().parsebytes(archive.read(DIST_INFO + "METADATA"))
        if (
            canonical(metadata.get("Name", "")) != NAME
            or metadata.get("Version") != VERSION
        ):
            raise ValueError("Unexpected derived wheel name/version")
        wheel_info = BytesParser().parsebytes(archive.read(DIST_INFO + "WHEEL"))
        tags = wheel_info.get_all("Tag", [])
        if (
            wheel_info.get("Root-Is-Purelib", "").lower() != "true"
            or not tags
            or any(not tag.endswith("-none-any") for tag in tags)
        ):
            raise ValueError("Expected a pure-Python wheel")
        verify_blob(archive.read(MODULE), MODULE_BLOB, "Wheel module")
        verify_record(archive, members)
        return sorted(members)


def verify_install_report(report: Path, expected_digest: str) -> None:
    items = json.loads(report.read_text(encoding="utf-8"))["install"]
    matches = [item for item in items if canonical(item["metadata"]["name"]) == NAME]
    if len(matches) != 1:
        raise ValueError("Expected exactly one proxy-tools install report entry")
    item = matches[0]
    digest = (
        item.get("download_info", {})
        .get("archive_info", {})
        .get("hashes", {})
        .get("sha256")
    )
    if item["metadata"]["version"] != VERSION or digest != expected_digest:
        raise ValueError("Install report does not bind the reviewed derived wheel")


def verify(
    sdist: Path,
    wheel: Path,
    expected_wheel_sha256: str,
    report: Path,
    installed_module: Path,
    reviewed_notice: Path,
) -> dict[str, object]:
    if not re.fullmatch(r"[a-f0-9]{64}", expected_wheel_sha256):
        raise ValueError(
            "Expected a SHA-256 from the independently reviewed wheel lock"
        )
    if sha256(sdist) != SDIST_SHA256:
        raise ValueError("Unreviewed source archive")
    if sha256(wheel) != expected_wheel_sha256:
        raise ValueError(
            "Derived wheel differs from the independently reviewed hash lock"
        )
    members = verify_wheel(wheel)
    verify_install_report(report, expected_wheel_sha256)
    verify_blob(installed_module.read_bytes(), MODULE_BLOB, "Installed module")
    verify_blob(reviewed_notice.read_bytes(), NOTICE_BLOB, "Source license notice")
    return {
        "schema": "proxy-tools-0.1.0-derived-wheel-binding-v1",
        "name": NAME,
        "version": VERSION,
        "source_sdist_sha256": SDIST_SHA256,
        "derived_wheel_sha256": expected_wheel_sha256,
        "install_report_sha256": sha256(report),
        "wheel_and_installed_module_git_blob": MODULE_BLOB,
        "reviewed_source_notice_git_blob": NOTICE_BLOB,
        "wheel_files": members,
        "scope": "Passive identity binding only; retain independent build-input and legal review evidence.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdist", type=Path)
    parser.add_argument("wheel", type=Path)
    parser.add_argument(
        "expected_wheel_sha256", help="Digest from the independently reviewed lock"
    )
    parser.add_argument("install_report", type=Path)
    parser.add_argument("output", type=Path, help="New sanitized JSON evidence file")
    args = parser.parse_args()
    notice = (
        Path(__file__).resolve().parents[2]
        / "release"
        / "TensorNetworkEditor"
        / "licenses"
        / "proxy-tools-0.1.0"
        / "LICENSE.txt"
    )
    if sys.prefix == sys.base_prefix:
        raise ValueError("Run using the dedicated candidate virtual environment")
    dist = md.distribution(NAME)
    if dist.version != VERSION:
        raise ValueError("Unexpected installed proxy-tools version")
    installed_module = Path(dist.locate_file(MODULE)).resolve(strict=True)
    if not installed_module.is_relative_to(Path(sys.prefix).resolve(strict=True)):
        raise ValueError(
            "Installed module is outside the candidate virtual environment"
        )
    result = verify(
        args.sdist,
        args.wheel,
        args.expected_wheel_sha256,
        args.install_report,
        installed_module,
        notice,
    )
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(
        "Verified proxy-tools source/derived wheel/install identity; build and rights review remain."
    )


if __name__ == "__main__":
    main()
