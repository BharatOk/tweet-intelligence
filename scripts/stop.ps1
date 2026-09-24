<#
.SYNOPSIS
    Stops the Tweet Intelligence core loopback server.
.DESCRIPTION
    Stops only listeners on the requested port whose executable and command line
    match this repository's Tweet Intelligence core launcher.
#>

[CmdletBinding()]
param (
    [int]$Port = 3010
)

$ErrorActionPreference = "Stop"

Write-Host "Stopping Tweet Intelligence server on port $Port..." -ForegroundColor Cyan

function Test-TweetIntelligenceCoreProcess {
    param (
        [Parameter(Mandatory = $true)]
        $ProcessInfo
    )

    $ExpectedPythonPath = Join-Path $PSScriptRoot "..\.venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $ExpectedPythonPath -PathType Leaf)) {
        return $false
    }

    $ExpectedPythonPath = (Resolve-Path -LiteralPath $ExpectedPythonPath).Path
    $ExpectedCommandLine = '^\s*"?' + [regex]::Escape($ExpectedPythonPath) + '"?\s+-m\s+tweet_intelligence\s+run-server\s+--port\s+' + [regex]::Escape([string]$Port) + '\s*$'
    return (
        $ProcessInfo.ExecutablePath -and
        [string]::Equals($ProcessInfo.ExecutablePath, $ExpectedPythonPath, [StringComparison]::OrdinalIgnoreCase) -and
        $ProcessInfo.CommandLine -and
        $ProcessInfo.CommandLine -match $ExpectedCommandLine
    )
}

$ListenerConnections = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
    Where-Object { $_.OwningProcess -gt 0 })
if ($ListenerConnections.Count -eq 0) {
    Write-Host "[INFO] No listener found on port $Port." -ForegroundColor Green
    exit 0
}

$VerifiedCorePids = @()
$UnverifiedPids = @()
$OtherListenerPids = @()
foreach ($PidToCheck in ($ListenerConnections | Select-Object -ExpandProperty OwningProcess -Unique)) {
    try {
        $ProcessInfo = Get-CimInstance -ClassName Win32_Process -Filter "ProcessId = $PidToCheck" -ErrorAction Stop
        if (-not $ProcessInfo) {
            $UnverifiedPids += $PidToCheck
        } elseif (Test-TweetIntelligenceCoreProcess -ProcessInfo $ProcessInfo) {
            $VerifiedCorePids += $PidToCheck
        } else {
            $OtherListenerPids += $PidToCheck
        }
    } catch {
        Write-Host "[WARN] Could not verify listener owner PID ${PidToCheck}: $_" -ForegroundColor Yellow
        $UnverifiedPids += $PidToCheck
    }
}

if ($VerifiedCorePids.Count -eq 0) {
    $UnverifiedSummary = if ($UnverifiedPids.Count -gt 0) { " Unverified listener PID(s): $($UnverifiedPids -join ',')." } else { "" }
    $OtherSummary = if ($OtherListenerPids.Count -gt 0) { " Other listener PID(s): $($OtherListenerPids -join ',')." } else { "" }
    Write-Host "[FAIL] No listener could be verified as this repository's Tweet Intelligence core. No process was stopped.$UnverifiedSummary$OtherSummary" -ForegroundColor Red
    exit 1
}

$StopFailed = $false
foreach ($PidToStop in ($VerifiedCorePids | Select-Object -Unique)) {
    try {
        Write-Host "Terminating verified Tweet Intelligence core listener (PID: $PidToStop)..." -ForegroundColor White
        Stop-Process -Id $PidToStop -Force -ErrorAction Stop
        Write-Host "[PASS] Stopped verified core PID: $PidToStop" -ForegroundColor Green
    } catch {
        $StopFailed = $true
        Write-Host "[WARN] Failed stopping verified core PID ${PidToStop}: $_" -ForegroundColor Yellow
    }
}

Start-Sleep -Milliseconds 500
$RemainingConnections = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
    Where-Object { $_.OwningProcess -gt 0 })
$RemainingCorePids = @()
$RemainingUnverifiedPids = @()
$RemainingOtherPids = @()
foreach ($PidToCheck in ($RemainingConnections | Select-Object -ExpandProperty OwningProcess -Unique)) {
    try {
        $ProcessInfo = Get-CimInstance -ClassName Win32_Process -Filter "ProcessId = $PidToCheck" -ErrorAction Stop
        if (-not $ProcessInfo) {
            $RemainingUnverifiedPids += $PidToCheck
        } elseif (Test-TweetIntelligenceCoreProcess -ProcessInfo $ProcessInfo) {
            $RemainingCorePids += $PidToCheck
        } else {
            $RemainingOtherPids += $PidToCheck
        }
    } catch {
        $RemainingUnverifiedPids += $PidToCheck
    }
}

if ($RemainingCorePids.Count -eq 0 -and $RemainingUnverifiedPids.Count -eq 0 -and -not $StopFailed) {
    Write-Host "[PASS] No verified Tweet Intelligence core listener remains on port $Port." -ForegroundColor Green
    if ($RemainingOtherPids.Count -gt 0) {
        Write-Host "[INFO] Other listener PID(s) remain untouched: $($RemainingOtherPids -join ',')." -ForegroundColor Yellow
    }
    exit 0
}

if ($RemainingCorePids.Count -gt 0) {
    Write-Host "[FAIL] Verified core listener PID(s) remain on port $Port`: $($RemainingCorePids -join ',')." -ForegroundColor Red
}
if ($RemainingUnverifiedPids.Count -gt 0) {
    Write-Host "[FAIL] Could not verify whether listener PID(s) remain core processes: $($RemainingUnverifiedPids -join ',')." -ForegroundColor Red
}
exit 1
