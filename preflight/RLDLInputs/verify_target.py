"""Verify recorded wheel metadata/hashes for CPython 3.14.11 Windows x64, without installing."""
from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.tags import compatible_tags, cpython_tags
from packaging.utils import canonicalize_name, parse_wheel_filename

ROOT = Path(__file__).resolve().parent
ENV = default_environment() | {
    "implementation_name": "cpython", "implementation_version": "3.14.11",
    "python_full_version": "3.14.11", "python_version": "3.14",
    "platform_python_implementation": "CPython", "sys_platform": "win32",
    "os_name": "nt", "platform_system": "Windows", "platform_machine": "AMD64",
    "platform_release": "11", "platform_version": "10.0.26100", "extra": "",
}
TAGS = set(cpython_tags((3, 14), ["cp314"], ["win_amd64"])) | set(
    compatible_tags((3, 14), "cp314", ["win_amd64"])
)


def pypi_record(item: dict) -> dict:
    name, version, fn = item["name"], item["version"], item["filename"]
    endpoint = f"https://pypi.org/pypi/{name}/{version}/json"
    with urlopen(endpoint, timeout=30) as reply:
        data = json.load(reply)
    matches = [f for f in data["urls"] if f["filename"] == fn]
    if len(matches) != 1:
        raise ValueError(f"{name}: exact filename not found")
    f = matches[0]
    if f["digests"]["sha256"] != item["sha256"] or f["size"] != item["bytes"] or f["yanked"]:
        raise ValueError(f"{name}: public metadata mismatch/yanked {fn}")
    return {"name": name, "version": version, "filename": fn, "url": f["url"],
            "sha256": item["sha256"], "bytes": item["bytes"], "metadata": endpoint,
            "yanked": f["yanked"]}


def verify_group(group: str, items: list[dict]) -> dict:
    by_name = {i["name"]: i for i in items}
    edges = {}
    errors = []

    def check(req: Requirement, parent: str) -> None:
        if req.marker and not req.marker.evaluate(ENV):
            return
        name = canonicalize_name(req.name)
        edges.setdefault(parent, []).append(str(req))
        if req.url or req.extras:
            errors.append(f"{parent}: direct URL/extras require separate review: {req}")
        elif name not in by_name or not req.specifier.contains(by_name[name]["version"], prereleases=True):
            errors.append(f"{parent}: absent/incompatible {req}")

    for line in (ROOT / f"{group}.in").read_text().splitlines():
        stripped = line.partition("#")[0].strip()
        if stripped:
            check(Requirement(stripped), "ROOT")

    for item in items:
        name, ver, _, tags = parse_wheel_filename(item["filename"])
        if canonicalize_name(name) != item["name"] or str(ver) != item["version"] or not TAGS & tags:
            errors.append(f"Wrong wheel name/version/tag: {item['filename']}")
        if item["requires_python"] and not SpecifierSet(item["requires_python"]).contains("3.14.11"):
            errors.append(f"Requires-Python mismatch {name}")
        for req in item["requires_dist"]:
            check(Requirement(req), item["name"])

    reachable = {"ROOT"}
    while True:
        next_set = reachable | {canonicalize_name(Requirement(req).name) for node in reachable for req in edges.get(node, [])}
        if next_set == reachable:
            break
        reachable = next_set
    if set(by_name) - reachable:
        errors.append(f"Unjustified extras: {sorted(set(by_name)-reachable)}")
    if errors:
        raise ValueError(f"{group}: {errors}")
    return {"count": len(items), "windows_marker_edges": edges, "status": "metalock checks passed"}


def main() -> None:
    groups = {g: json.loads((ROOT / f"{g}-evidence/wheel-inventory.json").read_text())["wheels"]
              for g in ("rl", "dl", "tools")}
    unique = {}
    for group, items in groups.items():
        for item in items:
            key = item["filename"]
            if key in unique and item["sha256"] != unique[key]["sha256"]:
                raise ValueError(f"Different bytes for duplicate wheel: {key}")
            unique[key] = item
    verified = {g: verify_group(g, items) for g, items in groups.items()}
    with ThreadPoolExecutor(max_workers=8) as pool:
        public_artifacts = list(pool.map(pypi_record, unique.values()))
    runtime_tool_overlap = {g: sorted(set(i["name"] for i in groups[g]) & set(i["name"] for i in groups["tools"]))
                            for g in ("rl", "dl")}
    out = {"target": ENV, "diagnostic_only": True, "groups": verified,
           "public_artifacts": sorted(public_artifacts, key=lambda a: a["name"]),
           "runtime_tool_overlap": runtime_tool_overlap, "unique_wheels": len(unique)}
    (ROOT / "target-wheel-verification.json").write_text(json.dumps(out, indent=2) + "\n")
    print({g: v["count"] for g, v in verified.items()}, "unique", len(unique), "overlap", runtime_tool_overlap)


if __name__ == "__main__":
    main()
