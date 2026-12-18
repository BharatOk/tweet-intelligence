<#
.SYNOPSIS
    Syncs local x_watchlist.json (and enabled LinkedIn experts from data/ti.sqlite)
    to origin/cloud-x-feed via the GitHub Contents API.

.DESCRIPTION
    Tier-2 (device_follow) discovers watchlist handles locally and ti-core's
    authoritative POST /v1/x/watchlist persists them to the DB + local
    data/x_watchlist.json. Tier-1 cloud polling (GitHub Actions) reads
    origin/cloud-x-feed:watchlist.json directly (falling back to
    config/x_watchlist.json on master only if absent), so this helper publishes
    the local clean sorted set to origin/cloud-x-feed:watchlist.json - but ONLY
    when it actually differs from what is already there.

    Wave 74 Area J P1-3: when data/ti.sqlite contains the linkedin_experts table,
    this helper also exports enabled LinkedIn experts
    (SELECT handle, profile_url, display_name FROM linkedin_experts WHERE enabled = 1 ORDER BY handle)
    and publishes linkedin_watchlist.json alongside watchlist.json on
    origin/cloud-x-feed when it differs. Each file is updated individually via
    the GitHub Contents API, strictly preserving all sibling files on
    cloud-x-feed (feed.json, bookmarks_feed.json, linkedin_feed.json, etc.).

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
    # Target path on origin/$Branch read by the LinkedIn Cloud Collector workflow.
    [string]$RemoteLinkedInRelPath = "linkedin_watchlist.json",
    # Local SQLite database containing linkedin_experts (optional; skipped gracefully if absent).
    [string]$SqliteRelPath = "data/ti.sqlite",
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

function Read-LinkedInExpertMap([string]$jsonText) {
    $map = @{}
    if ([string]::IsNullOrWhiteSpace($jsonText)) { return $map }
    $doc = $jsonText | ConvertFrom-Json
    foreach ($e in @($doc.experts)) {
        if ($null -eq $e) { continue }
        if ($e.PSObject.Properties.Name -contains "enabled" -and $e.enabled -eq $false) { continue }
        $h = ([string]$e.handle).Trim().TrimStart("@").ToLowerInvariant()
        if (-not $h) { continue }
        $url = ([string]$e.profile_url).Trim()
        if (-not $url) { $url = "https://www.linkedin.com/in/$h/" }
        $name = ([string]$e.display_name).Trim()
        if (-not $name) { $name = $h }
        $map[$h] = "$url|$name"
    }
    return $map
}

function Resolve-PythonExecutable([string]$rootDir) {
    $candidates = @(
        (Join-Path $rootDir ".venv\Scripts\python.exe"),
        (Join-Path $rootDir ".venv\bin\python")
    )
    foreach ($cand in $candidates) {
        if (Test-Path -LiteralPath $cand -PathType Leaf) { return $cand }
    }
    foreach ($cmdName in @("python", "python3")) {
        $cmd = Get-Command $cmdName -ErrorAction SilentlyContinue
        if ($cmd -and $cmd.Source) { return $cmd.Source }
    }
    return $null
}

function Read-LocalLinkedInWatchlist([string]$rootDir, [string]$dbPath) {
    if (-not (Test-Path -LiteralPath $dbPath -PathType Leaf)) {
        return $null
    }
    $pyExe = Resolve-PythonExecutable $rootDir
    if (-not $pyExe) {
        Write-Host "[warn] Python not found; skipping LinkedIn watchlist export from $dbPath." -ForegroundColor Yellow
        return $null
    }

    $pyScript = @'
import json, sqlite3, sys

db_path = sys.argv[1]
conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
try:
    cur = conn.cursor()
    row = cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='linkedin_experts'"
    ).fetchone()
    if not row:
        print(json.dumps({"table_exists": False, "payload_json": ""}))
        sys.exit(0)
    rows = cur.execute(
        "SELECT handle, profile_url, display_name FROM linkedin_experts WHERE enabled = 1 ORDER BY handle"
    ).fetchall()
    experts = []
    seen = set()
    for raw_handle, raw_url, raw_name in rows:
        handle = (raw_handle or "").strip().lstrip("@").lower()
        if not handle or handle in seen:
            continue
        seen.add(handle)
        profile_url = (raw_url or "").strip() or f"https://www.linkedin.com/in/{handle}/"
        display_name = (raw_name or "").strip() or handle
        experts.append({
            "handle": handle,
            "profile_url": profile_url,
            "display_name": display_name,
            "enabled": True,
        })
    payload = {
        "generated_from": "sync_watchlist_cloud.ps1 (enabled linkedin_experts from data/ti.sqlite)",
        "experts": experts,
    }
    print(json.dumps({
        "table_exists": True,
        "payload_json": json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
    }, ensure_ascii=False))
finally:
    conn.close()
