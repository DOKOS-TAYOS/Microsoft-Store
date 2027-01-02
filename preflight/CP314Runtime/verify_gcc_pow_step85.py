"""Reconcile two generated GCC source members using a real NUL Git header."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import tarfile

from derive_tne import require, file_sha, sha

TAR_BYTES = 76692288
TAR_SHA = "64f404c1a650f27fc33da242e1f2df54952e3963a49e06e73f6940f3223ac344"
MEMBERS = {
    "libgfortran/generated/pow_r4_i8.c": (
        "78b661a5fc8794dac4206707f759ed2e8fb30ef9",
        "061a7fbe18fc7b754b3f1fc7da15ff94748f4e9e",
    ),
    "libgfortran/generated/pow_r8_i8.c": (
        "082502c6310e6dd3eae5344f7b5f10918f9e7046",
        "04aadc88a0016be0afcfee9b0ad616a179ea3510",
    ),
}


def hashes(data):
    prefix = f"blob {len(data)}".encode("ascii")
    return (
        hashlib.sha1(prefix + b"\x00" + data).hexdigest(),
        hashlib.sha1(prefix + b"\\0" + data).hexdigest(),
    )


def compare(path, data):
    correct, incorrect = hashes(data)
    expected, reported = MEMBERS[path]
    require(len(data) == 1944 and correct == expected and incorrect == reported,
            "Retained bytes do not explain both reported hash identities: " + path)
    return {
        "path": path, "bytes": len(data), "sha256": sha(data),
        "correct_git_blob": correct,
        "reproduced_step83_literal_backslash_zero_hash": incorrect,
    }


def scan(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size == TAR_BYTES
            and file_sha(path) == TAR_SHA, "Wrong retained GCC source archive")
    rows = {}
    with tarfile.open(path, "r:xz") as tar:
        for member in tar:
            for name in MEMBERS:
                if member.name not in (name, "gcc-10.3.0/" + name):
                    continue
                require(name not in rows and member.isfile() and member.size == 1944,
                        "Unexpected generated member")
                with tar.extractfile(member) as stream:
                    rows[name] = compare(name, stream.read())
    require(set(rows) == set(MEMBERS), "Missing generated source members")
    return {
        "status": "PASS",
        "archive_sha256": TAR_SHA,
        "attribution_scope": "Exact source bytes match the pinned Git blobs; not object-to-source or redistribution approval",
        "files": [rows[p] for p in sorted(rows)],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gcc-tar", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(scan(args.gcc_tar), indent=2))


if __name__ == "__main__":
    main()
