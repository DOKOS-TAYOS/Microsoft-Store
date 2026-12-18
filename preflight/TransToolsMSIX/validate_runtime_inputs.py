"""Validate TT source runtime requirement parity before wheel resolution."""
from __future__ import annotations

import argparse
import re
import tomllib
from pathlib import Path


# Current TT source uses only unqualified >= floors. Fail closed if its contract changes.
FLOOR = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)>=([0-9][A-Za-z0-9.!+_-]*)")


def floors(values: list[str]) -> dict[str, str]:
    found = {}
    for value in values:
        match = FLOOR.fullmatch(value.strip())
        if not match:
            raise ValueError(f"Unsupported direct runtime requirement: {value!r}")
        name, version = match.groups()
        name = re.sub(r"[-_.]+", "-", name).lower()
        if name in found:
            raise ValueError(f"Duplicate normalized direct requirement: {name}")
        found[name] = version
    if not found:
        raise ValueError("Empty runtime requirements")
    return found


def validate(source: Path) -> dict[str, str]:
    pyproject = tomllib.loads((source / "pyproject.toml").read_text(encoding="utf-8"))
    direct = pyproject["project"]["dependencies"]
    listed = [line.strip() for line in (source / "requirements.txt").read_text(
        encoding="utf-8").splitlines() if line.strip() and not line.lstrip().startswith("#")]
    actual = floors(listed)
    if actual != floors(direct):
        raise ValueError("Runtime requirements and pyproject project.dependencies differ")
    return actual


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    runtime = validate(args.source)
    print(f"Validated {len(runtime)} direct runtime requirements (no dev extra).")


if __name__ == "__main__":
    main()
