"""Reacquire matching upstream notice reference bytes, never build or install.

Uses the recorded installer SBOM source archive URLs, sizes and SHA-256 values.
The output is a candidate reference collection, not an approved notice bundle.
Every member must match the recorded size and SHA-256. No archive is extracted
to the filesystem, and the destination must not already exist.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import tarfile
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
MAX_ARCHIVE = 100 * 1024 * 1024
MAX_NOTICE = 2 * 1024 * 1024


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_path(name: str) -> PurePosixPath:
    p = PurePosixPath(name)
    if not p.parts or p.is_absolute() or ".." in p.parts or "\\" in name or ":" in name:
        raise ValueError("unsafe reference/member path")
    return p


def fetch(url: str, expected_bytes: int) -> bytes:
    if urlparse(url).scheme != "https" or not 0 < expected_bytes <= MAX_ARCHIVE:
        raise ValueError("invalid reference artifact URL/size")
    with urlopen(url, timeout=90) as reply:
        if urlparse(reply.geturl()).scheme != "https":
            raise ValueError("insecure redirect")
        return reply.read(expected_bytes + 1)


def archive_members(data: bytes, records: list[dict]) -> dict[str, bytes]:
    result = {}
    requested = {r["archive_member"]: r for r in records}
    if len(requested) != len(records):
        raise ValueError("duplicate requested member")
    for name in requested:
        safe_path(name)
    stream = io.BytesIO(data)
    if zipfile.is_zipfile(stream):
        with zipfile.ZipFile(stream) as archive:
            members = [x for x in archive.infolist() if x.filename in requested]
            if len(members) != len(records):
                raise ValueError("missing or duplicate ZIP members")
            for m in members:
                if m.is_dir() or m.file_size > MAX_NOTICE:
                    raise ValueError("unexpected ZIP member")
                result[m.filename] = archive.read(m)
    else:
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode="r:*") as archive:
            members = [x for x in archive if x.name in requested]
            if len(members) != len(records):
                raise ValueError("missing or duplicate tar members")
            for m in members:
                if not m.isfile() or m.size > MAX_NOTICE:
                    raise ValueError("unexpected tar member")
                reader = archive.extractfile(m)
                if reader is None:
                    raise ValueError("unreadable tar member")
                with reader:
                    result[m.name] = reader.read(MAX_NOTICE + 1)
    if set(result) != set(requested):
        raise ValueError("reference member set differs")
    for name, value in result.items():
        rec = requested[name]
        if len(value) != rec["bytes"] or sha(value) != rec["sha256"]:
            raise ValueError(f"notice reference mismatch: {name}")
    return result


def restore(
    provenance: list[dict], manifest: dict, output: Path, downloader=fetch
) -> int:
    if output.exists():
        raise FileExistsError("choose a new output directory")
    sources = {
        x["sha256"]: x for x in provenance if x["status"] == "archive hash verified"
    }
    if len(sources) != sum(x["status"] == "archive hash verified" for x in provenance):
        raise ValueError("duplicate source archive")
    groups = {}
    destinations = set()
    for rec in manifest["files"]:
        target = safe_path(rec["reference_path"]).as_posix()
        if target.casefold() in destinations or target.casefold() == "manifest.json":
            raise ValueError("duplicate/reserved destination")
        destinations.add(target.casefold())
        source = sources[rec["archive_sha256"]]
        if (rec["component"], rec["version"]) != (
            source["component"],
            source["version"],
        ):
            raise ValueError("component/version mismatch")
        if rec["archive_member"] not in source["notice_candidates"]:
            raise ValueError("member not in verified provenance")
        if not 0 < rec["bytes"] <= MAX_NOTICE:
            raise ValueError("notice too large/empty")
        groups.setdefault(rec["archive_sha256"], []).append(rec)
    # Stage in a new private sibling and publish only a completely verified set.
    with tempfile.TemporaryDirectory(
        prefix=".notice-reference-", dir=output.parent
    ) as temp:
        stage = Path(temp) / "references"
        stage.mkdir()
        for archive_hash, records in groups.items():
            source = sources[archive_hash]
            if not 0 < source["bytes"] <= MAX_ARCHIVE:
                raise ValueError("unexpected archive size")
            data = downloader(source["url"], source["bytes"])
            if len(data) != source["bytes"] or sha(data) != archive_hash:
                raise ValueError(f"source archive mismatch: {source['component']}")
            values = archive_members(data, records)
            for rec in records:
                dest = stage.joinpath(*safe_path(rec["reference_path"]).parts)
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open("xb") as stream:
                    stream.write(values[rec["archive_member"]])
        (stage / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        if output.exists():
            raise FileExistsError("output appeared during verification")
        stage.rename(output)
    return len(destinations)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory; parent must exist")
    args = parser.parse_args()
    provenance = json.loads(
        (ROOT / "native-source-provenance.json").read_text(encoding="utf-8")
    )
    manifest = json.loads(
        (ROOT / "runtime-notice-reference/manifest.json").read_text(encoding="utf-8")
    )
    n = restore(provenance, manifest, args.output)
    print(
        f"Restored {n} verified upstream notice references; not a final payload bundle."
    )


if __name__ == "__main__":
    main()
