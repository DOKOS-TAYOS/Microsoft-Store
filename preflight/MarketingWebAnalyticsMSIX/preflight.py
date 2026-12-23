"""Build and exercise an evidence-only Windows diagnostic, never an MSIX or release."""

import argparse
import hashlib
import json
import platform
import re
import struct
import subprocess
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = json.loads((HERE / "source_pin.json").read_text(encoding="utf-8"))
NAME = "MarketingWebAnalytics"
WEB = (
    "portable.html", "portable.css", "page-identity.js", "portable.js", "analyst.js", "office.js",
    "hierarchy.js", "chat.js", "links.js", "server.js", "server.css", "server-chat.html",
    "server-intelligence.html", "server-intelligence.js", "server-chat.js", "redirect-audit.js",
    "hierarchical-graph.js",
)
FILES = {f"web/{name}": "marketing_web_analytics/_web" for name in WEB}
FILES.update({"marketing_web_analytics/viewer.html": "marketing_web_analytics",
              "LICENSE": "licenses", "THIRD_PARTY_NOTICES.md": "licenses"})
HIDDEN = ("uvicorn.logging", "uvicorn.loops.asyncio", "uvicorn.protocols.http.h11_impl",
          "uvicorn.lifespan.on", "logging.handlers")


def execute(command: list[str], *, cwd: Path | None = None, timeout: int = 480) -> None:
    subprocess.run(command, cwd=cwd, check=True, timeout=timeout)


def read(command: list[str], *, cwd: Path | None = None, timeout: int = 30) -> str:
    return subprocess.check_output(command, cwd=cwd, encoding="utf-8", timeout=timeout).strip()


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(source: Path) -> dict[str, str]:
    def git(*args: str) -> str:
        return read(["git", "-C", str(source), *args])

    if git("rev-parse", "HEAD") != PIN["commit"] or git("rev-parse", "HEAD^{tree}") != PIN["tree"]:
        raise ValueError("Source pin mismatch")
    if git("status", "--porcelain", "--untracked-files=all", "--ignored"):
        raise ValueError("Source must be pristine, including ignored files")
    for path in (*FILES, "pyproject.toml", "setup.py", "requirements-gsc.txt", "marketing_web_analytics/desktop.py", "marketing_web_analytics/transport.py", "marketing_web_analytics/gsc_process.py"):
        file = source / path
        if not file.is_file() or file.is_symlink():
            raise ValueError(f"Missing regular source file: {path}")
        if git("hash-object", "--no-filters", path) != git("rev-parse", f"HEAD:{path}"):
            raise ValueError(f"Source bytes differ: {path}")
    return {path: digest(source / path) for path in FILES}


