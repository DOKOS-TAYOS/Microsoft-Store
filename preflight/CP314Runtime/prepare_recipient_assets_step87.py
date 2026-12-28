"""Stage exact private source/notice ZIP assets; no release or rights approval."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import posixpath
import subprocess
import tarfile
import tempfile
import zipfile

from assemble_tne import link
from collect_tne_notices import git_text
from derive_tne import file_sha, require, safe_path, sha
from prepare_tt_exact_source_archives import git, git_args, git_env, git_blob, read_blob

PLAN = "docs/evidence/tne-tt-step87-recipient-assets-plan.json"
PLAN_SHA = "c5859d378548ab7a56a426f8a78de41d93ac41fdc0416ce0359e80a54f78b5df"
ROOT_MARKERS = (b"users/aleja/", b"users\\aleja\\", b"appdata/local/storebuild",
                b"appdata\\local\\storebuild")
KEY_MARKERS = (b"-----begin private key-----", b"-----begin rsa private key-----")


def load_plan(hub):
    raw = (hub / PLAN).read_bytes().replace(b"\r\n", b"\n")
    require(sha(raw) == PLAN_SHA, "Unreviewed recipient-assets plan")
    return json.loads(raw)


def selected_file(root, spec):
    p = root / safe_path(spec["input"])
    require(p.is_file() and all(not link(a) for a in (p, *p.parents)
                                if a.is_relative_to(root)), "Missing or linked retained input: " + spec["name"])
    require(("bytes" not in spec or p.stat().st_size == spec["bytes"])
            and file_sha(p) == spec["sha256"], "Retained identity differs: " + spec["name"])
    return p


def check_text(data, name):
    low = data.lower()
    require(not any(x in low for x in ROOT_MARKERS + KEY_MARKERS),
            "Private marker in selected text: " + name)


def git_archive_exact(store, spec, out):
    """Preserve exact public Git trees, including safe source symlinks."""
    root = store / safe_path(spec["input_repo"])
    require(root.is_dir() and not link(root), "Missing selected Git repository")
    commit = spec["commit"]
    require(git(root, "rev-parse", commit + "^{tree}").decode().strip()
            == spec["root_tree"], "Pinned Git root differs")
    tree = (git(root, "rev-parse", commit + ":" + spec["subtree"]).decode().strip()
            if spec["subtree"] else spec["root_tree"])
    entries = []
    for line in git(root, "ls-tree", "-r", "-z", "--full-tree", tree).split(b"\x00"):
        if not line:
            continue
        header, name = line.split(b"\t", 1)
        mode, kind, oid = header.decode("ascii").split()
        name = name.decode("utf-8")
        p = PurePosixPath(name)
        require(name == p.as_posix() and not p.is_absolute() and p.parts
                and all(part not in (".", "..") and part.casefold() != ".git"
                        and not any(ord(ch) < 32 or ch == "\\" for ch in part)
                        for part in p.parts),
                "Unsafe tracked source path")
        require(kind == "blob" and mode in ("100644", "100755", "120000"),
                "Unexpected source member mode or submodule")
        require(p.suffix.casefold() not in
                {".exe", ".dll", ".obj", ".lib", ".a", ".pyd", ".whl", ".msix"},
                "Compiled input in selected source tree: " + name)
        entries.append((name, oid, mode))
    entries.sort()
    require(entries and len({x[0] for x in entries}) == len(entries), "Bad source roster")
    total = 0
    with subprocess.Popen(git_args(root, "cat-file", "--batch"), env=git_env(),
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            with tarfile.open(out, "x:", format=tarfile.PAX_FORMAT) as tar:
                for i, (name, oid, mode) in enumerate(entries, 1):
                    data = read_blob(proc, oid)
                    info = tarfile.TarInfo(name)
                    info.mtime = 0
                    info.mode = int(mode, 8) & 0o777
                    if mode == "120000":
                        target = data.decode("utf-8")
                        normalized = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
                        require(not target.startswith("/") and "\\" not in target
                                and not any(ord(ch) < 32 or ch == ":" for ch in target)
                                and normalized != ".." and not normalized.startswith("../"),
                                "Source symlink leaves tree")
                        info.type = tarfile.SYMTYPE
                        info.linkname = target
                        tar.addfile(info)
                    else:
                        info.size = len(data)
                        total += len(data)
                        require(total <= 512 * 1024**2, "Unexpected source archive size")
                        tar.addfile(info, io.BytesIO(data))
                    if i % 2000 == 0:
                        print(f"{out.name}: {i}/{len(entries)} source members", flush=True)
            proc.stdin.close()
            require(not proc.stdout.read(1) and proc.wait() == 0, "Git batch failed")
        except BaseException:
            if proc.poll() is None:
                proc.kill()
            raise
    with tarfile.open(out, "r:") as tar:
        seen = 0
        for member in tar:
            require(seen < len(entries), "Unexpected TAR member")
            name, oid, mode = entries[seen]
            require(member.name == name and member.mode == int(mode, 8) & 0o777,
                    "TAR roster/mode differs")
            if mode == "120000":
                require(member.issym() and git_blob(member.linkname.encode()) == oid,
                        "Source symlink bytes differ")
            else:
                require(member.isfile(), "Nonregular source file")
                with tar.extractfile(member) as f:
                    require(git_blob(f.read()) == oid, "Source archive readback differs")
            seen += 1
        require(seen == len(entries), "Missing TAR member")
    return {"name": spec["name"], "bytes": out.stat().st_size, "sha256": file_sha(out),
            "source_commit": commit, "source_tree": tree, "source_url": spec["source_url"],
            "files": len(entries),
            "case_sensitive_extraction_required": len({n.casefold() for n,_,_ in entries}) != len(entries)}


def recipe_data(hub, store, plan, spec, archive_paths):
    """Select exact already retained recipe bytes; no new fetch or installation."""
    def match(b):
        return len(b) == spec["bytes"] and sha(b) == spec["sha256"] and git_blob(b) == spec["git_blob"]
    if spec["repository"] == "DOKOS-TAYOS/Microsoft-Store":
        local = hub / safe_path(spec["path"])
        if local.is_file():
            b = local.read_bytes()
            if match(b):
                return b
        try:
            b = subprocess.check_output(git_args(hub, "show", spec["commit"] + ":" + spec["path"]),
                                        env=git_env(), stderr=subprocess.DEVNULL)
            if match(b):
                return b
        except subprocess.CalledProcessError:
            pass
    root = store / plan["transtools"]["recipe_search_root"]
    basename = PurePosixPath(spec["path"]).name
    for p in root.rglob(basename):
        if p.is_file() and not link(p) and p.stat().st_size == spec["bytes"]:
            b = p.read_bytes()
            if match(b):
                return b
    for archive in archive_paths:
        with tarfile.open(archive, "r:*") as tar:
            for member in tar:
                if member.isfile() and PurePosixPath(member.name).name == basename and member.size == spec["bytes"]:
                    with tar.extractfile(member) as f:
                        b = f.read()
                    if match(b):
                        return b
    raise ValueError("Exact retained recipe unavailable: " + spec["name"])


def write_zip(path, selected):
    """Write bounded named inputs and independently verify member SHA-256."""
    expected = []
    require(len({x["name"].casefold() for x, _ in selected}) == len(selected),
            "Asset member collision")
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=6, allowZip64=True) as z:
        for spec, payload in sorted(selected, key=lambda x: x[0]["name"]):
            name = safe_path(spec["name"])
            size = 0
            h = hashlib.sha256()
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 28, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            source = io.BytesIO(payload) if isinstance(payload, bytes) else payload.open("rb")
            with source, z.open(info, "w", force_zip64=True) as dest:
                while data := source.read(1024 * 1024):
                    size += len(data)
                    h.update(data)
                    dest.write(data)
            require(h.hexdigest() == spec["sha256"]
                    and ("bytes" not in spec or size == spec["bytes"]), "Asset input changed")
            expected.append({"name": name, "bytes": size, "sha256": h.hexdigest()})
    with zipfile.ZipFile(path) as z:
        require(z.namelist() == [r["name"] for r in expected], "Written ZIP roster differs")
        for r in expected:
            with z.open(r["name"]) as f:
                require(z.getinfo(r["name"]).file_size == r["bytes"]
                        and hashlib.file_digest(f, "sha256").hexdigest() == r["sha256"],
                        "Written ZIP member differs")
    return {"file": path.name, "bytes": path.stat().st_size, "sha256": file_sha(path),
            "members": expected}


def verify_app(store, receipt, spec, out):
    root = store / safe_path(spec["payload_root_relative_path"])
    package = store / safe_path(spec["package_root_relative_path"])
    require(package.stat().st_size == spec["package_bytes"] and
            file_sha(package) == spec["package_sha256"], "Final unsigned package differs")
    with zipfile.ZipFile(receipt) as z:
        raw = z.read(spec["inventory_member"])
    require(sha(raw) == spec["inventory_sha256"], "Final inventory identity differs")
    roster = {r["path"]: r for r in json.loads(raw)}
    selected = []
    for r in spec["notice_rows"]:
        require(roster.get(r["path"]) == r, "Notice differs from final selected roster")
        p = root / safe_path(r["path"])
        require(p.is_file() and not any(link(q) for q in (p,*p.parents) if q.is_relative_to(root)),
                "Missing or linked notice")
        selected.append(({"name":r["path"], "bytes":r["bytes"], "sha256":r["sha256"]}, p))
    return write_zip(out / spec["notice_asset_name"], selected)


def prepare(hub, store, receipt, out):
    plan = load_plan(hub)
    require(file_sha(receipt) == plan["step85_receipt_sha256"], "Wrong final package receipt")
    require(not out.exists() and not link(out) and out.parent.is_dir()
            and out.is_relative_to(store) and not out.is_relative_to(hub),
            "Use a fresh private asset directory under StoreBuild")
    out.mkdir()
    status = {}
    assets = {}
    # Independent lanes: do not lose successful assets if another stops.
    for app, spec in plan["apps"].items():
        try:
            assets[app+"_notices"] = verify_app(store, receipt, spec, out)
            status[app+"_notices"] = "PASS"
        except Exception as exc:
            status[app+"_notices"] = {"status":"STOP", "reason":str(exc)}
    try:
        g = plan["shared"]
        selected = [(r, selected_file(store, r)) for r in g["files"]]
        for r,p in selected:
            if p.suffix in (".sh",".txt",".json",".patch"):
                check_text(p.read_bytes(),r["name"])
        guide = g["guide"]
        selected.append((guide,git_text(hub,guide["hub_path"],guide["sha256"],guide["bytes"])))
        with tempfile.TemporaryDirectory(dir=out) as work:
            archives = []
            for spec in g["git_archives"]:
                path = Path(work)/PurePosixPath(spec["name"]).name
                row = git_archive_exact(store,spec,path)
                selected.append((row,path))
                archives.append(row)
            assets["shared"] = write_zip(out / g["asset_name"],selected)
            assets["shared"]["git_source_archives"] = archives
        status["shared"] = "PASS"
    except Exception as exc:
        status["shared"] = {"status":"STOP", "reason":str(exc)}
    try:
        g = plan["transtools"]
        selected_file(store,g["private_verify_only_roster"])
        selected = [(r,selected_file(store,r)) for r in g["files"]]
        for r,p in selected:
            if p.suffix in (".py",".c",".h",".patch",".lock") or p.name == "inst-check-soxr-lsr":
                check_text(p.read_bytes(),r["name"])
        archives = sorted((p for _,p in selected if p.suffix==".tar" or p.name.endswith(".tar.gz")),
                          key=lambda p:p.stat().st_size)
        for r in g["recipe_texts"]:
            b = recipe_data(hub,store,plan,r,archives)
            check_text(b,r["name"])
            selected.append((r,b))
        guide = g["guide"]
        selected.append((guide,git_text(hub,guide["hub_path"],guide["sha256"],guide["bytes"])))
        assets["transtools_sources"] = write_zip(out/g["asset_name"],selected)
        status["transtools_sources"] = "PASS"
    except Exception as exc:
        status["transtools_sources"] = {"status":"STOP", "reason":str(exc)}
    result = {"scope":"Private source/notice assets; no publication, rights or access approval",
              "status":status,"assets":assets}
    # Successful manifest has no local paths; failure messages are retained privately.
    result["package_bindings"] = {
        a:{k:v for k,v in spec.items() if k in
           ("package_identity","version","store_id","package_sha256","package_bytes",
            "inventory_sha256","manifest_sha256","source_commit","source_repo","proposed_release_tag",
            "notice_asset_name")}
        for a,spec in plan["apps"].items()
    }
    result["shared_binding"]={k:plan["shared"][k] for k in ("asset_name","dll_sha256","proposed_release_tag")}
    result["limits"] = plan["limits"]
    (out/"private-asset-index.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(json.dumps({"status":status,"assets":{k:{n:v[n] for n in ("file","bytes","sha256")}
                     for k,v in assets.items()}},indent=2),flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("hub","store-root","receipt","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--confirm-private-assets",action="store_true")
    args = parser.parse_args()
    require(args.confirm_private_assets,"Explicit private asset preparation required")
    prepare(args.hub.resolve(strict=True),args.store_root.resolve(strict=True),
            args.receipt.resolve(strict=True),args.output.absolute())


if __name__ == "__main__":
    main()
