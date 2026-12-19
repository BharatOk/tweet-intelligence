<#
.SYNOPSIS
    Idempotently registers or updates all 8 \TweetIntel* Windows Scheduled Tasks (D-123 zero-window).

.DESCRIPTION
    Deterministically configures every production Tweet Intelligence Scheduled Task
    with:
      - Canonical -WorkingDirectory $RepoRoot (never a stale Downloads path)
      - Battery-safe settings (-AllowStartIfOnBatteries, -DontStopIfGoingOnBatteries,
        -StartWhenAvailable, -MultipleInstances IgnoreNew)
      - True zero-window execution on Windows 11 (NEVER -Execute 'powershell.exe'):
        * \TweetIntelBridge invokes native -H=windowsgui bin\ti-bridge.exe directly
          at logon with Task Scheduler RestartOnFailure (no PT1M repeating trigger).
        * All other 7 tasks invoke bin\ti-bridge.exe --exec-hidden (Win32 Job Object
          KILL_ON_JOB_CLOSE + CREATE_NO_WINDOW) so Windows Terminal is never spawned
          and child processes are never orphaned on timeout.
      - Interactive / Limited per-user principal

    Tasks managed:
      1. \TweetIntelBridge          - At logon + RestartOnFailure (ti-bridge.exe direct)
      2. \TweetIntelCloudSync       - Every 30m (ti-core.exe sync-cloud; backfill-vectors)
      3. \TweetIntelCloudTrigger    - Hourly (scripts\cloud_dispatch_trigger.ps1 via --exec-hidden)
      4. \TweetIntelLLMDrain        - Every 30m (ti-core.exe drain-llm -limit 40)
      5. \TweetIntelYouTubeSync     - Every 2h  (ti-core.exe sync-youtube -limit 25)
      6. \TweetIntelMediaSync       - Hourly    (ti-core.exe sync-media -limit 40; drain-media -limit 20)
      7. \TweetIntelDailyBackup     - Daily 3:30 AM (ti-core.exe reconcile-db; backup -no-register-task)
      8. \TweetIntelEnrichIncomplete - Every 6h  (ti-core.exe enrich-incomplete -limit 60, +35m offset)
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

$taskLogDir = Join-Path $DataDir 'task-logs'
if (-not (Test-Path -LiteralPath $taskLogDir)) {
  New-Item -ItemType Directory -Path $taskLogDir -Force | Out-Null
}
$enrichLogPath = Join-Path $taskLogDir 'enrich.log'
$mediaSyncLogPath = Join-Path $taskLogDir 'media_sync.log'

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

