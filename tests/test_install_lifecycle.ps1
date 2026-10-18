[CmdletBinding()]
param([ValidateSet('owned','foreign-task','extra-action','foreign-registry','stop-failure','managed-stop','foreign-stop','package','foreign-package','startup-fresh','startup-existing','startup-extra-action','background-start','background-foreign','wrong-key','background-custom','background-invalid','background-missing','active-selected','active-foreign')][string]$Case='owned', [switch]$CommittedPackage)
$ErrorActionPreference='Stop'
$SourceRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Sandbox=Join-Path ([IO.Path]::GetTempPath()) ('ti-install-contract-'+[guid]::NewGuid().ToString('N'))
$ResolvedSandbox=[IO.Path]::GetFullPath($Sandbox)
if (-not $ResolvedSandbox.StartsWith([IO.Path]::GetFullPath([IO.Path]::GetTempPath()),[StringComparison]::OrdinalIgnoreCase)) {throw 'Unsafe sandbox path'}
New-Item -ItemType Directory -Path (Join-Path $Sandbox 'scripts'),(Join-Path $Sandbox 'dist'),(Join-Path $Sandbox 'data\staging'),(Join-Path $Sandbox 'data\backups'),(Join-Path $Sandbox 'config') -Force | Out-Null
$global:Operations=[Collections.Generic.List[string]]::new()
$global:RegistryKey='HKCU:\Software\Google\Chrome\NativeMessagingHosts\com.sharkoutbound.tweet_intelligence'
$global:ManifestPath=Join-Path $Sandbox 'dist\com.sharkoutbound.tweet_intelligence.json'
$global:StopExit=if($Case -eq 'stop-failure'){1}else{0}
$PowerShellExe=Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
$OwnedArgs="-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$(Join-Path $Sandbox 'scripts\start.ps1')`" -Managed -Port 3010"
$global:Task=[pscustomobject]@{TaskName='Tweet Intelligence Core';Description='Tweet Intelligence managed logon start task.';State='Running';Actions=@([pscustomobject]@{Execute=$PowerShellExe;Arguments=$OwnedArgs;WorkingDirectory=$Sandbox})}
if($Case -in @('foreign-task','foreign-stop','background-foreign')){$global:Task.Description='Unrelated task'}
if($Case -in @('extra-action','startup-extra-action')){$global:Task.Actions+= [pscustomobject]@{Execute='foreign.exe';Arguments='';WorkingDirectory=$Sandbox}}
$global:RegisteredPath=if($Case -eq 'foreign-registry'){Join-Path $Sandbox 'foreign.json'}else{$global:ManifestPath}
$global:TaskRemoved=$Case -eq 'startup-fresh'
$global:RegistryExists=$Case -eq 'owned' -or $Case -eq 'foreign-registry' -or $Case -eq 'startup-existing'
$global:BuildCalled=$false
function Get-ScheduledTask {param($TaskName,$ErrorAction) if(-not $global:TaskRemoved){$global:Task}}
function Stop-ScheduledTask {param($TaskName) $global:Operations.Add('stop-task');$global:Task.State='Ready'}
function Unregister-ScheduledTask {param($TaskName,[switch]$Confirm) $global:Operations.Add('remove-task');$global:TaskRemoved=$true}
function Get-NetTCPConnection {param($ErrorAction,$LocalPort,$State) if($Case -like 'active-*'){[pscustomobject]@{OwningProcess=123}}else{@()}}
function Invoke-RestMethod {param($Uri,$Method,$TimeoutSec) if($Uri -like '*/health'){return @{ok=$true;data=@{ready=$true;product='Tweet Intelligence'}}};$Selected=if($Case -eq 'active-foreign'){Join-Path $Sandbox 'foreign archive'}else{Join-Path $Sandbox 'data'};@{ok=$true;data=@{disk_space=@{target_dir=$Selected}}}}
function Stop-Process {throw 'Unexpected process stop in listener-free fixture'}
function Start-Process {throw 'Unexpected process start in fixture'}
function Start-ScheduledTask {param($TaskName) $global:Operations.Add('start-task');$global:Task.State='Running'}
function Test-Path {param($LiteralPath,$Path,$PathType) $Target=if($LiteralPath){$LiteralPath}else{$Path};if($Target -like 'HKCU:*'){return $global:RegistryExists -and $Target -eq $global:RegistryKey};Microsoft.PowerShell.Management\Test-Path -LiteralPath $Target}
function Get-Item {param($LiteralPath) if($LiteralPath -like 'HKCU:*'){$Item=[pscustomobject]@{};$Item | Add-Member ScriptMethod GetValue {param($Name) $global:RegisteredPath};return $Item};Microsoft.PowerShell.Management\Get-Item -LiteralPath $LiteralPath}
function Get-ChildItem {param($LiteralPath,$Path,$Filter,$ErrorAction) $Target=if($LiteralPath){$LiteralPath}else{$Path};if($Target -like 'HKCU:*'){return @()};Microsoft.PowerShell.Management\Get-ChildItem -LiteralPath $Target -Filter $Filter}
function Remove-Item {param($LiteralPath,$Path,[switch]$Recurse,[switch]$Force,[Parameter(ValueFromPipeline=$true)]$InputObject) process {$Target=if($LiteralPath){$LiteralPath}elseif($Path){$Path}elseif($InputObject){$InputObject.FullName};if($Target -like 'HKCU:*'){$global:Operations.Add('remove-registry');return};if(-not $Target -or -not [IO.Path]::GetFullPath($Target).StartsWith($ResolvedSandbox+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Removal escaped sandbox'};Microsoft.PowerShell.Management\Remove-Item -LiteralPath $Target -Recurse:$Recurse -Force:$Force}}
function powershell {param($File) & $File}
function npm {$global:BuildCalled=$true;$global:LASTEXITCODE=0}
function New-ScheduledTaskAction {param($Execute,$Argument,$WorkingDirectory) [pscustomobject]@{Execute=$Execute;Arguments=$Argument;WorkingDirectory=$WorkingDirectory}}
function New-ScheduledTaskTrigger {[pscustomobject]@{}}
function New-ScheduledTaskSettingsSet {[pscustomobject]@{ExecutionTimeLimit='';Priority=0}}
function New-ScheduledTaskPrincipal {[pscustomobject]@{}}
function Set-ScheduledTask {$global:Operations.Add('set-task')}
function Register-ScheduledTask {$global:Operations.Add('register-task');$global:TaskRemoved=$false}
function New-Item {param($Path,$ItemType,[switch]$Force) if($Path -like 'HKCU:*'){if($Path -ne $global:RegistryKey){throw 'Unexpected registry target'};$global:RegistryExists=$true;$global:Operations.Add('create-registry');return};Microsoft.PowerShell.Management\New-Item -Path $Path -ItemType $ItemType -Force:$Force}
function Set-Item {param($LiteralPath,$Value) if($LiteralPath -ne $global:RegistryKey){throw 'Unexpected registry write'};$global:RegisteredPath=$Value;$global:Operations.Add('set-registry')}

$OriginalAppData=$env:APPDATA
try {
 foreach($Name in @('uninstall.ps1','stop.ps1','install-contract.ps1','start.ps1','install-startup.ps1','package.ps1')){if(Microsoft.PowerShell.Management\Test-Path -LiteralPath (Join-Path $SourceRoot "scripts\$Name")){Copy-Item -LiteralPath (Join-Path $SourceRoot "scripts\$Name") -Destination (Join-Path $Sandbox "scripts\$Name")}}
 $env:APPDATA=Join-Path $Sandbox 'appdata'
 foreach($Name in @('tweet_intelligence.duckdb','settings.json','staging\unacknowledged.json','staging\transcript.json','backups\verified.duckdb')){Set-Content -LiteralPath (Join-Path $Sandbox "data\$Name") -Value "preserve:$Name"}
 Set-Content -LiteralPath $global:ManifestPath -Value '{}'
 $Before=@{};foreach($File in (Microsoft.PowerShell.Management\Get-ChildItem -LiteralPath (Join-Path $Sandbox 'data') -Recurse -File)){$Before[$File.FullName]=(Get-FileHash -LiteralPath $File.FullName).Hash}
 if($Case -in @('package','foreign-package','wrong-key','startup-fresh','startup-existing','startup-extra-action')){
  Copy-Item -LiteralPath (Join-Path $SourceRoot 'native_host\manifest.json') -Destination $global:ManifestPath -Force
  Set-Content -LiteralPath (Join-Path $Sandbox 'dist\TweetIntelligenceNativeHost.exe') -Value 'fixture only'
 }
 if($Case -in @('package','foreign-package','wrong-key')){
  Copy-Item -LiteralPath (Join-Path $SourceRoot 'extension\manifest.json') -Destination (Join-Path $Sandbox 'dist\manifest.json')
  Set-Content -LiteralPath (Join-Path $Sandbox 'dist\worker.js') -Value 'fixture only'
  if($Case -eq 'foreign-package'){$Native=Get-Content -LiteralPath $global:ManifestPath -Raw | ConvertFrom-Json;$Native.allowed_origins=@('chrome-extension://foreign/');$Native | ConvertTo-Json | Set-Content -LiteralPath $global:ManifestPath}
  if($Case -eq 'wrong-key'){$Manifest=Get-Content -LiteralPath (Join-Path $Sandbox 'dist\manifest.json') -Raw | ConvertFrom-Json;$Manifest.key='Zm9yZWlnbg==';$Manifest | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $Sandbox 'dist\manifest.json')}
  if($CommittedPackage){(& git -C $SourceRoot show HEAD:scripts/package.ps1) | Set-Content -LiteralPath (Join-Path $Sandbox 'scripts\package.ps1')}
 }
 if($Case -like 'background-*' -or $Case -like 'active-*'){
  Microsoft.PowerShell.Management\New-Item -ItemType Directory -Path (Join-Path $Sandbox '.venv\Scripts'),(Join-Path $Sandbox 'backend') -Force | Out-Null
  Set-Content -LiteralPath (Join-Path $Sandbox '.venv\Scripts\python.exe') -Value 'fixture only; never executed'
  $global:Task.State='Ready'
 }
 if($Case -in @('background-custom','background-invalid','background-missing')){
  $SelectedData=Join-Path $Sandbox 'selected archive'
  Microsoft.PowerShell.Management\New-Item -ItemType Directory -Path $SelectedData -Force | Out-Null
  $SelectedDb=Join-Path $SelectedData 'tweet_intelligence.duckdb'
  Set-Content -LiteralPath $SelectedDb -Value 'preserve selected archive'
  $Before[$SelectedDb]=(Get-FileHash -LiteralPath $SelectedDb).Hash
  if($Case -eq 'background-invalid'){$Pointer='{}'}
  elseif($Case -eq 'background-missing'){$Pointer=@{data_dir=(Join-Path $Sandbox 'unavailable archive')} | ConvertTo-Json}
  else{$Pointer=@{data_dir=$SelectedData} | ConvertTo-Json}
  Set-Content -LiteralPath (Join-Path $Sandbox 'config\installation.json') -Value $Pointer
 }
 $Failure=$null
 $global:LASTEXITCODE=0
 try{
  if($Case -like 'background-*' -or $Case -like 'active-*'){
   & (Join-Path $Sandbox 'scripts\start.ps1') -Background
  }elseif($Case -in @('package','foreign-package','wrong-key')){
   & (Join-Path $Sandbox 'scripts\package.ps1')
  }elseif($Case -like 'startup-*'){
   & (Join-Path $Sandbox 'scripts\install-startup.ps1')
  }elseif($Case -in @('managed-stop','foreign-stop')){
   & (Join-Path $Sandbox 'scripts\stop.ps1')
  }else{
   Set-Content -LiteralPath (Join-Path $Sandbox 'scripts\stop.ps1') -Value ('$global:LASTEXITCODE='+$global:StopExit+'; exit '+$global:StopExit)
   & (Join-Path $Sandbox 'scripts\uninstall.ps1')
  }
  $Exit=$LASTEXITCODE
 }catch{$Exit=1;$Failure=$_.Exception.Message}
 if($Failure -and $Case -notin @('owned','managed-stop','package','startup-fresh','startup-existing','background-start','background-custom') -and $Failure -notmatch 'ownership|additional|registration|stop|installation|archive'){throw $Failure}
 foreach($Entry in $Before.GetEnumerator()){if(-not (Microsoft.PowerShell.Management\Test-Path -LiteralPath $Entry.Key) -or (Get-FileHash -LiteralPath $Entry.Key).Hash -ne $Entry.Value){throw "Source/data changed: $($Entry.Key)"}}
 if($Case -eq 'active-selected'){
  if($Exit -ne 0 -or $global:Operations.Count -ne 0){throw 'Existing selected archive was not reused safely'}
 }elseif($Case -in @('background-start','background-custom')){
  if($Exit -ne 0 -or -not $global:Operations.Contains('start-task')){throw 'Background task handoff failed'}
  if($Case -eq 'background-custom'){. (Join-Path $Sandbox 'scripts\install-contract.ps1');if((Get-TweetIntelligenceInstallContract $Sandbox).DataDir -ne $SelectedData){throw 'Custom installation path was ignored'}}
 }elseif($Case -in @('package','foreign-package','wrong-key')){
  if(-not $global:BuildCalled -or ($Case -eq 'package' -and $Exit -ne 0) -or ($Case -in @('foreign-package','wrong-key') -and $Exit -eq 0)){throw 'Package identity outcome failed'}
 }elseif($Case -in @('startup-fresh','startup-existing')){
  $ExpectedAction=if($Case -eq 'startup-fresh'){'register-task'}else{'set-task'}
  if($Exit -ne 0 -or -not $global:Operations.Contains($ExpectedAction) -or -not $global:RegistryExists -or $global:RegisteredPath -ne $global:ManifestPath){throw 'Startup registration did not verify'}
  if($Case -eq 'startup-existing' -and ($global:Operations.Contains('create-registry') -or $global:Operations.Contains('register-task'))){throw 'Idempotent startup duplicated registration'}
 }elseif($Case -eq 'owned'){
  if($Exit -ne 0 -or -not $global:TaskRemoved -or -not $global:Operations.Contains('remove-registry') -or (Microsoft.PowerShell.Management\Test-Path -LiteralPath (Join-Path $Sandbox 'dist'))){throw 'Owned uninstall did not finish exact task/registry/assets cleanup'}
 }elseif($Case -eq 'managed-stop'){
  if($Exit -ne 0 -or $global:Task.State -eq 'Running' -or -not $global:Operations.Contains('stop-task')){throw 'Managed supervisor remains able to restart Core'}
 }else{
  if($Exit -eq 0 -or $global:Operations.Count -gt 0 -or -not (Microsoft.PowerShell.Management\Test-Path -LiteralPath (Join-Path $Sandbox 'dist'))){throw 'Refusal/failure did not preserve registrations and assets'}
 }
 Write-Output "PASS: $Case; all source hashes preserved; only sandbox/mocked operations."
}finally{
 $env:APPDATA=$OriginalAppData
 if([IO.Path]::GetFullPath($Sandbox) -eq $ResolvedSandbox -and $ResolvedSandbox.StartsWith([IO.Path]::GetFullPath([IO.Path]::GetTempPath()),[StringComparison]::OrdinalIgnoreCase)){Microsoft.PowerShell.Management\Remove-Item -LiteralPath $Sandbox -Recurse -Force}
}
