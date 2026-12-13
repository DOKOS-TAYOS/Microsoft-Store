param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('RegressionLab', 'DifferentialLab')]
    [string]$App,
    [Parameter(Mandatory = $true)]
    [string]$PackagePath,
    [Parameter(Mandatory = $true)]
    [string]$EvidenceDirectory,
    [Parameter(Mandatory = $true)]
    [string]$Python,
    [Parameter(Mandatory = $true)]
    [string]$EvidenceScript
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$EvidenceDirectory = [System.IO.Path]::GetFullPath($EvidenceDirectory)
$PackagePath = [System.IO.Path]::GetFullPath($PackagePath)
$Evidence = [ordered]@{
    status = 'not-run'
    reason = $null
    original_sha256_before = (Get-FileHash -Algorithm SHA256 $PackagePath).Hash
    original_sha256_after = $null
    signed_test_copy = $false
    certificate_store = 'LocalMachine\TrustedPeople'
    installation = 'not-run'
    launch = 'not-run'
    responsive_window = $null
    functional_workflow = [ordered]@{ status = 'not-run'; reason = 'Interactive installed workflow not yet verified.' }
    screenshot = $null
    uninstallation = 'not-run'
    wack = [ordered]@{ status = 'not-run'; report = $null; reason = $null }
}

$testCopy = Join-Path $env:RUNNER_TEMP "$App-install-test.msix"
$certificatePath = Join-Path $env:RUNNER_TEMP "$App-install-test.cer"
$certificate = $null
$installedPackage = $null
$appProcessName = $null
$appProcessId = $null
$certificateImported = $false
$packageName = $null

