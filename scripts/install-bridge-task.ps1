# Registers \TweetIntelBridge as a windowless, battery-safe Scheduled Task
# with AtLogOn + 1-minute watchdog (zero visible console popup).
param(
  [string]$RepoRoot = (Split-Path -Parent $PSScriptRoot)
)
$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path -LiteralPath $RepoRoot).Path
$bridgeExe = Join-Path $RepoRoot 'bin\ti-bridge.exe'
if (-not (Test-Path $bridgeExe)) {
  throw "ti-bridge.exe not found at $bridgeExe"
}
$escapedExe = $bridgeExe.Replace("'", "''")
$psArgs = "-NoProfile -NonInteractive -WindowStyle Hidden -Command `"& '$escapedExe' --listen 127.0.0.1:3011 --upstream 127.0.0.1:3010 --core-idle-timeout 60s`""
$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $psArgs -WorkingDirectory $RepoRoot
$trigger = New-ScheduledTaskTrigger -AtLogOn
$trigger.Repetition = (New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 1)).Repetition
$settings = New-ScheduledTaskSettingsSet `
  -StartWhenAvailable `
  -MultipleInstances IgnoreNew `
  -AllowStartIfOnBatteries `
  -DontStopIfGoingOnBatteries `
  -ExecutionTimeLimit ([TimeSpan]::Zero)
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'TweetIntelBridge' -TaskPath '\' -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force | Out-Null
Write-Output "Registered windowless \TweetIntelBridge task -> $bridgeExe (WorkingDirectory: $RepoRoot)"
