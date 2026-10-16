<#
.SYNOPSIS
    Runs end-to-end verification of Tweet Intelligence.
.DESCRIPTION
    Executes doctor checks, temporary database self-test, Python test suite,
    and Vitest frontend test suite.
#>

$ErrorActionPreference = "Stop"
$ProjectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location -LiteralPath $ProjectRoot
try {

Write-Host "==================================================" -ForegroundColor Cyan
Write-Host "Tweet Intelligence - Full System Verification" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan

$PythonExe = Join-Path $PSScriptRoot "..\.venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    Write-Host "[FAIL] Python executable not found at: $PythonExe" -ForegroundColor Red
    exit 1
}
$PythonExe = (Resolve-Path $PythonExe).Path
$BackendDir = (Resolve-Path (Join-Path $PSScriptRoot "..\backend")).Path
$env:PYTHONPATH = "$BackendDir;$env:PYTHONPATH"

# 1. Doctor Check
Write-Host "`n[1/4] Running Doctor Preflight Check..." -ForegroundColor Cyan
& $PythonExe -m tweet_intelligence doctor
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] Doctor preflight check failed." -ForegroundColor Red
    exit 1
}

# 2. Temporary Database Self-Test
Write-Host "`n[2/4] Running Temporary Database Self-Test..." -ForegroundColor Cyan
& $PythonExe -m tweet_intelligence test-db --temporary
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] Temporary database self-test failed." -ForegroundColor Red
    exit 1
}

# 3. Python Suite (unit, integration, stress and root tests)
Write-Host "`n[3/4] Running Python Tests..." -ForegroundColor Cyan
& $PythonExe (Join-Path $PSScriptRoot 'run_python_tests.py')
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] Python tests failed." -ForegroundColor Red
    exit 1
}

# 4. Vitest Frontend Test Suite
Write-Host "`n[4/4] Running Vitest Frontend Tests..." -ForegroundColor Cyan
$NodeExe=(Get-Command node -ErrorAction Stop).Source
& $NodeExe (Join-Path $ProjectRoot 'node_modules\vitest\vitest.mjs') run --config (Join-Path $ProjectRoot 'config\vite.config.ts')
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] Vitest frontend tests failed." -ForegroundColor Red
    exit 1
}

Write-Host "`n==================================================" -ForegroundColor Green
Write-Host "ALL VERIFICATION CHECKS PASSED [PASS]" -ForegroundColor Green
Write-Host "==================================================" -ForegroundColor Green
exit 0
} finally { Pop-Location }
