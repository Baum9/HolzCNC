# HolzCNC auf dem Surface installieren

Das Komplettsetup für Windows 11 x64 enthält HolzCNC, die vorhandene STEP-FOUR-XP-VM mit XpertMILL sowie die Installationsdateien für VirtualBox, den USB-Treiber und die Microsoft-Visual-C++-Laufzeit. Der Installer ist für die private Verwendung vorgesehen und benötigt für die Erstinstallation rund 4 GB freien lokalen Speicher. Setup normal im Windows-Konto doppelklicken, in dem HolzCNC später verwendet wird. Falls eine Systemkomponente fehlt, Windows-Adminfreigabe bestätigen. Bei einer Neustartaufforderung das Komplettsetup nach dem Neustart erneut öffnen.

**XpertMILL (Windows XP)** im Startmenü oder **XpertMILL öffnen** in HolzCNC startet die eingerichtete VM. In XP lässt sich XpertMILL wie gewohnt öffnen. Die VM ist beim Import offline konfiguriert. XpertLINK lässt sich bei Bedarf im VirtualBox-Menü **Geräte → USB** zuordnen.

| Inhalt | Speicherort |
| --- | --- |
| App | %LOCALAPPDATA%\Programs\HolzCNC |
| Werkzeuge, Nullpunkte, Installationseinträge und VM | %LOCALAPPDATA%\HolzCNC |
| NC- und S4M-Übergabe | %LOCALAPPDATA%\HolzCNC\XpertMILL-Import ↔ \\VBOXSVR\HOLZCNC |
| Rückgabe aus XpertMILL | %LOCALAPPDATA%\HolzCNC\XpertMILL-Rueckgabe ↔ \\VBOXSVR\HOLZCNC_OUT |

Die Übergabe ist aus XP schreibgeschützt. Dort liegt auch das Skript `XP-Verknuepfungen.vbs` für die Ordnerverknüpfungen auf dem XP-Desktop. Beide Freigaben verwenden die im XP-Abbild vorhandenen VirtualBox-Gasterweiterungen. Bei einem Einrichtungsfehler beschreibt `VM-Einrichtung.log` im HolzCNC-Datenordner den fehlgeschlagenen Schritt. Das MSI-Protokoll heißt `VirtualBox-Installation.log`.

## Bauen und aktualisieren

Benötigt werden die Projekt-`.venv` mit den Abhängigkeiten aus `pyproject.toml`, PyInstaller 6.22.3 und Inno Setup 7. Komplettbuilds benötigen zusätzlich 7-Zip, VirtualBox und für den ersten Export die registrierte, ausgeschaltete STEP-FOUR-VM. `Build.ps1` kann bei Bedarf `-Iscc`, `-SevenZip` und `-SourceVm` entgegennehmen. Oracle- und Microsoft-Installationsdateien werden beim ersten Komplettbuild geladen. Die Ausgaben liegen unter `dist\windows`, einschließlich SHA-256-Dateien. Die private OVA wird lokal unter `dist\windows-build` zwischengespeichert.

```powershell
.\.venv\Scripts\python.exe -m pip install PyInstaller==6.22.3
.\packaging\windows\Build.ps1
```

Für ein App-Update die Version in `pyproject.toml` erhöhen und den kleinen Installer bauen. Er lässt sich auf dem Surface über die bestehende Installation ausführen. Die App schließen, bevor das Update gestartet wird. App-Updates ersetzen die Programmdatei samt Profilvorlagen und Beispielen. VM, Freigaben, Projekte, Werkzeuge und Nullpunkte bleiben erhalten. Die Deinstallation entfernt die App. Benutzerdaten und die VM liegen außerhalb ihres Installationsordners.

```powershell
.\packaging\windows\Build.ps1 -UpdateOnly
```

Bei Änderungen an der **Vorlage für Neuinstallationen** die XP-Quell-VM herunterfahren und `Build.ps1 -RefreshVm` ausführen. Das aktualisiert die VM im Komplettsetup. Eine bereits eingerichtete VM wird beim erneuten Ausführen des Setups wiederverwendet.

Für einen späteren Update-Hinweis reicht ein Versionsmanifest auf einem privaten HTTPS-Endpunkt mit Versionsnummer und Link zum kleinen Updatepaket. Die App könnte beim Start darauf prüfen und das Update nach Bestätigung öffnen. Vor einem automatischen Download oder Start sollte die App eine Authenticode-Signatur des erwarteten Herausgebers prüfen. Für diesen privaten Stand gibt es zwei lokal ausführbare Installer.
