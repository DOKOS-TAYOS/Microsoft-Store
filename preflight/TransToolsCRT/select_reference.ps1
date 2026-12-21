[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
if (-not (Test-Path -LiteralPath $vswhere -PathType Leaf)) { throw 'VS installer locator unavailable.' }
$instances = @((& $vswhere -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -format json -utf8 | Out-String | ConvertFrom-Json))
$floor = [version]'14.52.37025.0'
$families = [ordered]@{
    'msvcp140.dll' = 'Microsoft.VC145.CRT'
    'vcruntime140.dll' = 'Microsoft.VC145.CRT'
    'vcruntime140_1.dll' = 'Microsoft.VC145.CRT'
    'vcomp140.dll' = 'Microsoft.VC145.OpenMP'
}
$available = @()
$candidates = @()
foreach ($instance in $instances) {
    if (-not $instance.isComplete -or -not $instance.isLaunchable -or ([version]$instance.installationVersion).Major -ne 18) { continue }
    $redist = Join-Path $instance.installationPath 'VC/Redist/MSVC'
    if (-not (Test-Path -LiteralPath $redist -PathType Container)) { continue }
    foreach ($dir in (Get-ChildItem -LiteralPath $redist -Directory)) {
        if ($dir.Name -notmatch '^14\.\d+\.\d+(?:\.\d+)?$') { continue }
        $parsed = [version]$dir.Name
        $version = [version]::new($parsed.Major,$parsed.Minor,$parsed.Build,[Math]::Max(0,$parsed.Revision))
        $complete = $true
        foreach ($name in $families.Keys) {
            $file = Join-Path $dir.FullName "x64/$($families[$name])/$name"
            if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { $complete = $false }
        }
        $available += [ordered]@{ visual_studio_version = $instance.installationVersion; redist_directory = $dir.Name; complete_vc145_x64 = $complete }
        if ($complete -and $version -ge $floor) {
            $candidates += [pscustomobject]@{ version = $version; dir = $dir; installationVersion = $instance.installationVersion }
        }
    }
}
if ($candidates.Count -lt 1) { throw 'No complete VC145 x64 REDIST at or above the observed toolset floor; refusing alternative/system DLLs.' }
$ranked = @($candidates | Sort-Object -Property version -Descending)
$chosen = $ranked[0]
if (@($ranked | Where-Object { $_.version -eq $chosen.version }).Count -ne 1) { throw 'Ambiguous latest complete VC145 REDIST source.' }
$records = @()
foreach ($name in $families.Keys) {
    $path = Join-Path $chosen.dir.FullName "x64/$($families[$name])/$name"
    $item = Get-Item -LiteralPath $path
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Reference is a reparse point: $name" }
    $signature = Get-AuthenticodeSignature -LiteralPath $path
    if ($signature.Status -ne 'Valid' -or -not $signature.SignerCertificate -or $signature.SignerCertificate.Subject -notmatch '(?i)Microsoft') {
        throw "Reference signature not valid Microsoft-signed: $name"
    }
    $v = $item.VersionInfo
    $fileVersion = [version]::new($v.FileMajorPart,$v.FileMinorPart,$v.FileBuildPart,$v.FilePrivatePart)
    if ($fileVersion -lt $floor -or $fileVersion.Major -ne 14) { throw "Reference version older than reviewed floor: $name" }
    $records += [ordered]@{
        name = $name
        local_path = $item.FullName
        relative_redist_path = "VC/Redist/MSVC/$($chosen.dir.Name)/x64/$($families[$name])/$name"
        bytes = $item.Length
        sha256 = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
        file_version = @($fileVersion.Major,$fileVersion.Minor,$fileVersion.Build,$fileVersion.Revision)
        signature_status = $signature.Status.ToString()
        signer_subject = $signature.SignerCertificate.Subject
        signer_issuer = $signature.SignerCertificate.Issuer
        signer_thumbprint = $signature.SignerCertificate.Thumbprint
    }
}
$os = Get-ItemProperty 'HKLM:/SOFTWARE/Microsoft/Windows NT/CurrentVersion'
$result = [ordered]@{
    runner_image = $env:ImageVersion
    windows_version = [Environment]::OSVersion.Version.ToString()
    windows_build_revision = $os.UBR
    visual_studio_version = $chosen.installationVersion
    redist_directory = $chosen.dir.Name
    available_redist_locations = $available
    records = $records
}
# Absolute local paths are used only by the verifier, never included in the public artifact.
$result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $Output -Encoding utf8
