"""Archive only the approved new TT source; retain the reviewed native TARs.

Uses the exact local Git objects, not checkout files. No native rebuild, freeze,
network retrieval, extraction, publication, or redistribution approval.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from prepare_tt_exact_source_archives import need, plain_root, sha, tree_rows, write_archive
from prepare_tt_updated_candidate import SOURCE, SOURCE_TREE

ROSTER_SHA = "d42d05f52a1f4fc683f1ee34efb9805a5634de75382efe6a12c0cec6de0c633e"
FILE_COUNT = 147
UNPACKED_BYTES = 1425534


def prepare(source, output):
    root = plain_root(source)
    out = plain_root(output, False)
    hub = Path(__file__).resolve().parents[2]
    need(all(not out.is_relative_to(r) and not r.is_relative_to(out) for r in (root, hub)),
         "Output must be separate from source and hub")
    rows, links = tree_rows(root, SOURCE, SOURCE_TREE)
    roster = sha(b"".join(f"{oid}\t{name}\n".encode() for name, oid, _ in rows))
    need(not links and len(rows) == FILE_COUNT and roster == ROSTER_SHA, "Unreviewed source roster")
    out.mkdir()
    record = write_archive(root, rows, out / "transtools-source.tar")
    need(record["unpacked_bytes"] == UNPACKED_BYTES, "Source byte count differs")
    report = {"scope": "Private exact application-source archive only; not recipient or rights approval",
              "status": "exact-blob-readback-pass", "component": "transtools-source",
              "commit": SOURCE, "tree": SOURCE_TREE, "gitlinks": links, **record}
    with (out / "source-archive-receipt.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--confirm-private-raw-source-tar", action="store_true")
    args = parser.parse_args()
    need(args.confirm_private_raw_source_tar, "Explicit private archival preparation required")
    print(json.dumps(prepare(args.source, args.output), indent=2))


if __name__ == "__main__":
    main()
