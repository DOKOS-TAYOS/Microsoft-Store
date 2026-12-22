"""One isolated Windows SoXR source diagnostic, never a product build."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import sys
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
GROUPS = {"bootstrap": 1, "build": 9, "test": 7, "reference": 1, "source": 1, "source-reference": 1}
CRT_SHA = "59d325227321d52b9a523ea401ce6787a5d59f78229a0ff3a6f124e5d3445685"
GENERATOR = "Visual Studio 18 2026"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def emit(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, indent=2, sort_keys=True, allow_nan=False)
        f.write("\n")


def validate_manifest(manifest, directory):
    require(manifest["schema"] == "tt-r171-soxr-input-lock-v1" and
            manifest["python"] == "3.12.10" and manifest["architecture"] == "AMD64", "invalid input manifest")
    rows = manifest["inputs"]
    require(len(rows) == 18, "unexpected manifest roster")
    names = set()
    for row in rows:
        name = row["filename"]
        require(re.fullmatch(r"[A-Za-z0-9._+-]+(?:\.whl|\.tar\.gz)", name) and
                name.casefold() not in names, "unsafe or duplicate filename")
        names.add(name.casefold())
        require(re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) and
                type(row["bytes"]) is int and 0 < row["bytes"] <= 60_000_000, "invalid file identity")
        url = urllib.parse.urlsplit(row["url"])
        require(url.scheme == "https" and url.netloc == "files.pythonhosted.org" and
                url.path.startswith("/packages/") and url.path.endswith("/" + name) and
                not url.query and not url.fragment, "invalid source URL")
        require(row["groups"] and len(set(row["groups"])) == len(row["groups"]) and
                set(row["groups"]) <= GROUPS.keys(), "invalid group")
        require(re.fullmatch(r"[a-z0-9-]+", row["name"]) and
                re.fullmatch(r"[0-9][A-Za-z0-9.]+", row["version"]), "invalid name/version")
    for group, count in GROUPS.items():
        selected = [r for r in rows if group in r["groups"]]
        require(len(selected) == count, "invalid group size: " + group)
        if group in ("bootstrap", "build", "test"):
            expected = {f'{r["name"]}=={r["version"]} --hash=sha256:{r["sha256"]}' for r in selected}
            lines = (directory / (group + ".lock.txt")).read_text(encoding="utf-8").splitlines()
            require(len(lines) == count and set(lines) == expected and
                    all(r["filename"].endswith(".whl") for r in selected), "pip lock mismatch: " + group)
    return rows


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("unexpected acquisition redirect")


def acquire(rows, dest):
    dest.mkdir()
    opener = urllib.request.build_opener(NoRedirect())
    result = []
    for row in rows:
        path = dest / row["filename"]
        h = hashlib.sha256()
        size = 0
        with opener.open(row["url"], timeout=90) as response, path.open("xb") as out:
            require(response.status == 200 and response.geturl() == row["url"], "unexpected response")
            for block in iter(lambda: response.read(1024 * 1024), b""):
                size += len(block)
                require(size <= row["bytes"], "oversize download")
                h.update(block)
                out.write(block)
        require(size == row["bytes"] and h.hexdigest() == row["sha256"], "download identity mismatch: "+path.name)
        result.append({"filename": path.name, "bytes": size, "sha256": h.hexdigest(), "groups": row["groups"]})
    return result


def group_input(rows, dest, group):
    return dest / next(r["filename"] for r in rows if group in r["groups"])


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(
        ("PYTHON", "PIP_", "CMAKE_", "SKBUILD_", "SETUPTOOLS_SCM_", "VCS_VERSIONING_", "PYTEST_"))}
    env["PIP_CONFIG_FILE"] = os.devnull
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    return env


def run(args, cwd, env):
    subprocess.run([str(s) for s in args], cwd=cwd, env=env, check=True)


def pip(py, args, cwd, env):
    run([py, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "--no-cache-dir", *args], cwd, env)


def venv(root, group, downloads, cwd, env):
    run([sys.executable, "-I", "-m", "venv", root], cwd, env)
    py = root / "Scripts/python.exe"
    for lock in ("bootstrap", group):
        pip(py, ["install", "--no-index", "--no-deps", "--only-binary=:all:", "--require-hashes", "--find-links", downloads,
                 "-r", HERE / (lock + ".lock.txt")], cwd, env)
    pip(py, ["check"], cwd, env)
    return py


def cli(script, args, cwd, env, py=sys.executable):
    run([py, "-I", HERE / script, *args], cwd, env)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def record_compiler(root, cmake):
    caches = list((root / "build").rglob("CMakeCache.txt"))
    require(len(caches) == 1, "ambiguous CMake cache")
    cache = {}
    for line in caches[0].read_text(encoding="utf-8").splitlines():
        if line.startswith(("#", "//")) or "=" not in line or ":" not in line.split("=", 1)[0]:
            continue
        key, value = line.split("=", 1)
        cache[key.split(":", 1)[0]] = value
    require(cache.get("CMAKE_GENERATOR") == GENERATOR and
            cache.get("CMAKE_GENERATOR_PLATFORM", "").lower() == "x64", "wrong generator/architecture")
    require(Path(cache["CMAKE_COMMAND"]).resolve() == cmake.resolve(), "wrong CMake executable")
    for key in ("USE_SYSTEM_LIBSOXR", "BUILD_SHARED_LIBS", "WITH_OPENMP", "WITH_LSR_BINDINGS", "BUILD_TESTS"):
        require(cache.get(key) == "OFF", "unexpected CMake option: " + key)
    require(cache.get("PYSOXR_STUB_GEN") == "ON", "unexpected stub-generation option")
    result = {"generator": GENERATOR, "platform": "x64", "cmake": {"version": "4.5.1", "bytes": cmake.stat().st_size, "sha256": digest(cmake)},
              "options": {k: cache[k] for k in ("USE_SYSTEM_LIBSOXR", "BUILD_SHARED_LIBS", "WITH_OPENMP", "WITH_LSR_BINDINGS", "BUILD_TESTS", "PYSOXR_STUB_GEN")},
              "compilers": {}}
    for lang in ("C", "CXX"):
        files = list((root / "build").rglob(f"CMake{lang}Compiler.cmake"))
        require(len(files) == 1, "ambiguous compiler record")
        content = files[0].read_text(encoding="utf-8")
        def var(name):
            m = re.search(r'^set\(' + name + r' "([^"]+)"\)', content, re.M)
            require(m is not None, "missing compiler identity: " + name)
            return m.group(1)
        require(var(f"CMAKE_{lang}_COMPILER_ID") == "MSVC", "not MSVC")
        compiler = Path(var(f"CMAKE_{lang}_COMPILER")).resolve()
        version = var(f"CMAKE_{lang}_COMPILER_VERSION")
        require(compiler.name.lower() == "cl.exe" and re.fullmatch(r"19\.5\d\.\d+(?:\.\d+)?", version), "unexpected MSVC toolset")
        parts = [p.casefold() for p in compiler.parts]
        require("msvc" in parts and parts[-2] == "x64", "not VS x64 compiler")
        link = compiler.with_name("link.exe")
        result["compilers"][lang] = {"version": version, "toolset": compiler.parts[-5],
                                      "cl": {"bytes": compiler.stat().st_size, "sha256": digest(compiler)},
                                      "link": {"bytes": link.stat().st_size, "sha256": digest(link)}}
    return result


def select_crt(root, evidence, cwd, env):
    raw = root / "crt-private.json"
    run(["pwsh", "-NoLogo", "-NoProfile", "-File", REPO / "preflight/TransToolsCRT/select_reference.ps1", "-Output", raw], cwd, env)
    report = read(raw)
    crt = root / "crt"
    crt.mkdir()
    for record in report["records"]:
        source = Path(record.pop("local_path"))
        if record["name"] != "msvcp140.dll":
            continue
        require(record["sha256"] == CRT_SHA and record["bytes"] == 652136 and record["signature_status"] == "Valid",
                "selected MSVCP140 differs from exact r168 reviewed reference")
        target = crt / "msvcp140.dll"
        require(source.name.lower() == target.name and digest(source) == CRT_SHA, "CRT source changed")
        shutil.copyfile(source, target)
        require(digest(target) == CRT_SHA, "CRT copy changed")
    require((crt / "msvcp140.dll").is_file(), "missing CRT")
    emit(evidence / "crt-reference.json", report)
    return crt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    require(sys.platform == "win32" and sys.version_info[:3] == (3, 12, 10) and
            struct.calcsize("P") == 8 and platform.machine().lower() in ("amd64", "x86_64"), "wrong platform")
    root = args.root.resolve()
    require(not root.exists() and not root.is_symlink() and REPO not in root.parents, "need fresh root outside checkout")
    root.mkdir()
    evidence = root / "evidence"
    evidence.mkdir()
    cwd = root / "neutral"
    cwd.mkdir()
    env = clean_env()
    rows = validate_manifest(read(HERE / "inputs.json"), HERE)
    emit(evidence / "inputs-verified.json", acquire(rows, root / "downloads"))
    downloads = root / "downloads"
    crt = select_crt(root, evidence, cwd, env)
    sdist = group_input(rows, downloads, "source")
    reference = group_input(rows, downloads, "reference")
    cli("soxr_source.py", ["inspect", "--wheel", reference, "--variant", "reference", "--report", evidence / "reference-wheel.json"], cwd, env)
    cli("soxr_source.py", ["normalize-reference", "--wheel", reference, "--root", root / "reference-package",
                          "--report", evidence / "reference-normalized.json"], cwd, env)
    for role in ("baseline", "marker"):
        cli("soxr_source.py", ["prepare", "--sdist", sdist, "--root", root / role, "--variant", role,
                              "--report", evidence / (role + "-prepared.json")], cwd, env)
    cli("soxr_source.py", ["compare-sources", "--baseline", root / "baseline", "--marker", root / "marker",
                          "--report", evidence / "source-comparison.json"], cwd, env)
    builder = venv(root / "builder", "build", downloads, cwd, env)
    build_env = dict(env)
    build_env["PATH"] = str(builder.parent) + os.pathsep + env["PATH"]
    build_env["CMAKE_GENERATOR"] = GENERATOR
    build_env["CMAKE_GENERATOR_PLATFORM"] = "x64"
    cmake = root / "builder/Lib/site-packages/cmake/data/bin/cmake.exe"
    require(cmake.is_file() and cmake.stat().st_size == 14344776 and
            digest(cmake) == "0c723a8c556113b61cc6b764cfce999783c6a9e4e6f2fd91e45576c58429d392",
            "missing or altered hash-locked CMake wheel executable")
    build_env["CMAKE_EXECUTABLE"] = str(cmake)
    build_env["GIT_CEILING_DIRECTORIES"] = str(root)
    output = subprocess.check_output([str(cmake), "--version"], env=build_env, cwd=cwd, text=True)
    require(output.splitlines()[0] == "cmake version 4.5.1", "unexpected CMake version")
    wheels = {}
    for role in ("baseline", "marker"):
        dist = root / (role + "-dist")
        dist.mkdir()
        pip(builder, ["wheel", "--verbose", "--no-build-isolation", "--no-index", "--no-deps", "--wheel-dir", dist,
                      "--config-settings=cmake.version===4.5.1",
                      "--config-settings=cmake.define.USE_SYSTEM_LIBSOXR=OFF",
                      "--config-settings=cmake.define.BUILD_SHARED_LIBS=OFF",
                      "--config-settings=cmake.define.WITH_OPENMP=OFF",
                      "--config-settings=cmake.define.WITH_LSR_BINDINGS=OFF",
                      "--config-settings=cmake.define.BUILD_TESTS=OFF",
                      "--config-settings=cmake.define.PYSOXR_STUB_GEN=ON",
                      root / role], cwd, build_env)
        entries = list(dist.iterdir())
        require(len(entries) == 1 and entries[0].name == "soxr-1.2.0-cp312-abi3-win_amd64.whl", "unexpected build product")
        wheels[role] = entries[0]
        cli("soxr_source.py", ["inspect", "--wheel", wheels[role], "--variant", role, "--report", evidence / (role + "-wheel.json")], cwd, env)
        cli("soxr_source.py", ["materials", "--root", root / role, "--prepared-report", evidence / (role + "-prepared.json"),
                              "--report", evidence / (role + "-materials.json")], cwd, env)
        emit(evidence / (role + "-tools.json"), record_compiler(root / role, cmake))
    require(read(evidence / "baseline-tools.json") == read(evidence / "marker-tools.json"), "build tools differ")
    regression_commands = []
    for role in ("reference", "baseline", "marker"):
        runtime_root = root / (role + "-env")
        py = venv(runtime_root, "test", downloads, cwd, env)
        if role == "reference":
            package = root / "reference-package"
            ext = read(evidence / "reference-normalized.json")["extension"]
        else:
            pip(py, ["install", "--no-index", "--no-deps", "--only-binary=:all:", wheels[role]], cwd, env)
            pip(py, ["check"], cwd, env)
            package = runtime_root / "Lib/site-packages"
            ext = read(evidence / (role + "-wheel.json"))["extension"]
        common = ["--package-root", package, "--expected-extension-sha256", ext["sha256"],
                  "--expected-extension-bytes", str(ext["bytes"]), "--crt-dir", crt, "--expected-crt-sha256", CRT_SHA]
        cli("soxr_diagnostic.py", ["probe", "--role", role, *common, "--report", evidence / (role + "-probe.json")], cwd, env, py)
        regression_commands.append((py, ["regression", "--role", role, *common, "--tests-root",
                                          root / "baseline/tests", "--report", evidence / (role + "-regression.json")]))
    cli("soxr_diagnostic.py", ["compare", "--reference", evidence / "reference-probe.json", "--baseline", evidence / "baseline-probe.json",
                             "--marker", evidence / "marker-probe.json", "--report", evidence / "comparison.json"], cwd, env)
    failures = []
    for py, command in regression_commands:
        try:
            cli("soxr_diagnostic.py", command, cwd, env, py)
        except subprocess.CalledProcessError:
            failures.append(command[2])
    require(not failures, "upstream regression gate failed for: " + ", ".join(failures))
    emit(evidence / "execution.json", {"scope": "isolated SoXR diagnostic; no freeze, product selection or distribution",
                                       "runner_image": os.environ.get("ImageVersion"), "windows_version": platform.version(),
                                       "python": platform.python_version(), "arch": platform.machine(),
                                       "commit": os.environ.get("GITHUB_SHA"), "inputs": len(rows),
                                       "outcome": "completed", "reference_equivalence": "see comparison.json"})


if __name__ == "__main__":
    main()
