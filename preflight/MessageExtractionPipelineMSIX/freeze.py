"""Dormant Windows x64 onedir diagnostic; never builds or signs an MSIX."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PIN = json.loads((HERE / "source_pin.json").read_text(encoding="utf-8"))
NAME = "MessageExtractionPipeline"
# Exact files used at runtime. The optional worker is DATA, not a second
# bundled interpreter or import of av/numpy/ML packages.
RESOURCES = (
    "app/templates/ai_settings.html",
    "app/templates/base.html",
    "app/templates/dashboard.html",
    "app/templates/detail.html",
    "app/templates/error.html",
    "app/templates/flow.html",
    "app/templates/inference_pause.html",
    "app/templates/reviews.html",
    "app/templates/status.html",
    "app/static/panel.css",
    "app/static/panel.js",
    "app/audio_worker.py",
    "config/mapping.json",
    "LICENSE",
)
HIDDEN_IMPORTS = (
    "logging.handlers",
    "uvicorn.logging",
    "uvicorn.loops.auto",
    "uvicorn.loops.asyncio",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.lifespan.on",
    "uvicorn.lifespan.off",
)


def git(source: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(source), *args], encoding="utf-8"
    ).strip()


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_source(source: Path, pin=PIN) -> dict[str, str]:
    if Path(git(source, "rev-parse", "--show-toplevel")).resolve() != source.resolve():
        raise ValueError("Source must be the root of a dedicated Git checkout")
    if git(source, "rev-parse", "HEAD") != pin["commit"]:
        raise ValueError("Source commit differs from diagnostic pin")
    if git(source, "rev-parse", "HEAD^{tree}") != pin["tree"]:
        raise ValueError("Source tree differs from diagnostic pin")
    # Reject even ignored build outputs, virtual environments and local .env
    # files; build output and Python environment must live outside this tree.
    if git(source, "status", "--porcelain", "--untracked-files=all", "--ignored"):
        raise ValueError("Source checkout is not pristine (including ignored files)")
    tracked = set(git(source, "ls-files", "app/templates", "app/static").splitlines())
    expected = {p for p in RESOURCES if p.startswith(("app/templates/", "app/static/"))}
    if tracked != expected:
        raise ValueError("Panel resources changed; review list and destinations")
    for relative in (*RESOURCES, "requirements.txt", "constraints.txt", "scripts/desktop.py"):
        path = source / relative
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Missing or nonregular input: {relative}")
        if git(source, "hash-object", "--no-filters", relative) != git(
            source, "rev-parse", f"HEAD:{relative}"
        ):
            raise ValueError(f"Input bytes differ from Git: {relative}")
    return {relative: sha256(source / relative) for relative in RESOURCES}


def build_command(source: Path, output: Path) -> list[str]:
    command = [
        sys.executable, "-m", "PyInstaller", "--onedir", "--windowed",
        "--noupx", "--name", NAME, "--paths", str(source),
        "--distpath", str(output / "dist"), "--workpath", str(output / "work"),
        "--specpath", str(output / "spec"), "--contents-directory", "_internal",
        "--collect-data", "tzdata", "--collect-submodules", "tzdata",
    ]
    for module in HIDDEN_IMPORTS:
        command.extend(["--hidden-import", module])
    for relative in RESOURCES:
        # PyInstaller's platform-independent source:destination form.
        destination = Path(relative).parent.as_posix()
        if relative == "LICENSE":
            destination = "licenses/upstream"
        command.extend(["--add-data", f"{source / relative}:{destination}"])
    return [*command, str(HERE / "launcher.py")]


def verify_layout(bundle: Path, hashes: dict[str, str]) -> None:
    if not (bundle / f"{NAME}.exe").is_file():
        raise ValueError("Missing frozen executable")
    for relative, expected in hashes.items():
        dest = "licenses/upstream/LICENSE" if relative == "LICENSE" else relative
        if sha256(bundle / "_internal" / dest) != expected:
            raise ValueError(f"Frozen resource bytes differ: {relative}")


def validate_output(source: Path, output: Path) -> None:
    if output.exists():
        raise ValueError("Output directory must not already exist")
    if source == output or source in output.parents or output in source.parents:
        raise ValueError("Output and source must not overlap")


def require_windows() -> None:
    if (
        sys.platform != "win32" or platform.machine().lower() not in ("amd64", "x86_64")
        or struct.calcsize("P") != 8 or platform.python_implementation() != "CPython"
        or platform.python_version() != PIN["python"]
    ):
        raise ValueError(f"Requires Windows x64 CPython {PIN['python']}")
    if sys.prefix == sys.base_prefix:
        raise ValueError("Build requires an isolated virtual environment")
    if importlib.metadata.version("PyInstaller") != PIN["freezer"]:
        raise ValueError("Freezer version differs from pin")
    subprocess.run([sys.executable, "-m", "pip", "check"], check=True)


def normalized_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def lock_versions(lock: Path) -> dict[str, str]:
    """Accept the existing wheelhouse recorder's exact hashed lock format."""
    versions: dict[str, str] = {}
    pattern = re.compile(r"([a-z0-9][a-z0-9-]*)==([0-9][A-Za-z0-9.!+_-]*) --hash=sha256:[0-9a-f]{64}")
    for line in lock.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        match = pattern.fullmatch(line)
        if not match or match[1] in versions:
            raise ValueError("Invalid or duplicate wheel lock entry")
        versions[match[1]] = match[2]
    if not versions:
        raise ValueError("Empty wheel lock")
    return versions


