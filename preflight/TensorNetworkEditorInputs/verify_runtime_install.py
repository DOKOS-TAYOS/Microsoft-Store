"""Reconcile a reviewed CP314 TNE runtime lock with an actual offline installation."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as md
import json
import platform
import re
import struct
import subprocess
import sys
import sysconfig
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

from verify_proxy_tools_wheel import MODULE_BLOB, NOTICE_BLOB, SDIST_SHA256, canonical

REQUIRED = {
    "tensor-network-editor",
    "matplotlib",
    "opt-einsum",
    "pywebview",
    "proxy-tools",
}
FORBIDDEN = {
    "pip",
    "pyinstaller",
    "wheel",
    "torch",
    "tensorflow",
    "tensornetwork",
    "quimb",
    "tensorkrowch",
    "cefpython3",
    "pyqt5",
    "pyqt6",
    "pyside2",
    "pyside6",
    "tkinter",
}
LOCK_LINE = re.compile(
    r"([a-z0-9][a-z0-9-]*)==([A-Za-z0-9.!+_-]+) --hash=sha256:([a-f0-9]{64})"
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_lock(data: bytes) -> dict[str, tuple[str, str]]:
    """One canonical exact name/version/hash per independently reviewed wheel."""
    entries = {}
    for raw in data.decode("utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = LOCK_LINE.fullmatch(line)
        if not match:
            raise ValueError("Expected an exact single-wheel SHA-256 lock")
        name, release, digest = match.groups()
        if canonical(name) != name or name in entries:
            raise ValueError("Duplicate or noncanonical runtime lock name")
        entries[name] = (release, digest)
    if not REQUIRED <= entries.keys() or FORBIDDEN & entries.keys():
        raise ValueError(
            "Missing runtime roots or unexpected optional/build distribution"
        )
    return entries


def check_install(
    lock: dict[str, tuple[str, str]],
    report: dict,
    installed: dict[str, str],
    binding: dict,
    report_digest: str,
) -> None:
    """Compare exact artifact identities and installed roster; no package imports."""
    observed = {}
    for item in report["install"]:
        metadata = item["metadata"]
        name = canonical(metadata["name"])
        download = item["download_info"]
        url = urlsplit(download["url"])
        if (
            url.scheme != "file"
            or url.netloc not in {"", "localhost"}
            or not unquote(url.path).lower().endswith(".whl")
        ):
            raise ValueError("Expected an offline wheel-only installation report")
        digest = download["archive_info"]["hashes"]["sha256"]
        if name in observed:
            raise ValueError("Duplicate install-report distribution")
        observed[name] = (metadata["version"], digest)
    if observed != lock:
        raise ValueError(
            "Install report differs from independently reviewed runtime lock"
        )
    if set(installed) != set(lock) | {"pip"} or any(
        installed[name] != release for name, (release, _) in lock.items()
    ):
        raise ValueError(
            "Installed runtime roster differs from exact lock plus bootstrap pip"
        )
    if lock["proxy-tools"][0] != "0.1.0":
        raise ValueError("Proxy-tools source review does not cover this release")
    expected = {
        "schema": "proxy-tools-0.1.0-derived-wheel-binding-v1",
        "name": "proxy-tools",
        "version": "0.1.0",
        "source_sdist_sha256": SDIST_SHA256,
        "derived_wheel_sha256": lock["proxy-tools"][1],
        "install_report_sha256": report_digest,
        "wheel_and_installed_module_git_blob": MODULE_BLOB,
        "reviewed_source_notice_git_blob": NOTICE_BLOB,
    }
    if any(binding.get(key) != value for key, value in expected.items()):
        raise ValueError(
            "Proxy-tools identity evidence does not bind this lock and installation"
        )


def host_check() -> Path:
    """Require the selected conventional CPython 3.14.11 Windows x64 venv."""
    prefix = Path(sys.prefix).resolve(strict=True)
    if (
        sys.platform != "win32"
        or sys.implementation.name != "cpython"
        or sys.version_info[:3] != (3, 14, 11)
        or struct.calcsize("P") != 8
        or platform.machine().lower() not in {"amd64", "x86_64"}
        or sysconfig.get_config_var("Py_GIL_DISABLED") != 0
        or not getattr(sys, "_is_gil_enabled", lambda: False)()
        or prefix == Path(sys.base_prefix).resolve(strict=True)
    ):
        raise ValueError("Expected the reviewed conventional Windows CP314 x64 venv")
    return prefix


def installed_distributions(prefix: Path) -> dict[str, md.Distribution]:
    result = {}
    for distribution in md.distributions():
        name = canonical(distribution.metadata["Name"])
        location = Path(distribution.locate_file("")).resolve(strict=True)
        if name in result or not location.is_relative_to(prefix):
            raise ValueError("Duplicate or external installed distribution")
        result[name] = distribution
    return result


def notices(distribution: md.Distribution, prefix: Path) -> list[dict]:
    """Record actual accessible wheel notice identities, not legal sufficiency."""
    result = []
    for record in distribution.files or []:
        relative = PurePosixPath(record.as_posix())
        if relative.is_absolute() or ".." in relative.parts:
            continue
        if not any(
            word in part.lower()
            for part in relative.parts
            for word in ("license", "notice", "copying", "copyright")
        ):
            continue
        if relative.suffix.lower() not in {"", ".txt", ".md", ".rst", ".lic", ".html"}:
            continue
        path = Path(distribution.locate_file(record)).resolve(strict=True)
        if not path.is_relative_to(prefix) or not path.is_file():
            raise ValueError("Unexpected notice path")
        if path.stat().st_size > 5 * 1024 * 1024:
            raise ValueError("Unexpectedly large notice")
        data = path.read_bytes()
        if not data or b"\x00" in data:
            continue
        result.append(
            {"member": relative.as_posix(), "bytes": len(data), "sha256": sha(data)}
        )
    return sorted(result, key=lambda row: row["member"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime_lock", type=Path)
    parser.add_argument("install_report", type=Path)
    parser.add_argument("proxy_binding", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prefix = host_check()
    lock_bytes, report_bytes, binding_bytes = (
        path.read_bytes()
        for path in (args.runtime_lock, args.install_report, args.proxy_binding)
    )
    lock = read_lock(lock_bytes)
    distributions = installed_distributions(prefix)
    check_install(
        lock,
        json.loads(report_bytes),
        {name: dist.version for name, dist in distributions.items()},
        json.loads(binding_bytes),
        sha(report_bytes),
    )
    subprocess.run(
        [sys.executable, "-I", "-m", "pip", "check"],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    runtime = {}
    for name, (release, digest) in sorted(lock.items()):
        dist = distributions[name]
        runtime[name] = {
            "version": release,
            "wheel_sha256": digest,
            "license_expression": dist.metadata.get("License-Expression"),
            "license_classifiers": [
                c
                for c in dist.metadata.get_all("Classifier", [])
                if c.startswith("License ::")
            ],
            "wheel_notice_identities": notices(dist, prefix),
        }
    result = {
        "schema": "tne-cp314-runtime-install-review-v1",
        "python": "3.14.11",
        "architecture": "x64",
        "gil_enabled": True,
        "runtime_lock_sha256": sha(lock_bytes),
        "install_report_sha256": sha(report_bytes),
        "proxy_binding_sha256": sha(binding_bytes),
        "bootstrap_pip": distributions["pip"].version,
        "pip_check": "pass",
        "runtime": runtime,
        "wheel_notice_gaps": [
            name for name, row in runtime.items() if not row["wheel_notice_identities"]
        ],
        "scope": "Runtime install identity and notice inventory only; no audit, native, rights or release clearance.",
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Keep machine paths and untrusted dependency metadata out of diagnostics.
        print(
            f"Runtime installation review failed: {type(error).__name__}",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
