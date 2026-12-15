# Fixed identity shared by packaging, startup and teardown. No system mutation.
function Get-TweetIntelligenceInstallContract {
    param([Parameter(Mandatory=$true)][string]$ProjectRoot)
    $Root=[IO.Path]::GetFullPath($ProjectRoot)
    $DataDir=Join-Path $Root 'data'
    $InstallationFile=Join-Path $Root 'config\installation.json'
    if(Test-Path -LiteralPath $InstallationFile -PathType Leaf){
        $Installation=Get-Content -LiteralPath $InstallationFile -Raw | ConvertFrom-Json
        if($Installation.data_dir -isnot [string] -or [string]::IsNullOrWhiteSpace($Installation.data_dir)){
            throw 'Invalid installation data directory; no default archive was selected.'
        }
        $DataDir=$Installation.data_dir
        if(-not [IO.Path]::IsPathRooted($DataDir)){$DataDir=Join-Path $Root $DataDir}
        $DataDir=[IO.Path]::GetFullPath($DataDir)
        if(-not (Test-Path -LiteralPath (Join-Path $DataDir 'ti.sqlite') -PathType Leaf) -and
           -not (Test-Path -LiteralPath (Join-Path $DataDir 'tweet_intelligence.duckdb') -PathType Leaf)){
            throw 'Configured archive is unavailable; no default archive was selected.'
        }
    }
    $StartScript=Join-Path $Root 'scripts\start.ps1'
    $Arguments="-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$StartScript`" -Managed -Port 3010"
    $HostName='com.sharkoutbound.tweet_intelligence'
    [pscustomobject]@{
        ProjectRoot=$Root
        DataDir=$DataDir
        TaskName='Tweet Intelligence Core'
        TaskDescription='Tweet Intelligence managed logon start task.'
        PowerShellExe=(Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe')
        TaskArguments=$Arguments
        LegacyTaskArguments=@(($Arguments.Replace(' -Managed -Port',' -Background -Port')),($Arguments.Replace(' -Managed -Port',' -Port')))
        ExtensionId='abcckjflghfoiodbijgppbkfbojalidk'
        Origin='chrome-extension://abcckjflghfoiodbijgppbkfbojalidk/'
        HostName=$HostName
        NativeHostKey="HKCU:\Software\Google\Chrome\NativeMessagingHosts\$HostName"
        HostManifestPath=(Join-Path $Root "dist\$HostName.json")
        HostExecutableName='TweetIntelligenceNativeHost.exe'
    }
}

function Test-TweetIntelligenceStartupTask {
    param($Task,$Contract,[switch]$AllowLegacy)
    if(-not $Task -or @($Task.Actions).Count -ne 1){return $false}
    $Action=@($Task.Actions)[0]
    $AllowedArguments=@($Contract.TaskArguments)
    if($AllowLegacy){$AllowedArguments+= $Contract.LegacyTaskArguments}
    return ($Task.Description -eq $Contract.TaskDescription -and
        $Action.Execute -eq $Contract.PowerShellExe -and
        $AllowedArguments -contains $Action.Arguments -and
        $Action.WorkingDirectory -eq $Contract.ProjectRoot)
}

function Test-TweetIntelligenceNativeManifest {
    param($Manifest,$Contract)
    return ($Manifest.name -ceq $Contract.HostName -and
        $Manifest.path -ceq $Contract.HostExecutableName -and
        $Manifest.type -ceq 'stdio' -and
        $Manifest.allowed_origins -is [Array] -and
        $Manifest.allowed_origins.Count -eq 1 -and
        $Manifest.allowed_origins[0] -ceq $Contract.Origin)
}

function Test-TweetIntelligenceExtensionIdentity {
    param($Manifest,$Contract)
    $Hasher=[Security.Cryptography.SHA256]::Create()
    try{
        $Digest=$Hasher.ComputeHash([Convert]::FromBase64String($Manifest.key))
        $Alphabet='abcdefghijklmnop'
        $DerivedId=-join ($Digest[0..15] | ForEach-Object {$Alphabet[$_ -shr 4];$Alphabet[$_ -band 15]})
        return $DerivedId -ceq $Contract.ExtensionId
    }catch{return $false}
    finally{$Hasher.Dispose()}
}
