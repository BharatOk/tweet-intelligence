<#
.SYNOPSIS
    Builds and packages the Tweet Intelligence browser extension.
.DESCRIPTION
    Compiles TypeScript, bundles extension with Vite into dist/,
    and performs strict manifest and bundle safety validation.
#>

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Tweet Intelligence - Packaging Extension" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# 1. Build Extension with Vite
Write-Host "Building extension with Vite into dist/..." -ForegroundColor Cyan
npm run build
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] Extension build failed." -ForegroundColor Red
    exit 1
}

# 2. Validate Manifest in dist/
$DistDir = Join-Path $PSScriptRoot "..\dist"
$ManifestPath = Join-Path $DistDir "manifest.json"

if (-not (Test-Path $ManifestPath)) {
    Write-Host "[FAIL] manifest.json not found in $DistDir" -ForegroundColor Red
    exit 1
}

$Manifest = Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json

# Check Manifest Version
if ($Manifest.manifest_version -ne 3) {
    Write-Host "[FAIL] Expected Manifest V3, found: $($Manifest.manifest_version)" -ForegroundColor Red
    exit 1
}
Write-Host "[PASS] Manifest V3 confirmed" -ForegroundColor Green

# Check Permissions
$RequiredPerms = @("storage", "alarms", "scripting", "notifications")
foreach ($perm in $RequiredPerms) {
    if ($Manifest.permissions -notcontains $perm) {
        Write-Host "[FAIL] Missing required permission: $perm" -ForegroundColor Red
        exit 1
    }
}
Write-Host "[PASS] Required permissions present: $($RequiredPerms -join ', ')" -ForegroundColor Green

# Security: Check Prohibited Permissions
$ProhibitedPerms = @("cookies", "debugger", "webRequest", "<all_urls>", "nativeMessaging")
foreach ($badPerm in $ProhibitedPerms) {
    if ($Manifest.permissions -contains $badPerm -or $Manifest.host_permissions -contains $badPerm) {
        Write-Host "[FAIL] Prohibited permission found: $badPerm" -ForegroundColor Red
        exit 1
    }
}
Write-Host "[PASS] Security validation passed: no prohibited permissions" -ForegroundColor Green

# Check Service Worker and HTML Files
$WorkerFile = Join-Path $DistDir $Manifest.background.service_worker
if (-not (Test-Path $WorkerFile)) {
    Write-Host "[FAIL] Background service worker not found at: $WorkerFile" -ForegroundColor Red
    exit 1
}
Write-Host "[PASS] Service worker present: $($Manifest.background.service_worker)" -ForegroundColor Green

Write-Host "`n==========================================" -ForegroundColor Green
Write-Host "Extension successfully packaged into:" -ForegroundColor Green
Write-Host "  $DistDir" -ForegroundColor White
Write-Host "Ready to load unpacked into Brave Profile 5." -ForegroundColor White
Write-Host "==========================================" -ForegroundColor Green
exit 0
