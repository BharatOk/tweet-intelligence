<#
.SYNOPSIS
    Installs and configures Tweet Intelligence on Windows 11.
.DESCRIPTION
    Runs preflight checks, validates virtual environment, initializes DuckDB with 8 tables,
    and safely merges the Tweet Intelligence MCP server configuration into Claude Desktop,
    preserving existing servers such as YourMemory.
#>

[CmdletBinding()]
param (
    [string]$DataDir = "data",
    [string]$ClaudeConfigPath = "$env:APPDATA\Claude\claude_desktop_config.json"
)

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Tweet Intelligence - Installer" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# 1. Resolve Python executable in virtual environment
$VenvPython = Join-Path $PSScriptRoot "..\.venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "[FAIL] Virtual environment Python not found at: $VenvPython" -ForegroundColor Red
    Write-Host "Please create a virtual environment (.venv) and install dependencies first." -ForegroundColor Yellow
    exit 1
}
$VenvPython = (Resolve-Path $VenvPython).Path
$BackendDir = (Resolve-Path (Join-Path $PSScriptRoot "..\backend")).Path
$env:PYTHONPATH = "$BackendDir;$env:PYTHONPATH"
Write-Host "[PASS] Virtual environment Python: $VenvPython" -ForegroundColor Green

# 2. Run system doctor preflight
Write-Host "`nRunning system doctor checks..." -ForegroundColor Cyan
& $VenvPython -m tweet_intelligence doctor
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] Preflight doctor check failed. Please resolve the errors above." -ForegroundColor Red
    exit 1
}

# 3. Build the extension package and fixed native host
$PowerShellExe = Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe"
$PackageScript = Join-Path $PSScriptRoot "package.ps1"
Write-Host "`nBuilding the Brave extension and native messaging host..." -ForegroundColor Cyan
& $PowerShellExe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $PackageScript
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] Extension/native host packaging failed. No startup registration was attempted." -ForegroundColor Red
    exit 1
}

# 4. Initialize DuckDB Database
Write-Host "`nInitializing database in '$DataDir'..." -ForegroundColor Cyan
& $VenvPython -m tweet_intelligence init-db --data-dir $DataDir
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] Database initialization failed." -ForegroundColor Red
    exit 1
}

# 5. Merge Claude Desktop MCP Config (Non-Destructive)
Write-Host "`nConfiguring Claude Desktop MCP..." -ForegroundColor Cyan
$MergeScript = @"
from backend.tweet_intelligence.mcp_server import merge_claude_desktop_config
import sys
path = r'$ClaudeConfigPath'
try:
    merged = merge_claude_desktop_config(path)
    print(f'[PASS] Claude Desktop configuration updated successfully at {path}')
except Exception as e:
    print(f'[FAIL] Failed to update Claude Desktop configuration: {e}', file=sys.stderr)
    sys.exit(1)
"@

& $VenvPython -c $MergeScript
if ($LASTEXITCODE -ne 0) {
    Write-Host "[WARN] Claude Desktop configuration merge encountered an issue." -ForegroundColor Yellow
}

# 6. Register the per-user sign-in task and fixed Brave native host.
$StartupScript = Join-Path $PSScriptRoot "install-startup.ps1"
Write-Host "`nRegistering Windows sign-in startup and the fixed native host..." -ForegroundColor Cyan
& $PowerShellExe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $StartupScript
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] Startup registration did not complete. Review the messages above; unrelated task and registry entries were not overwritten." -ForegroundColor Red
    exit 1
}

Write-Host "`n==========================================" -ForegroundColor Cyan
Write-Host "Installation Complete! [PASS]" -ForegroundColor Green
Write-Host "Next steps:" -ForegroundColor White
Write-Host "1. Load the unpacked extension in Brave Profile 5 from: dist/" -ForegroundColor White
Write-Host "2. Open Tweet Intelligence Diagnostics and click Start backend to verify the native host roundtrip." -ForegroundColor White
Write-Host "The core is scheduled to start at the current user's next sign-in. The native messaging bridge remains PENDING until the button roundtrip succeeds." -ForegroundColor Yellow
Write-Host "==========================================" -ForegroundColor Cyan
exit 0
