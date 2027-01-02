"""Prepare/freeze an explicitly reviewed private MEP candidate, not an MSIX."""

from __future__ import annotations

import argparse
import ast
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys
import sysconfig

import freeze
from verify_install_report import verify_report

RECORDER_DIR = freeze.HERE.parent / "TransToolsMSIX"
sys.path.insert(0, str(RECORDER_DIR))
try:
    import record_wheelhouse
finally:
    sys.path.pop(0)

REPOSITORY = freeze.PIN["repository"]
DISTRIBUTION_PROFILE = "keyless-local"
STORE_LAUNCHER = freeze.HERE / "store_launcher.py"
PIN_FIELDS = {
    "repository", "commit", "tree", "review", "purpose", "python",
    "python_installer_sha256", "freezer", "exclude_setuptools", "distribution_profile",
}


def load_pin(path: Path) -> dict:
    def unique_fields(pairs: list[tuple[str, object]]) -> dict:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate pin field: {key}")
            result[key] = value
        return result

    pin = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    if not isinstance(pin, dict) or set(pin) != PIN_FIELDS:
        raise ValueError("Candidate pin must contain exactly the documented fields")
    if any(not isinstance(pin[key], str) for key in PIN_FIELDS - {"exclude_setuptools"}):
        raise ValueError("Candidate pin fields must be strings except exclude_setuptools")
    if type(pin["exclude_setuptools"]) is not bool:
        raise ValueError("exclude_setuptools must be an explicit boolean")
    if pin["repository"] != REPOSITORY or pin["purpose"] != "private release candidate":
        raise ValueError("Expected the canonical MEP repository and private candidate purpose")
    if pin["distribution_profile"] != DISTRIBUTION_PROFILE:
        raise ValueError("This Store candidate requires the reviewed keyless-local distribution profile")
    if any(not re.fullmatch(r"[0-9a-f]{40}", pin[key]) for key in ("commit", "tree")):
        raise ValueError("Candidate commit and tree must be full Git object identifiers")
    if pin["commit"] == freeze.PIN["commit"]:
        raise ValueError("Historical unmerged diagnostic commit is not a candidate pin")
    if not re.fullmatch(r"https://github\.com/DOKOS-TAYOS/message-extraction-pipeline/"
                        r"(?:pull/[1-9][0-9]*|commit/[0-9a-f]{40})", pin["review"]):
        raise ValueError("Expected a canonical upstream review URL")
    if not re.fullmatch(r"3\.14\.[0-9]+", pin["python"]):
        raise ValueError("Review the runtime before changing the regular CPython 3.14 line")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", pin["freezer"]):
        raise ValueError("Expected an exact stable freezer version")
    if not re.fullmatch(r"[0-9a-f]{64}", pin["python_installer_sha256"]):
        raise ValueError("Expected the reviewed official installer SHA-256")
    return pin


def verify_integrated_source(source: Path, pin: dict) -> dict[str, str]:
    try:
        hashes = freeze.verify_source(source, pin)
    except ValueError as exc:
        raise ValueError(str(exc).replace("diagnostic pin", "candidate pin")) from exc
    if freeze.git(source, "config", "--get", "remote.origin.url") != REPOSITORY:
        raise ValueError("Expected the canonical source origin")
    result = subprocess.run(
        ["git", "-C", str(source), "merge-base", "--is-ancestor", pin["commit"],
         "refs/remotes/origin/main"], capture_output=True, check=False,
    )
    if result.returncode:
        raise ValueError("Candidate is not proven integrated in locally fetched origin/main; "
                         "fetch the real default branch and necessary ancestry")
    verify_profile_entrypoint(source / "scripts" / "desktop.py")
    return hashes


def verify_profile_entrypoint(path: Path) -> None:
    # Parse, never import or execute the pinned application during planning.
    # A compatible signature is necessary, not proof of actual enforcement.
    functions = [node for node in ast.parse(path.read_bytes()).body
                 if isinstance(node, ast.FunctionDef) and node.name == "main"]
    if len(functions) == 1:
        args = functions[0].args
        for param, default in zip(args.kwonlyargs, args.kw_defaults):
            if (param.arg == "local_only" and isinstance(default, ast.Constant)
                    and default.value is False):
                return
    raise ValueError("Pinned source lacks the reviewed optional main(*, local_only=False) entrypoint")


def verify_installer(installer: Path, pin: dict) -> None:
    expected_name = f"python-{pin['python']}-amd64.exe"
    if (installer.name != expected_name or not installer.is_file()
            or installer.is_symlink()):
        raise ValueError(f"Expected the retained regular x64 installer {expected_name}")
    if freeze.sha256(installer) != pin["python_installer_sha256"]:
        raise ValueError("Python installer SHA-256 differs from reviewed pin")


def verify_wheelhouse(wheelhouse: Path, lock: Path, source: Path, pin: dict) -> dict:
    # Reuse the hub's wheel recorder and compare the lock to the retained bytes,
    # rather than trusting package names, metadata or a version-only lock alone.
    recorded_lock, inventory = record_wheelhouse.record(wheelhouse, source / "requirements.txt")
    if lock.read_bytes() != recorded_lock.encode("utf-8"):
        raise ValueError("Retained wheelhouse does not reproduce the exact recorded lock")
    versions = freeze.lock_versions(lock)
    if versions.get("pyinstaller") != pin["freezer"]:
        raise ValueError("Wheel lock does not contain the exact reviewed freezer")
    return inventory