'@

    # Wave 75 Area J P1-1: Write Python helper to a UTF-8 no-BOM temp .py file
    # instead of `python -c $pyScript` (Windows PowerShell 5.1 strips embedded
    # double quotes from multi-line here-strings passed to native commands).
    $tmpBase = [System.IO.Path]::GetTempFileName()
    $tmpPy = $tmpBase + ".py"
    $prevEap = $ErrorActionPreference
    try {
        [System.IO.File]::WriteAllText($tmpPy, $pyScript, (New-Object System.Text.UTF8Encoding($false)))
        $ErrorActionPreference = "Continue"
        $pyRaw = & $pyExe $tmpPy $dbPath 2>&1
        $pyExit = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevEap
        Remove-Item -LiteralPath $tmpPy -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath $tmpBase -ErrorAction SilentlyContinue
    }
    $stdoutLines = @($pyRaw | Where-Object { $_ -isnot [System.Management.Automation.ErrorRecord] } | ForEach-Object { [string]$_ })
    $stderrLines = @($pyRaw | Where-Object { $_ -is [System.Management.Automation.ErrorRecord] } | ForEach-Object { $_.ToString() })
    if ($pyExit -ne 0) {
        $errDetail = (($stderrLines + $stdoutLines) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }) -join "`n"
        throw "LinkedIn watchlist export failed (python exit $pyExit) reading ${dbPath}: $errDetail"
    }
    $outText = ($stdoutLines -join "`n").Trim()
    if ([string]::IsNullOrWhiteSpace($outText)) {
        $errDetail = ($stderrLines | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }) -join "`n"
        throw "LinkedIn watchlist export returned empty output reading ${dbPath}: $errDetail"
    }
    $parsed = $outText | ConvertFrom-Json
    if (-not $parsed.table_exists) {
        return $null
    }
    $payloadJson = [string]$parsed.payload_json
    return @{
        JsonText = $payloadJson
        Map      = (Read-LinkedInExpertMap $payloadJson)
    }
}

function Publish-CloudFileViaContentsApi(
    [string]$slug,
    [string]$token,
    [string]$branch,
    [string]$remotePath,
    [string]$contentText,
    [string]$commitMessage,
    [bool]$remoteExists
) {
    $apiBase = "https://api.github.com/repos/$slug/contents/$remotePath"
    $sha = $null
    $prevCurlEap = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        $getOut = & curl.exe -fsSL --ssl-no-revoke --max-time 30 -H "Authorization: Bearer $token" -H "Accept: application/vnd.github+json" "${apiBase}?ref=$branch" 2>$null
        $getExit = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevCurlEap
    }
    if ($getExit -eq 0 -and $getOut) {
        $sha = ($getOut | ConvertFrom-Json).sha
    } elseif ($remoteExists) {
        throw "Contents API GET failed for $slug/$remotePath@$branch"
    }
    if ($remoteExists -and -not $sha) { throw "Contents API GET returned no sha for $remotePath; aborting." }

    $b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($contentText))
    $bodyObj = @{
        message = $commitMessage
        content = $b64
        branch  = $branch
    }
    if ($sha) {
        $bodyObj["sha"] = $sha
    }
    $bodyJson = $bodyObj | ConvertTo-Json -Compress
    $tmpDir = if ($env:TEMP) { $env:TEMP } else { [IO.Path]::GetTempPath() }
    $tmpBody = Join-Path $tmpDir ("ti-watchlist-" + [guid]::NewGuid().ToString("N") + ".json")
    try {
        [IO.File]::WriteAllText($tmpBody, $bodyJson, (New-Object Text.UTF8Encoding($false)))
        $putOut = & curl.exe -fsSL --ssl-no-revoke --max-time 30 -X PUT -H "Authorization: Bearer $token" -H "Accept: application/vnd.github+json" -H "Content-Type: application/json" --data "@$tmpBody" $apiBase 2>$null
        if ($LASTEXITCODE -ne 0) { throw "Contents API PUT failed for $slug/$remotePath@$branch" }
        $commit = ($putOut | ConvertFrom-Json).commit
        Write-Host "[PASS] Published ${remotePath} to origin/$branch (commit $($commit.sha))."
    } finally {
        Remove-Item -LiteralPath $tmpBody -ErrorAction SilentlyContinue
    }
}

$localPath = Join-Path $RepoRoot $ConfigRelPath
if (-not (Test-Path -LiteralPath $localPath)) { throw "Local config not found: $localPath" }
$localText = Get-Content -LiteralPath $localPath -Raw -Encoding UTF8
$localSet = Read-HandleSet $localText

$sqlitePath = Join-Path $RepoRoot $SqliteRelPath
$localLinkedIn = Read-LocalLinkedInWatchlist $RepoRoot $sqlitePath

