"""Package-free validation of a materialized RL/DL Store source recipe."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import tomllib
from cp314_pack_only import validate_manifest
from materialize_integrated_source import APPS, git

ROOT = Path(__file__).resolve().parent
LOCK_SHA = {
    "rl": "b56a5bcf85122a098a527b75dc10bac0683211f04d4a9f1e10b691be42d1c989",
    "dl": "54cc9ef72de7189d62fd45232c7379bd8f76a5759ae180c43c9e83d70d11ed98",
    "tools": "071e94a06114d7e722b728c71c9704a6ebc26cd8ac9196facba660e537f649cf",
}


def name(requirement: str) -> str:
    matched = re.match(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", requirement)
    if matched is None:
        raise ValueError(f"Unexpected dependency declaration: {requirement}")
    return re.sub(r"[-_.]+", "-", matched.group()).lower()


def lock_names(group: str) -> set[str]:
    path = ROOT / f"{group}-evidence/requirements.lock.txt"
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != LOCK_SHA[group]:
        raise ValueError("Lock bytes changed; re-review inputs")
    return {
        name(line)
        for line in data.decode().splitlines()
        if line and not line.startswith("#")
    }


def check_source(app: str, checkout: Path) -> dict:
    spec = json.loads((ROOT / "integrated" / APPS[app] / "source.json").read_bytes())
    if git(checkout, "rev-parse", "HEAD") != spec["commit"]:
        raise ValueError("Source commit mismatch")
    changed = set(
        git(checkout, "diff", "--cached", "--name-only", "-z").rstrip("\0").split("\0")
    )
    if changed != set(spec["expected_blobs"]):
        raise ValueError("Unexpected adapted paths")
    if git(checkout, "diff", "--name-only"):
        raise ValueError("Unexpected unstaged source edits")
    for path, digest in spec["expected_blobs"].items():
        if git(checkout, "hash-object", "--no-filters", path) != digest:
            raise ValueError(f"Source bytes changed: {path}")
    for path, digest in (spec["project_notice_sha256"] | spec["asset_sha256"]).items():
        if hashlib.sha256((checkout / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Notice or artwork changed: {path}")
    original = tomllib.loads(git(checkout, "show", "HEAD:pyproject.toml"))
    metadata = tomllib.loads((checkout / "pyproject.toml").read_text(encoding="utf-8"))
    canonical = original["project"]
    project = metadata["project"]
    if (
        project["requires-python"] != canonical["requires-python"]
        or canonical["version"] != spec["source_version"]
        or project["version"] != canonical["version"]
    ):
        raise ValueError("Unexpected source compatibility or Store version")
    identity = json.loads((checkout / "packaging/store_identity.json").read_bytes())
    if app == "dl":
        if (
            project["version"] != "1.1.0"
            or identity.get("store_version") != "1.1.1"
            or spec["proposed_store_version"] != "1.1.1.0"
        ):
            raise ValueError("Unexpected reviewed DL Store-only version")
    elif (
        "store_version" in identity
        or project["version"] + ".0" != spec["proposed_store_version"]
    ):
        raise ValueError("Unexpected Store version override")
    roots = set(project["dependencies"])
    old_roots = set(canonical["dependencies"])
    if app == "rl":
        expected = {item for item in old_roots if name(item) != "streamlit"}
        if (
            roots != expected
            or "regressionlab-streamlit" not in canonical["scripts"]
            or "regressionlab-streamlit" in project["scripts"]
            or not any(
                name(item) == "streamlit"
                for item in project["optional-dependencies"]["dev"]
            )
        ):
            raise ValueError("Unexpected web/desktop source separation")
    elif roots != old_roots:
        raise ValueError("Unexpected change to canonical desktop roots")
    if not {name(r) for r in roots} <= lock_names(app):
        raise ValueError("Missing runtime root in locked wheel inputs")
    if not {name(r) for r in metadata["build-system"]["requires"]} <= lock_names(
        "tools"
    ):
        raise ValueError("Missing build backend in locked tools")
    return spec


def check_metadata_and_freeze_plan(app: str, checkout: Path, spec: dict) -> None:
    script = checkout / "scripts/build_store.py"
    module_spec = importlib.util.spec_from_file_location("store_recipe", script)
    if module_spec is None or module_spec.loader is None:
        raise ValueError("Could not import the reviewed recipe")
    builder = importlib.util.module_from_spec(module_spec)
    old = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        module_spec.loader.exec_module(builder)
    finally:
        sys.dont_write_bytecode = old
    identity = json.loads((checkout / "packaging/store_identity.json").read_bytes())
    version = spec["source_version"]
    if app == "dl":
        version = builder.selected_store_version(version, identity)
    if builder.package_version(version) != spec["proposed_store_version"]:
        raise ValueError("Builder version does not match the reviewed pin")
    with tempfile.TemporaryDirectory(prefix="store-source-metadata-") as tmp:
        path = Path(tmp)
        for route, vclibs in (("app-local", None), ("vclibs", "14.0.33728.0")):
            xml = path / f"{route}.xml"
            builder.write_stage_manifest(xml, identity, version, vclibs)
            validate_manifest(
                xml.read_bytes(), app, spec["proposed_store_version"], route
            )
        invalid = path / "invalid.xml"
        try:
            builder.write_stage_manifest(invalid, identity, version, "1.0")
        except ValueError:
            pass
        else:
            raise ValueError("Invalid framework version unexpectedly accepted")
        if invalid.exists():
            raise ValueError("Invalid framework input wrote metadata")

        if app == "dl":
            stage = path / "synthetic-stage"
            stage.mkdir()
            (stage / "DifferentialLab.exe").touch()
            attribution = stage / "licenses/native/OpenBLAS/ATTRIBUTION.json"
            attribution.parent.mkdir(parents=True)
            attribution.touch()
            with (
                patch.dict(os.environ, {"STORE_CP314_CONSTRUCTION_AUTHORIZED": "1"}),
                patch.object(
                    sys, "argv", [str(script), "--stage-metadata", str(stage)]
                ),
                patch.object(sys, "platform", "win32"),
                patch.object(
                    sys,
                    "version_info",
                    type("Version", (tuple,), {"releaselevel": "final"})((3, 14, 11)),
                ),
                patch.object(builder.platform, "machine", return_value="AMD64"),
                patch.object(
                    builder.platform, "python_implementation", return_value="CPython"
                ),
                patch.object(builder.sysconfig, "get_config_var", return_value=0),
                patch.object(builder, "make_assets") as assets,
                patch.object(builder, "freeze") as freeze,
                patch.object(builder.subprocess, "run") as run,
                contextlib.redirect_stdout(io.StringIO()),
            ):
                builder.main()
                assets.assert_called_once()
                freeze.assert_not_called()
                run.assert_not_called()
            validate_manifest(
                (stage / "AppxManifest.xml").read_bytes(),
                app,
                spec["proposed_store_version"],
                "app-local",
            )

        # Mock subprocess and file existence. No freezer, SDK, exe or MSIX
        # is invoked or generated. Inspect the actual command construction.
        with (
            patch.object(builder.subprocess, "run") as run,
            patch.object(builder, "copy_notices") as copy,
            patch.object(Path, "is_file", return_value=True),
        ):
            builder.freeze(path, path / "not-created")
            run.assert_called_once()
            copy.assert_called_once()
            cmd = run.call_args.args[0]
            excluded = {
                cmd[i + 1] for i, value in enumerate(cmd) if value == "--exclude-module"
            }
            expected = {"sqlite3", "_sqlite3", "PIL.ImageMath", "PIL._imagingmath"}
            if app == "rl":
                expected |= {"streamlit", "streamlit_app"}
            if (
                excluded != expected
                or cmd[1:3] != ["-m", "PyInstaller"]
                or "--onedir" not in cmd
                or "--noupx" not in cmd
            ):
                raise ValueError("Unexpected freeze plan")
        if (path / "not-created").exists():
            raise ValueError("Mocked freeze produced output")

    # Test the authorization default without running actual build steps.
    with (
        patch.dict(os.environ, {"STORE_CP314_CONSTRUCTION_AUTHORIZED": "0"}),
        patch.object(sys, "argv", [str(script), "--freeze-only"]),
        patch.object(builder, "freeze") as freeze,
        patch.object(builder, "make_assets") as assets,
        patch.object(builder.subprocess, "run") as run,
        contextlib.redirect_stderr(io.StringIO()),
    ):
        try:
            builder.main()
        except SystemExit as exc:
            if exc.code != 2:
                raise
        else:
            raise ValueError("Missing construction authorization refusal")
        freeze.assert_not_called()
        assets.assert_not_called()
        run.assert_not_called()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", choices=APPS, required=True)
    parser.add_argument("--source", type=Path, required=True)
    args = parser.parse_args()
    checkout = args.source.resolve()
    spec = check_source(args.app, checkout)
    check_metadata_and_freeze_plan(args.app, checkout, spec)
    print(
        f"PASS {APPS[args.app]}: exact source, notice/artwork, lock roots, manifest routes, mocked freeze plan and authorization refusal. No build."
    )


if __name__ == "__main__":
    main()
