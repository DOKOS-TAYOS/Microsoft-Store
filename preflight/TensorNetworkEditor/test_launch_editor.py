"""Isolated configuration tests; no GUI or tensor backend is imported."""

from __future__ import annotations

import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import launch_editor


class LaunchConfigurationTests(unittest.TestCase):
    def test_requires_absolute_appdata(self):
        for environment in ({}, {"LOCALAPPDATA": "relative"}):
            with self.subTest(environment=environment):
                with patch.dict(os.environ, environment, clear=True):
                    with self.assertRaises(RuntimeError):
                        launch_editor.data_root()

    def test_open_editor_with_local_paths_and_no_file_logging(self):
        with tempfile.TemporaryDirectory() as temporary:
            engine = object()
            editor = types.ModuleType("tensor_network_editor")
            editor.EngineName = types.SimpleNamespace(EINSUM_NUMPY=engine)
            editor.EditorLaunchOptions = Mock(return_value=object())
            editor.open_editor = Mock()
            root = Path(temporary) / "TensorNetworkEditor"
            with (
                patch.dict(os.environ, {"LOCALAPPDATA": temporary, "PYWEBVIEW_GUI": "mshtml"}),
                patch.object(sys, "platform", "win32"),
                patch.dict(sys.modules, {"tensor_network_editor": editor}),
            ):
                launch_editor.main()
                self.assertEqual(os.environ["PYWEBVIEW_GUI"], "edgechromium")
            self.assertTrue(root.is_dir())
            editor.EditorLaunchOptions.assert_called_once_with(
                ui_mode="pywebview",
                default_engine=engine,
                host="127.0.0.1",
                allow_remote=False,
                port=0,
                print_code=False,
                log_file_path=None,
                draft_path=root / "drafts" / "active.json",
                template_catalog_path=root / "templates.json",
                subnetwork_catalog_path=root / "subnetworks.json",
            )
            editor.open_editor.assert_called_once_with(
                options=editor.EditorLaunchOptions.return_value
            )

    def test_non_windows_rejected(self):
        with patch.object(sys, "platform", "linux"):
            with self.assertRaises(RuntimeError):
                launch_editor.main()


if __name__ == "__main__":
    unittest.main()
