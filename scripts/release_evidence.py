"""Capture release-specific evidence for a successful frozen Windows build."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from ctypes import wintypes
from importlib import metadata
from pathlib import Path
from typing import Any

import tomllib

from runtime_review import runtime_scope

APPS = ("RegressionLab", "DifferentialLab")
APP_DISTRIBUTIONS = {
    "RegressionLab": "regressionlab",
    "DifferentialLab": "differential-lab",
}
ROOT = Path(__file__).resolve().parents[1]


def normalized_name(name: str) -> str:
    """Normalize a Python distribution name for comparison and PURLs."""
    return re.sub(r"[-_.]+", "-", name).lower()


def sha256_file(path: Path) -> str:
    """Return a file's SHA-256 digest without loading it all into memory."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def installed_distributions() -> dict[str, dict[str, Any]]:
    """Return installed distributions and their license metadata."""
    result: dict[str, dict[str, Any]] = {}
    for distribution in metadata.distributions():
        name = distribution.metadata.get("Name")
        version = distribution.version
        if not name:
            continue
        result[normalized_name(name)] = {
            "name": name,
            "version": version,
            "license": distribution.metadata.get("License-Expression")
            or distribution.metadata.get("License"),
        }
    return result


def capture_baseline(output: Path) -> None:
    """Record the empty build venv before application dependencies are installed."""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(sorted(installed_distributions()), indent=2) + "\n",
        encoding="utf-8",
    )


def production_dependencies(baseline_path: Path) -> list[dict[str, Any]]:
    """Return installed application distributions absent from the clean venv."""
    baseline = set(json.loads(baseline_path.read_text(encoding="utf-8")))
    installed = installed_distributions()
    return sorted(
        (item for name, item in installed.items() if name not in baseline),
        key=lambda item: item["name"].casefold(),
    )


