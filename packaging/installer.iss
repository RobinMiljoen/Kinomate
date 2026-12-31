; Makes Kinomate-Setup.exe from dist\Kinomate:  iscc /DAppVersion=0.4 packaging\installer.iss
; For one user, without administrator. mpv comes from mpv's own page, and is only used when it is exactly the file we tested.
#define MpvVersion "0.42.0"
#define MpvFile "mpv-v" + MpvVersion + "-x86_64-w64-mingw32-full.zip"
#define MpvHash "c7d4ff6a67dd33659f71d81efa56335fea2213c7522fd67235f3abf0d9ea1dbd"

[Setup]
AppId={{6F0E1C52-6B0B-4C3E-9B55-3C1D0B7A2E94}
AppName=Kinomate
AppVersion={#AppVersion}
AppVerName=Kinomate {#AppVersion}
AppPublisher=Kinomate
AppPublisherURL=https://github.com/RobinMiljoen/Kinomate
AppSupportURL=https://github.com/RobinMiljoen/Kinomate/issues
DefaultDirName={autopf}\Kinomate
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
DisableDirPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
ArchiveExtraction=full
SourceDir=..
OutputDir=dist
OutputBaseFilename=Kinomate-Setup
SetupIconFile=syncplay\resources\icon.ico
UninstallDisplayIcon={app}\Kinomate.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Tasks]
Name: desktopicon; Description: "Put Kinomate on the desktop"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\Kinomate\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "https://github.com/mpv-player/mpv/releases/download/v{#MpvVersion}/{#MpvFile}"; DestDir: "{app}\mpv"; DestName: "mpv.zip"; ExternalSize: 66000000; Hash: "{#MpvHash}"; Flags: external download extractarchive recursesubdirs createallsubdirs ignoreversion; Check: NeedsMpv; AfterInstall: RememberMpv

[Icons]
Name: "{autoprograms}\Kinomate"; Filename: "{app}\Kinomate.exe"
Name: "{autodesktop}\Kinomate"; Filename: "{app}\Kinomate.exe"; Tasks: desktopicon

[Registry]
; Other apps can open a video with kinomate://play?link=...
Root: HKCU; Subkey: "Software\Classes\kinomate"; ValueType: string; ValueData: "URL:Kinomate"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\kinomate"; ValueType: string; ValueName: "URL Protocol"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\kinomate\shell\open\command"; ValueType: string; ValueData: """{app}\Kinomate.exe"" ""%1"""

[Run]
Filename: "{app}\Kinomate.exe"; Description: "Start Kinomate"; Flags: nowait postinstall skipifsilent
Filename: "{app}\Kinomate.exe"; Flags: nowait; Check: IsUpdate

[UninstallDelete]
Type: filesandordirs; Name: "{app}\mpv"
Type: filesandordirs; Name: "{localappdata}\Kinomate\programs"
Type: dirifempty; Name: "{localappdata}\Kinomate"

[Code]
const
  Closing = 'Kinomate-is-closing';  { The same name is in syncplay/updater.py }

{ The Update button in Kinomate starts this with /SILENT /UPDATE=1 }
function IsUpdate: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:UPDATE|0}') = '1');
end;

{ The old Kinomate has to be gone first, or its files are in use. Windows removes the mutex when it is }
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
    MsgBox('Kinomate did not close, so it was not updated. Close it and try again.', mbError, MB_OK);
end;

function NeedsMpv: Boolean;
begin
  Result := not (FileExists(ExpandConstant('{app}\mpv\mpv.exe')) and FileExists(ExpandConstant('{app}\mpv\{#MpvVersion}.txt')));
end;

procedure RememberMpv;
begin
  SaveStringToFile(ExpandConstant('{app}\mpv\{#MpvVersion}.txt'), 'mpv {#MpvVersion}, from https://github.com/mpv-player/mpv/releases' + #13#10, False);
end;
