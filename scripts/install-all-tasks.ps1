<#
.SYNOPSIS
    Idempotently registers or updates all 8 \TweetIntel* Windows Scheduled Tasks.

.DESCRIPTION
    Deterministically configures every production Tweet Intelligence Scheduled Task
    with:
      - Canonical -WorkingDirectory $RepoRoot (never a stale Downloads path)
      - Battery-safe settings (-AllowStartIfOnBatteries, -DontStopIfGoingOnBatteries,
        -StartWhenAvailable, -MultipleInstances IgnoreNew)
      - Windowless execution (-WindowStyle Hidden)
      - Interactive / Limited per-user principal

    Tasks managed:
      1. \TweetIntelBridge      - At logon + 1m watchdog (ti-bridge.exe)
      2. \TweetIntelCloudSync   - Every 30m (ti-core.exe sync-cloud)
      3. \TweetIntelCloudTrigger - Hourly (scripts\cloud_dispatch_trigger.ps1)
      4. \TweetIntelLLMDrain    - Every 30m (ti-core.exe drain-llm -limit 40)
      5. \TweetIntelYouTubeSync - Every 2h  (ti-core.exe sync-youtube -limit 25)
      6. \TweetIntelMediaSync   - Hourly    (ti-core.exe sync-media -limit 40; drain-media -limit 20)
      7. \TweetIntelDailyBackup     - Daily 3:30 AM (ti-core.exe backup -no-register-task)
      8. \TweetIntelEnrichIncomplete - Every 6h  (ti-core.exe enrich-incomplete -limit 60)
#>
[CmdletBinding()]
param(
  [string]$RepoRoot = '',
  [string]$DataDir = ''
)

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
  $scriptDir = $PSScriptRoot
  if ([string]::IsNullOrWhiteSpace($scriptDir) -and $MyInvocation.MyCommand.Path) {
    $scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
  }
  if (-not [string]::IsNullOrWhiteSpace($scriptDir) -and (Split-Path -Leaf $scriptDir) -ieq 'scripts') {
    $RepoRoot = Split-Path -Parent $scriptDir
  } else {
    $RepoRoot = (Get-Location).Path
  }
}
$RepoRoot = (Resolve-Path -LiteralPath $RepoRoot).Path
if ([string]::IsNullOrWhiteSpace($DataDir)) {
  $DataDir = Join-Path $RepoRoot 'data'
} elseif (-not [System.IO.Path]::IsPathRooted($DataDir)) {
  $DataDir = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $DataDir))
} else {
  $DataDir = [System.IO.Path]::GetFullPath($DataDir)
}

$bridgeExe = Join-Path $RepoRoot 'bin\ti-bridge.exe'
$coreExe = Join-Path $RepoRoot 'bin\ti-core.exe'
$cloudTriggerScript = Join-Path $RepoRoot 'scripts\cloud_dispatch_trigger.ps1'

foreach ($requiredPath in @($bridgeExe, $coreExe, $cloudTriggerScript)) {
  if (-not (Test-Path -LiteralPath $requiredPath)) {
    throw "Required file not found: $requiredPath"
  }
}

function Escape-PsSingleQuote {
  param([Parameter(Mandatory = $true)][string]$Value)
  return $Value.Replace("'", "''")
}

function New-TiTaskSettings {
  param([TimeSpan]$ExecutionTimeLimit = (New-TimeSpan -Minutes 20))
  return New-ScheduledTaskSettingsSet `
    -Hidden `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit $ExecutionTimeLimit
}

function New-RepeatingTrigger {
  param(
    [Parameter(Mandatory = $true)][TimeSpan]$Interval,
    [DateTime]$StartAt = (Get-Date).AddMinutes(1)
  )
  return New-ScheduledTaskTrigger -Once -At $StartAt -RepetitionInterval $Interval
}

$escapedRepoRoot = Escape-PsSingleQuote $RepoRoot
$escapedBridgeExe = Escape-PsSingleQuote $bridgeExe
$escapedCoreExe = Escape-PsSingleQuote $coreExe
$escapedDataDir = Escape-PsSingleQuote $DataDir
$escapedCloudTrigger = Escape-PsSingleQuote $cloudTriggerScript

