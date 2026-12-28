# Optional local Windows App Certification Kit check of exact step85 packages.
# Run by the owner from an elevated interactive session, once. No trust changes.
param([switch]$ConfirmPrivateWack)
$ErrorActionPreference = 'Stop'
if (-not $ConfirmPrivateWack) { throw 'Explicit private WACK confirmation required.' }
$principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Administrator session required.' }
if (-not [Environment]::UserInteractive) { throw 'Interactive session required.' }
$root = Join-Path $env:LOCALAPPDATA 'StoreBuild'
$wack = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\App Certification Kit\appcert.exe'
if ((Get-FileHash -LiteralPath $wack -Algorithm SHA256).Hash -ne '2fadeef57da86c82d3edaeee26f2f3981578a85afbcf2b7e9ab4a8b916df3dfa') { throw 'WACK identity differs.' }
$sig = Get-AuthenticodeSignature -FilePath $wack
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Microsoft') { throw 'WACK signature differs.' }
if (Get-Process appcert,appcertui -ErrorAction SilentlyContinue) { throw 'WACK already running.' }
$out = Join-Path $root 'evidence\wack-step87'
if (Test-Path -LiteralPath $out) { throw 'Evidence already exists; do not repeat.' }
$apps = @(
    @{Name='TNE'; Identity='Alejandro-Mata-Ali.TensorNetworkEditor'; Path='TNE\work\msix-private-step85\TensorNetworkEditor.unsigned.msix'; Bytes=46612149; Hash='f09c8ffa8ce293bc5d83dca995322218b38a07c62ebb275917e312a83a66ed95'},
    @{Name='TransTools'; Identity='Alejandro-Mata-Ali.TransTools'; Path='TransTools\work\msix-private-step85\TransTools.unsigned.msix'; Bytes=150895077; Hash='8c3e240b747c5db3f8306e5f8fca34de61e3876723415175536570655402cd21'}
)
foreach ($app in $apps) {
    $package = Join-Path $root $app.Path
    if ((Get-Item -LiteralPath $package).Length -ne $app.Bytes -or (Get-FileHash -LiteralPath $package -Algorithm SHA256).Hash -ne $app.Hash) { throw "Package identity differs: $($app.Name)" }
}
New-Item -ItemType Directory -Path $out | Out-Null
$results = @()
foreach ($app in $apps) {
    $r = [ordered]@{name=$app.Name; package_sha256=$app.Hash; identity=$app.Identity; status='NOT TESTED'}
    try {
        $before = @(Get-AppxPackage -AllUsers -Name $app.Identity -ErrorAction Stop)
        $r.before_package_count = $before.Count
        if ($before.Count -ne 0) {
            $r.status = 'SKIPPED-existing-package'
        } else {
            & $wack reset
            $r.reset_code = $LASTEXITCODE
            if ($LASTEXITCODE -ne 0) { throw 'WACK reset failed.' }
            $report = Join-Path $out "$($app.Name)-WACK.xml"
            & $wack test -appxpackagepath (Join-Path $root $app.Path) -reportoutputpath $report
            $r.exit_code = $LASTEXITCODE
            if (Test-Path -LiteralPath $report) {
                $r.report_sha256 = (Get-FileHash -LiteralPath $report -Algorithm SHA256).Hash.ToLowerInvariant()
                $r.status = 'REPORT-REQUIRES-REVIEW'
            } else {
                $r.status = 'NO-REPORT'
            }
        }
    } catch {
        $r.status = 'STOP'
        $r.error = $_.Exception.Message
    } finally {
        $after = @(Get-AppxPackage -AllUsers -Name $app.Identity -ErrorAction Stop)
        $r.after_package_count = $after.Count
        $r.original_sha256_after = (Get-FileHash -LiteralPath (Join-Path $root $app.Path) -Algorithm SHA256).Hash.ToLowerInvariant()
        $results += [pscustomobject]$r
        ConvertTo-Json -InputObject @($results) -Depth 5 | Set-Content -LiteralPath (Join-Path $out 'results.json') -Encoding UTF8
    }
    if ($r.original_sha256_after -ne $app.Hash -or ($r.before_package_count -eq 0 -and $r.after_package_count -ne 0) -or $r.status -eq 'STOP') { break }
}
Write-Host "Informes privados: $out. Revisar XML; no se ha enviado nada."
