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

Once a complete candidate input preparation is authorized and there is a fixed
Pillow wheel, retain the exact reviewed original sdist, approved derived-wheel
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
