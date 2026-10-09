# Build only the fixed START native host; full extension builds recreate it after dist cleanup.
$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path -LiteralPath $Compiler)) { throw '.NET Framework C# compiler is missing.' }
$DistDir = Join-Path $ProjectRoot 'dist'
New-Item -ItemType Directory -Path $DistDir -Force | Out-Null
& $Compiler /nologo /target:exe "/out:$(Join-Path $DistDir 'TweetIntelligenceNativeHost.exe')" "/reference:$(Join-Path (Split-Path $Compiler) 'System.Web.Extensions.dll')" (Join-Path $ProjectRoot 'native_host\TweetIntelligenceNativeHost.cs')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Copy-Item -LiteralPath (Join-Path $ProjectRoot 'native_host\manifest.json') -Destination (Join-Path $DistDir 'com.sharkoutbound.tweet_intelligence.json') -Force
