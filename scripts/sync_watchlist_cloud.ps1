<#
.SYNOPSIS
    Syncs local x_watchlist.json to origin/cloud-x-feed:watchlist.json via the GitHub Contents API.

.DESCRIPTION
    Tier-2 (device_follow) discovers watchlist handles locally and ti-core's
    authoritative POST /v1/x/watchlist persists them to the DB + local
    data/x_watchlist.json. Tier-1 cloud polling (GitHub Actions) reads
    origin/cloud-x-feed:watchlist.json directly (falling back to
    config/x_watchlist.json on master only if absent), so this helper publishes
    the local clean sorted set to origin/cloud-x-feed:watchlist.json - but ONLY
    when it actually differs from what is already there.

    Auth: reuses the existing `git credential fill` helper (protocol=https,
    host=github.com). No new tokens or secrets are introduced; the credential
    is never printed. Network calls use curl.exe (same pattern as ti-core).

    -DryRun prints the exact added/removed handle diff and exits without any
    write or credential use.
#>
param(
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path,
    [string]$Branch = "cloud-x-feed",
    # Authoritative local watchlist written by ti-core (falls back to config/x_watchlist.json if absent).
    [string]$ConfigRelPath = "",
    # Target path on origin/$Branch read by Tier-1 cloud polling.
    [string]$RemoteConfigRelPath = "watchlist.json",
    [switch]$DryRun,
    [switch]$NoFetch,
    [switch]$Force
)
if (-not $ConfigRelPath) {
    if (Test-Path -LiteralPath (Join-Path $RepoRoot "data/x_watchlist.json")) {
        $ConfigRelPath = "data/x_watchlist.json"
    } elseif (Test-Path -LiteralPath (Join-Path $RepoRoot "config/x_watchlist.json")) {
        $ConfigRelPath = "config/x_watchlist.json"
    } else {
        $ConfigRelPath = $RemoteConfigRelPath
    }
}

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

$remoteExists = $false
Push-Location $RepoRoot
$prevEap = $ErrorActionPreference
try {
    # PowerShell 5.1 treats native command stderr as a terminating NativeCommandError
    # when $ErrorActionPreference = "Stop", even with 2>$null. Temporarily relax to
    # "Continue" around git probes and rely on $LASTEXITCODE explicitly.
    $ErrorActionPreference = "Continue"
    if (-not $NoFetch) {
        git fetch origin "+refs/heads/${Branch}:refs/remotes/origin/${Branch}" --quiet 2>$null
        if ($LASTEXITCODE -ne 0) { Write-Host "[warn] git fetch failed; using existing origin/$Branch ref." -ForegroundColor Yellow }
    }
    git rev-parse --verify "origin/${Branch}" 1>$null 2>$null
    if ($LASTEXITCODE -ne 0) { throw "Remote branch origin/${Branch} not found; aborting (no writes)." }
    $lsTreeOut = git ls-tree --name-only "origin/${Branch}" -- "${RemoteConfigRelPath}" 2>$null
    $pathInTree = ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace(($lsTreeOut -join "")))
    $remoteText = $null
    if ($pathInTree) {
        $remoteText = git show "origin/${Branch}:${RemoteConfigRelPath}" 2>$null
    }
    if ($pathInTree -and $LASTEXITCODE -eq 0 -and $remoteText) {
        $remoteExists = $true
        $remoteSet = Read-HandleSet ($remoteText -join "`n")
    } elseif ($Branch -eq "cloud-x-feed") {
        Write-Host "[info] origin/${Branch}:${RemoteConfigRelPath} does not exist yet; will create on publish." -ForegroundColor Cyan
        $remoteSet = New-Object 'System.Collections.Generic.HashSet[string]'
    } else {
        throw "Could not read origin/${Branch}:${RemoteConfigRelPath}; aborting (no writes)."
    }
} finally {
    $ErrorActionPreference = $prevEap
    Pop-Location
}

$added = @($localSet | Where-Object { -not $remoteSet.Contains($_) } | Sort-Object)
$removed = @($remoteSet | Where-Object { -not $localSet.Contains($_) } | Sort-Object)

Write-Host "Local handles: $($localSet.Count) | origin/${Branch} handles: $($remoteSet.Count)"
Write-Host "Added vs origin (${Branch}): $($added.Count) -> $($added -join ', ')"
Write-Host "Removed vs origin (${Branch}): $($removed.Count) -> $($removed -join ', ')"

if ($localSet.Count -eq 0) {
    throw "Refusing to publish empty watchlist from $ConfigRelPath."
}
if (-not $Force -and $remoteSet.Count -ge 10 -and ($removed.Count -gt 4 -or ($removed.Count / $remoteSet.Count) -gt 0.20)) {
    throw "Shrinkage guard: $ConfigRelPath would remove $($removed.Count) of $($remoteSet.Count) handles from origin/${Branch}. Pass -Force to override."
}

if ($added.Count -eq 0 -and $removed.Count -eq 0) {
    Write-Host "[PASS] $ConfigRelPath already matches origin/${Branch}:${RemoteConfigRelPath}; nothing to push."
    exit 0
}

if ($DryRun) {
    $dryAction = if ($remoteExists) { "update" } else { "create" }
    Write-Host "[DRY-RUN] Would $dryAction ${RemoteConfigRelPath} on origin/${Branch} via Contents API. No changes made."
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

$apiBase = "https://api.github.com/repos/$slug/contents/$RemoteConfigRelPath"
$sha = $null
$prevCurlEap = $ErrorActionPreference
try {
    $ErrorActionPreference = "Continue"
    $getOut = & curl.exe -fsSL --ssl-no-revoke --max-time 30 -H "Authorization: Bearer $token" -H "Accept: application/vnd.github+json" "${apiBase}?ref=$Branch" 2>$null
    $getExit = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevCurlEap
}
if ($getExit -eq 0 -and $getOut) {
    $sha = ($getOut | ConvertFrom-Json).sha
} elseif ($remoteExists) {
    throw "Contents API GET failed for $slug/$RemoteConfigRelPath@$Branch"
}
if ($remoteExists -and -not $sha) { throw "Contents API GET returned no sha; aborting." }

$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($localText))
$bodyObj = @{
    message = "sync x watchlist from device_follow authoritative set ($($localSet.Count) handles)"
    content = $b64
    branch  = $Branch
}
if ($sha) {
    $bodyObj["sha"] = $sha
}
$bodyJson = $bodyObj | ConvertTo-Json -Compress
$tmpBody = Join-Path $env:TEMP ("ti-watchlist-" + [guid]::NewGuid().ToString("N") + ".json")
try {
    [IO.File]::WriteAllText($tmpBody, $bodyJson, (New-Object Text.UTF8Encoding($false)))
    $putOut = & curl.exe -fsSL --ssl-no-revoke --max-time 30 -X PUT -H "Authorization: Bearer $token" -H "Accept: application/vnd.github+json" -H "Content-Type: application/json" --data "@$tmpBody" $apiBase 2>$null
    if ($LASTEXITCODE -ne 0) { throw "Contents API PUT failed for $slug/$RemoteConfigRelPath@$Branch" }
    $commit = ($putOut | ConvertFrom-Json).commit
    Write-Host "[PASS] Published ${RemoteConfigRelPath} to origin/$Branch (commit $($commit.sha))."
} finally {
    Remove-Item -LiteralPath $tmpBody -ErrorAction SilentlyContinue
}
