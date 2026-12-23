"""Distribution entry point: retain console pipes for the isolated HTTP worker."""

import base64
import hashlib
import json
import math
import sys
import subprocess
import tempfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener


def diagnostic() -> None:
    """Exercise exact bundled resources and real loopback; never use real data or models."""
    import certifi
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import AuthorizedSession
    from marketing_web_analytics.desktop import LocalServer, create_desktop_demo, dataset_from_folder
    if not (InstalledAppFlow and AuthorizedSession and Path(certifi.where()).is_file()):
        raise RuntimeError("Missing local Google authentication resources")

    with tempfile.TemporaryDirectory(prefix="mwa-synthetic-") as temporary:
        folder = create_desktop_demo(Path(temporary))
        paths = (folder / "graph.json", folder / "analytics.sqlite")
        before = [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
        panel = LocalServer(dataset_from_folder(folder))
        try:
            if not panel.address.startswith("http://127.0.0.1:"):
                raise RuntimeError("Not an IPv4 loopback server")
            opener = build_opener(ProxyHandler({}))
            try:
                opener.open(panel.address, timeout=5).close()
            except HTTPError as exc:
                code = exc.code
                exc.close()
                if code != 401:
                    raise RuntimeError("Expected authenticated panel") from None
            else:
                raise RuntimeError("Unauthenticated panel accepted")
            auth = "Basic " + base64.b64encode(f"operator:{panel.password}".encode()).decode()

            def get(endpoint: str) -> bytes:
                with opener.open(Request(panel.address + endpoint, headers={"Authorization": auth}), timeout=10) as response:
                    return response.read()

            if not get("") or not get("assets/viewer.js") or not get("assets/portable.css"):
                raise RuntimeError("Missing viewer resources")
            sites = json.loads(get("api/v1/sites"))
            if len(sites) != 1 or sites[0]["id"] != "local" or not sites[0]["has_analytics"]:
                raise RuntimeError("Synthetic dataset not available")
            metrics = json.loads(get("api/v1/sites/local/metrics?start=2026-11-01&end=2026-11-02&group=total"))
            items = metrics.get("items", [])
            if (len(items) != 1 or items[0]["clicks"] != 29 or items[0]["impressions"] != 570
                    or not math.isclose(items[0]["ctr"], 29 / 570, abs_tol=1e-12)
                    or not math.isclose(items[0]["position"], 3230 / 570, abs_tol=1e-12)):
                raise RuntimeError("Synthetic metrics oracle failed")
            if json.loads(get("api/v1/ai/providers")) != [] or json.loads(get("api/v1/analysis/config")) != {"enabled": False}:
                raise RuntimeError("Optional inference/analysis unexpectedly available")
        finally:
            panel.stop()
        # Completed days have no authorization or network requirement. Verify the frozen
        # collection worker can consume the local database without real credentials.
        command = ([sys.executable, "--mwa-gsc-worker"] if getattr(sys, "frozen", False) else
                   [sys.executable, "-m", "marketing_web_analytics.desktop", "--mwa-gsc-worker"])
        subprocess.run([*command, "collect-gsc", "--client-secrets", str(folder / "absent.json"),
                        "--database", str(paths[1]), "--property", "sc-domain:example.com",
                        "--start", "2026-11-01", "--end", "2026-11-02", "--confirm-authorized", "--resume"],
                       capture_output=True, check=True, timeout=30)
        if panel.running or before != [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]:
            raise RuntimeError("Panel failed to stop or mutated source data")
    print(json.dumps({"synthetic_loopback": "PASS", "auth": "PASS", "web_assets": "PASS",
                      "read_only": "PASS", "model_profiles": 0, "analysis": "disabled",
                      "shutdown": "PASS", "gsc_resume_no_credentials": "PASS", "google_libraries": "imported", "metrics_oracle": {"clicks": 29, "impressions": 570}}))


def main() -> int:
    if sys.argv[1:] == ["--mwa-diagnostic"]:
        diagnostic()
        return 0
    from marketing_web_analytics.desktop import main as upstream_main
    return upstream_main()


if __name__ == "__main__":
    raise SystemExit(main())