function New-TiBridgeSettings {
  return New-ScheduledTaskSettingsSet `
    -Hidden `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -RestartCount 999 `
    -RestartInterval (New-TimeSpan -Minutes 1)
}

function New-RepeatingTrigger {
  param(
    [Parameter(Mandatory = $true)][TimeSpan]$Interval,
    [DateTime]$StartAt = (Get-Date).AddMinutes(1)
  )
  return New-ScheduledTaskTrigger -Once -At $StartAt -RepetitionInterval $Interval
}

$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
$startAt = (Get-Date).AddMinutes(1)

# D-123: Every task executes native -H=windowsgui ti-bridge.exe directly (ZERO powershell.exe task actions).
$taskSpecs = @(
  @{
    Name      = 'TweetIntelBridge'
    Execute   = $bridgeExe
    Arguments = '--listen 127.0.0.1:3011 --upstream 127.0.0.1:3010 --core-idle-timeout 60s'
    Trigger   = New-ScheduledTaskTrigger -AtLogOn
    Settings  = New-TiBridgeSettings
  },
  @{
    Name      = 'TweetIntelCloudSync'
    Execute   = $bridgeExe
    Arguments = "--exec-hidden --timeout 15m --log `"$RepoRoot\data\task-logs\cloud_sync.log`" --workdir `"$RepoRoot`" -- `"$coreExe`" sync-cloud -data-dir `"$DataDir`" --then `"$coreExe`" backfill-vectors -data-dir `"$DataDir`" -limit 60"
    Trigger   = New-RepeatingTrigger -Interval (New-TimeSpan -Minutes 30) -StartAt $startAt.AddMinutes(2)
    TimeLimit = New-TimeSpan -Minutes 18
  },
  @{
    Name      = 'TweetIntelCloudTrigger'
    Execute   = $bridgeExe
    Arguments = "--exec-hidden --timeout 5m --log `"$RepoRoot\data\task-logs\cloud_trigger.log`" --workdir `"$RepoRoot`" -- powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$cloudTriggerScript`""
    Trigger   = New-RepeatingTrigger -Interval (New-TimeSpan -Hours 1) -StartAt $startAt.AddMinutes(5)
    TimeLimit = New-TimeSpan -Minutes 7
  },
  @{
    Name      = 'TweetIntelLLMDrain'
    Execute   = $bridgeExe
    Arguments = "--exec-hidden --timeout 20m --log `"$RepoRoot\data\task-logs\llm_drain.log`" --workdir `"$RepoRoot`" -- `"$coreExe`" drain-llm -data-dir `"$DataDir`" -limit 40"
    Trigger   = New-RepeatingTrigger -Interval (New-TimeSpan -Minutes 30) -StartAt $startAt.AddMinutes(8)
    TimeLimit = New-TimeSpan -Minutes 25
  },
  @{
    Name      = 'TweetIntelYouTubeSync'
    Execute   = $bridgeExe
    Arguments = "--exec-hidden --timeout 25m --log `"$RepoRoot\data\task-logs\youtube_sync.log`" --workdir `"$RepoRoot`" -- `"$coreExe`" sync-youtube -data-dir `"$DataDir`" -limit 25"
    Trigger   = New-RepeatingTrigger -Interval (New-TimeSpan -Hours 2) -StartAt $startAt.AddMinutes(11)
    TimeLimit = New-TimeSpan -Minutes 30
  },
  @{
    Name      = 'TweetIntelMediaSync'
    Execute   = $bridgeExe
    Arguments = "--exec-hidden --timeout 20m --log `"$mediaSyncLogPath`" --workdir `"$RepoRoot`" -- `"$coreExe`" sync-media -data-dir `"$DataDir`" -limit 40 --then `"$coreExe`" drain-media -data-dir `"$DataDir`" -limit 20"
    Trigger   = New-RepeatingTrigger -Interval (New-TimeSpan -Hours 1) -StartAt $startAt.AddMinutes(14)
    TimeLimit = New-TimeSpan -Minutes 25
  },
  @{
    Name      = 'TweetIntelDailyBackup'
    Execute   = $bridgeExe
    Arguments = "--exec-hidden --timeout 15m --log `"$RepoRoot\data\task-logs\daily_backup.log`" --workdir `"$RepoRoot`" -- `"$coreExe`" reconcile-db -data-dir `"$DataDir`" --then `"$coreExe`" backup -data-dir `"$DataDir`" -no-register-task"
    Trigger   = New-ScheduledTaskTrigger -Daily -At '03:30'
    TimeLimit = New-TimeSpan -Minutes 18
  },
  @{
    Name      = 'TweetIntelEnrichIncomplete'
    Execute   = $bridgeExe
    Arguments = "--exec-hidden --timeout 15m --log `"$enrichLogPath`" --workdir `"$RepoRoot`" -- `"$coreExe`" enrich-incomplete -data-dir `"$DataDir`" -limit 60"
    Trigger   = New-RepeatingTrigger -Interval (New-TimeSpan -Hours 6) -StartAt $startAt.AddMinutes(35)
    TimeLimit = New-TimeSpan -Minutes 20
  }
)

$failedTasks = @()
foreach ($spec in $taskSpecs) {
  $action = New-ScheduledTaskAction -Execute $spec.Execute -Argument $spec.Arguments -WorkingDirectory $RepoRoot
  $settings = if ($spec.ContainsKey('Settings') -and $spec.Settings) {
    $spec.Settings
  } else {
    New-TiTaskSettings -ExecutionTimeLimit $spec.TimeLimit
  }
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

if ($failedTasks -notcontains 'TweetIntelBridge') {
  # Wave 71 (Area F P1): Guarantee Task Scheduler owns \TweetIntelBridge so RestartOnFailure=999 stays active.
  # Stop any out-of-band ti-bridge.exe listener (preserving --exec-hidden worker wrappers), wait for :3011 release,
  # start via Task Scheduler, and verify State -eq 'Running'.
  Stop-ScheduledTask -TaskPath '\' -TaskName 'TweetIntelBridge' -ErrorAction SilentlyContinue
  try {
    $bridgeProcs = Get-CimInstance Win32_Process -Filter "Name='ti-bridge.exe'" -ErrorAction Stop
    foreach ($proc in $bridgeProcs) {
      if ([string]::IsNullOrWhiteSpace($proc.CommandLine) -or ($proc.CommandLine -notmatch '--exec-hidden')) {
        Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
      }
    }
  } catch {
    Get-Process -Name 'ti-bridge' -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
  }
  try {
    $portListeners = Get-NetTCPConnection -LocalPort 3011 -State Listen -ErrorAction SilentlyContinue
    foreach ($conn in $portListeners) {
      $owner = Get-Process -Id $conn.OwningProcess -ErrorAction SilentlyContinue
      if ($owner -and $owner.ProcessName -ieq 'ti-bridge') {
        Stop-Process -Id $owner.Id -Force -ErrorAction SilentlyContinue
      }
    }
  } catch { }

  $portDeadline = (Get-Date).AddSeconds(5)
  while ((Get-Date) -lt $portDeadline) {
    $stillListening = Get-NetTCPConnection -LocalPort 3011 -State Listen -ErrorAction SilentlyContinue
    if (-not $stillListening) { break }
    Start-Sleep -Milliseconds 250
  }

  Start-ScheduledTask -TaskPath '\' -TaskName 'TweetIntelBridge'
  $startDeadline = (Get-Date).AddSeconds(5)
  $bridgeState = $null
  while ((Get-Date) -lt $startDeadline) {
    $bridgeState = (Get-ScheduledTask -TaskPath '\' -TaskName 'TweetIntelBridge').State
    if ($bridgeState -eq 'Running') { break }
    Start-Sleep -Milliseconds 250
  }
  if ($bridgeState -ne 'Running') {
    $bridgeInfo = Get-ScheduledTaskInfo -TaskPath '\' -TaskName 'TweetIntelBridge' -ErrorAction SilentlyContinue
    throw "Scheduled Task '\TweetIntelBridge' failed to reach Running state (State: $bridgeState, LastTaskResult: $($bridgeInfo.LastTaskResult))."
  }
}

# Verification summary table for all 8 tasks
$summary = foreach ($spec in $taskSpecs) {
  $task = Get-ScheduledTask -TaskPath '\' -TaskName $spec.Name
  $info = Get-ScheduledTaskInfo -TaskPath '\' -TaskName $spec.Name
  $firstAction = $task.Actions | Select-Object -First 1
  [PSCustomObject]@{
    TaskName                   = $task.TaskName
    Execute                    = $firstAction.Execute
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
