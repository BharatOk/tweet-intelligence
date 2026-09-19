<#
.SYNOPSIS
    Stops the Tweet Intelligence core loopback server.
.DESCRIPTION
    Identifies any process listening on port 3010 and terminates it cleanly.
#>

[CmdletBinding()]
param (
    [int]$Port = 3010
)

$ErrorActionPreference = "Stop"

Write-Host "Stopping Tweet Intelligence server on port $Port..." -ForegroundColor Cyan

$Connections = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
if (-not $Connections) {
    Write-Host "[INFO] No server found running on port $Port." -ForegroundColor Green
    exit 0
}

$ProcessIds = $Connections | Where-Object { $_.OwningProcess -gt 0 } | Select-Object -ExpandProperty OwningProcess -Unique
foreach ($PidToStop in $ProcessIds) {
    try {
        $Proc = Get-Process -Id $PidToStop -ErrorAction SilentlyContinue
        if ($Proc) {
            Write-Host "Terminating process $($Proc.ProcessName) (PID: $PidToStop)..." -ForegroundColor White
            Stop-Process -Id $PidToStop -Force
            Write-Host "[PASS] Stopped PID: $PidToStop" -ForegroundColor Green
        }
    } catch {
        Write-Host "[WARN] Failed stopping PID ${PidToStop}: $_" -ForegroundColor Yellow
    }
}

# Verify port is released
Start-Sleep -Milliseconds 500
$Remaining = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -gt 0 }
if (-not $Remaining) {
    Write-Host "[PASS] Port $Port is completely free." -ForegroundColor Green
    exit 0
} else {
    Write-Host "[FAIL] Some processes still bound to port $Port." -ForegroundColor Red
    exit 1
}
