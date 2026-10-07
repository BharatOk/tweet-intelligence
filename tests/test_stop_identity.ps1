$ErrorActionPreference = 'Stop'
$Port = 3010
$StopScript = Join-Path $PSScriptRoot '..\scripts\stop.ps1'
$PSScriptRoot = Split-Path (Resolve-Path $StopScript).Path
$ParseErrors = $null
$Tokens = $null
$Ast = [System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path $StopScript).Path, [ref]$Tokens, [ref]$ParseErrors)
if ($ParseErrors.Count) { throw $ParseErrors[0] }
$Function = $Ast.Find({ param($Node) $Node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $Node.Name -eq 'Test-TweetIntelligenceCoreProcess' }, $true)
# The extracted function has no script-file scope; preserve the real script root.
Invoke-Expression $Function.Extent.Text.Replace('$PSScriptRoot', ("'" + $PSScriptRoot.Replace("'", "''") + "'"))

$VenvPython = (Resolve-Path (Join-Path $PSScriptRoot '..\.venv\Scripts\python.exe')).Path
$VenvPythonw = (Resolve-Path (Join-Path $PSScriptRoot '..\.venv\Scripts\pythonw.exe')).Path
$VenvConfig = Get-Content -LiteralPath (Join-Path $PSScriptRoot '..\.venv\pyvenv.cfg') -Raw
$BaseHome = [regex]::Match($VenvConfig, '(?m)^home\s*=\s*(.+)$').Groups[1].Value.Trim()
$Cases = @(
    @{ Name = 'venv image'; Image = $VenvPython; Launcher = $VenvPython; Arguments = '-m tweet_intelligence run-server --port 3010'; Expected = $true },
    @{ Name = 'base redirector image'; Image = (Join-Path $BaseHome 'python.exe'); Launcher = $VenvPython; Arguments = '-m tweet_intelligence run-server --port 3010'; Expected = $true },
    @{ Name = 'background redirector image'; Image = (Join-Path $BaseHome 'pythonw.exe'); Launcher = $VenvPythonw; Arguments = '-m tweet_intelligence run-server --port 3010'; Expected = $true },
    @{ Name = 'wrong port'; Image = $VenvPython; Launcher = $VenvPython; Arguments = '-m tweet_intelligence run-server --port 3011'; Expected = $false },
    @{ Name = 'wrong module'; Image = $VenvPython; Launcher = $VenvPython; Arguments = '-m unrelated run-server --port 3010'; Expected = $false },
    @{ Name = 'base launcher without repo'; Image = (Join-Path $BaseHome 'python.exe'); Launcher = (Join-Path $BaseHome 'python.exe'); Arguments = '-m tweet_intelligence run-server --port 3010'; Expected = $false },
    @{ Name = 'unrelated image'; Image = 'C:\unrelated\python.exe'; Launcher = $VenvPython; Arguments = '-m tweet_intelligence run-server --port 3010'; Expected = $false },
    @{ Name = 'extra arguments'; Image = $VenvPython; Launcher = $VenvPython; Arguments = '-m tweet_intelligence run-server --port 3010 --other'; Expected = $false }
)
$Failed = @()
foreach ($Case in $Cases) {
    $Info = [pscustomobject]@{ ExecutablePath = $Case.Image; CommandLine = '"' + $Case.Launcher + '" ' + $Case.Arguments }
    $Actual = Test-TweetIntelligenceCoreProcess $Info
    if ($Actual -ne $Case.Expected) { $Failed += $Case.Name }
}
if ($Failed.Count) { throw "Identity cases failed: $($Failed -join ', ')" }
Write-Output "PASS: $($Cases.Count) Core identity cases; no process-control operation executed."
