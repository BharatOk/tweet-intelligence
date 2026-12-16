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
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
. (Join-Path $PSScriptRoot 'install-contract.ps1')
$Contract=Get-TweetIntelligenceInstallContract $ProjectRoot
$ConfigDir = Join-Path $ProjectRoot "config"
$DistDir = Join-Path $ProjectRoot "dist"
Write-Host "Building extension with Vite into $DistDir..." -ForegroundColor Cyan
Push-Location $ConfigDir
try {
    npm run build
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[FAIL] Extension build failed." -ForegroundColor Red
        exit 1
    }
} finally {
    Pop-Location
}

# Native host is recreated by npm run build after Vite clears dist.
$HostExecutable = Join-Path $DistDir "TweetIntelligenceNativeHost.exe"
$NativeHostManifest = Join-Path $DistDir "com.sharkoutbound.tweet_intelligence.json"

# 3. Validate Manifest in dist/
$ManifestPath = Join-Path $DistDir "manifest.json"

if (-not (Test-Path $ManifestPath)) {
    Write-Host "[FAIL] manifest.json not found in $DistDir" -ForegroundColor Red
    exit 1
}

$Manifest = Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
if (-not (Test-TweetIntelligenceExtensionIdentity $Manifest $Contract)) {
    Write-Host "[FAIL] Built extension key does not match the pinned installation identity." -ForegroundColor Red
    exit 1
}

# Check Manifest Version
if ($Manifest.manifest_version -ne 3) {
    Write-Host "[FAIL] Expected Manifest V3, found: $($Manifest.manifest_version)" -ForegroundColor Red
    exit 1
}
Write-Host "[PASS] Manifest V3 confirmed" -ForegroundColor Green

# Check Permissions
# "cookies" is required by the Tier 2 zero-DOM collector (Wave 3B) to read the
# x.com ct0/twid session cookies in the service worker. Values are never
# logged, stored, or transmitted anywhere except back to x.com as headers.
$RequiredPerms = @("storage", "alarms", "scripting", "notifications", "nativeMessaging", "tabs", "debugger", "cookies")
foreach ($perm in $RequiredPerms) {
    if ($Manifest.permissions -notcontains $perm) {
        Write-Host "[FAIL] Missing required permission: $perm" -ForegroundColor Red
        exit 1
    }
}
Write-Host "[PASS] Required permissions present: $($RequiredPerms -join ', ')" -ForegroundColor Green

# Security: Check Prohibited Permissions
$ProhibitedPerms = @("webRequest", "<all_urls>")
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

$RequiredBundleFiles = @("popup.html", "app.html", "content_x.js", "x_page_errors.js")
foreach ($bundleFile in $RequiredBundleFiles) {
    $bundlePath = Join-Path $DistDir $bundleFile
    if (-not (Test-Path -LiteralPath $bundlePath)) {
        Write-Host "[FAIL] Required extension bundle file not found at: $bundlePath" -ForegroundColor Red
        exit 1
    }
}
Write-Host "[PASS] Required extension bundle files present: $($RequiredBundleFiles -join ', ')" -ForegroundColor Green

if (-not (Test-Path -LiteralPath $NativeHostManifest)) {
    Write-Host "[FAIL] Native host manifest not found at: $NativeHostManifest" -ForegroundColor Red
    exit 1
}
$NativeManifest = Get-Content -LiteralPath $NativeHostManifest -Raw | ConvertFrom-Json
if (-not (Test-TweetIntelligenceNativeManifest $NativeManifest $Contract)) {
    Write-Host "[FAIL] Native host manifest is not restricted to the installed Tweet Intelligence extension origin." -ForegroundColor Red
    exit 1
}
if (-not (Test-Path -LiteralPath $HostExecutable)) {
    Write-Host "[FAIL] Native host executable is missing from dist/." -ForegroundColor Red
    exit 1
}
Write-Host "[PASS] Native host manifest restricts access to the installed extension ID." -ForegroundColor Green

Write-Host "`n==========================================" -ForegroundColor Green
Write-Host "Extension successfully packaged into:" -ForegroundColor Green
Write-Host "  $DistDir" -ForegroundColor White
Write-Host "Ready to load unpacked into your signed-in Chromium browser." -ForegroundColor White
Write-Host "==========================================" -ForegroundColor Green
exit 0
