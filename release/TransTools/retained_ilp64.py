"""Private ILP64 source preparation and acceptance; never compiles or packages."""
from __future__ import annotations

import argparse
import ctypes as C
import ctypes.wintypes as W
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import zipfile
from typing import Any

REPO = Path(__file__).resolve().parents[2]
LP = REPO / "preflight/TransToolsOpenBLAS"
sys.path.insert(0, str(LP))
import prepare as lp_prepare
import review as lp_review

EVIDENCE = REPO / "docs/evidence/tt-r174-ilp64-source-preparation.json"
EVIDENCE_SHA = "1572de4bd12edc612a644976ebff58fedaf04c3197845486394bef7b14b57a11"
BUILD_SHA = "0079c6ce4d544e8ecb2b57c6345270efac58d3c7832a5f3d58f3226618cec77e"
DLL_SHA = "4e39871015dc1470c682dc512497ee22cc0dd189fc35aac1d6767605843f2a7a"
# Exact locally retained and read-back source TARs (steps 64, 70 and 75).
# These pins identify the archives, not their redistribution clearance.
SOURCE_ARCHIVE = (195686400, "d0fb6f45da2cc5b9f6d4ac014a5f734e9b5129a41d9a85566d3ea6af32545a94",
                  "74d08bca31b556a6be5651858b5bb93f7f93ba0d0b56d4d0be57f4ced1e0c0dc")
WRAPPER_ARCHIVE = (2252800, "cd5bbfd1e1a23f89f500d11f25acea9a6c6137629bbada096dd97c4cb3bd0d62",
                   "4be1dc5981c29663475d07dc2dafc66093d9ef715085a3a6a1e26b93f3750682")
require = lp_prepare.require
sha = lp_prepare.sha
file_sha = lp_prepare.file_sha


def pinned_evidence(raw: bytes) -> dict:
    require(sha(raw) == EVIDENCE_SHA, "Unreviewed r174 ILP64 evidence")
    return json.loads(raw)


def raw_build_script() -> bytes:
    """Read the exact Git object, not Windows checkout line-ending conversions."""
    return subprocess.check_output(
        ["git", "-C", str(REPO), "show", "HEAD:preflight/TransToolsOpenBLAS/build.sh"]
    )


def derive_build_script(raw: bytes) -> bytes:
    """Adapt only the verified LP64 shell script, preserving its toolchain gates."""
    require(sha(raw) == BUILD_SHA, "Unreviewed LP64 build recipe")
    for before, after in (
        (b"One isolated x64 LP64 build from the verified r155 candidate recipe.",
         b"One private x64 ILP64 build from the reviewed r174 source recipe."),
        (b"Exact r155 upstream LP64 flags except explicit four-way parallelism",
         b"Reviewed r174 upstream ILP64 flags except explicit four-way parallelism"),
        (b"-frecursive -ffpe-summary=invalid,zero", b"-frecursive -ffpe-summary=invalid,zero -fdefault-integer-8"),
        (b"SYMBOLPREFIX=scipy_ LIBNAMEPREFIX=scipy_ FIXED_LIBNAME=1)",
         b"INTERFACE64=1 SYMBOLSUFFIX=64_ LIBNAMESUFFIX=64_\n           SYMBOLPREFIX=scipy_ LIBNAMEPREFIX=scipy_ FIXED_LIBNAME=1)"),
        (b"test -s libscipy_openblas.dll", b"test -s libscipy_openblas64_.dll"),
        (b"Record the build transcript privately through text-only artifact. The\n# workflow time limit is deliberate; no download or installation occurs here.",
         b"Retain the complete private build tree, raw map and build transcript.\n# No download, installation, cleanup or artifact upload occurs here."),
    ):
        require(raw.count(before) == 1, "Ambiguous reviewed build-script edit")
        raw = raw.replace(before, after)
    return raw


