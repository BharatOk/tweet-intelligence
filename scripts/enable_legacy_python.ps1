<#
.SYNOPSIS
    Re-enable the legacy Python/DuckDB core (rollback path for the Go cutover).
.DESCRIPTION
    Enables the "\Tweet Intelligence Core" logon task (if present), stops any
    Go ti-core listeners on port 3010, then starts the Python core through the
    default (non-GoEngine) path of start.ps1 and verifies /health.
    Safe to run repeatedly; idempotent when Python core is already healthy.
#>
[CmdletBinding()]
param ([int]$Port = 3010)

$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path

$tiProcs = Get-CimInstance Win32_Process -Filter "name='ti-core.exe'" -ErrorAction SilentlyContinue
foreach ($proc in $tiProcs) {
    Write-Host "Stopping Go ti-core PID $($proc.ProcessId)..."
    Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
}

try {
    Enable-ScheduledTask -TaskName 'Tweet Intelligence Core' -ErrorAction Stop | Out-Null
    Write-Host '[OK] \Tweet Intelligence Core logon task enabled.'
} catch {
    Write-Host "[WARN] Could not enable logon task: $($_.Exception.Message)"
}

& (Join-Path $PSScriptRoot 'start.ps1') -LegacyPython -Background -Port $Port
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

try {
    $Health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -Method Get -TimeoutSec 10
    if ($Health.ok -eq $true -and $Health.data.ready -eq $true) {
        Write-Host '[PASS] Legacy Python core healthy.'
        exit 0
    }
} catch { }
Write-Host '[FAIL] Legacy Python core did not report ready.' -ForegroundColor Red
exit 1