def require_windows(pin: dict) -> None:
    if (sys.platform != "win32" or platform.machine().lower() not in ("amd64", "x86_64")
            or struct.calcsize("P") != 8 or platform.python_implementation() != "CPython"
            or platform.python_version() != pin["python"]
            or sysconfig.get_config_var("Py_GIL_DISABLED")):
        raise ValueError(f"Requires regular Windows x64 CPython {pin['python']}")
    if sys.prefix == sys.base_prefix:
        raise ValueError("Build requires an isolated virtual environment")
    if importlib.metadata.version("PyInstaller") != pin["freezer"]:
        raise ValueError("Freezer version differs from candidate pin")
    subprocess.run([sys.executable, "-m", "pip", "check"], check=True, stdout=sys.stderr)


def candidate_command(source: Path, output: Path, pin: dict) -> list[str]:
    command = freeze.build_command(source, output)
    command[-1] = str(STORE_LAUNCHER)
    if pin["exclude_setuptools"]:
        # An explicit candidate experiment, not evidence that setuptools is
        # unnecessary. Require real frozen tests and archive review afterwards.
        command[-1:-1] = ["--exclude-module", "setuptools"]
    return command


def prepare(source: Path, output: Path, pin_path: Path, installer: Path,
            wheelhouse: Path, lock: Path) -> tuple[dict, dict]:
    for path in (source, wheelhouse, freeze.HERE.parent.parent):
        freeze.validate_output(path.resolve(), output)
    pin = load_pin(pin_path)
    resources = verify_integrated_source(source, pin)
    verify_installer(installer, pin)
    wheels = verify_wheelhouse(wheelhouse, lock, source, pin)
    plan = {
        "scope": "private candidate preparation only; no rights, MSIX or release approval",
        "pin": pin,
        "distribution_profile": DISTRIBUTION_PROFILE,
        "pin_sha256": freeze.sha256(pin_path),
        "resources_sha256": resources,
        "dependency_inputs_sha256": {
            name: freeze.sha256(source / name) for name in ("requirements.txt", "constraints.txt")
        },
        "wheel_lock_sha256": freeze.sha256(lock),
        "recipe_sha256": {
            path.name: freeze.sha256(path) for path in (
                Path(__file__), freeze.HERE / "freeze.py", STORE_LAUNCHER,
                RECORDER_DIR / "record_wheelhouse.py", freeze.HERE / "verify_install_report.py",
            )
        },
        "command": candidate_command(source, output, pin),
    }
    return plan, wheels


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "verify-install", "freeze"))
    for name in ("source", "output", "pin", "installer", "wheelhouse", "lock"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--install-report", type=Path)
    parser.add_argument("--install-report-sha256")
    args = parser.parse_args()
    if args.action != "plan" and not (args.install_report and args.install_report_sha256):
        parser.error("verify-install and freeze require --install-report and --install-report-sha256")
    plan, wheels = prepare(args.source.resolve(), args.output.resolve(), args.pin.resolve(),
                           args.installer.absolute(), args.wheelhouse.resolve(), args.lock.resolve())
    if args.action == "plan":
        print(json.dumps(plan, indent=2))
        return
    require_windows(plan["pin"])
    versions = []
    prefix = Path(sys.prefix).resolve()
    for distribution in importlib.metadata.distributions():
        if not Path(distribution.locate_file("")).resolve().is_relative_to(prefix):
            raise ValueError("Installed distribution is outside the isolated virtual environment")
        versions.append((distribution.metadata["Name"], distribution.version))
    versions.sort()
    freeze.verify_installed(args.lock, versions)
    binding = verify_report(args.install_report, args.install_report_sha256, args.wheelhouse,
                            wheels, plan["pin"]["python"], versions)
    if args.action == "verify-install":
        print(json.dumps(binding, indent=2))
        return
    plan["install_report_sha256"] = binding["report_sha256"]
    output = args.output.resolve()
    output.mkdir()
    (output / "spec").mkdir()
    for name, report in (("plan.json", plan), ("wheel-inventory.json", wheels),
                         ("installed-versions.json", versions), ("install-binding.json", binding)):
        (output / name).write_text(json.dumps(report, indent=2), encoding="utf-8")
    env = dict(os.environ, PYINSTALLER_CONFIG_DIR=str(output / "pyinstaller-cache"))
    subprocess.run(plan["command"], cwd=output, env=env, check=True)
    bundle = output / "dist" / freeze.NAME
    freeze.verify_layout(bundle, plan["resources_sha256"])
    inventory = {p.relative_to(bundle).as_posix(): freeze.sha256(p)
                 for p in sorted(bundle.rglob("*")) if p.is_file()}
    (output / "frozen-sha256.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    print("Private candidate frozen; actual payload/rights and Windows acceptance remain pending.")


if __name__ == "__main__":
    main()
