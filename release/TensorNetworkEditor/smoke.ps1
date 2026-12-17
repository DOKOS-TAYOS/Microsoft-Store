param(
    [Parameter(Mandatory=$true)][string]$Executable,
    [Parameter(Mandatory=$true)][string]$Output
)
$ErrorActionPreference = 'Stop'
if (-not [Environment]::UserInteractive) { throw 'Interactive Windows desktop is required.' }
$exe = (Resolve-Path $Executable).Path
$syntheticRoot = Join-Path $env:RUNNER_TEMP ("tne-release-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $syntheticRoot | Out-Null
$previous = $env:LOCALAPPDATA
$proc = $null
try {
    $env:LOCALAPPDATA = $syntheticRoot
    $proc = Start-Process -FilePath $exe -WorkingDirectory $syntheticRoot -PassThru
    $deadline = (Get-Date).AddSeconds(50)
    $edge = @()
    $listener = @()
    do {
        if ($proc.HasExited) { throw "Production app exited before a window was ready: $($proc.ExitCode)" }
        $proc.Refresh()
        if ($proc.MainWindowTitle -eq 'Tensor Network Editor') {
            # Include direct and indirect children, not unrelated WebView2 processes.
            $processes = @(Get-CimInstance Win32_Process)
            $ids = @([int]$proc.Id)
            do {
                $count = $ids.Count
                $ids = @($ids + @($processes | Where-Object { $_.ParentProcessId -in $ids } |
                    ForEach-Object { [int]$_.ProcessId }) | Select-Object -Unique)
            } while ($count -ne $ids.Count)
            $edge = @($processes | Where-Object {
                $_.ProcessId -in $ids -and $_.Name -eq 'msedgewebview2.exe'
            })
            $listener = @(Get-NetTCPConnection -OwningProcess $proc.Id -State Listen -ErrorAction SilentlyContinue)
            if ($edge.Count -gt 0 -and $listener.Count -gt 0) { break }
        }
        Start-Sleep -Milliseconds 500
    } while ((Get-Date) -lt $deadline)
    if ($proc.MainWindowTitle -ne 'Tensor Network Editor' -or
        $edge.Count -eq 0 -or $listener.Count -eq 0) {
        throw 'Production window, descendant WebView2 process or loopback listener was not verified.'
    }
    if (@($listener | Where-Object { $_.LocalAddress -ne '127.0.0.1' }).Count -ne 0) {
        throw 'Unexpected non-loopback listener owned by the production application.'
    }
    $uri = "http://127.0.0.1:$($listener[0].LocalPort)/"
    $response = Invoke-WebRequest -Uri $uri -NoProxy -TimeoutSec 5
    if ($response.StatusCode -ne 200 -or $response.Content -notmatch '<title>Tensor Network Editor</title>') {
        throw 'The frozen application did not serve its real editor HTML.'
    }
    if (-not (Test-Path (Join-Path $syntheticRoot 'TensorNetworkEditor'))) {
        throw 'The application did not use the isolated per-user data root.'
    }
    if (-not $proc.CloseMainWindow()) { throw 'The native window rejected normal close.' }
    if (-not $proc.WaitForExit(30000)) { throw 'The native window did not close normally.' }
    if ($proc.ExitCode -ne 0) { throw "Production application exit code: $($proc.ExitCode)" }
    $record = [ordered]@{
        executable = 'TensorNetworkEditor.exe'
        native_window_title = 'Tensor Network Editor'
        webview2_descendant_count = $edge.Count
        loopback_only_listener = $true
        editor_html_served = $true
        synthetic_user_root = $true
        normal_close = $true
        exit_code = 0
        scope = 'Hosted Windows, unpackaged production executable; not installed MSIX acceptance.'
    }
    $record | ConvertTo-Json | Set-Content -Path $Output -Encoding utf8
    Write-Host '::notice title=Production executable verified::Native window, WebView2 descendant, loopback editor and normal close passed.'
} catch {
    Write-Host "::error title=Production smoke failed::$($_.Exception.Message)"
    throw
} finally {
    $env:LOCALAPPDATA = $previous
    if ($null -ne $proc -and -not $proc.HasExited) {
        & taskkill.exe /PID $proc.Id /T /F | Out-Host
    }
    Remove-Item -LiteralPath $syntheticRoot -Recurse -Force -ErrorAction SilentlyContinue
}
