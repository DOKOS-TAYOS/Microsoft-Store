# Tensor Network Editor: frozen Windows preflight

Diagnostic only. This freezes a console prototype from the same pinned upstream wheel as the [source preflight](../TensorNetworkEditor/README.md), with Python 3.12.10 x64 and PyInstaller 6.22.3. It does not produce an MSIX, reserve a Store name, sign, publish, or upload unpublished binaries. Do not distribute this executable; it contains the diagnostic entry point and has not passed the package/license review.

The dedicated [workflow](../../.github/workflows/tne-frozen-preflight.yml) builds in an isolated Windows virtual environment, collecting actual upstream static assets, pywebview resources and required dependencies, excluding optional tensor runtimes, Qt/CEF and Tk. It prints a native file/notice inventory and an inventory digest. The PyInstaller bundle is not assumed to be license complete. The resolved package list is evidence of this run, not a locked production dependency graph.

The executable runs the previously validated headless smoke from the frozen directory outside the source checkout. In an interactive Windows desktop, it also attempts the real native WebView2 window: the JavaScript bridge, initialized Cytoscape canvas and engine/format selectors populated by authenticated bootstrap must actually be present, then the window closes through the editor lifecycle. A noninteractive runner fails this targeted workflow rather than marking the native check successful. Native probe failures are not converted into success.

The probe uses a temporary synthetic per-user data root for the native smoke. Normal launch uses the existing launcher paths. It relies on the system Evergreen WebView2 Runtime, not a bundled browser. Follow [Microsoft's distribution guidance](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) before deciding the production supported OS/runtime route; no runtime installation is attempted here.

Run the exact commands in the workflow on a clean Windows x64 environment (replace runner paths for local execution), then:

```powershell
$exe = ".work/tne-frozen/dist/TensorNetworkEditorProbe/TensorNetworkEditorProbe.exe"
& $exe --headless-smoke
& $exe --native-smoke
```

Check exit status and expected success prints. Do not use real research data in the diagnostic build. No change to the original scientific repository or released Store apps is necessary.

Production next: evaluate frozen payload, licenses, and native-runtime strategy; remove diagnostic entry points; use the actual Partner Center identity and dedicated registry/manifest recipe; run installed functional acceptance with real WebView2, synthetic data and native dialogs. Do not treat successful headless or native startup as Store certification.
