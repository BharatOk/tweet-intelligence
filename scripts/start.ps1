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
    [int]$Port = 3010
)

$ErrorActionPreference = "Stop"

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

function Test-CoreHealth {
    try {
        $Health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -Method Get -TimeoutSec 1
        return ($Health.ok -eq $true -and $Health.data.ready -eq $true)
    } catch {
        return $false
    }
}

# Check if port is already listening
$ExistingConn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -gt 0 }
if ($ExistingConn) {
    if (Test-CoreHealth) {
        Write-Host "[PASS] Tweet Intelligence core is already healthy on http://127.0.0.1:$Port" -ForegroundColor Green
        exit 0
    }
    Write-Host "[FAIL] Port $Port is in use, but the Tweet Intelligence /health check failed. Another process may own the port; no process was started." -ForegroundColor Red
    exit 1
}

if ($Background) {
    # pythonw has no console streams; Uvicorn's default logger requires them.
    $ExeToRun = $PythonExe

    $ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
    Write-Host "Starting Tweet Intelligence core in background on port $Port..." -ForegroundColor Cyan
    $LogDir = Join-Path $ProjectRoot 'data'
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
    $Process = Start-Process -FilePath $ExeToRun -ArgumentList "-m tweet_intelligence run-server --port $Port" -WorkingDirectory $ProjectRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $LogDir 'core.stdout.log') -RedirectStandardError (Join-Path $LogDir 'core.stderr.log') -PassThru

    # Poll the real health endpoint so an unrelated listener cannot be reported as ready.
    $Ready = $false
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Milliseconds 500
        if (Test-CoreHealth) {
            $Ready = $true
            break
        }
    }

    if ($Ready) {
        Write-Host "[PASS] Core server started in background (PID: $($Process.Id)) on http://127.0.0.1:$Port" -ForegroundColor Green
        exit 0
    } else {
        Write-Host "[FAIL] Process launched (PID: $($Process.Id)), but Tweet Intelligence /health did not become ready within 60s. Check data\errors.log." -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "Starting Tweet Intelligence core in foreground on port $Port (Ctrl+C to stop)..." -ForegroundColor Cyan
    & $PythonExe -m tweet_intelligence run-server --port $Port
}
