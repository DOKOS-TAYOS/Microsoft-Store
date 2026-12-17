"""Windows source preflight for the prospective Store edition (not an MSIX)."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def data_root() -> Path:
    """Use a per-user absolute directory, never the source or install directory."""
    value = os.environ.get("LOCALAPPDATA")
    if not value or not Path(value).is_absolute():
        raise RuntimeError("An absolute LOCALAPPDATA path is required.")
    return Path(value) / "TensorNetworkEditor"


def main() -> None:
    """Open the desktop editor from its pinned source with the desktop extra."""
    if sys.platform != "win32":
        raise RuntimeError("This preflight launcher targets Windows.")
    root = data_root()
    root.mkdir(parents=True, exist_ok=True)

    # Select the modern renderer prior to importing the editor or pywebview.
    # Installed acceptance must independently verify the actual loaded renderer.
    os.environ["PYWEBVIEW_GUI"] = "edgechromium"
    from tensor_network_editor import EditorLaunchOptions, EngineName, open_editor

    options = EditorLaunchOptions(
        ui_mode="pywebview",
        default_engine=EngineName.EINSUM_NUMPY,
        host="127.0.0.1",
        allow_remote=False,
        port=0,
        print_code=False,
        log_file_path=None,
        draft_path=root / "drafts" / "active.json",
        template_catalog_path=root / "templates.json",
        subnetwork_catalog_path=root / "subnetworks.json",
    )
    open_editor(options=options)


if __name__ == "__main__":
    main()
