"""Prepare the two reviewed private TT build adapters, without running a build.

SoXR acquisition reuses exact retained local inputs, and downloads only missing
members using the original pinned HTTPS acquisition function. No raw mutation,
installation, compiler execution, staging, packaging or distribution.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import subprocess

SND_PATH = "preflight/TransToolsAudio/build_candidate.ps1"
SOXR_PATH = "preflight/TransToolsSoXR/run_diagnostic.py"
PROBE_PATH = "preflight/TransToolsSoXR/soxr_diagnostic.py"
SND_DERIVED = "5cb05cf0e902b219e24ee8b03bdb6888ab9c5163ddeb1ce93406e1bfa98ba485"
SOXR_DERIVED = "33a2b040da6b4719893c51a0a3d295ebf0d62745f4e99bcabbf4a8213a6b2a5d"
PROBE_SHA = "fb3cb0ab5b899ed618161fbcd0694b884ec70638df52f17e28cc6fb31e118db2"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def link(path):
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


def exact(path, row):
    return (path.is_file() and not link(path) and
            path.stat().st_size == row["bytes"] and file_sha(path) == row["sha256"])


def acquire_with_reuse(rows, dest, roots, download):
    """Retain the original validated acquisition roster; reject mismatched copies.

    The caller invokes the unmodified validate_manifest first. Missing members
    alone are passed to the original downloader, with its unchanged URL/size/
    digest/redirect checks. Return wholly rechecked rows in original order.
    """
    require(not dest.exists() and not link(dest), "Use fresh downloads directory")
    for root in roots:
        require(root.is_dir() and not link(root), "Invalid private reuse root")
    choices = {}
    seen = set()
    for row in rows:
        name = row["filename"]
        require(Path(name).name == name and "/" not in name and "\\" not in name
                and name.casefold() not in seen, "Unexpected input filename")
        seen.add(name.casefold())
        copies = [root / name for root in roots if (root / name).exists() or link(root / name)]
        require(all(exact(path, row) for path in copies), "Retained input differs: " + name)
        if copies:
            choices[name] = copies[0]
    missing = [row for row in rows if row["filename"] not in choices]
    # The original downloader creates dest, even for an empty roster.
    downloaded = download(missing, dest)
    require(dest.is_dir() and not link(dest), "Unexpected downloads root")
    expected = {r["filename"] for r in missing}
    require(len(downloaded) == len(expected) and
            {r["filename"] for r in downloaded} == expected,
            "Download receipt differs")
    for name, source in choices.items():
        with source.open("rb") as src, (dest / name).open("xb") as out:
            shutil.copyfileobj(src, out)
    require({p.name for p in dest.iterdir()} == seen_names(rows), "Unexpected download directory contents")
    require(all(exact(dest / r["filename"], r) for r in rows), "Retained/downloaded input differs")
    result = [{k: row[k] for k in ("filename", "bytes", "sha256", "groups")} for row in rows]
    return result, sorted(choices)


def seen_names(rows):
    return {r["filename"] for r in rows}


def derive_reuse_runner(base):
    """Apply only the local-reuse addition to the exact reviewed retained runner."""
    require(type(base) is bytes and sha(base) == SOXR_DERIVED,
            "Unreviewed retained SoXR runner")
    changes = (
        (b'    parser.add_argument("--root", type=Path, required=True)\n',
         b'    parser.add_argument("--root", type=Path, required=True)\n'
         b'    parser.add_argument("--reuse-root", type=Path, action="append", default=[])\n'),
        (b'    emit(evidence / "inputs-verified.json", acquire(rows, root / "downloads"))\n',
         b'    reuse = runpy.run_path(str(REPO / "preflight/CP314Runtime/prepare_tt_retained_recipes.py"))["acquire_with_reuse"]\n'
         b'    records, reused = reuse(rows, root / "downloads", args.reuse_root, acquire)\n'
         b'    emit(evidence / "inputs-verified.json", records)\n'
         b'    emit(evidence / "reused-inputs.json", {"reused": reused, "downloaded_count": len(records) - len(reused)})\n'),
    )
    for old, new in changes:
        require(base.count(old) == 1, "Unexpected retained SoXR runner structure")
        base = base.replace(old, new, 1)
    return base


def git_bytes(hub, path):
    return subprocess.check_output(["git", "-C", str(hub), "show", "HEAD:" + path])


def prepare(hub):
    require(not link(hub), "Unsafe checkout")
    hub = hub.resolve(strict=True)
    require(not subprocess.check_output(
        ["git", "-C", str(hub), "status", "--porcelain", "--untracked-files=all"]
    ).strip(), "Use a clean dedicated checkout")
    snd = runpy.run_path(str(hub / "release/TransTools/retained_sndfile_recipe.py"))
    soxr = runpy.run_path(str(hub / "release/TransTools/retained_soxr_recipe.py"))
    snd_data = snd["derive_retained_recipe"](git_bytes(hub, SND_PATH))
    soxr_data = soxr["derive_retained_recipe"](git_bytes(hub, SOXR_PATH))
    require(sha(snd_data) == SND_DERIVED and sha(soxr_data) == SOXR_DERIVED,
            "Retained adapter output differs")
    # The retained runner independently checks the working-tree probe bytes.
    require(sha(git_bytes(hub, PROBE_PATH)) == PROBE_SHA and
            file_sha(hub / PROBE_PATH) == PROBE_SHA,
            "Use exact LF probe bytes in the dedicated checkout")
    reuse_data = derive_reuse_runner(soxr_data)
    outputs = {
        "preflight/TransToolsAudio/build_candidate.retained.ps1": snd_data,
        "preflight/TransToolsSoXR/run_diagnostic.retained.py": reuse_data,
    }
    for path in outputs:
        f = hub / path
        require(not f.exists() and not link(f) and not link(f.parent), "Output already exists or unsafe")
    for path, data in outputs.items():
        with (hub / path).open("xb") as stream:
            stream.write(data)
    return {"scope": "Private recipe preparation only; no build or distribution.",
            "sndfile_reference_sha256": SND_DERIVED,
            "soxr_retained_before_reuse_sha256": SOXR_DERIVED,
            "outputs": [{"path": p, "bytes": len(b), "sha256": sha(b)} for p, b in outputs.items()]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hub", type=Path, required=True)
    parser.add_argument("--confirm-private-recipe-preparation", action="store_true")
    args = parser.parse_args()
    require(args.confirm_private_recipe_preparation, "Explicit private preparation required")
    print(json.dumps(prepare(args.hub), indent=2))


if __name__ == "__main__":
    main()