def requirements(source: Path) -> str:
    config = tomllib.loads((source / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    # The canonical project currently has no mandatory runtime dependencies.
    # Review a changed dependency contract instead of silently omitting it.
    if config["dependencies"] != []:
        raise ValueError("Review changed base dependency contract")
    server = config["optional-dependencies"]["server"]
    if not isinstance(server, list) or not server or not all(isinstance(item, str) for item in server):
        raise ValueError("Invalid server dependency contract")
    google = (source / "requirements-gsc.txt").read_text(encoding="utf-8").splitlines()
    if [line for line in google if line.strip() and not line.startswith("#")] != ["google-auth-oauthlib==1.5.0"]:
        raise ValueError("Review changed optional desktop OAuth dependency contract")
    return "\n".join([*server, *google, "PyInstaller==" + PIN["freezer"]]) + "\n"


def run(work: Path) -> None:
    if (sys.platform != "win32" or platform.machine().lower() not in ("amd64", "x86_64")
            or struct.calcsize("P") != 8 or platform.python_version() != PIN["python"]):
        raise RuntimeError("Diagnostic requires pinned Windows x64 CPython")
    work = work.resolve()
    if work == HERE or HERE in work.parents or work in HERE.parents:
        raise ValueError("Work must be separate from the hub")
    work.mkdir(parents=False, exist_ok=False)
    source = work / "source"
    execute(["git", "init", str(source)])
    execute(["git", "-C", str(source), "config", "core.autocrlf", "false"])
    execute(["git", "-C", str(source), "remote", "add", "origin", PIN["repository"]])
    execute(["git", "-C", str(source), "fetch", "--depth", "1", "origin", PIN["commit"]])
    execute(["git", "-C", str(source), "checkout", "--detach", "FETCH_HEAD"])
    resource_hashes = verify(source)
    req = work / "requirements.txt"
    req.write_text(requirements(source), encoding="utf-8", newline="\n")
    execute([sys.executable, "-m", "venv", str(work / "venv")])
    py = str(work / "venv" / "Scripts" / "python.exe")
    wheelhouse = work / "wheelhouse"
    wheelhouse.mkdir()
    execute([py, "-m", "pip", "download", "--only-binary=:all:", "--dest", str(wheelhouse), "-r", str(req)])
    evidence = work / "evidence"
    execute([py, str(HERE.parent / "TransToolsMSIX" / "record_wheelhouse.py"), str(wheelhouse), str(req), str(evidence)])
    lock = evidence / "requirements.lock.txt"
    execute([py, "-m", "pip", "install", "--no-index", "--find-links", str(wheelhouse), "--require-hashes", "-r", str(lock)])
    execute([py, "-m", "pip", "check"])
    installed = json.loads(read([py, "-m", "pip", "list", "--format", "json"]))
    def normalized(name: str) -> str:
        return re.sub(r"[-_.]+", "-", name).lower()

    versions = {normalized(row["name"]): row["version"] for row in installed}
    wheels = json.loads((evidence / "wheel-inventory.json").read_text(encoding="utf-8"))["wheels"]
    expected = {row["name"]: row["version"] for row in wheels}
    if any(versions.get(name) != version for name, version in expected.items()) or set(versions) - set(expected) - {"pip"}:
        raise ValueError("Installed environment differs from the wheel closure")
    verify(source)
    command = [py, "-m", "PyInstaller", "--onedir", "--console", "--noupx", "--name", NAME,
               "--paths", str(source), "--distpath", str(work / "dist"), "--workpath", str(work / "build"),
               "--specpath", str(work / "spec"), "--contents-directory", "_internal"]
    for name in HIDDEN:
        command.extend(["--hidden-import", name])
    for path, target in FILES.items():
        command.extend(["--add-data", f"{source / path}:{target}"])
    # Do not freeze any optional inference or classification implementation.
    for name in ("marketing_web_analytics.ai.runtime", "marketing_web_analytics.ai.providers",
                 "marketing_web_analytics.intelligence", "marketing_web_analytics.server.chat_api",
                 "marketing_web_analytics.server.intelligence_api", "sklearn", "torch", "numpy",
                 "tensorflow"):
        command.extend(["--exclude-module", name])
    execute([*command, str(HERE / "launcher.py")], cwd=work)
    bundle = work / "dist" / NAME
    exe = bundle / (NAME + ".exe")
    for path, target in FILES.items():
        frozen = bundle / "_internal" / target / Path(path).name
        if not frozen.is_file() or digest(frozen) != resource_hashes[path]:
            raise ValueError(f"Frozen resource mismatch: {path}")
    # Test the actual frozen entry point, not the source tree. No public binary artifact.
    smoke = json.loads(read([str(exe), "--mwa-diagnostic"], cwd=work, timeout=60))
    payload = json.dumps({"seed": "https://127.0.0.1/", "url": "https://127.0.0.1/"})
    child = subprocess.run([str(exe), "--mwa-http-worker"], input=payload, encoding="utf-8",
                           capture_output=True, check=True, cwd=work, timeout=20)
    if json.loads(child.stdout) != {"error": "policy"}:
        raise RuntimeError("Frozen HTTP worker pipe/protocol mismatch")
    if (smoke.get("synthetic_loopback") != "PASS" or smoke.get("model_profiles") != 0
            or smoke.get("gsc_resume_no_credentials") != "PASS"):
        raise RuntimeError("Frozen synthetic diagnostic failed")
    files = [{"path": file.relative_to(bundle).as_posix(), "bytes": file.stat().st_size, "sha256": digest(file)}
             for file in sorted(bundle.rglob("*")) if file.is_file()]
    result = {"source": PIN, "platform": platform.platform(), "python": platform.python_version(),
              "wheel_lock_sha256": digest(lock), "installed": installed, "resource_hashes": resource_hashes,
              "frozen": files, "smoke": smoke, "http_worker_policy": "PASS",
              "msix": "NOT BUILT", "installed_gui": "NOT TESTED", "rights": "PENDING"}
    (evidence / "frozen-report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Frozen diagnostic passed; {len(files)} payload file hashes recorded. No MSIX or binary artifact.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    run(args.work)


if __name__ == "__main__":
    main()
