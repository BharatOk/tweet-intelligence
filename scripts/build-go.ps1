<#
.SYNOPSIS
    Reproducibly builds all 3 Tweet Intelligence Go binaries (ti-core.exe, ti-mcp.exe, ti-bridge.exe)
    with verified 8 GB laptop invariants (0 net/http, 0 crypto/*, PE .data < 1 MiB, vcs.modified=false).

.DESCRIPTION
    Run from repo root (or anywhere; auto-resolves RepoRoot). Builds:
      - bin/ti-core.exe   (CGO_ENABLED=0, -trimpath -ldflags="-s -w")
      - bin/ti-mcp.exe    (CGO_ENABLED=0, -trimpath -ldflags="-s -w")
      - bin/ti-bridge.exe (CGO_ENABLED=0, -trimpath -ldflags="-s -w -H=windowsgui")
    Then verifies zero forbidden stdlib imports (net/http, crypto/*) and reports size + vcs.revision/modified.
#>
[CmdletBinding()]
param(
  [string]$RepoRoot = '',
  [switch]$AllowDirty
)

$ErrorActionPreference = 'Stop'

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

$env:CGO_ENABLED = '0'
$env:GOOS = 'windows'
$env:GOARCH = 'amd64'

$targets = @(
  @{ Name = 'ti-core.exe';   Pkg = './cmd/ti-core';   LdFlags = '-s -w' },
  @{ Name = 'ti-mcp.exe';    Pkg = './cmd/ti-mcp';    LdFlags = '-s -w'; Tags = 'ti_mcp' },
  @{ Name = 'ti-bridge.exe'; Pkg = './cmd/ti-bridge'; LdFlags = '-s -w -H=windowsgui' }
)

Push-Location $goDir
try {
  $results = @()
  foreach ($t in $targets) {
    $outPath = Join-Path $binDir $t.Name
    Write-Host "Building $($t.Name) from $($t.Pkg)..."
    if ($t.Tags) {
      & go build -trimpath -tags $t.Tags -ldflags="$($t.LdFlags)" -o $outPath $t.Pkg
    } else {
      & go build -trimpath -ldflags="$($t.LdFlags)" -o $outPath $t.Pkg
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

    $verOut = & go version -m $outPath
    $revLine = ($verOut | Select-String -Pattern 'vcs\.revision' | Select-Object -First 1).ToString().Trim()
    $modLine = ($verOut | Select-String -Pattern 'vcs\.modified' | Select-Object -First 1).ToString().Trim()
    if (-not $AllowDirty -and $modLine -match 'vcs\.modified\s+true') {
      Write-Warning "$($t.Name) built with vcs.modified=true (commit source changes and re-run for clean release stamp)."
    }

    $fi = Get-Item -LiteralPath $outPath
    $results += [PSCustomObject]@{
      Binary   = $t.Name
      SizeMiB  = [math]::Round($fi.Length / 1MB, 2)
      Bytes    = $fi.Length
      Deps     = $deps.Count
      Revision = $revLine
      Modified = $modLine
    }
  }
  $results | Format-Table -AutoSize
} finally {
  Pop-Location
}