$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
$startAt = (Get-Date).AddMinutes(1)

# 1. TweetIntelBridge (AtLogOn + separate 1-minute repeating watchdog trigger)
$bridgeTrigger = @(
  (New-ScheduledTaskTrigger -AtLogOn),
  (New-ScheduledTaskTrigger -Once -At $startAt -RepetitionInterval (New-TimeSpan -Minutes 1))
)

$taskSpecs = @(
  @{
    Name      = 'TweetIntelBridge'
    PsArgs    = "-NoProfile -NonInteractive -WindowStyle Hidden -Command `"`$up = `$false; try { `$c = New-Object System.Net.Sockets.TcpClient; `$ar = `$c.BeginConnect('127.0.0.1', 3011, `$null, `$null); if (`$ar.AsyncWaitHandle.WaitOne(500, `$false) -and `$c.Connected) { `$c.EndConnect(`$ar); `$up = `$true }; `$c.Close() } catch {}; if (-not `$up) { Get-Process -Name 'ti-bridge' -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue; Start-Process -FilePath '$escapedBridgeExe' -ArgumentList '--listen','127.0.0.1:3011','--upstream','127.0.0.1:3010','--core-idle-timeout','60s' -WorkingDirectory '$escapedRepoRoot' -WindowStyle Hidden }`""
    Trigger   = $bridgeTrigger
    TimeLimit = New-TimeSpan -Minutes 2
  },
  @{
    Name      = 'TweetIntelCloudSync'
    PsArgs    = "-NoProfile -NonInteractive -WindowStyle Hidden -Command `"& '$escapedCoreExe' sync-cloud -data-dir '$escapedDataDir'; `$rc = `$LASTEXITCODE; & '$escapedCoreExe' backfill-vectors -data-dir '$escapedDataDir' -limit 60; if (`$rc -ne 0) { exit `$rc }`""
    Trigger   = New-RepeatingTrigger -Interval (New-TimeSpan -Minutes 30) -StartAt $startAt.AddMinutes(2)
    TimeLimit = New-TimeSpan -Minutes 15
  },
  @{
    Name      = 'TweetIntelCloudTrigger'
    PsArgs    = "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"& '$escapedCloudTrigger'`""
    Trigger   = New-RepeatingTrigger -Interval (New-TimeSpan -Hours 1) -StartAt $startAt.AddMinutes(5)
    TimeLimit = New-TimeSpan -Minutes 5
  },
  @{
    Name      = 'TweetIntelLLMDrain'
    PsArgs    = "-NoProfile -NonInteractive -WindowStyle Hidden -Command `"& '$escapedCoreExe' drain-llm -data-dir '$escapedDataDir' -limit 40`""
    Trigger   = New-RepeatingTrigger -Interval (New-TimeSpan -Minutes 30) -StartAt $startAt.AddMinutes(8)
    TimeLimit = New-TimeSpan -Minutes 25
  },
  @{
    Name      = 'TweetIntelYouTubeSync'
    PsArgs    = "-NoProfile -NonInteractive -WindowStyle Hidden -Command `"& '$escapedCoreExe' sync-youtube -data-dir '$escapedDataDir' -limit 25`""
    Trigger   = New-RepeatingTrigger -Interval (New-TimeSpan -Hours 2) -StartAt $startAt.AddMinutes(11)
    TimeLimit = New-TimeSpan -Minutes 30
  },
  @{
    Name      = 'TweetIntelMediaSync'
    PsArgs    = "-NoProfile -NonInteractive -WindowStyle Hidden -Command `"& '$escapedCoreExe' sync-media -data-dir '$escapedDataDir' -limit 40; `$rc1 = `$LASTEXITCODE; & '$escapedCoreExe' drain-media -data-dir '$escapedDataDir' -limit 20; `$rc2 = `$LASTEXITCODE; if (`$rc1 -ne 0) { exit `$rc1 }; exit `$rc2`""
    Trigger   = New-RepeatingTrigger -Interval (New-TimeSpan -Hours 1) -StartAt $startAt.AddMinutes(14)
    TimeLimit = New-TimeSpan -Minutes 30
  },
  @{
    Name      = 'TweetIntelDailyBackup'
    PsArgs    = "-NoProfile -NonInteractive -WindowStyle Hidden -Command `"& '$escapedCoreExe' reconcile-db -data-dir '$escapedDataDir'; & '$escapedCoreExe' backup -data-dir '$escapedDataDir' -no-register-task`""
    Trigger   = New-ScheduledTaskTrigger -Daily -At '03:30'
    TimeLimit = New-TimeSpan -Minutes 15
  },
  @{
    Name      = 'TweetIntelEnrichIncomplete'
    PsArgs    = "-NoProfile -NonInteractive -WindowStyle Hidden -Command `"`$logDir = Join-Path '$escapedDataDir' 'task-logs'; if (-not (Test-Path -LiteralPath `$logDir)) { New-Item -ItemType Directory -Path `$logDir -Force | Out-Null }; & '$escapedCoreExe' enrich-incomplete -data-dir '$escapedDataDir' -limit 60 *>> (Join-Path `$logDir 'enrich.log'); exit `$LASTEXITCODE`""
    Trigger   = New-RepeatingTrigger -Interval (New-TimeSpan -Hours 6) -StartAt $startAt.AddMinutes(25)
    TimeLimit = New-TimeSpan -Minutes 20
  }
)

