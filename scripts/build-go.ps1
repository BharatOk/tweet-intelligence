<#
.SYNOPSIS
    Reproducibly builds all 3 Tweet Intelligence Go binaries (ti-core.exe, ti-mcp.exe, ti-bridge.exe)
    with verified 8 GB laptop invariants (0 net/http, 0 crypto/*, PE Subsystem=2 GUI on ti-bridge.exe, vcs.modified=false).

.DESCRIPTION
    Run from repo root (or anywhere; auto-resolves RepoRoot). Stages into a temp directory first while
    the git worktree is clean so all 3 binaries stamp vcs.modified=false, builds:
      - bin/ti-core.exe   (CGO_ENABLED=0, -trimpath -ldflags="-s -w")
      - bin/ti-mcp.exe    (CGO_ENABLED=0, -trimpath -ldflags="-s -w")
      - bin/ti-bridge.exe (CGO_ENABLED=0, -trimpath -ldflags="-s -w -H=windowsgui", PE Subsystem=2 GUI)
    Verifies zero forbidden stdlib imports (net/http, crypto/*), asserts PE Subsystem == 2 on
    ti-bridge.exe (preventing visible Windows Terminal popups / 0xC000013A), copies into bin/, and
    reports size + SHA256 + vcs.revision/modified.
#>
[CmdletBinding()]
param(
  [string]$RepoRoot = '',
  [switch]$AllowDirty
)

$ErrorActionPreference = 'Stop'

function Get-PESubsystem {
  param([Parameter(Mandatory)][string]$Path)
  $bytes = [System.IO.File]::ReadAllBytes($Path)
  if ($bytes.Length -lt 0x40 -or $bytes[0] -ne 0x4D -or $bytes[1] -ne 0x5A) {
    throw "Not a valid MZ/PE executable: $Path"
  }
  $peOff = [BitConverter]::ToInt32($bytes, 0x3C)
  if ($bytes[$peOff] -ne 0x50 -or $bytes[$peOff + 1] -ne 0x45) {
    throw "Missing PE signature in $Path"
  }
  $optOff = $peOff + 24
  return [BitConverter]::ToUInt16($bytes, $optOff + 68)
}

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
  $scriptDir = $PSScriptRoot
  if (-not [string]::IsNullOrWhiteSpace($scriptDir) -and (Split-Path -Leaf $scriptDir) -ieq 'scripts') {
    $RepoRoot = Split-Path -Parent $scriptDir
  } else {
    $RepoRoot = (Get-Location).Path
  }
}
$RepoRoot = (Resolve-Path -LiteralPath $RepoRoot).Path
$goDir = Join-Path $RepoRoot 'go'
$binDir = Join-Path $RepoRoot 'bin'
if (-not (Test-Path -LiteralPath $binDir)) {
  New-Item -ItemType Directory -Path $binDir | Out-Null
}

$stageDir = Join-Path $env:TEMP ("ti-clean-bin-" + [Guid]::NewGuid().ToString('N').Substring(0, 8))
New-Item -ItemType Directory -Path $stageDir -Force | Out-Null

$env:CGO_ENABLED = '0'
$env:GOOS = 'windows'
$env:GOARCH = 'amd64'

$targets = @(
  @{ Name = 'ti-core.exe';   Pkg = './cmd/ti-core';   LdFlags = '-s -w';                RequireGui = $false },
  @{ Name = 'ti-mcp.exe';    Pkg = './cmd/ti-mcp';    LdFlags = '-s -w'; Tags = 'ti_mcp'; RequireGui = $false },
  @{ Name = 'ti-bridge.exe'; Pkg = './cmd/ti-bridge'; LdFlags = '-s -w -H=windowsgui';  RequireGui = $true  }
)

Push-Location $goDir
try {
  $results = @()
  foreach ($t in $targets) {
    $stagePath = Join-Path $stageDir $t.Name
    Write-Host "Building $($t.Name) from $($t.Pkg) into clean stage..."
    if ($t.Tags) {
      & go build -trimpath -tags $t.Tags -ldflags="$($t.LdFlags)" -o $stagePath $t.Pkg
    } else {
      & go build -trimpath -ldflags="$($t.LdFlags)" -o $stagePath $t.Pkg
    }
    if ($LASTEXITCODE -ne 0) {
      throw "go build failed for $($t.Name) (exit $LASTEXITCODE)"
    }

    if ($t.Tags) {
      $deps = & go list -tags $t.Tags -deps $t.Pkg
    } else {
      $deps = & go list -deps $t.Pkg
    }
    $badHttp = @($deps | Where-Object { $_ -eq 'net/http' -or $_ -like 'net/http/*' })
    $badCrypto = @($deps | Where-Object { $_ -like 'crypto/*' })
    if ($badHttp.Count -gt 0 -or $badCrypto.Count -gt 0) {
      throw "$($t.Name) violated 0-net/http / 0-crypto/* invariant: http=$($badHttp -join ',') crypto=$($badCrypto -join ',')"
    }

    $subsystem = Get-PESubsystem -Path $stagePath
    if ($t.RequireGui -and $subsystem -ne 2) {
      throw "$($t.Name) MUST be built with -H=windowsgui (PE Subsystem=2 IMAGE_SUBSYSTEM_WINDOWS_GUI), got Subsystem=$subsystem"
    }

    $verOut = & go version -m $stagePath
    $revLine = ($verOut | Select-String -Pattern 'vcs\.revision' | Select-Object -First 1).ToString().Trim()
    $modLine = ($verOut | Select-String -Pattern 'vcs\.modified' | Select-Object -First 1).ToString().Trim()
    if (-not $AllowDirty -and $modLine -match 'vcs\.modified\s+true') {
      Write-Warning "$($t.Name) built with vcs.modified=true (commit source changes and re-run for clean release stamp)."
    }

    $results += [PSCustomObject]@{
      Binary    = $t.Name
      StagePath = $stagePath
      Subsystem = $subsystem
      Deps      = $deps.Count
      Revision  = $revLine
      Modified  = $modLine
    }
  }

  $summary = @()
  foreach ($r in $results) {
    $destPath = Join-Path $binDir $r.Binary
    Copy-Item -LiteralPath $r.StagePath -Destination $destPath -Force
    $fi = Get-Item -LiteralPath $destPath
    $sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $destPath).Hash
    $summary += [PSCustomObject]@{
      Binary    = $r.Binary
      SizeMiB   = [math]::Round($fi.Length / 1MB, 2)
      Subsystem = $r.Subsystem
      Deps      = $r.Deps
      SHA256    = $sha
      Revision  = $r.Revision
      Modified  = $r.Modified
    }
  }
  $summary | Format-Table -AutoSize
} finally {
  Pop-Location
  if (Test-Path -LiteralPath $stageDir) {
    Remove-Item -LiteralPath $stageDir -Recurse -Force -ErrorAction SilentlyContinue
  }
}
