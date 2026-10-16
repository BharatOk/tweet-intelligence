<#
.SYNOPSIS
    Registers Tweet Intelligence startup for the current Windows user.
.DESCRIPTION
    Installs one logon task and the fixed native messaging host registration.
    Registers the native messaging host under Chromium's Windows host registry path.
#>

[CmdletBinding()]
param (
    [string]$ExtensionId = "abcckjflghfoiodbijgppbkfbojalidk"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
. (Join-Path $PSScriptRoot 'install-contract.ps1')
$Contract=Get-TweetIntelligenceInstallContract $ProjectRoot
$TaskName=$Contract.TaskName
$TaskDescription=$Contract.TaskDescription
$HostName=$Contract.HostName
$ExpectedExtensionId=$Contract.ExtensionId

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
if (-not (Test-TweetIntelligenceNativeManifest $NativeManifest $Contract)) {
    Write-Host "[FAIL] Native host manifest must allow only $ExpectedOrigin and point to the bundled executable." -ForegroundColor Red
    exit 1
}

# The fixed per-user key may be created on a fresh Chromium installation.
$NativeHostKey=$Contract.NativeHostKey
$HostKeyCreated = $false
if (Test-Path -LiteralPath $NativeHostKey) {
    $RegisteredManifest = (Get-Item -LiteralPath $NativeHostKey).GetValue("")
    if (-not $RegisteredManifest -or
        -not [string]::Equals([IO.Path]::GetFullPath($RegisteredManifest), [IO.Path]::GetFullPath($HostManifestPath), [StringComparison]::OrdinalIgnoreCase) -or
        @(Get-ChildItem -LiteralPath $NativeHostKey -ErrorAction Stop).Count -ne 0) {
        Write-Host "[FAIL] Native host key '$NativeHostKey' already points elsewhere. It was not changed." -ForegroundColor Red
        exit 1
    }
} else {
    $HostKeyCreated = $true
}

# Register the current-user logon task. Existing tasks are accepted only when
# they already point to this exact fixed launcher and carry our description.
$PowerShellExe=$Contract.PowerShellExe
$TaskArguments=$Contract.TaskArguments
$ExistingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
$TaskAction = New-ScheduledTaskAction -Execute $PowerShellExe -Argument $TaskArguments -WorkingDirectory $ProjectRoot
$TaskTrigger = New-ScheduledTaskTrigger -AtLogOn -User ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -RandomDelay ([TimeSpan]::FromSeconds(20))
$TaskSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval ([TimeSpan]::FromMinutes(1))
$TaskSettings.ExecutionTimeLimit = 'PT0S'
$TaskSettings.Priority = 4 # Normal priority: Core also serves interactive extension requests.
$TaskPrincipal = New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited

if ($ExistingTask) {
    if (-not (Test-TweetIntelligenceStartupTask $ExistingTask $Contract -AllowLegacy)) {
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
    New-Item -Path $NativeHostKey -Force | Out-Null
    Set-Item -LiteralPath $NativeHostKey -Value $HostManifestPath
}

$RegisteredManifest = (Get-Item -LiteralPath $NativeHostKey).GetValue("")
if (-not $RegisteredManifest -or -not [string]::Equals([IO.Path]::GetFullPath($RegisteredManifest), [IO.Path]::GetFullPath($HostManifestPath), [StringComparison]::OrdinalIgnoreCase)) {
    if ($HostKeyCreated) { Remove-Item -LiteralPath $NativeHostKey -Force }
    Write-Host "[FAIL] Native host registry value did not verify. The new key was removed; no unrelated key was changed." -ForegroundColor Red
    exit 1
}

Write-Host "[PASS] Registered native host manifest at $NativeHostKey." -ForegroundColor Green
Write-Host "[PENDING] Verify the native host roundtrip from Tweet Intelligence Diagnostics in your signed-in browser by clicking Start backend." -ForegroundColor Yellow
