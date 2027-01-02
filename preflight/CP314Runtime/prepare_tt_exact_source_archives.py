"""Private recipient-source TARs from exact local Git blobs, without checkout filters.

No checkout, download, submodule initialization, extraction, compile, freeze,
publication or legal approval. Source archives do not include gitlink contents;
for the pinned recipe, the independently archived OpenBLAS tree supplies it.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile

PINS = {
    "openblas-source": ("5ffbf38b41a1fe494d038efcb09cf22f4d527c22", "e516cf1a43009760c60dbf0cb6254c83bb6afa1c"),
    "openblas-recipe": ("606fd9de93e44edfc20366c9be1a6a2667abdc01", "88357b2e68ecdb80e294029af01196c745fe950d"),
    "transtools-source": ("9924732e674939a7b876cc4085f561f1812a1a71", "54ed11b10e3582c90decc37440f6df81aa78b90c"),
}
OPENBLAS_ROSTER = "476e5c3086abc6e85aaf72f637f8c5c191a13ae89f1d6fbdb5016c24fc053e72"
MAX_MEMBER = 128 * 1024**2
MAX_TOTAL = 512 * 1024**2


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def file_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def git_args(root, *args):
    return ["git", "--no-replace-objects", "-C", str(root), *args]


def git_env():
    env = os.environ.copy()
    env.update(GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    return env


def git(root, *args):
    return subprocess.check_output(git_args(root, *args), env=git_env())


def safe_name(path):
    p = PurePosixPath(path)
    need(bool(p.parts) and path == p.as_posix() and not p.is_absolute()
         and all(part not in ("..", ".") and part.casefold() != ".git"
                 and not part.endswith((".", " ")) and not re.search(r'[<>:"\\|?*\x00-\x1f]', part)
                 and part.split(".", 1)[0].upper() not in
                 {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
                 for part in p.parts), "Unsafe source path")
    return path


def tree_rows(root, commit, tree, allowed_gitlink=None):
    need(git(root, "rev-parse", commit + "^{tree}").decode().strip() == tree,
         "Pinned Git tree differs")
    rows, links, folded, directories = [], [], set(), {}
    for line in git(root, "ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if not line:
            continue
        header, name = line.split(b"\t", 1)
        mode, kind, oid = header.decode("ascii").split()
        path = safe_name(name.decode("utf-8"))
        need(re.fullmatch(r"[0-9a-f]{40}", oid) is not None, "Unexpected Git object identity")
        need(path.casefold() not in folded, "Case-colliding Git paths")
        folded.add(path.casefold())
        for parent in PurePosixPath(path).parents:
            p = parent.as_posix()
            if p != ".":
                need(directories.setdefault(p.casefold(), p) == p, "Case-colliding Git directories")
        if kind == "commit" and mode == "160000":
            need(oid == allowed_gitlink, "Unreviewed Git submodule")
            links.append({"path": path, "commit": oid})
        else:
            need(kind == "blob" and mode in ("100644", "100755"), "Nonregular Git member")
            rows.append((path, oid, int(mode, 8) & 0o777))
    need(not folded.intersection(directories), "File/directory collision")
    need(len(links) == (1 if allowed_gitlink else 0), "Unexpected gitlink count")
    need(rows and len(rows) <= 50000, "Unexpected source roster size")
    return sorted(rows), links


def read_blob(proc, oid):
    proc.stdin.write(oid.encode("ascii") + b"\n")
    proc.stdin.flush()
    header = proc.stdout.readline().decode("ascii").split()
    need(len(header) == 3 and header[:2] == [oid, "blob"], "Local Git blob unavailable")
    size = int(header[2])
    need(0 <= size <= MAX_MEMBER, "Git blob exceeds size bound")
    data = proc.stdout.read(size)
    need(len(data) == size and proc.stdout.read(1) == b"\n" and git_blob(data) == oid,
         "Raw Git blob verification failed")
    return data


def readback(path, rows):
    count, total = 0, 0
    with tarfile.open(path, "r:") as tar:
        for member in tar:
            need(count < len(rows), "Unexpected TAR member")
            name, oid, mode = rows[count]
            need(member.name == name and member.isfile() and member.mode == mode
                 and member.size <= MAX_MEMBER, "TAR roster/mode differs")
            with tar.extractfile(member) as f:
                data = f.read(MAX_MEMBER + 1)
            need(len(data) == member.size and git_blob(data) == oid, "TAR blob differs")
            total += member.size
            count += 1
    need(count == len(rows) and total <= MAX_TOTAL, "TAR count/size differs")
    return total


def write_archive(root, rows, target):
    total = 0
    with subprocess.Popen(git_args(root, "cat-file", "--batch"), env=git_env(),
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            with tarfile.open(target, "x:", format=tarfile.PAX_FORMAT) as tar:
                for i, (name, oid, mode) in enumerate(rows, 1):
                    data = read_blob(proc, oid)
                    total += len(data)
                    need(total <= MAX_TOTAL, "Archive exceeds size bound")
                    info = tarfile.TarInfo(name)
                    info.size, info.mode, info.mtime = len(data), mode, 0
                    info.uid = info.gid = 0
                    info.uname = info.gname = ""
                    tar.addfile(info, io.BytesIO(data))
                    if i % 2000 == 0:
                        print(f"{target.name}: {i}/{len(rows)} exact blobs", flush=True)
            proc.stdin.close()
            need(not proc.stdout.read(1) and proc.wait() == 0, "Git batch failed")
        except BaseException:
            if proc.poll() is None:
                proc.kill()
            raise
    need(readback(target, rows) == total, "Archive readback size differs")
    return {"archive": target.name, "bytes": target.stat().st_size, "sha256": file_sha(target),
            "file_count": len(rows), "unpacked_bytes": total,
            "source_member_manifest_sha256": sha(b"".join(f"{oid}\t{name}\n".encode() for name, oid, _ in rows))}


def plain_root(path, existing=True):
    absolute = path.absolute()
    need(not any(p.is_symlink() or getattr(p, "is_junction", lambda: False)() for p in (absolute, *absolute.parents))
         and ".." not in absolute.parts, "Linked or unsafe private root")
    if existing:
        need(absolute.is_dir(), "Missing local Git root")
        return absolute.resolve(strict=True)
    need(not absolute.exists() and absolute.parent.is_dir(), "Use a fresh output directory")
    return absolute.parent.resolve(strict=True) / absolute.name


def prepare(roots, out):
    roots = {kind: plain_root(root) for kind, root in roots.items()}
    out = plain_root(out, False)
    hub = Path(__file__).resolve().parents[2]
    need(all(not out.is_relative_to(r) and not r.is_relative_to(out) for r in (*roots.values(), hub)),
         "Output must be separate from retained Git roots and hub")
    selected = {}
    for name, (commit, tree) in PINS.items():
        rows, links = tree_rows(roots[name], commit, tree, PINS["openblas-source"][0] if name == "openblas-recipe" else None)
        if name == "openblas-source":
            roster = sha(b"".join(f"{oid}\t{path}\n".encode() for path, oid, _ in rows))
            need(len(rows) == 12550 and roster == OPENBLAS_ROSTER, "Original OpenBLAS raw-blob roster differs")
        selected[name] = (commit, tree, rows, links)
    out.mkdir()
    receipts = []
    for name, (commit, tree, rows, links) in selected.items():
        record = write_archive(roots[name], rows, out / (name + ".tar"))
        receipts.append({"component": name, "commit": commit, "tree": tree, "gitlinks": links, **record})
    report = {"scope": "Exact source archives prepared privately; content/privacy/delivery and rights review still required",
              "status": "exact-blob-readback-pass", "archives": receipts}
    with (out / "source-archive-receipt.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2); f.write("\n")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in PINS:
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--confirm-private-raw-source-tars", action="store_true")
    args = p.parse_args()
    need(args.confirm_private_raw_source_tars, "Explicit private archival preparation required")
    print(json.dumps(prepare({k: getattr(args, k.replace("-", "_")) for k in PINS}, args.output), indent=2))


if __name__ == "__main__":
    main()
