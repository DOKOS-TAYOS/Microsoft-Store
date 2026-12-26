"""Reproduce the exact installed CP314.11 Windows LICENSE.txt reference.

Reads verified official source notices only; does not execute MSBuild,
install Python, build a package or approve redistribution.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
EXPECTED = "935cf13e19f8c31b497d20b05d73623431a226b230c3599bc30fa3348979bc68"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def assemble(cpython: Path, notice: Path, plan: dict) -> bytes:
    material = []
    for row in plan["inputs"]:
        root = {"cpython": cpython, "notice": notice}[row["root"]]
        name = PurePosixPath(row["path"])
        if (
            name.is_absolute()
            or ".." in name.parts
            or "\\" in str(name)
            or ":" in str(name)
        ):
            raise ValueError("Unsafe notice reference path")
        file = root.joinpath(*name.parts)
        if file.is_symlink() or not file.resolve().is_relative_to(root.resolve()):
            raise ValueError("Unsafe linked notice reference")
        data = file.read_bytes()
        if len(data) != row["bytes"] or digest(data) != row["sha256"] or b"\r" in data:
            raise ValueError(f"Notice reference differs: {row['path']}")
        if row["line_endings"] == "CRLF":
            data = data.replace(b"\n", b"\r\n")
        elif row["line_endings"] != "LF":
            raise ValueError("Unexpected notice line endings")
        material.append(data)
    aggregate = b"\r\n".join(material) + b"\r\n"
    if (
        len(aggregate) != plan["output_bytes"]
        or digest(aggregate) != plan["output_sha256"]
        or digest(aggregate) != EXPECTED
    ):
        raise ValueError("Aggregate differs from exact installed reference")
    return aggregate


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cpython", type=Path, required=True)
    p.add_argument("--notice", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    plan = json.loads(
        (ROOT / "cp314-license-reference/assembly.json").read_text(encoding="utf-8")
    )
    data = assemble(a.cpython, a.notice, plan)
    with a.output.open("xb") as stream:
        stream.write(data)
    print(f"Verified CP314.11 reference: {len(data)} bytes; SHA-256 {digest(data)}")


if __name__ == "__main__":
    main()
