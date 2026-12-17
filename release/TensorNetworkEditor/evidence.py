"""Gather review evidence for an undistributed Windows production freeze.

Runtime dependencies are captured before build-only tooling. Notice collection
is best-effort for wheel text files; missing texts are explicitly reported.
No license clearance, certificate entitlement or complete SBOM is inferred.
"""

from __future__ import annotations

import hashlib
import importlib.metadata as md
import json
import re
import shutil
import sys
from pathlib import Path, PurePosixPath

_FORBIDDEN = {
    "torch", "tensorflow", "tensornetwork", "quimb", "tensorkrowch",
    "cefpython3", "pyqt5", "pyqt6", "pyside2", "pyside6", "tkinter",
}


def canonical(value: str) -> str:
    return re.sub(r"[-_.]+", "-", value).lower()


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def text_notice(source: Path, target: Path) -> bool:
    if not source.is_file() or source.stat().st_size > 5 * 1024 * 1024:
        return False
    data = source.read_bytes()
    if not data or b"\x00" in data:
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return True


def verify_git_text(path: Path, expected_blob: str) -> None:
    """Check exact Git text, allowing only Git for Windows CRLF checkout conversion."""
    data = path.read_bytes()
    for candidate in (data, data.replace(b"\r\n", b"\n")):
        blob = hashlib.sha1(f"blob {len(candidate)}\0".encode("ascii") + candidate).hexdigest()
        if blob == expected_blob:
            return
    raise RuntimeError(f"Unmatched upstream text: {path.name}")


def capture_runtime(report: Path, output: Path) -> None:
    """Use pip's exact clean-venv installation report; omit URLs and local paths."""
    items = json.loads(report.read_text(encoding="utf-8"))["install"]
    releases = {}
    report_dir = output / "licenses" / "python"
    for item in items:
        metadata = item["metadata"]
        name = canonical(metadata["name"])
        if name in _FORBIDDEN:
            raise RuntimeError(f"Forbidden optional package: {name}")
        dist = md.distribution(name)
        if dist.version != metadata["version"]:
            raise RuntimeError(f"Installed distribution differs from report: {name}")
        archive_hash = (
            item.get("download_info", {}).get("archive_info", {}).get("hashes", {}).get("sha256")
        )
        source_notices = []
        if name == "proxy-tools":
            if dist.version != "0.1.0" or archive_hash != (
                "ccb3751f529c047e2d8a58440d86b205303cf0fe8146f784d1cbcd94f0a28010"
            ):
                raise RuntimeError("proxy-tools source archive is not the reviewed PyPI release.")
            verify_git_text(
                Path(dist.locate_file("proxy_tools/__init__.py")),
                "ea266c8f49da949ec6199a616609637c9aab3fb8",
            )
            source_dir = Path(__file__).with_name("licenses") / "proxy-tools-0.1.0"
            notice = source_dir / "LICENSE.txt"
            verify_git_text(notice, "078411c7399fbc0454f36cbe8c8cdbaaba7ebc95")
            for filename in ("LICENSE.txt", "README.md"):
                rel = "source-review/" + filename
                if not text_notice(source_dir / filename, report_dir / name / rel):
                    raise RuntimeError(f"Missing proxy-tools source review input: {filename}")
                source_notices.append(rel)
        licenses = []
        for record in dist.files or []:
            relative = PurePosixPath(record.as_posix())
            if relative.is_absolute() or ".." in relative.parts:
                continue
            if not any(
                any(word in part.lower() for word in ("license", "notice", "copying", "copyright"))
                for part in relative.parts
            ):
                continue
            # Copy text only, not a coincidentally named binary or bytecode.
            if relative.suffix.lower() not in {"", ".txt", ".md", ".rst", ".lic", ".html"}:
                continue
            target = report_dir / name / Path(*relative.parts)
            if text_notice(Path(dist.locate_file(record)), target):
                licenses.append(relative.as_posix())
        releases[name] = {
            "version": dist.version,
            "license_expression": dist.metadata.get("License-Expression"),
            "license_classifiers": [
                x for x in dist.metadata.get_all("Classifier", []) if x.startswith("License ::")
            ],
            "notice_files": sorted(licenses),
            "source_review_notice_files": source_notices,
            "archive_sha256": archive_hash,
        }
    if "tensor-network-editor" not in releases or "pywebview" not in releases:
        raise RuntimeError("Runtime install report lacks required distributions.")
    write_json(output / "runtime-distributions.json", releases)
    pinned = [f"{name}=={entry['version']}" for name, entry in sorted(releases.items())
              if name != "tensor-network-editor"]
    expected = Path(__file__).with_name("runtime-constraints.txt")
    if expected.exists():
        reviewed = [line.strip() for line in expected.read_text(encoding="utf-8").splitlines()
                    if line.strip() and not line.startswith("#")]
        if sorted(pinned) != sorted(reviewed):
            raise RuntimeError("Resolved runtime closure differs from the committed constraints.")
    (output / "runtime-constraints.txt").write_text("\n".join(pinned) + "\n", encoding="utf-8")
    print("::notice title=Resolved runtime versions::" + "; ".join(pinned))
    missing = [name for name, entry in releases.items() if not entry["notice_files"]]
    print("::notice title=Wheel notice gaps::" + (", ".join(missing) or "None detected"))
    unresolved = [name for name in missing if not releases[name]["source_review_notice_files"]]
    print("::notice title=Missing wheel and source notice texts::" + (
        ", ".join(unresolved) or "None detected; substantive license review still required."
    ))


