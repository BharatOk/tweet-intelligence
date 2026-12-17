# Registers \TweetIntelBridge as a zero-window, battery-safe Scheduled Task (D-123).
# Invokes native -H=windowsgui bin\ti-bridge.exe directly at logon with Task Scheduler
# RestartOnFailure (no powershell.exe wrapper, no PT1M repeating trigger).
param(
  [string]$RepoRoot = (Split-Path -Parent $PSScriptRoot)
)
$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path -LiteralPath $RepoRoot).Path
$bridgeExe = Join-Path $RepoRoot 'bin\ti-bridge.exe'
if (-not (Test-Path -LiteralPath $bridgeExe)) {
  throw "ti-bridge.exe not found at $bridgeExe"
}
$action = New-ScheduledTaskAction `
  -Execute $bridgeExe `
  -Argument '--listen 127.0.0.1:3011 --upstream 127.0.0.1:3010 --core-idle-timeout 60s' `
  -WorkingDirectory $RepoRoot
$trigger = New-ScheduledTaskTrigger -AtLogOn
$settings = New-ScheduledTaskSettingsSet `
  -Hidden `
  -StartWhenAvailable `
  -MultipleInstances IgnoreNew `
  -AllowStartIfOnBatteries `
  -DontStopIfGoingOnBatteries `
  -ExecutionTimeLimit ([TimeSpan]::Zero) `
  -RestartCount 999 `
  -RestartInterval (New-TimeSpan -Minutes 1)
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'TweetIntelBridge' -TaskPath '\' -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force | Out-Null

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

Write-Output "Registered and started zero-window \TweetIntelBridge task -> $bridgeExe (WorkingDirectory: $RepoRoot, State: $bridgeState)"
