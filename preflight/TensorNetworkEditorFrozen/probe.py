"""Disposable frozen desktop preflight, not a production Store entry point."""

from __future__ import annotations

import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

# Force a noninteractive Matplotlib renderer for image exports.
os.environ["MPLBACKEND"] = "Agg"
import launch_editor


def native_smoke() -> None:
    """Open the real upstream window, test JS bootstrap, then close normally."""
    os.environ["PYWEBVIEW_GUI"] = "edgechromium"
    import webview

    original_start = webview.start
    completed = threading.Event()
    failures: list[str] = []

    def inspect_window(window) -> None:
        try:
            if not window.events.loaded.wait(40):
                raise RuntimeError("The native WebView never finished loading.")
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                # The ready text is emitted only after the actual bootstrap and
                # graph initialization. Check the real WebView2 bridge as well.
                ready = window.evaluate_js(
                    """Boolean(window.chrome && window.chrome.webview &&
                    window.pywebview && window.pywebview.api &&
                    typeof window.pywebview.api.save_text_file === 'function' &&
                    typeof window.cytoscape === 'function' &&
                    document.title === 'Tensor Network Editor' &&
                    document.body.innerText.includes('Editor ready.'))"""
                )
                if ready is True:
                    print("Native WebView2 bridge and editor bootstrap passed.", flush=True)
                    break
                time.sleep(0.5)
            else:
                raise RuntimeError("The real WebView2 editor did not reach ready state.")
        except Exception as exc:
            failures.append(f"{type(exc).__name__}: {exc}")
        finally:
            completed.set()
            window.destroy()

    def start_with_probe(func, window, *args, **kwargs):
        def run(window):
            threading.Thread(target=inspect_window, args=(window,), daemon=True).start()
            return func(window)

        return original_start(run, window, *args, **kwargs)

    with tempfile.TemporaryDirectory(prefix="tne-native-probe-") as directory:
        with (
            patch.object(launch_editor, "data_root", return_value=Path(directory)),
            patch.object(webview, "start", side_effect=start_with_probe),
        ):
            launch_editor.main()
    if not completed.is_set():
        raise RuntimeError("The editor closed before the native probe ran.")
    if failures:
        raise RuntimeError("; ".join(failures))
    print("Native window closed through the actual editor lifecycle.", flush=True)


def main() -> None:
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        raise RuntimeError("Run the Windows frozen prototype, not this source file.")
    arguments = sys.argv[1:]
    if arguments == ["--headless-smoke"]:
        import smoke_source

        smoke_source.main()
    elif arguments == ["--native-smoke"]:
        native_smoke()
    elif not arguments:
        launch_editor.main()
    else:
        raise SystemExit("Expected no arguments, --headless-smoke, or --native-smoke.")


if __name__ == "__main__":
    main()