def finish(root: Path, output: Path, source: Path, hub: Path) -> None:
    """Include reviewed inputs and record every final file and native binary."""
    licenses = output / "licenses"
    resolved = json.loads((output / "runtime-distributions.json").read_text(encoding="utf-8"))
    for name, entry in resolved.items():
        if md.version(name) != entry["version"]:
            raise RuntimeError(f"Runtime version changed after installing build tools: {name}")
    if not text_notice(source / "LICENSE", licenses / "upstream" / "LICENSE"):
        raise RuntimeError("Missing canonical upstream license.")
    vendor = source / "THIRD_PARTY_LICENSES"
    if vendor.is_file():
        if not text_notice(vendor, licenses / "upstream" / vendor.name):
            raise RuntimeError("Unreadable upstream vendor notice.")
    elif vendor.is_dir():
        for path in vendor.rglob("*"):
            if path.is_file() and not text_notice(
                path, licenses / "upstream" / vendor.name / path.relative_to(vendor)
            ):
                raise RuntimeError(f"Non-text or unreadable vendor notice: {path.name}")
    else:
        raise RuntimeError("Missing upstream third-party license input.")
    if sys.version_info[:3] != (3, 12, 10):
        raise RuntimeError("CPython notices only reviewed for 3.12.10.")
    if not text_notice(Path(sys.base_prefix) / "LICENSE.txt", licenses / "runtime" / "CPython.txt"):
        raise RuntimeError("Missing Windows CPython license.")
    extra = hub / "licenses" / "runtime" / "cpython-3.12.10"
    required_extra = {
        "OpenSSL/LICENSE.txt": "3e705150955c622ca1e9d2c71a9c3dfe2c830fcb",
        "Expat/LICENSE.txt": "ce9e5939291e45f9633f540efc6ae58a26c041ef",
        "zlib/LICENSE.txt": "ab8ee6f71428c3e4646b12b64ad387cde33462e5",
    }
    for relative, blob in required_extra.items():
        path = extra / relative
        verify_git_text(path, blob)
        if not text_notice(path, licenses / "runtime" / relative):
            raise RuntimeError(f"Missing runtime notice: {relative}")
    # PyInstaller bootloader is actually distributed; include its license text.
    pyinstaller = md.distribution("pyinstaller")
    if pyinstaller.version != "6.22.3":
        raise RuntimeError("PyInstaller notices only reviewed for 6.22.3.")
    # Upstream COPYING.txt contains the actual bootloader exception, GPL,
    # Apache and MIT terms. Some wheel versions use COPYING rather than LICENSE.
    canonical_notice = Path(__file__).with_name("licenses") / "pyinstaller-6.22.3" / "COPYING.txt"
    if not text_notice(canonical_notice, licenses / "bootloader" / "COPYING.txt"):
        raise RuntimeError("Missing canonical PyInstaller license/exception input.")
    if "Bootloader Exception" not in canonical_notice.read_text(encoding="utf-8"):
        raise RuntimeError("PyInstaller notice lacks the bootloader exception.")
    for entry in pyinstaller.files or []:
        relative = PurePosixPath(entry.as_posix())
        if relative.is_absolute() or ".." in relative.parts:
            continue
        if any(word in relative.name.lower() for word in ("license", "copying", "notice", "exception")):
            if relative.suffix.lower() in {"", ".txt", ".md", ".rst"}:
                text_notice(
                    Path(pyinstaller.locate_file(entry)),
                    licenses / "bootloader" / "wheel" / Path(*relative.parts),
                )
    # Copy only the text notices actually captured in this run.
    shutil.copytree(licenses, root / "licenses")
    inventory = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        if path.is_relative_to(root / "_internal"):
            parts = [part.lower() for part in path.relative_to(root).parts]
            if any(part in _FORBIDDEN for part in parts):
                raise RuntimeError(f"Excluded package present: {relative}")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        inventory.append({"path": relative, "bytes": path.stat().st_size, "sha256": digest})
    if not (root / "TensorNetworkEditor.exe").is_file():
        raise RuntimeError("Missing production entry executable.")
    assets = root / "_internal" / "tensor_network_editor" / "app" / "static"
    for rel in ("index.html", "app.css", "js/main.js", "vendor/cytoscape.min.js", "favicon.ico"):
        if not (assets / rel).is_file():
            raise RuntimeError(f"Missing frozen asset: {rel}")
    native = [row for row in inventory if Path(row["path"]).suffix.lower() in {".dll", ".pyd", ".exe"}]
    write_json(output / "frozen-inventory.json", inventory)
    write_json(output / "native-inventory.json", native)
    write_json(output / "build-tools.json", {"python": sys.version, "pyinstaller": pyinstaller.version})
    total = sum(row["bytes"] for row in inventory)
    print(f"::notice title=Production freeze inventory::{len(inventory)} files; {total} bytes; "
          f"{len(native)} native binaries. License review pending.")


def main() -> None:
    action = sys.argv[1]
    if action == "runtime":
        capture_runtime(Path(sys.argv[2]), Path(sys.argv[3]))
    elif action == "finish":
        finish(*(Path(value).resolve(strict=True) for value in sys.argv[2:6]))
    else:
        raise SystemExit("Expected runtime or finish.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Keep the concrete failure visible in CI annotations without raw paths.
        message = str(exc).replace("%", "%25").replace("\n", "%0A").replace("\r", "%0D")
        print(f"::error title=Release evidence failed::{message}", flush=True)
        raise
