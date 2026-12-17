"""Scope-specific native provenance and minimization for unpackaged TNE x64.

This is not a distributable MSIX manifest or a legal determination.
"""

from __future__ import annotations

import hashlib
import importlib.metadata as md
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path, PurePosixPath

from evidence import verify_git_text, write_json

SDK_VERSION = "1.0.3856.49"
SDK_URL = (
    "https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/"
    f"{SDK_VERSION}/microsoft.web.webview2.{SDK_VERSION}.nupkg"
)
# Only a validation fragment for the already-reviewed minimum desktop baseline.
# No package identity or distributable manifest is created here.
DESKTOP_BASELINE = b"""<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10">
<Dependencies><TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0"
MaxVersionTested="10.0.19041.0"/></Dependencies></Package>"""


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_sources() -> None:
    """Check exact upstream source fragments supporting architecture pruning."""
    expected = {
        "pywebview": ("6.2.1", {
            "webview/platforms/edgechromium.py": "0c8a3400151653355656fcc4fc499e69e21383f2",
            "webview/platforms/mshtml.py": "04b5b435735f29c75d1a3c8df127efe73a0b20b3",
            "webview/platforms/winforms.py": "488233e864939a01d321230d073060a4dc5426c4",
            "webview/util.py": "2ea1881b3d998a84691b02e868bdbeac7b80c420",
        }),
        "clr-loader": ("0.3.1", {
            "clr_loader/ffi/__init__.py": "e6bf7f7287774e5920895f24dd5337f561943c91",
        }),
    }
    for name, (version, sources) in expected.items():
        dist = md.distribution(name)
        if dist.version != version:
            raise RuntimeError(f"Unreviewed source version: {name}")
        for path, blob in sources.items():
            verify_git_text(Path(dist.locate_file(path)), blob)


def check_sdk(root: Path, package: Path, output: Path) -> dict:
    """Compare every bundled SDK file to the exact Microsoft NuGet package."""
    expected = [
        "webview/lib/Microsoft.Web.WebView2.Core.dll",
        "webview/lib/Microsoft.Web.WebView2.WinForms.dll",
        *(f"webview/lib/runtimes/win-{arch}/native/WebView2Loader.dll"
          for arch in ("arm64", "x64", "x86")),
    ]
    with zipfile.ZipFile(package) as archive:
        names = archive.namelist()
        nuspecs = [n for n in names if "/" not in n and n.lower().endswith(".nuspec")]
        if len(nuspecs) != 1:
            raise RuntimeError("Unexpected SDK package manifest.")
        meta = ET.fromstring(archive.read(nuspecs[0]))
        metadata = next(e for e in meta if e.tag.split("}")[-1] == "metadata")
        fields = {e.tag.split("}")[-1]: e for e in metadata}
        if fields["id"].text != "Microsoft.Web.WebView2" or fields["version"].text != SDK_VERSION:
            raise RuntimeError("Unexpected SDK identity or version.")
        license_entry = fields["license"]
        if license_entry.get("type") != "file" or not license_entry.text:
            raise RuntimeError("SDK did not declare a license file.")
        license_text = archive.read(license_entry.text)
        if len(license_text) > 1024 * 1024 or b"\0" in license_text:
            raise RuntimeError("Unexpected SDK license text.")
        decoded = license_text.decode("utf-8-sig")
        if "Microsoft Corporation" not in decoded or "Redistribution" not in decoded:
            raise RuntimeError("Unexpected SDK license terms.")
        notice = output / "licenses" / "runtime" / "WebView2-SDK" / "LICENSE.txt"
        notice.parent.mkdir(parents=True, exist_ok=True)
        notice.write_bytes(license_text)
        matches = []
        for relative in expected:
            file = root / "_internal" / relative
            digest = sha(file)
            basename = file.name.casefold()
            candidates = [
                name for name in names
                if PurePosixPath(name).name.casefold() == basename
                and hashlib.sha256(archive.read(name)).hexdigest() == digest
            ]
            if not candidates:
                raise RuntimeError(f"Frozen SDK binary not byte-identical to NuGet: {relative}")
            matches.append({
                "path": "_internal/" + relative, "sha256": digest,
                "matching_package_members": candidates,
            })
    return {
        "official_package_url": SDK_URL,
        "package_sha256": sha(package),
        "version": SDK_VERSION,
        "license_member": license_entry.text,
        "license_sha256": hashlib.sha256(license_text).hexdigest(),
        "matched_files": matches,
        "scope": "Byte comparison to Microsoft NuGet; not a redistribution approval.",
    }


