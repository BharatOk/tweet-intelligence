<#
.SYNOPSIS
    Registers Tweet Intelligence startup for the current Windows user.
.DESCRIPTION
    Installs one logon task and the fixed native messaging host registration.
    The Brave registry location is treated as a candidate until a real extension
    to host roundtrip succeeds in Brave Profile 5.
#>

[CmdletBinding()]
param (
    [string]$ExtensionId = "jfifbdkieikenoclifikagoibdekehpf"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$TaskName = "Tweet Intelligence Core"
$TaskDescription = "Tweet Intelligence managed logon start task."
$HostName = "com.sharkoutbound.tweet_intelligence"
$ExpectedExtensionId = "jfifbdkieikenoclifikagoibdekehpf"

if ($ExtensionId -ne $ExpectedExtensionId) {
    Write-Host "[FAIL] Extension ID must remain $ExpectedExtensionId. The native host will not allow a different origin." -ForegroundColor Red
    exit 1
}

$StartScript = Join-Path $ProjectRoot "scripts\start.ps1"
$HostExecutable = Join-Path $ProjectRoot "dist\TweetIntelligenceNativeHost.exe"
$HostManifestPath = Join-Path $ProjectRoot "dist\$HostName.json"
foreach ($RequiredPath in @($StartScript, $HostExecutable, $HostManifestPath)) {
    if (-not (Test-Path -LiteralPath $RequiredPath -PathType Leaf)) {
        Write-Host "[FAIL] Required startup file is missing: $RequiredPath. Run scripts/package.ps1 first." -ForegroundColor Red
        exit 1
    }
}

$NativeManifest = Get-Content -LiteralPath $HostManifestPath -Raw | ConvertFrom-Json
$ExpectedOrigin = "chrome-extension://$ExtensionId/"
if ($NativeManifest.name -ne $HostName -or
    $NativeManifest.path -ne "TweetIntelligenceNativeHost.exe" -or
    $NativeManifest.type -ne "stdio" -or
    $NativeManifest.allowed_origins.Count -ne 1 -or
    $NativeManifest.allowed_origins[0] -ne $ExpectedOrigin -or
    $NativeManifest.allowed_origins[0] -match "\*") {
    Write-Host "[FAIL] Native host manifest must allow only $ExpectedOrigin and point to the bundled executable." -ForegroundColor Red
    exit 1
}

# Brave's Windows registry root is a candidate, not proof of browser support.
# Require it to exist already and refuse to replace an existing registration.
$BraveHostRoot = "HKCU:\Software\BraveSoftware\Brave-Browser\NativeMessagingHosts"
if (-not (Test-Path -LiteralPath $BraveHostRoot)) {
    Write-Host "[FAIL] Brave's per-user NativeMessagingHosts registry root was not found. No native host key was written. Open Brave once, then rerun scripts/install-startup.ps1; if the root remains absent, the Brave registration path must be verified before setup." -ForegroundColor Red
    exit 2
}
$NativeHostKey = Join-Path $BraveHostRoot $HostName
$HostKeyCreated = $false
if (Test-Path -LiteralPath $NativeHostKey) {
    $RegisteredManifest = (Get-Item -LiteralPath $NativeHostKey).GetValue("")
    if (-not $RegisteredManifest -or
        -not [string]::Equals([IO.Path]::GetFullPath($RegisteredManifest), [IO.Path]::GetFullPath($HostManifestPath), [StringComparison]::OrdinalIgnoreCase)) {
        Write-Host "[FAIL] Native host key '$NativeHostKey' already points elsewhere. It was not changed." -ForegroundColor Red
        exit 1
    }
} else {
    $HostKeyCreated = $true
}

# Register the current-user logon task. Existing tasks are accepted only when
# they already point to this exact fixed launcher and carry our description.
$PowerShellExe = Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe"
$TaskArguments = "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$StartScript`" -Background -Port 3010"
$ExistingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
$TaskAction = New-ScheduledTaskAction -Execute $PowerShellExe -Argument $TaskArguments -WorkingDirectory $ProjectRoot
$TaskTrigger = New-ScheduledTaskTrigger -AtLogOn -User ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -RandomDelay ([TimeSpan]::FromSeconds(20))
$TaskSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew
$TaskPrincipal = New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited

if ($ExistingTask) {
    $ExistingAction = $ExistingTask.Actions | Select-Object -First 1
    if ($ExistingTask.Description -ne $TaskDescription -or
        $ExistingAction.Execute -ne $PowerShellExe -or
        $ExistingAction.Arguments -ne $TaskArguments -or
        $ExistingAction.WorkingDirectory -ne $ProjectRoot) {
        Write-Host "[FAIL] Scheduled task '$TaskName' already exists with different ownership or action. It was not changed." -ForegroundColor Red
        exit 1
    }
    Set-ScheduledTask -TaskName $TaskName -Action $TaskAction -Trigger $TaskTrigger -Settings $TaskSettings -Principal $TaskPrincipal | Out-Null
    Write-Host "[PASS] Existing Tweet Intelligence logon task refreshed idempotently." -ForegroundColor Green
} else {
    Register-ScheduledTask -TaskName $TaskName -Action $TaskAction -Trigger $TaskTrigger -Settings $TaskSettings -Principal $TaskPrincipal -Description $TaskDescription | Out-Null
    Write-Host "[PASS] Registered per-user Task Scheduler start at logon (20-second delay)." -ForegroundColor Green
}

if ($HostKeyCreated) {
    New-Item -Path $NativeHostKey | Out-Null
    Set-Item -LiteralPath $NativeHostKey -Value $HostManifestPath
}

$RegisteredManifest = (Get-Item -LiteralPath $NativeHostKey).GetValue("")
if (-not $RegisteredManifest -or -not [string]::Equals([IO.Path]::GetFullPath($RegisteredManifest), [IO.Path]::GetFullPath($HostManifestPath), [StringComparison]::OrdinalIgnoreCase)) {
    if ($HostKeyCreated) { Remove-Item -LiteralPath $NativeHostKey -Force }
    Write-Host "[FAIL] Native host registry value did not verify. The new key was removed; no unrelated key was changed." -ForegroundColor Red
    exit 1
}

Write-Host "[PASS] Registered native host manifest at $NativeHostKey." -ForegroundColor Green
Write-Host "[PENDING] Brave lookup is not proven by registry presence. In Brave Profile 5 open Tweet Intelligence Diagnostics and click Start backend; only a successful button roundtrip verifies this host registration." -ForegroundColor Yellow
Write-Host "[PENDING] If the click reports the host is missing, capture the exact error and remove only this host key before trying another verified Brave registry location." -ForegroundColor Yellow
