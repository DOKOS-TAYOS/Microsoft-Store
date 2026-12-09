# Local-only preparation of unsigned MSIX candidates. Never uploads, signs,
# installs or submits packages. Run in PowerShell 7 on Windows x64.
[CmdletBinding()]
param(
    [ValidateSet('RegressionLab','DifferentialLab','both')][string]$App = 'both',
    [string]$Destination = (Join-Path $env:LOCALAPPDATA ('Store-private-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))),
    [string]$PythonExe = ''
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-StrictMode -Version Latest
$Head = 'f7d356216fb2c69c41ecbc79b0fc1624d1cca26b'
$RepoUrl = 'https://github.com/DOKOS-TAYOS/Microsoft-Store.git'
$Expected = @{
    RegressionLab = 'f0e8a907300276827c1bc68c14c7333dfbc2c9e3da3481a0ff4fe39b8d074aeb'
    DifferentialLab = '3582c4cb4236a465fb7ff8df2d9f4a2aa6003987679886b38d8f6e080056e6fb'
}
if (-not $IsWindows -or $PSVersionTable.PSVersion.Major -lt 7) { throw 'Use PowerShell 7 on Windows.' }
# Find exact CPython first; never silently use another Python version.
if (-not $PythonExe) {
    $candidates = @()
    $launcher = Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue
    if ($launcher) {
        try { $candidates += (& $launcher.Source -3.12 -c "import sys; print(sys.executable)").Trim() } catch { }
    }
    $candidates += @(Get-Command python.exe -CommandType Application -All -ErrorAction SilentlyContinue | ForEach-Object Source)
    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        if (-not $candidate) { continue }
        try {
            $version = & $candidate -c "import sys, struct; print('.'.join(map(str,sys.version_info[:3])),struct.calcsize('P'))"
            if ($version -eq '3.12.10 8') { $PythonExe = $candidate; break }
        } catch { }
    }
}
if (-not $PythonExe) { throw 'CPython 3.12.10 x64 not found. Report this message; do not install another version yet.' }
$PythonExe = (Get-Command $PythonExe -CommandType Application).Source
& $PythonExe -c "import sys, platform, struct; assert sys.version_info[:3] == (3,12,10) and struct.calcsize('P') == 8 and platform.machine().upper() in ('AMD64','X86_64'), 'CPython 3.12.10 x64 required'"
$null = Get-Command git -CommandType Application
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
if (-not (Test-Path -LiteralPath $vswhere -PathType Leaf)) { throw 'Visual Studio installation with official REDIST is required.' }
# Search all complete installed VS instances for the exact reviewed REDIST.
$vsPaths = @(& $vswhere -all -products '*' -property installationPath)
$crt = $null
foreach ($vs in $vsPaths) {
    $candidate = Join-Path $vs 'VC\Redist\MSVC\14.52.37025\x64\Microsoft.VC145.CRT'
    if (Test-Path -LiteralPath $candidate -PathType Container) { $crt = $candidate; break }
}
if (-not $crt) { throw 'Reviewed REDIST directory 14.52.37025 not found; do not substitute a different runtime without review.' }
$sdk = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin\10.0.26100.0\x64\makeappx.exe'
if (-not (Test-Path -LiteralPath $sdk -PathType Leaf)) { throw 'Reviewed Windows SDK MakeAppx 10.0.26100.0 not found.' }
$Destination = [IO.Path]::GetFullPath($Destination)
if (Test-Path -LiteralPath $Destination) { throw 'Choose a new, non-existing, private local destination.' }
$null = New-Item -ItemType Directory -Path $Destination
$Repo = Join-Path $Destination 'source'
$results = @()
& git clone --no-checkout $RepoUrl $Repo
& git -C $Repo checkout --detach $Head
if ((& git -C $Repo rev-parse HEAD).Trim() -ne $Head) { throw 'Unexpected source commit.' }
if (@(& git -C $Repo status --porcelain).Count) { throw 'Unexpected repository modifications.' }
$evidenceScript = Join-Path $Repo 'scripts\release_evidence.py'
$apps = if ($App -eq 'both') { @('RegressionLab','DifferentialLab') } else { @($App) }
$env:STORE_TCLTK_LICENSE_DIR = Join-Path $Repo 'licenses/runtime/cpython-tcltk-8.6.15.2'
$env:STORE_CPYTHON_NOTICE_DIR = Join-Path $Repo 'licenses/runtime/cpython-3.12.10'
foreach ($name in $apps) {
    $constraints = Join-Path $PSScriptRoot "$name-constraints-r29.txt"
    if (-not (Test-Path -LiteralPath $constraints -PathType Leaf)) { throw "Missing constraints: $constraints" }
    Push-Location $Repo
    try { & $PythonExe scripts/prepare_source.py $name } finally { Pop-Location }
    $project = Join-Path $Repo ".work/$name"
    $buildEnv = Join-Path $Destination "build-$name"
    $baseline = Join-Path $Destination "$name-baseline.json"
    Push-Location $project
    try {
        & $PythonExe -m venv .venv
        $dev = Join-Path $project '.venv/Scripts/python.exe'
        & $dev -m pip install -e '.[dev]' pillow
        & $dev -m pip check
        & $dev -m ruff check .
        & $dev -m ruff format . --check
        if ($name -eq 'DifferentialLab') { & $dev -m pytest --cov --cov-fail-under=70; & $dev -m pyright }
        else { & $dev -m pytest }
        & $dev -m pytest -q (Join-Path $Repo 'scripts/tests/test_runtime_and_workflow.py')
        & $PythonExe -m venv $buildEnv
        $py = Join-Path $buildEnv 'Scripts\python.exe'
        & $py $evidenceScript capture-baseline --output $baseline
        & $py -m pip install -c $constraints .
        & $py $evidenceScript snapshot-dependencies --app $name --output dist/store/release-evidence --baseline $baseline --project-root $project
        & $py -m pip install -c $constraints 'pyinstaller==6.22.3' pillow
        & $py $evidenceScript verify-dependencies --app $name --baseline $baseline --snapshot dist/store/release-evidence/dependencies.json
        & $py -m pip check
        if ($name -eq 'DifferentialLab') { & $py scripts/package_smoke.py }
        & $py scripts/build_store.py --makeappx $sdk
        & $py scripts/build_store.py --listing-assets-only
        $pkg = @(Get-ChildItem dist/store -Recurse -Filter *.msix -File)
        if ($pkg.Count -ne 1) { throw 'Expected exactly one MSIX.' }
        $evidence = (Resolve-Path dist/store/release-evidence).Path
        & $py (Join-Path $Repo 'scripts/inspect_vclibs.py') --package $pkg[0].FullName --output (Join-Path $evidence 'vclibs-assessment.json')
        $signatures = @(Get-ChildItem -LiteralPath $crt -Filter *.dll -File | ForEach-Object {
            $sig = Get-AuthenticodeSignature -LiteralPath $_.FullName
            [ordered]@{name=$_.Name; status=[string]$sig.Status; signer=$sig.SignerCertificate.Subject; sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash}
        })
        if (-not $signatures.Count -or @($signatures | Where-Object { $_.status -ne 'Valid' -or $_.signer -notmatch '^CN=Microsoft (Corporation|Windows|Windows Software Compatibility Publisher)(,|$)' -or $_.signer -notmatch '(?:^|, )O=Microsoft Corporation(?:,|$)' }).Count) { throw 'REDIST signature verification failed.' }
        ConvertTo-Json -InputObject $signatures -Depth 4 | Set-Content -LiteralPath (Join-Path $evidence 'redist-signatures.json') -Encoding utf8
        & $py (Join-Path $Repo 'scripts/probe_win32_runtime.py') --package $pkg[0].FullName --app $name --redist $crt --makeappx $sdk --output (Join-Path $evidence 'win32-runtime-probe.json')
        # No test signing or install here. This report can launch the frozen executable,
        # but installed-package acceptance must be run separately in a disposable VM.
        & $py $evidenceScript report --app $name --output $evidence --project-root $project
        $review = Get-Content (Join-Path $evidence 'license-review.json') -Raw | ConvertFrom-Json
        $report = Get-Content (Join-Path $evidence 'release-evidence.json') -Raw | ConvertFrom-Json
        $pkg = @(Get-ChildItem dist/store -Recurse -Filter *.msix -File)
        if ($pkg.Count -ne 1) { throw 'Expected exactly one normalized MSIX.' }
        $hash = (Get-FileHash -LiteralPath $pkg[0].FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($hash -ne $report.package.sha256 -or $report.package.signed -ne $false) { throw 'Package/report mismatch.' }
        $results += [ordered]@{application=$name; source=$Head; package=$pkg[0].FullName; sha256=$hash; fingerprint=$review.fingerprint; prior_fingerprint=$Expected[$name]; matches_prior=($review.fingerprint -eq $Expected[$name]); state='local-unsigned-not-approved-for-distribution'; evidence=$evidence}
        ConvertTo-Json -InputObject $results -Depth 5 | Set-Content -LiteralPath (Join-Path $Destination 'private-build-summary.json') -Encoding utf8
        if ($review.fingerprint -ne $Expected[$name]) { Write-Warning "$name fingerprint changed. Review new evidence before distribution; do not bypass the gate." }
    } finally { Pop-Location }
}
Write-Host "Local unsigned candidates and evidence: $Destination. No upload or publication performed."
