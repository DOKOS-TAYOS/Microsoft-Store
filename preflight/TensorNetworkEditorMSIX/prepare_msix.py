"""Stage a private TNE x64 MSIX payload from a separately reviewed freeze.

Explicit publisher-confirmed distinct identity; no package signing, submission or
distribution. Never substitute another product or upload the output to public CI.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath
from typing import Any

from PIL import Image, ImageOps

FOUNDATION = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
UAP = "http://schemas.microsoft.com/appx/manifest/uap/windows10"
UAP10 = UAP + "/10"
RESCAP = FOUNDATION + "/restrictedcapabilities"
MIN_WINDOWS = "10.0.19041.0"
EXECUTABLE = "TensorNetworkEditor.exe"
ICON = "_internal/tensor_network_editor/app/static/favicon.ico"
REVIEWED = {
    ICON: "d95c4504acccdb87ac21c3d677fc0f44d6d2a5e5f816c26ba844214d0db7badc",
    "_internal/msvcp140.dll":
        "0f885b509a685d2bbfa652fed26b5fb31d88fbdab0a978c641d1c7b8aa460aa9",
    "_internal/vcruntime140.dll":
        "d5e4d9a3e835fa679450145d6a7d94e36573a509317111904d9b3712c30d9066",
    "_internal/vcruntime140_1.dll":
        "1f2d41c4aa5db0bc33ebf7b66d72943a817d7ce6cbe880502a9403823633093f",
    "_internal/numpy/_core/_multiarray_umath.cp312-win_amd64.pyd":
        "3bd50e8496eb0c86572c6694612da8754f6788e60fc0cc08bd090405febadcc0",
    "_internal/numpy/fft/_pocketfft_umath.cp312-win_amd64.pyd":
        "b2ca1b92bb98ae76c7efe2fc72d3db5e0507dd341f0ae734edd8a8ca7feb2708",
    "_internal/numpy.libs/libscipy_openblas64_-4e39871015dc1470c682dc512497ee22.dll":
        "4e39871015dc1470c682dc512497ee22cc0dd189fc35aac1d6767605843f2a7a",
    "_internal/webview/lib/runtimes/win-x64/native/WebView2Loader.dll":
        "eb5335edeaa6f2122c044e82aab2351dc8c9b4e0fe5e578c71922fb61be285e7",
    "licenses/runtime/WebView2-SDK/LICENSE.txt":
        "0af8f1b807512aae39c2ac1aa4d0cae65cabecb6fd554b8439a5162a0d6eca55",
    "licenses/THIRD_PARTY_BINARY_MODIFICATIONS.txt":
        "1e1e02f079678179a91ce56fed6e584b7db2fca005fec37e8002e36fcab6af68",
}
IDENTITY_KEYS = {
    "name", "publisher", "publisher_display_name", "store_id", "display_name", "version",
}
OTHER_PRODUCT_NAMES = {
    "alejandro-mata-ali.regressionlab", "alejandro-mata-ali.differentiallab",
    "alejandro-mata-ali.transtools",
}
OTHER_PRODUCT_IDS = {"9MWSB69HRS4R", "9NMFN3JQW7N9", "9NZBTTF6K2WZ"}
ASSETS = {"StoreLogo": 50, "Square44x44Logo": 44, "Square150x150Logo": 150}
SHA256 = re.compile(r"[a-f0-9]{64}\Z")
UNSAFE_NAME = re.compile(r'[<>:"\\|?*\x00-\x1f]')


def _unique_json(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("Duplicate JSON key")
        value[key] = item
    return value


def validate_identity(value: Any) -> dict[str, str]:
    """Validate shape only; the publisher must supply the actual reserved identity."""
    if not isinstance(value, dict) or set(value) != IDENTITY_KEYS:
        raise ValueError("Supply all six exact Partner Center identity/version fields.")
    if any(not isinstance(item, str) or not item or item != item.strip()
           or any(ord(char) < 32 for char in item) for item in value.values()):
        raise ValueError("Identity fields must be nonempty strings without control characters.")
    if not re.fullmatch(r"[A-Za-z0-9.-]{3,50}", value["name"]):
        raise ValueError("Invalid package name syntax.")
    if not value["publisher"].startswith("CN=") or len(value["publisher"]) <= 3:
        raise ValueError("Supply the exact Partner Center publisher distinguished name.")
    if not re.fullmatch(r"[A-Z0-9]{12}", value["store_id"]):
        raise ValueError("Supply the actual Store product ID.")
    if (value["name"].casefold() in OTHER_PRODUCT_NAMES
            or value["store_id"] in OTHER_PRODUCT_IDS
            or value["display_name"].casefold() in {"regressionlab", "differentiallab", "transtools"}):
        raise ValueError("Cannot reuse another application's identity.")
    version = value["version"]
    if not re.fullmatch(r"[0-9]{1,5}(?:\.[0-9]{1,5}){3}", version):
        raise ValueError("Supply a four-component Store package version.")
    parts = [int(part) for part in version.split(".")]
    if not 1 <= parts[0] <= 65535 or any(part > 65535 for part in parts) or parts[3] != 0:
        raise ValueError("Invalid Store package version or nonzero reserved revision.")
    if ".".join(map(str, parts)) != version:
        raise ValueError("Use canonical decimal package version components.")
    if any(len(value[key]) > 256 for key in ("display_name", "publisher_display_name")):
        raise ValueError("Manifest display names are too long.")
    return dict(value)


def load_confirmed_identity(path: Path) -> dict[str, str]:
    """Require the exact owner-confirmed TNE reservation and selected version."""
    identity = validate_identity(json.loads(
        path.read_text(encoding="utf-8"), object_pairs_hook=_unique_json
    ))
    recorded = validate_identity(json.loads(
        Path(__file__).with_name("store_identity.json").read_text(encoding="utf-8"),
        object_pairs_hook=_unique_json,
    ))
    if identity != recorded:
        raise ValueError("Identity differs from the recorded TNE Partner Center reservation.")
    return identity


def make_manifest(identity: dict[str, str]) -> bytes:
    """Render the already-reviewed desktop process model, not an AppContainer."""
    identity = validate_identity(identity)
    for prefix, uri in (("", FOUNDATION), ("uap", UAP), ("uap10", UAP10), ("rescap", RESCAP)):
        ET.register_namespace(prefix, uri)

    def f(name: str) -> str:
        return f"{{{FOUNDATION}}}{name}"

    package = ET.Element(f("Package"), {"IgnorableNamespaces": "uap uap10 rescap"})
    ET.SubElement(package, f("Identity"), {
        "Name": identity["name"], "Publisher": identity["publisher"],
        "Version": identity["version"], "ProcessorArchitecture": "x64",
    })
    props = ET.SubElement(package, f("Properties"))
    ET.SubElement(props, f("DisplayName")).text = identity["display_name"]
    ET.SubElement(props, f("PublisherDisplayName")).text = identity["publisher_display_name"]
    ET.SubElement(props, f("Logo")).text = r"Assets\StoreLogo.png"
    resources = ET.SubElement(package, f("Resources"))
    ET.SubElement(resources, f("Resource"), {"Language": "en-us"})
    deps = ET.SubElement(package, f("Dependencies"))
    ET.SubElement(deps, f("TargetDeviceFamily"), {
        "Name": "Windows.Desktop", "MinVersion": MIN_WINDOWS, "MaxVersionTested": MIN_WINDOWS,
    })
    apps = ET.SubElement(package, f("Applications"))
    app = ET.SubElement(apps, f("Application"), {
        "Id": "App", "Executable": EXECUTABLE,
        f"{{{UAP10}}}RuntimeBehavior": "win32App", f"{{{UAP10}}}TrustLevel": "mediumIL",
    })
    ET.SubElement(app, f"{{{UAP}}}VisualElements", {
        "DisplayName": identity["display_name"],
        "Description": "Visual tensor network editing, contraction planning and code generation.",
        "BackgroundColor": "transparent",
        "Square150x150Logo": r"Assets\Square150x150Logo.png",
        "Square44x44Logo": r"Assets\Square44x44Logo.png",
    })
    caps = ET.SubElement(package, f("Capabilities"))
    ET.SubElement(caps, f"{{{RESCAP}}}Capability", {"Name": "runFullTrust"})
    ET.indent(package)
    return ET.tostring(package, encoding="utf-8", xml_declaration=True)


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_reviewed_inventory(path: Path, expected_digest: str) -> dict[str, dict[str, Any]]:
    """Bind the staging input to a separately selected SHA-256 review inventory."""
    with path.open("rb") as stream:
        raw = stream.read(16 * 1024**2 + 1)
    if (
        len(raw) > 16 * 1024**2 or not SHA256.fullmatch(expected_digest)
        or hashlib.sha256(raw).hexdigest() != expected_digest
    ):
        raise ValueError("Reviewed inventory digest differs or inventory is oversized.")
    value = json.loads(raw, object_pairs_hook=_unique_json)
    if not isinstance(value, list) or not 1 <= len(value) <= 10000:
        raise ValueError("Invalid inventory size.")
    result: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    for row in value:
        if not isinstance(row, dict) or set(row) != {"path", "bytes", "sha256"}:
            raise ValueError("Invalid inventory row.")
        name = row["path"]
        if not isinstance(name, str) or not name:
            raise ValueError("Invalid inventory path.")
        parts = PurePosixPath(name).parts
        if (
            name != "/".join(parts) or name.startswith("/") or not parts
            or any(part in {".", ".."} or UNSAFE_NAME.search(part) or part.endswith((".", " "))
                   for part in parts)
            or name.casefold() in seen
            or type(row["bytes"]) is not int or row["bytes"] < 0
            or not isinstance(row["sha256"], str) or not SHA256.fullmatch(row["sha256"])
        ):
            raise ValueError("Invalid or conflicting inventory entry.")
        seen.add(name.casefold())
        if (
            parts[0].casefold() in {"assets", "appxmanifest.xml", "appxblockmap.xml",
                                     "appxsignature.p7x", "[content_types].xml"}
            or any(part.casefold() in {"torch", "tensorflow", "tensornetwork", "quimb",
                                      "tensorkrowch", "cefpython3"} for part in parts)
            or parts[-1].lower().startswith(("api-ms-win-", "msvcp140-"))
            or parts[-1].lower() == "ucrtbase.dll"
        ):
            raise ValueError("Unexpected package metadata or excluded runtime in freeze.")
        result[name] = row
    if sum(row["bytes"] for row in result.values()) > 1024**3:
        raise ValueError("Unexpectedly large frozen payload.")
    if EXECUTABLE not in result or any(
        name not in result or result[name]["sha256"] != digest
        for name, digest in REVIEWED.items()
    ):
        raise ValueError("Exact reviewed r101 native/artwork inputs are required.")
    return result


def require_no_install_origin(expected: dict[str, dict[str, Any]]) -> None:
    """Frozen Store payloads must not carry installer-local direct URL provenance."""
    if any(name.rsplit("/", 1)[-1].casefold() == "direct_url.json" for name in expected):
        raise ValueError("Installer origin metadata must be reviewed and excluded before staging.")


def verify_tree(root: Path, expected: dict[str, dict[str, Any]]) -> None:
    if root.is_symlink() or root.is_junction() or not root.is_dir():
        raise ValueError("Unsafe frozen/staging directory.")
    observed: set[str] = set()
    for directory, folders, files in os.walk(root, topdown=True, followlinks=False):
        for name in folders:
            path = Path(directory) / name
            if path.is_symlink() or path.is_junction() or not path.is_dir():
                raise ValueError("Unsafe directory in frozen payload.")
        for name in files:
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            if path.is_symlink() or path.is_junction() or not path.is_file():
                raise ValueError("Unsafe file in frozen payload.")
            if relative not in expected or relative in observed:
                raise ValueError(f"Unreviewed frozen file: {relative}")
            row = expected[relative]
            if path.stat().st_size != row["bytes"] or sha(path) != row["sha256"]:
                raise ValueError(f"Frozen file differs from reviewed inventory: {relative}")
            observed.add(relative)
    if observed != set(expected):
        raise ValueError("Reviewed frozen files are missing.")


def create_assets(icon: Path, output: Path) -> None:
    """Derive manifest logos from the actual original ICO; preserve its aspect ratio."""
    with Image.open(icon) as source:
        if source.format != "ICO" or max(source.size) < 150:
            raise ValueError("Expected the canonical sufficiently large ICO artwork.")
        original = source.convert("RGBA")
    output.mkdir(exist_ok=False)
    for name, base in ASSETS.items():
        for factor, suffix in ((1, ""), (2, ".scale-200")):
            size = base * factor
            scaled = ImageOps.contain(original, (size, size), Image.Resampling.LANCZOS)
            canvas = Image.new("RGBA", (size, size))
            canvas.alpha_composite(scaled, ((size-scaled.width)//2, (size-scaled.height)//2))
            canvas.save(output / (name + suffix + ".png"), format="PNG")


def stage(
    frozen: Path, inventory: Path, inventory_digest: str, identity_file: Path,
    destination: Path, *, confirmed_identity: bool,
) -> None:
    """Copy the exact verified freeze and add only manifest/derived original artwork."""
    if not confirmed_identity:
        raise ValueError("Publisher must confirm the actual distinct Partner Center identity.")
    identity = load_confirmed_identity(identity_file)
    expected = read_reviewed_inventory(inventory, inventory_digest)
    require_no_install_origin(expected)
    if frozen.is_symlink() or frozen.is_junction() or not frozen.is_dir():
        raise ValueError("Unsafe frozen input.")
    frozen = frozen.resolve(strict=True)
    destination = destination.absolute()
    if destination.exists() or destination.is_symlink() or destination.is_junction():
        raise ValueError("Staging directory already exists; choose an absent destination.")
    destination = destination.parent.resolve(strict=True) / destination.name
    if destination.is_relative_to(frozen) or frozen.is_relative_to(destination):
        raise ValueError("Staging directory must be separate from the closed frozen input.")
    verify_tree(frozen, expected)
    shutil.copytree(frozen, destination, symlinks=True)
    verify_tree(destination, expected)
    create_assets(destination / ICON, destination / "Assets")
    # Manifest is the last written file; do not pack a failed/incomplete stage.
    (destination / "AppxManifest.xml").write_bytes(make_manifest(identity))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frozen", required=True, type=Path)
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--inventory-sha256", required=True)
    parser.add_argument("--identity", required=True, type=Path)
    parser.add_argument("--staging", required=True, type=Path)
    parser.add_argument("--confirm-partner-center-identity", action="store_true")
    args = parser.parse_args()
    stage(args.frozen, args.inventory, args.inventory_sha256, args.identity, args.staging,
          confirmed_identity=args.confirm_partner_center_identity)
    print("Private staging complete; MSIX creation, signing, installed acceptance and "
          "redistribution review not performed.")


if __name__ == "__main__":
    main()
