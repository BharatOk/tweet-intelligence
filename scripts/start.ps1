<#
.SYNOPSIS
    Starts the Tweet Intelligence core loopback server.
.DESCRIPTION
    Launches the FastAPI loopback server on port 3010 with SSE mounted.
    Supports -Background using pythonw.exe or foreground execution using python.exe.
#>

[CmdletBinding()]
param (
    [switch]$Background,
    [int]$Port = 3010
)

$ErrorActionPreference = "Stop"

$VenvDir = Join-Path $PSScriptRoot "..\.venv\Scripts"
$PythonExe = (Resolve-Path (Join-Path $VenvDir "python.exe")).Path
$PythonwExe = Join-Path $VenvDir "pythonw.exe"
$BackendDir = (Resolve-Path (Join-Path $PSScriptRoot "..\backend")).Path
$env:PYTHONPATH = "$BackendDir;$env:PYTHONPATH"

# Check if port is already listening
$ExistingConn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -gt 0 }
if ($ExistingConn) {
    Write-Host "[INFO] Port $Port is already in use by process ID: $($ExistingConn.OwningProcess | Select-Object -Unique)" -ForegroundColor Yellow
    Write-Host "Server is already running or port $Port is occupied. To restart, run: scripts/stop.ps1" -ForegroundColor Yellow
    exit 0
}

if ($Background) {
    if (-not (Test-Path $PythonwExe)) {
        Write-Host "[WARN] pythonw.exe not found, falling back to python.exe for background process." -ForegroundColor Yellow
        $ExeToRun = $PythonExe
    } else {
        $ExeToRun = (Resolve-Path $PythonwExe).Path
    }

    $ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
    Write-Host "Starting Tweet Intelligence core in background on port $Port..." -ForegroundColor Cyan
    $Process = Start-Process -FilePath $ExeToRun -ArgumentList "-m tweet_intelligence run-server --port $Port" -WorkingDirectory $ProjectRoot -WindowStyle Hidden -PassThru

    # Poll port to verify readiness
    $Ready = $false
    for ($i = 0; $i -lt 15; $i++) {
        Start-Sleep -Milliseconds 500
        $Check = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
        if ($Check) {
            $Ready = $true
            break
        }
    }

    if ($Ready) {
        Write-Host "[PASS] Core server started in background (PID: $($Process.Id)) on http://127.0.0.1:$Port" -ForegroundColor Green
        exit 0
    } else {
        Write-Host "[WARN] Process launched (PID: $($Process.Id)), but port $Port did not respond within 7.5s." -ForegroundColor Yellow
        exit 1
    }
} else {
    Write-Host "Starting Tweet Intelligence core in foreground on port $Port (Ctrl+C to stop)..." -ForegroundColor Cyan
    & $PythonExe -m tweet_intelligence run-server --port $Port
}
