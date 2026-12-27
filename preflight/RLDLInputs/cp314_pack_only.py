"""Private RL/DL staging and one-pack gate; never invokes PyInstaller.

The stage is not approval. Native provider/rights, exclusion and actual file
review must be completed separately before setting the explicit pack gate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import stat
import struct
import subprocess
import sys
import sysconfig
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

from verify_release_notices import review_notices

APP = {"rl": ("RegressionLab", (1, 1, 5, 0)), "dl": ("DifferentialLab", (1, 0, 2, 0))}
PUBLISHER = "CN=C9F72B23-F122-4038-8C0F-6C4448ADE087"
F = "{http://schemas.microsoft.com/appx/manifest/foundation/windows10}"
UAP = "{http://schemas.microsoft.com/appx/manifest/uap/windows10}"
UAP10 = "{http://schemas.microsoft.com/appx/manifest/uap/windows10/10}"
RESCAP = F[:-1] + "/restrictedcapabilities}"
NOTICE_SHA = "7317b3a9eb806cc83a0cc6b1c7c2fbe6018eed556daa9996e6e3a727a2a5bfbe"
REFERENCE = Path(__file__).with_name("openblas-source-reference")
CRT_REFERENCE = Path(__file__).with_name("windows-redist-reference.json")
# The dated Rtools40 UCRT recipes install these four MinGW/winpthreads
# texts. Keep the existing composite OpenBLAS/GCC notice unchanged.
COMPILER_NOTICES = {
    "mingw-w64/COPYING": "99a69660981156c21336fdb5661f89341b013c94e4bf9e1c7467b4745718397f",
    "mingw-w64/mingw-w64-libraries/winpthreads/COPYING": "63263614cdd29f2f93cba85e992f041b31f9fc7b4033692f31269489a8a1b177",
    "mingw-w64/mingw-w64-libraries/winpthreads/src/rwlock.c.LICENSE.txt": "88efe6215c31d388c1a18eb849f34746206d675281d96fbe8441b2d9537d48a2",
    "mingw-w64/COPYING.MinGW-w64/COPYING.MinGW-w64.txt": "f38e6194bd3bfa1b654f118e5acefe0aead437bbe669eee43957ccc65a7127f1",
    "mingw-w64/COPYING.MinGW-w64-runtime/COPYING.MinGW-w64-runtime.txt": "e9b2dc02451ea29092a1f25fa0f3c07207ed421f1807dffb0c4e6dce69dee7bd",
}
COMPILER_DESTINATION = "licenses/native/OpenBLAS/toolchain"
CRT_NAME = re.compile(
    r"(?:msvcp140|vcruntime140|concrt140|vcomp140|vccorlib140)"
    r"[a-z0-9_-]*\.dll",
    re.IGNORECASE,
)
METADATA = {"AppxBlockMap.xml", "[Content_Types].xml"}
VCLIBS = "Microsoft.VCLibs.140.00.UWPDesktop"
MS_PUBLISHER = (
    "CN=Microsoft Corporation, O=Microsoft Corporation, L=Redmond, S=Washington, C=US"
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def json_bytes(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, indent=2).encode("utf-8") + b"\n"


def require_hash(value: str, expected: str, label: str) -> None:
    if not re.fullmatch(r"[a-f0-9]{64}", expected) or value != expected:
        raise ValueError(f"{label}: missing/changed reviewed SHA-256")


def safe_path(name: str) -> bool:
    parts = name.split("/")
    return bool(name) and all(
        part not in ("", ".", "..")
        and not part.endswith((" ", "."))
        and not re.search(r'[<>:"\\|?*\x00-\x1f]', part)
        and not re.fullmatch(
            r"(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])",
            part.split(".")[0],
            re.IGNORECASE,
        )
        for part in parts
    )


def plain(path: Path, *, directory: bool = False) -> None:
    info = path.lstat()
    if getattr(info, "st_file_attributes", 0) & 0x400 or not (
        stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)
    ):
        raise ValueError(f"Linked or non-regular path: {path.name}")


def ledger(root: Path) -> dict:
    plain(root, directory=True)
    found = {}
    seen = set()

    def walk_error(exc: OSError) -> None:
        raise exc

    for current, dirs, files in os.walk(root, followlinks=False, onerror=walk_error):
        for name in sorted(dirs + files):
            path = Path(current) / name
            relative = path.relative_to(root).as_posix()
            if not safe_path(relative) or relative.casefold() in seen:
                raise ValueError(f"Unsafe/colliding path: {relative}")
            seen.add(relative.casefold())
            plain(path, directory=name in dirs)
            if name in files:
                found[relative] = {
                    "bytes": path.stat().st_size,
                    "sha256": file_sha(path),
                }
    if not found:
        raise ValueError("Empty payload")
    return found


def fingerprint(files: dict) -> str:
    return sha(json_bytes(files))


def separate(*paths: Path) -> None:
    resolved = [p.resolve() for p in paths]
    if any(
        p.is_relative_to(q) or q.is_relative_to(p)
        for i, p in enumerate(resolved)
        for q in resolved[i + 1 :]
    ):
        raise ValueError("Raw, staging and output must be separate locations")


def source_reference(entry: dict, key: str, repository: str) -> dict[str, str]:
    """Use only the exact, already verified upstream archive identity."""
    record = entry[key]
    commit, tree = record["commit"], record["git_tree"]
    digest = record["archive_sha256"]
    url = entry[f"{key}_archive_url"]
    if (
        not all(re.fullmatch(r"[a-f0-9]{40}", value) for value in (commit, tree))
        or not re.fullmatch(r"[a-f0-9]{64}", digest)
        or url != f"https://codeload.github.com/{repository}/tar.gz/{commit}"
    ):
        raise ValueError(f"Invalid OpenBLAS {key} source reference")
    return {"commit": commit, "git_tree": tree, "archive_sha256": digest, "url": url}


def openblas_notice_rows(files: dict) -> dict:
    data = json.loads((REFERENCE / "source-and-notice-evidence.json").read_bytes())
    rows = {}
    for abi, entry in data.items():
        name = Path(entry["consumer_wheel"]["dll_member"]).name
        matches = [p for p in files if Path(p).name.casefold() == name.casefold()]
        if len(matches) != 1:
            raise ValueError(f"Missing/duplicate reviewed {abi} DLL")
        dll = entry["reference_wheel"]
        if files[matches[0]] != {
            "bytes": dll["dll_bytes"],
            "sha256": dll["dll_sha256"],
        }:
            raise ValueError(f"Unexpected {abi} DLL bytes")
        source = source_reference(entry, "source", "OpenMathLib/OpenBLAS")
        wrapper = source_reference(entry, "wrapper", "MacPython/openblas-libs")
        if entry["wrapper"]["gitlinks"] != [
            {
                "path": "OpenBLAS",
                "mode": "160000",
                "type": "commit",
                "sha": source["commit"],
            }
        ]:
            raise ValueError("OpenBLAS wrapper/source gitlink differs")
        rows[abi] = {
            "dll": matches[0],
            "dll_sha256": dll["dll_sha256"],
            "notice": f"licenses/native/OpenBLAS/{abi}/LICENSE.txt",
            "notice_sha256": NOTICE_SHA,
            "reference_wheel": dll["filename"],
            "reference_wheel_sha256": dll["sha256"],
            "source": source,
            "wrapper": wrapper,
        }
    if set(rows) != {"ilp64", "lp64"}:
        raise ValueError("Unexpected OpenBLAS reference roster")
    actual = {
        p
        for p in files
        if "openblas" in Path(p).name.casefold() and p.lower().endswith(".dll")
    }
    if actual != {row["dll"] for row in rows.values()}:
        raise ValueError("Additional/unreviewed OpenBLAS DLLs")
    return rows


def source_references_bytes(rows: dict) -> bytes:
    """Human-readable companion to the exact wheel and source attribution map."""
    lines = [
        "# OpenBLAS source references",
        "",
        "The NumPy and SciPy numerical libraries contain OpenBLAS/LAPACK DLLs.",
        "See the accompanying license texts and ATTRIBUTION.json for their exact",
        "binary and source identities. The following upstream archives identify",
        "the reviewed source and build-wrapper revisions; their hashes are SHA-256.",
        "These links alone are not a representation of complete corresponding",
        "source or of any stripped, statically linked toolchain object.",
    ]
    for abi, row in sorted(rows.items()):
        lines.extend(
            [
                "",
                f"## {abi.upper()}",
                "",
                f"Reference wheel: `{row['reference_wheel']}`.",
            ]
        )
        for key, label in (
            ("source", "OpenBLAS/LAPACK source"),
            ("wrapper", "Build wrapper"),
        ):
            record = row[key]
            lines.extend(
                [
                    "",
                    f"- [{label}]({record['url']})",
                    f"  - Commit: `{record['commit']}`",
                    f"  - Archive SHA-256: `{record['archive_sha256']}`",
                ]
            )
    lines.extend(
        [
            "",
            "The build wrapper archives reference the separate OpenBLAS source",
            "archives. For toolchain attribution see the accompanying toolchain",
            "notices.",
            "",
            "## Corroborating compiler runtime sources",
            "",
            "Both reviewed wrappers pin the 2022-02-06 Rtools release; the",
            "two DLLs contain GCC 10.3.0 Fortran and MinGW winpthreads source",
            "path indicators. These are upstream references, not an attested",
            "complete record of linked objects or an offer of corresponding source.",
            "",
            "- [GCC 10.3.0 source and signature](https://ftp.gnu.org/gnu/gcc/gcc-10.3.0/)",
            "  - gcc-10.3.0.tar.xz SHA-256: `64f404c1a650f27fc33da242e1f2df54952e3963a49e06e73f6940f3223ac344`",
            "- [GCC source-license reference](https://github.com/gcc-mirror/gcc/tree/f00b5710a30f22efc3171c393e56aeb335c3cd39)",
            "- [MinGW-w64/winpthreads source reference](https://github.com/mingw-w64/mingw-w64/tree/acc9b9d9eb63a13d8122cbac4882eb5f4ee2f679)",
            "- [Rtools historical compiler recipes and patches](https://github.com/r-windows/rtools-ucrt/tree/c5344cc8c7e310ee4eee513b2381af2e75d65cb9)",
            "",
            "The exact applicable third-party license terms govern use and",
            "redistribution; these references do not alter any license rights.",
            "",
        ]
    )
    return "\n".join(lines).encode("utf-8")


def compiler_notice_bytes() -> dict[str, bytes]:
    """Return exact supplemental texts from the corroborating Rtools source pin."""
    notices = {}
    for path, digest in COMPILER_NOTICES.items():
        source = REFERENCE / "compiler-notices" / path
        plain(source)
        data = source.read_bytes()
        require_hash(sha(data), digest, f"Compiler notice {path}")
        notices[f"{COMPILER_DESTINATION}/{path}"] = data
    return notices


def review_final_crt(files: dict, route: str) -> dict[str, str]:
    """Reject substituted, duplicated or residual alias CRT files at pack time.

    This checks selected provider identity only, not PE loader closure,
    Authenticode, ABI, entitlement, or installed behavior.
    """
    actual = {
        path: row["sha256"]
        for path, row in files.items()
        if CRT_NAME.fullmatch(Path(path).name)
    }
    if route == "vclibs":
        if actual:
            raise ValueError("Unexpected app-local CRT in VCLibs stage")
        return {}
    if route != "app-local":
        raise ValueError("Unknown provider route")
    expected = json.loads(CRT_REFERENCE.read_bytes())["provider"]["files"]
    result = {}
    for path, digest in actual.items():
        name = Path(path).name.casefold()
        if path != f"_internal/{name}" or name not in expected:
            raise ValueError(f"Unreviewed CRT path or alias: {path}")
        require_hash(digest, expected[name], f"Official CRT {name}")
        result[name] = digest
    if not {"msvcp140.dll", "vcruntime140.dll"} <= result.keys():
        raise ValueError("Missing selected official app-local CRT")
    return result


def stage_copy(raw: Path, stage: Path, expected_raw: str) -> dict:
    """Copy the raw freeze and exact wheel notices; no native binary edits."""
    separate(raw, stage)
    before = ledger(raw)
    require_hash(fingerprint(before), expected_raw, "raw")
    if any(
        p.casefold()
        in {m.casefold() for m in METADATA | {"AppxManifest.xml", "AppxSignature.p7x"}}
        for p in before
    ):
        raise ValueError("Expected raw onedir, not a package")
    rows = openblas_notice_rows(before)
    data = (REFERENCE / "openblas-win-amd64-LICENSE.txt").read_bytes()
    require_hash(sha(data), NOTICE_SHA, "OpenBLAS notice")
    compiler_notices = compiler_notice_bytes()
    shutil.copytree(raw, stage)
    if ledger(stage) != before or ledger(raw) != before:
        raise ValueError("Raw freeze changed or copy differs")
    for row in rows.values():
        dest = stage / row["notice"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as file:
            file.write(data)
    for path, content in compiler_notices.items():
        dest = stage / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as file:
            file.write(content)
    # These are attribution references, not a source offer or rights approval.
    for name, content in (
        ("ATTRIBUTION.json", json_bytes(rows)),
        ("SOURCE_REFERENCES.md", source_references_bytes(rows)),
    ):
        with (stage / "licenses/native/OpenBLAS" / name).open("xb") as file:
            file.write(content)
    return {
        "raw_sha256": expected_raw,
        "initial_stage_sha256": fingerprint(ledger(stage)),
    }


def version_tuple(value: str) -> tuple:
    if not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", value):
        raise ValueError("Require a four-part version")
    parts = tuple(map(int, value.split(".")))
    if any(n > 65535 for n in parts):
        raise ValueError("Version outside MSIX range")
    return parts


def validate_manifest(raw: bytes, app: str, version: str, route: str) -> None:
    name, previous = APP[app]
    v = version_tuple(version)
    if v <= previous or v[-1] != 0:
        raise ValueError(
            "Select a monotonically newer Store version with fourth part zero"
        )
    root = ET.fromstring(raw)
    if root.tag != F + "Package":
        raise ValueError("Unexpected manifest root")
    identities = root.findall(F + "Identity")
    if len(identities) != 1 or identities[0].attrib != {
        "Name": f"Alejandro-Mata-Ali.{name}",
        "Publisher": PUBLISHER,
        "Version": version,
        "ProcessorArchitecture": "x64",
    }:
        raise ValueError("Store identity/version/architecture mismatch")
    apps = root.findall(f"{F}Applications/{F}Application")
    # RL retains the original one-app contract. Require DL's worker for any
    # new 1.1.0.0-or-newer build; the superseded retained 1.1.0.0 package can
    # only be reviewed with its original pinned verifier.
    required_ids = (
        ["App", "CalculationWorker"] if app == "dl" and v >= (1, 1, 0, 0) else ["App"]
    )
    if [node.get("Id") for node in apps] != required_ids:
        raise ValueError("Unexpected activation model")
    for node, app_id in zip(apps, required_ids):
        if node.attrib != {
            "Id": app_id,
            "Executable": f"{name}.exe",
            UAP10 + "RuntimeBehavior": "win32App",
            UAP10 + "TrustLevel": "mediumIL",
        }:
            raise ValueError("Unexpected activation model")
        if app_id == "CalculationWorker":
            visual = node.find(UAP + "VisualElements")
            if visual is None or visual.get("AppListEntry") != "none" or len(node) != 1:
                raise ValueError("Unexpected calculation worker activation model")
    targets = root.findall(f"{F}Dependencies/{F}TargetDeviceFamily")
    if (
        len(targets) != 1
        or targets[0].get("Name") != "Windows.Desktop"
        or version_tuple(targets[0].get("MinVersion", "")) < (10, 0, 19041, 0)
    ):
        raise ValueError("Unexpected target OS")
    caps = root.findall(f"{F}Capabilities/*")
    if [(c.tag, c.get("Name")) for c in caps] != [
        (RESCAP + "Capability", "runFullTrust")
    ]:
        raise ValueError("Unexpected capability changes")
    deps = root.findall(f"{F}Dependencies/{F}PackageDependency")
    children = root.findall(f"{F}Dependencies/*")
    if len(children) != len(targets) + len(deps):
        raise ValueError("Unexpected dependency type")
    if route == "app-local":
        if deps:
            raise ValueError("Unexpected framework dependency on app-local route")
    elif route == "vclibs":
        if (
            len(deps) != 1
            or deps[0].get("Name") != VCLIBS
            or deps[0].get("Publisher") != MS_PUBLISHER
            or version_tuple(deps[0].get("MinVersion", "")) < (14, 0, 0, 0)
        ):
            raise ValueError(
                "Require explicitly reviewed Desktop VCLibs manifest dependency"
            )
    else:
        raise ValueError("Unknown provider route")


def review(
    raw: Path, stage: Path, app: str, version: str, route: str, expected_raw: str
) -> dict:
    separate(raw, stage)
    original, final = ledger(raw), ledger(stage)
    require_hash(fingerprint(original), expected_raw, "raw")
    name = APP[app][0]
    required = {
        f"{name}.exe",
        "AppxManifest.xml",
        "Assets/StoreLogo.png",
        "Assets/Square150x150Logo.png",
        "Assets/Square44x44Logo.png",
    }
    if not required <= final.keys() or any(
        p.casefold() in {m.casefold() for m in METADATA | {"AppxSignature.p7x"}}
        for p in final
    ):
        raise ValueError("Stage prerequisites missing or generated metadata present")
    validate_manifest((stage / "AppxManifest.xml").read_bytes(), app, version, route)
    notice_review = review_notices(original, final, stage, app, version)
    rows = openblas_notice_rows(final)
    for row in rows.values():
        if final.get(row["notice"], {}).get("sha256") != NOTICE_SHA:
            raise ValueError("Missing or altered OpenBLAS license")
    if final.get("licenses/native/OpenBLAS/ATTRIBUTION.json", {}).get("sha256") != sha(
        json_bytes(rows)
    ):
        raise ValueError("Missing or altered OpenBLAS attribution")
    source_text = source_references_bytes(rows)
    if final.get("licenses/native/OpenBLAS/SOURCE_REFERENCES.md") != {
        "bytes": len(source_text),
        "sha256": sha(source_text),
    }:
        raise ValueError("Missing or altered OpenBLAS source references")
    compiler_notices = compiler_notice_bytes()
    for path, content in compiler_notices.items():
        if final.get(path) != {"bytes": len(content), "sha256": sha(content)}:
            raise ValueError(f"Missing or altered compiler notice: {path}")
    crt = review_final_crt(final, route)
    delta = {}
    if route == "app-local":
        from verify_stage_delta import review_delta

        delta = review_delta(original, final, app)
    if ledger(raw) != original or ledger(stage) != final:
        raise ValueError("Raw or stage changed during review")
    return {
        "scope": "exact private onedir and stage comparison; not clearance or authorization",
        "app": app,
        "version": version,
        "provider_route": route,
        "notice_review": notice_review,
        "openblas_compiler_notice_files": sorted(compiler_notices),
        "official_app_local_crt": crt,
        "app_local_stage_delta": delta,
        "raw_sha256": expected_raw,
        "stage_sha256": fingerprint(final),
        "raw": original,
        "stage": final,
        "change": {
            p: {"raw": original.get(p), "stage": final.get(p)}
            for p in sorted(original.keys() | final.keys())
            if original.get(p) != final.get(p)
        },
    }


def archive_payload_name(name: str) -> str:
    """Translate only the SDK's observed encoding of literal '+' in a path.

    Unknown escapes (including encoded separators, dots, percent signs and
    double encodings) need separate review. Never use form/URL plus decoding,
    recursive decoding or case-insensitive lookup against the stage ledger.
    """
    decoded = re.sub(r"%2[bB]", "+", name)
    if "%" in decoded or not safe_path(name) or not safe_path(decoded):
        raise ValueError(f"Unexpected/unsafe archive path encoding: {name}")
    return decoded


def verify_archive(path: Path, expected: dict) -> None:
    """Check all staged file bytes and allow only SDK-created unsigned metadata."""
    with ZipFile(path) as archive:
        seen = set()
        actual = set()
        for item in archive.infolist():
            stored = item.filename
            if item.is_dir() or item.orig_filename != stored:
                raise ValueError(f"Unexpected archive entry: {stored}")
            name = archive_payload_name(stored)
            if name.casefold() in seen:
                raise ValueError(f"Unexpected/duplicate archive entry: {stored}")
            seen.add(name.casefold())
            actual.add(name)
            if name in METADATA:
                if not item.file_size:
                    raise ValueError(f"Empty SDK metadata: {name}")
                # Read SDK metadata to verify CRC too.
                archive.read(item)
                continue
            if name not in expected or item.file_size != expected[name]["bytes"]:
                raise ValueError(f"Unreviewed MSIX entry: {name}")
            with archive.open(item) as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            require_hash(digest, expected[name]["sha256"], name)
        if actual != set(expected) | METADATA:
            raise ValueError("Missing staged bytes or SDK metadata")


def require_pack_host() -> None:
    if os.environ.get("STORE_CP314_PACK_AUTHORIZED") != "1":
        raise ValueError("Separate explicit private packaging authorization required")
    if (
        sys.platform != "win32"
        or platform.python_implementation() != "CPython"
        or sys.version_info[:3] != (3, 14, 11)
        or sys.version_info.releaselevel != "final"
        or struct.calcsize("P") != 8
        or platform.machine().lower() not in ("amd64", "x86_64")
        or sysconfig.get_config_var("Py_GIL_DISABLED")
    ):
        raise ValueError("Use the reviewed conventional Windows x64 CP314.11 runtime")


def require_exclusions(stage: Path, app: str, expected_entry: str, files: dict) -> dict:
    """Bind the final passive scan to the same reviewed file ledger."""
    from verify_frozen_exclusions import verify

    result = verify(stage, app, expected_entry)
    if result["assessment"] != "NOT_FOUND":
        raise ValueError("Final exclusion scan requires review; do not pack")
    if ledger(stage) != files:
        raise ValueError("Stage changed during exclusion scan")
    return result


def pack(
    raw: Path,
    stage: Path,
    output: Path,
    app: str,
    version: str,
    route: str,
    expected_raw: str,
    expected_stage: str,
    makeappx: Path,
    expected_sdk: str,
) -> dict:
    require_pack_host()
    separate(raw, stage, output, makeappx)
    report = review(raw, stage, app, version, route, expected_raw)
    require_hash(report["stage_sha256"], expected_stage, "final stage")
    plain(makeappx)
    if makeappx.name.casefold() != "makeappx.exe":
        raise ValueError("Require the reviewed SDK MakeAppx.exe")
    require_hash(file_sha(makeappx), expected_sdk, "MakeAppx")
    report["final_exclusion_report"] = require_exclusions(
        stage, app, report["stage"][f"{APP[app][0]}.exe"]["sha256"], report["stage"]
    )
    output.mkdir()
    target = output / f"{APP[app][0]}_{version}_x64.msix"
    # Exactly one call. On error preserve private output for investigation, no retry.
    subprocess.run(
        [
            str(makeappx.resolve()),
            "pack",
            "/d",
            str(stage.resolve()),
            "/p",
            str(target.resolve()),
        ],
        check=True,
    )
    plain(target)
    verify_archive(target, report["stage"])
    if ledger(raw) != report["raw"] or ledger(stage) != report["stage"]:
        raise ValueError("Raw/stage changed during packaging")
    report.update(
        {
            "package": target.name,
            "package_sha256": file_sha(target),
            "makeappx_sha256": expected_sdk,
        }
    )
    (output / "PRIVATE_PACK_REVIEW.json").write_bytes(json_bytes(report))
    return report


def review_package(
    raw: Path,
    stage: Path,
    package: Path,
    output: Path,
    app: str,
    version: str,
    route: str,
    expected_raw: str,
    expected_stage: str,
    expected_package: str,
) -> dict:
    """Recover evidence for existing unsigned bytes, without invoking MakeAppx."""
    separate(raw, stage, package, output)
    plain(package)
    if package.suffix.lower() != ".msix" or output.exists():
        raise ValueError("Require an existing MSIX and a new private report path")
    require_hash(file_sha(package), expected_package, "existing MSIX")
    report = review(raw, stage, app, version, route, expected_raw)
    require_hash(report["stage_sha256"], expected_stage, "final stage")
    report["final_exclusion_report"] = require_exclusions(
        stage, app, report["stage"][f"{APP[app][0]}.exe"]["sha256"], report["stage"]
    )
    verify_archive(package, report["stage"])
    if ledger(raw) != report["raw"] or ledger(stage) != report["stage"]:
        raise ValueError("Raw/stage changed during package review")
    require_hash(file_sha(package), expected_package, "existing MSIX after review")
    report.update(
        {
            "operation": "review-existing-unsigned-package",
            "package": package.name,
            "package_bytes": package.stat().st_size,
            "package_sha256": expected_package,
            "makeappx_invoked": False,
        }
    )
    with output.open("xb") as stream:
        stream.write(json_bytes(report))
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inventory = sub.add_parser("inventory")
    inventory.add_argument("--root", type=Path, required=True)
    for command in ("copy-stage", "review-stage", "review-package", "pack"):
        p = sub.add_parser(command)
        p.add_argument("--raw", type=Path, required=True)
        p.add_argument("--stage", type=Path, required=True)
        p.add_argument("--raw-sha256", required=True)
        if command != "copy-stage":
            p.add_argument("--app", choices=APP, required=True)
            p.add_argument("--version", required=True)
            p.add_argument("--route", choices=("app-local", "vclibs"), required=True)
        if command in ("pack", "review-package"):
            p.add_argument("--output", type=Path, required=True)
            p.add_argument("--stage-sha256", required=True)
        if command == "review-package":
            p.add_argument("--package", type=Path, required=True)
            p.add_argument("--package-sha256", required=True)
        if command == "pack":
            p.add_argument("--makeappx", type=Path, required=True)
            p.add_argument("--makeappx-sha256", required=True)
    args = parser.parse_args()
    if args.command == "inventory":
        files = ledger(args.root)
        result = {"sha256": fingerprint(files), "files": files}
    elif args.command == "copy-stage":
        result = stage_copy(args.raw, args.stage, args.raw_sha256)
    elif args.command == "review-stage":
        result = review(
            args.raw, args.stage, args.app, args.version, args.route, args.raw_sha256
        )
    elif args.command == "review-package":
        result = review_package(
            args.raw,
            args.stage,
            args.package,
            args.output,
            args.app,
            args.version,
            args.route,
            args.raw_sha256,
            args.stage_sha256,
            args.package_sha256,
        )
    else:
        result = pack(
            args.raw,
            args.stage,
            args.output,
            args.app,
            args.version,
            args.route,
            args.raw_sha256,
            args.stage_sha256,
            args.makeappx,
            args.makeappx_sha256,
        )
    print(json_bytes(result).decode("utf-8"), end="")


if __name__ == "__main__":
    main()
