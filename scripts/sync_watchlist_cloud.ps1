<#
.SYNOPSIS
    Syncs config/x_watchlist.json to origin/master via the GitHub Contents API.

.DESCRIPTION
    Tier-2 (device_follow) discovers watchlist handles locally and ti-core's
    authoritative POST /v1/x/watchlist persists them to the DB + local
    config/x_watchlist.json. Tier-1 cloud polling (GitHub Actions) reads ONLY
    the committed config on the code branch, so this helper publishes the
    local clean sorted set to origin/master - but ONLY when it actually
    differs from what is already there.

    Auth: reuses the existing `git credential fill` helper (protocol=https,
    host=github.com). No new tokens or secrets are introduced; the credential
    is never printed. Network calls use curl.exe (same pattern as ti-core).

    -DryRun prints the exact added/removed handle diff and exits without any
    write or credential use.
#>
param(
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path,
    [string]$Branch = "master",
    [string]$ConfigRelPath = "config/x_watchlist.json",
    # Defaults to ConfigRelPath; override only to test diff logic against a
    # different local file without touching the real config.
    [string]$RemoteConfigRelPath = "",
    [switch]$DryRun,
    [switch]$NoFetch
)
if (-not $RemoteConfigRelPath) { $RemoteConfigRelPath = $ConfigRelPath }

$ErrorActionPreference = "Stop"

function Read-HandleSet([string]$jsonText) {
    $doc = $jsonText | ConvertFrom-Json
    $set = New-Object 'System.Collections.Generic.HashSet[string]'
    foreach ($h in @($doc.handles)) {
        $n = ([string]$h).Trim().TrimStart("@").ToLowerInvariant()
        if ($n) { [void]$set.Add($n) }
    }
    return $set
}

$localPath = Join-Path $RepoRoot $ConfigRelPath
if (-not (Test-Path -LiteralPath $localPath)) { throw "Local config not found: $localPath" }
$localText = Get-Content -LiteralPath $localPath -Raw -Encoding UTF8
$localSet = Read-HandleSet $localText

Push-Location $RepoRoot
try {
    if (-not $NoFetch) {
        git fetch origin $Branch --quiet 2>$null
        if ($LASTEXITCODE -ne 0) { Write-Host "[warn] git fetch failed; using existing origin/$Branch ref." -ForegroundColor Yellow }
    }
    $remoteText = git show "origin/${Branch}:${RemoteConfigRelPath}" 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $remoteText) { throw "Could not read origin/${Branch}:${RemoteConfigRelPath}; aborting (no writes)." }
    $remoteSet = Read-HandleSet ($remoteText -join "`n")
} finally {
    Pop-Location
}

$added = @($localSet | Where-Object { -not $remoteSet.Contains($_) } | Sort-Object)
$removed = @($remoteSet | Where-Object { -not $localSet.Contains($_) } | Sort-Object)

Write-Host "Local handles: $($localSet.Count) | origin/${Branch} handles: $($remoteSet.Count)"
Write-Host "Added vs origin (${Branch}): $($added.Count) -> $($added -join ', ')"
Write-Host "Removed vs origin (${Branch}): $($removed.Count) -> $($removed -join ', ')"

if ($added.Count -eq 0 -and $removed.Count -eq 0) {
    Write-Host "[PASS] config/x_watchlist.json already matches origin/${Branch}; nothing to push."
    exit 0
}

if ($DryRun) {
    Write-Host "[DRY-RUN] Would publish updated config/x_watchlist.json to origin/${Branch} via Contents API. No changes made."
    exit 0
}

# --- Real publish (only reached on an actual diff, never under -DryRun) ---
$remoteUrl = (git -C $RepoRoot remote get-url origin).Trim()
$slug = $null
if ($remoteUrl -match 'github\.com[:/](.+?)(?:\.git)?$') { $slug = $Matches[1] }
if (-not $slug) { throw "Cannot parse owner/repo from origin URL: $remoteUrl" }

$credInput = "protocol=https`nhost=github.com`n`n"
$credLines = $credInput | git credential fill
$token = $null
foreach ($line in $credLines) { if ($line -like "password=*") { $token = $line.Substring(9) } }
if (-not $token) { throw "git credential fill returned no password for github.com; aborting." }

$apiBase = "https://api.github.com/repos/$slug/contents/$ConfigRelPath"
$getOut = & curl.exe -fsSL -H "Authorization: Bearer $token" -H "Accept: application/vnd.github+json" "${apiBase}?ref=$Branch" 2>$null
if ($LASTEXITCODE -ne 0) { throw "Contents API GET failed for $slug/$ConfigRelPath@$Branch" }
$sha = ($getOut | ConvertFrom-Json).sha
if (-not $sha) { throw "Contents API GET returned no sha; aborting." }

$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($localText))
$bodyObj = @{
    message = "sync x watchlist from device_follow authoritative set ($($localSet.Count) handles)"
    content = $b64
    sha     = $sha
    branch  = $Branch
}
$bodyJson = $bodyObj | ConvertTo-Json -Compress
$tmpBody = Join-Path $env:TEMP ("ti-watchlist-" + [guid]::NewGuid().ToString("N") + ".json")
try {
    Set-Content -LiteralPath $tmpBody -Value $bodyJson -Encoding UTF8 -NoNewline
    $putOut = & curl.exe -fsSL -X PUT -H "Authorization: Bearer $token" -H "Accept: application/vnd.github+json" -H "Content-Type: application/json" --data "@$tmpBody" $apiBase 2>$null
    if ($LASTEXITCODE -ne 0) { throw "Contents API PUT failed for $slug/$ConfigRelPath@$Branch" }
    $commit = ($putOut | ConvertFrom-Json).commit
    Write-Host "[PASS] Published config/x_watchlist.json to origin/$Branch (commit $($commit.sha))."
} finally {
    Remove-Item -LiteralPath $tmpBody -ErrorAction SilentlyContinue
}