def wrapper_manifest(root: Path, expected_source: str) -> dict[str, tuple[str, str]]:
    """Materialize wrapper regular files, verifying its sole pinned gitlink."""
    result = {}
    links = []
    for row in lp_prepare.git(root, "ls-tree", "-r", "-z", "--full-tree", "HEAD").split(b"\0"):
        if not row:
            continue
        header, name = row.split(b"\t", 1)
        mode, kind, digest = header.decode("ascii").split()
        path = name.decode("utf-8")
        if kind == "commit":
            links.append((mode, path, digest))
            continue
        pure = PurePosixPath(path)
        require(kind == "blob" and mode in ("100644", "100755") and
                not pure.is_absolute() and ".." not in pure.parts and "\\" not in path and
                path.lower() not in result, "Invalid wrapper member: " + path)
        result[path.lower()] = (path, digest)
    require(links == [("160000", "OpenBLAS", expected_source)] and len(result) == 49,
            "Unexpected wrapper tree or OpenBLAS gitlink")
    return result


def retain_tree(checkout: Path, members: dict, work: Path, output: Path) -> str:
    """Use the existing batched raw-blob verifier and retain the member manifest."""
    work.mkdir()
    digest = lp_prepare.materialize_tree(checkout, members, work, output)
    data = b"".join(f"{h}\t{p}\n".encode() for p, h in sorted(members.values()))
    require(sha(data) == digest, "Raw source member manifest mismatch")
    (work / "members.tsv").write_bytes(data)
    return digest


