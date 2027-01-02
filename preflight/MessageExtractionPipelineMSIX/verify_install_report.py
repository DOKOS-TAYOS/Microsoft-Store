"""Bind a retained pip v1 installation report to reviewed local wheels and venv."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from urllib.request import url2pathname

MAX_REPORT_BYTES = 16 * 1024 * 1024


def normalized_name(name: str) -> str:
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name):
        raise ValueError("Invalid distribution name in installation evidence")
    return re.sub(r"[-_.]+", "-", name).lower()


def unique_fields(pairs: list[tuple[str, object]]) -> dict:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate field in pip installation report")
        result[key] = value
    return result


def verify_report(report_path: Path, expected_sha256: str, wheelhouse: Path, inventory: dict,
                  python_version: str, installed: list[tuple[str, str]]) -> dict:
    """Return sanitized evidence, never the original report or local wheel URLs."""
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("Expected a reviewed pip report SHA-256")
    if not report_path.is_file() or report_path.is_symlink():
        raise ValueError("Expected a retained regular pip report")
    with report_path.open("rb") as stream:
        raw = stream.read(MAX_REPORT_BYTES + 1)
    if len(raw) > MAX_REPORT_BYTES or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("Pip report size or SHA-256 differs from reviewed input")
    report = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
    if not isinstance(report, dict) or report.get("version") != "1":
        raise ValueError("Expected pip installation report schema version 1")
    environment = report.get("environment")
    expected_environment = {
        "implementation_name": "cpython", "platform_python_implementation": "CPython",
        "os_name": "nt", "sys_platform": "win32", "python_full_version": python_version,
        "python_version": ".".join(python_version.split(".")[:2]),
    }
    if (not isinstance(environment, dict)
            or any(environment.get(key) != value for key, value in expected_environment.items())
            or str(environment.get("platform_machine", "")).lower() not in ("amd64", "x86_64")):
        raise ValueError("Pip report does not describe the selected Windows x64 CPython")

    expected = {wheel["name"]: wheel for wheel in inventory["wheels"]}
    actual: dict[str, str] = {}
    for name, version in installed:
        name = normalized_name(name)
        if name in actual:
            raise ValueError("Duplicate installed distribution")
        actual[name] = version
    if not actual.get("pip") or report.get("pip_version") != actual["pip"]:
        raise ValueError("Pip report version differs from installed bootstrap pip")
    expected_versions = {name: wheel["version"] for name, wheel in expected.items()}
    if {name: version for name, version in actual.items()
            if name != "pip" or name in expected} != expected_versions:
        raise ValueError("Installed distributions differ from the wheel inventory")

    entries = report.get("install")
    if not isinstance(entries, list):
        raise ValueError("Expected an installation list in pip report")
    verified = {}
    for entry in entries:
        try:
            metadata = entry["metadata"]
            name = normalized_name(metadata["name"])
            wheel = expected[name]
            download = entry["download_info"]
            url = download["url"]
            if not isinstance(url, str) or any(ord(char) < 32 or ord(char) == 127 for char in url):
                raise ValueError("Invalid wheel URL")
            parts = urlsplit(url)
            archive = download["archive_info"]
            digest = archive["hashes"]["sha256"]
            legacy_digest = archive.get("hash")
            expected_path = wheelhouse.resolve() / wheel["filename"]
            if (name in verified or metadata["version"] != wheel["version"]
                    or entry.get("is_yanked") is not False
                    or parts.scheme != "file" or parts.netloc.lower() not in ("", "localhost")
                    or parts.query or parts.fragment
                    or Path(url2pathname(parts.path)) != expected_path
                    or digest != wheel["sha256"]
                    or (legacy_digest is not None and legacy_digest != f"sha256={digest}")):
                raise ValueError("Wheel report entry differs from reviewed wheel inventory")
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError("Unexpected or incomplete wheel report entry") from exc
        verified[name] = {
            "name": name, "version": wheel["version"],
            "filename": wheel["filename"], "sha256": digest,
        }
    if set(verified) != set(expected):
        raise ValueError("Pip report does not cover every retained wheel")
    return {
        "schema": 1,
        "report_sha256": expected_sha256,
        "pip_version": actual["pip"],
        "python": python_version,
        "wheels": [verified[name] for name in sorted(verified)],
        "installed_versions": dict(sorted(actual.items())),
        "scope": "Report, retained wheels and installed roster match; not proof of actual install "
                 "execution, installed file integrity or redistribution rights.",
    }
