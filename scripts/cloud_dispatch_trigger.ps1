<#
.SYNOPSIS
    Belt-and-suspenders GitHub Actions dispatcher for x-cloud-collector.yml.
.DESCRIPTION
    Reads GitHub credentials via `git credential fill` (never printed), then
    POSTs a workflow_dispatch for x-cloud-collector.yml on ref "master".
    GitHub's built-in schedule can be delayed; this 4-hourly local trigger
    keeps the cloud feed fresh regardless. Prints only the HTTP status code.
#>
[CmdletBinding()]
param (
    [string]$OwnerRepo = 'BharatOk/tweet-intelligence',
    [string]$Workflow = 'x-cloud-collector.yml',
    [string]$Ref = 'master'
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$credInput = "protocol=https`nhost=github.com`n`n"
$credLines = $credInput | git credential fill 2>$null
if ($LASTEXITCODE -ne 0 -or -not $credLines) {
    Write-Host '[FAIL] git credential fill failed; no dispatch attempted.' -ForegroundColor Red
    exit 1
}
$cred = @{}
foreach ($line in $credLines) {
    if ($line -match '^([^=]+)=(.*)$') { $cred[$Matches[1]] = $Matches[2] }
}
$password = $cred['password']
if (-not $password) {
    Write-Host '[FAIL] No credential returned by git credential fill.' -ForegroundColor Red
    exit 1
}

$pair = "{0}:{1}" -f ($cred['username']), $password
$basic = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes($pair))
$uri = "https://api.github.com/repos/$OwnerRepo/actions/workflows/$Workflow/dispatches"
try {
    $resp = Invoke-WebRequest -Uri $uri -Method Post -TimeoutSec 30 -Headers @{
        Authorization = "Basic $basic"
        Accept        = 'application/vnd.github+json'
        'X-GitHub-Api-Version' = '2022-11-28'
    } -Body (@{ ref = $Ref } | ConvertTo-Json -Compress) -ContentType 'application/json' -UseBasicParsing
    Write-Host "[OK] workflow_dispatch $Workflow@$Ref -> HTTP $($resp.StatusCode)"
    exit 0
} catch {
    $code = $null
    if ($_.Exception.Response) {
        try { $code = $_.Exception.Response.StatusCode.value__ } catch { }
    }
    if ($code) {
        Write-Host "[FAIL] workflow_dispatch $Workflow@$Ref -> HTTP $code"
    } else {
        Write-Host "[FAIL] workflow_dispatch $Workflow@$Ref -> $($_.Exception.Message)"
    }
    exit 1
}
