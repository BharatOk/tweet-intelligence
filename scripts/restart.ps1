<#
.SYNOPSIS
    Restarts the Tweet Intelligence core deterministically and verifies readiness.
.DESCRIPTION
    stop.ps1 stops the startup task as well as the listener, so the managed launcher dies
    with it and Core does NOT come back on its own. Waiting for a "managed task relaunch"
    after stop.ps1 therefore waits forever: observed 2026-11-18, task Ready, nothing
    listening, LastTaskResult 267014 (terminated by user).

    This stops, starts the task again, and waits for a verified ready Core.
#>

[CmdletBinding()]
param (
    [int]$Port = 3010,
    [int]$TimeoutSeconds = 120
)

$ErrorActionPreference = "Stop"

. (Join-Path $PSScriptRoot 'install-contract.ps1')
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Contract = Get-TweetIntelligenceInstallContract $ProjectRoot

& (Join-Path $PSScriptRoot 'stop.ps1') -Port $Port
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] stop.ps1 exited $LASTEXITCODE; the task was not started again." -ForegroundColor Red
    exit 1
}

Start-ScheduledTask -TaskName $Contract.TaskName

$Deadline = (Get-Date).AddSeconds($TimeoutSeconds)
while ((Get-Date) -lt $Deadline) {
    try {
        $Health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -Method Get -TimeoutSec 3
        if ($Health.ok -eq $true -and $Health.data.ready -eq $true) {
            $Listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
                Where-Object { $_.OwningProcess -gt 0 } | Select-Object -First 1
            $ReadyPid = if ($Listener) { $Listener.OwningProcess } else { 'unknown' }
            $State = (Get-ScheduledTask -TaskName $Contract.TaskName).State
            Write-Host "[PASS] Core ready on http://127.0.0.1:$Port (PID $ReadyPid, task $State)" -ForegroundColor Green
            exit 0
        }
    } catch {
        # Not listening yet is the normal state for the first seconds.
    }
    Start-Sleep -Seconds 2
}

$State = (Get-ScheduledTask -TaskName $Contract.TaskName).State
Write-Host "[FAIL] Core did not report ready within $TimeoutSeconds s (task $State)." -ForegroundColor Red
exit 1
