<#
.SYNOPSIS
    Removes this installation's runtime registrations and build assets.
.DESCRIPTION
    Preserves all user data, backups, settings and unacknowledged staging.
    Refuses foreign task/host ownership and stops before asset removal on failure.
#>
[CmdletBinding()]
param([switch]$KeepData=$true)
$ErrorActionPreference='Stop'
$ProjectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
. (Join-Path $PSScriptRoot 'install-contract.ps1')
$Contract=Get-TweetIntelligenceInstallContract $ProjectRoot
$DistDir=Join-Path $ProjectRoot 'dist'

# Validate every destructive target before changing the installation.
$StartupTask=Get-ScheduledTask -TaskName $Contract.TaskName -ErrorAction SilentlyContinue
if($StartupTask -and -not (Test-TweetIntelligenceStartupTask $StartupTask $Contract -AllowLegacy)){
    Write-Error 'Startup task has different ownership or additional actions. No cleanup was performed.'
    exit 1
}
$HasHostKey=Test-Path -LiteralPath $Contract.NativeHostKey
if($HasHostKey){
    $RegisteredManifest=(Get-Item -LiteralPath $Contract.NativeHostKey).GetValue('')
    if(-not $RegisteredManifest -or
        -not [string]::Equals([IO.Path]::GetFullPath($RegisteredManifest),$Contract.HostManifestPath,[StringComparison]::OrdinalIgnoreCase) -or
        @(Get-ChildItem -LiteralPath $Contract.NativeHostKey -ErrorAction Stop).Count -ne 0){
        Write-Error 'Native host registration has different ownership or child keys. No cleanup was performed.'
        exit 1
    }
}
if(Test-Path -LiteralPath $DistDir){
    $DistItem=Get-Item -LiteralPath $DistDir
    if(([IO.Path]::GetFullPath($DistDir) -ne (Join-Path $ProjectRoot 'dist')) -or
        ($DistItem.Attributes -band [IO.FileAttributes]::ReparsePoint)){
        Write-Error 'Build directory is not the owned installation directory. No cleanup was performed.'
        exit 1
    }
}

& (Join-Path $PSScriptRoot 'stop.ps1') -Port 3010
if($LASTEXITCODE -ne 0){
    Write-Error 'Runtime stop was not verified. Registrations, assets and all user data were retained.'
    exit 1
}

# Remove only our assistant entry; verify the persisted result and other keys.
$ClaudeConfig=Join-Path $env:APPDATA 'Claude\claude_desktop_config.json'
$VenvPython=Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if(Test-Path -LiteralPath $ClaudeConfig){
    if(-not (Test-Path -LiteralPath $VenvPython)){throw 'Python is unavailable to safely update assistant configuration; assets were retained.'}
    $RemoveConfig=@'
import json,sys
from pathlib import Path
from tweet_intelligence.mcp_server import remove_claude_desktop_config
p=Path(sys.argv[1])
before=json.loads(p.read_text(encoding='utf-8'))
if not isinstance(before,dict) or not isinstance(before.get('mcpServers',{}),dict):
    raise ValueError('Invalid assistant configuration; no change was made.')
expected=json.loads(json.dumps(before))
expected.get('mcpServers',{}).pop('tweet-intelligence',None)
remove_claude_desktop_config(p)
if json.loads(p.read_text(encoding='utf-8')) != expected:
    raise RuntimeError('Assistant configuration removal did not verify.')
'@
    $PreviousPythonPath=$env:PYTHONPATH
    try{
        $env:PYTHONPATH=(Join-Path $ProjectRoot 'backend')
        & $VenvPython -c $RemoveConfig $ClaudeConfig
        if($LASTEXITCODE -ne 0){throw 'Assistant configuration removal failed; assets and data were retained.'}
    }finally{$env:PYTHONPATH=$PreviousPythonPath}
}

if($StartupTask){Unregister-ScheduledTask -TaskName $Contract.TaskName -Confirm:$false}
if($HasHostKey){Remove-Item -LiteralPath $Contract.NativeHostKey -Force}
if(Test-Path -LiteralPath $DistDir){Remove-Item -LiteralPath $DistDir -Recurse -Force}
Write-Host '[PASS] Owned runtime registrations and build assets removed. All data, backups, settings and staging preserved.' -ForegroundColor Green
exit 0
