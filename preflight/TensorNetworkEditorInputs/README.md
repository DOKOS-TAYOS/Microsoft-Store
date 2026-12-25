# TNE maintained-runtime input verification (portable)

This is a candidate-input preflight, not a new Store build recipe. The historical
Python 3.12.10 freeze and its source-archive guard remain unchanged. The proposed
conventional CPython 3.14 candidate must use independently reviewed and
hash-locked wheels, including the privately built `proxy-tools` 0.1.0 wheel.
The original PyPI sdist and the derived wheel have different SHA-256 identities;
the pip installation report must describe the wheel, not pretend it was the sdist.

Run the passive, synthetic unit tests from the hub root on Linux or Windows:

```bash
python -m unittest discover -s preflight/TensorNetworkEditorInputs -v
```

Once complete candidate input preparation is authorized, prefer the reviewed
fixed official Pillow wheel when available. The [owner-selected conditional
route](../PillowApplicability/README.md) applies if the affected official wheel
is still needed for a separately approved private build. Retain the exact reviewed original sdist, approved derived-wheel
digest, independently locked build inputs and build log. Use a fresh, isolated
candidate venv with a genuine offline, hash-checked installation report. From
the hub root, in that venv, set the three paths and expected digest to the actual
private artifacts and the independently approved lock entry:

```powershell
$sdist = '<reviewed original proxy-tools sdist>'
$wheel = '<retained derived proxy-tools wheel>'
$wheelSha = '<SHA-256 from independently reviewed runtime lock>'
$report = '<actual pip install report>'
python preflight/TensorNetworkEditorInputs/verify_proxy_tools_wheel.py $sdist $wheel $wheelSha $report proxy-tools-binding.json
```

Run with the candidate venv's Python (activate it or use its exact interpreter).
The helper refuses a missing or mismatched digest, unsafe or unexpected wheel
files, invalid RECORD, metadata mismatch, report without the exact derived
wheel, installed module outside the venv or source-module/notice mismatch.
It reads only the installed file via distribution metadata, never imports
`proxy_tools`, and emits sanitized identity evidence without URLs or host paths.
A success does not prove causal reproduction of the build, verify the entire
wheelhouse, grant third-party redistribution rights, or authorize a freeze.
Keep full wheelhouse/hash/notice and build-source review separate; the future
CP314 runtime capture must bind this result before approving a production recipe
rather than weakening the historical `capture_runtime` sdist check.

## Bind the actual TNE application wheel to the reviewed source

Build the privately retained application wheel only from a new, empty source
workspace populated from the independently reviewed Git tree (for example via
`git archive`). Never reuse a previous `build/`, `dist/` or egg-info directory.
A successfully built wheel, correct filename or matching Git checkout alone
can conceal stale source bytes from an earlier build. Use Git and the existing
reviewed `packaging` build-tool dependency; no additional runtime dependency.

Before installation, compare the actual source wheel SHA-256 from the separately
reviewed runtime lock and the exact Git tree from the source review:

```powershell
python preflight/TensorNetworkEditorInputs/verify_source_wheel.py <source-repository> <reviewed-tree-sha1> <retained-app-wheel> <reviewed-wheel-sha256> <new-source-wheel-binding.json>
```

This checks every tracked package member (including static JavaScript, CSS,
HTML and the icon), both exact source notice files, pure-Python wheel tags,
version, dependency/extra metadata, entry points, generated metadata roster,
and every RECORD row. Git objects, not a mutable checkout, establish identity.
Only exact byte equality is accepted; review any line-ending or content delta
rather than normalizing it silently. The tool neither builds nor installs the
wheel, proves causal build provenance, nor authorizes a freeze or release.
The report binds the application wheel digest to the selected source tree; use
that same application digest in the independent runtime lock and installation
review below. Do not select a review-only tree as a production release pin.

## Reconcile the complete actual runtime installation

Before installing freezer/build-only tools, preserve the independently reviewed
runtime SHA-256 lock, including the actual app wheel, and perform one offline,
hash-checked runtime installation in the dedicated conventional Windows CPython
3.14.11 x64 venv. The lock format is one canonical name, exact version and SHA
per line: `package-name==version --hash=sha256:<64 lowercase hex characters>`.
All runtime wheels must have been acquired and reviewed separately. Reuse the
existing portable [wheelhouse recorder](../TransToolsMSIX/record_wheelhouse.py)
and [wheel inspector](../TransToolsMSIX/inspect_locked_wheels.py) with dedicated
TNE inputs, never a TransTools lock. No source build or pip resolution is
authorized by this helper.

After the proxy-tools check above, with that same venv:

```powershell
python preflight/TensorNetworkEditorInputs/verify_runtime_install.py <reviewed-runtime-lock> <actual-pip-report> <proxy-tools-binding.json> <new-runtime-review.json>
```

The check requires the selected conventional CP314 host/venv, an exact
wheel-only offline installation report (no source or remote inputs), the same
locked version roster in the actual venv plus the separately recorded bootstrap
pip, the matching proxy-tools proof bound to this installation, and a passing
`pip check`. It records notice-file names, byte lengths and SHA-256 (not their
contents or private paths), and flags missing wheel notices for review.
It does not compare every installed binary/source byte with its wheel or
replace the independent wheelhouse, installed payload, native, license-text,
security, source, and release review. Preserve the actual reviewed notice
texts separately; do not treat a notice hash as redistribution clearance.
No build tools or optional tensor-network backends enter this runtime lock.
If the input scope or interpreter changes, review the exact delta rather than
relaxing the checks or borrowing the historical CP312 pins.
