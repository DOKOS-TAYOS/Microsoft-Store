"""Inspect exact review inputs, never install, import app modules or freeze them."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile

# Import only the standalone PE inspection tool, not any target wheel module.
import pefile

TARGET = re.compile(
    r"\b(?:sqlite3|_sqlite3|read_sql(?:_query|_table)?|to_sql|ImageMath|_imagingmath|lambda_eval|lzma|_lzma)\b"
)
CRT = re.compile(
    r"^(?:msvcp|vcruntime|concrt|vcomp|ucrtbase|api-ms-win-crt-)", re.IGNORECASE
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob(data: bytes) -> str:
    return hashlib.sha1(
        f"blob {len(data)}\0".encode() + data, usedforsecurity=False
    ).hexdigest()


def source_review(root: Path, manifest: list[dict]) -> dict:
    paths = sorted(p.relative_to(root).as_posix() for p in (root / "src").rglob("*.py"))
    expected = {item["path"]: item["sha"] for item in manifest}
    if paths != sorted(expected) or len(expected) != len(manifest):
        raise ValueError("Source path inventory differs")
    matches = []
    dynamic = []
    for path in paths:
        data = (root / path).read_bytes()
        if git_blob(data) != expected[path]:
            raise ValueError(f"Unexpected source blob: {path}")
        tree = ast.parse(data, filename=path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = ast.unparse(node.func)
                if func.endswith(".import_module") or func == "__import__":
                    dynamic.append({"path": path, "line": node.lineno, "call": func})
        for i, line in enumerate(data.decode("utf-8-sig").splitlines(), 1):
            if tokens := sorted(set(TARGET.findall(line))):
                matches.append({"path": path, "line": i, "tokens": tokens})
    return {"files": len(paths), "matches": matches, "dynamic_import_calls": dynamic}


def wheel_review(wheel: Path, expected: str) -> dict:
    data = wheel.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"Wheel digest mismatch: {wheel.name}")
    references = {}
    providers = []
    consumers = {}
    pe_count = 0
    with ZipFile(wheel) as archive:
        for member in sorted(archive.namelist()):
            if member.lower().endswith((".dll", ".pyd", ".exe")):
                pe = pefile.PE(data=archive.read(member), fast_load=True)
                pe.parse_data_directories(
                    directories=[
                        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"],
                    ]
                )
                pe_count += 1
                name = Path(member).name.lower()
                if CRT.match(name):
                    providers.append(member)
                for table in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
                    for entry in getattr(pe, table, []):
                        dll = entry.dll.decode("ascii").lower()
                        if CRT.match(dll):
                            consumers.setdefault(dll, []).append(member)
                pe.close()
            elif member.endswith(".py"):
                raw = archive.read(member).decode("utf-8", errors="replace")
                if tokens := sorted(set(TARGET.findall(raw))):
                    references[member] = tokens
    return {
        "wheel": wheel.name,
        "sha256": expected,
        "pe_count": pe_count,
        "crt_providers": providers,
        "crt_imports": {k: sorted(set(v)) for k, v in sorted(consumers.items())},
        "text_reference_members": references,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--wheel-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = {
        "scope": "exact input static review only; no payload, reachability or redistribution clearance",
        "sources": {},
        "wheels": {},
        "groups": {},
    }
    for app in ("RegressionLab", "DifferentialLab"):
        metadata = json.loads(
            (args.reference / "draft-adapters" / app / "source.json").read_text()
        )
        manifest = json.loads((args.reference / f"{app}-source-tree.json").read_text())
        report["sources"][app] = {
            "commit": metadata["commit"],
            **source_review(args.source_root / app, manifest),
        }
    for group in ("rl", "dl", "tools"):
        inventory = json.loads(
            (args.reference / f"{group}-evidence" / "wheel-inventory.json").read_text()
        )
        report["groups"][group] = []
        for wheel in inventory["wheels"]:
            name, sha = wheel["filename"], wheel["sha256"]
            path = args.wheel_root / group / name
            if name in report["wheels"]:
                if (
                    digest(path.read_bytes()) != sha
                    or report["wheels"][name]["sha256"] != sha
                ):
                    raise ValueError(f"Wheel differs across groups: {name}")
            else:
                report["wheels"][name] = wheel_review(path, sha)
            report["groups"][group].append(name)
    args.output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