def dependency_snapshot(
    app: str, baseline_path: Path, output: Path, project_root: Path
) -> None:
    """Write resolved production Python dependencies before build tools are installed."""
    dependencies = production_dependencies(baseline_path)
    dependencies = [
        item
        for item in dependencies
        if normalized_name(item["name"]) != normalized_name(APP_DISTRIBUTIONS[app])
    ]
    output.mkdir(parents=True, exist_ok=True)
    inventory = {
        "format": "python-production-dependencies-v1",
        "application": app,
        "source_commit": json.loads(
            (ROOT / "apps" / app / "source.json").read_text(encoding="utf-8")
        )["commit"],
        "python": sys.version.split()[0],
        "direct_requirements": tomllib.loads(
            (project_root / "pyproject.toml").read_text(encoding="utf-8")
        )["project"]["dependencies"],
        "dependencies": dependencies,
    }
    (output / "dependencies.json").write_text(
        json.dumps(inventory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def verify_dependency_snapshot(
    app: str, baseline_path: Path, snapshot_path: Path
) -> None:
    """Ensure packaging tools did not change any resolved production package."""
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    if snapshot.get("application") != app:
        raise ValueError(
            "Production dependency inventory belongs to another application"
        )
    expected = {
        normalized_name(item["name"]): item["version"]
        for item in snapshot["dependencies"]
    }
    current = {
        normalized_name(item["name"]): item["version"]
        for item in production_dependencies(baseline_path)
    }
    changed = {
        name: {"before": version, "after": current.get(name)}
        for name, version in expected.items()
        if current.get(name) != version
    }
    if changed:
        raise RuntimeError(f"Build tools changed production dependencies: {changed}")


def generate_sbom(
    app: str,
    dependency_path: Path,
    bundle: dict[str, Any],
    output: Path,
    project_root: Path,
) -> None:
    """Write a CycloneDX SBOM covering resolved packages and bundled native files."""
    inventory = json.loads(dependency_path.read_text(encoding="utf-8"))
    if inventory.get("application") != app:
        raise ValueError(
            "Production dependency inventory belongs to another application"
        )
    project = tomllib.loads(
        (project_root / "pyproject.toml").read_text(encoding="utf-8")
    )
    project_license = project["project"].get("license")
    if isinstance(project_license, dict):
        project_license = project_license.get("text") or project_license.get("file")
    application: dict[str, Any] = {
        "type": "application",
        "name": app,
        "version": project["project"]["version"],
    }
    if project_license and re.fullmatch(r"[A-Za-z0-9.+-]+", str(project_license)):
        application["licenses"] = [{"license": {"id": str(project_license)}}]
    components = []
    for dependency in inventory["dependencies"]:
        component: dict[str, Any] = {
            "type": "library",
            "name": dependency["name"],
            "version": dependency["version"],
            "purl": f"pkg:pypi/{normalized_name(dependency['name'])}@{dependency['version']}",
        }
        if dependency["license"]:
            component["licenses"] = [{"license": {"name": str(dependency["license"])}}]
        components.append(component)
    components.append(
        {
            "type": "framework",
            "name": "CPython runtime",
            "version": inventory["python"],
            "licenses": [{"license": {"name": "Python Software Foundation License"}}],
            "properties": [
                {"name": "bundled.file", "value": path}
                for path in bundle["python_runtime_files"]
            ],
        }
    )
    if bundle["tcl_tk_runtime_files"]:
        components.append(
            {
                "type": "framework",
                "name": "Tcl/Tk runtime",
                "licenses": [{"license": {"name": "Tcl/Tk License"}}],
                "properties": [
                    {"name": "bundled.file", "value": path}
                    for path in bundle["tcl_tk_runtime_files"]
                ],
            }
        )
    file_records = {item["path"]: item for item in bundle["files"]}
    for path in bundle["native_libraries"]:
        item = file_records[path]
        components.append(
            {
                "type": "library",
                "name": Path(path).name,
                "bom-ref": f"urn:sha256:{item['sha256']}",
                "hashes": [{"alg": "SHA-256", "content": item["sha256"]}],
                "properties": [{"name": "bundled.file", "value": path}],
            }
        )
    sbom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "version": 1,
        "metadata": {
            "component": application,
            "properties": [
                {"name": "source.commit", "value": inventory["source_commit"]},
                {"name": "python.version", "value": sys.version.split()[0]},
                {
                    "name": "evidence.scope",
                    "value": "Resolved production Python distributions installed before build tools",
                },
            ],
        },
        "components": components,
    }
    (output / "sbom.cdx.json").write_text(
        json.dumps(sbom, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def find_distribution(app: str, project_root: Path) -> Path:
    """Require exactly one freshly built one-directory distribution."""
    matches = sorted((project_root / "dist" / "store").glob(f"**/{app}/{app}.exe"))
    if len(matches) != 1:
        raise FileNotFoundError(
            f"Expected one frozen {app}.exe under dist/store; found {len(matches)}"
        )
    return matches[0].parent


def classify_files(distribution: Path) -> dict[str, Any]:
    """Inventory every bundled file and identify native, runtime and license files."""
    files = []
    for path in sorted(distribution.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(distribution).as_posix()
        files.append(
            {
                "path": relative,
                "size": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )
    native = [
        item["path"]
        for item in files
        if Path(item["path"]).suffix.casefold() in {".dll", ".pyd", ".so", ".dylib"}
    ]
    python_runtime = [
        item["path"]
        for item in files
        if re.search(
            r"(^|/)(python(?:3(?:\.\d+)?|\d+)?\.dll|python3\d+\.zip)$",
            item["path"],
            re.IGNORECASE,
        )
    ]
    tcl_tk_runtime = [
        item["path"]
        for item in files
        if re.search(
            r"(^|/)(tcl|tk|_tkinter|tcl\d|tk\d)([^/]*)(/|$)",
            item["path"],
            re.IGNORECASE,
        )
    ]
    license_notices = [
        item["path"]
        for item in files
        if "license" in Path(item["path"]).name.casefold()
        or "notice" in Path(item["path"]).name.casefold()
        or "copying" in Path(item["path"]).name.casefold()
    ]
    python_license_notices = []
    for path in license_notices:
        parts = path.casefold().split("/")
        if "dependencies" in parts:
            continue
        runtime_path = any(
            part in {"python", "cpython", "psf"}
            or re.fullmatch(r"python(?:[-_]?\d+(?:\.\d+)*)", part)
            for part in parts
        )
        runtime_filename = bool(
            re.search(r"python|cpython|psf", Path(path).name, re.IGNORECASE)
        )
        if runtime_path or runtime_filename:
            python_license_notices.append(path)
    tcl_tk_license_notices = [
        path
        for path in license_notices
        if re.search(r"(^|[/_.-])(tcl|tk)([/_.-]|$)", path, re.IGNORECASE)
    ]
    return {
        "file_count": len(files),
        "files": files,
        "native_libraries": native,
        "python_runtime_files": python_runtime,
        "tcl_tk_runtime_files": tcl_tk_runtime,
        "license_notice_files": license_notices,
        "python_license_notice_files": python_license_notices,
        "tcl_tk_license_notice_files": tcl_tk_license_notices,
    }


def inspect_msix_archive(
    app: str, project_root: Path, distribution: Path, bundle: dict[str, Any]
) -> dict[str, Any]:
    """Inventory the final unsigned MSIX and verify copied license text hashes."""
    packages = sorted((project_root / "dist" / "store").rglob("*.msix"))
    if len(packages) != 1:
        raise ValueError(f"Expected one final MSIX for {app}; found {len(packages)}")
    package = packages[0]
    files = []
    license_notices = set(bundle["license_notice_files"])
    verified_notices = []
    with zipfile.ZipFile(package) as archive:
        if any(name.casefold() == "appxsignature.p7x" for name in archive.namelist()):
            raise ValueError("The retained Store candidate must remain unsigned.")
        invalid_entry = archive.testzip()
        if invalid_entry:
            raise ValueError(f"Invalid MSIX archive entry: {invalid_entry}")
        for info in sorted(
            archive.infolist(), key=lambda entry: entry.filename.casefold()
        ):
            if info.is_dir():
                continue
            data = archive.read(info.filename)
            digest = hashlib.sha256(data).hexdigest()
            files.append(
                {"path": info.filename, "size": info.file_size, "sha256": digest}
            )
            if info.filename in license_notices:
                source = distribution / Path(info.filename)
                if not source.is_file() or sha256_file(source) != digest:
                    raise ValueError(
                        f"Bundled license text differs in MSIX: {info.filename}"
                    )
                verified_notices.append(info.filename)
        missing_notices = license_notices.difference(verified_notices)
        if missing_notices:
            raise ValueError(
                f"MSIX is missing dependency license files: {sorted(missing_notices)}"
            )
    runtime_notices = {
        path
        for path in bundle["license_notice_files"]
        if path.startswith("licenses/runtime/")
    }
    if not any(
        path.casefold() == "licenses/runtime/python/license.txt"
        for path in runtime_notices
    ):
        raise ValueError("The final MSIX is missing the complete CPython license.")
    if not any("/tcl" in path.casefold() for path in runtime_notices):
        raise ValueError("The final MSIX is missing Tcl license terms.")
    if not any("/tk" in path.casefold() for path in runtime_notices):
        raise ValueError("The final MSIX is missing Tk license terms.")
    return {
        "path": str(package.relative_to(project_root)),
        "sha256": sha256_file(package),
        "file_count": len(files),
        "files": files,
        "verified_license_notice_count": len(verified_notices),
        "verified_license_notices": sorted(verified_notices, key=str.casefold),
        "signed": False,
    }


def retain_license_review(
    app: str,
    output: Path,
    project_root: Path,
    package: dict[str, Any],
    bundle: dict[str, Any],
    snapshot: Path,
) -> str:
    """Retain the actual notices and identify the reviewed distribution inputs."""
    bundled = {item["path"]: item for item in bundle["files"]}
    packaged = {item["path"]: item for item in package["files"]}
    notice_paths = sorted(
        set(bundle["license_notice_files"])
        | {path for path in bundled if path.startswith("licenses/")}
    )
    native_paths = sorted(bundle["native_libraries"])
    for path in notice_paths + native_paths:
        if path not in packaged or packaged[path]["sha256"] != bundled[path]["sha256"]:
            raise ValueError(f"License review inventory differs in MSIX: {path}")
    with (
        zipfile.ZipFile(project_root / package["path"]) as source,
        zipfile.ZipFile(
            output / "license-texts.zip", "w", compression=zipfile.ZIP_DEFLATED
        ) as notices,
    ):
        for path in notice_paths:
            notices.writestr(path, source.read(path))
    deps = json.loads(snapshot.read_text(encoding="utf-8"))
    scope = {
        "application": app,
        "source_recipe_sha256": sha256_file(ROOT / "apps" / app / "source.json"),
        "source_patch_sha256": sha256_file(ROOT / "apps" / app / "source.patch"),
        "python": deps["python"],
        "dependencies": sorted(
            (item["name"], item["version"]) for item in deps["dependencies"]
        ),
        "license_files": [packaged[path] for path in notice_paths],
        "native_files": [packaged[path] for path in native_paths],
        "runtime_review": runtime_scope(package, output, ROOT),
    }
    fingerprint = hashlib.sha256(
        json.dumps(scope, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    (output / "license-review.json").write_text(
        json.dumps(
            {"fingerprint": fingerprint, "scope": scope}, indent=2, ensure_ascii=False
        )
        + "\n",
        encoding="utf-8",
    )
    return fingerprint


def window_desktop_available() -> tuple[bool, str]:
    """Check whether Windows exposes an interactive input desktop to this job."""
    if sys.platform != "win32":
        return False, "not a Windows runner"
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.OpenInputDesktop.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    user32.OpenInputDesktop.restype = wintypes.HANDLE
    desktop = user32.OpenInputDesktop(0, False, 0x0001)
    if not desktop:
        return (
            False,
            f"no accessible interactive input desktop (WinError {ctypes.get_last_error()})",
        )
    user32.CloseDesktop.argtypes = [wintypes.HANDLE]
    user32.CloseDesktop(desktop)
    return True, "interactive input desktop is accessible"


def responsive_windows(process_id: int) -> list[dict[str, Any]]:
    """Return visible top-level windows owned by the process that answer WM_NULL."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    enum_callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [enum_callback, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND,
        ctypes.POINTER(wintypes.DWORD),
    ]
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.SendMessageTimeoutW.argtypes = [
        wintypes.HWND,
        wintypes.UINT,
        wintypes.WPARAM,
        wintypes.LPARAM,
        wintypes.UINT,
        wintypes.UINT,
        ctypes.POINTER(ctypes.c_size_t),
    ]
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    found: list[dict[str, Any]] = []

    def inspect(hwnd: int, _parameter: int) -> bool:
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value != process_id or not user32.IsWindowVisible(hwnd):
            return True
        response = ctypes.c_size_t()
        if not user32.SendMessageTimeoutW(
            hwnd, 0, 0, 0, 2, 1000, ctypes.byref(response)
        ):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        title_buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title_buffer, length + 1)
        found.append(
            {"title": title_buffer.value, "responsive": True, "handle": int(hwnd)}
        )
        return True

    callback = enum_callback(inspect)
    user32.EnumWindows(callback, 0)
    return found


def wait_for_window(
    process_id: int, timeout: float, screenshot: Path | None
) -> dict[str, Any]:
    """Wait a bounded time for a responsive window owned by a process."""
    interactive, reason = window_desktop_available()
    start = time.monotonic()
    windows: list[dict[str, Any]] = []
    while interactive and time.monotonic() - start < timeout:
        windows = responsive_windows(process_id)
        if windows:
            break
        time.sleep(0.5)
    result: dict[str, Any] = {
        "interactive_desktop": interactive,
        "desktop_reason": reason,
        "responsive": bool(windows),
        "main_window": (
            {"title": windows[0]["title"], "responsive": True} if windows else None
        ),
        "screenshot": None,
    }
    if windows and screenshot:
        result["screenshot"] = capture_screenshot(
            screenshot.parent, windows[0]["handle"], screenshot.name
        )
        captured = result["screenshot"]
        if isinstance(captured, str) and not captured.startswith("unavailable:"):
            result["screenshot"] = str(screenshot.parent / captured)
    return result


def capture_screenshot(
    output: Path, window_handle: int, filename: str = "startup-screenshot.png"
) -> str | None:
    """Save only the application's visible window when screen capture is supported."""
    try:
        from PIL import ImageGrab

        output.mkdir(parents=True, exist_ok=True)
        screenshot = output / filename
        image = ImageGrab.grab(window=window_handle)
        image.save(screenshot)
        return screenshot.name
    except Exception as error:  # noqa: BLE001 - capability may be unavailable on hosted runners
        return f"unavailable: {type(error).__name__}: {error}"


def smoke_test(app: str, distribution: Path, output: Path) -> dict[str, Any]:
    """Run the frozen executable for at most 25 seconds and inspect outputs."""
    executable = distribution / f"{app}.exe"
    smoke_root = (output / "smoke-data").resolve()
    local_app_data = (smoke_root / "LocalAppData").resolve()
    app_data = (smoke_root / "RoamingAppData").resolve()
    temp = (smoke_root / "Temp").resolve()
    log_file = (local_app_data / app / f"{app}.log").resolve()
    smoke_paths = (local_app_data, app_data, temp, log_file)
    if any(not path.is_absolute() for path in smoke_paths):
        raise ValueError("Smoke-test environment paths must be absolute")
    local_app_data.mkdir(parents=True, exist_ok=True)
    app_data.mkdir(parents=True, exist_ok=True)
    temp.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update(
        {
            "LOCALAPPDATA": str(local_app_data),
            "APPDATA": str(app_data),
            "TEMP": str(temp),
            "TMP": str(temp),
            "LOG_FILE": str(log_file),
            "LOG_LEVEL": "INFO",
            "LOG_CONSOLE": "false",
        }
    )
    Path(env["APPDATA"]).mkdir(parents=True, exist_ok=True)
    interactive, desktop_reason = window_desktop_available()
    process = subprocess.Popen([str(executable)], cwd=distribution, env=env)
    start = time.monotonic()
    main_window: dict[str, Any] | None = None
    try:
        deadline = start + 20
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(
                    f"Frozen executable exited early with code {process.returncode}"
                )
            if interactive:
                windows = responsive_windows(process.pid)
                if windows:
                    main_window = windows[0]
                    break
            time.sleep(0.5)
        if interactive and main_window is None:
            raise RuntimeError(
                "No responsive visible main window appeared within 20 seconds"
            )
        if not interactive and process.poll() is not None:
            raise RuntimeError(
                f"Frozen executable exited before bounded smoke window: {process.returncode}"
            )
        screenshot = (
            capture_screenshot(output, main_window["handle"])
            if interactive and main_window
            else None
        )
        return {
            "status": "responsive-window"
            if main_window
            else "process-started-gui-unsupported",
            "environment_paths": {
                "LOCALAPPDATA": str(local_app_data),
                "APPDATA": str(app_data),
                "TEMP": str(temp),
                "TMP": str(temp),
                "LOG_FILE": str(log_file),
            },
            "duration_seconds": round(time.monotonic() - start, 2),
            "interactive_desktop": interactive,
            "desktop_reason": desktop_reason,
            "main_window": (
                {
                    "title": main_window["title"],
                    "responsive": main_window["responsive"],
                }
                if main_window
                else None
            ),
            "screenshot": screenshot,
        }
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


def inspect_outputs(app: str, smoke_root: Path) -> dict[str, Any]:
    """Record optional data and reject automatic persistent logs or plots."""
    data_root = smoke_root / "LocalAppData" / app
    data_files = []
    data_writable = None
    if data_root.exists():
        if not data_root.is_dir():
            raise RuntimeError(f"Application data root is not a directory: {data_root}")
        data_files = sorted(
            path.relative_to(data_root).as_posix()
            for path in data_root.rglob("*")
            if path.is_file()
        )
        probe = data_root / ".release-evidence-write-check"
        try:
            with probe.open("x", encoding="utf-8") as stream:
                stream.write("write check\n")
        except OSError as error:
            raise RuntimeError(
                f"Application data directory is not writable: {data_root}"
            ) from error
        else:
            probe.unlink()
            data_writable = True

    # smoke_test deliberately configures LOG_FILE; frozen builds must ignore it.
    # Also check the standard names, including rotated logs.
    log_path = (data_root / f"{app}.log").resolve()
    log_names = {"regressionlab.log", "differentiallab.log", "differential_lab.log"}
    logs = [
        name for name in data_files
        if any(
            Path(name).name.casefold() == base
            or Path(name).name.casefold().startswith(base + ".")
            for base in log_names
        )
        or Path(name).suffix.casefold() == ".log"
    ]
    if logs:
        raise RuntimeError(f"Application created persistent logs: {logs}")
    plots = [
        name for name in data_files
        if Path(name).parts[0].casefold() == "output"
        and Path(name).suffix.casefold() in {".png", ".jpg", ".jpeg", ".pdf"}
    ]
    if plots:
        raise RuntimeError(f"Application created automatic plot files: {plots}")

    return {
        "writable_data_root_exists": data_root.is_dir(),
        "writable_data_root": str(data_root.resolve()),
        "writable_data_root_write_check": data_writable,
        "writable_data_files": data_files,
        "log": {
            "path": str(log_path),
            "exists": False,
            "error_lines": [],
            "expected_absent": True,
        },
        "automatic_plot_files": plots,
    }


def runner_capabilities(msix_test: dict[str, Any] | None = None) -> dict[str, Any]:
    """Record SDK, MSIX-install and WACK tooling without changing host policy."""
    makeappx = find_makeappx()
    appcert = find_appcert()
    add_appx = shutil_which("Add-AppxPackage")
    installation = (msix_test or {}).get("installation", "not-run")
    wack_result = (msix_test or {}).get("wack", {})
    install_status = (msix_test or {}).get("status", "not-run")
    return {
        "windows_sdk_makeappx": makeappx,
        "appcert_wack_tool": appcert,
        "add_appx_package_command": add_appx,
        "msix_installation": {
            "runner_command_available": bool(add_appx),
            "candidate_test_supported": installation == "passed",
            "status": installation if installation != "not-run" else install_status,
            "reason": (msix_test or {}).get("reason")
            or (
                "Temporary signed copy installed, launched and removed; original unsigned MSIX unchanged."
                if installation == "passed"
                else ""
            ),
        },
        "wack": {
            "tool_available": bool(appcert),
            "candidate_test_supported": wack_result.get("status")
            in {"report-generated", "failed"},
            "status": wack_result.get("status", "not-run"),
            "reason": wack_result.get("reason"),
        },
    }


def find_appcert() -> str | None:
    """Find WACK's App Certification Kit executable in standard SDK locations."""
    from shutil import which

    found = which("appcert.exe")
    if found:
        return found
    program_files = os.environ.get("ProgramFiles(x86)")
    if not program_files:
        return None
    sdk = Path(program_files) / "Windows Kits" / "10"
    candidates = [sdk / "App Certification Kit" / "appcert.exe"]
    candidates.extend(sdk.glob("bin/*/x64/AppCertKit/appcert.exe"))
    return str(next((path for path in candidates if path.is_file()), "")) or None


def find_makeappx() -> str | None:
    """Find MakeAppx in PATH or a standard Windows SDK installation."""
    from shutil import which

    found = which("makeappx.exe")
    if found:
        return found
    program_files = os.environ.get("ProgramFiles(x86)")
    if not program_files:
        return None
    sdk = Path(program_files) / "Windows Kits" / "10" / "bin"
    candidates = [
        path
        for path in sdk.glob("*/x64/makeappx.exe")
        if re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}", path.parent.parent.name)
    ]
    if not candidates:
        return None
    return str(
        max(
            candidates,
            key=lambda path: tuple(map(int, path.parent.parent.name.split("."))),
        )
    )


def shutil_which(command: str) -> str | None:
    """Find a command in PATH, including PowerShell command discovery."""
    if sys.platform == "win32" and command.casefold() in {"add-appxpackage"}:
        try:
            result = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "if (Get-Command Add-AppxPackage -ErrorAction SilentlyContinue) { 'available' }",
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=5,
            )
            return "available" if result.stdout.strip() else None
        except (OSError, subprocess.TimeoutExpired):
            return None
    from shutil import which

    return which(command)


def write_summary(app: str, evidence: dict[str, Any], output: Path) -> None:
    """Write concise evidence to GitHub's job summary when available."""
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    runtime = evidence["bundle"]
    smoke = evidence["startup"]
    capabilities = evidence["runner_capabilities"]
    lines = [
        f"## {app} release evidence",
        "",
        f"- Bundled files: {runtime['file_count']}",
        f"- Native libraries: {len(runtime['native_libraries'])}",
        f"- Python runtime files: {len(runtime['python_runtime_files'])}",
        f"- Tcl/Tk runtime files: {len(runtime['tcl_tk_runtime_files'])}",
        f"- Available license/notice files: {len(runtime['license_notice_files'])}",
        f"- Python license notices: {len(runtime['python_license_notice_files'])}",
        f"- Tcl/Tk license notices: {len(runtime['tcl_tk_license_notice_files'])}",
        f"- Startup smoke: {smoke['status']} ({smoke['duration_seconds']} s)",
        f"- Add-AppxPackage cmdlet: {'available' if capabilities['add_appx_package_command'] else 'unavailable'}",
        f"- MSIX installation: {capabilities['msix_installation']['status']} — {capabilities['msix_installation']['reason']}",
        f"- WACK: {capabilities['wack']['status']} — {capabilities['wack']['reason']}",
        f"- Evidence JSON and SBOM: `{output}`",
        "",
        "The startup check is bounded and does not prove functional correctness.",
    ]
    with Path(summary_path).open("a", encoding="utf-8") as summary:
        summary.write("\n".join(lines) + "\n")


def create_release_report(
    app: str, output: Path, project_root: Path, msix_test_path: Path | None = None
) -> None:
    """Generate inventories and smoke evidence after a successful package build."""
    if app not in APPS:
        raise ValueError(f"Unsupported application: {app}")
    distribution = find_distribution(app, project_root)
    snapshot = output / "dependencies.json"
    if not snapshot.is_file():
        raise FileNotFoundError(
            "Production dependency snapshot is missing; capture it before installing build tools."
        )
    bundle = classify_files(distribution)
    package = inspect_msix_archive(app, project_root, distribution, bundle)
    license_fingerprint = retain_license_review(
        app, output, project_root, package, bundle, snapshot
    )
    generate_sbom(app, snapshot, bundle, output, project_root)
    startup = smoke_test(app, distribution, output)
    writable = inspect_outputs(app, output / "smoke-data")
    msix_test = (
        json.loads(msix_test_path.read_text(encoding="utf-8-sig"))
        if msix_test_path and msix_test_path.is_file()
        else None
    )
    report = {
        "format": "windows-store-release-evidence-v1",
        "application": app,
        "source_commit": json.loads(
            (ROOT / "apps" / app / "source.json").read_text(encoding="utf-8")
        )["commit"],
        "distribution": str(distribution.relative_to(project_root)),
        "bundle": bundle,
        "package": package,
        "license_fingerprint": license_fingerprint,
        "startup": startup,
        "outputs": writable,
        "msix_test": msix_test,
        "runner_capabilities": runner_capabilities(msix_test),
        "limitations": [
            "Startup evidence does not establish application feature correctness.",
            *(
                ["Installed numerical GUI acceptance did not complete; review installed-workflow.json and perform the remaining manual tests."]
                if not msix_test or msix_test.get("functional_workflow", {}).get("status") != "passed"
                else ["Installed synthetic numerical smoke passed; clean consumer-device and remaining GUI workflows still need acceptance."]
            ),
            "Process network snapshots do not establish absence of network transmission.",
            "An unavailable interactive desktop prevents main-window responsiveness and screenshot checks.",
            *(
                ["MSIX installation was unsupported on this runner."]
                if msix_test and msix_test.get("status") == "unsupported"
                else []
            ),
            *(
                ["WACK could not complete on this runner."]
                if msix_test
                and msix_test.get("wack", {}).get("status") == "unsupported"
                else []
            ),
            *(
                ["Review the generated WACK report before publication."]
                if msix_test
                and msix_test.get("wack", {}).get("status") == "report-generated"
                else []
            ),
            *(
                ["Installed-package main-window responsiveness was not observable."]
                if msix_test
                and isinstance(msix_test.get("responsive_window"), dict)
                and not msix_test["responsive_window"].get("interactive_desktop")
                else []
            ),
        ],
    }
    (output / "release-evidence.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    write_summary(app, report, output)
    print(
        json.dumps(
            {
                key: report[key]
                for key in ("application", "startup", "outputs", "runner_capabilities")
            },
            indent=2,
        )
    )


def main() -> None:
    """Run a bounded evidence phase in the Windows build workflow."""
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    baseline_parser = subparsers.add_parser("capture-baseline")
    baseline_parser.add_argument("--output", type=Path, required=True)
    snapshot_parser = subparsers.add_parser("snapshot-dependencies")
    snapshot_parser.add_argument("--app", choices=APPS, required=True)
    snapshot_parser.add_argument("--output", type=Path, required=True)
    snapshot_parser.add_argument("--baseline", type=Path, required=True)
    snapshot_parser.add_argument("--project-root", type=Path, required=True)
    verify_parser = subparsers.add_parser("verify-dependencies")
    verify_parser.add_argument("--app", choices=APPS, required=True)
    verify_parser.add_argument("--baseline", type=Path, required=True)
    verify_parser.add_argument("--snapshot", type=Path, required=True)
    report_parser = subparsers.add_parser("report")
    report_parser.add_argument("--app", choices=APPS, required=True)
    report_parser.add_argument("--output", type=Path, required=True)
    report_parser.add_argument("--project-root", type=Path, required=True)
    report_parser.add_argument("--msix-test", type=Path)
    window_parser = subparsers.add_parser("window-check")
    window_parser.add_argument("--pid", type=int, required=True)
    window_parser.add_argument("--timeout", type=float, default=20)
    window_parser.add_argument("--screenshot", type=Path)
    args = parser.parse_args()
    if args.command == "capture-baseline":
        capture_baseline(args.output)
    elif args.command == "snapshot-dependencies":
        dependency_snapshot(args.app, args.baseline, args.output, args.project_root)
    elif args.command == "verify-dependencies":
        verify_dependency_snapshot(args.app, args.baseline, args.snapshot)
    elif args.command == "report":
        create_release_report(args.app, args.output, args.project_root, args.msix_test)
    else:
        result = wait_for_window(args.pid, args.timeout, args.screenshot)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
