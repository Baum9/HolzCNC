#ifndef AppVersion
  #error AppVersion fehlt
#endif

#ifndef UpdateOnly
  #define ReleaseName "HolzCNC-Setup"
#else
  #define ReleaseName "HolzCNC-Update"
#endif

[Setup]
AppId={{49AC5A2D-4FBC-4A22-909D-68D3E76F48C1}
AppName=HolzCNC
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\HolzCNC
DefaultGroupName=HolzCNC
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0.22000
OutputBaseFilename={#ReleaseName}-{#AppVersion}-win11-x64
Compression=lzma2/fast
SolidCompression=no
AppMutex=HolzCNC.Windows.App
UninstallDisplayIcon={app}\HolzCNC.exe
SetupLogging=yes

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Files]
#ifndef UpdateOnly
Source: "{#OracleMsi}"; Flags: dontcopy nocompression
Source: "{#OracleCab}"; Flags: dontcopy nocompression
Source: "{#VcRedist}"; Flags: dontcopy nocompression
Source: "{#Appliance}"; Flags: dontcopy nocompression
Source: "{#FrozenApp}"; Flags: dontcopy nocompression
#endif
Source: "{#FrozenApp}"; DestDir: "{app}"; Flags: ignoreversion nocompression

[Icons]
Name: "{group}\HolzCNC"; Filename: "{app}\HolzCNC.exe"; AppUserModelID: "HolzCNC.Windows"
Name: "{group}\XpertMILL (Windows XP)"; Filename: "{app}\HolzCNC.exe"; Parameters: "--open-xpertmill"

[Registry]
Root: HKCU; Subkey: "Software\HolzCNC\Setup"; ValueType: string; ValueName: "Version"; ValueData: "{#AppVersion}"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\HolzCNC\Setup"; ValueType: string; ValueName: "InstallDir"; ValueData: "{app}"

[Run]
Filename: "{app}\HolzCNC.exe"; Description: "HolzCNC öffnen"; Flags: postinstall nowait skipifsilent

[Code]
const
  SetupKey = 'Software\HolzCNC\Setup';

function InitializeSetup(): Boolean;
var
  InstalledVersion: String;
#ifdef UpdateOnly
  InstallDir: String;
#endif
  OldVersion, NewVersion: Int64;
begin
  Result := False;
#ifdef UpdateOnly
  if (not RegQueryStringValue(HKCU, SetupKey, 'InstallDir', InstallDir)) or
     (not FileExists(AddBackslash(InstallDir) + 'HolzCNC.exe')) or
     (not FileExists(ExpandConstant('{localappdata}\HolzCNC\xpertmill-vm.txt'))) then
  begin
    SuppressibleMsgBox('Zuerst das HolzCNC-Komplettsetup ausführen. Es richtet auch die XP-VM ein.',
      mbError, MB_OK, IDOK);
    Exit;
  end;
#endif
  if RegQueryStringValue(HKCU, SetupKey, 'Version', InstalledVersion) and
     StrToVersion(InstalledVersion, OldVersion) and StrToVersion('{#AppVersion}', NewVersion) and
     (ComparePackedVersion(OldVersion, NewVersion) > 0) then
  begin
    SuppressibleMsgBox('Auf diesem Rechner ist bereits eine neuere HolzCNC-Version installiert.',
      mbError, MB_OK, IDOK);
    Exit;
  end;
  Result := True;
end;

#ifndef UpdateOnly
function VirtualBoxVersion(var Version: Int64): Boolean;
var
  InstallDir: String;
begin
  if not RegQueryStringValue(HKLM64, 'SOFTWARE\Oracle\VirtualBox', 'InstallDir', InstallDir) then
    InstallDir := ExpandConstant('{pf64}\Oracle\VirtualBox');
  Result := GetPackedVersion(AddBackslash(InstallDir) + 'VBoxManage.exe', Version);
end;

function HasUsbDriver(): Boolean;
begin
  Result := RegKeyExists(HKLM, 'SYSTEM\CurrentControlSet\Services\VBoxUSBMon');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ExitCode: Integer;
  Version, VcVersion, RequiredVcVersion, FreeBytes, TotalBytes: Int64;
  TempDir, DataDir, InstalledVc: String;
  Progress: TOutputMarqueeProgressWizardPage;
begin
  Result := '';
  TempDir := ExpandConstant('{tmp}');
  DataDir := ExpandConstant('{localappdata}\HolzCNC');
  if GetSpaceOnDisk64(TempDir, FreeBytes, TotalBytes) and (FreeBytes < 4294967296) then
  begin
    Result := 'Für die Einrichtung der XP-VM werden mindestens 4 GB freier Speicher benötigt.';
    Exit;
  end;

  Progress := CreateOutputMarqueeProgressPage('XpertMILL einrichten', '');
  Progress.Show;
  try
    if not RegQueryStringValue(HKLM64, 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64',
       'Version', InstalledVc) then
      InstalledVc := '';
    if (Length(InstalledVc) > 0) and (InstalledVc[1] = 'v') then
      Delete(InstalledVc, 1, 1);
    StrToVersion('{#VcVersion}', RequiredVcVersion);
    if not StrToVersion(InstalledVc, VcVersion) or
       (ComparePackedVersion(VcVersion, RequiredVcVersion) < 0) then
    begin
      Progress.SetText('Die Microsoft Visual C++-Laufzeit wird installiert.',
        'Bitte die Windows-Adminfreigabe bestätigen.');
      ExtractTemporaryFile('VC_redist.x64.exe');
      if not ShellExec('runas', TempDir + '\VC_redist.x64.exe',
         '/install /passive /norestart', TempDir, SW_SHOWNORMAL, ewWaitUntilTerminated, ExitCode) then
      begin
        Result := 'Die Visual C++-Installation konnte nicht gestartet werden. Windows-Fehler ' +
          IntToStr(ExitCode) + '.';
        Exit;
      end;
      if (ExitCode = 3010) or (ExitCode = 1641) then
      begin
        NeedsRestart := True;
        Result := 'Die Microsoft Visual C++-Laufzeit benötigt einen Neustart. Danach dieses Komplettsetup erneut öffnen.';
        Exit;
      end;
      if (ExitCode <> 0) and (ExitCode <> 1638) then
      begin
        Result := 'Die Visual C++-Laufzeit konnte nicht installiert werden. Fehlercode ' + IntToStr(ExitCode) + '.';
        Exit;
      end;
    end;

    if not VirtualBoxVersion(Version) or
       (ComparePackedVersion(Version, PackVersionComponents(7, 2, 0, 0)) < 0) or
       (not HasUsbDriver()) then
    begin
      if VirtualBoxVersion(Version) and
         (ComparePackedVersion(Version, PackVersionComponents(7, 2, 22, 65535)) > 0) then
      begin
        Result := 'Bitte bei der vorhandenen VirtualBox-Version die USB-Unterstützung nachinstallieren.';
        Exit;
      end;
      Progress.SetText('VirtualBox und USB-Treiber werden installiert.', 'Bitte die Windows-Adminfreigabe bestätigen.');
      ExtractTemporaryFile('VirtualBox-x64.msi');
      ExtractTemporaryFile('common.cab');
      if not ForceDirectories(DataDir) then
      begin
        Result := 'Der HolzCNC-Datenordner konnte nicht erstellt werden.';
        Exit;
      end;
      if not ShellExec('runas', ExpandConstant('{sys}\msiexec.exe'),
         '/i "' + TempDir + '\VirtualBox-x64.msi" /passive /norestart ' +
         'ADDLOCAL=VBoxApplication,VBoxUSB VBOX_START=0 ' +
         'VBOX_INSTALLDESKTOPSHORTCUT=0 VBOX_INSTALLQUICKLAUNCHSHORTCUT=0 /L*v "' +
         DataDir + '\VirtualBox-Installation.log"', TempDir, SW_SHOWNORMAL, ewWaitUntilTerminated, ExitCode) then
      begin
        Result := 'VirtualBox konnte nicht gestartet werden. Windows-Fehler ' + IntToStr(ExitCode) + '.';
        Exit;
      end;
      if (ExitCode = 3010) or (ExitCode = 1641) then
      begin
        NeedsRestart := True;
        Result := 'VirtualBox benötigt einen Neustart. Danach dieses Komplettsetup erneut öffnen.';
        Exit;
      end;
      if (ExitCode <> 0) or (not VirtualBoxVersion(Version)) or (not HasUsbDriver()) then
      begin
        Result := 'VirtualBox konnte nicht eingerichtet werden. MSI-Code ' + IntToStr(ExitCode) +
          '. Protokoll im HolzCNC-Datenordner unter VirtualBox-Installation.log.';
        Exit;
      end;
    end;

    Progress.SetText('Die XP-VM und Freigabeordner werden eingerichtet.', 'Der Import kann einige Minuten dauern.');
    ExtractTemporaryFile('HolzCNC.exe');
    ExtractTemporaryFile('STEP-FOUR-XP32.ova');
    if not Exec(TempDir + '\HolzCNC.exe',
       '--configure-vm "' + TempDir + '\STEP-FOUR-XP32.ova"', TempDir, SW_HIDE,
       ewWaitUntilTerminated, ExitCode) or (ExitCode <> 0) then
      Result := 'Die XP-VM konnte nicht eingerichtet werden. Fehlercode ' + IntToStr(ExitCode) +
        '. Details stehen, sofern erstellt, in ' + DataDir + '\VM-Einrichtung.log.';
  finally
    Progress.Hide;
  end;
end;
#endif
