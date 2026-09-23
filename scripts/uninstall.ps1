<#
.SYNOPSIS
    Cleans up Tweet Intelligence while preserving user data and backups.
.DESCRIPTION
    Stops running processes, removes temporary staging batches, and cleans build artifacts.
    Guarantees user database, backups, and configuration are strictly preserved.
#>

[CmdletBinding()]
param (
    [switch]$KeepData = $true
)

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Tweet Intelligence - Clean Uninstall" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# 1. Remove only the startup task and native host registration owned by this installation.
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$TaskName = "Tweet Intelligence Core"
$TaskDescription = "Tweet Intelligence managed logon start task."
$StartScript = Join-Path $ProjectRoot "scripts\start.ps1"
$PowerShellExe = Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe"
$TaskArguments = "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$StartScript`" -Background -Port 3010"
$StartupTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($StartupTask) {
    $StartupAction = $StartupTask.Actions | Select-Object -First 1
    if ($StartupTask.Description -eq $TaskDescription -and
        $StartupAction.Execute -eq $PowerShellExe -and
        $StartupAction.Arguments -eq $TaskArguments -and
        $StartupAction.WorkingDirectory -eq $ProjectRoot) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Host "[PASS] Removed the Tweet Intelligence logon task." -ForegroundColor Green
    } else {
        Write-Host "[WARN] Scheduled task '$TaskName' does not match this installer's exact action; it was left unchanged." -ForegroundColor Yellow
    }
}

$NativeHostName = "com.sharkoutbound.tweet_intelligence"
$NativeHostKey = "HKCU:\Software\BraveSoftware\Brave-Browser\NativeMessagingHosts\$NativeHostName"
$NativeHostManifest = Join-Path $ProjectRoot "dist\$NativeHostName.json"
if (Test-Path -LiteralPath $NativeHostKey) {
    $RegisteredManifest = (Get-Item -LiteralPath $NativeHostKey).GetValue("")
    if ($RegisteredManifest -and
        [string]::Equals([IO.Path]::GetFullPath($RegisteredManifest), [IO.Path]::GetFullPath($NativeHostManifest), [StringComparison]::OrdinalIgnoreCase) -and
        @(Get-ChildItem -LiteralPath $NativeHostKey -ErrorAction SilentlyContinue).Count -eq 0) {
        Remove-Item -LiteralPath $NativeHostKey -Force
        Write-Host "[PASS] Removed the Tweet Intelligence native host registration." -ForegroundColor Green
    } else {
        Write-Host "[WARN] Native host registration does not match this installer's exact manifest or contains child keys; it was left unchanged." -ForegroundColor Yellow
    }
}

# 2. Stop active server
$StopScript = Join-Path $PSScriptRoot "stop.ps1"
if (Test-Path $StopScript) {
    & powershell -File $StopScript
}

# 3. Clean temporary staging and build files
$StagingDir = Join-Path $PSScriptRoot "..\data\staging"
if (Test-Path $StagingDir) {
    Write-Host "Cleaning temporary staging files in '$StagingDir'..." -ForegroundColor White
    Get-ChildItem -Path $StagingDir -Filter "*.json" -ErrorAction SilentlyContinue | Remove-Item -Force
}

$DistDir = Join-Path $PSScriptRoot "..\dist"
if (Test-Path $DistDir) {
    Write-Host "Removing extension build artifacts in '$DistDir'..." -ForegroundColor White
    Remove-Item -Recurse -Force $DistDir -ErrorAction SilentlyContinue
}

# 4. Clean Claude Desktop MCP configuration
$ClaudeConfig = "$env:APPDATA\Claude\claude_desktop_config.json"
$VenvPython = Join-Path $PSScriptRoot "..\.venv\Scripts\python.exe"
if ((Test-Path $ClaudeConfig) -and (Test-Path $VenvPython)) {
    Write-Host "Unmerging Tweet Intelligence from Claude Desktop config..." -ForegroundColor White
    $UnmergeScript = @"
import sys
from backend.tweet_intelligence.mcp_server import remove_claude_desktop_config
try:
    remove_claude_desktop_config(r'$ClaudeConfig')
    print('[PASS] Removed Tweet Intelligence from Claude Desktop config.')
except Exception as e:
    print(f'[WARN] Failed to unmerge Claude Desktop config: {e}', file=sys.stderr)
"@
    $BackendDir = (Resolve-Path (Join-Path $PSScriptRoot "..\backend")).Path
    $env:PYTHONPATH = "$BackendDir;$env:PYTHONPATH"
    & (Resolve-Path $VenvPython).Path -c $UnmergeScript
}

# 5. User Data Safety Confirmation
$DataDir = Join-Path $PSScriptRoot "..\data"
Write-Host "`n[DATA SAFETY CONFIRMATION]" -ForegroundColor Green
Write-Host "User database, backups, and settings are preserved at:" -ForegroundColor Green
Write-Host "  - Database: $(Join-Path $DataDir 'tweet_intelligence.duckdb')" -ForegroundColor White
Write-Host "  - Backups:  $(Join-Path $DataDir 'backups')" -ForegroundColor White
Write-Host "  - Settings: $(Join-Path $DataDir 'settings.json')" -ForegroundColor White

Write-Host "`n[PASS] Uninstall cleanup complete without data loss." -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
exit 0
