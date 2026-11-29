# Code-only asset: execution requires separate operator authorization.
# No downloads, authority bootstrap, service activation, rollback or adoption.
[CmdletBinding()]
param(
    [string] $PythonExecutable,
    [string] $WheelPath,
    [string] $ExpectedSha256,
    [string] $SdkWheelhousePath,
    [string] $Destination
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$created = $false
$savedEnvironment = @{}

function Get-OrdinaryLocalPath([string] $Value, [string] $Kind) {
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
    if ($Kind -eq 'New') {
        if (Test-Path -LiteralPath $full) { throw 'exists' }
        $parent = [IO.Path]::GetDirectoryName($full)
        if (-not (Test-Path -LiteralPath $parent -PathType Container)) { throw 'parent' }
    } elseif ($Kind -eq 'File') {
        if (-not (Test-Path -LiteralPath $full -PathType Leaf)) { throw 'file' }
    } elseif (-not (Test-Path -LiteralPath $full -PathType Container)) { throw 'directory' }
    return $full
}

function ConvertTo-NativeArgument([string] $Value) {
    # Windows argv quoting, not shell interpolation. Shell execution is disabled.
    return '"' + [regex]::Replace(
        [regex]::Replace($Value, '(\\*)"', '$1$1\"'), '(\\+)$', '$1$1') + '"'
}

function Invoke-PrivateProcess([string] $Executable, [string[]] $Arguments, [string] $WorkingDirectory) {
    $info = [Diagnostics.ProcessStartInfo]::new()
    $info.FileName = $Executable
    $info.Arguments = ($Arguments | ForEach-Object { ConvertTo-NativeArgument $_ }) -join ' '
    $info.WorkingDirectory = $WorkingDirectory
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $process = [Diagnostics.Process]::new()
    $process.StartInfo = $info
    try {
        if (-not $process.Start()) { throw 'launch' }
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        $process.WaitForExit()
        $text = $stdout.GetAwaiter().GetResult()
        $null = $stderr.GetAwaiter().GetResult()
        return @{ Code = $process.ExitCode; Text = $text }
    } finally { $process.Dispose() }
}

try {
    if ($env:OS -ne 'Windows_NT') { throw 'platform' }
    if ($ExpectedSha256 -notmatch '^[a-fA-F0-9]{64}$') { throw 'hash-format' }
    $python = Get-OrdinaryLocalPath $PythonExecutable 'File'
    $wheel = Get-OrdinaryLocalPath $WheelPath 'File'
    $wheelhouse = Get-OrdinaryLocalPath $SdkWheelhousePath 'Directory'
    $target = Get-OrdinaryLocalPath $Destination 'New'
    if ([IO.Path]::GetExtension($python) -ine '.exe' -or
        [IO.Path]::GetExtension($wheel) -ine '.whl') { throw 'extension' }

    # Integrity BEFORE invoking Python or creating any files/directories.
    if ((Get-FileHash -LiteralPath $wheel -Algorithm SHA256).Hash -ine $ExpectedSha256) {
        throw 'hash-mismatch'
    }
    # Flat, explicitly approved wheelhouse. No resolver, sdists or nested links.
    $entries = @(Get-ChildItem -LiteralPath $wheelhouse -Force)
    if ($entries.Count -eq 0 -or $entries.Count -gt 200) { throw 'wheelhouse' }
    $sdkWheels = @()
    foreach ($entry in $entries) {
        if ($entry.PSIsContainer -or $entry.Extension -ine '.whl') { throw 'wheelhouse' }
        $sdkWheels += Get-OrdinaryLocalPath $entry.FullName 'File'
    }

    # Scope settings to this script process; restore even on partial failure.
    $names = @('TEMP', 'TMP', 'PYTHONHOME', 'PYTHONPATH', 'PYTHONUSERBASE',
        'PYTHONDONTWRITEBYTECODE', 'PYTHONNOUSERSITE',
        'PIP_CONFIG_FILE', 'PIP_NO_INDEX', 'PIP_DISABLE_PIP_VERSION_CHECK',
        'PIP_NO_CACHE_DIR', 'PIP_CACHE_DIR')
    $names += @(Get-ChildItem Env: | Where-Object Name -like 'PIP_*' | ForEach-Object Name)
    foreach ($name in ($names | Select-Object -Unique)) {
        $savedEnvironment[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
        [Environment]::SetEnvironmentVariable($name, $null, 'Process')
    }
    $env:PYTHONDONTWRITEBYTECODE = '1'
    $env:PYTHONNOUSERSITE = '1'
    $version = Invoke-PrivateProcess $python @('-I', '-B', '-c',
        'import sys; raise SystemExit(0 if sys.version_info >= (3,11) else 2)') $wheelhouse
    if ($version.Code -ne 0) { throw 'python-version' }

    # Atomic create-new marker prevents concurrent installers adopting a target.
    # Private ACLs/ancestor integrity must ALREADY be controlled by the operator.
    if (Test-Path -LiteralPath $target) { throw 'exists' }
    $null = New-Item -ItemType Directory -Path $target -ErrorAction Stop
    $created = $true
    $marker = [IO.File]::Open((Join-Path $target '.installation-incomplete'),
        [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    $marker.Dispose()
    $temp = Join-Path $target 'temp'
    $cache = Join-Path $target 'pip-cache'
    $null = New-Item -ItemType Directory -Path $temp
    $null = New-Item -ItemType Directory -Path $cache
    $env:TEMP = $temp
    $env:TMP = $temp
    $env:PIP_CONFIG_FILE = 'NUL'
    $env:PIP_NO_INDEX = '1'
    $env:PIP_DISABLE_PIP_VERSION_CHECK = '1'
    $env:PIP_NO_CACHE_DIR = '1'
    $env:PIP_CACHE_DIR = $cache
    $venv = Join-Path $target 'venv'
    $result = Invoke-PrivateProcess $python @('-I', '-B', '-m', 'venv', $venv) $target
    if ($result.Code -ne 0) { throw 'venv' }
    $installedPython = Get-OrdinaryLocalPath (Join-Path $venv 'Scripts\python.exe') 'File'
    $pipArgs = @('-I', '-B', '-m', 'pip', 'install', '--no-index', '--no-deps',
        '--no-cache-dir', '--disable-pip-version-check', '--no-input')
    # No dependency resolution: direct URL requirements cannot trigger downloads.
    $result = Invoke-PrivateProcess $installedPython ($pipArgs + $sdkWheels) $target
    if ($result.Code -ne 0) { throw 'sdk-install' }
    $result = Invoke-PrivateProcess $installedPython ($pipArgs + @($wheel)) $target
    if ($result.Code -ne 0) { throw 'framework-install' }
    $result = Invoke-PrivateProcess $installedPython @('-I', '-B', '-m', 'pip',
        '--disable-pip-version-check', 'check') $target
    if ($result.Code -ne 0) { throw 'dependency-completion' }
    $metadataCheck = @'
import importlib.metadata as m, zipfile, email, sys
pins = {'agent-framework-core':'1.26.0','agent-framework-openai':'1.18.2','azure-identity':'1.25.3','openai':'3.57.0','httpx2':'2.16.2'}
assert all(m.version(k) == v for k,v in pins.items())
with zipfile.ZipFile(sys.argv[1]) as z:
    files = [n for n in z.namelist() if n.endswith('.dist-info/METADATA')]
    assert len(files) == 1
    meta = email.message_from_bytes(z.read(files[0]))
    assert meta['Name'] == 'fabric-delivery-core'
    assert m.version('fabric-delivery-core') == meta['Version']
assert any(e.name == 'fabric-delivery-agent' for e in m.distribution('fabric-delivery-core').entry_points)
'@
    $result = Invoke-PrivateProcess $installedPython @('-I', '-B', '-c', $metadataCheck, $wheel) $target
    if ($result.Code -ne 0) { throw 'metadata' }
    $agent = Get-OrdinaryLocalPath (Join-Path $venv 'Scripts\fabric-delivery-agent.exe') 'File'
    $digestResult = Invoke-PrivateProcess $agent @('framework-digest') $target
    if ($digestResult.Code -ne 0) { throw 'digest' }
    $digest = ConvertFrom-Json -InputObject $digestResult.Text
    if ($digest.schema_version -ne 1 -or
        $digest.framework_digest -cnotmatch '^sha256:[a-f0-9]{64}$') { throw 'digest' }
    # Preserve incomplete marker as historical evidence; completion is create-only.
    $complete = [IO.File]::Open((Join-Path $target '.installation-complete'),
        [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    $complete.Dispose()
    Write-Output 'INSTALL_LOCAL_COMPLETE_NOT_AUTHORITY'
    Write-Output $digest.framework_digest
    exit 0
} catch {
    if ($created) {
        Write-Output 'INSTALL_INCOMPLETE_RECONCILE_PRIVATELY_USE_NEW_PATH'
    } else {
        Write-Output 'INSTALL_REFUSED_NO_INSTALLATION_CREATED'
    }
    exit 2
} finally {
    foreach ($name in $savedEnvironment.Keys) {
        [Environment]::SetEnvironmentVariable($name, $savedEnvironment[$name], 'Process')
    }
}
