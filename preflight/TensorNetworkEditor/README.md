# Tensor Network Editor: Windows source preflight

This is a source launcher experiment, not the production Store recipe. The upstream pin for the experiment is [bf42778b909861884142192a69e7a278b016a773](https://github.com/DOKOS-TAYOS/Tensor-Network-Editor/commit/bf42778b909861884142192a69e7a278b016a773) (1.1.1). Do not use a mutable main branch to interpret evidence.

The launcher uses the existing pywebview entry point, requests Edge Chromium via the [documented renderer selector](https://pywebview.flowrl.com/guide/web_engine), uses loopback with an ephemeral port, and puts draft and personal catalogs in a dedicated per-user local directory. It selects NumPy einsum code generation by default, not an installed tensor-network backend. This does not disable code generation for other engines or prove that every feature operates without their packages. The directory is provisional: prove MSIX writable-location behavior, multiple-app-instance behavior and migration before promoting it into the production recipe. Do not mix with real research data in the preflight.

## Run on a clean Windows environment (not executed yet)

From the repository root, in PowerShell, with Git and Python 3.12:

```powershell
git clone https://github.com/DOKOS-TAYOS/Tensor-Network-Editor.git .work/tne-preflight
git -C .work/tne-preflight checkout --detach bf42778b909861884142192a69e7a278b016a773
py -3.12 -m venv .work/tne-preflight-venv
$python = ".work/tne-preflight-venv/Scripts/python.exe"
& $python -m pip install ".work/tne-preflight[desktop]"
& $python -m pip check
& $python -m pip list --format=json
& $python preflight/TensorNetworkEditor/launch_editor.py
```

Check every command's exit code. Use a disposable user/profile, no actual research data, no existing checkout overwrite. Install no optional numerical backend extras. This is intentionally not a production reproducibility constraint set; capture resolved versions and hashes during recipe design. Inspect the actual renderer/runtime, real static asset loading, local ephemeral server lifetime and writable paths. WebView2 must be serviced and available on the supported Windows targets; do not silently accept MSHTML. If absent, determine a supported acquisition/redistribution route before any MSIX delivery.

Verify using synthetic networks: templates and manual drawing; JSON save/reopen; code preview/export to each supported target without executing generated backend code; automatic vs manual contraction plan comparison, benchmark table/CSV, contractor generation and partial contraction frontier where available; native export dialog; draft recovery and clearing, template/subnetwork catalogs; normal closes and port release. Record which benchmarks are analytical estimates versus measurements; never claim backend execution where absent. Verify optional backends are absent from dependency inventory and loaded modules. Check outgoing traffic separately from loopback.

## Configuration-only test

```powershell
python -m unittest discover -s preflight/TensorNetworkEditor -v
```

These tests replace the editor module with a mock, so they check launch options and paths only. The dedicated `TNE source preflight` workflow installs the pinned upstream wheel with the desktop extra and runs `smoke_source.py` to verify the real dependency closure, launcher API with a mocked window, source server startup, key static assets, access-control rejection and server shutdown, plus synthetic MPS JSON roundtrip, generation and Python syntax validation for the five built-in targets without executing their code, automatic planner estimates and benchmark CSV. No GUI is opened, no Store candidate is built, and no artifacts are uploaded. Actual native renderer/window and functional workflows still require validation. This directory is deliberately outside the production apps registry and existing packaging CI triggers; do not wire it into a release until the source preflight passes and the real Partner Center identity is known.
