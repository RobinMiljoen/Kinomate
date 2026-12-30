; Makes Kinomate-<version>-Setup.exe from dist\Kinomate:  iscc /DAppVersion=0.4 windows\installer.iss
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
ArchiveExtraction=enhanced
SourceDir=..
OutputDir=dist
OutputBaseFilename=Kinomate-{#AppVersion}-Setup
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

[Run]
Filename: "{app}\Kinomate.exe"; Description: "Start Kinomate"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\mpv"

[Code]
function NeedsMpv: Boolean;
begin
  Result := not (FileExists(ExpandConstant('{app}\mpv\mpv.exe')) and FileExists(ExpandConstant('{app}\mpv\{#MpvVersion}.txt')));
end;

procedure RememberMpv;
begin
  SaveStringToFile(ExpandConstant('{app}\mpv\{#MpvVersion}.txt'), 'mpv {#MpvVersion}, from https://github.com/mpv-player/mpv/releases' + #13#10, False);
end;
