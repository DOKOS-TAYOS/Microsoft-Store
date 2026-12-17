"""Windows distribution entry point; no diagnostic or backend execution switches."""

from __future__ import annotations

import ctypes
import os
import sys
import winreg

from launch_editor import main as open_editor_window

_RUNTIME = r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"


def evergreen_available() -> bool:
    """Check the official Evergreen registry locations on x64 Windows."""
    for hive, view in (
        (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY),
        (winreg.HKEY_CURRENT_USER, 0),
    ):
        try:
            with winreg.OpenKey(hive, _RUNTIME, 0, winreg.KEY_READ | view) as key:
                value, kind = winreg.QueryValueEx(key, "pv")
            if kind == winreg.REG_SZ and isinstance(value, str):
                parts = value.split(".")
                if len(parts) == 4 and all(part.isdecimal() for part in parts):
                    if any(int(part) > 0 for part in parts):
                        return True
        except OSError:
            continue
    return False


def show_error(message: str) -> None:
    """Show an actionable error in a console-free executable."""
    ctypes.windll.user32.MessageBoxW(None, message, "Tensor Network Editor", 0x10)


def main() -> int:
    if not evergreen_available():
        show_error(
            "Microsoft Edge WebView2 Runtime is required. Install the Evergreen "
            "Runtime from Microsoft's official WebView2 download page, then reopen "
            "Tensor Network Editor. No download was started by this application."
        )
        return 1
    os.environ["MPLBACKEND"] = "Agg"
    # The frozen build excludes the legacy MSHTML and alternate GUI backends.
    # Do not silently downgrade to a different renderer.
    try:
        open_editor_window()
    except Exception:
        show_error(
            "Tensor Network Editor could not start or complete its session. "
            "Check that WebView2 Runtime is working and your local data directory "
            "is writable. No diagnostic report was sent."
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
