"""Exercise the actual pinned, installed upstream wheel without opening a GUI."""

from __future__ import annotations

import csv
import importlib.metadata
import json
import socket
import tempfile
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

import tensor_network_editor as tne
import webview
from tensor_network_editor.app.server import EditorServer
from tensor_network_editor.app.session import EditorSession
from tensor_network_editor.cli import main as cli_main

import launch_editor

EXCLUDED = ("torch", "tensorflow", "tensornetwork", "quimb", "tensorkrowch")


def check_dependencies() -> None:
    for name in EXCLUDED:
        try:
            importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            continue
        raise AssertionError(f"Unexpected optional backend installed: {name}")
    assert callable(webview.start), "pywebview import failed"


def expect_forbidden(opener, request: Request) -> None:
    try:
        with opener.open(request, timeout=5):
            raise AssertionError("Unexpected access to protected route")
    except HTTPError as exc:
        if exc.code != 403:
            raise


def check_scientific_workflows(root: Path) -> None:
    """Check headless editor features without executing any generated backend code."""
    spec = tne.build_template_spec("mps")
    assert len(spec.tensors) >= 2
    path = root / "synthetic_mps.json"
    tne.save_spec(spec, path=path)
    reopened = tne.load_spec(path)
    assert len(reopened.tensors) == len(spec.tensors)
    assert len(reopened.edges) == len(spec.edges)
    for engine in tne.EngineName:
        generated = tne.generate_code(reopened, engine=engine)
        assert generated.code.strip(), engine
        compile(generated.code, f"{engine.value}.py", "exec")
    automatic = tne.analyze_contraction(reopened).automatic_full
    assert automatic.steps and automatic.summary.total_estimated_flops > 0
    csv_path = root / "benchmark.csv"
    assert cli_main(["benchmark", str(path), "--dtype", "float32",
                     "--format", "csv", "--output", str(csv_path)]) == 0
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.reader(stream))
    assert len(rows) >= 2 and len(rows[0]) >= 2
    print(f"MPS JSON roundtrip, {len(tne.EngineName)} code targets (syntax only), "
          f"automatic planner ({automatic.summary.total_estimated_flops} estimated FLOPs) "
          f"and benchmark CSV ({len(rows) - 1} rows) passed.")


def main() -> None:
    check_dependencies()
    # Use real upstream EditorLaunchOptions with a mocked window entry point.
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        with (
            patch.object(launch_editor, "data_root", return_value=root),
            patch.object(tne, "open_editor") as open_editor,
        ):
            launch_editor.main()
        options = open_editor.call_args.kwargs["options"]
        assert isinstance(options, tne.EditorLaunchOptions)
        assert options.ui_mode == "pywebview"
        assert options.host == "127.0.0.1" and not options.allow_remote
        assert options.port == 0 and options.log_file_path is None
        session = EditorSession(
            default_engine=options.default_engine,
            draft_path=options.draft_path,
            template_catalog_path=options.template_catalog_path,
            subnetwork_catalog_path=options.subnetwork_catalog_path,
        )
        server = EditorServer(session, host=options.host, port=options.port)
        server.start()
        address = urlsplit(server.base_url)
        try:
            assert address.hostname == "127.0.0.1" and address.port
            opener = build_opener(ProxyHandler({}))
            for asset in ("/", "/app.css", "/js/main.js", "/vendor/cytoscape.min.js", "/favicon.ico"):
                with opener.open(server.base_url + asset, timeout=5) as response:
                    assert response.status == 200 and response.read(), asset
            expect_forbidden(opener, Request(server.base_url + "/api/bootstrap"))
            header = {"X-TNE-Session-Token": server.api_token}
            with opener.open(Request(server.base_url + "/api/bootstrap", headers=header), timeout=5) as r:
                bootstrap = json.load(r)
            assert bootstrap["default_engine"] == "einsum_numpy"
            expect_forbidden(
                opener,
                Request(
                    server.base_url + "/api/cancel",
                    data=b"{}",
                    headers={**header, "Origin": "https://example.invalid", "Content-Type": "application/json"},
                ),
            )
            assert not session.is_finished()
        finally:
            server.stop()
        with socket.socket() as connection:
            connection.settimeout(3)
            assert connection.connect_ex(("127.0.0.1", address.port)) != 0
        check_scientific_workflows(root)
    print("Source wheel: desktop import, dependency exclusion, launcher API, static assets, token/origin rejection and server shutdown passed.")


if __name__ == "__main__":
    main()
