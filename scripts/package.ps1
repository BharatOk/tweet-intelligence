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

# 2. Build the fixed-function native host. It accepts only a fixed START action.
$NativeHostSource = Join-Path $ProjectRoot "native_host\TweetIntelligenceNativeHost.cs"
$NativeHostManifestSource = Join-Path $ProjectRoot "native_host\manifest.json"
$CompilerCandidates = @(
    (Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"),
    (Join-Path $env:WINDIR "Microsoft.NET\Framework\v4.0.30319\csc.exe")
)
$CSharpCompiler = $CompilerCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $CSharpCompiler) {
    Write-Host "[FAIL] .NET Framework C# compiler was not found. Install .NET Framework 4.x developer tools, then rerun scripts/package.ps1." -ForegroundColor Red
    exit 1
}
if (-not (Test-Path -LiteralPath $NativeHostSource) -or -not (Test-Path -LiteralPath $NativeHostManifestSource)) {
    Write-Host "[FAIL] Native host source or manifest is missing from native_host/." -ForegroundColor Red
    exit 1
}
$HostExecutable = Join-Path $DistDir "TweetIntelligenceNativeHost.exe"
$SystemWebExtensions = Join-Path (Split-Path -Parent $CSharpCompiler) "System.Web.Extensions.dll"
& $CSharpCompiler /nologo /target:exe "/out:$HostExecutable" "/reference:$SystemWebExtensions" $NativeHostSource
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $HostExecutable)) {
    Write-Host "[FAIL] Native messaging host compilation failed." -ForegroundColor Red
    exit 1
}
$NativeHostManifest = Join-Path $DistDir "com.sharkoutbound.tweet_intelligence.json"
Copy-Item -LiteralPath $NativeHostManifestSource -Destination $NativeHostManifest -Force
Write-Host "[PASS] Native host compiled and manifest copied to dist/." -ForegroundColor Green

# 3. Validate Manifest in dist/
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
$RequiredPerms = @("storage", "alarms", "scripting", "notifications", "nativeMessaging")
foreach ($perm in $RequiredPerms) {
    if ($Manifest.permissions -notcontains $perm) {
        Write-Host "[FAIL] Missing required permission: $perm" -ForegroundColor Red
        exit 1
    }
}
Write-Host "[PASS] Required permissions present: $($RequiredPerms -join ', ')" -ForegroundColor Green

# Security: Check Prohibited Permissions
$ProhibitedPerms = @("cookies", "debugger", "webRequest", "<all_urls>")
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

$NativeManifest = Get-Content -LiteralPath $NativeHostManifest -Raw | ConvertFrom-Json
if ($NativeManifest.name -ne "com.sharkoutbound.tweet_intelligence" -or
    $NativeManifest.path -ne "TweetIntelligenceNativeHost.exe" -or
    $NativeManifest.type -ne "stdio" -or
    $NativeManifest.allowed_origins.Count -ne 1 -or
    $NativeManifest.allowed_origins[0] -ne "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/" -or
    $NativeManifest.allowed_origins[0] -match "\*") {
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
Write-Host "Ready to load unpacked into Brave Profile 5." -ForegroundColor White
Write-Host "==========================================" -ForegroundColor Green
exit 0
