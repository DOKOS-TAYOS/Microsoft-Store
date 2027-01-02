"""Recover only the missing shared recipient asset; preserve step88 successes."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import zipfile

from prepare_recipient_assets_step87 import (
    check_text, file_sha, git, git_archive_exact, git_args, git_env, git_text,
    link, load_plan, require, safe_path, selected_file, write_zip,
)

OLD_INDEX_SHA = "8b706c917819d31389f48999e40748c6a3ef54f8648e92018c8bba9b12078882"
OLD_ASSETS = {
    "tne_notices": ("tne-1.2.0.0-notices.zip", 289820,
                    "7fe15dfaa3aa7375983eac03f7f2fcd5fd825644af0ccea5ed20713e01e5f17e"),
    "transtools_notices": ("transtools-1.0.0.0-notices.zip", 651952,
                           "e6dfec19fa782d187c09b7e1bf9c3232fc254077d72d0855c4308f6a67fb68f4"),
    "transtools_sources": ("transtools-1.0.0.0-rebuild-source-materials.zip", 28719837,
                           "a6be9dc9cd195e49bad55e9e83f129f89c3548461dd82afd18a881f313ce5f13"),
}
ALLOWED_REMOTES = {
    "https://github.com/mingw-w64/mingw-w64",
    "https://github.com/r-windows/rtools-ucrt",
}


def inspect_tree(root, spec):
    """Report exact missing blob OIDs without lazy fetch or checkout."""
    commit = spec["commit"]
    require(git(root, "rev-parse", commit + "^{tree}").decode().strip()
            == spec["root_tree"], "Pinned Git root differs")
    tree = (git(root, "rev-parse", commit + ":" + spec["subtree"]).decode().strip()
            if spec["subtree"] else spec["root_tree"])
    entries = {}
    for line in git(root, "ls-tree", "-r", "-z", "--full-tree", tree).split(b"\x00"):
        if not line:
            continue
        header, name = line.split(b"\t", 1)
        mode, kind, oid = header.decode("ascii").split()
        require(kind == "blob" and mode in ("100644", "100755", "120000")
                and re.fullmatch(r"[a-f0-9]{40}", oid), "Unexpected Git member")
        entries.setdefault(oid, []).append(name.decode("utf-8"))
    require(entries, "Empty source roster")
    oids = sorted(entries)
    reply = subprocess.run(git_args(root, "cat-file", "--batch-check=%(objectname) %(objecttype)"),
                           env=git_env(), input=("\n".join(oids) + "\n").encode("ascii"),
                           stdout=subprocess.PIPE, check=True).stdout.decode("ascii").splitlines()
    require(len(reply) == len(oids), "Git batch-check roster differs")
    missing = []
    for oid, line in zip(oids, reply, strict=True):
        if line == oid + " missing":
            missing.append({"oid":oid, "paths":entries[oid]})
        else:
            require(line == oid + " blob", "Unexpected Git object type")
    return {"tree":tree, "unique_blobs":len(oids), "missing":missing}


def recover_snapshot(target, spec):
    """One bounded, full-tree fetch of the exact pinned commit into a NEW bare repo."""
    url = spec["source_url"]
    commit = spec["commit"]
    require(url in ALLOWED_REMOTES and re.fullmatch(r"[a-f0-9]{40}", commit),
            "Unreviewed source remote or commit")
    require(not target.exists(), "Recovery repository already exists")
    subprocess.run(["git","init","--bare","--quiet",str(target)], env=git_env(),
                   check=True)
    subprocess.run(
        git_args(target, "-c", "http.sslVerify=true", "-c", "http.followRedirects=false",
                 "-c", "protocol.file.allow=never", "-c", "fetch.fsckObjects=true",
                 "-c", "transfer.fsckObjects=true", "fetch", "--no-tags",
                 "--no-recurse-submodules", "--depth=1", url + ".git", commit),
        env=git_env(), check=True, timeout=600,
    )
    require(git(target, "rev-parse", "FETCH_HEAD").decode().strip() == commit,
            "Fetched commit identity differs")
    require(git(target, "rev-parse", commit + "^{tree}").decode().strip()
            == spec["root_tree"], "Fetched Git root differs")


def verify_previous(folder):
    index_path = folder / "private-asset-index.json"
    require(file_sha(index_path) == OLD_INDEX_SHA, "Original step88 index differs")
    index = json.loads(index_path.read_bytes())
    require(index["status"]["shared"]["status"] == "STOP", "Unexpected shared state")
    for key, (name, size, digest) in OLD_ASSETS.items():
        path = folder / name
        require(not link(path) and path.stat().st_size == size and file_sha(path) == digest
                and index["status"][key] == "PASS", "Previous asset differs: " + name)
        row = index["assets"][key]
        require((row["file"],row["bytes"],row["sha256"]) == (name,size,digest),
                "Previous index binding differs")
    return index


def resume(hub, store, old, out, allow_fetch):
    plan = load_plan(hub)
    old_index = verify_previous(old)
    require(not out.exists() and not link(out) and out.parent.is_dir()
            and out.is_relative_to(store) and not out.is_relative_to(hub),
            "Use a fresh private output under StoreBuild")
    out.mkdir()
    report = {"scope":"Shared source asset only; no publication or legal approval",
              "previous_assets":"PASS unchanged", "trees":[], "status":"STOP"}
    def save():
        (out/"shared-recovery-report.json").write_text(json.dumps(report,indent=2)+"\n",
                                                     encoding="utf-8",newline="\n")
    try:
        g = plan["shared"]
        selected = [(r,selected_file(store,r)) for r in g["files"]]
        for r,p in selected:
            if p.suffix in (".sh",".txt",".json",".patch"):
                check_text(p.read_bytes(),r["name"])
        guide = g["guide"]
        selected.append((guide,git_text(hub,guide["hub_path"],guide["sha256"],guide["bytes"])))
        arches = []
        recovered = {}
        # Keep new pinned Git source repos for retained evidence. Never modify originals.
        with tempfile.TemporaryDirectory(dir=out) as work:
            for spec in g["git_archives"]:
                root = store / safe_path(spec["input_repo"])
                require(root.is_dir() and not link(root),"Missing retained Git repository")
                info = inspect_tree(root,spec)
                row = {"name":spec["name"],"commit":spec["commit"],**info}
                report["trees"].append(row)
                save()
                use_spec = spec
                if info["missing"]:
                    require(allow_fetch,"Missing pinned blobs; fetch not authorized")
                    key = (spec["source_url"],spec["commit"])
                    if key not in recovered:
                        target = out / ("source-" + spec["commit"] + ".git")
                        recover_snapshot(target,spec)
                        recovered[key] = target
                    target = recovered[key]
                    restored = inspect_tree(target,spec)
                    require(restored["tree"] == info["tree"] and not restored["missing"],
                            "Pinned source still incomplete after single fetch")
                    row["recovered"] = True
                    use_spec = {**spec,"input_repo":target.relative_to(store).as_posix()}
                else:
                    row["recovered"] = False
                path = Path(work)/PurePosixPath(spec["name"]).name
                asset_row = git_archive_exact(store,use_spec,path)
                arches.append(asset_row)
                selected.append((asset_row,path))
                row["archive"] = asset_row
                save()
            asset = write_zip(out/g["asset_name"],selected)
            asset["git_source_archives"] = arches
        verify_previous(old)
        old_index["assets"]["shared"] = asset
        old_index["status"]["shared"] = "PASS"
        (out/"complete-asset-index.json").write_text(json.dumps(old_index,indent=2)+"\n",
                                                    encoding="utf-8",newline="\n")
        report.update(status="PASS",shared_asset=asset,
                      combined_index_sha256=file_sha(out/"complete-asset-index.json"))
    except Exception as exc:
        report["reason"] = str(exc)
        raise
    finally:
        save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("hub","store-root","previous","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--allow-pinned-source-fetch",action="store_true")
    args = parser.parse_args()
    resume(args.hub.resolve(strict=True),args.store_root.resolve(strict=True),
           args.previous.resolve(strict=True),args.output.absolute(),
           args.allow_pinned_source_fetch)


if __name__ == "__main__":
    main()
