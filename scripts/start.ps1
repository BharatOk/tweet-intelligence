<#
.SYNOPSIS
    Starts the Tweet Intelligence core loopback server.
.DESCRIPTION
    Launches the FastAPI loopback server on port 3010 with SSE mounted.
    Supports a hidden background process with persistent logs or foreground execution.
#>

[CmdletBinding()]
param (
    [switch]$Background,
    [switch]$Managed,
    [switch]$GoEngine,
    [switch]$LegacyPython,
    [int]$Port = 3010
)

$ErrorActionPreference = "Stop"

. (Join-Path $PSScriptRoot 'install-contract.ps1')
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Contract=Get-TweetIntelligenceInstallContract $ProjectRoot


function Test-CoreHealthOnce {
    try {
        $Health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -Method Get -TimeoutSec 3
        if(-not ($Health.ok -eq $true -and $Health.data.ready -eq $true -and $Health.data.product -eq 'Tweet Intelligence')){return $false}
        # /v1/diagnostics totals the archive's storage figures: measured 0.68-1.69 s while a
        # background LLM job was writing. A 1 s budget can therefore report a healthy Core as an
        # unverified owner, so START refuses to act and tells the user startup failed.
        $Diagnostics=Invoke-RestMethod -Uri "http://127.0.0.1:$Port/v1/diagnostics" -Method Get -TimeoutSec 3
        return ($Diagnostics.ok -eq $true -and [string]::Equals(
            [IO.Path]::GetFullPath($Diagnostics.data.disk_space.target_dir),
            $Contract.DataDir,[StringComparison]::OrdinalIgnoreCase))
    } catch {
        return $false
    }
}

function Test-CoreHealth {
    # One slow read is not proof of a foreign owner. Retry inside a budget that still fits the
    # native host's 20 s launcher wait, so a busy-but-healthy Core is never called a stranger.
    $Deadline = (Get-Date).AddSeconds(10)
    while ($true) {
        if (Test-CoreHealthOnce) { return $true }
        if ((Get-Date) -ge $Deadline) { return $false }
        Start-Sleep -Milliseconds 700
    }
}

