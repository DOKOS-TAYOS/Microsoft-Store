"""Scratch-only candidate-independent TransTools manifest and input gate.

No package construction, copying, artwork generation, signing, or Windows execution.
Run against a nonconcurrent reviewed input tree; see README.
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import unicodedata
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path
from typing import Any

from final_file_ledger import (
    SHA256, canonical_rows, capture_tree, read_ledger, relative_path, unique_json,
)

SCHEMA = "tt-manifest-review-v1"
# Exact reservation snapshot, not evidence that a package version is available in Store.
RESERVATION_BLOB = "8d6fc25c1392d1f1123d01242c2bb3874eaddc0f"
_RESERVATION = {
    "name": "Alejandro-Mata-Ali.TransTools",
    "publisher": "CN=C9F72B23-F122-4038-8C0F-6C4448ADE087",
    "publisher_display_name": "Alejandro-Mata-Ali",
    "store_id": "9NZBTTF6K2WZ",
    "display_name": "TransTools",
    "version": "1.0.0.0",
}
FOUNDATION = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
UAP = "http://schemas.microsoft.com/appx/manifest/uap/windows10"
UAP10 = UAP + "/10"
RESCAP = "http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
BASE = {"StoreLogo": 50, "Square44x44Logo": 44, "Square150x150Logo": 150}
SCALES = (125, 150, 200, 250, 300, 400)
TARGETS = (16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 256)
APPROVED_SHAPES = {f"Assets/{role}.png": n for role, n in BASE.items()}
APPROVED_SHAPES.update({
    f"Assets/{role}.scale-{scale}.png": (n * scale + 50) // 100
    for role, n in BASE.items() for scale in SCALES
})
APPROVED_SHAPES.update({
    f"Assets/Square44x44Logo.targetsize-{n}{theme}.png": n
    for n in TARGETS for theme in ("", "_altform-unplated", "_altform-lightunplated")
})
BASE_PATHS = {f"Assets/{role}.png" for role in BASE}
RECOMMENDED_ADDITIONAL_PATHS = {
    f"Assets/{role}.scale-{scale}.png"
    for role in BASE for scale in (200, 400)
} | {f"Assets/Square44x44Logo.targetsize-{n}{theme}.png"
     for n in TARGETS for theme in ("", "_altform-unplated", "_altform-lightunplated")}
PLACEHOLDER = re.compile(r"\b(?:TODO|TBD|FIXME|PLACEHOLDER|CHANGEME|UNREVIEWED)\b|\{\{|\}\}", re.I)
MAX_ASSET_BYTES = 16 * 1024**2
# Owner-selected first-edition technical floor (r192); actual OS acceptance is separate.
PROPOSED_BASELINE = (10, 0, 26100, 0)
PACKAGE_RESERVED_ROOT = frozenset({
    "assets", "appxmanifest.xml", "appxblockmap.xml", "appxsignature.p7x",
    "[content_types].xml", "appxmetadata",
})


def _mapping(obj: Any, keys: set[str], label: str) -> dict:
    if type(obj) is not dict or set(obj) != keys:
        raise ValueError(f"Invalid {label} schema")
    return obj


def _text(value: Any, label: str, max_units: int = 2048) -> str:
    if (type(value) is not str or not value or value != value.strip()
            or value.casefold().startswith("ms-resource:")
            or PLACEHOLDER.search(value)
            or unicodedata.normalize("NFC", value) != value
            or any(unicodedata.category(c).startswith("C") or
                   ord(c) & 0xFFFF in (0xFFFE, 0xFFFF) for c in value)):
        raise ValueError(f"Invalid {label} text")
    if len(value.encode("utf-16-le")) // 2 > max_units:
        raise ValueError(f"Overlong {label}")
    return value


def _version(value: Any, label: str) -> tuple[int, int, int, int]:
    if type(value) is not str or not re.fullmatch(r"(?:0|[1-9][0-9]{0,4})(?:\.(?:0|[1-9][0-9]{0,4})){3}", value):
        raise ValueError(f"Invalid {label}: canonical four-part version required")
    parts = tuple(map(int, value.split(".")))
    if any(v > 65535 for v in parts) or parts[0] == 0:
        raise ValueError(f"Invalid {label}: version component out of range")
    return parts


def _file_row(obj: Any) -> dict:
    if type(obj) is not dict:
        raise ValueError("Invalid reviewed file row")
    row = {key: obj[key] for key in ("path", "bytes", "sha256")}
    result = canonical_rows([row])[0]
    if result["bytes"] == 0:
        raise ValueError("Reviewed file may not be empty")
    return result


def _validate(contract: Any) -> dict:
    c = _mapping(contract, {
        "schema", "identity", "version_review_ref", "architecture", "entry",
        "process", "os", "capabilities", "capability_review_ref",
        "resource_languages", "metadata_review_ref", "description", "background_color",
        "assets_review_ref", "assets",
    }, "review contract")
    if c["schema"] != SCHEMA or c["identity"] != _RESERVATION:
        raise ValueError("Reservation snapshot differs; review and update pin before use")
    if _version(c["identity"]["version"], "package version")[-1] != 0:
        raise ValueError("Store package fourth version component must be zero")
    for field in ("version_review_ref", "metadata_review_ref", "capability_review_ref", "assets_review_ref"):
        _text(c[field], field)
    if c["architecture"] != "x64":
        raise ValueError("Only the reviewed x64 architecture is supported")
    entry = _mapping(c["entry"], {"path", "bytes", "sha256"}, "entry")
    if _file_row(entry)["path"] != "TransTools.exe":
        raise ValueError("Only the real root TransTools.exe is supported")
    if c["process"] != {"application_id": "App", "runtime_behavior": "win32App", "trust_level": "mediumIL"}:
        raise ValueError("Process model differs")
    os_rule = _mapping(c["os"], {"device_family", "min_version", "max_version_tested", "review_ref"}, "OS")
    _text(os_rule["review_ref"], "OS review reference")
    min_v = _version(os_rule["min_version"], "OS minimum")
    max_v = _version(os_rule["max_version_tested"], "OS tested maximum")
    if os_rule["device_family"] != "Windows.Desktop" or min_v[:2] != (10, 0) or max_v[:2] != (10, 0):
        raise ValueError("Unexpected device family or OS version family")
    if min_v < PROPOSED_BASELINE or max_v < min_v:
        raise ValueError("OS range below proposed baseline or reversed")
    if c["capabilities"] not in (["runFullTrust"], ["runFullTrust", "microphone"]):
        raise ValueError("Capabilities must be reviewed, exact and ordered")
    langs = c["resource_languages"]
    if (type(langs) is not list or not langs or len(langs) > 2
            or any(type(lang) is not str or lang not in ("en-US", "es-ES") for lang in langs)
            or len(set(langs)) != len(langs)):
        raise ValueError("Explicit supported language list required")
    _text(c["description"], "description")
    bg = c["background_color"]
    if type(bg) is not str or not (bg == "transparent" or re.fullmatch(r"#[0-9A-F]{6}", bg)):
        raise ValueError("Background color must be explicit, transparent or #RRGGBB")
    assets = c["assets"]
    if type(assets) is not list or not 3 <= len(assets) <= len(APPROVED_SHAPES):
        raise ValueError("Invalid approved asset count")
    rows = []
    for asset in assets:
        _mapping(asset, {"path", "bytes", "sha256", "width", "height", "source_review_ref"}, "asset")
        row = _file_row(asset)
        rows.append(row)
        allowed = APPROVED_SHAPES.get(row["path"])
        if (allowed is None or type(asset["width"]) is not int or type(asset["height"]) is not int
                or asset["width"] != allowed or asset["height"] != allowed
                or row["bytes"] > MAX_ASSET_BYTES):
            raise ValueError("Unexpected asset path, dimensions or size")
        _text(asset["source_review_ref"], "asset source review reference")
    canonical = canonical_rows(rows)
    if not BASE_PATHS <= {r["path"] for r in canonical}:
        raise ValueError("Missing directly referenced base asset")
    if [r["path"] for r in rows] != [r["path"] for r in canonical]:
        raise ValueError("Asset list must be sorted by path")
    return c


def encode_contract(contract: Any) -> bytes:
    """Canonical representation for independent review, not reviewer authentication."""
    return (json.dumps(_validate(contract), ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def read_contract(raw: bytes, expected_sha256: str) -> dict:
    """Require caller-supplied digest from trusted, separately reviewed record."""
    if (type(raw) is not bytes or len(raw) > 1024**2
            or type(expected_sha256) is not str or not SHA256.fullmatch(expected_sha256)
            or hashlib.sha256(raw).hexdigest() != expected_sha256):
        raise ValueError("Contract digest mismatch")
    c = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_json)
    if encode_contract(c) != raw:
        raise ValueError("Review contract must be canonical")
    return c


def _render(c: dict) -> bytes:
    # Explicit namespace declarations/prefixes avoid mutating or relying on
    # ElementTree's process-global namespace registry. Only trusted static
    # element/attribute names are used; ET escapes all supplied text/values.
    root = ET.Element("Package", {
        "xmlns": FOUNDATION, "xmlns:rescap": RESCAP, "xmlns:uap": UAP,
        "xmlns:uap10": UAP10, "IgnorableNamespaces": "uap uap10 rescap",
    })
    ident = c["identity"]
    sub = ET.SubElement
    sub(root, "Identity", {
        "Name": ident["name"], "Publisher": ident["publisher"],
        "Version": ident["version"], "ProcessorArchitecture": c["architecture"],
    })
    props = sub(root, "Properties")
    for name, value in (("DisplayName", ident["display_name"]),
                        ("PublisherDisplayName", ident["publisher_display_name"]),
                        ("Logo", r"Assets\StoreLogo.png")):
        sub(props, name).text = value
    resources = sub(root, "Resources")
    for lang in c["resource_languages"]:
        sub(resources, "Resource", {"Language": lang})
    deps = sub(root, "Dependencies")
    sub(deps, "TargetDeviceFamily", {
        "Name": c["os"]["device_family"], "MinVersion": c["os"]["min_version"],
        "MaxVersionTested": c["os"]["max_version_tested"],
    })
    caps = sub(root, "Capabilities")
    sub(caps, "rescap:Capability", {"Name": "runFullTrust"})
    if "microphone" in c["capabilities"]:
        sub(caps, "DeviceCapability", {"Name": "microphone"})
    apps = sub(root, "Applications")
    app = sub(apps, "Application", {
        "Id": c["process"]["application_id"], "Executable": c["entry"]["path"],
        "uap10:RuntimeBehavior": c["process"]["runtime_behavior"],
        "uap10:TrustLevel": c["process"]["trust_level"],
    })
    sub(app, "uap:VisualElements", {
        "DisplayName": ident["display_name"], "Description": c["description"],
        "BackgroundColor": c["background_color"],
        "Square150x150Logo": r"Assets\Square150x150Logo.png",
        "Square44x44Logo": r"Assets\Square44x44Logo.png",
    })
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True, short_empty_elements=True) + b"\n"


def render_manifest(reviewed_raw: bytes, reviewed_sha256: str) -> bytes:
    """Return deterministic XML; production SDK schema/validation still mandatory."""
    return _render(read_contract(reviewed_raw, reviewed_sha256))


def _verify_pe_header(path: Path) -> None:
    with path.open("rb") as stream:
        file_size = path.stat().st_size
        dos = stream.read(64)
        if len(dos) != 64 or dos[:2] != b"MZ":
            raise ValueError("Missing DOS header")
        offset = struct.unpack_from("<I", dos, 60)[0]
        if not 64 <= offset <= min(file_size - 136, 1024**2):
            raise ValueError("Invalid PE header offset")
        stream.seek(offset)
        pe = stream.read(24)
        if len(pe) != 24 or pe[:4] != b"PE\0\0":
            raise ValueError("Missing PE signature")
        machine, _, _, _, _, optsize, flags = struct.unpack("<HHIIIHH", pe[4:])
        optional = stream.read(70)
        if (machine != 0x8664 or not flags & 0x2 or flags & 0x2000 or not 112 <= optsize <= file_size - offset - 24
                or len(optional) != 70 or struct.unpack_from("<H", optional)[0] != 0x20B
                or struct.unpack_from("<H", optional, 68)[0] != 2):
            raise ValueError("Expected AMD64 PE32+ windowed executable header")


def _png_dimensions(raw: bytes) -> tuple[int, int]:
    """Bounded PNG chunk/CRC/IHDR check; not a full PNG decoder."""
    if not (8 < len(raw) <= MAX_ASSET_BYTES and raw.startswith(b"\x89PNG\r\n\x1a\n")):
        raise ValueError("Invalid PNG signature/size")
    pos = 8
    dimensions = None
    has_idat = False
    while pos < len(raw):
        if len(raw) - pos < 12:
            raise ValueError("Truncated PNG chunk")
        n, kind = struct.unpack_from(">I4s", raw, pos)
        end = pos + 12 + n
        if end > len(raw):
            raise ValueError("Truncated PNG payload")
        data = raw[pos + 8:end - 4]
        crc = struct.unpack_from(">I", raw, end - 4)[0]
        if zlib.crc32(data, zlib.crc32(kind)) & 0xFFFFFFFF != crc:
            raise ValueError("PNG CRC mismatch")
        if pos == 8 and kind != b"IHDR":
            raise ValueError("PNG must start with IHDR")
        if kind == b"IHDR":
            if pos != 8 or n != 13:
                raise ValueError("Invalid IHDR chunk")
            w, h, depth, color, compression, filtering, interlace = struct.unpack(">IIBBBBB", data)
            if not (w and h and depth == 8 and color in (2, 6)
                    and compression == filtering == 0 and interlace in (0, 1)):
                raise ValueError("Expected 8-bit RGB/RGBA PNG header")
            dimensions = (w, h)
        elif kind == b"IDAT":
            has_idat |= n > 0
        elif kind == b"IEND":
            if n or end != len(raw) or dimensions is None or not has_idat:
                raise ValueError("Invalid PNG terminator")
            return dimensions
        pos = end
    raise ValueError("Missing PNG terminator")


def verify_inputs(reviewed_raw: bytes, reviewed_sha256: str, *,
                  frozen: Path, frozen_ledger_raw: bytes, frozen_ledger_sha256: str,
                  assets_directory: Path) -> dict:
    """Read-only verify candidate closure and approved asset directory, then XML.

    Caller must supply independently approved digests and exclusive input trees.
    This is not a staging copier or final MSIX verifier.
    """
    c = read_contract(reviewed_raw, reviewed_sha256)
    frozen = Path(frozen)
    assets_directory = Path(assets_directory)
    frozen_abs, assets_abs = frozen.absolute(), assets_directory.absolute()
    if frozen_abs.is_relative_to(assets_abs) or assets_abs.is_relative_to(frozen_abs):
        raise ValueError("Frozen and asset input directories must not overlap")
    rows = read_ledger(frozen_ledger_raw, frozen_ledger_sha256)
    if capture_tree(frozen) != rows:
        raise ValueError("Frozen tree differs from reviewed ledger")
    if c["entry"] not in rows:
        raise ValueError("Executable row differs from reviewed contract")
    # Refuse overlap with package-owned root paths. No merge/overwrite.
    if any(child.name.casefold() in PACKAGE_RESERVED_ROOT for child in frozen.iterdir()):
        raise ValueError("Frozen input collides with package-owned root path")
    _verify_pe_header(frozen / "TransTools.exe")
    actual = [{"path": "Assets/" + r["path"], "bytes": r["bytes"], "sha256": r["sha256"]}
              for r in capture_tree(assets_directory)]
    expected = canonical_rows([_file_row(asset) for asset in c["assets"]])
    if actual != expected:
        raise ValueError("Asset directory differs from reviewed contract")
    for asset in c["assets"]:
        file = assets_directory / asset["path"].split("/")[-1]
        data = file.read_bytes()
        if (len(data) != asset["bytes"] or hashlib.sha256(data).hexdigest() != asset["sha256"]
                or _png_dimensions(data) != (asset["width"], asset["height"])):
            raise ValueError("Asset integrity or PNG dimensions differ")
    xml = _render(c)
    return {
        "manifest_xml": xml,
        "manifest_sha256": hashlib.sha256(xml).hexdigest(),
        "approved_asset_paths": [a["path"] for a in c["assets"]],
        "additional_icon_variant_review": sorted(RECOMMENDED_ADDITIONAL_PATHS -
                                                {a["path"] for a in c["assets"]}),
    }