def minimize_architecture(root: Path) -> list[dict]:
    """Remove only reviewed unused native files for an x64, EdgeChromium-only recipe."""
    import pefile

    if sys.maxsize <= 2**32:
        raise RuntimeError("Expected x64 Python.")
    verify_sources()
    candidates = {
        "clr_loader/ffi/dlls/x86/ClrLoader.dll": 0x14C,
        "webview/lib/runtimes/win-arm64/native/WebView2Loader.dll": 0xAA64,
        "webview/lib/runtimes/win-x86/native/WebView2Loader.dll": 0x14C,
        "webview/lib/WebBrowserInterop.x64.dll": None,
        "webview/lib/WebBrowserInterop.x86.dll": None,
    }
    internal = root / "_internal"
    retained_x64 = internal / "webview/lib/runtimes/win-x64/native/WebView2Loader.dll"
    with pefile.PE(str(retained_x64), fast_load=True) as pe:
        if pe.FILE_HEADER.Machine != 0x8664:
            raise RuntimeError("Expected x64 WebView2 loader.")
    removed = []
    for relative, expected in candidates.items():
        path = internal / relative
        if not path.is_file():
            raise RuntimeError(f"Reviewed native input absent: {relative}")
        with pefile.PE(str(path), fast_load=True) as pe:
            machine = pe.FILE_HEADER.Machine
        if expected is not None and machine != expected:
            raise RuntimeError(f"Unexpected PE architecture: {relative}")
        removed.append({
            "path": "_internal/" + relative,
            "sha256": sha(path), "bytes": path.stat().st_size, "pe_machine": hex(machine),
        })
    for relative in candidates:
        path = internal / relative
        path.unlink()
        if relative.startswith("webview/lib/runtimes/"):
            # pywebview 6.2.1 calls interop_dll_path on all three directories.
            # A text marker retains the non-x64 directory through package creation.
            (path.parent / "ARCHITECTURE.txt").write_text(
                "Directory required by pywebview; no loader for this architecture in x64 build.\n",
                encoding="utf-8",
            )
    return removed


def dynamic_refs(output: Path, names: set[str]) -> list[dict]:
    """Record exact named system DLL references in installed runtime Python source.

    This cannot rule out calculated names or native dynamic loading.
    """
    refs = []
    distributions = json.loads((output / "runtime-distributions.json").read_text(encoding="utf-8"))
    for name in sorted(distributions):
        dist = md.distribution(name)
        for file in dist.files or []:
            relative = PurePosixPath(file.as_posix())
            if relative.is_absolute() or ".." in relative.parts or relative.suffix not in {
                ".py", ".pyi",
            }:
                continue
            path = Path(dist.locate_file(file))
            if not path.is_file():
                continue
            data = path.read_bytes().lower()
            aliases = sorted(dll for dll in names if dll.encode("ascii") in data)
            if aliases:
                refs.append({"distribution": name, "path": relative.as_posix(), "aliases": aliases})
    return refs


def main(root: Path, sdk: Path, output: Path, hub: Path) -> None:
    # First compare all original SDK binaries, then remove reviewed unused copies.
    sdk_report = check_sdk(root, sdk, output)
    removed = minimize_architecture(root)
    sys.path.insert(0, str(hub / "scripts"))
    from system_runtime import remove_system_copies

    system_report = remove_system_copies(
        root, DESKTOP_BASELINE,
        check_loader=lambda names: dynamic_refs(output, names),
        review_reference=lambda _item: False,
    )
    write_json(output / "native-minimization.json", {
        "sdk": sdk_report,
        "removed_architecture_or_legacy": removed,
        "system": system_report,
        "scope": "Proposed Windows.Desktop 19041+ x64 baseline; no MSIX identity or consumer test.",
    })
    print(f"::notice title=SDK provenance and native minimization::{len(sdk_report['matched_files'])} "
          f"SDK byte matches, {len(removed)} architecture/legacy files removed, "
          f"{len(system_report['removed'])} redundant system copies removed.")


if __name__ == "__main__":
    try:
        main(*(Path(value).resolve(strict=True) for value in sys.argv[1:5]))
    except Exception as exc:
        msg = str(exc).replace("%", "%25").replace("\n", "%0A").replace("\r", "%0D")
        print(f"::error title=Native review failed::{msg}", flush=True)
        raise
