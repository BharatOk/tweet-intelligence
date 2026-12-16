<#
.SYNOPSIS
    Installs and configures Tweet Intelligence on Windows 11.
.DESCRIPTION
    Runs preflight checks, validates virtual environment, initializes the archive database,
    and safely merges the Tweet Intelligence MCP server configuration into Claude Desktop,
    preserving existing servers such as YourMemory.
#>

[CmdletBinding()]
param (
    [string]$DataDir = "data",
    [string]$ClaudeConfigPath = "$env:APPDATA\Claude\claude_desktop_config.json"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
. (Join-Path $PSScriptRoot 'install-contract.ps1')
$Contract=Get-TweetIntelligenceInstallContract $ProjectRoot
if(-not $PSBoundParameters.ContainsKey('DataDir')){$DataDir=$Contract.DataDir}
if([string]::IsNullOrWhiteSpace($DataDir)){throw 'DataDir must name a data directory.'}

if ([System.IO.Path]::IsPathRooted($DataDir)) {
    $ResolvedDataDir = [System.IO.Path]::GetFullPath($DataDir)
} else {
    $ResolvedDataDir = [System.IO.Path]::GetFullPath((Join-Path $ProjectRoot $DataDir))
}

# A healthy existing Core keeps ownership of its archive during an upgrade.
# Refuse before rebuilding assets when collection is active or identity is unknown.
$ReuseRunningCore = $false
$PortProbe = New-Object System.Net.Sockets.TcpClient
try {
    try { $PortProbe.Connect('127.0.0.1', 3010) } catch [System.Net.Sockets.SocketException] { }
    if ($PortProbe.Connected) {
        $Health = Invoke-RestMethod 'http://127.0.0.1:3010/health' -TimeoutSec 5
        if (-not $Health.ok -or $Health.data.product -ne 'Tweet Intelligence' -or -not $Health.data.ready) {
            throw 'Port3010 is not a ready Tweet Intelligence Core. Installer made no changes.'
        }
        $ExistingCore = (Invoke-RestMethod 'http://127.0.0.1:3010/v1/diagnostics' -TimeoutSec 5).data
        if ([System.IO.Path]::GetFullPath($ExistingCore.disk_space.target_dir) -ne $ResolvedDataDir) {
            throw 'Running Core uses a different data directory. Installer made no changes.'
        }
        if (@($ExistingCore.active_runs).Count -gt 0) {
            throw 'Pause/finish the active collection before upgrading. Installer made no changes.'
        }
        $ExpectedTables = @('articles', 'authors', 'runs', 'threads', 'transcripts', 'tweets', 'videos', 'youtube_channels')
        $CoreTables = $ExistingCore.tables
        $ActualTables = if ($null -ne $CoreTables) { @($CoreTables.PSObject.Properties.Name) } else { @() }
        $MissingTables = @($ExpectedTables | Where-Object { $ActualTables -notcontains $_ })
        if ($MissingTables.Count -gt 0 -or
            @($CoreTables.PSObject.Properties | Where-Object { $_.Value -like 'error:*' }).Count -gt 0) {
            throw 'Running Core schema verification failed. Installer made no changes.'
        }
        $ReuseRunningCore = $true
    }
} finally { $PortProbe.Dispose() }

$ExistingStartup=Get-ScheduledTask -TaskName $Contract.TaskName -ErrorAction SilentlyContinue
if($ExistingStartup -and -not (Test-TweetIntelligenceStartupTask $ExistingStartup $Contract -AllowLegacy)){
    throw 'Startup task ownership is ambiguous. Installer made no changes.'
}
if($ExistingStartup -and $ExistingStartup.State -eq 'Running' -and -not $ReuseRunningCore){
    throw 'Managed startup is active without a verified ready owner. Wait for startup or explicitly stop it before upgrading. Installer made no changes.'
}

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

# 4. Initialize Database
if ($ReuseRunningCore) {
    Write-Host '[PASS] Existing archive verified through Core HTTP; database and settings retained.' -ForegroundColor Green
} else {
    Write-Host "`nInitializing database in '$ResolvedDataDir'..." -ForegroundColor Cyan
    & $VenvPython -m tweet_intelligence init-db --data-dir $ResolvedDataDir
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[FAIL] Database initialization failed." -ForegroundColor Red
        exit 1
    }
}

# 5. Merge Claude Desktop MCP Config (Non-Destructive)
Write-Host "`nConfiguring Claude Desktop MCP..." -ForegroundColor Cyan
$MergeScript = @"
from backend.tweet_intelligence.mcp_server import merge_claude_desktop_config
import sys
path = sys.argv[1]
try:
    merged = merge_claude_desktop_config(path)
    print(f'[PASS] Claude Desktop configuration updated successfully at {path}')
except Exception as e:
    print(f'[FAIL] Failed to update Claude Desktop configuration: {e}', file=sys.stderr)
    sys.exit(1)
"@

& $VenvPython -c $MergeScript $ClaudeConfigPath
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] Claude Desktop configuration merge failed; existing configuration was retained." -ForegroundColor Red
    exit 1
}

# 6. Register the per-user sign-in task and fixed Brave native host.
$StartupScript = Join-Path $PSScriptRoot "install-startup.ps1"
Write-Host "`nRegistering Windows sign-in startup and the fixed native host..." -ForegroundColor Cyan
& $PowerShellExe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $StartupScript
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] Startup registration did not complete. Review the messages above; unrelated task and registry entries were not overwritten." -ForegroundColor Red
    exit 1
}

# Select the initialized archive only after packaging, config and registration succeed.
$SelectArchive='from tweet_intelligence.paths import configure_data_directory; import sys; configure_data_directory(sys.argv[1])'
& $VenvPython -c $SelectArchive $ResolvedDataDir
if($LASTEXITCODE -ne 0){
    throw 'Archive selection could not be persisted. Existing selection and all source data were retained.'
}

Write-Host "`n==========================================" -ForegroundColor Cyan
Write-Host "Installation Complete! [PASS]" -ForegroundColor Green
Write-Host "Next steps:" -ForegroundColor White
Write-Host "1. Load/reload the unpacked extension in your signed-in browser from: $ProjectRoot\dist" -ForegroundColor White
Write-Host "2. Open Tweet Intelligence Diagnostics and click Start backend to verify the native host roundtrip." -ForegroundColor White
Write-Host "The core is scheduled to start at the current user's next sign-in. The native messaging bridge remains PENDING until the button roundtrip succeeds." -ForegroundColor Yellow
Write-Host "==========================================" -ForegroundColor Cyan
exit 0
