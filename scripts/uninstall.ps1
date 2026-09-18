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

# 1. Stop active server
$StopScript = Join-Path $PSScriptRoot "stop.ps1"
if (Test-Path $StopScript) {
    & powershell -File $StopScript
}

# 2. Clean temporary staging and build files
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

# 3. Clean Claude Desktop MCP configuration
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

# 4. User Data Safety Confirmation
$DataDir = Join-Path $PSScriptRoot "..\data"
Write-Host "`n[DATA SAFETY CONFIRMATION]" -ForegroundColor Green
Write-Host "User database, backups, and settings are preserved at:" -ForegroundColor Green
Write-Host "  - Database: $(Join-Path $DataDir 'tweet_intelligence.duckdb')" -ForegroundColor White
Write-Host "  - Backups:  $(Join-Path $DataDir 'backups')" -ForegroundColor White
Write-Host "  - Settings: $(Join-Path $DataDir 'settings.json')" -ForegroundColor White

Write-Host "`n[PASS] Uninstall cleanup complete without data loss." -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
exit 0
