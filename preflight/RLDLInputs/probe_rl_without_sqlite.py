"""Small RegressionLab source-only SQLite exclusion probe.

Use a disposable source checkout with the reviewed adapter applied. Never
point at an installed Store app. No PyInstaller or MSIX work is performed.
"""

from __future__ import annotations

import argparse
import csv
import importlib
import importlib.abc
import importlib.metadata
import json
import os
import platform
import struct
import sys
import sysconfig
import tempfile
from pathlib import Path

BLOCKED = {"sqlite3", "_sqlite3"}
REFERENCE = Path(__file__).resolve().parent


class SQLiteBlocker(importlib.abc.MetaPathFinder):
    """Treat the SQLite modules as unavailable even if installed in CPython."""

    def __init__(self) -> None:
        self.attempts: set[str] = set()

    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".", 1)[0] in BLOCKED:
            self.attempts.add(fullname)
            raise ModuleNotFoundError(
                f"SQLite deliberately unavailable: {fullname}", name=fullname
            )


def loaded_sqlite() -> list[str]:
    return sorted(name for name in sys.modules if name.split(".", 1)[0] in BLOCKED)


def candidate_versions() -> dict[str, str]:
    lock = REFERENCE / "rl-evidence" / "requirements.lock.txt"
    return dict(
        line.split()[0].split("==", 1)
        for line in lock.read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    )


def probe(source: Path, require_candidate: bool) -> dict:
    versions = candidate_versions()
    installed = {}
    for package in versions:
        try:
            installed[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            installed[package] = None
    target = (
        sys.platform == "win32"
        and sys.version_info[:3] == (3, 14, 11)
        and struct.calcsize("P") == 8
        and platform.machine().lower() in {"amd64", "x86_64"}
        and platform.python_implementation() == "CPython"
        and not sysconfig.get_config_var("Py_GIL_DISABLED")
    )
    exact = target and installed == versions
    if require_candidate and not exact:
        raise RuntimeError(f"Unexpected candidate environment: {installed}")
    if loaded_sqlite():
        raise RuntimeError("SQLite was loaded before the probe")
    blocker = SQLiteBlocker()
    sys.meta_path.insert(0, blocker)
    # Check that both names really are unavailable before importing app code.
    for name in sorted(BLOCKED):
        try:
            importlib.import_module(name)
        except ModuleNotFoundError as e:
            if e.name != name:
                raise
        else:
            raise RuntimeError(f"SQLite import was not blocked: {name}")
    blocker.attempts.clear()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(source / "src"))
    os.chdir(source)
    with tempfile.TemporaryDirectory(prefix="rl-sqlite-probe-") as tmp:
        root = Path(tmp)
        os.environ["MPLBACKEND"] = "Agg"
        os.environ["MPLCONFIGDIR"] = str(root / "matplotlib")
        import main_program  # noqa: F401
        import numpy as np
        import openpyxl
        from fitting.functions.polynomials import fit_linear_function_with_n
        from loaders.data_loader import load_data
        from plotting.plot_utils import create_plot

        rows = [
            ("x", "ux", "y", "uy"),
            (1, 0.1, 5.1, 0.2),
            (2, 0.1, 6.8, 0.2),
            (3, 0.1, 9.2, 0.2),
            (4, 0.1, 10.8, 0.2),
            (5, 0.1, 13.1, 0.2),
        ]
        csv_path = root / "synthetic.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as stream:
            csv.writer(stream).writerows(rows)
        xlsx_path = root / "synthetic.xlsx"
        workbook = openpyxl.Workbook()
        for row in rows:
            workbook.active.append(row)
        workbook.save(xlsx_path)
        workbook.close()
        csv_data = load_data(str(csv_path), "csv")
        xlsx_data = load_data(str(xlsx_path), "xlsx")
        np.testing.assert_allclose(
            csv_data.to_numpy(dtype=float), xlsx_data.to_numpy(dtype=float)
        )
        _, predicted, equation, fit_info = fit_linear_function_with_n(
            csv_data, "x", "y"
        )
        if fit_info is None:
            raise RuntimeError("Missing fit info")
        np.testing.assert_allclose(
            predicted, 2 * csv_data["x"] + 3, rtol=1e-5, atol=1e-5
        )
        plot = root / "fit.png"
        create_plot(
            csv_data["x"],
            csv_data["y"],
            csv_data["ux"],
            csv_data["uy"],
            predicted,
            "SQLite exclusion check",
            "x",
            "y",
            output_path=plot,
            fit_info=fit_info,
        )
        if plot.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n" or plot.stat().st_size <= 100:
            raise RuntimeError("Invalid generated plot")
        if loaded_sqlite():
            raise RuntimeError(f"Unexpected loaded SQLite modules: {loaded_sqlite()}")
        return {
            "status": "PASS",
            "scope": "representative source imports, CSV/XLSX load, regression and PNG only; not frozen inclusion",
            "python": platform.python_version(),
            "platform": sys.platform,
            "exact_candidate_versions": exact,
            "versions": installed,
            "rows": len(csv_data),
            "fit_equation": equation,
            "fit_params": [float(x) for x in fit_info["params"]],
            "png_bytes": plot.stat().st_size,
            "sqlite_import_attempts": sorted(blocker.attempts),
            "sqlite_loaded": loaded_sqlite(),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument(
        "--require-candidate",
        action="store_true",
        help="Require exact diagnostic Windows x64 CP314.11 package versions",
    )
    args = parser.parse_args()
    source = args.source.resolve()
    if (
        not (source / "src/main_program.py").is_file()
        or not (source / "pyproject.toml").is_file()
    ):
        raise ValueError("Not a RegressionLab source checkout")
    print(json.dumps(probe(source, args.require_candidate), indent=2))


if __name__ == "__main__":
    main()
