"""Compare a frozen TransTools inventory with the retained r147 text inventory."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
from typing import Any


def load_inventory(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    files = data.get("files")
    if not isinstance(files, list):
        raise ValueError(f"Missing file inventory in {path.name}")
    by_path = {item["path"].casefold(): item for item in files}
    if len(by_path) != len(files):
        raise ValueError(f"Duplicate path in {path.name}")
    return data


def architecture_counts(data: dict[str, Any]) -> dict[str, int]:
    return dict(sorted(Counter(
        item["machine"] for item in data["files"] if item.get("machine", "not-pe") != "not-pe"
    ).items()))


def compare(baseline: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    old = {item["path"].casefold(): item for item in baseline["files"]}
    new = {item["path"].casefold(): item for item in current["files"]}
    added = [new[path] for path in sorted(new.keys() - old.keys())]
    removed = [old[path] for path in sorted(old.keys() - new.keys())]
    changed = []
    for path in sorted(old.keys() & new.keys()):
        before, after = old[path], new[path]
        if any(before.get(field) != after.get(field) for field in ("bytes", "sha256", "machine")):
            changed.append({
                "path": after["path"],
                "r147": {key: before.get(key) for key in ("bytes", "sha256", "machine") if key in before},
                "current": {key: after.get(key) for key in ("bytes", "sha256", "machine") if key in after},
            })
    return {
        "baseline": {"checkpoint": "r147", "file_count": len(old), "pe_count": baseline["pe_count"],
                     "pe_architectures": baseline["pe_architectures"]},
        "current": {"entry": current["entry"], "file_count": len(new), "pe_count": current["pe_count"],
                    "pe_architectures": current.get("pe_architectures", architecture_counts(current)),
                    "portaudio": current.get("portaudio")},
        "added_count": len(added),
        "removed_count": len(removed),
        "changed_count": len(changed),
        "added": added,
        "removed": removed,
        "changed": changed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    baseline, current = load_inventory(args.baseline), load_inventory(args.current)
    result = compare(baseline, current)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(
        f"r147 comparison: {result['baseline']['file_count']} files / "
        f"{result['baseline']['pe_count']} PEs; current {result['current']['file_count']} / "
        f"{result['current']['pe_count']} PEs; added {result['added_count']}, "
        f"removed {result['removed_count']}, changed {result['changed_count']}"
    )


if __name__ == "__main__":
    main()
