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

. (Join-Path $PSScriptRoot 'install-contract.ps1')
$ProjectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Contract=Get-TweetIntelligenceInstallContract $ProjectRoot
if($Port -eq 3010){
    $StartupTask=Get-ScheduledTask -TaskName $Contract.TaskName -ErrorAction SilentlyContinue
    if($StartupTask){
        if(-not (Test-TweetIntelligenceStartupTask $StartupTask $Contract -AllowLegacy)){
            Write-Host '[FAIL] Startup task ownership is ambiguous; no task or process was stopped.' -ForegroundColor Red
            exit 1
        }
        if($StartupTask.State -eq 'Running'){
            Stop-ScheduledTask -TaskName $Contract.TaskName -ErrorAction Stop
            $Deadline=[DateTime]::UtcNow.AddSeconds(5)
            do{
                $StartupTask=Get-ScheduledTask -TaskName $Contract.TaskName -ErrorAction Stop
                if(-not $StartupTask -or $StartupTask.State -ne 'Running'){break}
                Start-Sleep -Milliseconds 100
            }while([DateTime]::UtcNow -lt $Deadline)
            if($StartupTask -and $StartupTask.State -eq 'Running'){
                Write-Host '[FAIL] Managed startup task did not stop; no further process was stopped.' -ForegroundColor Red
                exit 1
            }
        }
    }
}

Write-Host "Stopping Tweet Intelligence server on port $Port..." -ForegroundColor Cyan

function Test-TweetIntelligenceCoreProcess {
    param (
        [Parameter(Mandatory = $true)]
        $ProcessInfo
    )

    if (-not $ProcessInfo.ExecutablePath -or -not $ProcessInfo.CommandLine) { return $false }

    $ExpectedGoExe = Join-Path $PSScriptRoot '..\bin\ti-core.exe'
    if (Test-Path -LiteralPath $ExpectedGoExe -PathType Leaf) {
        $ResolvedGoExe = (Resolve-Path -LiteralPath $ExpectedGoExe).Path
        if ([string]::Equals($ProcessInfo.ExecutablePath, $ResolvedGoExe, [StringComparison]::OrdinalIgnoreCase) -and
            $ProcessInfo.CommandLine -match ('(?i)\bserve\b.*--port\s+' + [regex]::Escape([string]$Port) + '\b')) {
            return $true
        }
    }

    $VenvConfigPath = Join-Path $PSScriptRoot '..\.venv\pyvenv.cfg'
    $BaseHome = $null
    if (Test-Path -LiteralPath $VenvConfigPath -PathType Leaf) {
        $VenvConfig = Get-Content -LiteralPath $VenvConfigPath -Raw
        $BaseHome = [regex]::Match($VenvConfig, '(?m)^home\s*=\s*(.+)$').Groups[1].Value.Trim()
    }

    foreach ($Interpreter in @('python.exe', 'pythonw.exe')) {
        $ExpectedPythonPath = Join-Path $PSScriptRoot "..\.venv\Scripts\$Interpreter"
        if (-not (Test-Path -LiteralPath $ExpectedPythonPath -PathType Leaf)) { continue }
        $ExpectedPythonPath = (Resolve-Path -LiteralPath $ExpectedPythonPath).Path
        $ExpectedCommandLine = '^\s*"?' + [regex]::Escape($ExpectedPythonPath) + '"?\s+-m\s+tweet_intelligence\s+run-server\s+--port\s+' + [regex]::Escape([string]$Port) + '\s*$'
        if ($ProcessInfo.CommandLine -notmatch $ExpectedCommandLine) { continue }

        # Windows venv launchers may expose the configured base interpreter image.
        $AllowedImages = @($ExpectedPythonPath)
        if ($BaseHome -and [IO.Path]::IsPathRooted($BaseHome)) {
            $BaseInterpreter = Join-Path $BaseHome $Interpreter
            if (Test-Path -LiteralPath $BaseInterpreter -PathType Leaf) {
                $AllowedImages += (Resolve-Path -LiteralPath $BaseInterpreter).Path
            }
        }
        return [bool]($AllowedImages | Where-Object {
            [string]::Equals($ProcessInfo.ExecutablePath, $_, [StringComparison]::OrdinalIgnoreCase)
        })
    }
    return $false
}

