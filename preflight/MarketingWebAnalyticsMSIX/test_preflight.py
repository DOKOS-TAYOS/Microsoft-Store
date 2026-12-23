"""Scope contract tests; no Windows freeze, internet or Google credentials."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import launcher
import preflight


class ScopeTests(unittest.TestCase):
    def test_requirements_explicit_scope(self) -> None:
        with tempfile.TemporaryDirectory() as work:
            source = Path(work)
            (source / "pyproject.toml").write_text(
                '[project]\ndependencies = []\n[project.optional-dependencies]\n'
                'server = ["fastapi>=0.163.2,<1", "uvicorn>=0.32,<1"]\n', encoding="utf-8")
            (source / "requirements-gsc.txt").write_text(
                "# Optional Google libraries\ngoogle-auth-oauthlib==1.5.0\n", encoding="utf-8")
            core = preflight.requirements(source, "core")
            google = preflight.requirements(source, "google")
            self.assertNotIn("google", core)
            self.assertIn("google-auth-oauthlib==1.5.0\n", google)
            self.assertIn("PyInstaller==6.22.3", core)
            self.assertEqual(google.replace("# Optional Google libraries\n", "").replace(
                "google-auth-oauthlib==1.5.0\n", ""), core)
            with self.assertRaises(ValueError):
                preflight.requirements(source, "other")
            (source / "requirements-gsc.txt").write_text("different-dependency\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                preflight.requirements(source, "core")

    def test_wheel_closure_fail_closed(self) -> None:
        preflight.check_scope({"fastapi": "0.1"}, "core")
        for name in ("google-auth", "google-cloud-api", "oauthlib", "requests-oauthlib"):
            with self.assertRaises(ValueError):
                preflight.check_scope({name: "1"}, "core")
        with self.assertRaises(ValueError):
            preflight.check_scope({}, "google")
        preflight.check_scope({name: "1" for name in preflight.GOOGLE_DISTRIBUTIONS}, "google")
        with self.assertRaises(ValueError):
            preflight.check_scope({}, "other")

    def test_core_worker_refused_without_loading_product(self) -> None:
        stderr = io.StringIO()
        with patch.object(launcher.sys, "argv", ["launcher", "--mwa-gsc-worker"]), \
                patch.object(launcher, "google_available", return_value=False), \
                contextlib.redirect_stderr(stderr):
            self.assertEqual(launcher.main(), 2)
        self.assertIn("Google collection is unavailable", stderr.getvalue())

    def test_diagnostic_scope_explicitly_passed(self) -> None:
        with patch.object(launcher.sys, "argv", ["launcher", "--mwa-diagnostic", "core"]), \
                patch.object(launcher, "diagnostic") as diagnostic:
            self.assertEqual(launcher.main(), 0)
        diagnostic.assert_called_once_with("core")


if __name__ == "__main__":
    unittest.main()
