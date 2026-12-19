[CmdletBinding()]
param([string]$PythonPath, [switch]$SkipDependencyInstall, [switch]$SkipInstaller, [switch]$SkipPortable)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$PackagingDir = $PSScriptRoot
$ProjectRoot = Split-Path -Parent $PackagingDir
$ConfigText = Get-Content -LiteralPath (Join-Path $ProjectRoot "config.py") -Raw
$VersionMatch = [regex]::Match($ConfigText, '(?m)^APP_VERSION\s*=\s*"v(?<version>\d+\.\d+\.\d+)"')
if (-not $VersionMatch.Success) { throw "APP_VERSION not found in config.py." }
$Version = $VersionMatch.Groups["version"].Value
$VersionedStem = "NetSonar-$Version"
$BuildVenv = Join-Path $PackagingDir ".build-venv"
$BuildPython = Join-Path $BuildVenv "Scripts\python.exe"
$BuildDir = Join-Path $PackagingDir "build"
$AppDistDir = Join-Path $PackagingDir "app-dist"
$PortableStageRoot = Join-Path $PackagingDir "portable-stage"
$ReleaseDir = Join-Path $ProjectRoot "release"
$Installer = Join-Path $ReleaseDir "$VersionedStem.exe"
$PortableName = "$VersionedStem-portable"
$PortableZip = Join-Path $ReleaseDir "$PortableName.zip"
$Makensis = "C:\Program Files (x86)\NSIS\makensis.exe"

if (-not $PythonPath) {
    $ProjectPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
    if (Test-Path -LiteralPath $ProjectPython) { $PythonPath = $ProjectPython }
    else { $PythonPath = (Get-Command python -ErrorAction Stop).Source }
}
if (-not (Test-Path -LiteralPath $BuildPython)) {
    Write-Host "Creating packaging environment..."
    & $PythonPath -m venv $BuildVenv
}
if (-not $SkipDependencyInstall) {
    Write-Host "Installing pinned packaging dependencies..."
    & $BuildPython -m pip install --disable-pip-version-check --upgrade "pip==26.3.1"
    & $BuildPython -m pip install --disable-pip-version-check -r (Join-Path $PackagingDir "requirements-build.txt")
}
foreach ($path in @($BuildDir, $AppDistDir, $PortableStageRoot)) {
    $resolvedPackaging = [IO.Path]::GetFullPath($PackagingDir)
    $resolvedPath = [IO.Path]::GetFullPath($path)
    if (-not $resolvedPath.StartsWith($resolvedPackaging, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Unsafe cleanup path: $resolvedPath"
    }
    if (Test-Path -LiteralPath $resolvedPath) { Remove-Item -LiteralPath $resolvedPath -Recurse -Force }
}
New-Item -ItemType Directory -Force -Path $ReleaseDir | Out-Null

Write-Host "Building the folder (onedir) release..."
$PyInstallerArgs = @("-m", "PyInstaller", "--noconfirm", "--clean", "--workpath", $BuildDir, "--distpath", $AppDistDir, (Join-Path $PackagingDir "NetSonar.spec"))
& $BuildPython @PyInstallerArgs
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

$BuiltDir = Join-Path $AppDistDir "NetSonar"
$BuiltExe = Join-Path $BuiltDir "NetSonar.exe"
if (-not (Test-Path -LiteralPath $BuiltExe)) { throw "EXE was not produced: $BuiltExe" }
$BuiltVersion = (Get-Item -LiteralPath $BuiltExe).VersionInfo
if ("$($BuiltVersion.FileMajorPart).$($BuiltVersion.FileMinorPart).$($BuiltVersion.FileBuildPart)" -ne $Version) {
    throw "The NetSonar executable version resource does not match $Version."
}

$ForbiddenFiles = Get-ChildItem -LiteralPath $AppDistDir -Recurse -File | Where-Object {
    $_.Extension -in @(".py", ".db", ".log") -or $_.Name -eq "settings.json"
}
if ($ForbiddenFiles) {
    $Names = ($ForbiddenFiles.FullName -join [Environment]::NewLine)
    throw ("Files that must not be packaged were found:" + [Environment]::NewLine + $Names)
}

if (-not $SkipInstaller) {
    if (-not (Test-Path -LiteralPath $Makensis)) {
        throw "NSIS not found: $Makensis"
    }
    Write-Host "Building the installer..."
    & $Makensis "/DAPP_VERSION=$Version" (Join-Path $PackagingDir "NetSonar.nsi")
    if ($LASTEXITCODE -ne 0) { throw "NSIS installer build failed." }
    if (-not (Test-Path -LiteralPath $Installer)) { throw "Installer was not produced: $Installer" }
    $InstallerHash = (Get-FileHash -LiteralPath $Installer -Algorithm SHA256).Hash.ToLower()
    "$InstallerHash  $VersionedStem.exe" | Set-Content -LiteralPath "$Installer.sha256" -Encoding Ascii
    Write-Host "Installer ready: $Installer"
    Write-Host "SHA256: $InstallerHash"
}

if (-not $SkipPortable) {
    Write-Host "Building portable ZIP archive..."
    $PortableDir = Join-Path $PortableStageRoot $PortableName
    New-Item -ItemType Directory -Force -Path $PortableDir | Out-Null
    Copy-Item -LiteralPath (Join-Path $BuiltDir "NetSonar.exe") -Destination $PortableDir -Force
    Copy-Item -LiteralPath (Join-Path $BuiltDir "_internal") -Destination $PortableDir -Recurse -Force
    Set-Content -LiteralPath (Join-Path $PortableDir "portable.flag") -Value "NetSonar portable mode marker" -Encoding Ascii
    @(
        "NetSonar $Version (Portable)"
        "============================"
        ""
        "Extract this folder to a writable location and run NetSonar.exe."
        "Because portable.flag is present next to NetSonar.exe, all settings,"
        "database files, logs, reports, and the model store are saved under .\data."
        ""
        "Notes:"
        "- Administrator rights are still required for live packet capture (Npcap) and firewall rules."
        "- Portable mode does not add a Windows Registry autostart entry."
        "- API keys are encrypted with Windows DPAPI for the current Windows user account."
        "- To update, check Settings -> Update or download the latest portable ZIP from GitHub Releases."
    ) -join [Environment]::NewLine | Set-Content -LiteralPath (Join-Path $PortableDir "PORTABLE-README.txt") -Encoding Utf8
    if (Test-Path -LiteralPath $PortableZip) { Remove-Item -LiteralPath $PortableZip -Force }
    Compress-Archive -Path $PortableDir -DestinationPath $PortableZip -CompressionLevel Optimal
    if (-not (Test-Path -LiteralPath $PortableZip)) { throw "Portable ZIP was not produced: $PortableZip" }
    $PortableHash = (Get-FileHash -LiteralPath $PortableZip -Algorithm SHA256).Hash.ToLower()
    "$PortableHash  $PortableName.zip" | Set-Content -LiteralPath "$PortableZip.sha256" -Encoding Ascii
    Write-Host "Portable ZIP ready: $PortableZip"
    Write-Host "SHA256: $PortableHash"
}

foreach ($temporaryPath in @($BuildDir, $AppDistDir, $PortableStageRoot)) {
    if (Test-Path -LiteralPath $temporaryPath) {
        Remove-Item -LiteralPath $temporaryPath -Recurse -Force
    }
}
Write-Host "Folder release ready: $BuiltExe"