if (-not $LegacyPython) {
    # Native Go core (bin\ti-core.exe serve): < 50 MiB active RAM, auto-exits
    # on idle so idle RAM/CPU drops to 0.0 MB / 0.0%. Use -LegacyPython to
    # launch the Python/DuckDB core instead.
    $GoExe = Join-Path $ProjectRoot 'bin\ti-core.exe'
    if (-not (Test-Path -LiteralPath $GoExe)) {
        Write-Host "[FAIL] Go engine not found: $GoExe (build: go build ./cmd/ti-core)" -ForegroundColor Red
        exit 1
    }
    $Existing = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -gt 0 }
    if ($Existing) {
        try {
            $H = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 3
            if ($H.ok -eq $true -and $H.data.ready -eq $true) {
                Write-Host "[PASS] Tweet Intelligence core is already healthy on http://127.0.0.1:$Port"
                exit 0
            }
        } catch { }
        Write-Host "[FAIL] Port $Port is in use by an unverified owner; Go engine not started." -ForegroundColor Red
        exit 1
    }
    $DataDirAbs = $Contract.DataDir
    if ($Background -or $Managed) {
        $LogDir = Join-Path $env:LOCALAPPDATA 'TweetIntelligence'
        New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
        $GoProc = Start-Process -FilePath $GoExe -ArgumentList ("serve --port $Port --idle-timeout 60s --data-dir `"$DataDirAbs`"") -WorkingDirectory $ProjectRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $LogDir 'ti-core.stdout.log') -RedirectStandardError (Join-Path $LogDir 'ti-core.stderr.log') -PassThru
        Write-Host "[STARTING] Go engine (PID $($GoProc.Id)) on port $Port; readiness via /health."
    } else {
        Write-Host "Starting Go engine in foreground on port $Port (Ctrl+C to stop)..."
        & $GoExe serve --port $Port --idle-timeout 0s --data-dir "$DataDirAbs"
        exit $LASTEXITCODE
    }
    $Deadline = (Get-Date).AddSeconds(30)
    while ((Get-Date) -lt $Deadline) {
        try {
            $H = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 3
            if ($H.ok -eq $true -and $H.data.ready -eq $true) {
                Write-Host "[PASS] Go engine ready on http://127.0.0.1:$Port"
                exit 0
            }
        } catch { }
        Start-Sleep -Milliseconds 500
    }
    Write-Host '[FAIL] Go engine did not report ready within 30s.' -ForegroundColor Red
    exit 1
}

$VenvDir = Join-Path $PSScriptRoot "..\.venv\Scripts"
$PythonExePath = Join-Path $VenvDir "python.exe"
if (-not (Test-Path -LiteralPath $PythonExePath)) {
    Write-Host "[FAIL] Virtual environment Python not found at: $PythonExePath" -ForegroundColor Red
    exit 1
}
$PythonExe = (Resolve-Path -LiteralPath $PythonExePath).Path
$BackendDirPath = Join-Path $PSScriptRoot "..\backend"
if (-not (Test-Path -LiteralPath $BackendDirPath)) {
    Write-Host "[FAIL] Backend package directory not found at: $BackendDirPath" -ForegroundColor Red
    exit 1
}
$BackendDir = (Resolve-Path -LiteralPath $BackendDirPath).Path
$env:PYTHONPATH = "$BackendDir;$env:PYTHONPATH"

# Check if port is already listening
$ExistingConn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -gt 0 }
if ($ExistingConn) {
    if (Test-CoreHealth) {
        Write-Host "[PASS] Tweet Intelligence core is already healthy on http://127.0.0.1:$Port" -ForegroundColor Green
        exit 0
    }
    Write-Host "[FAIL] Port $Port is in use, but a ready Tweet Intelligence owner of the selected archive was not verified. No process was started." -ForegroundColor Red
    exit 1
}

if ($Background) {
    # A short native/tool launcher must never own the long-lived server process.
    $Task = Get-ScheduledTask -TaskName $Contract.TaskName -ErrorAction SilentlyContinue
    if ($Port -ne 3010 -or -not (Test-TweetIntelligenceStartupTask $Task $Contract)) {
        Write-Host '[FAIL] Managed startup task is missing or mismatched. Run scripts/install-startup.ps1.'
        exit 1
    }
    if ($Task.State -ne 'Running') { Start-ScheduledTask -TaskName $Task.TaskName }
    Write-Host '[STARTING] Windows owns Core startup. Readiness is reported by /health; no second server was launched.'
    exit 0
} elseif ($Managed) {
    $ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
    $LogDir = Join-Path $env:LOCALAPPDATA 'TweetIntelligence'
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
    while ($true) {
        foreach ($Name in @('core.stdout.log', 'core.stderr.log')) {
            $Log = Join-Path $LogDir $Name
            if (Test-Path -LiteralPath $Log) { Copy-Item -LiteralPath $Log -Destination "$Log.previous" -Force }
        }
        # Native file handles avoid PowerShell's redirected-output pipes blocking Python's log flush.
        $StdoutLog = Join-Path $LogDir 'core.stdout.log'
        $StderrLog = Join-Path $LogDir 'core.stderr.log'
        $CommandLine = "/d /s /c `"`"$PythonExe`" -m tweet_intelligence run-server --port $Port 1>`"$StdoutLog`" 2>`"$StderrLog`"`""
        $Process = Start-Process -FilePath $env:ComSpec -ArgumentList $CommandLine -WorkingDirectory $ProjectRoot -WindowStyle Hidden -PassThru
        $null = $Process.Handle # Retain the Windows process handle before the child exits.
        $LifecycleLog = Join-Path $LogDir 'core.lifecycle.jsonl'
        @{ at = [DateTime]::UtcNow.ToString('o'); event = 'launched'; process_id = $Process.Id } | ConvertTo-Json -Compress | Add-Content -LiteralPath $LifecycleLog -Encoding UTF8
        $Process.WaitForExit()
        $ExitCode = $Process.ExitCode
        if ($null -eq $ExitCode) { $ExitCode = 1 } # Unknown termination must not report success.
        @{ at = [DateTime]::UtcNow.ToString('o'); event = 'exited'; process_id = $Process.Id; exit_code = $ExitCode } | ConvertTo-Json -Compress | Add-Content -LiteralPath $LifecycleLog -Encoding UTF8
        @{ at = [DateTime]::UtcNow.ToString('o'); event = 'retry_wait'; delay_seconds = 15 } | ConvertTo-Json -Compress | Add-Content -LiteralPath $LifecycleLog -Encoding UTF8
        $Process.Dispose()
        Start-Sleep -Seconds 15
        if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
            throw 'Port is occupied after child exit; no duplicate Core was started.'
        }
    }
} else {
    Write-Host "Starting Tweet Intelligence core in foreground on port $Port (Ctrl+C to stop)..." -ForegroundColor Cyan
    & $PythonExe -m tweet_intelligence run-server --port $Port
    exit $LASTEXITCODE
}