try {
    $ListenerConnections = @(Get-NetTCPConnection -ErrorAction Stop |
        Where-Object { $_.LocalPort -eq $Port -and $_.State -eq 'Listen' -and $_.OwningProcess -gt 0 })
} catch {
    Write-Host "[FAIL] Could not query listeners on port $Port; no process was stopped: $_" -ForegroundColor Red
    exit 1
}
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
        if (-not $ProcessInfo -or -not $ProcessInfo.CreationDate) {
            $UnverifiedPids += $PidToCheck
        } elseif (Test-TweetIntelligenceCoreProcess -ProcessInfo $ProcessInfo) {
            $ProcessObject = Get-Process -Id $PidToCheck -ErrorAction Stop
            $VerifiedCorePids += [pscustomobject]@{
                Id = [int]$PidToCheck
                CreationDate = [string]$ProcessInfo.CreationDate
                StartTimeTicks = [long]$ProcessObject.StartTime.ToUniversalTime().Ticks
            }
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
foreach ($VerifiedCoreProcess in $VerifiedCorePids) {
    $PidToStop = $VerifiedCoreProcess.Id
    try {
        $CurrentProcess = Get-Process -Id $PidToStop -ErrorAction Stop
        if ([long]$CurrentProcess.StartTime.ToUniversalTime().Ticks -ne $VerifiedCoreProcess.StartTimeTicks) {
            $StopFailed = $true
            Write-Host "[WARN] PID $PidToStop has a different process start time; it was not stopped." -ForegroundColor Yellow
            continue
        }

        $CurrentProcessInfo = Get-CimInstance -ClassName Win32_Process -Filter "ProcessId = $PidToStop" -ErrorAction Stop
        if (-not $CurrentProcessInfo -or
            -not [string]::Equals([string]$CurrentProcessInfo.CreationDate, $VerifiedCoreProcess.CreationDate, [StringComparison]::Ordinal) -or
            -not (Test-TweetIntelligenceCoreProcess -ProcessInfo $CurrentProcessInfo)) {
            $StopFailed = $true
            Write-Host "[WARN] PID $PidToStop no longer matches the verified core identity; it was not stopped." -ForegroundColor Yellow
            continue
        }

        $CurrentListeners = @(Get-NetTCPConnection -ErrorAction Stop |
            Where-Object { $_.LocalPort -eq $Port -and $_.State -eq 'Listen' -and $_.OwningProcess -eq $PidToStop })
        if ($CurrentListeners.Count -eq 0) {
            Write-Host "[INFO] PID $PidToStop no longer listens on port $Port; it was not stopped." -ForegroundColor Yellow
            continue
        }

        Write-Host "Terminating verified Tweet Intelligence core listener (PID: $PidToStop)..." -ForegroundColor White
        Stop-Process -InputObject $CurrentProcess -Force -ErrorAction Stop
        if (-not $CurrentProcess.WaitForExit(5000)) { throw "Verified core PID $PidToStop did not exit within 5 seconds." }
        Write-Host "[PASS] Stopped verified core PID: $PidToStop" -ForegroundColor Green
    } catch {
        $StopFailed = $true
        Write-Host "[WARN] Failed stopping verified core PID ${PidToStop}: $_" -ForegroundColor Yellow
    }
}

Start-Sleep -Milliseconds 500
try {
    $RemainingConnections = @(Get-NetTCPConnection -ErrorAction Stop |
        Where-Object { $_.LocalPort -eq $Port -and $_.State -eq 'Listen' -and $_.OwningProcess -gt 0 })
} catch {
    Write-Host "[FAIL] Could not verify listeners after the stop attempt: $_" -ForegroundColor Red
    exit 1
}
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
