# Code-only asset. Default is local read-only preflight, never worker activation.
[CmdletBinding()]
param(
    [string] $InstallationPath,
    [string] $ConfigPath,
    [string] $Mode = 'Preflight',
    [string] $Request
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-OrdinaryLocalPath([string] $Value, [bool] $Directory) {
    if ([string]::IsNullOrWhiteSpace($Value) -or
        $Value -notmatch '^[A-Za-z]:\\' -or $Value -match '[<>"|?*\x00-\x1f]' -or
        $Value.Substring(2).Contains(':')) { throw 'path' }
    $full = [IO.Path]::GetFullPath($Value)
    $root = [IO.Path]::GetPathRoot($full)
    if ($full.TrimEnd('\') -eq $root.TrimEnd('\')) { throw 'root' }
    $drive = [IO.DriveInfo]::new($root)
    if (-not $drive.IsReady -or $drive.DriveType -ne [IO.DriveType]::Fixed) { throw 'drive' }
    $cursor = $full
    while ($cursor) {
        if (Test-Path -LiteralPath $cursor) {
            $item = Get-Item -LiteralPath $cursor -Force
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'reparse' }
        }
        $parent = [IO.Directory]::GetParent($cursor)
        if ($null -eq $parent) { break }
        $cursor = $parent.FullName
    }
    $kind = if ($Directory) { 'Container' } else { 'Leaf' }
    if (-not (Test-Path -LiteralPath $full -PathType $kind)) { throw 'missing' }
    return $full
}

function ConvertTo-NativeArgument([string] $Value) {
    return '"' + [regex]::Replace(
        [regex]::Replace($Value, '(\\*)"', '$1$1\"'), '(\\+)$', '$1$1') + '"'
}

try {
    if ($env:OS -ne 'Windows_NT') { throw 'platform' }
    if ($Mode -cnotin @('Preflight', 'RunOne')) { throw 'mode' }
    if ($Mode -eq 'Preflight' -and $PSBoundParameters.ContainsKey('Request')) { throw 'request' }
    if ($Mode -eq 'RunOne' -and
        ($Request -cnotmatch '^[A-Za-z0-9][A-Za-z0-9._:-]{0,255}$')) { throw 'request' }
    $installation = Get-OrdinaryLocalPath $InstallationPath $true
    $config = Get-OrdinaryLocalPath $ConfigPath $false
    $null = Get-OrdinaryLocalPath (Join-Path $installation '.installation-complete') $false
    $null = Get-OrdinaryLocalPath (Join-Path $installation 'venv\Scripts\python.exe') $false
    $agent = Get-OrdinaryLocalPath (Join-Path $installation 'venv\Scripts\fabric-delivery-agent.exe') $false
    $arguments = if ($Mode -eq 'Preflight') {
        @('preflight', '--config', $config)
    } else {
        @('run-one', '--config', $config, '--request', $Request)
    }
    $info = [Diagnostics.ProcessStartInfo]::new()
    $info.FileName = $agent
    $info.Arguments = ($arguments | ForEach-Object { ConvertTo-NativeArgument $_ }) -join ' '
    $info.WorkingDirectory = $installation
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $info.EnvironmentVariables['PYTHONDONTWRITEBYTECODE'] = '1'
    $info.EnvironmentVariables['PYTHONNOUSERSITE'] = '1'
    $info.EnvironmentVariables.Remove('PYTHONHOME')
    $info.EnvironmentVariables.Remove('PYTHONPATH')
    $process = [Diagnostics.Process]::new()
    $process.StartInfo = $info
    try {
        if (-not $process.Start()) { throw 'launch' }
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        $process.WaitForExit()
        $null = $stdout.GetAwaiter().GetResult()
        $null = $stderr.GetAwaiter().GetResult()
        $code = $process.ExitCode
    } finally { $process.Dispose() }
    if ($Mode -eq 'Preflight' -and $code -eq 3) {
        Write-Output 'PREFLIGHT_LOCAL_PASS_LIVE_BLOCKED'
        exit 3
    }
    if ($Mode -eq 'RunOne' -and $code -eq 0) {
        Write-Output 'RUN_ONE_CONFIRMED_PRIVATE_RECEIPT_REQUIRES_HUMAN_REVIEW'
        exit 0
    }
    Write-Output 'HOST_CLOSED_FAILURE_RECONCILE_PRIVATELY_NO_RETRY'
    exit 2
} catch {
    Write-Output 'START_REFUSED_OR_CLOSED_FAILURE_NO_RETRY'
    exit 2
}