$remoteExists = $false
$liRemoteExists = $false
$liRemoteMap = @{}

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

    if ($null -ne $localLinkedIn) {
        $liLsTree = git ls-tree --name-only "origin/${Branch}" -- "${RemoteLinkedInRelPath}" 2>$null
        $liInTree = ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace(($liLsTree -join "")))
        $liRemoteText = $null
        if ($liInTree) {
            $liRemoteText = git show "origin/${Branch}:${RemoteLinkedInRelPath}" 2>$null
        }
        if ($liInTree -and $LASTEXITCODE -eq 0 -and $liRemoteText) {
            $liRemoteExists = $true
            $liRemoteMap = Read-LinkedInExpertMap ($liRemoteText -join "`n")
        } else {
            Write-Host "[info] origin/${Branch}:${RemoteLinkedInRelPath} does not exist yet; will create on publish." -ForegroundColor Cyan
            $liRemoteMap = @{}
        }
    }
} finally {
    $ErrorActionPreference = $prevEap
    Pop-Location
}

# --- X watchlist diff & guards ---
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

$xNeedsPublish = ($added.Count -gt 0 -or $removed.Count -gt 0 -or (-not $remoteExists))

# --- LinkedIn watchlist diff & guards (optional when linkedin_experts table exists) ---
$liNeedsPublish = $false
if ($null -ne $localLinkedIn) {
    $liLocalMap = $localLinkedIn.Map
    $liAdded = @($liLocalMap.Keys | Where-Object { -not $liRemoteMap.ContainsKey($_) } | Sort-Object)
    $liRemoved = @($liRemoteMap.Keys | Where-Object { -not $liLocalMap.ContainsKey($_) } | Sort-Object)
    $liChanged = @($liLocalMap.Keys | Where-Object { $liRemoteMap.ContainsKey($_) -and $liRemoteMap[$_] -ne $liLocalMap[$_] } | Sort-Object)

    Write-Host "Local LinkedIn experts: $($liLocalMap.Count) | origin/${Branch} LinkedIn experts: $($liRemoteMap.Count)"
    Write-Host "Added LinkedIn vs origin (${Branch}): $($liAdded.Count) -> $($liAdded -join ', ')"
    Write-Host "Removed LinkedIn vs origin (${Branch}): $($liRemoved.Count) -> $($liRemoved -join ', ')"

    if ($liLocalMap.Count -eq 0) {
        Write-Host "[info] No enabled LinkedIn experts in ${SqliteRelPath}; skipping ${RemoteLinkedInRelPath} publish." -ForegroundColor Cyan
    } else {
        if (-not $Force -and $liRemoteMap.Count -ge 10 -and ($liRemoved.Count -gt 4 -or ($liRemoved.Count / $liRemoteMap.Count) -gt 0.20)) {
            throw "Shrinkage guard: ${SqliteRelPath} would remove $($liRemoved.Count) of $($liRemoteMap.Count) LinkedIn experts from origin/${Branch}. Pass -Force to override."
        }
        $liNeedsPublish = ($liAdded.Count -gt 0 -or $liRemoved.Count -gt 0 -or $liChanged.Count -gt 0 -or (-not $liRemoteExists))
    }
}

if (-not $xNeedsPublish -and -not $liNeedsPublish) {
    Write-Host "[PASS] $ConfigRelPath (and LinkedIn watchlist, if present) already match origin/${Branch}; nothing to push."
    exit 0
}

if ($DryRun) {
    if ($xNeedsPublish) {
        $dryAction = if ($remoteExists) { "update" } else { "create" }
        Write-Host "[DRY-RUN] Would $dryAction ${RemoteConfigRelPath} on origin/${Branch} via Contents API. No changes made."
    }
    if ($liNeedsPublish) {
        $liDryAction = if ($liRemoteExists) { "update" } else { "create" }
        Write-Host "[DRY-RUN] Would $liDryAction ${RemoteLinkedInRelPath} on origin/${Branch} via Contents API (preserving feed.json, bookmarks_feed.json, linkedin_feed.json). No changes made."
    }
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

if ($xNeedsPublish) {
    Publish-CloudFileViaContentsApi `
        -slug $slug `
        -token $token `
        -branch $Branch `
        -remotePath $RemoteConfigRelPath `
        -contentText $localText `
        -commitMessage "sync x watchlist from device_follow authoritative set ($($localSet.Count) handles)" `
        -remoteExists $remoteExists
}

if ($liNeedsPublish) {
    Publish-CloudFileViaContentsApi `
        -slug $slug `
        -token $token `
        -branch $Branch `
        -remotePath $RemoteLinkedInRelPath `
        -contentText $localLinkedIn.JsonText `
        -commitMessage "sync linkedin watchlist from local linkedin_experts ($($localLinkedIn.Map.Count) experts)" `
        -remoteExists $liRemoteExists
}
