"""Plan/stage an exact reviewed MEP desktop payload privately; never pack or sign."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import unicodedata
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
HUB = HERE.parent.parent
# Reuse the already-tested, product-independent path/ledger, PNG and PE checks.
# Do not change the active TransTools recipe merely to introduce a second consumer.
sys.path.insert(0, str(HUB / "release" / "TransTools"))
try:
    import final_file_ledger as ledger
    from manifest_contract import APPROVED_SHAPES, BASE_PATHS, _png_dimensions, _verify_pe_header
finally:
    sys.path.pop(0)

EXECUTABLE = "MessageExtractionPipeline.exe"
SCHEMA = "mep-private-stage-v2"
FOUNDATION = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
UAP = "http://schemas.microsoft.com/appx/manifest/uap/windows10"
UAP10 = UAP + "/10"
RESCAP = FOUNDATION + "/restrictedcapabilities"
FRAMEWORK = "Microsoft.VCLibs.140.00.UWPDesktop"
FRAMEWORK_PUBLISHER = "CN=Microsoft Corporation, O=Microsoft Corporation, L=Redmond, S=Washington, C=US"
RESERVED_ROOT = {"assets", "appxmanifest.xml", "appxblockmap.xml", "appxsignature.p7x",
                 "[content_types].xml", "appxmetadata"}
OTHER_STORE_IDS = {"9MWSB69HRS4R", "9NMFN3JQW7N9", "9NZBTTF6K2WZ", "9NT9T20F509K"}
OTHER_NAME_PARTS = {"regressionlab", "differentiallab", "transtools", "tensornetworkeditor",
                    "marketingwebanalytics"}
REQUIRED_PAYLOAD = {EXECUTABLE, "_internal/licenses/upstream/LICENSE",
                    "THIRD_PARTY_NOTICES.txt", "licenses/third_party/SBOM.cdx.json"}


def mapping(value: object, fields: set[str], label: str) -> dict:
    if type(value) is not dict or set(value) != fields:
        raise ValueError(f"Invalid {label} fields")
    return value


def checked_text(value: object, label: str, limit: int = 2048) -> str:
    if (type(value) is not str or not value or value != value.strip()
            or unicodedata.normalize("NFC", value) != value
            or value.casefold().startswith("ms-resource:")
            or re.search(r"\b(?:TODO|TBD|FIXME|PLACEHOLDER|CHANGEME|UNREVIEWED)\b|\{\{|\}\}", value, re.I)
            or any(unicodedata.category(char).startswith("C") or ord(char) & 0xFFFF in (0xFFFE, 0xFFFF)
                   for char in value)
            or len(value.encode("utf-16-le")) // 2 > limit):
        raise ValueError(f"Invalid or unreviewed {label}")
    return value


def version(value: object, label: str) -> tuple[int, ...]:
    if type(value) is not str or not re.fullmatch(r"(?:0|[1-9][0-9]{0,4})(?:\.(?:0|[1-9][0-9]{0,4})){3}", value):
        raise ValueError(f"Invalid {label}; expected four canonical components")
    parts = tuple(map(int, value.split(".")))
    if not parts[0] or any(part > 65535 for part in parts):
        raise ValueError(f"Invalid {label} range")
    return parts


def compact_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def validate_contract(value: object) -> dict:
    c = mapping(value, {"schema", "identity", "identity_review_ref", "os", "resource_languages",
                        "description", "capability_review_ref", "runtime", "payload_ledger_sha256",
                        "asset_ledger_sha256", "notice_review_ref", "asset_review_ref", "distribution"}, "review contract")
    if c["schema"] != SCHEMA:
        raise ValueError("Invalid candidate contract schema")
    distribution = mapping(c["distribution"], {"profile", "entrypoint", "executable_sha256", "review_ref"},
                           "distribution review")
    if distribution["profile"] != "keyless-local" or distribution["entrypoint"] != "store_launcher.py":
        raise ValueError("Expected the reviewed keyless-local Store entrypoint")
    if (type(distribution["executable_sha256"]) is not str
            or not ledger.SHA256.fullmatch(distribution["executable_sha256"])):
        raise ValueError("Expected the exact reviewed candidate executable digest")
    checked_text(distribution["review_ref"], "distribution review")
    ident = mapping(c["identity"], {"name", "publisher", "publisher_display_name", "store_id",
                                    "display_name", "version"}, "Partner Center identity")
    for key in ident:
        checked_text(ident[key], key, 256 if key != "publisher" else 2048)
    if not re.fullmatch(r"[A-Za-z0-9.-]{3,50}", ident["name"]):
        raise ValueError("Invalid package name")
    if not ident["publisher"].startswith("CN=") or len(ident["publisher"]) <= 3:
        raise ValueError("Supply the exact Partner Center publisher DN")
    if not re.fullmatch(r"[A-Z0-9]{12}", ident["store_id"]):
        raise ValueError("Supply the actual Store product ID")
    if (ident["store_id"] in OTHER_STORE_IDS
            or any(compact_name(ident["name"]).endswith(name) for name in OTHER_NAME_PARTS)
            or compact_name(ident["display_name"]) in OTHER_NAME_PARTS):
        raise ValueError("Cannot reuse another app's identity")
    if version(ident["version"], "package version")[-1] != 0:
        raise ValueError("Store version revision must be zero")
    for key in ("identity_review_ref", "capability_review_ref", "notice_review_ref", "asset_review_ref"):
        checked_text(c[key], key)
    checked_text(c["description"], "description", 2048)
    for key in ("payload_ledger_sha256", "asset_ledger_sha256"):
        if type(c[key]) is not str or not ledger.SHA256.fullmatch(c[key]):
            raise ValueError(f"Invalid {key}")
    os_rule = mapping(c["os"], {"min_version", "max_version_tested", "review_ref"}, "OS")
    checked_text(os_rule["review_ref"], "OS review")
    minimum = version(os_rule["min_version"], "minimum OS")
    maximum = version(os_rule["max_version_tested"], "maximum tested OS")
    if minimum[:2] != (10, 0) or maximum[:2] != (10, 0) or minimum < (10, 0, 19041, 0) or maximum < minimum:
        raise ValueError("Invalid Win32App OS range; require explicit tested baseline")
    langs = c["resource_languages"]
    if (type(langs) is not list or not 1 <= len(langs) <= 2
            or any(type(lang) is not str or lang not in ("es-ES", "en-US") for lang in langs)
            or len(set(langs)) != len(langs)):
        raise ValueError("Explicit supported package resource languages required")
    runtime = mapping(c["runtime"], {"route", "review_ref", "framework"}, "runtime")
    checked_text(runtime["review_ref"], "runtime review")
    if runtime["route"] == "app-local-reviewed":
        if runtime["framework"] is not None:
            raise ValueError("App-local route must not add an unreviewed framework dependency")
    elif runtime["route"] == "vclibs-reviewed":
        f = mapping(runtime["framework"], {"name", "publisher", "min_version"}, "framework")
        if f["name"] != FRAMEWORK or f["publisher"] != FRAMEWORK_PUBLISHER:
            raise ValueError("Only the reviewed official VCLibs desktop framework is supported")
        if version(f["min_version"], "framework minimum") < (14, 0, 24217, 0):
            raise ValueError("Framework minimum below documented desktop framework baseline")
    else:
        raise ValueError("Select and review the actual native runtime route first")
    return c


def render_manifest(c: dict) -> bytes:
    c = validate_contract(c)
    # Static prefixes avoid ElementTree's global namespace registration.
    root = ET.Element("Package", {"xmlns": FOUNDATION, "xmlns:uap": UAP, "xmlns:uap10": UAP10,
                                  "xmlns:rescap": RESCAP, "IgnorableNamespaces": "uap uap10 rescap"})
    add = ET.SubElement
    i = c["identity"]
    add(root, "Identity", {"Name": i["name"], "Publisher": i["publisher"],
                           "Version": i["version"], "ProcessorArchitecture": "x64"})
    props = add(root, "Properties")
    for key, value in (("DisplayName", i["display_name"]), ("PublisherDisplayName", i["publisher_display_name"]),
                       ("Logo", r"Assets\StoreLogo.png")):
        add(props, key).text = value
    resources = add(root, "Resources")
    for lang in c["resource_languages"]:
        add(resources, "Resource", {"Language": lang})
    deps = add(root, "Dependencies")
    add(deps, "TargetDeviceFamily", {"Name": "Windows.Desktop", "MinVersion": c["os"]["min_version"],
                                     "MaxVersionTested": c["os"]["max_version_tested"]})
    f = c["runtime"]["framework"]
    if f is not None:
        add(deps, "PackageDependency", {"Name": f["name"], "Publisher": f["publisher"],
                                        "MinVersion": f["min_version"]})
    caps = add(root, "Capabilities")
    add(caps, "rescap:Capability", {"Name": "runFullTrust"})
    apps = add(root, "Applications")
    app = add(apps, "Application", {"Id": "App", "Executable": EXECUTABLE,
                                     "uap10:RuntimeBehavior": "win32App", "uap10:TrustLevel": "mediumIL"})
    add(app, "uap:VisualElements", {"DisplayName": i["display_name"], "Description": c["description"],
                                     "BackgroundColor": "transparent", "Square44x44Logo": r"Assets\Square44x44Logo.png",
                                     "Square150x150Logo": r"Assets\Square150x150Logo.png"})
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def check_payload(rows: list[dict], payload: Path) -> None:
    names = {row["path"] for row in rows if row["bytes"] > 0}
    if not REQUIRED_PAYLOAD <= names:
        raise ValueError("Missing executable, upstream license, reviewed notices index or SBOM")
    for row in rows:
        parts = row["path"].casefold().split("/")
        leaf = parts[-1]
        if (parts[0] in RESERVED_ROOT | {"demo", "connected"}
                or leaf in {"desktop-state.bin", "outlook-state.bin", "desktop.lock", "desktop.log",
                            "direct_url.json", ".env"}
                or leaf.startswith(".env.")
                or leaf.endswith((".gguf", ".onnx", ".safetensors", ".sqlite", ".sqlite3", ".db",
                                  ".db-wal", ".db-shm"))):
            raise ValueError(f"Unexpected package-owned path, private origin/state or model: {row['path']}")
    _verify_pe_header(payload / EXECUTABLE)


def check_assets(rows: list[dict], assets: Path) -> list[dict]:
    result = []
    for row in rows:
        name = "Assets/" + row["path"]
        size = APPROVED_SHAPES.get(name)
        if size is None or not 0 < row["bytes"] <= 16 * 1024**2:
            raise ValueError(f"Unexpected asset: {name}")
        raw = (assets / row["path"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != row["sha256"] or _png_dimensions(raw) != (size, size):
            raise ValueError(f"Asset digest/dimensions differ: {name}")
        result.append(dict(row, path=name))
    if not BASE_PATHS <= {row["path"] for row in result}:
        raise ValueError("Three manifest-referenced logos are required")
    return result


def separate(*paths: Path) -> None:
    resolved = [path.resolve() for path in paths]
    for idx, left in enumerate(resolved):
        for right in resolved[idx+1:]:
            if left == right or left in right.parents or right in left.parents:
                raise ValueError("Private input/output trees must be disjoint")


def reviewed_plan(contract_file: Path, contract_sha256: str, payload: Path, payload_ledger: Path,
                  assets: Path, asset_ledger: Path) -> tuple[dict, bytes, list[dict]]:
    separate(payload, assets)
    c = validate_contract(ledger.read_pinned_json(contract_file.read_bytes(), contract_sha256, label="Reviewed contract"))
    frozen_rows = ledger.read_ledger(payload_ledger.read_bytes(), c["payload_ledger_sha256"])
    asset_rows = ledger.read_ledger(asset_ledger.read_bytes(), c["asset_ledger_sha256"])
    if ledger.capture_tree(payload) != frozen_rows or ledger.capture_tree(assets) != asset_rows:
        raise ValueError("Actual payload/assets differ from closed reviewed ledgers")
    check_payload(frozen_rows, payload)
    executable = next(row for row in frozen_rows if row["path"] == EXECUTABLE)
    if executable["sha256"] != c["distribution"]["executable_sha256"]:
        raise ValueError("Payload executable differs from the distribution review")
    additions = check_assets(asset_rows, assets)
    xml = render_manifest(c)
    rows = ledger.canonical_rows(frozen_rows + additions + [{"path": "AppxManifest.xml", "bytes": len(xml),
                                                              "sha256": hashlib.sha256(xml).hexdigest()}])
    plan = {"scope": "private stage only; no rights, pack, signing, install or release approval",
            "contract_sha256": contract_sha256, "identity": c["identity"],
            "distribution": c["distribution"],
            "manifest_sha256": hashlib.sha256(xml).hexdigest(),
            "stage_ledger_sha256": ledger.ledger_digest(ledger.encode_ledger(rows)),
            "stage_files": len(rows), "stage_bytes": sum(row["bytes"] for row in rows)}
    return plan, xml, rows


def stage(contract_file: Path, contract_sha256: str, payload: Path, payload_ledger: Path,
          assets: Path, asset_ledger: Path, output: Path, *, confirmed: bool) -> dict:
    if not confirmed:
        raise ValueError("Explicit owner-confirmed identity and private staging authorization required")
    separate(payload, assets, output, HUB)
    if output.exists() or output.is_symlink():
        raise ValueError("Staging output must be absent")
    for parent in reversed(output.absolute().parents):
        ledger.safe_stat(parent, directory=True)
    plan, xml, rows = reviewed_plan(contract_file, contract_sha256, payload, payload_ledger, assets, asset_ledger)
    shutil.copytree(payload, output, symlinks=True)
    shutil.copytree(assets, output / "Assets", symlinks=True)
    expected_without_manifest = [row for row in rows if row["path"] != "AppxManifest.xml"]
    if ledger.capture_tree(output) != expected_without_manifest:
        raise ValueError("Copied payload differs; keep failed stage private and do not pack")
    # Manifest last: no complete package input on partial copy or failed preflight.
    (output / "AppxManifest.xml").write_bytes(xml)
    if ledger.capture_tree(output) != rows:
        raise ValueError("Staged tree differs; do not pack")
    return plan


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    inventory = commands.add_parser("inventory", help="Record a closed private ledger for review")
    inventory.add_argument("--directory", type=Path, required=True)
    inventory.add_argument("--output", type=Path, required=True)
    for action in ("plan", "stage"):
        sub = commands.add_parser(action)
        for name in ("contract", "payload", "payload-ledger", "assets", "asset-ledger"):
            sub.add_argument("--" + name, type=Path, required=True)
        sub.add_argument("--contract-sha256", required=True)
        if action == "stage":
            sub.add_argument("--output", type=Path, required=True)
            sub.add_argument("--confirm-private-stage-and-identity", action="store_true")
    args = parser.parse_args()
    if args.action == "inventory":
        separate(args.directory, args.output, HUB)
        raw = ledger.encode_ledger(ledger.capture_tree(args.directory))
        with args.output.open("xb") as stream:
            stream.write(raw)
        print(ledger.ledger_digest(raw))
        return
    inputs = (args.contract, args.contract_sha256, args.payload, args.payload_ledger, args.assets, args.asset_ledger)
    if args.action == "plan":
        result, _, _ = reviewed_plan(*inputs)
    else:
        result = stage(*inputs, args.output, confirmed=args.confirm_private_stage_and_identity)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
