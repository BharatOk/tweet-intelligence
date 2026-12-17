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
Write-Output "Registered zero-window \TweetIntelBridge task -> $bridgeExe (WorkingDirectory: $RepoRoot)"
