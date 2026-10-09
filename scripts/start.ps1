<#
.SYNOPSIS
    Starts the Tweet Intelligence core loopback server.
.DESCRIPTION
    Launches the FastAPI loopback server on port 3010 with SSE mounted.
    Supports a hidden background process with persistent logs or foreground execution.
#>

[CmdletBinding()]
param (
    [switch]$Background,
    [switch]$Managed,
    [int]$Port = 3010
)

$ErrorActionPreference = "Stop"

$VenvDir = Join-Path $PSScriptRoot "..\.venv\Scripts"
$PythonExePath = Join-Path $VenvDir "python.exe"
if (-not (Test-Path -LiteralPath $PythonExePath)) {
    Write-Host "[FAIL] Virtual environment Python not found at: $PythonExePath" -ForegroundColor Red
    exit 1
}
$PythonExe = (Resolve-Path -LiteralPath $PythonExePath).Path
$BackendDirPath = Join-Path $PSScriptRoot "..\backend"
if (-not (Test-Path -LiteralPath $BackendDirPath)) {
    Write-Host "[FAIL] Backend package directory not found at: $BackendDirPath" -ForegroundColor Red
    exit 1
}
$BackendDir = (Resolve-Path -LiteralPath $BackendDirPath).Path
$env:PYTHONPATH = "$BackendDir;$env:PYTHONPATH"

function Test-CoreHealth {
    try {
        $Health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -Method Get -TimeoutSec 1
        return ($Health.ok -eq $true -and $Health.data.ready -eq $true -and $Health.data.product -eq 'Tweet Intelligence')
    } catch {
        return $false
    }
}

# Check if port is already listening
$ExistingConn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -gt 0 }
if ($ExistingConn) {
    if (Test-CoreHealth) {
        Write-Host "[PASS] Tweet Intelligence core is already healthy on http://127.0.0.1:$Port" -ForegroundColor Green
        exit 0
    }
    Write-Host "[FAIL] Port $Port is in use, but the Tweet Intelligence /health check failed. Another process may own the port; no process was started." -ForegroundColor Red
    exit 1
}

if ($Background) {
    # A short native/tool launcher must never own the long-lived server process.
    $Task = Get-ScheduledTask -TaskName 'Tweet Intelligence Core' -ErrorAction SilentlyContinue
    $ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
    $ExpectedArguments = "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$(Join-Path $ProjectRoot 'scripts\start.ps1')`" -Managed -Port 3010"
    $ExpectedExecutable = Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
    if ($Port -ne 3010 -or -not $Task -or $Task.Description -ne 'Tweet Intelligence managed logon start task.' -or
        $Task.Actions.Count -ne 1 -or $Task.Actions[0].Execute -ne $ExpectedExecutable -or
        $Task.Actions[0].Arguments -ne $ExpectedArguments -or $Task.Actions[0].WorkingDirectory -ne $ProjectRoot) {
        Write-Host '[FAIL] Managed startup task is missing or mismatched. Run scripts/install-startup.ps1.'
        exit 1
    }
    if ($Task.State -ne 'Running') { Start-ScheduledTask -TaskName $Task.TaskName }
    Write-Host '[STARTING] Windows owns Core startup. Readiness is reported by /health; no second server was launched.'
    exit 0
} elseif ($Managed) {
    $ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
    $LogDir = Join-Path $env:LOCALAPPDATA 'TweetIntelligence'
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
    while ($true) {
        foreach ($Name in @('core.stdout.log', 'core.stderr.log')) {
            $Log = Join-Path $LogDir $Name
            if (Test-Path -LiteralPath $Log) { Copy-Item -LiteralPath $Log -Destination "$Log.previous" -Force }
        }
        # Native file handles avoid PowerShell's redirected-output pipes blocking Python's log flush.
        $StdoutLog = Join-Path $LogDir 'core.stdout.log'
        $StderrLog = Join-Path $LogDir 'core.stderr.log'
        $CommandLine = "/d /s /c `"`"$PythonExe`" -m tweet_intelligence run-server --port $Port 1>`"$StdoutLog`" 2>`"$StderrLog`"`""
        $Process = Start-Process -FilePath $env:ComSpec -ArgumentList $CommandLine -WorkingDirectory $ProjectRoot -WindowStyle Hidden -PassThru
        $null = $Process.Handle # Retain the Windows process handle before the child exits.
        $LifecycleLog = Join-Path $LogDir 'core.lifecycle.jsonl'
        @{ at = [DateTime]::UtcNow.ToString('o'); event = 'launched'; process_id = $Process.Id } | ConvertTo-Json -Compress | Add-Content -LiteralPath $LifecycleLog -Encoding UTF8
        $Process.WaitForExit()
        $ExitCode = $Process.ExitCode
        if ($null -eq $ExitCode) { $ExitCode = 1 } # Unknown termination must not report success.
        @{ at = [DateTime]::UtcNow.ToString('o'); event = 'exited'; process_id = $Process.Id; exit_code = $ExitCode } | ConvertTo-Json -Compress | Add-Content -LiteralPath $LifecycleLog -Encoding UTF8
        @{ at = [DateTime]::UtcNow.ToString('o'); event = 'retry_wait'; delay_seconds = 15 } | ConvertTo-Json -Compress | Add-Content -LiteralPath $LifecycleLog -Encoding UTF8
        $Process.Dispose()
        Start-Sleep -Seconds 15
        if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
            throw 'Port is occupied after child exit; no duplicate Core was started.'
        }
    }
} else {
    Write-Host "Starting Tweet Intelligence core in foreground on port $Port (Ctrl+C to stop)..." -ForegroundColor Cyan
    & $PythonExe -m tweet_intelligence run-server --port $Port
    exit $LASTEXITCODE
}