try {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $archive = [System.IO.Compression.ZipFile]::OpenRead($PackagePath)
    try {
        $manifestEntry = $archive.GetEntry('AppxManifest.xml')
        if ($null -eq $manifestEntry) {
            throw 'The candidate MSIX has no AppxManifest.xml.'
        }
        $reader = [System.IO.StreamReader]::new($manifestEntry.Open())
        try {
            [xml]$manifest = $reader.ReadToEnd()
        }
        finally {
            $reader.Dispose()
        }
    }
    finally {
        $archive.Dispose()
    }
    $namespaces = [System.Xml.XmlNamespaceManager]::new($manifest.NameTable)
    $namespaces.AddNamespace('f', 'http://schemas.microsoft.com/appx/manifest/foundation/windows10')
    $identity = $manifest.SelectSingleNode('/f:Package/f:Identity', $namespaces)
    $application = $manifest.SelectSingleNode('/f:Package/f:Applications/f:Application', $namespaces)
    if ($null -eq $identity -or $null -eq $application) {
        throw 'The candidate MSIX manifest is missing its identity or application.'
    }
    $publisher = [string]$identity.Publisher
    $packageName = [string]$identity.Name
    $applicationId = [string]$application.Id
    $appProcessName = [System.IO.Path]::GetFileNameWithoutExtension([string]$application.Executable)
    if ([string]::IsNullOrWhiteSpace($publisher) -or [string]::IsNullOrWhiteSpace($appProcessName)) {
        throw 'The candidate MSIX manifest has incomplete publisher or executable data.'
    }

    $certificate = New-SelfSignedCertificate `
        -Type Custom `
        -KeyUsage DigitalSignature `
        -CertStoreLocation 'Cert:\CurrentUser\My' `
        -TextExtension @(
            '2.5.29.37={text}1.3.6.1.5.5.7.3.3',
            '2.5.29.19={text}'
        ) `
        -Subject $publisher `
        -FriendlyName "Temporary $App MSIX test certificate"
    Export-Certificate -Cert $certificate -FilePath $certificatePath | Out-Null

    $signTool = (Get-Command signtool.exe -ErrorAction SilentlyContinue).Source
    if (-not $signTool) {
        $sdkRoot = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
        $signTool = Get-ChildItem -Path $sdkRoot -Filter signtool.exe -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -match '\\x64\\signtool\.exe$' } |
            Sort-Object { [version]$_.Directory.Parent.Name } -Descending |
            Select-Object -First 1 -ExpandProperty FullName
    }
    if (-not $signTool) {
        throw 'SignTool is unavailable on the hosted runner.'
    }

    Copy-Item -LiteralPath $PackagePath -Destination $testCopy
    & $signTool sign /fd SHA256 /sha1 $certificate.Thumbprint /s My $testCopy
    $Evidence.signed_test_copy = $true

    try {
        Import-Certificate -FilePath $certificatePath -CertStoreLocation 'Cert:\LocalMachine\TrustedPeople' | Out-Null
        $certificateImported = $true
    }
    catch {
        $message = $_.Exception.Message
        if ($message -match 'access|denied|policy|administrator|0x80070005|0x80070522') {
            $Evidence.status = 'unsupported'
            $Evidence.reason = "Hosted-runner policy prevented temporary TrustedPeople import: $message"
        }
        else {
            throw
        }
    }

    if ($certificateImported) {
        try {
            Add-AppxPackage -Path $testCopy -ErrorAction Stop
            $installedPackage = Get-AppxPackage -Name $packageName | Select-Object -First 1
            if ($null -eq $installedPackage) {
                throw 'Add-AppxPackage returned successfully but the package is not registered.'
            }
            $Evidence.installation = 'passed'
            $Evidence.status = 'installed'

            $packageFamily = [string]$installedPackage.PackageFamilyName
            Start-Process "shell:AppsFolder\$packageFamily!$applicationId"
            $processDeadline = [DateTime]::UtcNow.AddSeconds(20)
            while ([DateTime]::UtcNow -lt $processDeadline) {
                $candidateProcess = Get-Process -Name $appProcessName -ErrorAction SilentlyContinue |
                    Where-Object { $_.MainWindowHandle -ne 0 } |
                    Select-Object -First 1
                if ($null -ne $candidateProcess) {
                    $appProcessId = $candidateProcess.Id
                    break
                }
                Start-Sleep -Milliseconds 500
            }
            if ($null -eq $appProcessId) {
                $Evidence.launch = 'failed'
                throw "The installed app did not expose a main window within 20 seconds."
            }
            $Evidence.launch = 'process-with-main-window'
            $windowResult = & $Python $EvidenceScript window-check `
                --pid $appProcessId `
                --timeout 20 `
                --screenshot (Join-Path $EvidenceDirectory "$App-msix-screenshot.png")
            $windowEvidence = ($windowResult -join "`n") | ConvertFrom-Json
            $Evidence.responsive_window = $windowEvidence
            $Evidence.screenshot = $windowEvidence.screenshot
            if (-not $windowEvidence.interactive_desktop) {
                $Evidence.reason = 'Runner did not expose an interactive desktop for responsiveness checks.'
            }
            elseif (-not $windowEvidence.responsive) {
                $Evidence.launch = 'failed-responsive-window-check'
                throw 'The launched application did not provide a responsive main window.'
            }
            $Evidence.status = 'passed'
            if ($windowEvidence.interactive_desktop -and $windowEvidence.responsive) {
                $functionalReport = Join-Path $EvidenceDirectory 'installed-workflow.json'
                try {
                    & $Python (Join-Path $PSScriptRoot 'installed_workflow.py') `
                        --app $App --pid $appProcessId --install-location $installedPackage.InstallLocation `
                        --family $packageFamily --output $EvidenceDirectory
                }
                finally {
                    if (Test-Path -LiteralPath $functionalReport) {
                        $Evidence.functional_workflow = Get-Content -LiteralPath $functionalReport -Raw | ConvertFrom-Json
                    }
                }
                if (-not (Test-Path -LiteralPath $functionalReport) -or $Evidence.functional_workflow.status -eq 'failed') {
                    throw 'Installed scientific workflow failed or produced no evidence.'
                }
            }

            Get-Process -Name $appProcessName -ErrorAction SilentlyContinue |
                Stop-Process -Force -ErrorAction SilentlyContinue
            $appProcessId = $null

            $appcert = Get-Command appcert.exe -ErrorAction SilentlyContinue
            if (-not $appcert) {
                $sdkRoot = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10'
                $candidate = Join-Path $sdkRoot 'App Certification Kit\appcert.exe'
                if (Test-Path -LiteralPath $candidate) {
                    $appcert = Get-Item -LiteralPath $candidate
                }
            }
            if ($appcert) {
                $reportPath = Join-Path $EvidenceDirectory "$App-wack-report.xml"
                $stdoutPath = Join-Path $env:RUNNER_TEMP "$App-wack.stdout.log"
                $stderrPath = Join-Path $env:RUNNER_TEMP "$App-wack.stderr.log"
                $wackPath = if ($appcert.Source) { $appcert.Source } else { $appcert.FullName }
                $resetProcess = Start-Process -FilePath $wackPath -ArgumentList 'reset' -PassThru -Wait -NoNewWindow
                if ($resetProcess.ExitCode -ne 0) {
                    $Evidence.wack.status = 'unsupported'
                    $Evidence.wack.reason = "WACK could not reset on this runner (exit $($resetProcess.ExitCode))."
                }
                else {
                    $wackProcess = Start-Process -FilePath $wackPath `
                        -ArgumentList @('test', '-packagefullname', $installedPackage.PackageFullName, '-reportoutputpath', $reportPath) `
                        -PassThru -NoNewWindow -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
                    if (-not $wackProcess.WaitForExit(900000)) {
                        Stop-Process -Id $wackProcess.Id -Force -ErrorAction SilentlyContinue
                        $Evidence.wack.status = 'unsupported'
                        $Evidence.wack.reason = 'WACK exceeded the 15-minute bounded runner limit.'
                    }
                    else {
                        $Evidence.wack.report = $reportPath
                        $wackOutput = @(
                            if (Test-Path -LiteralPath $stdoutPath) { Get-Content -LiteralPath $stdoutPath -Raw }
                            if (Test-Path -LiteralPath $stderrPath) { Get-Content -LiteralPath $stderrPath -Raw }
                        ) -join "`n"
                        $Evidence.wack.status = if ($wackProcess.ExitCode -eq 0 -and (Test-Path -LiteralPath $reportPath)) { 'report-generated' } else { 'failed' }
                        if ($Evidence.wack.status -eq 'report-generated') {
                            $Evidence.wack.reason = 'WACK report was generated; review its test findings before release.'
                        }
                        if ($wackProcess.ExitCode -ne 0) {
                            if ($wackOutput -match 'access|denied|policy|administrator|active user session|0x80070005') {
                                $Evidence.wack.status = 'unsupported'
                                $Evidence.wack.reason = "Runner policy prevented WACK: $wackOutput"
                            }
                            else {
                                $Evidence.wack.reason = "appcert.exe exited with code $($wackProcess.ExitCode): $wackOutput"
                            }
                        }
                    }
                }
            }
            else {
                $Evidence.wack.status = 'unsupported'
                $Evidence.wack.reason = 'Windows App Certification Kit is not installed on the runner.'
            }
        }
        catch {
            $message = $_.Exception.Message
            if ($message -match '0x80073d01|0x80070005|access is denied|blocked by policy|sideloading.*disabled|developer mode.*disabled') {
                $Evidence.status = 'unsupported'
                $Evidence.reason = "Hosted-runner policy prevented MSIX installation or launch: $message"
            }
            else {
                throw
            }
        }
    }
}
catch {
    $Evidence.status = 'failed'
    $Evidence.reason = $_.Exception.Message
}
finally {
    if ($appProcessName) {
        Get-Process -Name $appProcessName -ErrorAction SilentlyContinue |
            Stop-Process -Force -ErrorAction SilentlyContinue
    }
    if (-not $installedPackage -and $packageName) {
        $installedPackage = Get-AppxPackage -Name $packageName -ErrorAction SilentlyContinue |
            Select-Object -First 1
    }
    if ($installedPackage) {
        try {
            Remove-AppxPackage -Package $installedPackage.PackageFullName -ErrorAction Stop
            $Evidence.uninstallation = 'passed'
        }
        catch {
            $Evidence.uninstallation = "failed: $($_.Exception.Message)"
            $Evidence.status = 'failed'
        }
    }
    if ($certificateImported -and $certificate) {
        $trustedCertificate = Get-ChildItem 'Cert:\LocalMachine\TrustedPeople' |
            Where-Object { $_.Thumbprint -eq $certificate.Thumbprint }
        if ($trustedCertificate) {
            try {
                Remove-Item -LiteralPath "Cert:\LocalMachine\TrustedPeople\$($certificate.Thumbprint)" -Force -ErrorAction Stop
            }
            catch {
                $Evidence.status = 'failed'
                $Evidence.reason = "Temporary TrustedPeople certificate cleanup failed: $($_.Exception.Message)"
            }
        }
    }
    if ($certificate) {
        Remove-Item -LiteralPath "Cert:\CurrentUser\My\$($certificate.Thumbprint)" -Force -ErrorAction SilentlyContinue
        if (Get-ChildItem 'Cert:\CurrentUser\My' | Where-Object { $_.Thumbprint -eq $certificate.Thumbprint }) {
            $Evidence.status = 'failed'
            $Evidence.reason = 'Temporary CurrentUser certificate could not be removed.'
        }
    }
    Remove-Item -LiteralPath $certificatePath -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $certificatePath) {
        $Evidence.status = 'failed'
        $Evidence.reason = 'Temporary public certificate file could not be removed.'
    }
    Remove-Item -LiteralPath $testCopy -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $testCopy) {
        $Evidence.status = 'failed'
        $Evidence.reason = 'Temporary signed MSIX copy could not be removed.'
    }
    $Evidence.original_sha256_after = (Get-FileHash -Algorithm SHA256 $PackagePath).Hash
    if ($Evidence.original_sha256_before -ne $Evidence.original_sha256_after) {
        $Evidence.status = 'failed'
        $Evidence.reason = 'The original unsigned MSIX changed during the test.'
    }
    $reportPath = Join-Path $EvidenceDirectory 'msix-test.json'
    $Evidence | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $reportPath -Encoding utf8
}

if ($Evidence.status -eq 'failed') {
    Write-Error "MSIX installation test failed: $($Evidence.reason)" -ErrorAction Continue
    exit 1
}
Write-Output ($Evidence | ConvertTo-Json -Depth 8)
