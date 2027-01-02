"""Portable synthetic checks; no real installer, native build or provider calls."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import candidate_freeze as candidate
import freeze
import store_launcher


class CandidateTests(unittest.TestCase):
    def setUp(self) -> None:
        hub = freeze.HERE.parent.parent
        system_temp = Path(tempfile.gettempdir()).resolve()
        # Sandboxed runners may use the working directory as their temp root.
        base = hub.parent if system_temp == hub or hub in system_temp.parents else system_temp
        temp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.source = self.root / "source"
        self.source.mkdir()
        self.output = self.root / "output"
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "core.autocrlf", "false")
        for relative in (*freeze.RESOURCES, "requirements.txt", "constraints.txt", "scripts/desktop.py"):
            path = self.source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"def main(*, local_only=False): pass\n"
                             if relative == "scripts/desktop.py" else relative.encode())
        self.git("add", ".")
        self.git("commit", "-qm", "Synthetic candidate")
        self.git("remote", "add", "origin", candidate.REPOSITORY)
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.installer = self.root / "python-3.14.11-amd64.exe"
        self.installer.write_bytes(b"nonexecutable synthetic installer")
        self.wheelhouse = self.root / "wheelhouse"
        self.wheelhouse.mkdir()
        self.wheel = self.wheelhouse / "pyinstaller-6.22.3-py3-none-win_amd64.whl"
        with ZipFile(self.wheel, "w") as archive:
            archive.writestr("pyinstaller-6.22.3.dist-info/METADATA",
                             "Metadata-Version: 2.4\nName: PyInstaller\nVersion: 6.22.3\n")
        self.lock = self.root / "requirements.lock.txt"
        lock, _ = candidate.record_wheelhouse.record(self.wheelhouse, self.source / "requirements.txt")
        self.lock.write_bytes(lock.encode())
        self.pin = self.root / "candidate.json"
        self.data = {
            "repository": candidate.REPOSITORY, "commit": self.git("rev-parse", "HEAD"),
            "tree": self.git("rev-parse", "HEAD^{tree}"),
            "review": "https://github.com/DOKOS-TAYOS/message-extraction-pipeline/pull/999999",
            "purpose": "private release candidate", "python": "3.14.11",
            "python_installer_sha256": freeze.sha256(self.installer), "freezer": "6.22.3",
            "exclude_setuptools": False, "distribution_profile": candidate.DISTRIBUTION_PROFILE,
        }
        self.write_pin()

    def git(self, *args: str) -> str:
        return subprocess.check_output(["git", "-C", str(self.source), *args],
                                       encoding="utf-8").strip()

    def write_pin(self, **changes: object) -> None:
        self.pin.write_text(json.dumps(self.data | changes), encoding="utf-8")

    def prepare(self) -> tuple[dict, dict]:
        return candidate.prepare(self.source, self.output, self.pin, self.installer,
                                 self.wheelhouse, self.lock)

    def test_exact_plan_is_read_only(self) -> None:
        plan, inventory = self.prepare()
        self.assertEqual(plan["pin"], self.data)
        self.assertEqual(plan["wheel_lock_sha256"], freeze.sha256(self.lock))
        self.assertEqual(set(plan["resources_sha256"]), set(freeze.RESOURCES))
        self.assertEqual(inventory["wheels"][0]["sha256"], freeze.sha256(self.wheel))
        self.assertEqual(inventory["requirements_sha256"],
                         plan["dependency_inputs_sha256"]["requirements.txt"])
        self.assertEqual(plan["distribution_profile"], "keyless-local")
        self.assertEqual(plan["command"][-1], str(candidate.STORE_LAUNCHER))
        self.assertEqual(plan["recipe_sha256"]["store_launcher.py"], freeze.sha256(candidate.STORE_LAUNCHER))
        self.assertNotIn("launcher.py", plan["recipe_sha256"])
        self.assertIn("--onedir", plan["command"])
        self.assertNotIn("--exclude-module", plan["command"])
        self.assertFalse(self.output.exists())
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_plan_cli_does_not_create_output(self) -> None:
        proc = subprocess.run([sys.executable, str(Path(candidate.__file__)), "plan",
                               "--source", str(self.source), "--output", str(self.output),
                               "--pin", str(self.pin), "--installer", str(self.installer),
                               "--wheelhouse", str(self.wheelhouse), "--lock", str(self.lock)],
                              check=True, capture_output=True, encoding="utf-8")
        self.assertEqual(json.loads(proc.stdout)["pin"], self.data)
        self.assertFalse(self.output.exists())

    def cli_args(self, action: str) -> list[str]:
        return [str(Path(candidate.__file__)), action,
                "--source", str(self.source), "--output", str(self.output),
                "--pin", str(self.pin), "--installer", str(self.installer),
                "--wheelhouse", str(self.wheelhouse), "--lock", str(self.lock)]

    def test_freeze_and_verify_require_report_before_preparation(self) -> None:
        for action in ("freeze", "verify-install"):
            with self.subTest(action=action), patch.object(sys, "argv", self.cli_args(action)), \
                    patch.object(candidate, "prepare") as prepare, \
                    patch("sys.stderr"):
                with self.assertRaises(SystemExit) as exc:
                    candidate.main()
                self.assertEqual(exc.exception.code, 2)
                prepare.assert_not_called()
                self.assertFalse(self.output.exists())

    def test_verify_install_calls_binding_without_creating_output(self) -> None:
        class Distribution:
            def __init__(self, name, version):
                self.metadata = {"Name": name}
                self.version = version

            def locate_file(self, _):
                return Path(sys.prefix) / "Lib" / "site-packages"

        report = self.root / "pip-report.json"
        digest = "a" * 64
        args = self.cli_args("verify-install") + [
            "--install-report", str(report), "--install-report-sha256", digest]
        distributions = [Distribution("PyInstaller", "6.22.3"), Distribution("pip", "26.0")]
        with patch.object(sys, "argv", args), patch.object(candidate, "require_windows"), \
                patch.object(candidate.importlib.metadata, "distributions", return_value=distributions), \
                patch.object(candidate, "verify_report", return_value={"report_sha256": digest}) as verify, \
                patch("builtins.print"):
            candidate.main()
        verify.assert_called_once()
        self.assertEqual(verify.call_args.args[0:3], (report, digest, self.wheelhouse))
        self.assertFalse(self.output.exists())

    def test_binding_failure_blocks_freeze_before_output(self) -> None:
        report = self.root / "pip-report.json"
        args = self.cli_args("freeze") + [
            "--install-report", str(report), "--install-report-sha256", "a" * 64]
        distribution = types.SimpleNamespace(metadata={"Name": "PyInstaller"}, version="6.22.3",
                                              locate_file=lambda _: Path(sys.prefix) / "Lib")
        with patch.object(sys, "argv", args), patch.object(candidate, "require_windows"), \
                patch.object(candidate.importlib.metadata, "distributions", return_value=[distribution]), \
                patch.object(candidate, "verify_report", side_effect=ValueError("Invalid report")):
            with self.assertRaisesRegex(ValueError, "Invalid report"):
                candidate.main()
        self.assertFalse(self.output.exists())

    def test_never_accepts_historical_or_incomplete_pin(self) -> None:
        for changes in ({"commit": freeze.PIN["commit"]}, {"purpose": "unmerged diagnostic only"},
                        {"python": "3.12.10"}, {"python": "3.14.11t"},
                        {"exclude_setuptools": "false"}, {"tree": "short"},
                        {"repository": "https://example.invalid/repo"}, {"distribution_profile": "full"}, {"extra": 1}):
            with self.subTest(changes=changes):
                self.write_pin(**changes)
                with self.assertRaises(ValueError):
                    self.prepare()
        self.pin.write_text('{"purpose":"a","purpose":"b"}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.prepare()

    def test_rejects_not_integrated_or_wrong_origin(self) -> None:
        self.git("update-ref", "-d", "refs/remotes/origin/main")
        with self.assertRaisesRegex(ValueError, "not proven integrated"):
            self.prepare()
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("remote", "set-url", "origin", "https://example.invalid/other.git")
        with self.assertRaisesRegex(ValueError, "canonical source origin"):
            self.prepare()

    def test_rejects_clean_unmerged_commit_even_with_valid_main_ref(self) -> None:
        self.git("commit", "--allow-empty", "-qm", "Unmerged change")
        self.write_pin(commit=self.git("rev-parse", "HEAD"))
        with self.assertRaisesRegex(ValueError, "not proven integrated"):
            self.prepare()

    def test_refuses_changed_source(self) -> None:
        self.write_pin(tree="0" * 40)
        with self.assertRaisesRegex(ValueError, "candidate pin"):
            self.prepare()
        self.write_pin()
        (self.source / "untracked").touch()
        with self.assertRaisesRegex(ValueError, "pristine"):
            self.prepare()

    def test_refuses_mismatched_installer(self) -> None:
        self.installer.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "installer SHA-256"):
            self.prepare()

    def test_refuses_changed_wheel_and_wrong_freezer(self) -> None:
        self.write_pin(freezer="6.22.2")
        with self.assertRaisesRegex(ValueError, "exact reviewed freezer"):
            self.prepare()
        self.write_pin()
        with ZipFile(self.wheel, "a") as archive:
            archive.writestr("payload.txt", "changed bytes")
        with self.assertRaisesRegex(ValueError, "exact recorded lock"):
            self.prepare()

    def test_optional_setuptools_trial_is_explicit(self) -> None:
        self.write_pin(exclude_setuptools=True)
        plan, _ = self.prepare()
        command = plan["command"]
        self.assertEqual(command[command.index("--exclude-module") + 1], "setuptools")
        self.assertEqual(command[-1], str(candidate.STORE_LAUNCHER))
        self.assertFalse(self.output.exists())

    def test_refuses_missing_profile_api_even_if_integrated(self) -> None:
        (self.source / "scripts/desktop.py").write_text("def main(): pass\n")
        self.git("add", "scripts/desktop.py")
        self.git("commit", "-qm", "Old entrypoint")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.write_pin(commit=self.git("rev-parse", "HEAD"), tree=self.git("rev-parse", "HEAD^{tree}"))
        with self.assertRaisesRegex(ValueError, "optional main"):
            self.prepare()

    def test_store_wrapper_forces_profile_without_parsing_arguments(self) -> None:
        desktop = types.ModuleType("scripts.desktop")
        scripts = types.ModuleType("scripts")
        scripts.desktop = desktop
        calls = []
        desktop.main = lambda *, local_only=False: calls.append(local_only)
        with patch.dict(sys.modules, {"scripts": scripts, "scripts.desktop": desktop}), \
                patch.object(sys, "argv", ["MessageExtractionPipeline.exe", "--full", "--cloud"]):
            store_launcher.main()
        self.assertEqual(calls, [True])

    def test_store_wrapper_never_falls_back_to_full_mode(self) -> None:
        desktop = types.ModuleType("scripts.desktop")
        scripts = types.ModuleType("scripts")
        scripts.desktop = desktop
        calls = []
        desktop.main = lambda: calls.append("full")
        with patch.dict(sys.modules, {"scripts": scripts, "scripts.desktop": desktop}):
            with self.assertRaises(TypeError):
                store_launcher.main()
        self.assertEqual(calls, [])

    def test_output_must_be_disjoint_and_new(self) -> None:
        for path in (self.source / "out", self.wheelhouse / "out", self.root,
                     freeze.HERE / "out"):
            with self.subTest(path=path):
                self.output = path
                with self.assertRaises(ValueError):
                    self.prepare()
        self.output = self.root / "out"
        self.output.mkdir()
        with self.assertRaisesRegex(ValueError, "already exist"):
            self.prepare()

    def test_rejects_non_windows_build(self) -> None:
        with patch.object(candidate.sys, "platform", "linux"):
            with self.assertRaisesRegex(ValueError, "regular Windows x64 CPython"):
                candidate.require_windows(self.data)


if __name__ == "__main__":
    unittest.main()