$failedTasks = @()
foreach ($spec in $taskSpecs) {
  $action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $spec.PsArgs -WorkingDirectory $RepoRoot
  $settings = New-TiTaskSettings -ExecutionTimeLimit $spec.TimeLimit
  try {
    Register-ScheduledTask `
      -TaskName $spec.Name `
      -TaskPath '\' `
      -Action $action `
      -Trigger $spec.Trigger `
      -Settings $settings `
      -Principal $principal `
      -Force | Out-Null
  } catch {
    $failedTasks += $spec.Name
    Write-Warning "Could not update task '$($spec.Name)' (if previously registered elevated, re-run from an Administrator shell): $($_.Exception.Message)"
  }
}

# Verification summary table for all 8 tasks
$summary = foreach ($spec in $taskSpecs) {
  $task = Get-ScheduledTask -TaskPath '\' -TaskName $spec.Name
  $info = Get-ScheduledTaskInfo -TaskPath '\' -TaskName $spec.Name
  $firstAction = $task.Actions | Select-Object -First 1
  [PSCustomObject]@{
    TaskName                   = $task.TaskName
    WorkingDirectory           = $firstAction.WorkingDirectory
    DisallowStartIfOnBatteries = $task.Settings.DisallowStartIfOnBatteries
    StopIfGoingOnBatteries     = $task.Settings.StopIfGoingOnBatteries
    NextRunTime                = $info.NextRunTime
    State                      = $task.State
  }
}

Write-Output "Registered/updated $($taskSpecs.Count) Tweet Intelligence scheduled tasks (RepoRoot: $RepoRoot, DataDir: $DataDir):"
$summary | Format-Table -AutoSize

# Wave 66 (P2-10): Remove orphaned disabled legacy 'Tweet Intelligence *' tasks if present
foreach ($legacyName in @(
  'Tweet Intelligence Core',
  'Tweet Intelligence Backfill Monitor',
  'Tweet Intelligence Post-Drain Chain',
  'Tweet Intelligence Soak Driver',
  'Tweet Intelligence Watchlist Sync'
)) {
  try {
    $lt = Get-ScheduledTask -TaskName $legacyName -ErrorAction SilentlyContinue
    if ($lt -and $lt.State -eq 'Disabled') {
      Unregister-ScheduledTask -TaskName $legacyName -Confirm:$false -ErrorAction SilentlyContinue
      Write-Host "Removed legacy disabled task: $legacyName"
    }
  } catch { }
}
