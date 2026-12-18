<#
.SYNOPSIS
    Builds and validates the standalone Tweet Intelligence localhost React dashboard (D-130).
.DESCRIPTION
    Compiles TypeScript and bundles the standalone React dashboard with Vite into dist/,
    verifying app.html and compiled assets for serving at http://127.0.0.1:3011/.
    (Browser extension and native messaging host were permanently retired under D-130.)
#>

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Tweet Intelligence - Packaging Dashboard (D-130)" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$ConfigDir = Join-Path $ProjectRoot "config"
$DistDir = Join-Path $ProjectRoot "dist"

Write-Host "Building standalone dashboard with Vite into $DistDir..." -ForegroundColor Cyan
Push-Location $ConfigDir
try {
    npm run build
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[FAIL] Dashboard build failed." -ForegroundColor Red
        exit 1
    }
} finally {
    Pop-Location
}

$AppHtml = Join-Path $DistDir "app.html"
$AssetsDir = Join-Path $DistDir "assets"
if (-not (Test-Path -LiteralPath $AppHtml)) {
    Write-Host "[FAIL] Standalone dashboard entry dist/app.html not found." -ForegroundColor Red
    exit 1
}
if (-not (Test-Path -LiteralPath $AssetsDir) -or ((Get-ChildItem -LiteralPath $AssetsDir -File).Count -eq 0)) {
    Write-Host "[FAIL] Compiled dashboard assets missing in dist/assets/." -ForegroundColor Red
    exit 1
}

Write-Host "[PASS] Standalone dashboard built into $DistDir (app.html + assets/)." -ForegroundColor Green
Write-Host "Serve via ti-bridge.exe at http://127.0.0.1:3011/." -ForegroundColor White
exit 0
