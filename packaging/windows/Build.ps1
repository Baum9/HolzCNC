[CmdletBinding()]
param(
    [switch]$UpdateOnly,
    [switch]$RefreshVm,
    [string]$SourceVm = 'STEP-FOUR Windows XP 32 Bit',
    [string]$Iscc = '',
    [string]$SevenZip = 'C:\Program Files\7-Zip\7z.exe'
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$releaseDir = Join-Path $root 'dist/windows'
$buildDir = Join-Path $root 'dist/windows-build'
$python = Join-Path $root '.venv/Scripts/python.exe'
$installerScript = Join-Path $PSScriptRoot 'HolzCNC.iss'
$frozenDir = Join-Path $buildDir 'app'
$frozenApp = Join-Path $frozenDir 'HolzCNC.exe'
$readVersion = 'import sys,tomllib; print(tomllib.load(open(sys.argv[1],"rb"))["project"]["version"])'
$version = $readVersion | & $python - (Join-Path $root 'pyproject.toml')
if ($LASTEXITCODE -ne 0 -or $version -notmatch '^\d+\.\d+\.\d+$') {
    throw 'Die Release-Version in pyproject.toml muss das Format X.Y.Z haben.'
}

if (-not $Iscc) {
    $compilerPaths = @(
        (Join-Path $buildDir 'InnoSetup/ISCC.exe')
        (Join-Path $env:LOCALAPPDATA 'Programs/Inno Setup 7/ISCC.exe')
        (Join-Path $env:ProgramFiles 'Inno Setup 7/ISCC.exe')
    )
    $Iscc = $compilerPaths | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } |
        Select-Object -First 1
}
if (-not $Iscc -or -not (Test-Path -LiteralPath $Iscc -PathType Leaf)) {
    throw 'Inno Setup 7 installieren oder ISCC.exe mit -Iscc angeben.'
}
New-Item -ItemType Directory -Force -Path $releaseDir, $buildDir | Out-Null