def verify_installed(lock: Path, installed: list[tuple[str, str]]) -> None:
    expected = lock_versions(lock)
    actual: dict[str, str] = {}
    for name, version in installed:
        name = normalized_name(name)
        if name in actual:
            raise ValueError("Duplicate installed distribution")
        actual[name] = version
    # Fresh CPython 3.12 venv has only pip as bootstrap. Do not silently
    # accept arbitrary dev, audio or model packages in the build environment.
    if "pip" not in expected:
        actual.pop("pip", None)
    if actual != expected:
        raise ValueError("Installed distributions differ from the hashed wheel lock")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "freeze"))
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--lock", type=Path, help="Required for freeze: recorded hashed wheel lock")
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    validate_output(source, output)
    hashes = verify_source(source)
    command = build_command(source, output)
    plan = {
        "pin": PIN,
        "resources_sha256": hashes,
        "dependency_inputs_sha256": {
            name: sha256(source / name) for name in ("requirements.txt", "constraints.txt")
        },
        "launcher_sha256": sha256(HERE / "launcher.py"),
        "freeze_recipe_sha256": sha256(Path(__file__)),
        "command": command,
    }
    if args.action == "plan":
        print(json.dumps(plan, indent=2))
        return
    if args.lock is None:
        parser.error("--lock is required for freeze")
    require_windows()
    versions = sorted(
        (d.metadata["Name"], d.version) for d in importlib.metadata.distributions()
    )
    verify_installed(args.lock, versions)
    plan["wheel_lock_sha256"] = sha256(args.lock)
    output.mkdir()
    (output / "spec").mkdir()
    env = dict(os.environ, PYINSTALLER_CONFIG_DIR=str(output / "pyinstaller-cache"))
    # Evidence is private; never publish the executable or intermediate files.
    (output / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    (output / "installed-versions.json").write_text(
        json.dumps(versions, indent=2), encoding="utf-8"
    )
    subprocess.run(command, cwd=output, env=env, check=True)
    bundle = output / "dist" / NAME
    verify_layout(bundle, hashes)
    inventory = {p.relative_to(bundle).as_posix(): sha256(p)
                 for p in sorted(bundle.rglob("*")) if p.is_file()}
    (output / "frozen-sha256.json").write_text(
        json.dumps(inventory, indent=2), encoding="utf-8"
    )
    print("Diagnostic frozen layout checked; no MSIX, installation or legal clearance.")


if __name__ == "__main__":
    main()
