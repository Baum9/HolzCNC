# Read-only by default. -Aufnehmen attaches exactly one available adapter to XP.
[CmdletBinding()]
param([switch]$Aufnehmen)

$ErrorActionPreference = 'Stop'
$vm = 'STEP-FOUR Windows XP 32 Bit'
$vbox = Join-Path $env:ProgramFiles 'Oracle\VirtualBox\VBoxManage.exe'
if (!(Test-Path -LiteralPath $vbox)) { throw "VBoxManage fehlt in $vbox" }

$info = & $vbox showvminfo $vm --machinereadable
if ($LASTEXITCODE -ne 0) { throw "VM $vm nicht gefunden." }
$state = $info | Select-String '^VMState='
Write-Output "$vm / $state"
$devices = & $vbox list usbhost
if ($LASTEXITCODE -ne 0) { throw 'USB-Liste nicht lesbar.' }
$adapters = @(($devices -join [Environment]::NewLine) -split '(?m)(?=^UUID:)' |
    Where-Object { $_ -match '(?im)^VendorId:\s+0x03eb\b' -and $_ -match '(?im)^ProductId:\s+0x0921\b' })
if ($adapters.Count -ne 1) {
    Write-Output "Gefundene XpertLINK-Adapter (03EB:0921): $($adapters.Count). Genau einer erforderlich."
    return
}
$adapter = $adapters[0]
if ($adapter -notmatch '(?im)^UUID:\s+([0-9a-f-]{36})\s*$') { throw 'USB-UUID fehlt.' }
$id = [guid]$Matches[1]
Write-Output "XpertLINK 03EB:0921 / $id"
if ($info -notcontains 'VMState="running"') { Write-Output 'XP-VM muss laufen.'; return }
if ($adapter -notmatch '(?im)^Current State:\s+Available\s*$') {
    Write-Output 'Adapter nicht frei. Keine laufende Zuordnung trennen.'
    return
}
if (!$Aufnehmen) {
    Write-Output 'Bereit. Fuer die Aufnahme Skript mit -Aufnehmen starten.'
    return
}
$dir = Join-Path $PSScriptRoot 'XpertLINK-Daten'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$file = Join-Path $dir ("XP-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + ".pcapng")
if (Test-Path -LiteralPath $file) { throw 'Datei existiert bereits.' }
& $vbox controlvm $vm usbattach $id.ToString() --capturefile $file
if ($LASTEXITCODE -ne 0) { throw 'USB-Zuordnung oder Aufnahmestart fehlgeschlagen.' }
# VBoxManage returns before the USB device has finished attaching.
for ($attempt=0; $attempt -lt 20; $attempt++) {
    Start-Sleep -Milliseconds 500
    $current=Get-Item -LiteralPath $file -ErrorAction SilentlyContinue
    if ($current -and $current.Length -gt 0) { break }
}
if (!$current -or $current.Length -eq 0) { throw "Noch keine Aufnahmedaten in $file. Zuordnung vor erneutem Aufruf pruefen." }
Write-Output "Aufnahmedatei angelegt: $file ($($current.Length) Byte). Pakete und VBox.log auf Verluste pruefen."
Write-Output 'XpertMILL beenden und XP normal herunterfahren. Danach Datei in HolzCNC pruefen.'