$compilerOptions = @("/DAppVersion=$version", "/DFrozenApp=$frozenApp", "/O$releaseDir")
if ($UpdateOnly) {
    $compilerOptions += '/DUpdateOnly'
} else {
    $oracle = Join-Path $buildDir 'VirtualBox-7.2.22-175245-Win.exe'
    $oracleMsi = Join-Path $buildDir 'VirtualBox-x64.msi'
    $oracleCab = Join-Path $buildDir 'common.cab'
    $redist = Join-Path $buildDir 'VC_redist.x64.exe'
    $appliance = Join-Path $buildDir 'STEP-FOUR-XP32.ova'
    if (-not (Test-Path -LiteralPath $oracle)) {
        Invoke-WebRequest -UseBasicParsing -Uri ('https://download.virtualbox.org/virtualbox/7.2.22/' +
            'VirtualBox-7.2.22-175245-Win.exe') -OutFile $oracle
    }
    $oracleHash = 'afd0ff1656cbe04ed88ce619594ae021419d97cce89fa9bdc443e9a963f1713f'
    if ((Get-FileHash -LiteralPath $oracle -Algorithm SHA256).Hash -ne $oracleHash) {
        throw 'Die SHA-256-Pruefsumme des Oracle-Pakets stimmt nicht.'
    }
    if (-not (Test-Path -LiteralPath $SevenZip -PathType Leaf)) {
        throw '7-Zip installieren oder 7z.exe mit -SevenZip angeben.'
    }
    $extract = Join-Path $buildDir 'OracleResources'
    & $SevenZip x -y "-o$extract" $oracle '.rsrc\RCDATA\BIN_00' '.rsrc\RCDATA\BIN_02' | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Das Oracle-Paket konnte nicht entpackt werden.' }
    Copy-Item -LiteralPath (Join-Path $extract '.rsrc/RCDATA/BIN_00') -Destination $oracleMsi -Force
    Copy-Item -LiteralPath (Join-Path $extract '.rsrc/RCDATA/BIN_02') -Destination $oracleCab -Force
    $msiSignature = Get-AuthenticodeSignature -LiteralPath $oracleMsi
    if ($msiSignature.Status -ne 'Valid' -or $msiSignature.SignerCertificate.Subject -notmatch 'Oracle America') {
        throw 'Das VirtualBox-MSI hat keine gueltige Oracle-Signatur.'
    }
    if (-not (Test-Path -LiteralPath $redist)) {
        Invoke-WebRequest -UseBasicParsing -Uri 'https://aka.ms/vc14/vc_redist.x64.exe' -OutFile $redist
    }
    $vcSignature = Get-AuthenticodeSignature -LiteralPath $redist
    if ($vcSignature.Status -ne 'Valid' -or $vcSignature.SignerCertificate.Subject -notmatch 'Microsoft Corporation') {
        throw 'Das Visual C++-Paket hat keine gueltige Microsoft-Signatur.'
    }
    $vcFile = (Get-Item -LiteralPath $redist).VersionInfo
    $vcVersion = "$($vcFile.FileMajorPart).$($vcFile.FileMinorPart).$($vcFile.FileBuildPart).$($vcFile.FilePrivatePart)"
    if ($vcFile.FileMajorPart -ne 14) { throw 'Unerwartete Version des Visual C++-Pakets.' }

    if ($RefreshVm -or -not (Test-Path -LiteralPath $appliance)) {
        $vbox = Join-Path $env:ProgramFiles 'Oracle/VirtualBox/VBoxManage.exe'
        $state = & $vbox showvminfo $SourceVm --machinereadable
        if ($LASTEXITCODE -ne 0 -or $state -notcontains 'VMState="poweroff"') {
            throw 'Die XP-Quell-VM muss registriert und vollstaendig heruntergefahren sein.'
        }
        if ($state -notcontains 'nic1="none"') {
            throw 'Die XP-Quell-VM muss fuer den Export offline konfiguriert sein.'
        }

        $pending = Join-Path $buildDir 'STEP-FOUR-XP32.pending.ova'
        & $vbox export $SourceVm --output $pending --manifest --vsys 0 --vmname 'HolzCNC XpertMILL XP32'
        if ($LASTEXITCODE -ne 0) { throw 'VirtualBox konnte die XP-VM nicht exportieren.' }
        Move-Item -LiteralPath $pending -Destination $appliance -Force
    }
    $compilerOptions += @("/DOracleMsi=$oracleMsi", "/DOracleCab=$oracleCab",
        "/DVcRedist=$redist", "/DVcVersion=$vcVersion", "/DAppliance=$appliance")
}

$freezeOptions = @('--noconfirm', '--onefile', '--windowed', '--name', 'HolzCNC',
    '--paths', (Join-Path $root 'src'), '--distpath', $frozenDir,
    '--workpath', (Join-Path $buildDir 'pyinstaller'), '--specpath', $buildDir,
    '--collect-data', 'trimesh')
$resources = [ordered]@{
    'profiles/step_four_540_16.toml' = 'profiles'
    'profiles/s4m/G19_RECHT.s4m' = 'profiles/s4m'
    'profiles/s4m/G20_Z.s4m' = 'profiles/s4m'
    'examples' = 'examples'
    'XpertMILL-Import/XP-Verknuepfungen.vbs' = 'xpertmill-setup'
    'XpertMILL-Import/PRUEFUNG.NC' = 'xpertmill-setup'
}
foreach ($resource in $resources.GetEnumerator()) {
    $source = Join-Path $root $resource.Key
    $freezeOptions += @('--add-data', "$($source):$($resource.Value)")
}
& $python -m PyInstaller @freezeOptions (Join-Path $root 'main.py')
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller konnte HolzCNC.exe nicht bauen.' }

& $Iscc @compilerOptions $installerScript
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup konnte das Release nicht bauen.' }

$kind = if ($UpdateOnly) { 'Update' } else { 'Setup' }
$release = Join-Path $releaseDir "HolzCNC-$kind-$version-win11-x64.exe"
$hash = Get-FileHash -LiteralPath $release -Algorithm SHA256
"$($hash.Hash.ToLowerInvariant())  $(Split-Path -Leaf $release)" |
    Set-Content -LiteralPath "$release.sha256" -Encoding ASCII
Get-Item -LiteralPath $release | Select-Object FullName, Length
