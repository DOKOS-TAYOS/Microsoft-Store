"""Read exact diagnostic wheels; report CRT alias consumers and import symbols.

No installation, loads, PE modifications, provider choice or redistribution
approval. Imported names alone do not prove ABI or loader compatibility.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import pefile

ROOT = Path(__file__).resolve().parent
ALIAS = "msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll"
ALIAS_SHA256 = "a4c2229bdc2a2a630acdc095b4d86008e5c3e3bc7773174354f3da4f5beb9cde"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inspect(wheel_root: Path, reference: Path) -> dict:
    expected = json.loads((reference / "static-review-wheels.json").read_text())
    expected_names = {
        r["filename"]
        for r in json.loads(
            (reference / "rl-evidence/wheel-inventory.json").read_text()
        )["wheels"]
    }
    if {p.name for p in wheel_root.glob("*.whl")} != expected_names:
        raise ValueError("Expected complete exact RL desktop wheel set")
    rows = []
    providers = []
    requirements = set()
    for path in sorted(wheel_root.glob("*.whl")):
        name = path.name
        if (
            name not in expected
            or digest(path.read_bytes()) != expected[name]["sha256"]
        ):
            raise ValueError(f"Unreviewed wheel: {name}")
        with ZipFile(path) as wheel:
            for member in wheel.namelist():
                if member.endswith("/"):
                    continue
                data = wheel.read(member)
                if Path(member).name.lower() == ALIAS:
                    if digest(data) != ALIAS_SHA256:
                        raise ValueError("Unexpected CRT alias bytes")
                    pe = pefile.PE(data=data, fast_load=True)
                    try:
                        pe.parse_data_directories(
                            directories=[
                                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]
                            ]
                        )
                        symbols = {
                            s.name.decode("ascii") if s.name else f"#{s.ordinal}"
                            for s in pe.DIRECTORY_ENTRY_EXPORT.symbols
                        }
                        if pe.FILE_HEADER.Machine != 0x8664:
                            raise ValueError("Non-x64 alias")
                        providers.append(
                            {
                                "wheel": name,
                                "member": member,
                                "sha256": digest(data),
                                "exports": sorted(symbols),
                            }
                        )
                    finally:
                        pe.close()
                if not any(
                    x in data.lower()
                    for x in (ALIAS.encode(), ALIAS.encode("utf-16le"))
                ):
                    continue
                if member.endswith(".dist-info/RECORD"):
                    rows.append(
                        {
                            "wheel": name,
                            "member": member,
                            "classification": "wheel-record",
                            "sha256": digest(data),
                        }
                    )
                    continue
                if not member.lower().endswith((".dll", ".pyd", ".exe")):
                    raise ValueError(f"Unresolved alias literal: {name}/{member}")
                pe = pefile.PE(data=data, fast_load=True)
                try:
                    pe.parse_data_directories(
                        directories=[
                            pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                            pefile.DIRECTORY_ENTRY[
                                "IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"
                            ],
                        ]
                    )
                    aliases = []
                    for attr in (
                        "DIRECTORY_ENTRY_IMPORT",
                        "DIRECTORY_ENTRY_DELAY_IMPORT",
                    ):
                        for entry in getattr(pe, attr, []):
                            if entry.dll.decode("ascii").lower() != ALIAS:
                                continue
                            symbols = sorted(
                                s.name.decode("ascii") if s.name else f"#{s.ordinal}"
                                for s in entry.imports
                            )
                            aliases.append(
                                {
                                    "delay": attr.endswith("DELAY_IMPORT"),
                                    "symbols": symbols,
                                }
                            )
                            requirements.update(symbols)
                    if not aliases or pe.FILE_HEADER.Machine != 0x8664:
                        raise ValueError(f"Unresolved alias in PE: {member}")
                    rows.append(
                        {
                            "wheel": name,
                            "member": member,
                            "classification": "pe-consumer",
                            "sha256": digest(data),
                            "imports": aliases,
                            "signed_directory": bool(
                                pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
                            ),
                            "bound_import_directory": bool(
                                pe.OPTIONAL_HEADER.DATA_DIRECTORY[11].Size
                            ),
                            "literal_ascii_count": data.lower().count(ALIAS.encode()),
                            "literal_utf16_count": data.lower().count(
                                ALIAS.encode("utf-16le")
                            ),
                        }
                    )
                finally:
                    pe.close()
    if not providers or len({p["sha256"] for p in providers}) != 1:
        raise ValueError("Missing or conflicting alias providers")
    if any(requirements - set(p["exports"]) for p in providers):
        raise ValueError("Original provider does not export all required symbols")
    # Keep only provider summary; exact required symbols are preserved per consumer.
    for p in providers:
        p["export_count"] = len(p.pop("exports"))
    return {
        "scope": "exact wheel input only, not actual frozen PE closure, ABI or rights",
        "alias": ALIAS,
        "providers": providers,
        "literal_members": rows,
        "distinct_import_symbols": sorted(requirements),
        "original_provider_exports_cover_symbols": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel-root", type=Path, required=True)
    parser.add_argument("--reference", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = inspect(args.wheel_root, args.reference)
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main()