def check_archive(archive: Path, pin: tuple[int, str, str]) -> None:
    require(archive.is_file() and not archive.is_symlink() and
            not getattr(archive.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            "Expected a regular retained source TAR")
    require(archive.stat().st_size == pin[0] and file_sha(archive) == pin[1],
            "Retained source TAR differs from reviewed bytes")


def retain_archive(archive: Path, members: dict, work: Path, output: Path,
                   pin: tuple[int, str, str]) -> str:
    """Materialize exactly the pinned TAR against the pinned raw Git roster.

    Never use extractall, Git blob retrieval, or checkout filters. The caller
    has checked the complete archive byte identity before creating the root.
    """
    ordered = sorted(members.values())
    manifest = b"".join(f"{oid}\t{path}\n".encode() for path, oid in ordered)
    require(sha(manifest) == pin[2], "Retained TAR Git roster differs")
    work.mkdir()
    output.mkdir()
    (work / "source-blob-requests.txt").write_bytes(
        b"".join(oid.encode("ascii") + b"\n" for _, oid in ordered))
    with tarfile.open(archive, "r:") as tar:
        for count, (path, oid) in enumerate(ordered, 1):
            member = tar.next()
            require(member is not None and member.name == path and member.isfile()
                    and member.mode in (0o644, 0o755) and 0 <= member.size <= 128 * 1024**2,
                    "Unexpected retained TAR member: " + path)
            with tar.extractfile(member) as stream:
                data = stream.read(member.size + 1)
            require(len(data) == member.size and lp_prepare.blob(data) == oid,
                    "Retained TAR raw blob differs: " + path)
            dest = output / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
            if count % 500 == 0:
                print(f"Materialized {count}/{len(ordered)} retained TAR blobs", flush=True)
        require(tar.next() is None, "Unexpected additional retained TAR member")
    require(lp_prepare.verify_retained_tree(members, work, output) == pin[2],
            "Retained TAR materialization differs")
    (work / "members.tsv").write_bytes(manifest)
    return pin[2]


def patch_source(source: Path, wrapper: Path, evidence: dict) -> dict[str, str]:
    """Apply the exact two r174 Windows patches and the single version edit."""
    patches = evidence["openblas"]["patched_files_from_partial_scratch_copy"]
    for row in patches:
        require(file_sha(source / row["path"]) == row["pristine"]["sha256"],
                "Unexpected pristine source bytes: " + row["path"])
    for name in ("openblas-make-libs.patch", "openblas-win32-pool-queue-link.patch"):
        rel = "patches-windows/" + name
        expected = next(x for x in evidence["wrapper"]["verified_raw_blobs"] if x["path"] == rel)
        patch = wrapper / rel
        require(file_sha(patch) == expected["sha256"], "Unexpected Windows patch: " + name)
        cmd = ["git", "-c", "core.autocrlf=false", "apply", "--no-index", "--ignore-whitespace"]
        subprocess.run([*cmd, "--check", str(patch)], cwd=source, check=True)
        subprocess.run([*cmd, str(patch)], cwd=source, check=True)
    rule = source / "Makefile.rule"
    raw = rule.read_bytes()
    old = b"VERSION = 0.3.34.dev\n"
    require(raw.count(old) == 1, "Unexpected version substitution")
    rule.write_bytes(raw.replace(old, b"VERSION = 0.3.34.237.2\n"))
    result = {}
    for row in patches:
        path = row["path"]
        require(file_sha(source / path) == row["patched"]["sha256"],
                "Unexpected patched bytes: " + path)
        result[path] = row["patched"]["git_blob_sha1"]
    return result


def prepare(source: Path, wrapper: Path, root: Path, *,
            source_archive: Path | None = None, wrapper_archive: Path | None = None) -> None:
    evidence = pinned_evidence(EVIDENCE.read_bytes())
    require((source_archive is None) == (wrapper_archive is None),
            "Provide both exact source TARs or neither")
    for checkout, key in ((source, "openblas"), (wrapper, "wrapper")):
        row = evidence[key]
        if source_archive is None:
            lp_prepare.require_checkout(checkout, row["commit"], row["tree_metadata"]["root_tree"])
        else:
            # Archive route reads only pinned Git metadata, not checkout files.
            require(lp_prepare.git(checkout, "rev-parse", "HEAD").decode().strip() == row["commit"]
                    and lp_prepare.git(checkout, "rev-parse", "HEAD^{tree}").decode().strip() ==
                    row["tree_metadata"]["root_tree"], "Wrong retained Git commit/tree")
    if source_archive is not None and wrapper_archive is not None:
        check_archive(source_archive, SOURCE_ARCHIVE)
        check_archive(wrapper_archive, WRAPPER_ARCHIVE)
    require(not root.exists() and not root.is_symlink() and
            all(p != root and p not in root.parents and root not in p.parents
                for p in (REPO, source, wrapper)), "Need a fresh private root outside all checkouts")
    members = lp_prepare.tree_manifest(source)
    require(len(members) == 12622, "Unexpected ILP64 source roster")
    wrapper_members = wrapper_manifest(wrapper, evidence["openblas"]["commit"])
    root.mkdir()
    pristine = root / "pristine"
    raw_wrapper = root / "wrapper"
    if source_archive is not None and wrapper_archive is not None:
        source_sha = retain_archive(source_archive, members, root / "source-evidence", pristine, SOURCE_ARCHIVE)
        wrapper_sha = retain_archive(wrapper_archive, wrapper_members, root / "wrapper-evidence",
                                     raw_wrapper, WRAPPER_ARCHIVE)
    else:
        source_sha = retain_tree(source, members, root / "source-evidence", pristine)
        wrapper_sha = retain_tree(wrapper, wrapper_members, root / "wrapper-evidence", raw_wrapper)
    build = root / "source"
    shutil.copytree(pristine, build)
    modified = patch_source(build, raw_wrapper, evidence)
    actual = {p.relative_to(build).as_posix() for p in build.rglob("*") if p.is_file()}
    require(actual == {p for p, _ in members.values()}, "Patched source roster drift")
    for path, digest in members.values():
        require(lp_prepare.blob((build / path).read_bytes()) == modified.get(path, digest),
                "Unreviewed source delta: " + path)
    script = derive_build_script(raw_build_script())
    (root / "build-ilp64.sh").write_bytes(script)
    (root / "evidence").mkdir()
    lp_prepare.write_json(root / "evidence/source-inputs.json", {
        "source_commit": evidence["openblas"]["commit"], "source_files": len(members),
        "source_member_manifest_sha256": source_sha,
        "wrapper_commit": evidence["wrapper"]["commit"], "wrapper_files": len(wrapper_members),
        "wrapper_member_manifest_sha256": wrapper_sha, "modified_git_blobs": modified,
        "base_script_sha256": BUILD_SHA, "derived_script_sha256": sha(script),
        "materialization": "retained-exact-tars" if source_archive is not None else "raw-git-blobs",
        "retained_tar_sha256": {"source": SOURCE_ARCHIVE[1], "wrapper": WRAPPER_ARCHIVE[1]}
        if source_archive is not None else None,
        "scope": "Pristine raw trees and exact patched build tree retained; no build executed.",
    })


def extract(wheel: Path, output: Path, evidence: dict) -> None:
    baseline = evidence["baseline"]
    require(wheel.stat().st_size == baseline["wheel"]["bytes"] and
            file_sha(wheel) == baseline["wheel"]["sha256"], "Unexpected ILP64 wheel")
    member = baseline["dll"]["member"]
    with zipfile.ZipFile(wheel) as z:
        require(z.testzip() is None and z.namelist().count(member) == 1, "Invalid ILP64 wheel")
        data = z.read(member)
    require(len(data) == baseline["dll"]["bytes"] and sha(data) == DLL_SHA, "Unexpected ILP64 DLL")
    with output.open("xb") as f:
        f.write(data)


def abi_matches(original: dict, candidate: dict, required: list[dict]) -> bool:
    names = original["named_exports"]
    return (
        original["sha256"] == DLL_SHA and len(names) == 10064 and
        {x["ordinal"] for x in names.values()} == set(range(1, 10065)) and
        all(x["forwarder"] is None for x in names.values()) and
        not original["unnamed_export_ordinals"] and not candidate["unnamed_export_ordinals"] and
        candidate["named_exports"] == names and
        len({x["name"] for x in required}) == len(required) == 57 and
        all(names.get(x["name"]) == {"ordinal": x["ordinal"], "forwarder": x["forwarder"]} for x in required) and
        not original["delay_imports"] and not candidate["delay_imports"] and
        {x["dll"] for x in candidate["normal_imports"]} <= {x["dll"] for x in original["normal_imports"]}
    )


def review(baseline: Path, candidate: Path, folder: Path, evidence: dict) -> None:
    require(file_sha(baseline) == DLL_SHA and baseline.resolve() != candidate.resolve(),
            "Invalid baseline/candidate")
    old, new = lp_review.pe_report(baseline), lp_review.pe_report(candidate)
    req = evidence["r168"]["app_and_probe_common"]["required_names_and_original_ordinals"]
    passed = abi_matches(old, new, req)
    lp_prepare.write_json(folder / "abi-review-ilp64.json", {
        "baseline": old, "candidate": new, "r168_required_names": req, "passed": passed,
    })
    raw = (folder / "output.map").read_bytes()
    result = lp_review.parse_map(raw.decode("utf-8"))
    result.update({"map_bytes": len(raw), "map_sha256": sha(raw)})
    lp_prepare.write_json(folder / "map-review-ilp64.json", result)
    require(passed and result["quadmath_member_mentions"] == 0 and result["included_libgfortran"],
            "ILP64 ABI/import or linker map gate failed; inspect retained reports")


def numerical(lib: Any) -> dict:
    """Known answers plus full-width LAPACK output checks, not just small input dimensions."""
    I, D = C.c_int64, C.c_double
    IP, DP = C.POINTER(I), C.POINTER(D)
    gemm = lib.scipy_cblas_dgemm64_
    gemm.argtypes = [C.c_int, C.c_int, C.c_int, I, I, I, D, DP, I, DP, I, D, DP, I]
    gemm.restype = None
    a, b, out = (D * 4)(1, 3, 2, 4), (D * 4)(5, 7, 6, 8), (D * 4)()
    gemm(102, 111, 111, 2, 2, 2, 1, a, 2, b, 2, 0, out, 2)
    require(list(out) == [19, 43, 22, 50], "ILP64 CBLAS GEMM failed")
    n, one = I(2), I(1)
    a, rhs = (D * 4)(0, 4, 2, 0), (D * 2)(6, 8)
    guard, sentinel = 0x1234567890ABCDEF, 0x5A5A5A5A00000000
    piv = (I * 4)(guard, sentinel, sentinel, guard)
    info = (I * 3)(guard, sentinel, guard)
    gesv = lib.scipy_dgesv_64_
    gesv.restype = None
    gesv.argtypes = [IP, IP, DP, IP, IP, DP, IP, IP]
    gesv(C.byref(n), C.byref(one), a, C.byref(n), C.cast(C.byref(piv, 8), IP),
         rhs, C.byref(n), C.cast(C.byref(info, 8), IP))
    require(list(rhs) == [2, 3] and list(piv) == [guard, 2, 2, guard] and
            list(info) == [guard, 0, guard], "ILP64 DGESV value, 64-bit write or guard mismatch")
    return {"gemm": list(out), "solve": list(rhs), "pivot": list(piv)[1:3], "info": info[1]}


def probe(dll: Path, expected: str) -> dict:
    require(os.name == "nt" and struct.calcsize("P") == 8 and
            platform.machine().lower() in ("amd64", "x86_64"), "Require x64 Windows Python")
    require(file_sha(dll) == expected, "Unexpected DLL before native load")
    os.environ["OPENBLAS_NUM_THREADS"] = os.environ["OMP_NUM_THREADS"] = "1"
    dll = dll.resolve()
    lib = C.CDLL(str(dll), winmode=0x1100)
    k = C.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
    k.GetModuleFileNameW.argtypes = [W.HMODULE, W.LPWSTR, W.DWORD]
    k.GetModuleFileNameW.restype = W.DWORD
    buf = C.create_unicode_buffer(32768)
    length = k.GetModuleFileNameW(lib._handle, buf, len(buf))
    require(0 < length < len(buf) and Path(buf.value).resolve() == dll, "Wrong loaded DLL")
    config = lib.scipy_openblas_get_config64_
    config.argtypes, config.restype = [], C.c_char_p
    cfg = config().decode("ascii")
    require("OPENBLAS" in cfg.upper() and "USE64BITINT" in cfg.upper(), "Not ILP64")
    result = numerical(lib)
    require(file_sha(dll) == expected, "DLL changed after load")
    return {"dll_sha256": expected, "config": cfg, "int_bytes": 8, "numerical": result,
            "exact_requested_module_loaded": True}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for name, args in (
        ("prepare", ("source", "wrapper", "root")),
        ("extract", ("wheel", "output")),
        ("review", ("baseline", "candidate", "folder")),
        ("probe", ("dll", "output")),
    ):
        cmd = sub.add_parser(name)
        for arg in args:
            cmd.add_argument(arg, type=Path)
        if name == "prepare":
            cmd.add_argument("--source-archive", type=Path)
            cmd.add_argument("--wrapper-archive", type=Path)
        if name == "probe":
            cmd.add_argument("--expected-sha256", required=True)
    a = p.parse_args()
    evidence = pinned_evidence(EVIDENCE.read_bytes())
    if a.command == "prepare":
        prepare(a.source.resolve(), a.wrapper.resolve(), a.root.resolve(),
                source_archive=a.source_archive, wrapper_archive=a.wrapper_archive)
    elif a.command == "extract":
        extract(a.wheel, a.output, evidence)
    elif a.command == "review":
        review(a.baseline, a.candidate, a.folder, evidence)
    else:
        lp_prepare.write_json(a.output, probe(a.dll, a.expected_sha256))


if __name__ == "__main__":
    main()
