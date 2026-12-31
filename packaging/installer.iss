; Makes SyncBloom-Setup.exe from dist\SyncBloom:  iscc /DAppVersion=0.4 packaging\installer.iss
; For one user, without administrator. mpv comes from mpv's own page, and is only used when it is exactly the file we tested.
#define MpvVersion "0.42.0"
#define MpvFile "mpv-v" + MpvVersion + "-x86_64-w64-mingw32-full.zip"
#define MpvHash "c7d4ff6a67dd33659f71d81efa56335fea2213c7522fd67235f3abf0d9ea1dbd"

[Setup]
AppId={{6F0E1C52-6B0B-4C3E-9B55-3C1D0B7A2E94}
AppName=SyncBloom
AppVersion={#AppVersion}
AppVerName=SyncBloom {#AppVersion}
AppPublisher=SyncBloom
AppPublisherURL=https://github.com/RobinMiljoen/SyncBloom-Syncplay
AppSupportURL=https://github.com/RobinMiljoen/SyncBloom-Syncplay/issues
DefaultDirName={autopf}\SyncBloom
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
DisableDirPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
ArchiveExtraction=full
SourceDir=..
OutputDir=dist
OutputBaseFilename=SyncBloom-Setup
SetupIconFile=syncplay\resources\icon.ico
UninstallDisplayIcon={app}\SyncBloom.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Tasks]
Name: desktopicon; Description: "Put SyncBloom on the desktop"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
; Until 0.7 we were called Kinomate, and that is the same app for Windows: this installs over it
Type: files; Name: "{app}\Kinomate.exe"
Type: files; Name: "{autoprograms}\Kinomate.lnk"
Type: files; Name: "{autodesktop}\Kinomate.lnk"

[Files]
Source: "dist\SyncBloom\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "https://github.com/mpv-player/mpv/releases/download/v{#MpvVersion}/{#MpvFile}"; DestDir: "{app}\mpv"; DestName: "mpv.zip"; ExternalSize: 66000000; Hash: "{#MpvHash}"; Flags: external download extractarchive recursesubdirs createallsubdirs ignoreversion; Check: NeedsMpv; AfterInstall: RememberMpv

[Icons]
Name: "{autoprograms}\SyncBloom"; Filename: "{app}\SyncBloom.exe"
Name: "{autodesktop}\SyncBloom"; Filename: "{app}\SyncBloom.exe"; Tasks: desktopicon

[Registry]
; Other apps can open a video with syncbloom://play?link=...
Root: HKCU; Subkey: "Software\Classes\syncbloom"; ValueType: string; ValueData: "URL:SyncBloom"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\syncbloom"; ValueType: string; ValueName: "URL Protocol"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\syncbloom\shell\open\command"; ValueType: string; ValueData: """{app}\SyncBloom.exe"" ""%1"""
; Our old name, for older versions of StremBloom
Root: HKCU; Subkey: "Software\Classes\kinomate"; ValueType: string; ValueData: "URL:SyncBloom"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\kinomate"; ValueType: string; ValueName: "URL Protocol"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\kinomate\shell\open\command"; ValueType: string; ValueData: """{app}\SyncBloom.exe"" ""%1"""

[Run]
Filename: "{app}\SyncBloom.exe"; Description: "Start SyncBloom"; Flags: nowait postinstall skipifsilent
Filename: "{app}\SyncBloom.exe"; Flags: nowait; Check: IsUpdate

[UninstallDelete]
Type: filesandordirs; Name: "{app}\mpv"
Type: filesandordirs; Name: "{localappdata}\SyncBloom\programs"
Type: files; Name: "{localappdata}\SyncBloom\watched.json"
Type: dirifempty; Name: "{localappdata}\SyncBloom"
Type: filesandordirs; Name: "{localappdata}\Kinomate\programs"
Type: dirifempty; Name: "{localappdata}\Kinomate"

[Code]
const
  { The first name is in syncplay/updater.py. The second is what Kinomate 0.5 to 0.7 use when they update to us }
  Closing = 'SyncBloom-is-closing,Kinomate-is-closing';

{ The Update button in SyncBloom starts this with /SILENT /UPDATE=1 }
function IsUpdate: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:UPDATE|0}') = '1');
end;

{ The old SyncBloom has to be gone first, or its files are in use. Windows removes the mutex when it is }
function InitializeSetup: Boolean;
var
  Tries: Integer;
begin
  Tries := 0;
  while IsUpdate and CheckForMutexes(Closing) and (Tries < 240) do
  begin
    Sleep(250);
    Tries := Tries + 1;
  end;
  Result := not (IsUpdate and CheckForMutexes(Closing));
  if not Result then
    MsgBox('SyncBloom did not close, so it was not updated. Close it and try again.', mbError, MB_OK);
end;

function NeedsMpv: Boolean;
begin
  Result := not (FileExists(ExpandConstant('{app}\mpv\mpv.exe')) and FileExists(ExpandConstant('{app}\mpv\{#MpvVersion}.txt')));
end;

procedure RememberMpv;
begin
  SaveStringToFile(ExpandConstant('{app}\mpv\{#MpvVersion}.txt'), 'mpv {#MpvVersion}, from https://github.com/mpv-player/mpv/releases' + #13#10, False);
end;
